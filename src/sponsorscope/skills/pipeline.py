"""Phase 3 pipeline: silver reference set, three extractors, comparison, final skills table.

Run: python -m sponsorscope.skills.pipeline
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime

import numpy as np
import pandas as pd

from sponsorscope.config import DB_PATH, DOCS, PROCESSED
from sponsorscope.evaluation.metrics import stratified_sample
from sponsorscope.ingest.warehouse import connect
from sponsorscope.llm import SKIP_NOTE, LLMClient, LLMUnavailable, _transient
from sponsorscope.skills import embedding_extractor as emb
from sponsorscope.skills import llm_extractor, regex_extractor
from sponsorscope.skills.taxonomy import TAXONOMY

SILVER_N = 100
# Silver annotator(s), tried in order (decision D6). On 2026-12-03 gemini-3.5-flash hit its
# free-tier cap (20 requests/day) and the other flash models returned 503, so only
# gemini-3.5-flash-lite (also the extractor) was available. Override with SILVER_MODELS=a,b.
SILVER_MODELS = os.environ.get("SILVER_MODELS", "gemini-3.5-flash-lite").split(",")
GOLD_SHEET = DOCS / "human_validation" / "skills_gold.csv"
REPORT = DOCS / "skills_evaluation.md"
LLM_MARGIN = 0.05  # LLM must beat regex F1 by this much to be chosen (shared-model bias)


def prf(pred: dict, gold: dict, ids: list[int], group: str | None = None) -> dict:
    tp = fp = fn = 0
    for i in ids:
        p = {s for g, s in pred.get(i, []) if group is None or g == group}
        t = {s for g, s in gold.get(i, []) if group is None or g == group}
        tp += len(p & t)
        fp += len(p - t)
        fn += len(t - p)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"precision": prec, "recall": rec, "f1": f1, "tp": tp, "fp": fp, "fn": fn}


def tune_threshold(sims: np.ndarray, skills: list, gold: dict, ids: list[int], seed: int = 0):
    """5-fold CV: pick the threshold on 4 folds, score on the held-out fold."""
    grid = np.round(np.arange(0.50, 0.91, 0.01), 2)
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(ids))
    folds = np.array_split(order, 5)
    held_pred: dict[int, list] = {}
    chosen = []
    for k in range(5):
        test = set(folds[k].tolist())
        train = [j for j in range(len(ids)) if j not in test]

        def f1_at(t, rows=train):
            pred = {ids[j]: emb.extract_from_sims(sims[[j]], skills, t)[0] for j in rows}
            return prf(pred, gold, [ids[j] for j in rows])["f1"]

        best = max(grid, key=f1_at)
        chosen.append(float(best))
        for j in test:
            held_pred[ids[j]] = emb.extract_from_sims(sims[[j]], skills, best)[0]
    final = float(np.median(chosen))
    return final, held_pred, chosen


def error_analysis(pred: dict, gold: dict, ids: list[int], n: int = 5) -> tuple[list, list]:
    fp, fn = {}, {}
    for i in ids:
        p = {s for _, s in pred.get(i, [])}
        t = {s for _, s in gold.get(i, [])}
        for s in p - t:
            fp[s] = fp.get(s, 0) + 1
        for s in t - p:
            fn[s] = fn.get(s, 0) + 1
    top = lambda d: sorted(d.items(), key=lambda x: -x[1])[:n]  # noqa: E731
    return top(fp), top(fn)


def main() -> None:
    con = connect(DB_PATH)
    ads = con.execute(
        "SELECT job_id, job_title, description, role_family, seniority FROM ads_clean "
        "WHERE role_family != 'other'"  # analysis scope, decision D4
    ).df()
    silver_ads = stratified_sample(
        ads[ads["role_family"] != "other"], "role_family", SILVER_N, min_per=5, seed=42
    )
    records = silver_ads.to_dict("records")
    ids = silver_ads["job_id"].tolist()

    extract_client = LLMClient()
    silver, silver_client = None, LLMClient(model=SILVER_MODELS[0])
    # The whole silver set comes from ONE model: if the preferred model stays overloaded after
    # retries, the full set is redone with the next model (no mixing of annotators).
    for m in SILVER_MODELS:
        silver_client = LLMClient(model=m)
        try:
            silver = llm_extractor.silver_annotate(records, silver_client)
            break
        except LLMUnavailable:
            REPORT.write_text(
                f"# Skill extraction evaluation\n\nSilver reference set {SKIP_NOTE}.\n"
            )
            break
        except Exception as exc:  # noqa: BLE001
            if not _transient(exc):
                raise
            print(f"silver model {m} unavailable after retries; trying the next model", flush=True)

    methods: dict[str, dict] = {}
    methods["regex"] = {
        i: regex_extractor.extract(t)
        for i, t in zip(
            ids, (silver_ads["job_title"] + ". " + silver_ads["description"]), strict=True
        )
    }
    llm_note = ""
    try:
        methods["llm"] = llm_extractor.extract(records, extract_client)
    except LLMUnavailable:
        llm_note = f"LLM extractor {SKIP_NOTE}."

    sims, skills = emb.similarity_matrix(
        (silver_ads["job_title"] + ". " + silver_ads["description"]).tolist()
    )

    rows, chosen_thr, thr_folds = [], None, []
    if silver is not None:
        chosen_thr, methods["embedding"], thr_folds = tune_threshold(sims, skills, silver, ids)
        for m, pred in methods.items():
            for g in [None, *TAXONOMY]:
                rows.append({"method": m, "group": g or "ALL", **prf(pred, silver, ids, g)})
    comp = pd.DataFrame(rows)

    # choose final method
    final = "regex"
    reason = "Silver labels unavailable, so the transparent regex method is used by default."
    if not comp.empty:
        allrows = comp[comp["group"] == "ALL"].set_index("method")["f1"]
        best = allrows.idxmax()
        if best == "llm" and allrows["llm"] - allrows["regex"] < LLM_MARGIN:
            best = "regex" if allrows["regex"] >= allrows.get("embedding", 0) else "embedding"
        final = best
        reason = (
            f"Highest micro-F1 against the silver set, after requiring the LLM extractor to beat "
            f"regex by at least {LLM_MARGIN:.2f} F1, because the silver labels come from the same "
            f"model family and so favour it. Micro-F1: "
            + ", ".join(f"{m} {v:.3f}" for m, v in allrows.items())
        )

    # Optional override (SKILLS_METHOD=regex|embedding|llm), e.g. to finish without LLM quota.
    forced = os.environ.get("SKILLS_METHOD", "").strip()
    preliminary = bool(forced) and not comp.empty and forced != final
    # SKILLS_FINAL=1: accept the override as this build's final method (decision D9)
    accepted = os.environ.get("SKILLS_FINAL") == "1"
    if forced and accepted and forced != final:
        reason += (
            f". **Final method for this build: {forced}.** The LLM extractor scored higher on "
            "the silver set, but that set was labelled by the same model, and the LLM could not "
            "tag every ad because the Gemini free tier ran out and then stopped answering "
            "(decision D9). Rerun `make skills` without SKILLS_METHOD to switch."
        )
        preliminary = False
        final = forced
    elif forced:
        if preliminary:
            reason += (
                f". **Preliminary:** the comparison picks {final}, but this table was built with "
                f"{forced} (`SKILLS_METHOD={forced}`) because the Gemini free-tier daily quota ran "
                f"out before all ads were tagged. Results based on it are preliminary."
            )
        final = forced

    # final skills table for all ads
    if final == "regex":
        table = regex_extractor.skills_table(
            ads.assign(description=ads["job_title"] + ". " + ads["description"])
        )
    elif final == "embedding":
        table = emb.skills_table(
            ads.assign(description=ads["job_title"] + ". " + ads["description"]), chosen_thr
        )
    else:
        res = llm_extractor.extract(ads.to_dict("records"), extract_client)
        table = pd.DataFrame(
            [
                {"job_id": i, "skill_group": g, "skill": s, "method": "llm"}
                for i, found in res.items()
                for g, s in found
            ]
        )
    con.register("t_df", table)
    con.execute("CREATE OR REPLACE TABLE ad_skills AS SELECT * FROM t_df")
    con.unregister("t_df")
    n_ads_with = table["job_id"].nunique()
    con.close()

    # gold sheet (contains ad text: git-ignored, local only)
    if silver is not None:
        GOLD_SHEET.parent.mkdir(parents=True, exist_ok=True)
        fmt = lambda d, i: "; ".join(s for _, s in d.get(i, []))  # noqa: E731
        pd.DataFrame(
            {
                "job_id": ids,
                "role_family": silver_ads["role_family"],
                "job_title": silver_ads["job_title"],
                "description": silver_ads["description"],
                "silver_skills": [fmt(silver, i) for i in ids],
                **{f"{m}_skills": [fmt(p, i) for i in ids] for m, p in methods.items()},
                "gold_skills": "",  # fill: semicolon-separated taxonomy skill names
                "notes": "",
            }
        ).to_csv(GOLD_SHEET, index=False)

    # report
    lines = [
        "# Skill extraction evaluation (Phase 3)",
        "",
        f"Generated {datetime.now(UTC):%Y-%m-%d %H:%M UTC} by "
        "`python -m sponsorscope.skills.pipeline`.",
        "",
        f"- Taxonomy: {len(TAXONOMY)} groups, "
        f"{sum(len(v) for v in TAXONOMY.values())} skills (`src/sponsorscope/skills/taxonomy.py`).",
        f"- Silver reference set: {len(ids)} ads, stratified by role family (seed 42), "
        f"annotated by `{silver_client.model}`. Each skill needs a verbatim quote, and quotes "
        "not found "
        "in the ad are dropped. **All metrics below are silver-label estimates.**",
        f"- Extractors: regex; LLM (`{extract_client.model}`, batch of 8 ads); embedding "
        f"(`{emb.MODEL_NAME}`, max segment cosine; threshold chosen by 5-fold CV, "
        f"per-fold {thr_folds}, final {chosen_thr}).",
    ]
    if silver_client.model == extract_client.model:
        lines.append(
            "- **Caveat:** the silver annotator and the LLM extractor are the same model, so the "
            "LLM extractor's silver scores are biased upward. That is why it must beat regex by "
            f"{LLM_MARGIN:.2f} F1 to be chosen. The human gold sheet is the real test."
        )
    if llm_note:
        lines.append(f"- {llm_note}")
    if not comp.empty:
        lines += [
            "",
            "## Comparison (micro-averaged, silver labels)",
            "",
            "| method | group | precision | recall | F1 | TP | FP | FN |",
            "|---|---|---:|---:|---:|---:|---:|---:|",
        ]
        for r in comp.itertuples():
            lines.append(
                f"| {r.method} | {r.group} | {r.precision:.2f} | {r.recall:.2f} | {r.f1:.2f} | "
                f"{r.tp} | {r.fp} | {r.fn} |"
            )
        lines += ["", "## Error analysis (most frequent errors against silver)", ""]
        for m, pred in methods.items():
            fp, fn = error_analysis(pred, silver, ids)
            lines.append(f"- **{m}**: false positives {fp}; false negatives {fn}")
    lines += [
        "",
        "## Final method",
        "",
        f"**{final}**. {reason}",
        "",
        f"The final skills table `ad_skills` in DuckDB has {len(table):,} skill mentions across "
        f"{n_ads_with:,} of {len(ads):,} data and analytics ads.",
        "",
        "## Limitations",
        "",
        "- The silver labels come from an LLM, not from people. Fill the gold sheet "
        "`docs/human_validation/skills_gold.csv` (local only, because it contains ad text) and "
        "run `make revalidate`.",
        "- One annotator, 100 ads: per-group estimates for rare groups rest on few positives.",
        "",
    ]
    REPORT.write_text("\n".join(lines))
    summary = {
        "final": final,
        "preliminary": preliminary,
        "threshold": chosen_thr,
        "rows": len(table),
    }
    (PROCESSED / "phase3_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
