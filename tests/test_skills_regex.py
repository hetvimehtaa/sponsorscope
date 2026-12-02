"""Regex extractor tests on synthetic ad snippets."""

import pandas as pd

from sponsorscope.skills.regex_extractor import extract, skills_table
from sponsorscope.skills.taxonomy import TAXONOMY


def skills(text):
    return {s for _, s in extract(text)}


def test_taxonomy_groups():
    assert set(TAXONOMY) == {
        "languages",
        "bi_tools",
        "cloud_data",
        "ml_ai",
        "statistics",
        "domain",
        "soft_skills",
    }


def test_core_skills():
    found = skills("Strong SQL and Python; Power BI or Tableau; AWS; machine learning.")
    assert {"SQL", "Python", "Power BI", "Tableau", "AWS", "Machine learning"} <= found


def test_r_language_needs_context():
    assert "R" in skills("Experience in Python, R and SQL")
    assert "R" in skills("Proficient in R programming")
    assert "R" not in skills("Report to the R&D lead. R. Jones will train you.")


def test_symbol_skills_and_false_friends():
    assert {"C++/C#", "A/B testing"} <= skills("C++ or C# and A/B testing")
    assert "Java" not in skills("JavaScript developer")
    assert "Spark" in skills("PySpark on Databricks")
    assert "SAS" not in skills("sas is not uppercase here")


def test_skills_table_shape():
    ads = pd.DataFrame({"job_id": [1, 2], "description": ["Python and Excel", ""]})
    t = skills_table(ads)
    assert set(t["skill"]) == {"Python", "Excel"} and set(t["job_id"]) == {1}
