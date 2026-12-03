"""Derive seniority and role family from a job title (rule-based, documented in decisions.md)."""

from __future__ import annotations

import re

ENTRY = re.compile(
    r"(?i)\b(graduate|grad|junior|jnr|entry[- ]level|trainee|intern(?:ship)?|"
    r"apprentice(?:ship)?|placement|early careers?)\b"
)
SENIOR = re.compile(
    r"(?i)\b(senior|snr|sr|lead|principal|head|manager|director|staff|chief|vp|"
    r"vice president|architect|partner)\b"
)

ROLE_RULES: list[tuple[str, re.Pattern]] = [
    ("data_scientist", re.compile(r"(?i)data scien")),
    (
        "ml_ai_engineer",
        re.compile(
            r"(?i)machine learning|\bml\b|\bai\b|artificial intelligence|mlops|\bllm|deep learning|"
            r"computer vision|\bnlp\b"
        ),
    ),
    ("business_analyst", re.compile(r"(?i)business (?:systems )?analy|process analy")),
    (
        "data_analyst",
        re.compile(
            r"(?i)data analy|insights? analy|\bbi\b|business intelligence|reporting analy|"
            r"analytics|data engineer|mi analy|management information|data architect|databricks|"
            r"data (?:platform|governance|quality|management|officer|manager|specialist|"
            r"steward|modell?er)|statistician|econometric"
        ),
    ),
    ("consulting", re.compile(r"(?i)consult")),
    (
        "finance_fintech",
        re.compile(
            r"(?i)fintech|financ|investment|credit|risk analy|quant|actuar|pricing analy|"
            r"commercial analy"
        ),
    ),
    (
        "technology_analyst",
        re.compile(
            r"(?i)technology analy|\bit analy|systems? analy|technical analy|cyber|software"
        ),
    ),
    ("other_analyst", re.compile(r"(?i)analy")),
]

SENIORITY_LEVELS = ["entry", "mid", "senior"]
ROLE_FAMILIES = [name for name, _ in ROLE_RULES] + ["other"]


def seniority(title: str | None) -> str:
    t = title or ""
    if ENTRY.search(t):
        return "entry"
    if SENIOR.search(t):
        return "senior"
    return "mid"


def role_family(title: str | None) -> str:
    t = title or ""
    for name, rx in ROLE_RULES:
        if rx.search(t):
            return name
    return "other"
