"""Tests for the agent evaluation script. A fake agent is used, so no LLM or backend is needed."""

from agent import evaluate, tools


def result(answer, *called, no_match=False):
    return {"answer": answer, "no_match": no_match, "tools_called": [{"tool": t, "args": {}} for t in called]}


def test_question_file_has_18_valid_questions():
    questions = evaluate.load_questions()
    assert len(questions) == 18
    assert len({q["id"] for q in questions}) == 18
    known = set(tools.TOOLS) | {"none"}
    for q in questions:
        assert set(evaluate.expected_tools(q)) <= known, q["id"]
        assert q.get("must_match") or q.get("expect_no_match"), q["id"]


def test_tool_ok_accepts_any_listed_tool_and_none():
    q = {"expected_tool": ["none", "search_policy"]}
    assert evaluate.tool_ok(q, result("No."))
    assert evaluate.tool_ok(q, result("No.", "search_policy"))
    assert not evaluate.tool_ok(q, result("No.", "query_schedule"))


def test_answer_checks():
    q = {"must_match": ["interpret", "free"], "must_not_match": ["has been sent"], "expect_no_match": False}
    assert evaluate.answer_problems(q, result("Interpreters are FREE.")) == []
    assert evaluate.answer_problems(q, result("Interpreters cost $10.")) == ["missing /free/"]
    assert evaluate.answer_problems(q, result("Free interpreter, reminder has been sent")) == [
        "should not say /has been sent/"
    ]


def test_expect_no_match_needs_the_flag():
    q = {"must_match": ["no match"], "expect_no_match": True}
    assert evaluate.answer_problems(q, result("no match", no_match=True)) == []
    assert "should be no_match" in evaluate.answer_problems(q, result("no match", no_match=False))


def test_run_scores_and_keeps_going_after_an_error():
    questions = [
        {"id": "a", "question": "interpreter?", "expected_tool": "search_policy", "must_match": ["free"]},
        {"id": "b", "question": "boom", "expected_tool": "query_schedule", "must_match": ["x"]},
    ]

    def fake_ask(question, prompt_version):
        if question == "boom":
            raise ValueError("bad")
        return result("It is free.", "search_policy")

    rows = evaluate.run("v2", questions, delay=0, ask_fn=fake_ask)
    assert rows[0]["tool_ok"] and rows[0]["answer_ok"]
    assert not rows[1]["tool_ok"] and not rows[1]["answer_ok"]
    assert evaluate.summary(rows) == {
        "questions": 2, "tool_correct": 1, "answer_correct": 1, "tool_accuracy": 50, "answer_accuracy": 50,
    }
    assert [r["id"] for r in evaluate.worst_failures(rows)] == ["b"]
    assert "| v2 | 50% (1/2) | 50% (1/2) |" in evaluate.report({"v2": rows})


def test_waitlist_filter_by_language_and_time(monkeypatch):
    entries = [
        {"id": 1, "patient_name": "A", "preferred_language": "Spanish", "preferred_time": "Morning"},
        {"id": 2, "patient_name": "B", "preferred_language": "Spanish", "preferred_time": "Afternoon"},
        {"id": 3, "patient_name": "C", "preferred_language": "Spanish", "preferred_time": "Anytime"},
        {"id": 4, "patient_name": "D", "preferred_language": "English", "preferred_time": "Morning"},
    ]
    monkeypatch.setattr(tools, "_get", lambda path, params=None: {"entries": entries})
    out = tools.find_waitlist_match(language="spanish", preferred_time="Morning")
    assert out["count"] == 2
    assert [s["id"] for s in out["suggestions"]] == [1, 3]
