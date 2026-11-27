"""Tool definitions + dispatcher.

Design rationale: tools return *data the model can reason over* (JSON strings), never raise into
the agent loop. A failing tool becomes an `is_error` tool_result so the model can recover.
"""
from __future__ import annotations

import json
import os
from typing import Callable, Protocol

import httpx

from .schemas import FitReport


class JobBackend(Protocol):
    def search(self, q: str, k: int) -> list[dict]: ...
    def get(self, job_id: str) -> dict | None: ...


class HttpJobBackend:
    """Talks to the JobMatch AI service (project 2). Start it with `uvicorn app.main:app`."""

    def __init__(self, base_url: str | None = None):
        self.base = base_url or os.getenv("JOBMATCH_URL", "http://localhost:8000")

    def search(self, q: str, k: int = 5) -> list[dict]:
        return httpx.get(f"{self.base}/search", params={"q": q, "k": k}, timeout=10).raise_for_status().json()

    def get(self, job_id: str) -> dict | None:
        # JobMatch search results carry id/title/company/skills; widen to a /jobs/{id} endpoint later.
        hits = self.search(job_id, 50)
        return next((h for h in hits if h["id"] == job_id), None)


TOOL_SPECS = [
    {"name": "search_jobs",
     "description": "Search the jobs index. Use natural-language queries about skills or roles.",
     "input_schema": {"type": "object", "properties": {
         "query": {"type": "string"}, "k": {"type": "integer", "default": 5}}, "required": ["query"]}},
    {"name": "get_job", "description": "Fetch one job by id.",
     "input_schema": {"type": "object", "properties": {"job_id": {"type": "string"}}, "required": ["job_id"]}},
    {"name": "score_match",
     "description": "Compare the candidate's skills with a job's required skills. Returns matched skills and gaps.",
     "input_schema": {"type": "object", "properties": {
         "job_id": {"type": "string"}, "candidate_skills": {"type": "array", "items": {"type": "string"}}},
         "required": ["job_id", "candidate_skills"]}},
    {"name": "save_preference",
     "description": "Remember a durable user preference (e.g. preferred location, role type) for future sessions.",
     "input_schema": {"type": "object", "properties": {"key": {"type": "string"}, "value": {"type": "string"}},
                      "required": ["key", "value"]}},
    {"name": "submit_fit_report",
     "description": "Submit the FINAL structured fit report. Call this exactly once when the analysis is done.",
     "input_schema": FitReport.model_json_schema()},
]


def run_tool(name: str, args: dict, backend: JobBackend, save_pref: Callable[[str, str], None]) -> str:
    if name == "search_jobs":
        return json.dumps(backend.search(args["query"], args.get("k", 5)))
    if name == "get_job":
        job = backend.get(args["job_id"])
        return json.dumps(job) if job else json.dumps({"error": f"no job {args['job_id']}"})
    if name == "score_match":
        job = backend.get(args["job_id"])
        if not job:
            return json.dumps({"error": f"no job {args['job_id']}"})
        have, need = {s.lower() for s in args["candidate_skills"]}, set(job["skills"])
        return json.dumps({"matched": sorted(have & need), "gaps": sorted(need - have),
                           "coverage": round(len(have & need) / max(len(need), 1), 2)})
    if name == "save_preference":
        save_pref(args["key"], args["value"])
        return json.dumps({"saved": args["key"]})
    return json.dumps({"error": f"unknown tool {name}"})
