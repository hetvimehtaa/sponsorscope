"""Phase 4/5 helper tests on SYNTHETIC data."""

import numpy as np
import pandas as pd

from sponsorscope.analysis.data import region
from sponsorscope.analysis.pay import design
from sponsorscope.analysis.skills_compare import cohens_h, compare


def synthetic_ads(n=400, seed=0):
    rng = np.random.default_rng(seed)
    sponsor = rng.random(n) < 0.4
    return pd.DataFrame(
        {
            "employer_name": [f"emp{i % 60}" for i in range(n)],
            "sponsor_flag": sponsor,
            "Python": np.where(sponsor, rng.random(n) < 0.7, rng.random(n) < 0.3),
            "Excel": rng.random(n) < 0.5,
            "role_family": rng.choice(["data_analyst", "business_analyst"], n),
            "seniority": rng.choice(["entry", "mid"], n),
            "region": rng.choice(["London", "Other UK"], n),
            "contract_type": "Permanent",
            "full_time": True,
            "is_agency": False,
        }
    )


def test_compare_detects_planted_difference():
    out = compare(synthetic_ads(), ["Python", "Excel"]).set_index("skill")
    assert out.loc["Python", "diff"] > 0.3 and out.loc["Python", "q_bh"] < 0.05
    assert out.loc["Excel", "diff_lo"] < 0 < out.loc["Excel", "diff_hi"]


def test_cohens_h_sign():
    assert cohens_h(0.7, 0.3) > 0 > cohens_h(0.3, 0.7)


def test_region():
    assert region("City of London", set()) == "London"
    assert region("Leeds", {"Leeds"}) == "Leeds" and region("Hull", {"Leeds"}) == "Other UK"


def test_design_columns():
    X = design(synthetic_ads(50), ["Python"])
    assert {"sponsor_flag", "full_time", "skill: Python"} <= set(X.columns)
