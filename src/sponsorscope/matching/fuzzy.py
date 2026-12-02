"""Blocked rapidfuzz matching of ad employers to the sponsor register.

match_method values:
  exact  - normalised names identical
  fuzzy  - best score >= accept_threshold
  review - review_threshold <= score < accept_threshold (to be adjudicated later; not a match yet)
  none   - no candidate scored above review_threshold
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

import pandas as pd
from rapidfuzz import fuzz, process

from sponsorscope.matching.normalise import block_key, name_variants, normalise_name

ACCEPT_THRESHOLD = 92.0
REVIEW_THRESHOLD = 80.0


@dataclass
class RegisterIndex:
    names: list[str]  # normalised variant
    orgs: list[str]  # original organisation name per variant
    towns: list[str | None]
    blocks: dict[str, list[int]]
    exact: dict[str, list[int]]

    @classmethod
    def build(cls, register: pd.DataFrame) -> RegisterIndex:
        names, orgs, towns = [], [], []
        blocks: dict[str, list[int]] = defaultdict(list)
        exact: dict[str, list[int]] = defaultdict(list)
        for org, town in zip(register["organisation_name"], register["town"], strict=True):
            for v in name_variants(org):
                i = len(names)
                names.append(v)
                orgs.append(org)
                towns.append(town)
                blocks[block_key(v)].append(i)
                exact[v].append(i)
        return cls(names, orgs, towns, dict(blocks), dict(exact))


def _pick_by_town(idx: RegisterIndex, cands: list[int], location: str | None) -> int:
    loc = (location or "").lower()
    for i in cands:
        town = (idx.towns[i] or "").lower()
        if town and town in loc:
            return i
    return cands[0]


def score(a: str, b: str, **_: object) -> float:
    """Conservative combined score: token_sort_ratio, capped by a plain ratio floor.

    token_set_ratio is avoided because it scores 100 for any subset (e.g. 'bank' vs
    'bank of x'), which inflates false positives for short names.
    """
    return min(fuzz.token_sort_ratio(a, b), fuzz.ratio(a, b) + 15)


def match_one(
    employer: str,
    location: str | None,
    idx: RegisterIndex,
    accept: float = ACCEPT_THRESHOLD,
    review: float = REVIEW_THRESHOLD,
) -> dict:
    norm = normalise_name(employer)
    base = {"employer_norm": norm, "matched_org": None, "matched_town": None,
            "match_score": 0.0, "match_method": "none"}  # fmt: skip
    if not norm:
        return base
    if norm in idx.exact:
        i = _pick_by_town(idx, idx.exact[norm], location)
        return {**base, "matched_org": idx.orgs[i], "matched_town": idx.towns[i],
                "match_score": 100.0, "match_method": "exact"}  # fmt: skip
    cands = idx.blocks.get(block_key(norm), [])
    if not cands:
        return base
    choices = {i: idx.names[i] for i in cands}
    best = process.extractOne(norm, choices, scorer=score, score_cutoff=review)
    if best is None:
        return base
    _, s, i = best
    method = "fuzzy" if s >= accept else "review"
    return {**base, "matched_org": idx.orgs[i], "matched_town": idx.towns[i],
            "match_score": float(s), "match_method": method}  # fmt: skip


def match_employers(
    ads: pd.DataFrame,
    register: pd.DataFrame,
    accept: float = ACCEPT_THRESHOLD,
    review: float = REVIEW_THRESHOLD,
) -> pd.DataFrame:
    """Match each distinct (employer, location) once and return one row per ad."""
    idx = RegisterIndex.build(register)
    pairs = ads[["employer_name", "location"]].drop_duplicates()
    rows = [
        {"employer_name": e, "location": loc, **match_one(e, loc, idx, accept, review)}
        for e, loc in pairs.itertuples(index=False)
    ]
    m = ads[["job_id", "employer_name", "location"]].merge(
        pd.DataFrame(rows), on=["employer_name", "location"], how="left"
    )
    m["sponsor_flag"] = m["match_method"].isin(["exact", "fuzzy"])
    return m
