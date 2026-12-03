"""End-to-end runs of the Phase 4/5 analyses and LLM helpers on SYNTHETIC data only.

Everything here is generated in the test; no real ads or API calls are used.
"""

import json

import numpy as np
import pandas as pd
import pytest

from sponsorscope.analysis import pay, skills_compare, status

SKILLS = ["Python", "SQL", "Excel", "Tableau"]


def synthetic_full(n=600, seed=1):
    rng = np.random.default_rng(seed)
    sponsor = rng.random(n) < 0.45
    agency = rng.random(n) < 0.4
    df = pd.DataFrame(
        {
            "job_id": np.arange(n),
            "employer_name": [f"emp{i % 80}" for i in range(n)],
            "in_scope": True,
            "is_agency": agency,
            "poster": np.where(agency, "agency", "direct"),
            "seniority": rng.choice(["entry", "mid", "senior"], n, p=[0.3, 0.5, 0.2]),
            "role_family": rng.choice(["data_analyst", "business_analyst"], n),
            "region": rng.choice(["London", "Other UK", "Remote"], n),
            "contract_type": rng.choice(["permanent", "contract"], n),
            "full_time": rng.random(n) < 0.9,
            "sponsor_flag": sponsor,
            "sponsor_strict": sponsor & (rng.random(n) < 0.8),
            "sponsor_lenient": sponsor | (rng.random(n) < 0.05),
            "salary_disclosed": rng.random(n) < 0.7,
        }
    )
    for s in SKILLS:
        df[s] = rng.random(n) < np.where(sponsor, 0.6, 0.3)
    df["salary_mid"] = np.round(35000 * np.exp(0.15 * df["Python"] + rng.normal(0, 0.2, n)), -2)
    return df


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    df = synthetic_full()
    for mod in (skills_compare, pay):
        monkeypatch.setattr(mod, "load", lambda: (df.copy(), SKILLS))
        monkeypatch.setattr(mod, "FIG", tmp_path / "fig")
        monkeypatch.setattr(mod, "PROCESSED", tmp_path)
    monkeypatch.setattr(skills_compare, "REPORT", tmp_path / "skills.md")
    monkeypatch.setattr(pay, "REPORT", tmp_path / "pay.md")
    monkeypatch.setattr(pay, "ROOT", tmp_path)
    monkeypatch.setattr(status, "PROCESSED", tmp_path)
    (tmp_path / "phase3_summary.json").write_text(json.dumps({"final": "regex", "preliminary": 1}))
    return tmp_path


def test_skills_compare_run(sandbox):
    skills_compare.run()
    text = (sandbox / "skills.md").read_text()
    assert "Preliminary: regex skills" in text
    assert (sandbox / "fig" / "skills_prevalence_main.png").exists()


def test_pay_run_recovers_planted_premium(sandbox):
    pay.run()
    table = pd.read_csv(sandbox / "phase5_pay_associations.csv")
    py = table.loc[table["feature"] == "skill: Python"].iloc[0]
    assert 0.10 < py["pct"] < 0.22  # planted +16.2% (exp(0.15) - 1)
    assert "Preliminary" in (sandbox / "pay.md").read_text()


def test_banner_final():
    assert status.skills_banner() is not None


class FakeLLM:
    """Returns canned structured outputs, like a cached LLM (synthetic)."""

    model = "fake"
    available = True

    def __init__(self, fn):
        self.fn = fn

    def generate(self, task, prompt, schema=None):
        return schema.model_validate(self.fn(task, prompt))


def test_adjudicate_and_silver_labels():
    from sponsorscope.matching import adjudicate as adj

    pairs = [
        {"id": i, "employer": f"E{i}", "location": "X", "register_name": "R"} for i in range(3)
    ]
    fake = FakeLLM(
        lambda t, p: {"verdicts": [{"id": i, "same_organisation": i % 2 == 0} for i in range(3)]}
    )
    assert adj.adjudicate(pairs, fake) == {0: True, 1: False, 2: True}
    items = [
        {"id": i, "employer": "E", "candidates": [{"name": "A"}, {"name": "B"}]} for i in range(2)
    ]
    fake = FakeLLM(
        lambda t, p: {"picks": [{"id": 0, "match_index": 1}, {"id": 1, "match_index": 7}]}
    )
    assert adj.silver_labels(items, fake) == {0: 1, 1: None}  # out-of-range index -> None
    with pytest.raises(RuntimeError):
        adj.adjudicate(pairs, FakeLLM(lambda t, p: {"verdicts": []}))


def test_llm_extractor_with_fake_client():
    from sponsorscope.skills import llm_extractor as le

    ads = [{"job_id": 1, "job_title": "Data Analyst", "description": "Use SQL daily and Excel."}]
    fake = FakeLLM(lambda t, p: {"ads": [{"job_id": 1, "skills": ["SQL", "Not a skill"]}]})
    assert [s for _, s in le.extract(ads, fake)[1]] == ["SQL"]
    fake = FakeLLM(
        lambda t, p: {
            "ads": [
                {
                    "job_id": 1,
                    "skills": [
                        {"skill": "SQL", "quote": "use SQL daily"},
                        {"skill": "Python", "quote": "python expert"},  # quote not in ad
                    ],
                }
            ]
        }
    )
    assert [s for _, s in le.silver_annotate(ads, fake)[1]] == ["SQL"]


def test_revalidate_with_synthetic_sheets(tmp_path, monkeypatch):
    from sponsorscope.evaluation import revalidate as rv

    monkeypatch.setattr(rv, "HV", tmp_path)
    rv.main()  # no sheets yet
    assert "Sheet not created yet" in (tmp_path / "gold_results.md").read_text()
    pd.DataFrame(
        {
            "match_method": ["exact", "fuzzy", "none", "none"],
            "silver_is_sponsor": ["True", "False", "False", "True"],
            "gold_is_sponsor": ["yes", "no", "no", "yes"],
        }
    ).to_csv(tmp_path / "employer_match_gold.csv", index=False)
    pd.DataFrame(
        {"regex_skills": ["SQL; Excel", "Python"], "gold_skills": ["SQL", "Python; R"]}
    ).to_csv(tmp_path / "skills_gold.csv", index=False)
    pd.DataFrame({"correct": ["True", "False"], "gold_correct": ["yes", ""]}).to_csv(
        tmp_path / "retrieval_gold.csv", index=False
    )
    pd.DataFrame(
        {
            "faithful": ["True"],
            "citations_correct": ["True"],
            "gold_faithful": ["no"],
            "gold_citations_correct": [""],
        }
    ).to_csv(tmp_path / "judge_gold.csv", index=False)
    rv.main()
    out = (tmp_path / "gold_results.md").read_text()
    assert "Precision (gold): 50.0%" in out
    assert "| regex | 0.67 | 0.67 | 0.67 |" in out
    assert "gold_citations_correct: no gold labels" in out


def test_preflight_never_prints_secret_values(monkeypatch, capsys):
    """Network is faked; the secret is a synthetic placeholder."""
    from sponsorscope import preflight

    monkeypatch.setenv("REED_API_KEY", "synthetic-secret-value")

    class Resp:
        status_code = 401

    monkeypatch.setattr(preflight.requests, "get", lambda url, timeout: Resp())
    preflight.main()
    out = capsys.readouterr().out
    assert "synthetic-secret-value" not in out
    assert "401 = reachable" in out
