from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class FitReport(BaseModel):
    """The agent's *final* answer. Its JSON schema is handed to the model as a tool, so the
    model must produce this shape, and we validate it again on our side."""

    job_id: str
    fit_score: int = Field(ge=0, le=100)
    matched_skills: list[str]
    gaps: list[str]
    recommendation: Literal["apply", "apply_after_upskilling", "skip"]
    rationale: str = Field(min_length=20)
