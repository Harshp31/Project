from copilot.agent import Agent
from copilot.fakes import FakeBackend, ScriptedClient, response, text, tool_use
from copilot.memory import Memory

GOOD = {"job_id": "j02", "fit_score": 82, "matched_skills": ["python", "llm"], "gaps": ["tool"],
        "recommendation": "apply", "rationale": "Strong Python and LLM overlap; one small gap."}


def make(*responses):
    client = ScriptedClient(*responses)
    return client, Agent(client, FakeBackend(), Memory())


def test_tool_loop_ends_with_validated_report():
    client, agent = make(
        response(tool_use("score_match", {"job_id": "j02", "candidate_skills": ["python", "llm"]})),
        response(tool_use("submit_fit_report", GOOD, id="t2")),
    )
    r = agent.chat("u1", "s1", "Am I a fit for j02?")
    assert r.report and r.report.fit_score == 82
    assert [c["name"] for c in r.trace.tool_calls] == ["score_match", "submit_fit_report"]
    assert r.trace.input_tokens == 200


def test_invalid_report_is_repaired():
    bad = {**GOOD, "fit_score": 150}
    client, agent = make(
        response(tool_use("submit_fit_report", bad)),
        response(tool_use("submit_fit_report", GOOD, id="t2")),
    )
    r = agent.chat("u1", "s1", "assess j02")
    assert r.report is not None and r.trace.validation_retries == 1
    # the model was shown the validation error, not silently retried
    last_user = client.requests[1]["messages"][-1]["content"][0]
    assert last_user["is_error"] and "fit_score" in last_user["content"]


def test_tool_error_does_not_crash_loop():
    _, agent = make(response(tool_use("get_job", {"job_id": "nope"})), response(text("No such job.")))
    r = agent.chat("u1", "s1", "tell me about nope")
    assert r.report is None and r.text == "No such job."


def test_preferences_persist_across_sessions():
    client, agent = make(
        response(tool_use("save_preference", {"key": "location", "value": "remote"})),
        response(text("Saved.")),
        response(text("Hi again.")),
    )
    agent.chat("u1", "s1", "I only want remote roles")
    agent.chat("u1", "s2", "hello")  # a brand-new session
    assert "remote" in client.requests[2]["system"]


def test_step_limit_prevents_infinite_loops():
    looping = [response(tool_use("search_jobs", {"query": "llm"}, id=f"t{i}")) for i in range(10)]
    client, agent = make(*looping)
    r = agent.chat("u1", "s1", "keep searching")
    assert r.trace.steps == agent.max_steps
