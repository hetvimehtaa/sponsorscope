"""Phase 3 evaluation helpers on synthetic labels (no model download, no network)."""

import numpy as np

from sponsorscope.skills.embedding_extractor import extract_from_sims, segments
from sponsorscope.skills.llm_extractor import _valid
from sponsorscope.skills.pipeline import prf, tune_threshold


def test_prf_counts():
    pred = {1: [("languages", "Python"), ("languages", "SQL")], 2: []}
    gold = {1: [("languages", "Python")], 2: [("bi_tools", "Excel")]}
    r = prf(pred, gold, [1, 2])
    assert (r["tp"], r["fp"], r["fn"]) == (1, 1, 1) and r["f1"] == 0.5
    assert prf(pred, gold, [1, 2], group="bi_tools")["fn"] == 1


def test_segments_and_threshold():
    assert len(segments("Use Python daily. Build dashboards in Power BI; present findings.")) == 3
    skills = [("languages", "Python"), ("bi_tools", "Excel")]
    sims = np.array([[0.8, 0.3], [0.4, 0.75]] * 10)
    gold = {i: [skills[i % 2]] for i in range(20)}
    thr, held, folds = tune_threshold(sims, skills, gold, list(range(20)))
    assert 0.4 < thr <= 0.75 and all(held[i] == gold[i] for i in range(20))
    assert extract_from_sims(sims[:1], skills, 0.7) == [[("languages", "Python")]]


def test_llm_names_validated_against_taxonomy():
    assert _valid(["Python", "Made-up Skill", "Python"]) == [("languages", "Python")]
