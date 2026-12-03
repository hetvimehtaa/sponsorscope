"""Retrieval tests with SYNTHETIC chunks and toy embedding/rerank functions (no models)."""

import numpy as np
import pandas as pd

from sponsorscope.retrieval.index import chunk_text
from sponsorscope.retrieval.search import Retriever, apply_filters, rrf

VOCAB = ["python", "excel", "nhs", "finance"]


def toy_embed(text):
    v = np.array([text.lower().count(w) for w in VOCAB], dtype=float) + 1e-6
    return v / np.linalg.norm(v)


def make():
    chunks = pd.DataFrame(
        {
            "chunk_id": ["1-0", "2-0", "3-0", "3-1"],
            "job_id": [1, 2, 3, 3],
            "text": [
                "Python data analyst role",
                "Excel reporting for NHS trust",
                "Finance analyst with Excel",
                "Finance analyst Python modelling",
            ],
            "sponsor_flag": [True, False, True, True],
            "seniority": ["entry", "entry", "mid", "mid"],
            "employer": ["Emp A", "Emp B", "Emp C", "Emp C"],
            "title": ["T1", "T2", "T3", "T3"],
            "url": ["u1", "u2", "u3", "u3"],
        }
    )
    emb = np.vstack([toy_embed(t) for t in chunks["text"]])
    overlap = lambda q, ts: [len(set(q.lower().split()) & set(t.lower().split())) for t in ts]  # noqa: E731
    return Retriever(chunks, emb, embed_fn=toy_embed, rerank_fn=overlap)


def test_rrf_merges():
    assert rrf([[1, 2, 3], [3, 1]])[0] == 1


def test_modes_and_filters():
    r = make()
    assert r.search("python", mode="dense", rerank=False)[0].row["job_id"] in (1, 3)
    assert r.search("nhs excel", mode="bm25", rerank=False)[0].row["job_id"] == 2
    hits = r.search("python", filters={"sponsor_flag": False}, rerank=False)
    assert all(not h.row["sponsor_flag"] for h in hits)
    assert apply_filters(r.chunks, {"seniority": ["entry"]}).sum() == 2


def test_one_hit_per_ad_and_rerank():
    hits = make().search("finance analyst python", k=5)
    ids = [h.row["job_id"] for h in hits]
    assert len(ids) == len(set(ids)) and ids[0] == 3


def test_chunking():
    text = " ".join(f"w{i}" for i in range(400))
    ch = chunk_text(text, size=180, overlap=30)
    assert len(ch) == 3 and ch[1].split()[0] == "w150"
