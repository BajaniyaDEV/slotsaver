"""Cancel an appointment and book a waitlist patient into a freed slot."""

from datetime import datetime, time, timedelta

from sqlalchemy import select

from backend.app.models import ActionLog, WaitlistEntry

from .conftest import TOMORROW

AT_9 = datetime.combine(TOMORROW, time(9, 0))
AT_14 = datetime.combine(TOMORROW, time(14, 0))


def test_cancel_ok(client, db_session):
    r = client.post("/appointments/1/cancel", json={"actor": "Alex", "reason": "Patient called"})
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled"
    assert client.get("/appointments/1").json()["status"] == "cancelled"

    log = db_session.scalars(select(ActionLog).where(ActionLog.action_type == "cancel_appointment")).one()
    assert (log.target_type, log.target_id, log.decision) == ("appointment", 1, "approved")
    assert (log.actor, log.note) == ("Alex", "Patient called")


def test_cancel_twice_is_409(client):
    assert client.post("/appointments/1/cancel", json={}).status_code == 200
    r = client.post("/appointments/1/cancel", json={})
    assert r.status_code == 409
    body = r.json()
    assert body["error"] == "request_error"
    assert "already cancelled" in body["detail"]


def test_cancel_unknown_is_404(client):
    r = client.post("/appointments/9999/cancel", json={})
    assert r.status_code == 404
    assert r.json()["error"] == "not_found"


def test_book_from_waitlist_ok(client, db_session):
    client.post("/appointments/1/cancel", json={"actor": "Alex"})
    r = client.post("/appointments", json={
        "waitlist_entry_id": 1,
        "appointment_at": AT_9.isoformat(),
        "provider": "Dr. Test",
        "actor": "Alex",
    })
    assert r.status_code == 201, r.json()
    appt = r.json()
    assert appt["patient_id"] == 3
    assert appt["patient_name"] == "Waitlist Patient C"
    assert appt["visit_type"] == "Lab review"
    assert appt["status"] == "booked"
    assert appt["appointment_at"].startswith(AT_9.isoformat())

    assert db_session.get(WaitlistEntry, 1).status == "booked"
    log = db_session.scalars(select(ActionLog).where(ActionLog.action_type == "book_from_waitlist")).one()
    assert (log.target_type, log.target_id, log.actor) == ("appointment", appt["id"], "Alex")

    # The entry is now booked, so it cannot be booked again.
    again = client.post("/appointments", json={
        "waitlist_entry_id": 1,
        "appointment_at": (AT_9 + timedelta(hours=1)).isoformat(),
        "provider": "Dr. Test",
        "actor": "Alex",
    })
    assert again.status_code == 409


def test_book_into_taken_slot_is_409(client, db_session):
    r = client.post("/appointments", json={
        "waitlist_entry_id": 1,
        "appointment_at": AT_14.isoformat(),  # appointment 2, still booked
        "provider": "Dr. Test",
        "actor": "Alex",
    })
    assert r.status_code == 409
    assert r.json()["error"] == "request_error"
    assert db_session.get(WaitlistEntry, 1).status == "waiting"


def test_book_in_past_is_400(client, db_session):
    r = client.post("/appointments", json={
        "waitlist_entry_id": 1,
        "appointment_at": (datetime.now() - timedelta(days=1)).isoformat(),
        "provider": "Dr. Test",
        "actor": "Alex",
    })
    assert r.status_code == 400
    assert r.json() == {"error": "request_error", "detail": "appointment_at is in the past"}
    assert db_session.get(WaitlistEntry, 1).status == "waiting"


def test_book_only_my_doctor_patient_with_other_provider_is_409(client, db_session):
    db_session.add(WaitlistEntry(
        id=20, patient_id=3, visit_type="Lab review", preferred_time="Anytime", status="waiting",
        provider_preference="only_my_doctor", preferred_provider="Dr. Lam",
    ))
    db_session.commit()
    client.post("/appointments/1/cancel", json={"actor": "Alex"})  # frees Dr. Test at 9:00

    r = client.post("/appointments", json={
        "waitlist_entry_id": 20,
        "appointment_at": AT_9.isoformat(),
        "provider": "Dr. Test",
        "actor": "Alex",
    })
    assert r.status_code == 409
    assert r.json() == {"error": "request_error", "detail": "This patient asked to see only Dr. Lam."}
    assert db_session.get(WaitlistEntry, 20).status == "waiting"

    # Their own doctor's slot is fine.
    ok = client.post("/appointments", json={
        "waitlist_entry_id": 20,
        "appointment_at": AT_9.isoformat(),
        "provider": "Dr. Lam",
        "actor": "Alex",
    })
    assert ok.status_code == 201, ok.json()
    assert ok.json()["provider"] == "Dr. Lam"
    assert db_session.get(WaitlistEntry, 20).status == "booked"
