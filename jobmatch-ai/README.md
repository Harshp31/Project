# JobMatch AI

Semantic job search and recommendation API: hybrid retrieval (BM25 + embeddings, fused with
Reciprocal Rank Fusion), skill-based personalisation, and an incremental index that re-embeds
only new or changed postings.

## Run

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload          # http://localhost:8000/docs
pytest -q
python -m eval.run_eval                # recall@5 / nDCG@10: keyword vs vector vs hybrid
```

Semantic embeddings: `pip install sentence-transformers` then `EMBEDDER=st uvicorn app.main:app`.
The default `hash` embedder is lexical and exists so everything runs offline.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/search?q=&k=&mode=keyword\|vector\|hybrid` | Ranked jobs |
| POST | `/recommend` | `{summary, skills}` -> personalised ranking |
| POST | `/jobs` | Upsert jobs; returns how many were re-embedded vs skipped |
| DELETE | `/jobs/{id}` | Expire a job |

## Layout

- `app/embeddings.py` pluggable embedder interface
- `app/store.py` SQLite store + content-hash incremental indexing
- `app/search.py` BM25, RRF fusion, personalisation re-rank
- `eval/` labelled queries + metrics script (`--min-ndcg` makes it a CI gate)

## Still to do before the resume bullets are fully true

- [ ] Swap `store.py` to Postgres + pgvector (only that file changes)
- [ ] Celery worker that ingests/refreshes postings on a schedule
- [ ] Dockerfile + docker-compose (api, postgres, redis, worker)
- [ ] Redis cache for hot queries + rate limiting
- [ ] Replace sample data with a real jobs dataset; grow `eval/queries.json` to 30-50 queries
- [ ] Run with `EMBEDDER=st`, record the real numbers
- [ ] Deploy and get real users
