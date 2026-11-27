"""Test doubles: a scripted LLM client and an in-memory job backend. No network, no API key."""
from types import SimpleNamespace as NS

JOBS = {
    "j02": {"id": "j02", "title": "LLM Engineer Intern", "company": "Textwise",
            "skills": ["python", "llm", "prompt", "engineering", "tool", "use"]},
    "j10": {"id": "j10", "title": "QA Automation Intern", "company": "TestHub",
            "skills": ["selenium", "playwright", "postman"]},
}


class FakeBackend:
    def search(self, q, k=5):
        return [j for j in JOBS.values() if any(w in (j["title"] + " ".join(j["skills"])).lower() for w in q.lower().split())][:k]

    def get(self, job_id):
        return JOBS.get(job_id)


def tool_use(name, input, id="t1"):
    return NS(type="tool_use", id=id, name=name, input=input)


def text(t):
    return NS(type="text", text=t)


def response(*blocks, tokens=(100, 20)):
    return NS(content=list(blocks), usage=NS(input_tokens=tokens[0], output_tokens=tokens[1]))


class ScriptedClient:
    """messages.create() pops the next scripted response; records every request for assertions."""

    def __init__(self, *responses):
        self.queue, self.requests = list(responses), []
        self.messages = NS(create=self._create)

    def _create(self, **kw):
        self.requests.append(kw)
        return self.queue.pop(0)
