"""Patient self-service: register, own appointments, requests, and cancelling."""

import logging
from datetime import date, datetime, time, timedelta

from sqlalchemy import select

from backend.app.models import ActionLog, Appointment, Patient, WaitlistEntry

RISK_FIELDS = {"risk_score", "risk_band", "top_reasons", "reasons"}
FAKE_CARD = "1234567890"  # made up; never a real health card number


def _registration(**overrides):
    body = {
        "first_name": "Demo",
        "last_name": "Person",
        "date_of_birth": "1990-05-17",
        "sex": "X",
        "phone": "+1 (555) 010-0199",
        "email": "demo@example.com",
        "street": "123 Bank St",
        "city": "Ottawa",
        "postal_code": "k1a0b1",
        "preferred_language": "Punjabi",
        "needs_interpreter": True,
        "emergency_contact_name": "Friend Person",
        "emergency_contact_phone": "555-0150",
        "accessibility_needs": "Wheelchair access",
        "has_ontario_health_card": True,
        "health_card_number": FAKE_CARD,
        "health_card_version": "ab",
        "health_card_expiry": (date.today() + timedelta(days=365)).isoformat(),
        "provider_preference": "only_my_doctor",
        "preferred_provider": "Dr. Lam",
        "visit_type": "Follow-up",
        "preferred_time": "Morning",
        "concern": "Knee pain when walking",
        "concern_duration": "1-4 weeks",
        "sms_consent": True,
        "consent_cancellation": True,
        "consent_privacy": True,
    }
    body.update(overrides)
    return body


def test_register_creates_patient_and_waitlist_entry(client, db_session):
    r = client.post("/patients", json=_registration())
    assert r.status_code == 201, r.json()
    out = r.json()
    assert out["full_name"] == "Demo Person"

    patient = db_session.get(Patient, out["patient_id"])
    assert patient.date_of_birth == date(1990, 5, 17)
    today = date.today()
    assert patient.age == today.year - 1990 - ((today.month, today.day) < (5, 17))
    assert patient.gender == "X"
    assert (patient.first_name, patient.last_name) == ("Demo", "Person")
    assert patient.postal_code == "K1A 0B1"
    assert patient.family_doctor == "Dr. Lam"
    assert patient.needs_interpreter is True
    assert patient.preferred_language == "Punjabi"

    entry = db_session.get(WaitlistEntry, out["waitlist_entry_id"])
    assert entry.patient_id == patient.id
    assert (entry.status, entry.visit_type, entry.preferred_time) == ("waiting", "Follow-up", "Morning")
    assert entry.notes == "Requested online by patient"
    assert (entry.provider_preference, entry.preferred_provider) == ("only_my_doctor", "Dr. Lam")
    assert (entry.concern, entry.concern_duration) == ("Knee pain when walking", "1-4 weeks")

    profile = client.get(f"/patients/{patient.id}").json()
    assert profile["full_name"] == "Demo Person"
    assert not {"hypertension", "diabetes", "scholarship"} & profile.keys()


def test_register_rejects_bad_phone_and_dob(client, db_session):
    before = db_session.scalar(select(Patient.id).order_by(Patient.id.desc()))
    for bad in (
        {"phone": "call me"},
        {"phone": "123"},
        {"date_of_birth": (date.today() + timedelta(days=1)).isoformat()},
        {"date_of_birth": "1850-01-01"},
        {"email": "not-an-email"},
        {"visit_type": "Surgery"},
        {"sex": "U"},
        {"postal_code": "12345"},
        {"postal_code": "K1A 0B"},
        {"health_card_number": "123456789"},
        {"health_card_number": "12345678901"},
        {"health_card_number": "12345abcde"},
        {"health_card_version": "ABC"},
        {"health_card_expiry": (date.today() - timedelta(days=1)).isoformat()},
        {"street": "  "},
        {"emergency_contact_phone": "none"},
        {"first_name": "x" * 41},
        {"preferred_provider": "Dr. Nobody"},
        {"preferred_provider": None},
        {"concern": "x" * 501},
        {"concern_duration": "forever"},
    ):
        r = client.post("/patients", json=_registration(**bad))
        assert r.status_code == 422, bad
        assert r.json()["error"] == "invalid_input"
    assert db_session.scalar(select(Patient.id).order_by(Patient.id.desc())) == before


