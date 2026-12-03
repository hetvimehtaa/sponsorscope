"""Build the retrieval index: chunk ads with metadata, embed with BGE-small, store FAISS.

Run: python -m sponsorscope.retrieval.index
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from sponsorscope.config import DB_PATH, PROCESSED
from sponsorscope.ingest.warehouse import connect

INDEX_DIR = PROCESSED / "index"
EMB_MODEL = "BAAI/bge-small-en-v1.5"
CHUNK_WORDS = 180
OVERLAP = 30


def chunk_text(text: str, size: int = CHUNK_WORDS, overlap: int = OVERLAP) -> list[str]:
    words = (text or "").split()
    if not words:
        return []
    step = size - overlap
    return [" ".join(words[i : i + size]) for i in range(0, max(len(words) - overlap, 1), step)]


def build_chunks(ads: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for a in ads.itertuples():
        header = f"{a.job_title} at {a.employer_name} ({a.location})."
        for k, c in enumerate(chunk_text(a.description)):
            rows.append(
                {
                    "chunk_id": f"{a.job_id}-{k}",
                    "job_id": a.job_id,
                    "text": f"{header} {c}",
                    "employer": a.employer_name,
                    "title": a.job_title,
                    "location": a.location,
                    "region": a.region,
                    "sponsor_flag": bool(a.sponsor_flag),
                    "seniority": a.seniority,
                    "role_family": a.role_family,
                    "is_agency": bool(a.is_agency),
                    "date_posted": str(a.date_posted)[:10],
                    "url": a.job_url,
                    "salary_mid": a.salary_mid,
                }
            )
    return pd.DataFrame(rows)


def build() -> dict:
    import faiss
    from sentence_transformers import SentenceTransformer

    from sponsorscope.analysis.data import load

    con = connect(DB_PATH)
    ads, _ = load(con)
    # descriptions are PII-redacted at cleaning time (guardrails/pii.py)
    desc = con.execute("SELECT job_id, description FROM ads_clean").df()
    con.close()
    ads = ads[ads["in_scope"]].merge(desc, on="job_id", how="left")
    chunks = build_chunks(ads)
    model = SentenceTransformer(EMB_MODEL, device="cpu")
    emb = model.encode(
        chunks["text"].tolist(), normalize_embeddings=True, batch_size=64, show_progress_bar=False
    ).astype(np.float32)
    index = faiss.IndexFlatIP(emb.shape[1])
    index.add(emb)
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(INDEX_DIR / "dense.faiss"))
    chunks.to_parquet(INDEX_DIR / "chunks.parquet", index=False)
    meta = {
        "model": EMB_MODEL,
        "n_chunks": len(chunks),
        "n_ads": int(chunks["job_id"].nunique()),
        "chunk_words": CHUNK_WORDS,
        "overlap": OVERLAP,
    }
    (INDEX_DIR / "meta.json").write_text(json.dumps(meta, indent=2))
    return meta


if __name__ == "__main__":
    print(build())
