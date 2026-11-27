"""FastAPI layer. Run: uvicorn app.main:app --reload"""
from __future__ import annotations

import json
import pathlib
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from .embeddings import get_embedder
from .search import SearchIndex
from .store import Job, JobStore

DATA = pathlib.Path(__file__).resolve().parent.parent / "data" / "jobs.json"


class JobIn(BaseModel):
    id: str
    title: str
    company: str
    location: str = "Remote"
    skills: list[str] = Field(default_factory=list)
    description: str


class Profile(BaseModel):
    summary: str
    skills: list[str] = Field(default_factory=list)


class State:
    store: JobStore
    index: SearchIndex


state = State()


def rebuild_index() -> None:
    jobs, mat = state.store.load_active()
    state.index = SearchIndex(jobs, mat, state.store.embedder)


@asynccontextmanager
async def lifespan(_: FastAPI):
    state.store = JobStore(get_embedder())
    state.store.upsert([Job(**j) for j in json.loads(DATA.read_text())])
    rebuild_index()
    yield


app = FastAPI(title="JobMatch AI", lifespan=lifespan)


def _serialise(results):
    return [{"id": j.id, "title": j.title, "company": j.company, "skills": j.skills, "score": round(s, 4)}
            for j, s in results]


@app.get("/search")
def search(q: str, k: int = Query(10, le=50), mode: str = Query("hybrid", pattern="^(keyword|vector|hybrid)$")):
    return _serialise(state.index.search(q, k, mode))


@app.post("/recommend")
def recommend(profile: Profile, k: int = Query(10, le=50)):
    return _serialise(state.index.search(profile.summary, k, "hybrid", profile.skills))


@app.post("/jobs")
def upsert_jobs(jobs: list[JobIn]):
    stats = state.store.upsert([Job(**j.model_dump()) for j in jobs])
    rebuild_index()
    return stats


@app.delete("/jobs/{job_id}")
def expire_job(job_id: str):
    state.store.expire(job_id)
    rebuild_index()
    return {"expired": job_id}
