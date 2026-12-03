"""FastAPI service: /health, /ask, /skills, /pay.

Run: make api   (uvicorn sponsorscope.api.main:app)
"""

from __future__ import annotations

import json
import logging
import time
from functools import lru_cache
from typing import Literal

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from sponsorscope.config import PROCESSED
from sponsorscope.guardrails.injection import InvalidQuestion

log = logging.getLogger("sponsorscope.api")
logging.basicConfig(level=logging.INFO, format="%(message)s")

app = FastAPI(
    title="SponsorScope",
    version="0.1.0",
    description="Evidence about UK graduate data and analytics job ads. "
    "Not careers or immigration advice.",
)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    sponsor_flag: bool | None = None
    seniority: Literal["entry", "mid", "senior"] | None = None
    mode: Literal["hybrid", "dense", "bm25"] = "hybrid"
    rerank: bool = True


def log_event(event: str, **kw) -> None:
    """Structured JSON log line. Callers never pass secrets or ad text."""
    log.info(json.dumps({"event": event, **kw}, default=str))


@lru_cache(maxsize=1)
def assistant():
    from sponsorscope.analysis.data import load
    from sponsorscope.generation.answer import Assistant

    ads, _ = load()
    return Assistant(ads=ads)


@lru_cache(maxsize=256)
def _cached_ask(question: str, sponsor_flag, seniority, mode: str, rerank: bool) -> dict:
    filters = {"sponsor_flag": sponsor_flag, "seniority": seniority}
    return assistant().ask(question, filters=filters, mode=mode, rerank=rerank).model_dump()


@app.get("/health")
def health() -> dict:
    index_ready = (PROCESSED / "index" / "chunks.parquet").exists()
    return {"status": "ok", "index_ready": index_ready}


@app.post("/ask")
def ask(req: AskRequest) -> dict:
    t0 = time.perf_counter()
    hits_before = _cached_ask.cache_info().hits
    try:
        out = _cached_ask(
            req.question.strip(), req.sponsor_flag, req.seniority, req.mode, req.rerank
        )
    except InvalidQuestion as exc:
        log_event("ask_rejected", reason=str(exc))
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    cached = _cached_ask.cache_info().hits > hits_before
    log_event(
        "ask",
        latency_s=round(time.perf_counter() - t0, 3),
        cached=cached,
        refused=out["refused"],
        route=out["route"],
        mode=out["mode"],
        input_tokens=0 if cached else out["input_tokens"],
        output_tokens=0 if cached else out["output_tokens"],
    )
    return {**out, "cached": cached}


def _table(name: str) -> pd.DataFrame:
    path = PROCESSED / name
    if not path.exists():
        raise HTTPException(status_code=503, detail=f"{name} not built yet")
    return pd.read_csv(path).drop(columns="Unnamed: 0", errors="ignore")


@app.get("/skills")
def skills(
    population: Literal["main", "entry", "all_direct", "agency"] = "main",
    top: int = Query(20, ge=1, le=100),
) -> dict:
    t0 = time.perf_counter()
    name = {
        "main": "phase4_compare_main.csv",
        "entry": "phase4_compare_entry.csv",
        "all_direct": "phase4_compare_all_direct.csv",
        "agency": "phase4_compare_agency.csv",
    }[population]
    df = _table(name).head(top)
    log_event("skills", population=population, latency_s=round(time.perf_counter() - t0, 3))
    return {
        "population": population,
        "label": "silver skill extraction; associations only",
        "rows": json.loads(df.to_json(orient="records")),
    }


@app.get("/pay")
def pay() -> dict:
    t0 = time.perf_counter()
    df = _table("phase5_pay_associations.csv")
    summary_path = PROCESSED / "phase5_summary.json"
    summary = json.loads(summary_path.read_text()) if summary_path.exists() else {}
    log_event("pay", latency_s=round(time.perf_counter() - t0, 3))
    return {"summary": summary, "rows": json.loads(df.to_json(orient="records"))}
