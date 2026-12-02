"""SlotSaver agent: picks a tool, calls the real API, answers in a fixed JSON format (owner: Pratik).

Run it (backend must be running on http://localhost:8000):
    python -m agent.agent "Can a patient get a free interpreter?"
    python -m agent.agent "Why is appointment 12 high risk?" --prompt v1

Output (prompt v2):
    {"answer": ..., "tool_used": ..., "why": ..., "sources": [...], "no_match": false,
     "tools_called": [...], "prompt_version": "v2"}
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv

from .tools import TOOL_SPECS, run_tool

load_dotenv()  # reads LLM_API_KEY, LLM_MODEL and API_BASE_URL from .env

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
DEFAULT_PROMPT = "v2"
MAX_STEPS = 5  # safety limit so the agent can never loop forever


def load_prompt(version: str = DEFAULT_PROMPT) -> str:
    return (PROMPTS_DIR / f"agent_system_{version}.md").read_text(encoding="utf-8")


def parse_answer(text: str | None) -> dict:
    """Turn the LLM's final message into our fixed JSON shape.

    Accepts plain JSON, JSON inside ```code fences```, or plain text (v1 prompt).
    """
    text = (text or "").strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    data = {}
    if match:
        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError:
            data = {}
    if not isinstance(data, dict) or "answer" not in data:
        data = {"answer": text}

    answer = str(data.get("answer") or "no match")
    return {
        "answer": answer,
        "tool_used": data.get("tool_used", "none"),
        "why": data.get("why", ""),
        "sources": data.get("sources", []),
        "no_match": bool(data.get("no_match", answer.strip().lower().startswith("no match"))),
    }


def make_client():
    from groq import Groq

    return Groq(api_key=os.getenv("LLM_API_KEY"))


def ask(question: str, prompt_version: str = DEFAULT_PROMPT, client=None, verbose: bool = False) -> dict:
    client = client or make_client()
    model = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
    messages = [
        {"role": "system", "content": load_prompt(prompt_version)},
        {"role": "user", "content": question},
    ]
    tools_called = []

    for _ in range(MAX_STEPS):
        response = client.chat.completions.create(
            model=model, messages=messages, tools=TOOL_SPECS, tool_choice="auto", temperature=0
        )
        msg = response.choices[0].message

        # No tool requested -> this is the final answer.
        if not msg.tool_calls:
            result = parse_answer(msg.content)
            # What the agent really called wins over what the LLM says it called.
            if tools_called and result["tool_used"] in ("none", "", None):
                result["tool_used"] = tools_called[0]["tool"]
            result["tools_called"] = tools_called
            result["prompt_version"] = prompt_version
            return result

        # The LLM asked for one or more tools: run each and send the result back.
        messages.append(msg.model_dump(exclude_none=True))
        for call in msg.tool_calls:
            name = call.function.name
            try:
                args = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            if verbose:
                print(f"  [agent chose tool] {name}({args})")
            output = run_tool(name, args)
            tools_called.append({"tool": name, "args": args})
            content = json.dumps(output, default=str)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": content})

    return {
        "answer": "no match",
        "tool_used": tools_called[0]["tool"] if tools_called else "none",
        "why": f"Stopped after {MAX_STEPS} steps without a final answer.",
        "sources": [],
        "no_match": True,
        "tools_called": tools_called,
        "prompt_version": prompt_version,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask the SlotSaver agent a question.")
    parser.add_argument("question", nargs="+")
    parser.add_argument("--prompt", default=DEFAULT_PROMPT, help="prompt version, e.g. v1 or v2")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles can't print some LLM characters otherwise
    question = " ".join(args.question)
    print(f"Question: {question}")
    print(json.dumps(ask(question, args.prompt, verbose=True), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
