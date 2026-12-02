"""Metric helper tests on synthetic numbers."""

import pandas as pd
import pytest

from sponsorscope.evaluation.metrics import (
    stratified_sample,
    weighted_precision_recall,
    wilson_ci,
)


def test_wilson():
    lo, hi = wilson_ci(50, 100)
    assert lo == pytest.approx(0.404, abs=1e-3) and hi == pytest.approx(0.596, abs=1e-3)


def test_stratified_sample_floor_and_total():
    df = pd.DataFrame({"s": ["a"] * 500 + ["b"] * 30 + ["c"] * 5, "x": range(535)})
    out = stratified_sample(df, "s", 100, min_per=10)
    counts = out["s"].value_counts()
    assert counts["c"] == 5 and counts["b"] >= 10 and 95 <= len(out) <= 105


def test_weighted_pr_perfect():
    s = pd.DataFrame({"st": ["x", "x", "y", "y"], "p": [1, 1, 0, 0], "t": [1, 1, 0, 0]})
    r = weighted_precision_recall(s, "p", "t", "st", {"x": 10, "y": 90}, n_boot=50)
    assert r["precision"] == 1 and r["recall"] == 1
