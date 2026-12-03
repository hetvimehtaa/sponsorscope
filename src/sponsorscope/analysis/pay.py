"""Phase 5: advertised pay, sponsor status and skills (disclosed-salary ads only).

1. Log-salary OLS with employer-clustered SEs: controls for role family, seniority, region,
   contract type, full-time; sponsor_flag; skill dummies.
2. LightGBM on the same features, with SHAP, compared with the regression.
3. 5-fold GroupKFold CV by employer for both models; runs tracked in MLflow (sqlite: mlflow.db).

LightGBM needs libomp on macOS: the Makefile target sets DYLD_LIBRARY_PATH to the copy bundled
in the venv (see docs/decisions.md D3).

Run: make pay
"""

from __future__ import annotations

import json
import warnings
from datetime import UTC, datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402

from sponsorscope.analysis.data import load  # noqa: E402
from sponsorscope.analysis.status import skills_banner
from sponsorscope.config import DOCS, PROCESSED, ROOT  # noqa: E402

FIG = DOCS / "figures"
REPORT = DOCS / "pay_findings.md"
MIN_SKILL_ADS = 30
CATS = ["role_family", "seniority", "region", "contract_type"]


def design(df: pd.DataFrame, skills: list[str]) -> pd.DataFrame:
    X = pd.get_dummies(df[CATS], drop_first=True, dtype=float)
    X["full_time"] = df["full_time"].astype(float)
    # sponsor status is only identifiable for direct employers; agency ads get their own dummy
    X["sponsor_flag"] = (df["sponsor_flag"] & ~df["is_agency"]).astype(float)
    X["agency_ad"] = df["is_agency"].astype(float)
    for s in skills:
        X[f"skill: {s}"] = df[s].astype(float)
    return X


def fit_ols(X: pd.DataFrame, y: np.ndarray, groups: np.ndarray):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return sm.OLS(y, sm.add_constant(X, has_constant="add")).fit(
            cov_type="cluster", cov_kwds={"groups": groups}
        )


def _np(X: pd.DataFrame):
    """LightGBM rejects feature names with ':' (e.g. 'skill: SQL'); pass arrays, keep X's order."""
    return X.to_numpy(dtype=float)


def lgbm():
    import lightgbm as lgb

    return lgb.LGBMRegressor(
        n_estimators=400,
        learning_rate=0.03,
        num_leaves=15,
        min_child_samples=20,
        subsample=0.8,
        subsample_freq=1,
        colsample_bytree=0.8,
        verbose=-1,
        random_state=0,
    )


def cross_validate(X: pd.DataFrame, y: np.ndarray, groups: np.ndarray, k: int = 5) -> dict:
    res = {"ols": {"r2": [], "mae_gbp": []}, "lgbm": {"r2": [], "mae_gbp": []}}
    for tr, te in GroupKFold(n_splits=k).split(X, y, groups):
        Xtr, Xte = X.iloc[tr], X.iloc[te]
        keep = Xtr.columns[Xtr.std() > 0]
        ols = sm.OLS(y[tr], sm.add_constant(Xtr[keep], has_constant="add")).fit()
        preds = {
            "ols": ols.predict(sm.add_constant(Xte[keep], has_constant="add")),
            "lgbm": lgbm().fit(_np(Xtr), y[tr]).predict(_np(Xte)),
        }
        for m, p in preds.items():
            ss_res = ((y[te] - p) ** 2).sum()
            ss_tot = ((y[te] - y[te].mean()) ** 2).sum()
            res[m]["r2"].append(1 - ss_res / ss_tot)
            res[m]["mae_gbp"].append(float(np.mean(np.abs(np.exp(y[te]) - np.exp(p)))))
    return {
        m: {f"{k}_mean": float(np.mean(v)) for k, v in d.items()}
        | {f"{k}_sd": float(np.std(v)) for k, v in d.items()}
        for m, d in res.items()
    }


