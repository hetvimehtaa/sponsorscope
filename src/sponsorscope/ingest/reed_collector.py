"""Resumable Reed.co.uk Jobseeker API collector.

Data source: Reed.co.uk Jobseeker API (https://www.reed.co.uk/developers/jobseeker).
Every response is cached as raw JSON under data/cache/reed/, so a re-run skips work
already done. Requests are throttled and retried with exponential backoff.
The API key is sent as the HTTP Basic username and is never printed or logged.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import requests
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from sponsorscope.config import CACHE, get_secret
from sponsorscope.manifest import record

BASE_URL = "https://www.reed.co.uk/api/1.0"
PAGE_SIZE = 100  # Reed maximum for resultsToTake
REED_CACHE = CACHE / "reed"

ROLES = [
    "data analyst",
    "business analyst",
    "analyst",
    "data scientist",
    "AI engineer",
    "machine learning engineer",
    "fintech analyst",
    "consulting analyst",
    "technology analyst",
]
LEVELS = ["graduate", "junior", "entry level"]
LEVEL_TERMS = [f"{level} {role}" for level in LEVELS for role in ROLES]
# Plain role terms widen the sample; seniority is derived from the job title during cleaning
# (decision 2026-12-02, see docs/decisions.md).
SEARCH_TERMS = LEVEL_TERMS + ROLES


class RetryableHTTPError(Exception):
    pass


class HourlyLimitExceeded(Exception):
    """Reed answers HTTP 403 'exceeded your per-hour request limit' when throttled."""


HOURLY_LIMIT_SLEEP = 600  # seconds to wait before retrying after the hourly limit


def _is_retryable(exc: BaseException) -> bool:
    return isinstance(exc, RetryableHTTPError | requests.ConnectionError | requests.Timeout)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


@dataclass
class ReedClient:
    api_key: str
    min_interval: float = 0.5
    session: requests.Session | None = None
    _last_call: float = 0.0
    calls_made: int = 0

    def __post_init__(self) -> None:
        self.session = self.session or requests.Session()
        self.session.auth = (self.api_key, "")
        self.session.headers["User-Agent"] = "sponsorscope-research/0.1"

    def __repr__(self) -> str:  # never expose the key
        return f"ReedClient(calls_made={self.calls_made})"

    def _throttle(self) -> None:
        wait = self.min_interval - (time.monotonic() - self._last_call)
        if wait > 0:
            time.sleep(wait)
        self._last_call = time.monotonic()

    @retry(
        retry=retry_if_exception(_is_retryable),
        wait=wait_exponential(multiplier=2, min=2, max=120),
        stop=stop_after_attempt(6),
        reraise=True,
    )
    def get(self, path: str, params: dict | None = None) -> dict:
        self._throttle()
        resp = self.session.get(f"{BASE_URL}{path}", params=params, timeout=30)
        self.calls_made += 1
        if resp.status_code == 429 or resp.status_code >= 500:
            raise RetryableHTTPError(f"HTTP {resp.status_code} for {path}")
        if resp.status_code == 403 and "per-hour request limit" in resp.text:
            raise HourlyLimitExceeded()
        if resp.status_code == 401:
            raise RuntimeError("Reed API rejected the key (HTTP 401). Check REED_API_KEY in .env")
        resp.raise_for_status()
        return resp.json()


def _cached(path: Path, fetch) -> dict:
    if path.exists():
        return json.loads(path.read_text())
    data = fetch()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(path)  # atomic, so an interrupted run never leaves a half-written file
    return data


def search_pages(
    client: ReedClient,
    term: str,
    max_results: int,
    agency_only: bool = False,
    cache_dir: Path = REED_CACHE,
) -> Iterable[dict]:
    """Yield search result rows for one term, paging until exhausted or max_results."""
    tag = "agency" if agency_only else "all"
    skip = 0
    while skip < max_results:
        params = {"keywords": term, "resultsToTake": PAGE_SIZE, "resultsToSkip": skip}
        if agency_only:
            params["postedByRecruitmentAgency"] = "true"
        path = cache_dir / "search" / f"{slug(term)}__{tag}__{skip:05d}.json"
        page = _cached(path, lambda p=params: client.get("/search", p))
        results = page.get("results", [])
        yield from results
        total = page.get("totalResults", 0)
        skip += PAGE_SIZE
        if not results or skip >= total:
            break


def fetch_details(client: ReedClient, job_id: int, cache_dir: Path = REED_CACHE) -> dict:
    path = cache_dir / "jobs" / f"{job_id}.json"
    return _cached(path, lambda: client.get(f"/jobs/{job_id}"))


def collect(
    max_per_term: int = 1000,
    terms: list[str] | None = None,
    cache_dir: Path = REED_CACHE,
    client: ReedClient | None = None,
    sleep_on_limit: float = HOURLY_LIMIT_SLEEP,
) -> dict:
    client = client or ReedClient(api_key=get_secret("REED_API_KEY"))
    terms = terms or SEARCH_TERMS
    started = datetime.now(UTC).isoformat(timespec="seconds")
    job_ids: set[int] = set()
    agency_ids: set[int] = set()
    hits: list[dict] = []

    for term in terms:
        n = 0
        for row in search_pages(client, term, max_per_term, cache_dir=cache_dir):
            job_ids.add(row["jobId"])
            hits.append({"term": term, "jobId": row["jobId"]})
            n += 1
        for row in search_pages(client, term, max_per_term, agency_only=True, cache_dir=cache_dir):
            agency_ids.add(row["jobId"])
        print(f"[search] {term!r}: {n} hits, {len(job_ids)} unique so far")

    (cache_dir / "search_hits.json").write_text(json.dumps(hits))
    (cache_dir / "agency_ids.json").write_text(json.dumps(sorted(agency_ids)))

    failed: list[int] = []
    # direct-employer ads first: they form the main analysis population
    ordered = sorted(job_ids, key=lambda j: (j in agency_ids, j))
    for i, job_id in enumerate(ordered, 1):
        while True:
            try:
                fetch_details(client, job_id, cache_dir=cache_dir)
                break
            except HourlyLimitExceeded:
                print(
                    f"[details] hourly limit reached at {i}/{len(ordered)}; "
                    f"sleeping {sleep_on_limit}s",
                    flush=True,
                )
                time.sleep(sleep_on_limit)
            except requests.HTTPError as exc:  # e.g. ad expired between search and details
                failed.append(job_id)
                status = exc.response.status_code if exc.response is not None else exc
                print(f"[details] {job_id}: {status}")
                break
        if i % 250 == 0:
            print(f"[details] {i}/{len(job_ids)}", flush=True)

    finished = datetime.now(UTC).isoformat(timespec="seconds")
    summary = {
        "started": started,
        "finished": finished,
        "terms": len(terms),
        "max_per_term": max_per_term,
        "search_hits": len(hits),
        "unique_job_ids": len(job_ids),
        "agency_flagged_ids": len(agency_ids),
        "details_failed": len(failed),
        "api_calls_this_run": client.calls_made,
    }
    (cache_dir / "collection_summary.json").write_text(json.dumps(summary, indent=2))
    record(
        "Reed job ads",
        [
            f"Collection run: {started} to {finished}",
            f"Search terms ({len(terms)}): " + "; ".join(terms),
            f"Max results per term: {max_per_term}",
            f"Search hits: {len(hits):,}; unique job IDs: {len(job_ids):,}",
            f"Detail fetch failures: {len(failed):,}",
            "Raw JSON cache: data/cache/reed/ (local only, not published)",
            "Source: Reed.co.uk Jobseeker API. Jobs data courtesy of Reed.co.uk.",
        ],
    )
    print(json.dumps(summary, indent=2))
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--max-per-term", type=int, default=1000)
    ap.add_argument("--min-interval", type=float, default=0.5, help="seconds between calls")
    args = ap.parse_args()
    client = ReedClient(api_key=get_secret("REED_API_KEY"), min_interval=args.min_interval)
    collect(max_per_term=args.max_per_term, client=client)


if __name__ == "__main__":
    main()
