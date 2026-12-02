"""Hello-world tool-calling agent (owner: Pratik).

What this shows:
    1. We give the LLM a list of "tools" (Python functions it is allowed to ask for).
    2. The LLM reads the staff question and decides which tool to call (or none).
    3. Our code runs that tool and sends the result back to the LLM.
    4. The LLM writes the final answer using the tool result.

The tools here return FAKE data. Later they will call the real code:
    - get_appointment_risk -> Amal's model (risk score + SHAP reasons)
    - search_policy        -> Jatin's RAG search over data/policies/

Run it:
    python agent/hello_agent.py "Why is appointment 12 high risk?"
    python agent/hello_agent.py "Can a patient get an interpreter?"
"""

import json
import os
import sys

from dotenv import load_dotenv
from groq import Groq

load_dotenv()  # reads LLM_API_KEY and LLM_MODEL from .env

MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")


# ---------------------------------------------------------------------------
# 1. The tools: plain Python functions (fake data for now)
# ---------------------------------------------------------------------------

def get_appointment_risk(appointment_id: int) -> dict:
    """Fake version of Amal's model output."""
    return {
        "appointment_id": appointment_id,
        "risk_score": 0.72,
        "risk_band": "high",
        "top_reasons": [
            "Missed 2 of the last 4 appointments",
            "Booked 34 days in advance",
            "No SMS reminder consent on file",
        ],
    }


def search_policy(query: str) -> dict:
    """Fake version of Jatin's RAG search."""
    return {
        "text": "Free interpreters are available for any language. "
        "Book at least 48 hours before the appointment.",
        "source": "data/policies/interpreter_policy.md",
    }


# Map tool names (what the LLM says) to the real Python function.
TOOLS = {
    "get_appointment_risk": get_appointment_risk,
    "search_policy": search_policy,
}


# ---------------------------------------------------------------------------
# 2. Describe the tools to the LLM (name, purpose, inputs) in JSON schema
# ---------------------------------------------------------------------------

TOOL_SPECS = [
    {
        "type": "function",
        "function": {
            "name": "get_appointment_risk",
            "description": "Get the no-show risk score and the top reasons for one appointment.",
            "parameters": {
                "type": "object",
                "properties": {
                    "appointment_id": {"type": "integer", "description": "The appointment ID"},
                },
                "required": ["appointment_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_policy",
            "description": "Search the clinic policy documents (cancellations, reminders, "
            "interpreters, telehealth, waitlist rules).",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "What to look up"},
                },
                "required": ["query"],
            },
        },
    },
]

SYSTEM_PROMPT = (
    "You are SlotSaver's assistant for clinic front-desk staff. "
    "Use a tool whenever the question needs clinic data or policy. "
    "Only answer from tool results; if they do not contain the answer, say 'no match'. "
    "Keep answers short and in plain words."
)


# ---------------------------------------------------------------------------
# 3. The agent loop
# ---------------------------------------------------------------------------

def ask(question: str) -> dict:
    client = Groq(api_key=os.getenv("LLM_API_KEY"))
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    tools_used = []

    for _ in range(5):  # safety limit so it can never loop forever
        response = client.chat.completions.create(
            model=MODEL, messages=messages, tools=TOOL_SPECS, tool_choice="auto"
        )
        msg = response.choices[0].message

        # No tool requested -> this is the final answer.
        if not msg.tool_calls:
            return {"answer": msg.content, "tools_used": tools_used}

        # The LLM asked for one or more tools: run each and send back the result.
        messages.append(msg.model_dump(exclude_none=True))
        for call in msg.tool_calls:
            name = call.function.name
            args = json.loads(call.function.arguments or "{}")
            print(f"  [agent chose tool] {name}({args})")
            result = TOOLS[name](**args) if name in TOOLS else {"error": "unknown tool"}
            tools_used.append(name)
            messages.append(
                {"role": "tool", "tool_call_id": call.id, "content": json.dumps(result)}
            )

    return {"answer": "no match", "tools_used": tools_used}


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "Why is appointment 12 high risk?"
    print(f"Question: {question}")
    print(json.dumps(ask(question), indent=2))
