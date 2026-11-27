"""Offline retrieval eval: recall@k and nDCG@k for keyword vs vector vs hybrid.

Usage:  python -m eval.run_eval [--min-ndcg 0.5]
Exit code 1 if hybrid nDCG@10 falls below the threshold -> usable as a CI regression gate.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

from app.embeddings import get_embedder
from app.search import SearchIndex
from app.store import Job, JobStore

ROOT = pathlib.Path(__file__).resolve().parent.parent


def recall_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    return len(set(ranked[:k]) & relevant) / len(relevant)


def ndcg_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    dcg = sum(1 / math.log2(i + 2) for i, d in enumerate(ranked[:k]) if d in relevant)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(len(relevant), k)))
    return dcg / ideal


def build_index() -> SearchIndex:
    store = JobStore(get_embedder())
    store.upsert([Job(**j) for j in json.loads((ROOT / "data/jobs.json").read_text())])
    jobs, mat = store.load_active()
    return SearchIndex(jobs, mat, store.embedder)


def evaluate(index: SearchIndex, queries: list[dict], k: int = 10) -> dict[str, dict[str, float]]:
    report = {}
    for mode in ("keyword", "vector", "hybrid"):
        r, n = [], []
        for item in queries:
            ranked = [j.id for j, _ in index.search(item["q"], k, mode)]
            rel = set(item["relevant"])
            r.append(recall_at_k(ranked, rel, 5))
            n.append(ndcg_at_k(ranked, rel, k))
        report[mode] = {"recall@5": sum(r) / len(r), f"ndcg@{k}": sum(n) / len(n)}
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-ndcg", type=float, default=0.0)
    args = ap.parse_args()
    queries = json.loads((ROOT / "eval/queries.json").read_text())
    report = evaluate(build_index(), queries)
    print(f"{'mode':<9}{'recall@5':>10}{'ndcg@10':>10}")
    for mode, m in report.items():
        print(f"{mode:<9}{m['recall@5']:>10.3f}{m['ndcg@10']:>10.3f}")
    sys.exit(0 if report["hybrid"]["ndcg@10"] >= args.min_ndcg else 1)
