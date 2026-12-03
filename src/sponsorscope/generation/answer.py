"""Grounded assistant: routes aggregate questions to computed statistics, answers evidence
questions from retrieved ads with citations, and refuses when evidence is weak.

Uses the LLM when available; otherwise falls back to an extractive answer (the top cited ads).
"""

from __future__ import annotations

import os
import re
import time
from pathlib import Path

import pandas as pd
from pydantic import BaseModel, Field

from sponsorscope.config import ROOT
from sponsorscope.guardrails.injection import validate_question, wrap_untrusted
from sponsorscope.guardrails.pii import redact
from sponsorscope.llm import LLMClient, LLMQuotaExhausted, LLMUnavailable
from sponsorscope.retrieval.search import Hit, Retriever
from sponsorscope.skills.taxonomy import skill_to_group

PROMPT_VERSION = "answer_v1"
PROMPT = (
    (ROOT / "prompts" / f"{PROMPT_VERSION}.md").read_text()
    if (ROOT / "prompts" / f"{PROMPT_VERSION}.md").exists()
    else ""
)
# Cross-encoder logit below which evidence counts as weak. 0.0 was fixed before evaluation.
# Sensitivity (docs/evaluation.md): -3.0 answers more real lookups but refuses fewer
# unanswerable questions (40% vs 60% on the silver set).
REFUSE_RERANK = float(os.environ.get("REFUSE_RERANK", "0.0"))
TOP_K = 5

AGGREGATE = re.compile(
    r"(?i)\b(how many|what (?:share|percentage|proportion|fraction)|percent|average|median|"
    r"most common|how often|how common|how frequently)\b"
)
ADVICE = re.compile(
    r"(?i)\b(will i get|can i get|should i|am i eligible|my visa|my chances|"
    r"immigration advice|which job should i)\b"
)


class Citation(BaseModel):
    n: int
    job_id: int
    employer: str
    title: str
    url: str | None = None


class Answer(BaseModel):
    question: str
    answer: str
    refused: bool = False
    reason: str | None = None
    route: str = "evidence"
    citations: list[Citation] = Field(default_factory=list)
    mode: str = "extractive"
    prompt_version: str = PROMPT_VERSION
    latency_s: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0


class LLMAnswer(BaseModel):
    answer: str
    cited: list[int] = Field(default_factory=list)
    refused: bool = False


def _skills_in(q: str) -> list[str]:
    ql = q.lower()
    return [s for s in skill_to_group() if re.search(rf"(?<!\w){re.escape(s.lower())}(?!\w)", ql)]


def aggregate_answer(q: str, ads: pd.DataFrame) -> Answer:
    """Answer 'what share / how many / median pay' questions with computed numbers."""
    df = ads[~ads["is_agency"] & ads.get("in_scope", True)]
    scope = "direct-employer ads"
    if re.search(r"(?i)non-senior|junior and mid|entry and mid", q):
        df, scope = df[df["seniority"] != "senior"], "non-senior direct-employer ads"
    elif re.search(r"(?i)\b(graduate|entry|junior)\b", q):
        df, scope = df[df["seniority"] == "entry"], "entry-level (by title) direct-employer ads"
    groups = {"all": df}
    if re.search(r"(?i)sponsor", q):
        groups = {
            "licensed sponsors": df[df["sponsor_flag"]],
            "non-sponsors": df[~df["sponsor_flag"]],
        }
    skills = [s for s in _skills_in(q) if s in df.columns]
    parts = []
    if re.search(r"(?i)salary|pay|£", q):
        for name, g in groups.items():
            d = g[g["salary_disclosed"]]
            if len(d):
                parts.append(
                    f"{name}: median advertised salary £{d['salary_mid'].median():,.0f} "
                    f"(n = {len(d):,} ads with a disclosed salary)"
                )
    for s in skills:
        for name, g in groups.items():
            if len(g):
                parts.append(f"{name}: {g[s].mean():.1%} of {len(g):,} ads mention {s}")
    if not parts:
        return Answer(
            question=q,
            answer="",
            refused=True,
            route="aggregate",
            reason="I could not map this question to a computable statistic "
            "(name a skill from the taxonomy, or ask about salary).",
        )
    return Answer(
        question=q,
        route="aggregate",
        mode="computed",
        answer=f"Computed over {scope} (one snapshot of Reed.co.uk): " + "; ".join(parts) + ".",
    )