def test_register_stores_only_last_3_health_card_digits(client, db_session, caplog):
    r = client.post("/patients", json=_registration(health_card_number="1234-567-890"))
    assert r.status_code == 201, r.json()
    assert r.json()["health_card_masked"] == "•••••••890 AB"
    assert FAKE_CARD not in r.text

    patient = db_session.get(Patient, r.json()["patient_id"])
    assert (patient.health_card_last3, patient.health_card_version) == ("890", "AB")
    for column in Patient.__table__.columns:
        value = str(getattr(patient, column.key))
        assert FAKE_CARD not in value and "1234-567-890" not in value, column.key

    # A rejected card number is not echoed back or written to the log.
    with caplog.at_level(logging.DEBUG):
        bad = client.post("/patients", json=_registration(health_card_number="98765432"))
    assert bad.status_code == 422
    assert "98765432" not in bad.text
    assert "98765432" not in caplog.text
    assert FAKE_CARD not in caplog.text


def test_register_without_health_card(client, db_session):
    r = client.post("/patients", json=_registration(
        has_ontario_health_card=False, health_card_number="junk", health_card_expiry=None
    ))
    assert r.status_code == 201, r.json()
    assert r.json()["health_card_masked"] is None
    patient = db_session.get(Patient, r.json()["patient_id"])
    assert patient.has_ontario_health_card is False
    assert patient.health_card_last3 is None


def test_register_requires_privacy_consent(client, db_session):
    for consent in ({"consent_privacy": False}, {"consent_privacy": None}):
        r = client.post("/patients", json=_registration(**consent))
        assert r.status_code == 422
        assert "consent_privacy: Please accept the privacy notice" in r.json()["detail"]
    body = _registration()
    del body["consent_privacy"]
    missing = client.post("/patients", json=body)
    assert missing.status_code == 422
    assert "consent_privacy: Please accept the privacy notice" in missing.json()["detail"]


def test_register_requires_sex(client):
    body = _registration()
    del body["sex"]
    r = client.post("/patients", json=body)
    assert r.status_code == 422
    assert any(msg.startswith("sex:") for msg in r.json()["detail"])


def test_sign_in_with_id_and_dob(client):
    patient_id = client.post("/patients", json=_registration()).json()["patient_id"]

    def sign_in(pid, dob):
        return client.post("/patients/sign-in", json={"patient_id": pid, "date_of_birth": dob})

    ok = sign_in(patient_id, "1990-05-17")
    assert ok.status_code == 200
    assert ok.json()["id"] == patient_id
    assert ok.json()["full_name"] == "Demo Person"
    assert ok.json()["health_card_masked"] == "•••••••890 AB"

    wrong_dob = sign_in(patient_id, "1990-05-18")
    wrong_id = sign_in(9999, "1990-05-17")
    for r in (wrong_dob, wrong_id):
        assert r.status_code == 404
        assert r.json() == {"error": "not_found", "detail": "No patient found with those details"}


def test_unknown_patient_is_404(client):
    r = client.get("/patients/9999")
    assert r.status_code == 404
    assert r.json()["error"] == "not_found"


def test_patient_appointments_have_no_risk_fields(client):
    r = client.get("/patients/2/appointments")
    assert r.status_code == 200
    appts = r.json()["appointments"]
    assert {a["id"] for a in appts} == {2, 3}  # appointment 2 has a high risk score
    for a in appts:
        assert set(a) == {"id", "appointment_at", "visit_type", "provider", "status"}
        assert not RISK_FIELDS & a.keys()
    assert "risk" not in r.text


