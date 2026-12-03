"""Phase 4: skill prevalence and sponsor vs non-sponsor comparison.

Main population (decision D5): non-senior ads from direct employers in data and analytics roles.
Subgroup: entry level by title. Comparisons: all direct-employer ads; agency ads.
Per skill: proportions, Newcombe 95% CI for the difference, Cohen's h, and a p-value from a
logistic regression with employer-clustered standard errors (ads from one employer are not
independent). Benjamini-Hochberg correction across skills. Robustness: three match definitions.

Run: python -m sponsorscope.analysis.skills_compare
"""

from __future__ import annotations

import math
import warnings
from datetime import UTC, datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402
from statsmodels.stats.multitest import multipletests  # noqa: E402
from statsmodels.stats.proportion import confint_proportions_2indep  # noqa: E402

from sponsorscope.analysis.data import load  # noqa: E402
from sponsorscope.analysis.status import skills_banner
from sponsorscope.config import DOCS, PROCESSED  # noqa: E402
from sponsorscope.evaluation.metrics import wilson_ci  # noqa: E402

FIG = DOCS / "figures"
REPORT = DOCS / "skills_findings.md"
MIN_ADS = 20  # skill must appear in at least this many ads in the population to be tested


def cohens_h(p1: float, p0: float) -> float:
    return 2 * math.asin(math.sqrt(p1)) - 2 * math.asin(math.sqrt(p0))


def clustered_logit_p(y: np.ndarray, x: np.ndarray, groups: np.ndarray) -> float:
    """p-value for x in logit(y ~ 1 + x) with employer-clustered SEs; nan if it fails."""
    if y.sum() in (0, len(y)) or x.sum() in (0, len(x)):
        return float("nan")
    X = sm.add_constant(x.astype(float))
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            res = sm.Logit(y.astype(float), X).fit(
                disp=0, cov_type="cluster", cov_kwds={"groups": groups}
            )
        return float(res.pvalues[1])
    except Exception:  # perfect separation, singular matrix
        return float("nan")


def compare(df: pd.DataFrame, skills: list[str], flag: str = "sponsor_flag") -> pd.DataFrame:
    s, n = df[df[flag]], df[~df[flag]]
    groups = pd.factorize(df["employer_name"].str.lower())[0]
    rows = []
    for sk in skills:
        k1, k0 = int(s[sk].sum()), int(n[sk].sum())
        if k1 + k0 < MIN_ADS or len(s) == 0 or len(n) == 0:
            continue
        p1, p0 = k1 / len(s), k0 / len(n)
        lo, hi = confint_proportions_2indep(k1, len(s), k0, len(n), method="newcomb")
        rows.append(
            {
                "skill": sk,
                "sponsor_n": len(s),
                "sponsor_pct": p1,
                "non_sponsor_n": len(n),
                "non_sponsor_pct": p0,
                "diff": p1 - p0,
                "diff_lo": lo,
                "diff_hi": hi,
                "cohens_h": cohens_h(p1, p0),
                "p_cluster": clustered_logit_p(df[sk].values, df[flag].values, groups),
            }
        )
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    ok = out["p_cluster"].notna()
    out["q_bh"] = np.nan
    out.loc[ok, "q_bh"] = multipletests(out.loc[ok, "p_cluster"], method="fdr_bh")[1]
    return out.sort_values("diff", key=abs, ascending=False).reset_index(drop=True)


def prevalence(df: pd.DataFrame, skills: list[str], by: str | None = None) -> pd.DataFrame:
    if by is None:
        p = df[skills].mean().rename("share").to_frame()
        p["n_ads"] = len(df)
        return p.sort_values("share", ascending=False)
    return df.groupby(by)[skills].mean().T


