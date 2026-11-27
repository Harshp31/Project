# Career Copilot

An LLM agent (Anthropic tool use) that searches jobs, scores resume-to-job fit and returns a
schema-validated `FitReport`, with short-term session memory and long-term user preferences.

## Run

```bash
pip install -r requirements.txt
pytest -q                               # offline, scripted LLM client
python -m eval.run_eval --dry           # harness self-check, no API key

# live (needs the JobMatch AI service running on :8000)
export ANTHROPIC_API_KEY=...
python -m eval.run_eval --live --judge --min-tool-acc 0.75
```

## Design

- `copilot/agent.py` raw tool-use loop: bounded steps, traced tool calls, token accounting
- Structured output = a final `submit_fit_report` tool whose schema is `FitReport`; invalid output is
  returned to the model as an `is_error` tool_result so it can repair itself (bounded retries)
- `copilot/memory.py` session history + durable preferences injected into every new session
- `copilot/tools.py` tools return JSON; failures become error results instead of crashing the loop
- `eval/` tool-selection accuracy, schema-valid rate, recommendation accuracy, optional LLM-as-judge

## Still to do before the resume bullets are fully true

- [ ] Run `--live` and record real numbers (replace the [N] and [X] in the resume)
- [ ] FastAPI wrapper (`POST /chat`) and a minimal UI or CLI
- [ ] Move memory from SQLite to PostgreSQL
- [ ] Rebuild the loop in LangGraph (only claim LangGraph on the resume if you do this)
- [ ] Grow `eval/cases.json` to 30-50 cases, add them to a GitHub Action
- [ ] Deploy and get real users
