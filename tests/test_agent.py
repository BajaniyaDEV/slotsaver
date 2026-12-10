"""Agent tests. A fake LLM and fake API replies are used, so no API key or network is needed."""

import json
from types import SimpleNamespace

import pytest

from agent import agent as agent_mod
from agent import tools


class FakeMessage(SimpleNamespace):
    def model_dump(self, exclude_none=True):
        calls = [
            {
                "id": c.id,
                "type": "function",
                "function": {"name": c.function.name, "arguments": c.function.arguments},
            }
            for c in (self.tool_calls or [])
        ]
        return {"role": "assistant", "content": self.content, "tool_calls": calls}


def tool_call(name, args, call_id="call_1"):
    return SimpleNamespace(id=call_id, function=SimpleNamespace(name=name, arguments=json.dumps(args)))


class FakeLLM:
    """Returns the given messages one by one, like the Groq client would."""

    def __init__(self, *messages):
        self.messages = list(messages)
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.requests.append(kwargs)
        return SimpleNamespace(choices=[SimpleNamespace(message=self.messages.pop(0))])


def test_all_prompt_versions_exist():
    assert "no match" in agent_mod.load_prompt("v1")
    for version in ("v2", "v3"):
        text = agent_mod.load_prompt(version)
        for field in ("answer", "tool_used", "why", "sources", "no_match"):
            assert field in text, version
    # v3 fix for q16: always save a draft, never refuse over unknown SMS consent.
    assert "Always call `save_reminder_draft`" in agent_mod.load_prompt("v3")


def test_llm_call_is_retried_once_on_tool_use_failed():
    final = FakeMessage(content='{"answer": "ok", "tool_used": "none", "why": "x"}', tool_calls=None)
    llm = FakeLLM(final)
    real_create = llm.create
    calls = {"n": 0}

    def flaky_create(**kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("Error code: 400 - {'error': {'code': 'tool_use_failed'}}")
        return real_create(**kwargs)

    llm.chat.completions.create = flaky_create
    out = agent_mod.ask("hi", client=llm)
    assert out["answer"] == "ok"
    assert calls["n"] == 2


class ToolUseFailed(Exception):
    """Looks like Groq's BadRequestError: the rejected text is in body["failed_generation"]."""

    def __init__(self, generation):
        super().__init__("Error code: 400 - tool_use_failed")
        self.body = {"code": "tool_use_failed", "failed_generation": generation}


def test_answer_wrapped_in_fake_json_tool_is_recovered():
    answer = {"answer": "Offer it to D. Hassan.", "tool_used": "find_waitlist_match", "why": "slot freed"}
    llm = FakeLLM()
    llm.chat.completions.create = lambda **kw: (_ for _ in ()).throw(
        ToolUseFailed(json.dumps({"name": "json", "arguments": answer}))
    )
    out = agent_mod.ask("Appointment 107 was cancelled.", client=llm)
    assert out["answer"] == "Offer it to D. Hassan."
    assert out["tool_used"] == "find_waitlist_match"


def test_failed_call_to_a_real_tool_is_not_treated_as_an_answer():
    exc = ToolUseFailed(json.dumps({"name": "search_policy", "arguments": {"answer": "x"}}))
    assert agent_mod._answer_in_failed_call(exc) is None
    assert agent_mod._answer_in_failed_call(ToolUseFailed("not json")) is None


def test_other_llm_errors_are_not_retried():
    llm = FakeLLM()
    calls = {"n": 0}

    def broken_create(**kwargs):
        calls["n"] += 1
        raise RuntimeError("invalid api key")

    llm.chat.completions.create = broken_create
    with pytest.raises(RuntimeError):
        agent_mod.ask("hi", client=llm)
    assert calls["n"] == 1


def test_parse_answer_reads_json_inside_code_fence():
    text = '```json\n{"answer": "Yes", "tool_used": "search_policy", "why": "policy question"}\n```'
    out = agent_mod.parse_answer(text)
    assert out["answer"] == "Yes"
    assert out["tool_used"] == "search_policy"
    assert out["no_match"] is False


def test_parse_answer_plain_no_match_text():
    out = agent_mod.parse_answer("No match in the policies.")
    assert out["no_match"] is True
    assert out["tool_used"] == "none"


def test_agent_calls_policy_tool_and_returns_json(monkeypatch):
    seen = {}

    def fake_search(question):
        seen["question"] = question
        return {"match": True, "answer": "Free interpreters.", "sources": []}

    monkeypatch.setitem(tools.TOOLS, "search_policy", fake_search)
    final = json.dumps({
        "answer": "Yes, interpreters are free.",
        "tool_used": "search_policy",
        "why": "It is a policy question.",
        "sources": ["06-language-support.md"],
        "no_match": False,
    })
    llm = FakeLLM(
        FakeMessage(content=None, tool_calls=[tool_call("search_policy", {"question": "interpreter"})]),
        FakeMessage(content=final, tool_calls=None),
    )

    out = agent_mod.ask("Can a patient get a free interpreter?", client=llm)

    assert seen["question"] == "interpreter"
    assert out["tool_used"] == "search_policy"
    assert out["tools_called"] == [{"tool": "search_policy", "args": {"question": "interpreter"}}]
    assert out["sources"] == ["06-language-support.md"]
    # The tool result was sent back to the LLM on the second call.
    assert llm.requests[1]["messages"][-1]["role"] == "tool"


def test_unknown_tool_comes_back_as_error():
    assert "error" in tools.run_tool("delete_everything", {})


def test_api_down_comes_back_as_error(monkeypatch):
    monkeypatch.setenv("API_BASE_URL", "http://127.0.0.1:9")  # nothing listens here
    out = tools.run_tool("search_policy", {"question": "parking"})
    assert "API not reachable" in out["error"]


def test_query_schedule_trims_fields(monkeypatch):
    appt = {"id": 12, "patient_name": "A. Patient", "risk_score": 0.7, "booked_at": "x", "patient_id": 3}
    monkeypatch.setattr(tools, "_get", lambda path, params=None: appt)
    out = tools.query_schedule(appointment_id=12)
    assert out["id"] == 12 and out["risk_score"] == 0.7
    assert "patient_id" not in out


ALL_TOOLS = ["query_schedule", "search_policy", "find_waitlist_match", "save_reminder_draft"]


@pytest.mark.parametrize("name", ALL_TOOLS)
def test_every_tool_has_a_spec(name):
    assert name in tools.TOOLS
    assert name in [s["function"]["name"] for s in tools.TOOL_SPECS]
