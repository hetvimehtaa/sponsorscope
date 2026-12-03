"""Analysis dataset: one row per clean ad with sponsor flag variants and skill dummies."""

from __future__ import annotations

import re

import pandas as pd

from sponsorscope.config import DB_PATH
from sponsorscope.ingest.warehouse import connect

STRICT = {"exact", "alias"}
DEFAULT = {"exact", "alias", "fuzzy", "llm_accept"}
LENIENT = DEFAULT | {"review", "llm_reject"}

LONDON = re.compile(r"(?i)\blondon\b|\bcity of london\b|\bcanary wharf\b")


def region(location: str | None, top: set[str]) -> str:
    loc = (location or "").strip()
    if LONDON.search(loc):
        return "London"
    if re.search(r"(?i)remote|work from home|home based", loc):
        return "Remote"
    return loc if loc in top else "Other UK"


def load(con=None) -> tuple[pd.DataFrame, list[str]]:
    own = con is None
    con = con or connect(DB_PATH)
    ads = con.execute(
        """
        SELECT a.job_id, a.employer_name, a.job_title, a.location, a.seniority, a.role_family,
               a.contract_type, a.full_time, a.part_time, a.salary_mid, a.salary_disclosed,
               a.is_agency, a.poster, a.date_posted, a.job_url,
               m.match_method, m.match_score, m.matched_org
        FROM ads_clean a LEFT JOIN employer_matches m USING (job_id)
        """
    ).df()
    skills = con.execute("SELECT job_id, skill FROM ad_skills").df()
    if own:
        con.close()
    # in scope = a data / analytics role family (decisions.md D4)
    ads["in_scope"] = ads["role_family"] != "other"
    ads["sponsor_strict"] = ads["match_method"].isin(STRICT)
    ads["sponsor_flag"] = ads["match_method"].isin(DEFAULT)
    ads["sponsor_lenient"] = ads["match_method"].isin(LENIENT)
    top_locs = set(
        ads.loc[~ads["location"].str.contains("London", case=False, na=False), "location"]
        .value_counts()
        .head(12)
        .index
    )
    ads["region"] = [region(x, top_locs) for x in ads["location"]]
    ads["contract_type"] = ads["contract_type"].fillna("unknown")
    dummies = (
        pd.crosstab(skills["job_id"], skills["skill"]).clip(upper=1).astype(bool)
        if not skills.empty
        else pd.DataFrame(index=pd.Index([], name="job_id"))
    )
    skill_cols = sorted(dummies.columns)
    ads = ads.merge(dummies, left_on="job_id", right_index=True, how="left")
    ads[skill_cols] = ads[skill_cols].fillna(False).astype(bool)
    return ads, skill_cols
