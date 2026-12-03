"""Phase 2 pipeline: match ad employers to the sponsor register, adjudicate the review band
with the LLM (silver), estimate precision/recall on a silver sample, write the gold sheet and
docs/match_report.md, and store employer_matches in DuckDB.

Run: python -m sponsorscope.matching.pipeline
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pandas as pd

from sponsorscope.config import DB_PATH, DOCS
from sponsorscope.evaluation.metrics import stratified_sample, weighted_precision_recall
from sponsorscope.ingest.warehouse import connect
from sponsorscope.llm import SKIP_NOTE, LLMClient, LLMUnavailable
from sponsorscope.matching.adjudicate import adjudicate, silver_labels
from sponsorscope.matching.fuzzy import (
    ACCEPT_THRESHOLD,
    ACCEPTED_METHODS,
    REVIEW_THRESHOLD,
    RegisterIndex,
    match_one,
    top_candidates,
)

GOLD_SHEET = DOCS / "human_validation" / "employer_match_gold.csv"
REPORT = DOCS / "match_report.md"
SILVER_N = 100


def match_pairs(pairs: pd.DataFrame, idx: RegisterIndex) -> pd.DataFrame:
    rows = [
        {"employer_name": e, "location": loc, **match_one(e, loc, idx)}
        for e, loc in pairs[["employer_name", "location"]].itertuples(index=False)
    ]
    return pd.DataFrame(rows)


def run_adjudication(pm: pd.DataFrame, client: LLMClient) -> tuple[pd.DataFrame, str]:
    review = pm[pm["match_method"] == "review"].reset_index()
    if review.empty:
        return pm, "no review-band pairs"
    items = [
        {
            "id": int(r["index"]),
            "employer": r["employer_name"],
            "location": r["location"],
            "register_name": r["matched_org"],
            "register_town": r["matched_town"],
        }
        for _, r in review.iterrows()
    ]
    try:
        verdicts = adjudicate(items, client)
    except LLMUnavailable:
        return pm, SKIP_NOTE
    pm = pm.copy()
    for i, same in verdicts.items():
        pm.loc[i, "match_method"] = "llm_accept" if same else "llm_reject"
    return pm, f"adjudicated {len(verdicts)} review-band pairs with {client.model} (silver)"


def build_silver(pm: pd.DataFrame, idx: RegisterIndex, client: LLMClient) -> pd.DataFrame | None:
    sample = stratified_sample(pm, "match_method", SILVER_N, min_per=10).copy()
    sample["sample_id"] = range(1, len(sample) + 1)
    sample["candidates"] = [top_candidates(n, idx, k=5) for n in sample["employer_norm"]]
    items = [
        {
            "id": int(r.sample_id),
            "employer": r.employer_name,
            "location": r.location,
            "candidates": [{"name": c[0], "town": c[1]} for c in r.candidates],
        }
        for r in sample.itertuples()
    ]
    try:
        picks = silver_labels(items, client)
    except LLMUnavailable:
        return None
    sample["silver_index"] = sample["sample_id"].map(picks)
    sample["silver_org"] = [
        c[int(i)][0] if pd.notna(i) else None
        for c, i in zip(sample["candidates"], sample["silver_index"], strict=True)
    ]
    sample["silver_is_sponsor"] = sample["silver_org"].notna()
    sample["pred_is_sponsor"] = sample["match_method"].isin(ACCEPTED_METHODS)
    return sample


def write_gold_sheet(sample: pd.DataFrame) -> None:
    GOLD_SHEET.parent.mkdir(parents=True, exist_ok=True)
    out = pd.DataFrame(
        {
            "sample_id": sample["sample_id"],
            "stratum": sample["match_method"],
            "employer_name": sample["employer_name"],
            "location": sample["location"],
            "matched_org": sample["matched_org"],
            "match_method": sample["match_method"],
            "match_score": sample["match_score"].round(1),
            "candidates": [
                " | ".join(f"[{i}] {c[0]} ({c[1]})" for i, c in enumerate(cs))
                for cs in sample["candidates"]
            ],
            "silver_is_sponsor": sample["silver_is_sponsor"],
            "silver_org": sample["silver_org"],
            "gold_is_sponsor": "",  # fill: yes / no
            "gold_org": "",  # optional: correct register name if known
            "notes": "",
        }
    )
    out.to_csv(GOLD_SHEET, index=False)


def _recall_bound(pm: pd.DataFrame, sample: pd.DataFrame, metrics: dict) -> list[str]:
    """When no silver sponsors turn up among sampled unmatched pairs, the bootstrap CI for
    recall collapses to 100%. Report a conservative bound from the Wilson upper limit instead."""
    none_s = sample[sample["match_method"] == "none"]
    k = int(none_s["silver_is_sponsor"].sum())
    if k > 0 or none_s.empty:
        return []
    from sponsorscope.evaluation.metrics import wilson_ci

    upper = wilson_ci(0, len(none_s))[1]
    n_none = int((pm["match_method"] == "none").sum())
    flagged = int(pm["match_method"].isin(ACCEPTED_METHODS).sum())
    tp = flagged * metrics["precision"]
    low = tp / (tp + upper * n_none)
    return [
        f"- Caution: 0 of {len(none_s)} sampled unmatched pairs were silver sponsors, so the "
        f"bootstrap interval for recall is degenerate. The Wilson 95% upper bound on the miss "
        f"rate among the {n_none:,} unmatched pairs is {upper:.1%}, which means recall could be "
        f"as low as about {low:.0%}. An earlier run on fewer ads, with a different sample, "
        "estimated recall at 66%. Treat recall as uncertain until the gold sheet is filled in."
    ]


def _org(x) -> str:
    return x if isinstance(x, str) and x else "no match"


def _agree(g: pd.DataFrame) -> float:
    return (g["pred_is_sponsor"] == g["silver_is_sponsor"]).mean()


def _disagreements(sample: pd.DataFrame, n: int = 12) -> list[str]:
    bad = sample[sample["pred_is_sponsor"] != sample["silver_is_sponsor"]].head(n)
    return [
        f"- '{r.employer_name}' ({r.location}): matcher -> {_org(r.matched_org)} "
        f"[{r.match_method}, {r.match_score:.0f}]; silver -> {_org(r.silver_org)}"
        for r in bad.itertuples()
    ]


def _fmt_ci(x: float, ci: tuple) -> str:
    return f"{x:.1%} (95% CI {ci[0]:.1%} to {ci[1]:.1%})"


def write_report(
    pm: pd.DataFrame, ads_m: pd.DataFrame, adj_note: str, sample: pd.DataFrame | None, metrics
) -> None:
    by_method = pm["match_method"].value_counts()
    ads_by_method = ads_m["match_method"].value_counts()
    non_agency = ads_m[~ads_m["is_agency"]]
    entry = non_agency[non_agency["seniority"] == "entry"]
    lines = [
        "# Employer matching report (Phase 2)",
        "",
        f"Generated {datetime.now(UTC):%Y-%m-%d %H:%M UTC} by "
        "`python -m sponsorscope.matching.pipeline`.",
        "",
        "## Method",
        "",
        "1. Normalise names: case, accents, `&`, bracketed notes, legal suffixes. "
        "Register names of the form 'X t/a Y' are indexed under both names.",
        "2. Exact match on the normalised name, then a short list of verified brand acronyms "
        "(PwC, EY, JP Morgan).",
        f"3. Blocking on the first token, then rapidfuzz scoring "
        f"`min(token_sort_ratio, ratio + 15)`. Pairs scoring {ACCEPT_THRESHOLD:.0f} or more "
        "are accepted.",
        f"4. Review band: a fuzzy score from {REVIEW_THRESHOLD:.0f} up to "
        f"{ACCEPT_THRESHOLD:.0f}, or identical 'core' names after removing generic words "
        "(e.g. Barclays vs Barclays Bank PLC). The LLM adjudicates these using name and town "
        f"only: {adj_note}. These are **silver** decisions.",
        "5. `sponsor_flag` = method in {exact, alias, fuzzy, llm_accept}. Unadjudicated review "
        "pairs count as not matched (conservative).",
        "",
        "## Results",
        "",
        "| match_method | distinct employer-location pairs | ads |",
        "|---|---:|---:|",
        *[
            f"| {m} | {by_method.get(m, 0):,} | {ads_by_method.get(m, 0):,} |"
            for m in ["exact", "alias", "fuzzy", "llm_accept", "llm_reject", "review", "none"]
            if by_method.get(m, 0)
        ],
        f"| **total** | {len(pm):,} | {len(ads_m):,} |",
        "",
        f"- Ads with sponsor_flag: {ads_m['sponsor_flag'].sum():,} of {len(ads_m):,} "
        f"({ads_m['sponsor_flag'].mean():.1%})",
        f"- Excluding recruitment-agency ads: {non_agency['sponsor_flag'].sum():,} of "
        f"{len(non_agency):,} ({non_agency['sponsor_flag'].mean():.1%})",
        f"- Entry-level, non-agency ads: {entry['sponsor_flag'].sum():,} of {len(entry):,} "
        f"({entry['sponsor_flag'].mean():.1%})"
        if len(entry)
        else "- No entry-level ads",
        "",
        "## Accuracy (silver-label estimate)",
        "",
    ]
    if sample is None:
        lines += [f"Silver evaluation {SKIP_NOTE}.", ""]
    else:
        lines += [
            f"I drew a stratified sample of {len(sample)} distinct employer-location pairs, "
            "stratified by match method. The LLM chose which, if any, of the top-5 register "
            "candidates is the same organisation; this is a **silver** label. Estimates are "
            "weighted back to the population of pairs, with a stratified bootstrap 95% CI.",
            "",
            f"- Precision of sponsor_flag (silver-label estimate): "
            f"{_fmt_ci(metrics['precision'], metrics['precision_ci'])}",
            f"- Recall of sponsor_flag (silver-label estimate): "
            f"{_fmt_ci(metrics['recall'], metrics['recall_ci'])}",
            *_recall_bound(pm, sample, metrics),
            "",
            "Per-stratum agreement between sponsor_flag and the silver label:",
            "",
            "| stratum | n | agree |",
            "|---|---:|---:|",
            *[f"| {s} | {len(g)} | {_agree(g):.0%} |" for s, g in sample.groupby("match_method")],
            "",
            "Caveats:",
            "- Recall is optimistic: a true register entry missing from the top-5 candidates "
            "cannot be found by the silver labeller.",
            "- The same model family adjudicated the review band, so silver labels and "
            "llm_accept/llm_reject decisions are not independent.",
            "- Gold labels: fill `docs/human_validation/employer_match_gold.csv` "
            "(gold_is_sponsor = yes/no) and run `make revalidate`.",
            "",
            "### Examples where the matcher and the silver label agree",
            "",
            *[
                f"- '{r.employer_name}' ({r.location}) -> {_org(r.matched_org)} "
                f"[{r.match_method}, {r.match_score:.0f}]"
                for r in sample[sample["pred_is_sponsor"] == sample["silver_is_sponsor"]]
                .groupby("match_method")
                .head(2)
                .itertuples()
            ],
            "",
            "### Examples where they disagree (likely errors)",
            "",
            *(_disagreements(sample) or ["- none in the sample"]),
            "",
        ]
    lines += [
        "## What sponsor_flag does NOT mean",
        "",
        "- It means the advertiser's name matches an organisation **licensed** to sponsor "
        "Worker or Temporary Worker visas on the register dated in data/manifest.md. It does "
        "**not** mean that this job offers sponsorship, or that the employer will sponsor a "
        "graduate.",
        "- A group-level match (brand to a registered UK entity) may point to a sister "
        "company that holds the licence.",
        "- Recruitment-agency ads name the agency, not the hiring company, so their flag "
        "describes the agency. They are excluded from the main analysis.",
        "- Register status can change daily; ads and register are one snapshot each.",
        "",
    ]
    REPORT.write_text("\n".join(lines))


def main() -> None:
    con = connect(DB_PATH)
    ads = con.execute(
        "SELECT job_id, employer_name, location, is_agency, seniority FROM ads_clean"
    ).df()
    register = con.execute("SELECT * FROM sponsor_register").df()
    idx = RegisterIndex.build(register)
    pairs = ads[["employer_name", "location"]].drop_duplicates().reset_index(drop=True)
    pm = match_pairs(pairs, idx)
    print("before adjudication:", pm["match_method"].value_counts().to_dict())

    client = LLMClient()
    pm, adj_note = run_adjudication(pm, client)
    print("adjudication:", adj_note)

    ads_m = ads.merge(pm, on=["employer_name", "location"], how="left")
    ads_m["sponsor_flag"] = ads_m["match_method"].isin(ACCEPTED_METHODS)
    con.register(
        "m_df",
        ads_m[
            [
                "job_id",
                "employer_norm",
                "matched_org",
                "matched_town",
                "match_score",
                "match_method",
                "sponsor_flag",
            ]
        ],
    )
    con.execute("CREATE OR REPLACE TABLE employer_matches AS SELECT * FROM m_df")
    con.unregister("m_df")

    sample = build_silver(pm, idx, client)
    metrics = None
    if sample is not None:
        write_gold_sheet(sample)
        sizes = pm["match_method"].value_counts().to_dict()
        metrics = weighted_precision_recall(
            sample, "pred_is_sponsor", "silver_is_sponsor", "match_method", sizes
        )
        print(json.dumps({k: v for k, v in metrics.items()}, default=float))
    write_report(pm, ads_m, adj_note, sample, metrics)
    con.close()
    print(f"wrote {REPORT.relative_to(DOCS.parent)}")


if __name__ == "__main__":
    main()
