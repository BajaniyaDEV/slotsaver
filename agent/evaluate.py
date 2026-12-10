"""Run the 18 agent test questions and print the score per prompt version (owner: Pratik).

Run it (backend must be running, LLM_API_KEY in .env):
    python -m agent.evaluate                  # v1, v2 and v3
    python -m agent.evaluate --prompts v2     # one version
    python -m agent.evaluate --only q07 q18   # a few questions

Two scores per prompt version:
    tool-choice accuracy: the agent called the expected tool (see expected_tool in the YAML)
    answer accuracy:      the answer passes the question's checks (must_match, must_not_match,
                          expect_no_match)

Writes eval/results.md (summary, per-question table, worst failures) and
eval/results/<prompt>.json (every answer, for checking by hand).

Note: reminder questions save DRAFT reminders in the demo database. Nothing is sent.
"""

import argparse
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import yaml

from .agent import ask

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS_FILE = ROOT / "eval" / "agent_questions.yaml"
RESULTS_DIR = ROOT / "eval" / "results"
REPORT_FILE = ROOT / "eval" / "results.md"


def load_questions(path: Path = QUESTIONS_FILE) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["questions"]


def expected_tools(question: dict) -> list[str]:
    expected = question.get("expected_tool", "none")
    return expected if isinstance(expected, list) else [expected]


def tool_ok(question: dict, result: dict) -> bool:
    """Right tool if the agent called one of the expected tools ("none" = called no tool)."""
    called = [c["tool"] for c in result.get("tools_called", [])]
    for tool in expected_tools(question):
        if tool == "none" and not called:
            return True
        if tool in called:
            return True
    return False


def answer_problems(question: dict, result: dict) -> list[str]:
    """Why the answer fails its checks. An empty list means the answer is correct."""
    text = str(result.get("answer", ""))
    problems = []
    for pattern in question.get("must_match", []):
        if not re.search(pattern, text, re.IGNORECASE | re.MULTILINE):
            problems.append(f"missing /{pattern}/")
    for pattern in question.get("must_not_match", []):
        if re.search(pattern, text, re.IGNORECASE | re.MULTILINE):
            problems.append(f"should not say /{pattern}/")
    if question.get("expect_no_match") and not result.get("no_match"):
        problems.append("should be no_match")
    return problems


def score(question: dict, result: dict) -> dict:
    problems = answer_problems(question, result)
    if "error" in result:
        problems = [f"agent error: {result['error']}"]
    return {
        "id": question["id"],
        "question": question["question"],
        "expected_tool": expected_tools(question),
        "tools_called": [c["tool"] for c in result.get("tools_called", [])],
        "tool_ok": "error" not in result and tool_ok(question, result),
        "answer_ok": not problems,
        "problems": problems,
        "answer": result.get("answer", ""),
    }


def run(prompt_version: str, questions: list[dict], delay: float = 1.0, ask_fn=ask) -> list[dict]:
    rows = []
    for i, q in enumerate(questions, 1):
        print(f"  [{prompt_version}] {i}/{len(questions)} {q['id']}: {q['question']}")
        result = None
        for _attempt in range(3):
            try:
                result = ask_fn(q["question"], prompt_version)
                break
            except Exception as exc:  # rate limit, API down...: count as a failure, keep going
                result = {"error": f"{type(exc).__name__}: {exc}"}
                if "rate" in str(exc).lower() or "429" in str(exc):
                    print("    rate limited, waiting 30 s...")
                    time.sleep(30)
                else:
                    break
        rows.append(score(q, result))
        if delay:
            time.sleep(delay)  # stay under the LLM provider's rate limit
    return rows


def summary(rows: list[dict]) -> dict:
    n = len(rows) or 1
    tools = sum(r["tool_ok"] for r in rows)
    answers = sum(r["answer_ok"] for r in rows)
    return {
        "questions": len(rows),
        "tool_correct": tools,
        "answer_correct": answers,
        "tool_accuracy": round(100 * tools / n),
        "answer_accuracy": round(100 * answers / n),
    }


def worst_failures(rows: list[dict], k: int = 2) -> list[dict]:
    """Wrong tool AND wrong answer first, then wrong answer, then wrong tool."""
    failed = [r for r in rows if not (r["tool_ok"] and r["answer_ok"])]
    return sorted(failed, key=lambda r: (r["tool_ok"] + r["answer_ok"], r["answer_ok"]))[:k]


def mark(ok: bool) -> str:
    return "✅" if ok else "❌"


def report(results: dict[str, list[dict]]) -> str:
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# Agent evaluation results",
        "",
        f"Run: {stamp} · questions: `eval/agent_questions.yaml` · command: `python -m agent.evaluate`",
        "",
        "| Prompt | Tool-choice accuracy | Answer accuracy |",
        "| --- | --- | --- |",
    ]
    for version, rows in results.items():
        s = summary(rows)
        lines.append(
            f"| {version} | {s['tool_accuracy']}% ({s['tool_correct']}/{s['questions']}) "
            f"| {s['answer_accuracy']}% ({s['answer_correct']}/{s['questions']}) |"
        )

    versions = list(results)
    lines += ["", "## Per question", ""]
    lines.append("| ID | Question | Expected tool | " + " | ".join(versions) + " |")
    lines.append("| --- | --- | --- | " + " | ".join("---" for _ in versions) + " |")
    by_id = {v: {r["id"]: r for r in rows} for v, rows in results.items()}
    for r in results[versions[0]]:
        cells = []
        for v in versions:
            row = by_id[v][r["id"]]
            called = ", ".join(row["tools_called"]) or "none"
            cells.append(f"tool {mark(row['tool_ok'])} answer {mark(row['answer_ok'])} ({called})")
        expected = ", ".join(r["expected_tool"])
        lines.append(f"| {r['id']} | {r['question']} | {expected} | " + " | ".join(cells) + " |")

    for version, rows in results.items():
        lines += ["", f"## Worst failures ({version})", ""]
        worst = worst_failures(rows)
        if not worst:
            lines.append("None: every question passed.")
        for r in worst:
            lines += [
                f"**{r['id']}: {r['question']}**",
                f"- Expected tool: {', '.join(r['expected_tool'])}; "
                f"called: {', '.join(r['tools_called']) or 'none'}",
                f"- Problems: {'; '.join(r['problems']) or 'wrong tool'}",
                f"- Answer: {r['answer'][:300]}",
                "- Fix: _write what you changed (prompt v3, tool description, question check)_",
                "",
            ]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Score the SlotSaver agent on the test questions.")
    parser.add_argument("--prompts", nargs="+", default=["v1", "v2", "v3"], help="prompt versions to compare")
    parser.add_argument("--only", nargs="+", help="only these question IDs, e.g. q07 q18")
    parser.add_argument("--delay", type=float, default=3.0, help="seconds between questions")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    questions = load_questions()
    if args.only:
        questions = [q for q in questions if q["id"] in args.only]

    RESULTS_DIR.mkdir(exist_ok=True)
    results = {}
    for version in args.prompts:
        rows = run(version, questions, args.delay)
        results[version] = rows
        (RESULTS_DIR / f"{version}.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), "utf-8")

    text = report(results)
    REPORT_FILE.write_text(text, encoding="utf-8")
    print()
    print(text)
    print(f"Saved {REPORT_FILE.relative_to(ROOT)} and eval/results/*.json")


if __name__ == "__main__":
    main()
