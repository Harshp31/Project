import json
import pathlib

from fastapi.testclient import TestClient

from app.embeddings import HashingEmbedder
from app.main import app
from app.search import rrf
from app.store import Job, JobStore

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _jobs():
    return [Job(**j) for j in json.loads((ROOT / "data/jobs.json").read_text())]


def test_rrf_rewards_agreement():
    fused = rrf([[1, 2, 3], [3, 1, 4]])
    assert max(fused, key=fused.get) in (1, 3)
    assert fused[1] > fused[2] and fused[3] > fused[4]


def test_incremental_upsert_only_reembeds_changes():
    store = JobStore(HashingEmbedder())
    jobs = _jobs()
    assert store.upsert(jobs)["re_embedded"] == len(jobs)
    assert store.upsert(jobs) == {"received": len(jobs), "re_embedded": 0, "skipped": len(jobs)}
    jobs[0].description += " Now also Kafka."
    assert store.upsert(jobs)["re_embedded"] == 1


def test_expired_jobs_leave_the_index():
    store = JobStore(HashingEmbedder())
    store.upsert(_jobs())
    store.expire("j01")
    assert "j01" not in [j.id for j in store.load_active()[0]]


def test_api_search_recommend_and_update():
    with TestClient(app) as c:
        top = c.get("/search", params={"q": "fastapi redis backend", "k": 3}).json()
        assert top and top[0]["id"] in {"j01", "j21"}
        rec = c.post("/recommend", json={"summary": "llm agents with tool use", "skills": ["python", "llm"]}).json()
        assert rec[0]["id"] in {"j02", "j13", "j19", "j24"}
        new = {"id": "j99", "title": "Vector DB Intern", "company": "X", "skills": ["pgvector"], "description": "pgvector tuning"}
        assert c.post("/jobs", json=[new]).json()["re_embedded"] == 1
        assert c.post("/jobs", json=[new]).json()["re_embedded"] == 0