def shap_effects(model, X: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    import shap

    sv = shap.TreeExplainer(model).shap_values(_np(X))
    rows = []
    for c in cols:
        j = X.columns.get_loc(c)
        on = X[c] == 1
        if on.sum() == 0 or (~on).sum() == 0:
            continue
        delta = sv[on.values, j].mean() - sv[~on.values, j].mean()
        rows.append(
            {
                "feature": c,
                "shap_log_delta": float(delta),
                "shap_pct": float(np.exp(delta) - 1),
                "mean_abs_shap": float(np.abs(sv[:, j]).mean()),
            }
        )
    return pd.DataFrame(rows)


def run() -> dict:
    FIG.mkdir(parents=True, exist_ok=True)
    ads, all_skills = load()
    scope = ads[ads["in_scope"]]
    direct = scope[~scope["is_agency"]]
    # skill-pay question uses every in-scope ad with a disclosed salary (decision D5)
    pay = scope[scope["salary_disclosed"]].copy()
    disclosure = scope["salary_disclosed"].mean()
    disc_by_poster = scope.groupby("poster")["salary_disclosed"].mean().to_dict()
    disc_by_sponsor = direct.groupby("sponsor_flag")["salary_disclosed"].mean().to_dict()
    disc_by_sen = scope.groupby("seniority")["salary_disclosed"].mean().to_dict()

    skills = [s for s in all_skills if pay[s].sum() >= MIN_SKILL_ADS]
    X = design(pay, skills)
    y = np.log(pay["salary_mid"].values)
    groups = pd.factorize(pay["employer_name"].str.lower())[0]

    ols = fit_ols(X, y, groups)
    ci = ols.conf_int()
    coef = pd.DataFrame(
        {
            "feature": ols.params.index,
            "beta": ols.params.values,
            "pct": np.exp(ols.params.values) - 1,
            "pct_lo": np.exp(ci[0].values) - 1,
            "pct_hi": np.exp(ci[1].values) - 1,
            "p": ols.pvalues.values,
        }
    )
    coef = coef[coef["feature"] != "const"]

    cv = cross_validate(X, y, groups)
    model = lgbm().fit(_np(X), y)
    skill_cols = [c for c in X.columns if c.startswith("skill: ")] + ["sponsor_flag"]
    shap_df = shap_effects(model, X, skill_cols)
    table = coef.merge(shap_df, on="feature", how="left")
    table.to_csv(PROCESSED / "phase5_pay_associations.csv", index=False)

    # sponsor vs non-sponsor pay: direct-employer ads only (controls, no skill dummies)
    pd_direct = pay[~pay["is_agency"]]
    direct_res = None
    if len(pd_direct) >= 30 and pd_direct["sponsor_flag"].nunique() == 2:
        Xd = design(pd_direct, []).drop(columns=["agency_ad"])
        Xd = Xd.loc[:, Xd.std() > 0]
        gd = pd.factorize(pd_direct["employer_name"].str.lower())[0]
        dr = fit_ols(Xd, np.log(pd_direct["salary_mid"].values), gd)
        lo, hi = dr.conf_int().loc["sponsor_flag"]
        direct_res = {
            "n": len(pd_direct),
            "n_sponsor": int(pd_direct["sponsor_flag"].sum()),
            "n_employers": int(pd_direct["employer_name"].str.lower().nunique()),
            "pct": float(np.exp(dr.params["sponsor_flag"]) - 1),
            "lo": float(np.exp(lo) - 1),
            "hi": float(np.exp(hi) - 1),
            "p": float(dr.pvalues["sponsor_flag"]),
            "median_sponsor": float(
                pd_direct.loc[pd_direct["sponsor_flag"], "salary_mid"].median()
            ),
            "median_non": float(pd_direct.loc[~pd_direct["sponsor_flag"], "salary_mid"].median()),
        }

    # MLflow tracking
    import mlflow

    mlflow.set_tracking_uri(f"sqlite:///{ROOT / 'mlflow.db'}")
    mlflow.set_experiment("sponsorscope-pay")
    for m in ("ols", "lgbm"):
        with mlflow.start_run(run_name=m):
            mlflow.log_params(
                {
                    "model": m,
                    "n": len(pay),
                    "n_features": X.shape[1],
                    "cv": "GroupKFold(5) by employer",
                    "target": "log salary_mid",
                }
            )
            mlflow.log_metrics(cv[m])

    # figure: skill premia, OLS vs SHAP
    sk = table[table["feature"].str.startswith("skill: ")].sort_values("pct")
    fig, ax = plt.subplots(figsize=(7, 0.3 * len(sk) + 1.2))
    yy = np.arange(len(sk))
    ax.errorbar(
        sk["pct"] * 100,
        yy,
        xerr=[(sk["pct"] - sk["pct_lo"]) * 100, (sk["pct_hi"] - sk["pct"]) * 100],
        fmt="o",
        color="#1f5fbf",
        ms=4,
        capsize=2,
        label="OLS (95% CI)",
    )
    ax.scatter(sk["shap_pct"] * 100, yy, marker="x", color="#d95f02", label="LightGBM SHAP")
    ax.axvline(0, color="#444", lw=0.8)
    ax.set_yticks(yy, sk["feature"].str.replace("skill: ", ""))
    ax.set_xlabel("Associated difference in advertised salary (%)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "pay_skill_premia.png", dpi=150)
    plt.close(fig)

    sp = coef[coef["feature"] == "sponsor_flag"].iloc[0]
    sig_sk = sk[sk["p"] < 0.05].sort_values("pct", ascending=False)
    pct = lambda x: f"{x * 100:+.1f}%"  # noqa: E731
    lines = [
        "# Phase 5: Pay, sponsor status and skills",
        "",
        *skills_banner(),
        f"Generated {datetime.now(UTC):%Y-%m-%d %H:%M UTC} by `make pay`.",
        "",
        "## Sample",
        "",
        f"- Data and analytics ads: {len(scope):,}. Ads with a usable annual GBP salary: "
        f"**{len(pay):,}** ({disclosure:.1%}), of which {len(pd_direct):,} are from direct "
        "employers.",
        "- Disclosure rate by poster: "
        + ", ".join(f"{k} {v:.1%}" for k, v in disc_by_poster.items()),
        "- Disclosure rate among direct-employer ads by sponsor_flag: "
        + ", ".join(
            f"{'sponsor' if k else 'non-sponsor'} {v:.1%}" for k, v in disc_by_sponsor.items()
        ),
        "- Disclosure rate by seniority: "
        + ", ".join(f"{k} {v:.1%}" for k, v in disc_by_sen.items()),
        "- **Bias:** employers that disclose pay may differ from those that do not, for example "
        "in sector, pay level or use of 'competitive salary'. Results describe disclosed-salary "
        "ads only.",
        f"- Skills included as features: {len(skills)} (those in at least {MIN_SKILL_ADS} "
        "disclosed ads).",
        "",
        "## Sponsor status and pay",
        "",
        "Sponsor status can only be identified for direct employers, so this comparison uses "
        "direct-employer ads with a disclosed salary only.",
        "",
    ]
    if direct_res:
        d = direct_res
        lines += [
            f"- n = {d['n']:,} ads ({d['n_sponsor']:,} from sponsors) from {d['n_employers']:,} "
            "employers.",
            f"- Raw medians: sponsors £{d['median_sponsor']:,.0f}, non-sponsors "
            f"£{d['median_non']:,.0f}.",
            f"- With controls for role family, seniority, region, contract type and full-time: "
            f"sponsor ads advertise {pct(d['pct'])} (95% CI {pct(d['lo'])} to {pct(d['hi'])}, "
            f"p = {d['p']:.3f}) compared with similar non-sponsor ads.",
            f"- In the full skill model, which also includes agency ads, the sponsor coefficient "
            f"is {pct(sp['pct'])} (95% CI {pct(sp['pct_lo'])} to {pct(sp['pct_hi'])}).",
        ]
    else:
        lines.append(f"- Not estimated: only {len(pd_direct)} direct-employer ads disclose pay.")
    lines += [
        "",
        "## Model comparison (5-fold GroupKFold by employer)",
        "",
        "| model | R² (log salary) | MAE (£) |",
        "|---|---:|---:|",
        *[
            f"| {m} | {cv[m]['r2_mean']:.3f} ± {cv[m]['r2_sd']:.3f} | "
            f"£{cv[m]['mae_gbp_mean']:,.0f} ± {cv[m]['mae_gbp_sd']:,.0f} |"
            for m in ("ols", "lgbm")
        ],
        "",
        "## Skill-pay associations",
        "",
        "OLS: percentage difference in advertised salary when the skill is mentioned, holding "
        "the other features fixed (employer-clustered 95% CI). SHAP: LightGBM's average "
        "contribution with the skill minus without it, as a percentage.",
        "",
        "| skill | OLS % (95% CI) | p | SHAP % |",
        "|---|---|---:|---:|",
        *[
            f"| {r.feature.replace('skill: ', '')} | {pct(r.pct)} ({pct(r.pct_lo)} to "
            f"{pct(r.pct_hi)}) | {r.p:.3f} | "
            f"{pct(r.shap_pct) if pd.notna(r.shap_pct) else 'n/a'} |"
            for r in sk.sort_values("pct", ascending=False).itertuples()
        ],
        "",
        "![premia](figures/pay_skill_premia.png)",
        "",
        f"Skills significant at p < 0.05 (OLS, not corrected for multiple testing): "
        f"{', '.join(sig_sk['feature'].str.replace('skill: ', '')) or 'none'}.",
        "",
        "## Confounding and limitations",
        "",
        "- These are associations. Skills cluster with employer type, sector and role "
        "content, so a skill 'premium' may reflect the kind of job that asks for it.",
        "- Seniority and role family come from title rules, and region is coarse (London, "
        "remote, the most common towns, other UK), so residual confounding is likely.",
        "- Salary is the midpoint of the advertised range, not actual pay.",
        "- One job board and one snapshot. See docs/data_quality.md for collection details.",
        "",
    ]
    REPORT.write_text("\n".join(lines))
    summary = {
        "n_pay": len(pay),
        "disclosure": disclosure,
        "cv": cv,
        "sponsor_pct": float(sp["pct"]),
        "direct_sponsor": direct_res,
    }
    (PROCESSED / "phase5_summary.json").write_text(json.dumps(summary, indent=2, default=float))
    return summary


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, default=float))
