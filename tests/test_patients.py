"""Patient self-service: register, own appointments, requests, and cancelling."""

from datetime import date, timedelta

from sqlalchemy import select

from backend.app.models import ActionLog, Patient, WaitlistEntry

RISK_FIELDS = {"risk_score", "risk_band", "top_reasons", "reasons"}


def _registration(**overrides):
    body = {
        "full_name": "Demo Person",
        "date_of_birth": "1990-05-17",
        "sex": "X",
        "phone": "+1 (555) 010-0199",
        "email": "demo@example.com",
        "preferred_language": "Punjabi",
        "needs_interpreter": True,
        "sms_consent": True,
        "accessibility_needs": "Wheelchair access",
        "visit_type": "Follow-up",
        "preferred_time": "Morning",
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
    assert patient.needs_interpreter is True
    assert patient.preferred_language == "Punjabi"

    entry = db_session.get(WaitlistEntry, out["waitlist_entry_id"])
    assert entry.patient_id == patient.id
    assert (entry.status, entry.visit_type, entry.preferred_time) == ("waiting", "Follow-up", "Morning")
    assert entry.notes == "Requested online by patient"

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
    ):
        r = client.post("/patients", json=_registration(**bad))
        assert r.status_code == 422, bad
        assert r.json()["error"] == "invalid_input"
    assert db_session.scalar(select(Patient.id).order_by(Patient.id.desc())) == before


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
