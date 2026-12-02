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


def skills() -> list[str]:
    path = HV / "skills_gold.csv"
    if not path.exists():
        return ["## Skills\n\nSheet not created yet."]
    df = pd.read_csv(path, keep_default_na=False)
    df = df[df["gold_skills"].astype(str).str.strip() != ""]
    if df.empty:
        return ["## Skills\n\nNo gold labels filled in yet."]
    split = lambda x: {s.strip() for s in str(x).split(";") if s.strip()}  # noqa: E731
    out = [
        "## Skills (gold)",
        "",
        f"- Labelled ads: {len(df)}",
        "",
        "| method | precision | recall | F1 |",
        "|---|---:|---:|---:|",
    ]
    for col in [c for c in df.columns if c.endswith("_skills") and c != "gold_skills"]:
        tp = fp = fn = 0
        for p_, g in zip(df[col], df["gold_skills"], strict=True):
            pp, gg = split(p_), split(g)
            tp, fp, fn = tp + len(pp & gg), fp + len(pp - gg), fn + len(gg - pp)
        pr = tp / max(tp + fp, 1)
        rc = tp / max(tp + fn, 1)
        f1 = 2 * pr * rc / max(pr + rc, 1e-9)
        out.append(f"| {col.removesuffix('_skills')} | {pr:.2f} | {rc:.2f} | {f1:.2f} |")
    return out + [""]


def yes_no_sheet(name: str, title: str, cols: list[str]) -> list[str]:
    path = HV / name
    if not path.exists():
        return [f"## {title}\n\nSheet not created yet."]
    df = pd.read_csv(path, keep_default_na=False)
    out = [f"## {title} (gold)", ""]
    for gold_col, silver_col in cols:
        g = _binary(df[gold_col])
        ok = g.notna()
        if not ok.any():
            out.append(f"- {gold_col}: no gold labels filled in yet.")
            continue
        k, n = int(g[ok].sum()), int(ok.sum())
        lo, hi = wilson_ci(k, n)
        line = f"- {gold_col}: {k / n:.1%} of {n} (95% CI {lo:.1%} to {hi:.1%})"
        if silver_col and silver_col in df:
            s = df.loc[ok, silver_col].astype(str).str.lower().eq("true")
            line += f"; silver agrees with gold on {(s == g[ok].astype(bool)).mean():.1%}"
        out.append(line)
    return out + [""]


def main() -> None:
    sections = employer_matches()
    sections += skills()
    sections += yes_no_sheet(
        "retrieval_gold.csv", "Assistant answers", [("gold_correct", "correct")]
    )
    sections += yes_no_sheet(
        "judge_gold.csv",
        "LLM judge validation",
        [("gold_faithful", "faithful"), ("gold_citations_correct", "citations_correct")],
    )
    out = HV / "gold_results.md"
    out.write_text("# Gold-label results\n\n" + "\n".join(sections) + "\n")
    print(out.read_text())


if __name__ == "__main__":
    main()
