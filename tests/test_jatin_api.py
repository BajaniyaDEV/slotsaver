"""Tests for Jatin's slice: waitlist, actions, reminders, RAG, Slack digest dry-run."""

from .conftest import TOMORROW


def test_waitlist_lists_waiting_entries(client):
    res = client.get("/waitlist")
    assert res.status_code == 200
    body = res.json()
    assert body["count"] >= 1
    assert body["entries"][0]["patient_name"] == "Waitlist Patient C"
    assert body["entries"][0]["status"] == "waiting"


def test_waitlist_suggestions_match_visit_type(client):
    res = client.get("/waitlist/suggestions?appointment_id=2")
    assert res.status_code == 200
    body = res.json()
    assert body["appointment_id"] == 2
    assert body["visit_type"] == "Lab review"
    assert any(s["id"] == 1 for s in body["suggestions"])


def test_approve_waitlist_via_action(client):
    res = client.post(
        "/actions",
        json={
            "action_type": "approve_waitlist",
            "target_type": "waitlist_entry",
            "target_id": 1,
            "decision": "approved",
            "actor": "front_desk",
        },
    )
    assert res.status_code == 201
    assert res.json()["decision"] == "approved"

    listed = client.get("/waitlist?status=approved").json()
    assert listed["count"] == 1
    assert listed["entries"][0]["id"] == 1


def test_create_reminder_draft(client):
    res = client.post(
        "/reminders",
        json={
            "appointment_id": 2,
            "channel": "sms",
            "language": "English",
            "body": "Please confirm your lab visit tomorrow at 2pm.",
            "status": "draft",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["appointment_id"] == 2
    assert "lab visit" in body["body"].lower()

    listed = client.get("/reminders?appointment_id=2").json()
    assert len(listed) >= 1


def test_rag_query_returns_source(client):
    res = client.post("/rag/query", json={"question": "Can we overbook based on no-show risk?"})
    assert res.status_code == 200
    body = res.json()
    assert body["match"] is True
    assert body["sources"]
    assert body["sources"][0]["source_file"].endswith(".md")
    assert "overbook" in body["answer"].lower() or "overbook" in body["sources"][0]["content"].lower()


def test_rag_no_match(client):
    res = client.post("/rag/query", json={"question": "What is the cafeteria lunch menu on Thursdays?"})
    assert res.status_code == 200
    body = res.json()
    assert body["match"] is False
    assert body["sources"] == []
    assert "no match" in body["answer"].lower()


def test_high_risk_digest_dry_run(client):
    res = client.post(f"/alerts/high-risk-digest?day={TOMORROW.isoformat()}")
    assert res.status_code == 200
    body = res.json()
    assert body["high_risk_count"] == 1
    assert body["threshold"] == 0.35
    assert body["dry_run"] is True
    assert body["slack_status"] == "dry_run_logged"
    assert "SlotSaver high-risk digest" in body["message"]


def test_model_card_endpoint(client):
    res = client.get("/model")
    # Card ships in the repo after Amal's model PR; 404 only if the file is missing locally.
    if res.status_code == 404:
        assert res.json()["error"] == "not_found"
        return
    assert res.status_code == 200
    body = res.json()
    assert body["threshold"] == 0.35
    assert "results" in body or "test" in body