def forest_plot(cmp: pd.DataFrame, title: str, path) -> None:
    top = cmp.head(20).iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 0.32 * len(top) + 1.2))
    sig = top["q_bh"] < 0.05
    ax.errorbar(
        top["diff"] * 100,
        range(len(top)),
        xerr=[(top["diff"] - top["diff_lo"]) * 100, (top["diff_hi"] - top["diff"]) * 100],
        fmt="none",
        ecolor="#999",
        capsize=2,
    )
    ax.scatter(top["diff"] * 100, range(len(top)), c=np.where(sig, "#1f5fbf", "#bbb"), zorder=3)
    ax.axvline(0, color="#444", lw=0.8)
    ax.set_yticks(range(len(top)), top["skill"])
    ax.set_xlabel("Sponsor minus non-sponsor share of ads (percentage points, 95% CI)")
    ax.set_title(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def bar_plot(prev: pd.DataFrame, title: str, path, n: int = 20) -> None:
    top = prev.head(n).iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 0.3 * len(top) + 1.2))
    ax.barh(top.index, top["share"] * 100, color="#1f5fbf")
    ax.set_xlabel("Share of ads mentioning the skill (%)")
    ax.set_title(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _pct(x: float) -> str:
    return f"{x * 100:.1f}%"


def run() -> dict:
    FIG.mkdir(parents=True, exist_ok=True)
    ads, skills = load()
    ads = ads[ads["in_scope"]]
    direct = ads[~ads["is_agency"]]
    main = direct[direct["seniority"] != "senior"]
    entry = direct[direct["seniority"] == "entry"]
    agency = ads[ads["is_agency"]]

    prev_main = prevalence(main, skills)
    prev_role = prevalence(main, skills, by="role_family")
    cmp_main = compare(main, skills)
    cmp_all = compare(direct, skills)
    cmp_agency = compare(agency, skills)
    cmp_entry = compare(entry, skills)
    robust = {f: compare(main, skills, f) for f in ["sponsor_strict", "sponsor_lenient"]}
    # concentration: the employer with the most sponsor ads in the main population
    sp_emp = main.loc[main["sponsor_flag"], "employer_name"].str.lower().value_counts()
    top_emp, top_n = (sp_emp.index[0], int(sp_emp.iloc[0])) if len(sp_emp) else (None, 0)
    main_ex = main[main["employer_name"].str.lower() != top_emp] if top_emp else main
    cmp_ex = compare(main_ex, skills)

    bar_plot(
        prev_main,
        f"Skill prevalence, non-senior direct-employer ads (n={len(main):,})",
        FIG / "skills_prevalence_main.png",
    )
    if not cmp_main.empty:
        forest_plot(
            cmp_main,
            "Non-senior direct-employer ads: sponsor vs non-sponsor",
            FIG / "skills_sponsor_diff_main.png",
        )
    if not cmp_all.empty:
        forest_plot(
            cmp_all,
            "All direct-employer ads: sponsor vs non-sponsor",
            FIG / "skills_sponsor_diff_all.png",
        )

    for name, t in {
        "prevalence_main": prev_main,
        "prevalence_by_role": prev_role,
        "compare_main": cmp_main,
        "compare_entry": cmp_entry,
        "compare_all_direct": cmp_all,
        "compare_agency": cmp_agency,
        **{f"compare_main_{k}": v for k, v in robust.items()},
        "compare_main_excl_top_employer": cmp_ex,
    }.items():
        t.to_csv(PROCESSED / f"phase4_{name}.csv")

    # robustness: does each significant default finding keep its sign and significance?
    rob_rows = []
    sig_default = cmp_main[cmp_main["q_bh"] < 0.05] if not cmp_main.empty else cmp_main
    for r in sig_default.itertuples():
        row = {"skill": r.skill, "default_diff": r.diff}
        for k, t in robust.items():
            m = t[t["skill"] == r.skill]
            row[f"{k}_diff"] = float(m["diff"].iloc[0]) if len(m) else float("nan")
            row[f"{k}_q"] = float(m["q_bh"].iloc[0]) if len(m) else float("nan")
        rob_rows.append(row)
    rob = pd.DataFrame(rob_rows)

    def table(c: pd.DataFrame, n: int = 15) -> list[str]:
        if c.empty:
            return ["(no skills met the minimum count)"]
        out = [
            "| skill | sponsor | non-sponsor | diff (95% CI) | Cohen's h | q (BH) |",
            "|---|---:|---:|---|---:|---:|",
        ]
        for r in c.head(n).itertuples():
            out.append(
                f"| {r.skill} | {_pct(r.sponsor_pct)} | {_pct(r.non_sponsor_pct)} | "
                f"{r.diff * 100:+.1f} pp ({r.diff_lo * 100:+.1f} to {r.diff_hi * 100:+.1f}) | "
                f"{r.cohens_h:+.2f} | {r.q_bh:.3f} |"
            )
        return out

    sponsor_share = main["sponsor_flag"].mean() if len(main) else float("nan")
    lo, hi = wilson_ci(int(main["sponsor_flag"].sum()), len(main))
    n_sig = int((cmp_main["q_bh"] < 0.05).sum()) if not cmp_main.empty else 0
    lines = [
        "# Phase 4: Do sponsors ask for different skills?",
        "",
        *skills_banner(),
        f"Generated {datetime.now(UTC):%Y-%m-%d %H:%M UTC} by "
        "`python -m sponsorscope.analysis.skills_compare`. Tables are in "
        "data/processed/phase4_*.csv (local), and figures in docs/figures/.",
        "",
        "## Populations",
        "",
        "All populations are restricted to data and analytics role families (decision D4).",
        f"- Main: non-senior (entry or mid) ads from direct employers, n = {len(main):,}. "
        "Of these, "
        f"{int(main['sponsor_flag'].sum()):,} are from licensed sponsors "
        f"({_pct(sponsor_share)}, 95% CI {_pct(lo)} to {_pct(hi)}).",
        f"- Subgroup: entry level by job title, n = {len(entry):,} (too small for most tests).",
        f"- Comparison: all direct-employer ads (any seniority), n = {len(direct):,}.",
        f"- Recruitment-agency ads, reported separately, n = {len(agency):,}. The agency name is "
        "matched, not the hiring client's, so this comparison is weak.",
        f"- Skills tested: those appearing in at least {MIN_ADS} ads of the population.",
        "",
        "## Plain-language summary",
        "",
        f"- In the main population, {n_sig} of {len(cmp_main)} tested skills differ between "
        "sponsor and non-sponsor ads after Benjamini-Hochberg correction (q < 0.05, "
        "employer-clustered tests).",
    ]
    if n_sig:
        top = cmp_main[cmp_main["q_bh"] < 0.05].head(5)
        lines += [
            "- The largest significant differences: "
            + "; ".join(
                f"{r.skill} {r.diff * 100:+.1f} pp ({_pct(r.sponsor_pct)} vs "
                f"{_pct(r.non_sponsor_pct)})"
                for r in top.itertuples()
            )
            + "."
        ]
    lines += [
        "- These are associations in one job board at one point in time. A licensed sponsor "
        "is not necessarily sponsoring the advertised role.",
        "",
        "## Top skills (main population)",
        "",
        "| skill | share of ads |",
        "|---|---:|",
        *[f"| {k} | {_pct(v)} |" for k, v in prev_main["share"].head(15).items()],
        "",
        "![prevalence](figures/skills_prevalence_main.png)",
        "",
        "## Sponsor vs non-sponsor: non-senior direct-employer ads (main)",
        "",
        *table(cmp_main),
        "",
        "![diff](figures/skills_sponsor_diff_main.png)",
        "",
        f"## Subgroup: entry level by title (n = {len(entry):,})",
        "",
        *table(cmp_entry, 10),
        "",
        "## Comparison: all direct-employer ads",
        "",
        *table(cmp_all),
        "",
        "## Recruitment-agency ads (separate)",
        "",
        *table(cmp_agency, 10),
        "",
        "## Robustness to the match definition",
        "",
        "Strict = exact or alias matches only. Lenient = also counts unadjudicated and "
        "LLM-rejected review-band pairs as sponsors.",
        "",
    ]
    if rob.empty:
        lines.append("No significant skills under the default definition to check.")
    else:
        lines += [
            "| skill | default diff | strict diff (q) | lenient diff (q) |",
            "|---|---:|---:|---:|",
        ]
        for r in rob.itertuples():
            lines.append(
                f"| {r.skill} | {r.default_diff * 100:+.1f} pp | "
                f"{r.sponsor_strict_diff * 100:+.1f} pp ({r.sponsor_strict_q:.3f}) | "
                f"{r.sponsor_lenient_diff * 100:+.1f} pp ({r.sponsor_lenient_q:.3f}) |"
            )
    n_sp = int(main["sponsor_flag"].sum())
    lines += [
        "",
        "## Employer concentration",
        "",
        f"The largest sponsor employer in the main population ({top_emp}) posted {top_n} of the "
        f"{n_sp} sponsor ads ({top_n / max(n_sp, 1):.0%}). The sponsor sample comes from "
        f"{sp_emp.size} employers. Re-running the main comparison without that employer "
        f"(n = {len(main_ex):,}, {int(main_ex['sponsor_flag'].sum())} sponsor ads):",
        "",
    ]
    if cmp_ex.empty:
        lines.append("(no skills met the minimum count)")
    else:
        lines += [
            "| skill | default diff (q) | without top employer: diff (q) |",
            "|---|---:|---:|",
        ]
        for r in sig_default.itertuples():
            m = cmp_ex[cmp_ex["skill"] == r.skill]
            ex = (
                f"{m['diff'].iloc[0] * 100:+.1f} pp ({m['q_bh'].iloc[0]:.3f})"
                if len(m)
                else "below minimum count"
            )
            lines.append(f"| {r.skill} | {r.diff * 100:+.1f} pp ({r.q_bh:.3f}) | {ex} |")
        n_keep = int((cmp_ex["q_bh"] < 0.05).sum())
        lines += [
            "",
            f"Without it, {n_keep} of {len(cmp_ex)} tested skills differ at q < 0.05. Differences "
            "that vanish here mostly describe one employer, not sponsors in general.",
        ]
    lines += [
        "",
        "## Limitations",
        "",
        "- Skills come from the Phase 3 extractor and contain errors; see "
        "docs/skills_evaluation.md.",
        "- The sponsor flag comes from name matching (see docs/match_report.md) and means the "
        "employer is licensed, not that the role is sponsored.",
        "- Ads are clustered within employers. The p-values account for this, but the "
        "Newcombe intervals shown do not, so they are somewhat too narrow.",
        "- Differences may reflect employer size or sector rather than sponsor status.",
        "",
    ]
    REPORT.write_text("\n".join(lines))
    return {"main_n": len(main), "tested": len(cmp_main), "significant": n_sig}


if __name__ == "__main__":
    print(run())
