"""Collector tests with a fake HTTP session. Synthetic responses only; no network."""

import json

import pytest

from sponsorscope.ingest import reed_collector as rc
from tests.conftest import synthetic_reed_job


class FakeResp:
    def __init__(self, status, payload):
        self.status_code, self._payload = status, payload
        self.text = ""

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise rc.requests.HTTPError(response=self)


class FakeSession:
    """Serves 250 synthetic search results in pages, plus a details endpoint."""

    def __init__(self, total=250, fail_first=0):
        self.headers, self.auth, self.calls, self.total = {}, None, [], total
        self.fail_first = fail_first

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, dict(params or {})))
        if self.fail_first > 0:
            self.fail_first -= 1
            return FakeResp(503, {})
        if url.endswith("/search"):
            skip, take = params["resultsToSkip"], params["resultsToTake"]
            agency = params.get("postedByRecruitmentAgency") == "true"
            direct = params.get("postedByDirectEmployer") == "true"
            ids = [
                i
                for i in range(1, self.total + 1)
                if (not agency or i % 10 == 0) and (not direct or i % 10 != 0)
            ]
            page = [{"jobId": i} for i in ids[skip : skip + take]]
            return FakeResp(200, {"results": page, "totalResults": len(ids)})
        job_id = int(url.rsplit("/", 1)[1])
        if job_id == 13:
            return FakeResp(404, {})
        return FakeResp(200, synthetic_reed_job(job_id))


@pytest.fixture
def no_manifest(monkeypatch):
    monkeypatch.setattr(rc, "record", lambda *a, **k: None)


def test_collect_paginates_caches_and_resumes(tmp_path, no_manifest):
    sess = FakeSession()
    client = rc.ReedClient(api_key="SECRET-TEST-KEY", min_interval=0, session=sess)
    summary = rc.collect(
        max_per_term=1000, terms=["graduate data analyst"], cache_dir=tmp_path, client=client
    )
    assert summary["unique_job_ids"] == 250
    assert summary["agency_flagged_ids"] == 25
    assert summary["direct_flagged_ids"] == 225
    assert summary["details_failed"] == 1  # job 13 returns 404
    assert len(list((tmp_path / "jobs").glob("*.json"))) == 249
    assert json.loads((tmp_path / "agency_ids.json").read_text())[:2] == [10, 20]

    # second run: everything except the failed job comes from cache
    sess2 = FakeSession()
    client2 = rc.ReedClient(api_key="SECRET-TEST-KEY", min_interval=0, session=sess2)
    rc.collect(
        max_per_term=1000, terms=["graduate data analyst"], cache_dir=tmp_path, client=client2
    )
    assert len(sess2.calls) == 1 and sess2.calls[0][0].endswith("/jobs/13")


def test_max_per_term_caps_pages(tmp_path, no_manifest):
    sess = FakeSession(total=1000)
    client = rc.ReedClient(api_key="k", min_interval=0, session=sess)
    rows = list(rc.search_pages(client, "analyst", max_results=200, cache_dir=tmp_path))
    assert len(rows) == 200 and len(sess.calls) == 2


def test_retries_on_server_error(tmp_path, monkeypatch):
    monkeypatch.setattr(rc.ReedClient._get_once.retry, "wait", lambda *a, **k: 0)
    sess = FakeSession(fail_first=2)
    client = rc.ReedClient(api_key="k", min_interval=0, session=sess)
    assert rc.fetch_details(client, 5, cache_dir=tmp_path)["jobId"] == 5
    assert len(sess.calls) == 3


def test_key_never_in_repr():
    client = rc.ReedClient(api_key="SECRET-TEST-KEY", min_interval=0, session=FakeSession())
    assert "SECRET" not in repr(client)


def test_search_terms_cover_brief():
    terms = " | ".join(rc.SEARCH_TERMS)
    for t in [
        "graduate data analyst",
        "junior data analyst",
        "entry level data analyst",
        "business analyst",
        "data scientist",
        "machine learning engineer",
        "AI engineer",
        "fintech analyst",
        "consulting analyst",
        "technology analyst",
    ]:
        assert t in terms


def test_waits_and_resumes_after_hourly_limit(tmp_path, no_manifest):
    class Limited(FakeSession):
        def __init__(self):
            super().__init__(total=3)
            self.limited = 2

        def get(self, url, params=None, timeout=None):
            if "/jobs/" in url and self.limited > 0:
                self.limited -= 1
                self.calls.append((url, {}))
                resp = FakeResp(403, {})
                resp.text = '{"message":"You have exceeded your per-hour request limit"}'
                return resp
            return super().get(url, params, timeout)

    client = rc.ReedClient(api_key="k", min_interval=0, session=Limited())
    s = rc.collect(terms=["t"], cache_dir=tmp_path, client=client, sleep_on_limit=0)
    assert s["details_failed"] == 0 and len(list((tmp_path / "jobs").glob("*.json"))) == 3
