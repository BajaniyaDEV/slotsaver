"""Agent tools: each one calls the real SlotSaver API (owner: Pratik).

The backend must be running (uvicorn backend.app.main:app). Set API_BASE_URL in .env
if it is not on http://localhost:8000.
"""

import os

import requests

TIMEOUT = 15  # seconds


def api_base() -> str:
    return os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")


def _get(path: str, params: dict | None = None) -> dict:
    resp = requests.get(f"{api_base()}{path}", params=params, timeout=TIMEOUT)
    if resp.status_code == 404:
        return {"error": "not found", "detail": resp.json().get("detail")}
    resp.raise_for_status()
    return resp.json()


def _post(path: str, body: dict) -> dict:
    resp = requests.post(f"{api_base()}{path}", json=body, timeout=TIMEOUT)
    if resp.status_code == 404:
        return {"error": "not found", "detail": resp.json().get("detail")}
    resp.raise_for_status()
    return resp.json()


# ---------------------------------------------------------------------------
# The tools (plain Python functions the LLM may ask for)
# ---------------------------------------------------------------------------

APPOINTMENT_FIELDS = (
    "id", "patient_name", "preferred_language", "appointment_at", "visit_type",
    "provider", "status", "risk_score", "risk_band", "top_reasons",
)


LIST_FIELDS = ("id", "patient_name", "appointment_at", "provider", "risk_score", "risk_band")


def _short(appt: dict) -> dict:
    """Keep only the fields the agent needs (less data to the LLM)."""
    return {k: appt.get(k) for k in APPOINTMENT_FIELDS}


def query_schedule(
    appointment_id: int | None = None, date: str | None = None, min_risk: float | None = None
) -> dict:
    """One appointment by ID, or a day's appointments (highest risk first)."""
    if appointment_id is not None:
        result = _get(f"/appointments/{appointment_id}")
        return result if "error" in result else _short(result)

    params = {k: v for k, v in {"date": date, "min_risk": min_risk}.items() if v is not None}
    result = _get("/appointments", params)
    # A day can have 60+ appointments: send a compact row each (ask by ID for the reasons).
    return {
        "date": result["date"],
        "count": result["count"],
        "appointments": [{k: a.get(k) for k in LIST_FIELDS} for a in result["appointments"]],
    }


def search_policy(question: str) -> dict:
    """RAG search over the clinic policy documents (Jatin's POST /rag/query)."""
    result = _post("/rag/query", {"question": question})
    return {
        "match": result["match"],
        "answer": result["answer"],
        "sources": [
            {"file": s["source_file"], "title": s["title"], "text": s["content"]}
            for s in result["sources"]
        ],
    }


WAITLIST_FIELDS = ("id", "patient_name", "preferred_language", "preferred_time", "visit_type", "notes")


def find_waitlist_match(
    appointment_id: int | None = None,
    language: str | None = None,
    preferred_time: str | None = None,
    limit: int = 3,
) -> dict:
    """Waitlist patients for a freed appointment slot, or filtered by language / time of day."""
    if appointment_id is not None:
        result = _get("/waitlist/suggestions", {"appointment_id": appointment_id, "limit": limit})
        if "error" in result:
            return result
        return {
            "appointment_id": result["appointment_id"],
            "visit_type": result["visit_type"],
            "appointment_at": result["appointment_at"],
            "suggestions": [{k: e.get(k) for k in WAITLIST_FIELDS} for e in result["suggestions"]],
        }

    entries = _get("/waitlist", {"status": "waiting"})["entries"]
    if language:
        entries = [e for e in entries if e["preferred_language"].lower() == language.lower()]
    if preferred_time:
        # "Anytime" patients can take a morning or an afternoon slot too.
        wanted = {preferred_time.lower(), "anytime"}
        entries = [e for e in entries if e["preferred_time"].lower() in wanted]
    return {
        "filters": {"language": language, "preferred_time": preferred_time},
        "count": len(entries),
        "suggestions": [{k: e.get(k) for k in WAITLIST_FIELDS} for e in entries[:limit]],
    }


def save_reminder_draft(appointment_id: int, body: str, language: str = "English") -> dict:
    """Save a reminder the LLM wrote, as a DRAFT. Staff approve it before it is sent."""
    result = _post(
        "/reminders",
        {"appointment_id": appointment_id, "body": body, "language": language, "status": "draft"},
    )
    if "error" in result:
        return result
    return {"reminder_id": result["id"], "status": result["status"], "language": result["language"]}


TOOLS = {
    "query_schedule": query_schedule,
    "search_policy": search_policy,
    "find_waitlist_match": find_waitlist_match,
    "save_reminder_draft": save_reminder_draft,
}


# ---------------------------------------------------------------------------
# Tool descriptions for the LLM (JSON schema)
# ---------------------------------------------------------------------------

def _spec(name: str, description: str, properties: dict, required: list[str]) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required},
        },
    }


TOOL_SPECS = [
    _spec(
        "query_schedule",
        "Look up appointments. Give appointment_id for one appointment (time, provider, language, "
        "risk score and top reasons). Leave it out to list a day's appointments, highest risk first.",
        {
            "appointment_id": {"type": ["integer", "null"], "description": "One appointment's ID"},
            "date": {"type": ["string", "null"], "description": "Day as YYYY-MM-DD. Defaults to tomorrow."},
            "min_risk": {"type": ["number", "null"], "description": "Only risk at or above this (0-1)"},
        },
        [],
    ),
    _spec(
        "search_policy",
        "Search the clinic policy documents: cancellations, reminders, SMS consent, interpreters, "
        "telehealth, waitlist rules, overbooking.",
        {"question": {"type": "string", "description": "The policy question in plain words"}},
        ["question"],
    ),
    _spec(
        "find_waitlist_match",
        "Suggest waitlist patients. Give appointment_id when a slot is cancelled, or filter the "
        "waitlist by language and/or preferred time of day.",
        {
            "appointment_id": {"type": ["integer", "null"], "description": "The freed appointment's ID"},
            "language": {"type": ["string", "null"], "description": "Preferred language, e.g. Spanish"},
            "preferred_time": {"type": ["string", "null"], "description": "Morning or Afternoon"},
            "limit": {"type": ["integer", "null"], "description": "How many suggestions (default 3)"},
        },
        [],
    ),
    _spec(
        "save_reminder_draft",
        "Save a reminder message you wrote as a draft for staff to approve. Nothing is sent.",
        {
            "appointment_id": {"type": "integer", "description": "The appointment's ID"},
            "body": {"type": "string", "description": "The reminder text, in the patient's language"},
            "language": {"type": "string", "description": "Language of the message, e.g. Spanish"},
        },
        ["appointment_id", "body"],
    ),
]


def run_tool(name: str, args: dict) -> dict:
    """Run one tool. Errors come back as data so the LLM can say 'no match'."""
    func = TOOLS.get(name)
    if func is None:
        return {"error": f"unknown tool: {name}"}
    # Optional arguments may come back as null: drop them so the function defaults apply.
    args = {k: v for k, v in args.items() if v is not None}
    try:
        return func(**args)
    except TypeError as exc:
        return {"error": f"bad arguments: {exc}"}
    except requests.RequestException as exc:
        return {"error": f"API not reachable: {exc}"}
