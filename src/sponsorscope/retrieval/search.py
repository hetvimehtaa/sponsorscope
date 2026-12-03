"""Dense, BM25 and hybrid (Reciprocal Rank Fusion) retrieval with metadata filters and an
optional cross-encoder reranker. Plain Python: no LangChain or LlamaIndex."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from sponsorscope.retrieval.index import EMB_MODEL, INDEX_DIR

RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
TOKEN = re.compile(r"[a-z0-9+#]+")
RRF_K = 60


def tokenize(text: str) -> list[str]:
    return TOKEN.findall((text or "").lower())


def rrf(rankings: list[list[int]], k: int = RRF_K) -> list[int]:
    scores: dict[int, float] = {}
    for ranking in rankings:
        for r, i in enumerate(ranking):
            scores[i] = scores.get(i, 0.0) + 1.0 / (k + r + 1)
    return sorted(scores, key=lambda i: -scores[i])


def apply_filters(chunks: pd.DataFrame, filters: dict | None) -> np.ndarray:
    mask = np.ones(len(chunks), dtype=bool)
    for k, v in (filters or {}).items():
        if v is None:
            continue
        mask &= (chunks[k].isin(v) if isinstance(v, list | set | tuple) else chunks[k] == v).values
    return mask


@dataclass
class Hit:
    idx: int
    score: float
    row: dict = field(repr=False)


class Retriever:
    def __init__(
        self,
        chunks: pd.DataFrame | None = None,
        embeddings: np.ndarray | None = None,
        embed_fn=None,
        rerank_fn=None,
    ):
        """Load from disk by default; tests inject chunks, embeddings and functions."""
        if chunks is None:
            import faiss

            chunks = pd.read_parquet(INDEX_DIR / "chunks.parquet")
            index = faiss.read_index(str(INDEX_DIR / "dense.faiss"))
            embeddings = index.reconstruct_n(0, index.ntotal)
        self.chunks = chunks.reset_index(drop=True)
        self.emb = embeddings
        self._embed_fn = embed_fn
        self._rerank_fn = rerank_fn
        from rank_bm25 import BM25Okapi

        self.bm25 = BM25Okapi([tokenize(t) for t in self.chunks["text"]])

    def embed(self, q: str) -> np.ndarray:
        if self._embed_fn is None:
            from sentence_transformers import SentenceTransformer

            m = SentenceTransformer(EMB_MODEL, device="cpu")
            self._embed_fn = lambda s: m.encode([QUERY_PREFIX + s], normalize_embeddings=True)[0]
        return self._embed_fn(q)

    def rerank_scores(self, q: str, texts: list[str]) -> np.ndarray:
        if self._rerank_fn is None:
            from sentence_transformers import CrossEncoder

            ce = CrossEncoder(RERANK_MODEL, device="cpu")
            self._rerank_fn = lambda qq, tt: ce.predict([(qq, t) for t in tt])
        return np.asarray(self._rerank_fn(q, texts), dtype=float)

    def dense(self, q: str, mask: np.ndarray, k: int) -> list[int]:
        s = self.emb @ self.embed(q)
        s[~mask] = -np.inf
        return [int(i) for i in np.argsort(-s)[:k] if np.isfinite(s[i])]

    def sparse(self, q: str, mask: np.ndarray, k: int) -> list[int]:
        s = self.bm25.get_scores(tokenize(q))
        s[~mask] = -np.inf
        return [int(i) for i in np.argsort(-s)[:k] if np.isfinite(s[i]) and s[i] > 0]

    def search(
        self,
        q: str,
        k: int = 10,
        mode: str = "hybrid",
        rerank: bool = True,
        filters: dict | None = None,
        pool: int = 50,
        one_per_ad: bool = True,
    ) -> list[Hit]:
        mask = apply_filters(self.chunks, filters)
        if mode == "dense":
            cand = self.dense(q, mask, pool)
        elif mode == "bm25":
            cand = self.sparse(q, mask, pool)
        else:
            cand = rrf([self.dense(q, mask, pool), self.sparse(q, mask, pool)])[:pool]
        scores = np.zeros(len(cand))
        if rerank and cand:
            scores = self.rerank_scores(q, self.chunks.loc[cand, "text"].tolist())
            order = np.argsort(-scores)
            cand, scores = [cand[i] for i in order], scores[order]
        hits, seen = [], set()
        for i, s in zip(cand, scores, strict=True):
            jid = self.chunks.at[i, "job_id"]
            if one_per_ad and jid in seen:
                continue
            seen.add(jid)
            hits.append(Hit(i, float(s), self.chunks.loc[i].to_dict()))
            if len(hits) == k:
                break
        return hits
