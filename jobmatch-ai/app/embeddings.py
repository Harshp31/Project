"""Pluggable embedders.

Design rationale: retrieval code depends on the `Embedder` interface (encode -> L2-normalised
float32 matrix), never on a specific model. Swap implementations with EMBEDDER=st|hash.
"""
from __future__ import annotations

import hashlib
import os
import re
from typing import Protocol

import numpy as np

_TOKEN = re.compile(r"[a-z0-9+#.]+")


def tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


class Embedder(Protocol):
    name: str
    dim: int

    def encode(self, texts: list[str]) -> np.ndarray: ...


class HashingEmbedder:
    """Dependency-free baseline: hashed unigram+bigram bag of words.

    Lexical, not semantic -- it exists so the pipeline, tests and eval run offline.
    Real semantic gains come from SentenceTransformerEmbedder.
    """

    name = "hash-256"

    def __init__(self, dim: int = 256):
        self.dim = dim

    def _bucket(self, tok: str) -> tuple[int, float]:
        h = int.from_bytes(hashlib.md5(tok.encode()).digest()[:8], "little")
        return h % self.dim, 1.0 if (h >> 63) & 1 else -1.0  # signed hashing reduces collisions bias

    def encode(self, texts: list[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for i, text in enumerate(texts):
            toks = tokenize(text)
            feats = toks + [f"{a}_{b}" for a, b in zip(toks, toks[1:])]
            for f in feats:
                j, sign = self._bucket(f)
                out[i, j] += sign
        norms = np.linalg.norm(out, axis=1, keepdims=True)
        return out / np.clip(norms, 1e-9, None)


class SentenceTransformerEmbedder:
    """Semantic embedder. `pip install sentence-transformers` (downloads the model on first use)."""

    def __init__(self, model: str = "sentence-transformers/all-MiniLM-L6-v2"):
        from sentence_transformers import SentenceTransformer

        self._m = SentenceTransformer(model)
        self.name = model
        self.dim = self._m.get_sentence_embedding_dimension()

    def encode(self, texts: list[str]) -> np.ndarray:
        return np.asarray(self._m.encode(texts, normalize_embeddings=True), dtype=np.float32)


def get_embedder() -> Embedder:
    if os.getenv("EMBEDDER", "hash") == "st":
        return SentenceTransformerEmbedder()
    return HashingEmbedder()