def test_appointment_request_ok_then_duplicate_409(client, db_session):
    body = {"visit_type": "Vaccination", "preferred_time": "Afternoon", "note": "Flu shot"}
    r = client.post("/patients/1/appointment-requests", json=body)
    assert r.status_code == 201, r.json()
    entry = db_session.get(WaitlistEntry, r.json()["id"])
    assert (entry.patient_id, entry.status) == (1, "waiting")
    assert entry.notes == "Requested online by patient: Flu shot"

    again = client.post("/patients/1/appointment-requests", json=body)
    assert again.status_code == 409
    assert again.json()["error"] == "request_error"
    assert "already have a Vaccination request" in again.json()["detail"]

    assert client.post("/patients/9999/appointment-requests", json=body).status_code == 404


def test_patient_cannot_cancel_someone_elses_appointment(client, db_session):
    # Appointment 1 belongs to patient 1.
    r = client.post("/appointments/1/cancel", json={"actor": "patient:2", "patient_id": 2})
    assert r.status_code == 403
    assert r.json()["detail"] == "You can only cancel your own appointments."
    assert client.get("/appointments/1").json()["status"] == "booked"

    ok = client.post("/appointments/1/cancel", json={"actor": "patient:1", "patient_id": 1})
    assert ok.status_code == 200
    log = db_session.scalars(select(ActionLog).where(ActionLog.action_type == "cancel_appointment")).one()
    assert log.actor == "patient:1"


def test_only_my_doctor_entry_not_suggested_for_other_providers_slot(client, db_session):
    # Freed slot is with "Dr. Test" (fixture). Two Lab review entries want it:
    db_session.add_all([
        WaitlistEntry(id=10, patient_id=1, visit_type="Lab review", preferred_time="Anytime",
                      status="waiting", provider_preference="only_my_doctor", preferred_provider="Dr. Lam"),
        WaitlistEntry(id=11, patient_id=2, visit_type="Lab review", preferred_time="Anytime",
                      status="waiting", provider_preference="only_my_doctor", preferred_provider="Dr. Test",
                      concern="Results from last month"),
    ])
    db_session.commit()

    r = client.get("/waitlist/suggestions", params={"appointment_id": 2})
    assert r.status_code == 200
    by_id = {s["id"]: s for s in r.json()["suggestions"]}
    assert 10 not in by_id  # only wants Dr. Lam
    assert 11 in by_id and 1 in by_id  # wants Dr. Test; entry 1 takes any doctor
    assert by_id[11]["provider_preference"] == "only_my_doctor"
    assert by_id[11]["preferred_provider"] == "Dr. Test"
    assert by_id[11]["concern"] == "Results from last month"
    assert by_id[1]["provider_preference"] == "any"

    # Same entry IS suggested for Dr. Lam's slot.
    at = datetime.combine(date.today() + timedelta(days=2), time(10, 0))
    db_session.add(Appointment(id=50, patient_id=3, booked_at=at - timedelta(days=3), appointment_at=at,
                               visit_type="Lab review", provider="Dr. Lam"))
    db_session.commit()
    lam = client.get("/waitlist/suggestions", params={"appointment_id": 50}).json()
    ids = {s["id"] for s in lam["suggestions"]}
    assert 10 in ids and 11 not in ids


def test_appointment_request_with_provider_and_concern(client, db_session):
    r = client.post("/patients/1/appointment-requests", json={
        "visit_type": "Chronic care", "preferred_time": "Morning",
        "provider_preference": "only_my_doctor", "preferred_provider": "Dr. Okoye",
        "concern": "Diabetes check", "concern_duration": ">1 month",
    })
    assert r.status_code == 201, r.json()
    out = r.json()
    assert (out["provider_preference"], out["preferred_provider"]) == ("only_my_doctor", "Dr. Okoye")
    assert (out["concern"], out["concern_duration"]) == ("Diabetes check", ">1 month")

    missing = client.post("/patients/1/appointment-requests", json={
        "visit_type": "Prenatal", "preferred_time": "Morning", "provider_preference": "only_my_doctor",
    })
    assert missing.status_code == 422
