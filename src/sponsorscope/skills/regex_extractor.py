"""Dictionary/regex skill extractor (method 1 of 3)."""

from __future__ import annotations

import re
from functools import lru_cache

import pandas as pd

from sponsorscope.skills.taxonomy import TAXONOMY


@lru_cache(maxsize=1)
def compiled() -> list[tuple[str, str, re.Pattern]]:
    out = []
    for group, skills in TAXONOMY.items():
        for skill, patterns in skills.items():
            alt = "|".join(f"(?:{p})" for p in patterns)
            # custom boundaries so tokens like c++, c#, .net and a/b still match
            rx = re.compile(rf"(?<![\w]){'(?:' + alt + ')'}(?![\w])", re.I)
            out.append((group, skill, rx))
    return out


def extract(text: str | None) -> list[tuple[str, str]]:
    """Return sorted (group, skill) pairs found in the text."""
    if not text:
        return []
    return sorted({(g, s) for g, s, rx in compiled() if rx.search(text)})


def skills_table(ads: pd.DataFrame, text_col: str = "description") -> pd.DataFrame:
    """Long table: job_id, skill_group, skill, method."""
    rows = [
        {"job_id": jid, "skill_group": g, "skill": s, "method": "regex"}
        for jid, text in zip(ads["job_id"], ads[text_col], strict=True)
        for g, s in extract(text)
    ]
    return pd.DataFrame(rows, columns=["job_id", "skill_group", "skill", "method"])
