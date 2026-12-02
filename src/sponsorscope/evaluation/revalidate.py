"""Recompute metrics from human GOLD labels in docs/human_validation/*.csv.

Each sheet is skipped until its gold column has at least one filled row. Output goes to
docs/human_validation/gold_results.md and every metric is tagged "gold".
"""

from __future__ import annotations

import pandas as pd

from sponsorscope.config import DOCS
from sponsorscope.evaluation.metrics import wilson_ci

HV = DOCS / "human_validation"
YES = {"yes", "y", "true", "1"}
NO = {"no", "n", "false", "0"}


def _binary(s: pd.Series) -> pd.Series:
    v = s.astype(str).str.strip().str.lower()
    return v.map(lambda x: True if x in YES else False if x in NO else None)


def employer_matches() -> list[str]:
    path = HV / "employer_match_gold.csv"
    if not path.exists():
        return ["## Employer matches\n\nSheet not created yet."]
    df = pd.read_csv(path, keep_default_na=False)
    df["gold"] = _binary(df["gold_is_sponsor"])
    df = df[df["gold"].notna()]
    if df.empty:
        return ["## Employer matches\n\nNo gold labels filled in yet."]
    pred = df["match_method"].isin({"exact", "alias", "fuzzy", "llm_accept"})
    gold = df["gold"].astype(bool)
    silver = df["silver_is_sponsor"].astype(str).str.lower().eq("true")
    tp, fp, fn = int((pred & gold).sum()), int((pred & ~gold).sum()), int((~pred & gold).sum())
    p_ci, r_ci = wilson_ci(tp, tp + fp), wilson_ci(tp, tp + fn)
    return [
        "## Employer matches (gold, unweighted sample)",
        "",
        f"- Labelled rows: {len(df)}",
        f"- Precision (gold): {tp / max(tp + fp, 1):.1%} (95% CI {p_ci[0]:.1%} to {p_ci[1]:.1%})",
        f"- Recall (gold): {tp / max(tp + fn, 1):.1%} (95% CI {r_ci[0]:.1%} to {r_ci[1]:.1%})",
        f"- Silver-label agreement with gold: {(silver == gold).mean():.1%}",
        "",
    ]


def main() -> None:
    sections = employer_matches()
    out = HV / "gold_results.md"
    out.write_text("# Gold-label results\n\n" + "\n".join(sections) + "\n")
    print(out.read_text())


if __name__ == "__main__":
    main()
