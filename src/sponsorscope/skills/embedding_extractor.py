"""Embedding-similarity skill extractor (method 3 of 3), local BGE-small on CPU.

Each ad is split into short segments; a skill is present if any segment's cosine similarity
to the skill's descriptor exceeds a threshold (tuned by cross-validation on the silver set).
"""

from __future__ import annotations

import re
from functools import lru_cache

import numpy as np
import pandas as pd

from sponsorscope.skills.taxonomy import TAXONOMY

MODEL_NAME = "BAAI/bge-small-en-v1.5"
SEG_SPLIT = re.compile(r"(?<=[.!?;•])\s+|\n+|\s[-–•]\s")


def descriptors() -> list[tuple[str, str, str]]:
    return [
        (g, s, f"{s} ({g.replace('_', ' ')} skill)")
        for g, skills in TAXONOMY.items()
        for s in skills
    ]


def segments(text: str, max_words: int = 40) -> list[str]:
    out = []
    for seg in SEG_SPLIT.split(text or ""):
        words = seg.split()
        for i in range(0, len(words), max_words):
            chunk = " ".join(words[i : i + max_words])
            if len(chunk) > 15:
                out.append(chunk)
    return out


@lru_cache(maxsize=1)
def model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL_NAME, device="cpu")


def similarity_matrix(texts: list[str], batch_size: int = 64) -> tuple[np.ndarray, list[tuple]]:
    """Return (n_ads x n_skills) max-segment cosine similarity, and the skill list."""
    desc = descriptors()
    m = model()
    d_emb = m.encode([d[2] for d in desc], normalize_embeddings=True)
    out = np.zeros((len(texts), len(desc)), dtype=np.float32)
    segs, owner = [], []
    for i, t in enumerate(texts):
        s = segments(t) or [t or ""]
        segs.extend(s)
        owner.extend([i] * len(s))
    s_emb = m.encode(segs, normalize_embeddings=True, batch_size=batch_size)
    sims = s_emb @ d_emb.T
    owner = np.array(owner)
    for i in range(len(texts)):
        out[i] = sims[owner == i].max(axis=0)
    return out, [(g, s) for g, s, _ in desc]


def extract_from_sims(sims: np.ndarray, skills: list[tuple], threshold: float) -> list[list]:
    return [[skills[j] for j in np.where(row >= threshold)[0]] for row in sims]


def skills_table(ads: pd.DataFrame, threshold: float) -> pd.DataFrame:
    sims, skills = similarity_matrix(ads["description"].tolist())
    rows = [
        {"job_id": jid, "skill_group": g, "skill": s, "method": "embedding"}
        for jid, found in zip(
            ads["job_id"], extract_from_sims(sims, skills, threshold), strict=True
        )
        for g, s in found
    ]
    return pd.DataFrame(rows, columns=["job_id", "skill_group", "skill", "method"])
