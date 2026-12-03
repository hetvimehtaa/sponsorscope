"""Pure cleaning functions for Reed ads: salary, HTML, agency flag, deduplication."""

from __future__ import annotations

import hashlib
import html
import math
import re

import pandas as pd

from sponsorscope.guardrails.pii import redact
from sponsorscope.ingest.titles import role_family, seniority

SALARY_MIN_PLAUSIBLE = 10_000  # GBP per year
SALARY_MAX_PLAUSIBLE = 300_000
ANNUAL_TYPES = {"per annum", "annual", "per year", "yearly"}

AGENCY_NAME_PATTERN = re.compile(
    r"(?i)\b(recruit\w*|resourcing|staffing|talent (?:solutions|acquisition)|"
    r"search (?:and|&) selection|personnel|employment agency|appointments|headhunt\w*)\b"
)

# Job boards that repost other employers' ads under their own name (decision D5)
JOB_BOARDS = {"efinancialcareers"}

TAG = re.compile(r"<[^>]+>")
WS = re.compile(r"\s+")


def strip_html(text: str | None) -> str:
    if not text:
        return ""
    text = re.sub(r"(?i)<\s*(br|/p|/li|/div)\s*/?>", "\n", text)
    text = html.unescape(TAG.sub(" ", text))
    return WS.sub(" ", text).strip()


def _num(x) -> float | None:
    if x is None:
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) or v <= 0 else v


def clean_salary(
    yearly_min, yearly_max, salary_type: str | None, currency: str | None = "GBP"
) -> dict:
    """Return salary_min, salary_max, salary_mid (GBP/yr), salary_disclosed and a reason.

    Rules: use Reed's yearly fields; drop ads paid per hour or per day; drop non-GBP;
    drop values outside [SALARY_MIN_PLAUSIBLE, SALARY_MAX_PLAUSIBLE]; if only one bound
    is present use it for both.
    """
    lo, hi = _num(yearly_min), _num(yearly_max)
    stype = (salary_type or "").strip().lower()
    out = {"salary_min": None, "salary_max": None, "salary_mid": None, "salary_disclosed": False}
    if lo is None and hi is None:
        return {**out, "salary_reason": "missing"}
    if currency and currency.upper() != "GBP":
        return {**out, "salary_reason": "non_gbp"}
    if stype and stype not in ANNUAL_TYPES:
        return {**out, "salary_reason": f"rate_{stype.replace(' ', '_')}"}
    lo = lo if lo is not None else hi
    hi = hi if hi is not None else lo
    if lo > hi:
        lo, hi = hi, lo
    if lo < SALARY_MIN_PLAUSIBLE or hi > SALARY_MAX_PLAUSIBLE:
        return {**out, "salary_reason": "implausible"}
    return {
        "salary_min": lo,
        "salary_max": hi,
        "salary_mid": (lo + hi) / 2,
        "salary_disclosed": True,
        "salary_reason": "ok",
    }


def poster_type(
    employer_name: str | None,
    job_id: int,
    api_agency_ids: set[int],
    api_direct_ids: set[int] | None = None,
) -> tuple[str, str]:
    """Return (poster, source): poster is 'direct', 'agency' or 'unknown'.

    Reed's search filters are authoritative. With direct IDs available, an ad in neither
    filtered list is 'unknown' (its term hit the result cap) unless the name looks like an agency.
    """
    if employer_name and employer_name.strip().lower() in JOB_BOARDS:
        return "agency", "job_board"
    if job_id in api_agency_ids:
        return "agency", "reed_api_filter"
    if api_direct_ids is not None and job_id in api_direct_ids:
        if employer_name and AGENCY_NAME_PATTERN.search(employer_name):
            return "agency", "name_pattern"
        return "direct", "reed_api_filter"
    if employer_name and AGENCY_NAME_PATTERN.search(employer_name):
        return "agency", "name_pattern"
    return ("unknown", "none") if api_direct_ids is not None else ("direct", "none")


def is_agency(employer_name: str | None, job_id: int, api_agency_ids: set[int]) -> tuple[bool, str]:
    poster, src = poster_type(employer_name, job_id, api_agency_ids)
    return poster == "agency", src


def normalise_text_key(text: str | None) -> str:
    return WS.sub(" ", re.sub(r"[^a-z0-9 ]", " ", (text or "").lower())).strip()


def content_hash(employer: str, title: str, location: str, description: str) -> str:
    key = "|".join(normalise_text_key(x) for x in (employer, title, location, description))
    return hashlib.sha1(key.encode()).hexdigest()


def deduplicate(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Drop repeated job IDs, then re-posts with identical employer/title/location/text."""
    n0 = len(df)
    df = df.drop_duplicates("job_id")
    n_id = n0 - len(df)
    df = df.sort_values(["date_posted", "job_id"]).drop_duplicates("content_hash", keep="first")
    n_content = n0 - n_id - len(df)
    return df.reset_index(drop=True), {"dup_job_id": n_id, "dup_content": n_content}


def clean_ads(
    raw: pd.DataFrame, api_agency_ids: set[int], api_direct_ids: set[int] | None = None
) -> tuple[pd.DataFrame, dict]:
    """Turn raw Reed detail records (one row per API response) into the clean ads table."""
    rows = []
    # fields missing from some API responses arrive as NaN; normalise them to None
    raw = raw.astype(object).where(raw.notna(), None)
    for r in raw.to_dict("records"):
        desc = strip_html(r.get("jobDescription"))
        sal = clean_salary(
            r.get("yearlyMinimumSalary"),
            r.get("yearlyMaximumSalary"),
            r.get("salaryType"),
            r.get("currency") or "GBP",
        )
        poster, agency_src = poster_type(
            r.get("employerName"), int(r["jobId"]), api_agency_ids, api_direct_ids
        )
        rows.append(
            {
                "job_id": int(r["jobId"]),
                "employer_id": r.get("employerId"),
                "employer_name": html.unescape(r.get("employerName") or "").strip(),
                "job_title": html.unescape(r.get("jobTitle") or "").strip(),
                "seniority": seniority(r.get("jobTitle")),
                "role_family": role_family(r.get("jobTitle")),
                "location": (r.get("locationName") or "").strip(),
                "date_posted": pd.to_datetime(r.get("datePosted"), dayfirst=True, errors="coerce"),
                "expiration_date": pd.to_datetime(
                    r.get("expirationDate"), dayfirst=True, errors="coerce"
                ),
                "contract_type": (r.get("contractType") or "").strip() or None,
                "full_time": bool(r.get("fullTime")),
                "part_time": bool(r.get("partTime")),
                "salary_type": r.get("salaryType"),
                "salary_text": r.get("salary"),
                **sal,
                "poster": poster,
                # anything not confirmed as a direct employer is kept out of the main analysis
                "is_agency": poster != "direct",
                "agency_source": agency_src,
                "job_url": r.get("jobUrl"),
                "description": redact(desc),
                "content_hash": content_hash(
                    r.get("employerName") or "",
                    r.get("jobTitle") or "",
                    r.get("locationName") or "",
                    desc,
                ),
            }
        )
    df = pd.DataFrame(rows)
    return deduplicate(df)
