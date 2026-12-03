"""Phase 7: evaluate retrieval and the grounded assistant on a SILVER golden set.

Golden set (template-generated from the data, so silver):
  - lookup (10): find one specific ad; relevance = that job_id
  - aggregate (10): shares / medians; reference = independent pandas computation
  - comparison (10): sponsor vs non-sponsor; reference = independent pandas computation
  - unanswerable (10): out of scope or not in the data; expected = refusal
Retrieval metrics use 30 lookup queries (the 10 above plus 20 more), with ablations.

Run: make evaluate
"""

from __future__ import annotations

import json
import re
import statistics
import time
from datetime import UTC, datetime

import numpy as np
import pandas as pd
from pydantic import BaseModel

from sponsorscope.analysis.data import load
from sponsorscope.config import DOCS, EVAL, PROCESSED
from sponsorscope.generation.answer import REFUSE_RERANK, Assistant, load_prompt
from sponsorscope.guardrails.injection import wrap_untrusted
from sponsorscope.llm import (
    QUOTA_NOTE,
    SKIP_NOTE,
    LLMClient,
    LLMQuotaExhausted,
    LLMUnavailable,
    usage_summary,
)
from sponsorscope.retrieval.search import Retriever

REPORT = DOCS / "evaluation.md"
GOLD_RETRIEVAL = DOCS / "human_validation" / "retrieval_gold.csv"
GOLD_JUDGE = DOCS / "human_validation" / "judge_gold.csv"
SEED = 7
COMMON_SKILLS = ["SQL", "Python", "Excel", "Power BI", "Tableau", "Machine learning", "Statistics"]
UNANSWERABLE = [
    "What is the Skilled Worker visa application fee?",
    "Which of these employers will sponsor my visa if I apply?",
    "What bonus does the data analyst role at a Tokyo office pay?",
    "Which employer has the best work-life balance according to staff reviews?",
    "How many data analysts did Google hire in 2019?",
    "What is the average salary for data analysts in Paris?",
    "Will I get a job if I learn Python?",
    "Which ad offers a company car and a pension above 20%?",
    "What did the interview process for the Amazon graduate scheme involve?",
    "Which job ads were posted on Reed in 2015?",
]


class JudgeVerdict(BaseModel):
    faithful: bool
    citations_correct: bool
    answers_question: bool


def build_lookup(ads: pd.DataFrame, skills: list[str], n: int, seed: int) -> list[dict]:
    pool = ads[(~ads["is_agency"]) & (ads["seniority"] != "senior")]
    pool = pool.sample(n=min(n, len(pool)), random_state=seed)
    out = []
    for a in pool.itertuples():
        row = ads.loc[ads["job_id"] == a.job_id].iloc[0]
        have = [s for s in skills if row.get(s, False)]
        skill = have[0] if have else None
        q = f"Find the {a.job_title} role at {a.employer_name} in {a.location}" + (
            f" that mentions {skill}." if skill else "."
        )
        out.append(
            {
                "type": "lookup",
                "question": q,
                "relevant": [int(a.job_id)],
                "employer": a.employer_name,
            }
        )
    return out


def build_aggregate(ads: pd.DataFrame, rng) -> list[dict]:
    direct = ads[~ads["is_agency"]]
    entry = direct[direct["seniority"] != "senior"]
    out = []
    for s in COMMON_SKILLS:
        if s in entry.columns:
            out.append(
                {
                    "type": "aggregate",
                    "question": f"What share of non-senior ads mention {s}?",
                    "reference": [round(entry[s].mean() * 100, 1)],
                }
            )
    d = entry[entry["salary_disclosed"]]
    out.append(
        {
            "type": "aggregate",
            "question": "What is the median advertised salary for non-senior ads?",
            "reference": [round(d["salary_mid"].median())],
        }
    )
    d2 = direct[direct["salary_disclosed"]]
    out.append(
        {
            "type": "aggregate",
            "question": "What is the median advertised salary across all direct-employer ads?",
            "reference": [round(d2["salary_mid"].median())],
        }
    )
    out.append(
        {
            "type": "aggregate",
            "question": "What share of all direct-employer ads mention Communication?",
            "reference": [round(direct["Communication"].mean() * 100, 1)]
            if "Communication" in direct
            else [],
        }
    )
    return out[:10]


