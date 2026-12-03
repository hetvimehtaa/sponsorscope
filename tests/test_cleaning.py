"""Unit tests for ad cleaning. Synthetic data only."""

import pandas as pd

from sponsorscope.ingest.cleaning import clean_ads, clean_salary, is_agency, strip_html
from sponsorscope.ingest.schemas import ads_clean_schema
from tests.conftest import synthetic_reed_job


def test_salary_annual_ok():
    s = clean_salary(28000, 32000, "per annum")
    assert s["salary_disclosed"] and s["salary_mid"] == 30000 and s["salary_reason"] == "ok"


def test_salary_hourly_and_daily_dropped():
    assert clean_salary(25000, 30000, "per hour")["salary_reason"] == "rate_per_hour"
    assert not clean_salary(100000, 120000, "per day")["salary_disclosed"]


def test_salary_implausible_and_missing():
    assert clean_salary(500, 900, "per annum")["salary_reason"] == "implausible"
    assert clean_salary(None, 0, "per annum")["salary_reason"] == "missing"
    assert clean_salary(30000, 32000, "per annum", "EUR")["salary_reason"] == "non_gbp"


def test_salary_single_bound_and_swapped():
    s = clean_salary(None, 35000, "per annum")
    assert s["salary_min"] == s["salary_max"] == 35000
    s = clean_salary(40000, 30000, None)
    assert (s["salary_min"], s["salary_max"]) == (30000, 40000)


def test_strip_html():
    assert strip_html("<p>A &amp; B</p><br/>C") == "A & B C"


def test_agency_flag():
    assert is_agency("Anyone", 7, {7}) == (True, "reed_api_filter")
    assert is_agency("Hays Recruitment", 8, set()) == (True, "name_pattern")
    assert is_agency("Acme Analytics", 9, set()) == (False, "none")


def test_clean_ads_dedup_and_schema():
    raw = pd.DataFrame(
        [
            synthetic_reed_job(1),
            synthetic_reed_job(1),  # same job ID twice
            {
                **synthetic_reed_job(2),
                "jobDescription": synthetic_reed_job(3)["jobDescription"],
                "employerName": "Synthetic Employer 3 Ltd",
                "datePosted": "05/11/2026",
            },
            synthetic_reed_job(3),  # identical content to job 2 -> repost
            synthetic_reed_job(4, salaryType="per hour", yearlyMinimumSalary=20000),
            synthetic_reed_job(
                5,
                employerName="Best Recruitment Ltd",
                jobDescription="Email jo@example.com or call 07700 900123",
            ),
        ]
    )
    clean, dup = clean_ads(raw, api_agency_ids=set())
    assert dup == {"dup_job_id": 1, "dup_content": 1}
    assert set(clean["job_id"]) == {1, 3, 4, 5}  # job 3 posted earlier than repost 2
    ads_clean_schema.validate(clean)
    row4 = clean.set_index("job_id").loc[4]
    assert not row4["salary_disclosed"]
    row5 = clean.set_index("job_id").loc[5]
    assert row5["is_agency"]
    assert "jo@example.com" not in row5["description"] and "[PHONE]" in row5["description"]


def test_poster_type_with_direct_ids():
    from sponsorscope.ingest.cleaning import poster_type

    assert poster_type("Acme", 1, {2}, {1}) == ("direct", "reed_api_filter")
    assert poster_type("Acme", 2, {2}, {1}) == ("agency", "reed_api_filter")
    assert poster_type("Acme", 3, {2}, {1}) == ("unknown", "none")
    assert poster_type("Acme Recruitment", 1, set(), {1}) == ("agency", "name_pattern")


def test_missing_fields_become_none():
    raw = pd.DataFrame([synthetic_reed_job(1), {"jobId": 2, "jobTitle": "Data Analyst"}])
    clean, _ = clean_ads(raw, set())
    row = clean.set_index("job_id").loc[2]
    assert row["description"] == "" and not row["salary_disclosed"]


def test_job_board_is_agency():
    from sponsorscope.ingest.cleaning import poster_type

    assert poster_type("eFinancialCareers", 1, set(), {1}) == ("agency", "job_board")
