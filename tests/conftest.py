"""Shared fixtures. ALL DATA IN THIS FOLDER IS SYNTHETIC, written by hand for unit tests;
none of it comes from Reed or the Home Office."""

from __future__ import annotations

import pandas as pd
import pytest


def synthetic_reed_job(job_id: int, **over) -> dict:
    """A synthetic Reed /jobs/{id} response (field names follow the Reed API)."""
    base = {
        "jobId": job_id,
        "employerId": 1000 + job_id,
        "employerName": f"Synthetic Employer {job_id} Ltd",
        "jobTitle": "Graduate Data Analyst",
        "locationName": "London",
        "minimumSalary": 28000.0,
        "maximumSalary": 32000.0,
        "yearlyMinimumSalary": 28000.0,
        "yearlyMaximumSalary": 32000.0,
        "currency": "GBP",
        "salaryType": "per annum",
        "salary": "£28,000 - £32,000 per annum",
        "datePosted": "01/11/2026",
        "expirationDate": "13/12/2026",
        "contractType": "Permanent",
        "fullTime": True,
        "partTime": False,
        "jobUrl": f"https://www.reed.co.uk/jobs/synthetic/{job_id}",
        "jobDescription": f"<p>Synthetic ad {job_id}. Use <b>Python</b> and SQL.</p>",
    }
    base.update(over)
    return base


@pytest.fixture
def synthetic_register() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "organisation_name": [
                "Acme Analytics Limited",
                "Northwind Traders PLC",
                "Blue Fox Consulting LLP",
                "Contoso Group Ltd t/a Contoso Data",
                "Acme Holdings Ltd",
            ],
            "town": ["London", "Leeds", "Manchester", "Bristol", "Glasgow"],
            "county": [None] * 5,
            "type_rating": ["Worker (A rating)"] * 5,
            "route": ["Skilled Worker"] * 5,
        }
    )
