"""Blocked rapidfuzz matching of ad employers to the sponsor register.

match_method values (before LLM adjudication):
  exact  - normalised names identical
  alias  - known brand acronym mapped to its registered name (see normalise.ALIASES)
  fuzzy  - best blocked fuzzy score >= accept threshold
  review - fuzzy score in [review, accept), or the distinctive "core" names are identical
           (e.g. "Barclays" vs "Barclays Bank PLC"); needs adjudication, NOT a match yet
  none   - no candidate
After adjudication (matching/adjudicate.py) review rows become llm_accept or llm_reject.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

import pandas as pd
from rapidfuzz import fuzz, process

from sponsorscope.matching.normalise import (
    ALIASES,
    block_key,
    core_name,
    name_variants,
    normalise_name,
)

ACCEPT_THRESHOLD = 92.0
REVIEW_THRESHOLD = 80.0
ACCEPTED_METHODS = {"exact", "alias", "fuzzy", "llm_accept"}


@dataclass
class RegisterIndex:
    names: list[str]  # normalised variant
    orgs: list[str]  # original organisation name per variant
    towns: list[str | None]
    blocks: dict[str, list[int]]
    exact: dict[str, list[int]]
    core: dict[str, list[int]]

    @classmethod
    def build(cls, register: pd.DataFrame) -> RegisterIndex:
        names, orgs, towns = [], [], []
        blocks: dict[str, list[int]] = defaultdict(list)
        exact: dict[str, list[int]] = defaultdict(list)
        core: dict[str, list[int]] = defaultdict(list)
        for org, town in zip(register["organisation_name"], register["town"], strict=True):
            for v in name_variants(org):
                i = len(names)
                names.append(v)
                orgs.append(org)
                towns.append(town)
                blocks[block_key(v)].append(i)
                exact[v].append(i)
                if c := core_name(v):
                    core[c].append(i)
        return cls(names, orgs, towns, dict(blocks), dict(exact), dict(core))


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


def _result(idx: RegisterIndex, i: int, s: float, method: str, norm: str) -> dict:
    return {
        "employer_norm": norm,
        "matched_org": idx.orgs[i],
        "matched_town": idx.towns[i],
        "match_score": float(s),
        "match_method": method,
    }


def match_one(
    employer: str,
    location: str | None,
    idx: RegisterIndex,
    accept: float = ACCEPT_THRESHOLD,
    review: float = REVIEW_THRESHOLD,
) -> dict:
    norm = normalise_name(employer)
    base = {
        "employer_norm": norm,
        "matched_org": None,
        "matched_town": None,
        "match_score": 0.0,
        "match_method": "none",
    }
    if not norm:
        return base
    if norm in idx.exact:
        return _result(idx, _pick_by_town(idx, idx.exact[norm], location), 100, "exact", norm)
    alias = ALIASES.get(norm)
    if alias and alias in idx.exact:
        return _result(idx, _pick_by_town(idx, idx.exact[alias], location), 100, "alias", norm)
    best = None
    cands = idx.blocks.get(block_key(norm), [])
    if cands:
        choices = {i: idx.names[i] for i in cands}
        best = process.extractOne(norm, choices, scorer=score, score_cutoff=review)
    if best is not None and best[1] >= accept:
        return _result(idx, best[2], best[1], "fuzzy", norm)
    core = core_name(norm)
    if core and core in idx.core:
        i = _pick_by_town(idx, idx.core[core], location)
        s = (
            best[1]
            if best is not None and idx.orgs[best[2]] == idx.orgs[i]
            else score(norm, idx.names[i])
        )
        return _result(idx, i, s, "review", norm)
    if best is not None:
        return _result(idx, best[2], best[1], "review", norm)
    return base


def match_employers(
    ads: pd.DataFrame,
    register: pd.DataFrame,
    accept: float = ACCEPT_THRESHOLD,
    review: float = REVIEW_THRESHOLD,
    idx: RegisterIndex | None = None,
) -> pd.DataFrame:
    """Match each distinct (employer, location) once and return one row per ad."""
    idx = idx or RegisterIndex.build(register)
    pairs = ads[["employer_name", "location"]].drop_duplicates()
    rows = [
        {"employer_name": e, "location": loc, **match_one(e, loc, idx, accept, review)}
        for e, loc in pairs.itertuples(index=False)
    ]
    m = ads[["job_id", "employer_name", "location"]].merge(
        pd.DataFrame(rows), on=["employer_name", "location"], how="left"
    )
    m["sponsor_flag"] = m["match_method"].isin(ACCEPTED_METHODS)
    return m


def top_candidates(norm: str, idx: RegisterIndex, k: int = 3) -> list[tuple[str, str, float]]:
    """Top-k register candidates for silver labelling: union of the first-token block, the
    core-name index and a global token_sort_ratio search, ranked by the matcher's score."""
    if not norm:
        return []
    pool: set[int] = set()
    block = idx.blocks.get(block_key(norm), [])
    if block:
        choices = {i: idx.names[i] for i in block}
        pool.update(i for _, _, i in process.extract(norm, choices, scorer=score, limit=k * 3))
    pool.update(idx.core.get(core_name(norm), [])[: k * 3])
    pool.update(
        i for _, _, i in process.extract(norm, idx.names, scorer=fuzz.token_sort_ratio, limit=k * 3)
    )
    ranked = sorted(pool, key=lambda i: -score(norm, idx.names[i]))
    out, seen = [], set()
    for i in ranked:
        if idx.orgs[i] in seen:
            continue
        seen.add(idx.orgs[i])
        out.append((idx.orgs[i], idx.towns[i], round(float(score(norm, idx.names[i])), 1)))
        if len(out) == k:
            break
    return out
