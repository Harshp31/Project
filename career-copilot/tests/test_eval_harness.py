import json, pathlib
from copilot.agent import Agent
from copilot.fakes import FakeBackend
from copilot.memory import Memory
from eval.run_eval import oracle_client, run

def test_harness_scores_a_perfect_agent_perfectly():
    cases = json.loads((pathlib.Path(__file__).parent.parent / "eval/cases.json").read_text())
    rep = run(Agent(oracle_client(), FakeBackend(), Memory()), cases)
    assert rep["tool_acc"] == 1.0 and rep["schema_valid"] == 1.0 and rep["rec_acc"] == 1.0
