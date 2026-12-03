"""Warehouse tests on synthetic cache files and a synthetic register CSV."""

import json

from sponsorscope.ingest import register as reg
from sponsorscope.ingest.warehouse import connect, load_ads, load_register
from tests.conftest import synthetic_reed_job


def test_load_register_and_ads(tmp_path):
    csv = tmp_path / "reg.csv"
    csv.write_text(
        "Organisation Name,Town/City,County,Type & Rating,Route\n"
        " Acme Analytics Limited,London,,Worker (A rating),Skilled Worker\n"
        "Blue Fox LLP,Leeds,West Yorkshire,Worker (A rating),Skilled Worker\n"
    )
    cache = tmp_path / "reed"
    (cache / "jobs").mkdir(parents=True)
    for i in (1, 2):
        (cache / "jobs" / f"{i}.json").write_text(json.dumps(synthetic_reed_job(i)))
    (cache / "agency_ids.json").write_text("[2]")
    (cache / "search_hits.json").write_text(json.dumps([{"term": "t", "jobId": 1}]))

    con = connect(tmp_path / "t.duckdb")
    assert load_register(con, csv) == 2
    assert (
        con.execute("SELECT organisation_name FROM sponsor_register LIMIT 1").fetchall()[0][0]
        == "Acme Analytics Limited"
    )
    stats = load_ads(con, cache)
    assert stats == {
        "raw_ads": 2,
        "empty_records": 0,
        "clean_ads": 2,
        "dup_job_id": 0,
        "dup_content": 0,
    }
    assert con.execute("SELECT count(*) FROM ads_clean WHERE is_agency").fetchall()[0][0] == 1


def test_find_csv_attachment():
    content = {
        "details": {
            "attachments": [
                {"title": "Guidance", "url": "https://x/guide.pdf"},
                {
                    "title": "Register of Worker and Temporary Worker licensed sponsors",
                    "url": "https://x/Register_-_2026-12-02.csv",
                },
            ]
        }
    }
    att = reg.find_csv_attachment(content)
    assert reg.register_date_from_url(att["url"]) == "2026-12-02"


def test_quality_report_on_synthetic_warehouse(tmp_path, monkeypatch):
    """Data-quality report built from two synthetic ads."""
    from sponsorscope.ingest import quality

    cache = tmp_path / "reed"
    (cache / "jobs").mkdir(parents=True)
    for i in (1, 2):
        (cache / "jobs" / f"{i}.json").write_text(json.dumps(synthetic_reed_job(i)))
    (cache / "agency_ids.json").write_text("[2]")
    (cache / "search_hits.json").write_text(json.dumps([{"term": "t", "jobId": 1}]))
    csv = tmp_path / "reg.csv"
    csv.write_text(
        "Organisation Name,Town/City,County,Type & Rating,Route\n"
        "Acme Analytics Limited,London,,Worker (A rating),Skilled Worker\n"
    )
    db = tmp_path / "q.duckdb"
    con = connect(db)
    load_register(con, csv)
    load_ads(con, cache)
    con.close()
    monkeypatch.setattr(quality, "DB_PATH", db)
    text = quality.build_report()
    assert "Who posted the ad" in text