def _citations(hits: list[Hit]) -> list[Citation]:
    return [
        Citation(
            n=i + 1,
            job_id=int(h.row["job_id"]),
            employer=h.row["employer"],
            title=h.row["title"],
            url=h.row.get("url"),
        )
        for i, h in enumerate(hits)
    ]


class Assistant:
    def __init__(
        self,
        retriever: Retriever | None = None,
        llm: LLMClient | None = None,
        ads: pd.DataFrame | None = None,
        refuse_below: float = REFUSE_RERANK,
    ):
        self.retriever = retriever or Retriever()
        self.llm = llm or LLMClient(attempts=2)  # answer fast; fall back to extractive
        self.ads = ads
        self.refuse_below = refuse_below

    def ask(
        self, question: str, filters: dict | None = None, mode: str = "hybrid", rerank: bool = True
    ) -> Answer:
        t0 = time.perf_counter()
        q = validate_question(question)
        if ADVICE.search(q):
            return Answer(
                question=q,
                answer="",
                refused=True,
                route="out_of_scope",
                reason="This tool describes job adverts. It does not give careers or "
                "immigration advice.",
            )
        if AGGREGATE.search(q) and self.ads is not None:
            a = aggregate_answer(q, self.ads)
            a.latency_s = time.perf_counter() - t0
            return a
        hits = self.retriever.search(q, k=TOP_K, mode=mode, rerank=rerank, filters=filters)
        if not hits or (rerank and hits[0].score < self.refuse_below):
            return Answer(
                question=q,
                answer="",
                refused=True,
                reason="Not enough evidence in the collected adverts.",
                latency_s=time.perf_counter() - t0,
            )
        cites = _citations(hits)
        context = "\n\n".join(
            wrap_untrusted(
                str(c.n),
                f"{c.title} | {c.employer} | sponsor={h.row['sponsor_flag']}"
                f"\n{redact(h.row['text'])}",
            )
            for c, h in zip(cites, hits, strict=True)
        )
        try:
            from sponsorscope.llm import usage_summary

            before = usage_summary(self.llm.cache_dir)
            res = self.llm.generate(
                PROMPT_VERSION, PROMPT.format(question=q, context=context), LLMAnswer
            )
            after = usage_summary(self.llm.cache_dir)
            used = [c for c in cites if c.n in set(res.cited)]
            if res.refused or not used:
                return Answer(
                    question=q,
                    answer=res.answer,
                    refused=True,
                    mode="llm",
                    reason="The model found the evidence insufficient.",
                    latency_s=time.perf_counter() - t0,
                )
            return Answer(
                question=q,
                answer=res.answer,
                citations=used,
                mode="llm",
                latency_s=time.perf_counter() - t0,
                input_tokens=after["input_tokens"] - before["input_tokens"],
                output_tokens=after["output_tokens"] - before["output_tokens"],
            )
        except LLMUnavailable as exc:
            why = "LLM quota used up" if isinstance(exc, LLMQuotaExhausted) else "no LLM configured"
            lines = [f"[{c.n}] {c.title}, {c.employer}" for c in cites]
            return Answer(
                question=q,
                mode="extractive",
                citations=cites,
                answer=f"Most relevant adverts ({why}): " + "; ".join(lines),
                latency_s=time.perf_counter() - t0,
            )


def load_prompt(version: str) -> str:
    return (Path(ROOT) / "prompts" / f"{version}.md").read_text()
