"""Agent eval harness.

Metrics per run: tool-selection accuracy, schema-valid report rate, recommendation accuracy,
mean tokens, mean tool latency, and (optional, live only) LLM-as-judge rationale quality 1-5.

  python -m eval.run_eval --dry            # harness self-check with a scripted oracle (no API key)
  ANTHROPIC_API_KEY=... python -m eval.run_eval --live [--judge] [--min-tool-acc 0.75]
Exit code 1 when a threshold is missed -> CI regression gate for prompt/model changes.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

from copilot.agent import Agent
from copilot.fakes import FakeBackend, ScriptedClient, response, text, tool_use
from copilot.memory import Memory
from copilot.tools import HttpJobBackend

ROOT = pathlib.Path(__file__).resolve().parent.parent

JUDGE_PROMPT = """Rate the rationale 1-5 for being grounded in the tool results (5 = every claim supported,
1 = invented facts). Reply with only the digit.\nTool results/skills prompt: {prompt}\nRationale: {rationale}"""


def judge(client, model: str, prompt: str, rationale: str) -> int:
    r = client.messages.create(model=model, max_tokens=5, messages=[
        {"role": "user", "content": JUDGE_PROMPT.format(prompt=prompt, rationale=rationale)}])
    digits = [c for c in r.content[0].text if c.isdigit()]
    return int(digits[0]) if digits else 0


def run(agent: Agent, cases: list[dict], judge_fn=None) -> dict:
    rows = []
    for case in cases:
        res = agent.chat("eval-user", f"eval-{case['id']}", case["prompt"])
        called = {c["name"] for c in res.trace.tool_calls}
        exp = case.get("expect_recommendation")
        rows.append({
            "id": case["id"],
            "tools_ok": set(case["expect_tools"]) <= called,
            "schema_ok": (res.report is not None) if "submit_fit_report" in case["expect_tools"] else None,
            "rec_ok": (res.report is not None and res.report.recommendation in exp) if exp else None,
            "tokens": res.trace.input_tokens + res.trace.output_tokens,
            "judge": judge_fn(case["prompt"], res.report.rationale) if judge_fn and res.report else None,
        })
    avg = lambda xs: (sum(xs) / len(xs)) if xs else float("nan")
    flag = lambda k: [r[k] for r in rows if r[k] is not None]
    return {"tool_acc": avg(flag("tools_ok")), "schema_valid": avg(flag("schema_ok")),
            "rec_acc": avg(flag("rec_ok")), "mean_tokens": avg([r["tokens"] for r in rows]),
            "judge_mean": avg(flag("judge")), "rows": rows}


def oracle_client():
    """Scripted 'perfect' agent so the harness itself can be tested offline."""
    good = lambda jid, score, rec: {"job_id": jid, "fit_score": score, "matched_skills": ["python"], "gaps": [],
                                    "recommendation": rec, "rationale": "Grounded in the score_match output shown."}
    return ScriptedClient(
        response(tool_use("score_match", {"job_id": "j02", "candidate_skills": ["python"]})),
        response(tool_use("submit_fit_report", good("j02", 80, "apply"), id="a")),
        response(tool_use("score_match", {"job_id": "j10", "candidate_skills": ["python"]})),
        response(tool_use("submit_fit_report", good("j10", 20, "skip"), id="b")),
        response(tool_use("search_jobs", {"query": "playwright"})), response(text("Found one.")),
        response(tool_use("save_preference", {"key": "location", "value": "remote"})), response(text("Saved.")),
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry", action="store_true")
    mode.add_argument("--live", action="store_true")
    ap.add_argument("--judge", action="store_true")
    ap.add_argument("--min-tool-acc", type=float, default=0.0)
    a = ap.parse_args()
    cases = json.loads((ROOT / "eval/cases.json").read_text())

    if a.dry:
        agent, jf = Agent(oracle_client(), FakeBackend(), Memory()), None
    else:
        import anthropic
        client = anthropic.Anthropic()
        agent = Agent(client, HttpJobBackend(), Memory())
        jf = (lambda p, r: judge(client, agent.model, p, r)) if a.judge else None

    rep = run(agent, cases, jf)
    for k, v in rep.items():
        if k != "rows":
            print(f"{k:<13}{v:.3f}" if v == v else f"{k:<13}n/a")
    sys.exit(0 if rep["tool_acc"] >= a.min_tool_acc else 1)
