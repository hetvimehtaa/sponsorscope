"""Title rule tests. Synthetic job titles."""

import pytest

from sponsorscope.ingest.titles import role_family, seniority


@pytest.mark.parametrize(
    "title,expected",
    [
        ("Graduate Data Analyst", "entry"),
        ("Junior BI Developer", "entry"),
        ("Data Analyst - Entry Level", "entry"),
        ("Trainee Business Analyst", "entry"),
        ("Senior Data Scientist", "senior"),
        ("Lead ML Engineer", "senior"),
        ("Analytics Manager", "senior"),
        ("Data Analyst", "mid"),
        ("", "mid"),
    ],
)
def test_seniority(title, expected):
    assert seniority(title) == expected


@pytest.mark.parametrize(
    "title,expected",
    [
        ("Graduate Data Scientist", "data_scientist"),
        ("Machine Learning Engineer", "ml_ai_engineer"),
        ("AI Engineer", "ml_ai_engineer"),
        ("Business Analyst", "business_analyst"),
        ("Junior Data Analyst", "data_analyst"),
        ("Power BI Analyst", "data_analyst"),
        ("Consulting Analyst", "consulting"),
        ("Data Architect", "data_analyst"),
        ("Data Governance Officer", "data_analyst"),
        ("Credit Risk Analyst", "finance_fintech"),
        ("IT Analyst", "technology_analyst"),
        ("Graduate Analyst", "other_analyst"),
        ("Retail Assistant", "other"),
        ("Email marketing exec", "other"),
    ],
)
def test_role_family(title, expected):
    assert role_family(title) == expected
