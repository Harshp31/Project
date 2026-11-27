"""The agent loop.

Design rationale:
- The loop is plain Python around `client.messages.create` -- no framework -- so every step is
  inspectable. (LangGraph is worth adding once you need branching/checkpoints; know the raw loop first.)
- Structured output is enforced by making the final answer a *tool call* with a JSON schema, then
  re-validating with Pydantic. On failure we return the validation error as an is_error tool_result
  and let the model repair its output (bounded retries).
- Every tool call is traced (latency, args) and token usage is accumulated -> reliability + cost visibility.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field

from pydantic import ValidationError

from .memory import Memory
from .schemas import FitReport
from .tools import TOOL_SPECS, JobBackend, run_tool

SYSTEM = """You are Career Copilot, an assistant that helps a candidate find and assess jobs.
Use tools to ground every claim in data; never invent jobs or skills.
When asked to assess fit for a job, gather the job and a score_match result, then finish by calling
submit_fit_report exactly once. Save stable user preferences with save_preference.
Known user preferences: {prefs}"""


@dataclass
class Trace:
    tool_calls: list[dict] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    validation_retries: int = 0
    steps: int = 0


@dataclass
class Result:
    text: str
    report: FitReport | None
    trace: Trace


class Agent:
    def __init__(self, client, backend: JobBackend, memory: Memory, model: str | None = None,
                 max_steps: int = 8, max_repairs: int = 2):
        self.client, self.backend, self.memory = client, backend, memory
        self.model = model or os.getenv("COPILOT_MODEL", "claude-sonnet-5-5")
        self.max_steps, self.max_repairs = max_steps, max_repairs

    def chat(self, user_id: str, session_id: str, message: str) -> Result:
        mem, trace, report, text = self.memory, Trace(), None, ""
        mem.append(session_id, "user", message)
        system = SYSTEM.format(prefs=mem.prefs(user_id) or "none yet")

        while trace.steps < self.max_steps:
            trace.steps += 1
            resp = self.client.messages.create(model=self.model, max_tokens=1500, system=system,
                                               tools=TOOL_SPECS, messages=mem.history(session_id))
            trace.input_tokens += resp.usage.input_tokens
            trace.output_tokens += resp.usage.output_tokens
            mem.append(session_id, "assistant", [self._block(b) for b in resp.content])
            text = "".join(b.text for b in resp.content if b.type == "text") or text
            calls = [b for b in resp.content if b.type == "tool_use"]
            if not calls:
                break

            results = []
            for c in calls:
                t0 = time.perf_counter()
                out, is_error = self._execute(c, user_id, trace)
                if c.name == "submit_fit_report" and not is_error:
                    report = FitReport.model_validate(c.input)
                trace.tool_calls.append({"name": c.name, "ms": round((time.perf_counter() - t0) * 1000, 1),
                                         "error": is_error})
                results.append({"type": "tool_result", "tool_use_id": c.id, "content": out, "is_error": is_error})
            mem.append(session_id, "user", results)
            if report:
                break
        return Result(text=text, report=report, trace=trace)

    def _execute(self, call, user_id: str, trace: Trace) -> tuple[str, bool]:
        try:
            if call.name == "submit_fit_report":
                FitReport.model_validate(call.input)
                return "report accepted", False
            return run_tool(call.name, call.input, self.backend,
                            lambda k, v: self.memory.set_pref(user_id, k, v)), False
        except ValidationError as e:
            trace.validation_retries += 1
            if trace.validation_retries > self.max_repairs:
                return f"Validation failed too many times: {e.error_count()} errors", True
            return f"Invalid report, fix and call submit_fit_report again: {e.errors(include_url=False)}", True
        except Exception as e:  # a broken tool must not crash the loop
            return f"tool error: {e}", True

    @staticmethod
    def _block(b) -> dict:
        if b.type == "text":
            return {"type": "text", "text": b.text}
        return {"type": "tool_use", "id": b.id, "name": b.name, "input": b.input}
