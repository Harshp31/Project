"""SQLite-backed job store with an *incremental* embedding index.

Design rationale: jobs are added, edited and expire constantly. Re-embedding the whole corpus
on every change is wasteful, so each row stores a content hash; upsert re-embeds only rows
whose hash changed. Expired jobs are soft-deleted (active=0) and drop out of search.
Swapping SQLite+numpy for Postgres+pgvector only changes this file.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass

import numpy as np

from .embeddings import Embedder


@dataclass
class Job:
    id: str
    title: str
    company: str
    location: str
    skills: list[str]
    description: str

    @property
    def text(self) -> str:
        return f"{self.title}. {' '.join(self.skills)}. {self.description}"


SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
  id TEXT PRIMARY KEY, title TEXT, company TEXT, location TEXT,
  skills TEXT, description TEXT,
  content_hash TEXT, embedding BLOB, active INTEGER DEFAULT 1
);
"""


class JobStore:
    def __init__(self, embedder: Embedder, path: str = ":memory:"):
        self.embedder = embedder
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript(SCHEMA)

    @staticmethod
    def _hash(job: Job) -> str:
        return hashlib.sha256(job.text.encode()).hexdigest()

    def upsert(self, jobs: list[Job]) -> dict[str, int]:
        existing = dict(self.db.execute("SELECT id, content_hash FROM jobs"))
        changed = [j for j in jobs if existing.get(j.id) != self._hash(j)]
        if changed:
            vecs = self.embedder.encode([j.text for j in changed])  # one batched call
            for j, v in zip(changed, vecs):
                self.db.execute(
                    "INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?,?,?,1)",
                    (j.id, j.title, j.company, j.location, json.dumps(j.skills),
                     j.description, self._hash(j), v.astype(np.float32).tobytes()),
                )
            self.db.commit()
        return {"received": len(jobs), "re_embedded": len(changed), "skipped": len(jobs) - len(changed)}

    def expire(self, job_id: str) -> None:
        self.db.execute("UPDATE jobs SET active=0 WHERE id=?", (job_id,))
        self.db.commit()

    def load_active(self) -> tuple[list[Job], np.ndarray]:
        rows = self.db.execute(
            "SELECT id,title,company,location,skills,description,embedding FROM jobs WHERE active=1 ORDER BY id"
        ).fetchall()
        jobs = [Job(r[0], r[1], r[2], r[3], json.loads(r[4]), r[5]) for r in rows]
        mat = (np.vstack([np.frombuffer(r[6], dtype=np.float32) for r in rows])
               if rows else np.zeros((0, self.embedder.dim), dtype=np.float32))
        return jobs, mat
