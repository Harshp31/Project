"""Hybrid retrieval: BM25 + vector similarity fused with Reciprocal Rank Fusion, then personalised.

Design rationale:
- BM25 nails exact terms ("FastAPI", "pgvector"); embeddings catch paraphrase ("build agents" ~ "LLM tools").
- RRF fuses *ranks*, not scores, so we never have to calibrate BM25 scores against cosine scores.
- Personalisation is a small, explainable re-rank on top (skill overlap), not a black box.
"""
from __future__ import annotations

import math
from collections import Counter

import numpy as np

from .embeddings import tokenize
from .store import Job


class BM25:
    def __init__(self, docs: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.docs, self.k1, self.b = docs, k1, b
        self.N = len(docs)
        self.avgdl = sum(map(len, docs)) / max(self.N, 1)
        df = Counter(t for d in docs for t in set(d))
        self.idf = {t: math.log(1 + (self.N - n + 0.5) / (n + 0.5)) for t, n in df.items()}
        self.tf = [Counter(d) for d in docs]

    def scores(self, query: list[str]) -> np.ndarray:
        out = np.zeros(self.N, dtype=np.float32)
        for i, (tf, d) in enumerate(zip(self.tf, self.docs)):
            norm = self.k1 * (1 - self.b + self.b * len(d) / max(self.avgdl, 1e-9))
            out[i] = sum(self.idf.get(t, 0) * tf[t] * (self.k1 + 1) / (tf[t] + norm) for t in query if t in tf)
        return out


def rrf(rankings: list[list[int]], k: int = 60) -> dict[int, float]:
    fused: dict[int, float] = {}
    for ranking in rankings:
        for rank, idx in enumerate(ranking):
            fused[idx] = fused.get(idx, 0.0) + 1.0 / (k + rank + 1)
    return fused


class SearchIndex:
    def __init__(self, jobs: list[Job], vectors: np.ndarray, embedder):
        self.jobs, self.vectors, self.embedder = jobs, vectors, embedder
        self.bm25 = BM25([tokenize(j.text) for j in jobs])

    def _order(self, scores: np.ndarray) -> list[int]:
        return [int(i) for i in np.argsort(-scores) if scores[i] > 0]

    def keyword(self, q: str) -> list[int]:
        return self._order(self.bm25.scores(tokenize(q)))

    def vector(self, q: str) -> list[int]:
        qv = self.embedder.encode([q])[0]
        return self._order(self.vectors @ qv)

    def hybrid(self, q: str, depth: int = 50) -> list[int]:
        fused = rrf([self.keyword(q)[:depth], self.vector(q)[:depth]])
        return sorted(fused, key=fused.get, reverse=True)

    def search(self, q: str, k: int = 10, mode: str = "hybrid", profile_skills: list[str] | None = None):
        order = {"keyword": self.keyword, "vector": self.vector, "hybrid": self.hybrid}[mode](q)
        results = [(self.jobs[i], 1.0 / (rank + 1)) for rank, i in enumerate(order)]
        if profile_skills:
            have = {s.lower() for s in profile_skills}
            def boosted(item):
                job, base = item
                overlap = len(have & set(job.skills)) / max(len(job.skills), 1)
                return base * (1 + 0.5 * overlap)   # max +50%; transparent, tunable
            results.sort(key=boosted, reverse=True)
        return results[:k]