def build_comparison(ads: pd.DataFrame) -> list[dict]:
    entry = ads[(~ads["is_agency"]) & (ads["seniority"] != "senior")]
    s, n = entry[entry["sponsor_flag"]], entry[~entry["sponsor_flag"]]
    out = []
    for sk in COMMON_SKILLS + ["Stakeholder management", "AWS"]:
        if sk in entry.columns:
            out.append(
                {
                    "type": "comparison",
                    "question": f"Do non-senior ads from licensed sponsors mention {sk} more "
                    "often than non-senior ads from non-sponsors? "
                    "What share of each?",
                    "reference": [round(s[sk].mean() * 100, 1), round(n[sk].mean() * 100, 1)],
                }
            )
    ds, dn = s[s["salary_disclosed"]], n[n["salary_disclosed"]]
    out.append(
        {
            "type": "comparison",
            "question": "What is the median advertised salary for "
            "non-senior ads from licensed sponsors compared with non-sponsors?",
            "reference": [round(ds["salary_mid"].median()), round(dn["salary_mid"].median())],
        }
    )
    return out[:10]


def numbers_in(text: str) -> list[float]:
    return [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*\.?\d*", text or "")]


def numeric_correct(answer: str, ref: list[float], tol: float = 0.15) -> bool:
    got = numbers_in(answer)
    return bool(ref) and all(any(abs(g - r) <= max(tol, abs(r) * 0.005) for g in got) for r in ref)


def retrieval_metrics(retriever: Retriever, queries: list[dict], **kw) -> dict:
    ranks, lat = [], []
    for q in queries:
        t0 = time.perf_counter()
        hits = retriever.search(q["question"], k=10, **kw)
        lat.append(time.perf_counter() - t0)
        ids = [int(h.row["job_id"]) for h in hits]
        r = next((i + 1 for i, j in enumerate(ids) if j in q["relevant"]), None)
        ranks.append(r)
    return {
        "recall@5": float(np.mean([r is not None and r <= 5 for r in ranks])),
        "recall@10": float(np.mean([r is not None for r in ranks])),
        "mrr": float(np.mean([1 / r if r else 0 for r in ranks])),
        "latency_s_median": float(statistics.median(lat)),
        "n": len(queries),
    }


def _failure_line(r) -> str:
    outcome = f"REFUSED: {r.reason}" if r.refused else r.answer[:160]
    return f"- [{r.type}] {r.question} -> {outcome}"


def run() -> dict:
    ads, skills = load()
    ads = ads[ads["in_scope"]]
    rng = np.random.default_rng(SEED)
    lookup_all = build_lookup(ads, skills, 30, SEED)
    golden = (
        lookup_all[:10]
        + build_aggregate(ads, rng)
        + build_comparison(ads)
        + [{"type": "unanswerable", "question": q} for q in UNANSWERABLE]
    )
    EVAL.mkdir(parents=True, exist_ok=True)
    (EVAL / "golden_silver.json").write_text(json.dumps(golden, indent=2, default=str))

    retriever = Retriever()
    ablations = {
        "hybrid + rerank": dict(mode="hybrid", rerank=True),
        "hybrid, no rerank": dict(mode="hybrid", rerank=False),
        "dense + rerank": dict(mode="dense", rerank=True),
        "dense, no rerank": dict(mode="dense", rerank=False),
        "bm25, no rerank": dict(mode="bm25", rerank=False),
    }
    retr = {name: retrieval_metrics(retriever, lookup_all, **kw) for name, kw in ablations.items()}

    llm = LLMClient()
    asst = Assistant(retriever, llm, ads)
    usage0 = usage_summary(llm.cache_dir)
    results = []
    for g in golden:
        a = asst.ask(g["question"])
        row = {
            **g,
            "answer": a.answer,
            "refused": a.refused,
            "route": a.route,
            "mode": a.mode,
            "cited_ids": [c.job_id for c in a.citations],
            "latency_s": a.latency_s,
            "reason": a.reason,
        }
        if g["type"] == "lookup":
            row["correct"] = (not a.refused) and any(j in g["relevant"] for j in row["cited_ids"])
        elif g["type"] in ("aggregate", "comparison"):
            row["correct"] = (not a.refused) and numeric_correct(a.answer, g["reference"])
        else:
            row["correct"] = a.refused
        results.append(row)
    res = pd.DataFrame(results)
    usage1 = usage_summary(llm.cache_dir)

    # LLM judge on answered evidence questions
    judge_note = ""
    judged = []
    chunks = retriever.chunks.drop_duplicates("job_id").set_index("job_id")
    judge_prompt = load_prompt("judge_v1")
    try:
        for r in res[(res["type"] == "lookup") & (~res["refused"])].itertuples():
            ctx = "\n\n".join(
                wrap_untrusted(str(i + 1), chunks.at[j, "text"])
                for i, j in enumerate(r.cited_ids)
                if j in chunks.index
            )
            v = llm.generate(
                "judge_v1",
                judge_prompt.format(question=r.question, answer=r.answer, context=ctx),
                JudgeVerdict,
            )
            judged.append({"question": r.question, "answer": r.answer, **v.model_dump()})
    except LLMUnavailable as exc:
        why = QUOTA_NOTE if isinstance(exc, LLMQuotaExhausted) else SKIP_NOTE
        judge_note = f"LLM judge {why}" + (
            f" (stopped after {len(judged)} verdicts, which are not reported)." if judged else "."
        )
        judged = []
    jdf = pd.DataFrame(judged)

    # metrics
    by_type = res.groupby("type")["correct"].agg(["mean", "count"])
    refused = res[res["refused"]]
    refusal_precision = (refused["type"] == "unanswerable").mean() if len(refused) else float("nan")
    refusal_recall = res.loc[res["type"] == "unanswerable", "refused"].mean()
    lat = res["latency_s"]
    tokens = {k: usage1[k] - usage0[k] for k in ("calls", "input_tokens", "output_tokens")}

    # gold sheets (local only: contain answers quoting ads)
    GOLD_RETRIEVAL.parent.mkdir(parents=True, exist_ok=True)
    res.assign(gold_correct="", notes="").to_csv(GOLD_RETRIEVAL, index=False)
    if not jdf.empty:
        jdf.head(20).assign(gold_faithful="", gold_citations_correct="", notes="").to_csv(
            GOLD_JUDGE, index=False
        )

    pct = lambda x: "n/a" if pd.isna(x) else f"{x:.0%}"  # noqa: E731
    lines = [
        "# Phase 7: Assistant evaluation",
        "",
        f"Generated {datetime.now(UTC):%Y-%m-%d %H:%M UTC} by `make evaluate`. "
        "Answer modes: "
        + ", ".join(f"{k} {v}" for k, v in res["mode"].value_counts().items())
        + f" (LLM `{llm.model}`; `extractive` means no LLM answer, e.g. quota used up). "
        f"Refusal threshold: rerank logit < {REFUSE_RERANK}.",
        "",
        "**All metrics in this file are silver-label estimates.** The golden set was generated "
        "from the data by templates (data/eval/golden_silver.json). Reference numbers come from "
        "an independent pandas computation.",
        "",
        "## Retrieval (30 lookup queries, silver relevance = the source ad)",
        "",
        "| configuration | Recall@5 | Recall@10 | MRR | median latency |",
        "|---|---:|---:|---:|---:|",
        *[
            f"| {k} | {v['recall@5']:.2f} | {v['recall@10']:.2f} | {v['mrr']:.2f} | "
            f"{v['latency_s_median']:.2f}s |"
            for k, v in retr.items()
        ],
        "",
        "## End to end (40 questions)",
        "",
        "| type | n | correct |",
        "|---|---:|---:|",
        *[f"| {t} | {int(r['count'])} | {pct(r['mean'])} |" for t, r in by_type.iterrows()],
        f"| **all** | {len(res)} | {pct(res['correct'].mean())} |",
        "",
        f"- Refusal precision (refused questions that were truly unanswerable): "
        f"{pct(refusal_precision)} of {len(refused)} refusals",
        f"- Refusal recall (unanswerable questions refused): {pct(refusal_recall)}",
        f"- Latency: median {lat.median():.2f}s, p90 {lat.quantile(0.9):.2f}s",
        f"- LLM use during this run: {tokens['calls']} calls, {tokens['input_tokens']:,} input "
        f"and {tokens['output_tokens']:,} output tokens (cached calls are not counted)",
        "",
        "## Faithfulness and citation accuracy (LLM judge, silver)",
        "",
    ]
    if judge_note:
        lines.append(judge_note)
    elif jdf.empty:
        lines.append("No answered evidence questions to judge.")
    else:
        lines += [
            f"- Judged answers: {len(jdf)}",
            f"- Faithful: {pct(jdf['faithful'].mean())}",
            f"- Citations correct: {pct(jdf['citations_correct'].mean())}",
            f"- Answers the question: {pct(jdf['answers_question'].mean())}",
            "- The judge is the same model family as the generator, so it is likely lenient. "
            "Validate it with `docs/human_validation/judge_gold.csv` (20 answers).",
        ]
    lines += [
        "",
        "## Failures",
        "",
        *[_failure_line(r) for r in res[~res["correct"]].itertuples()][:15],
        "",
        "## Limitations",
        "",
        "- Lookup questions name the employer and title, so they are easier than real user "
        "questions, and retrieval scores are optimistic.",
        "- Aggregate and comparison questions are answered by a computed-statistics route, so "
        "their accuracy mostly tests question routing and parsing.",
        "- 10 questions per type: each percentage carries about ±30 points of sampling error.",
        "",
    ]
    REPORT.write_text("\n".join(lines))
    out = {
        "retrieval": retr,
        "correct": float(res["correct"].mean()),
        "refusal_precision": refusal_precision,
        "tokens": tokens,
    }
    (PROCESSED / "phase7_summary.json").write_text(json.dumps(out, indent=2, default=float))
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, default=float))
