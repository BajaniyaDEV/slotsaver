"""Fill the database with SYNTHETIC demo data (no real people).

Run from the repo root:
    python -m backend.app.seed                 # fresh data, no risk scores yet
    python -m backend.app.seed --demo-scores   # also add PLACEHOLDER scores so the UI can show risk badges

Placeholder scores are random and labelled model_version="placeholder-v0".
They are only for building the frontend until the real model (ml/) is served.
"""

import argparse
import random
from datetime import date, datetime, time, timedelta

from . import schemas
from .database import Base, SessionLocal, engine
from .models import Appointment, Patient, Prediction, Reminder, WaitlistEntry
from .services import rag as rag_service

FIRST_NAMES = [
    "Aisha", "Ben", "Carmen", "Daniel", "Elena", "Farid", "Grace", "Hiro", "Isabel", "Jun",
    "Karan", "Lina", "Marco", "Nadia", "Omar", "Priya", "Quinn", "Rosa", "Sanjay", "Tara",
    "Uma", "Victor", "Wei", "Ximena", "Yusuf", "Zara",
]
LAST_NAMES = [
    "Ahmed", "Brown", "Chen", "Dubois", "Evans", "Fernandez", "Gill", "Hassan", "Ito", "Joseph",
    "Kaur", "Lopez", "Martin", "Nguyen", "Okafor", "Patel", "Reyes", "Singh", "Tremblay", "Wong",
]
LANGUAGES = (
    ["English"] * 10 + ["French"] * 3 + ["Punjabi"] * 2 + ["Mandarin"] * 2
    + ["Arabic"] * 2 + ["Spanish"] * 2 + ["Tagalog"]
)
VISIT_TYPES = list(schemas.VISIT_TYPES)  # same list patients pick from when requesting
PROVIDERS = list(schemas.PROVIDERS)
REASONS = [
    "Booked many days ahead",
    "Missed earlier appointments",
    "Younger patient",
    "First visit at this clinic",
    "Monday appointment",
    "No reminder confirmed yet",
]
PREFERRED_TIMES = list(schemas.PREFERRED_TIMES)

SAMPLE_CONCERNS = [
    "Follow-up on blood pressure readings",
    "Persistent cough",
    "Prescription renewal",
    "Skin rash on arm",
    "Lower back pain",
    "Routine check before travel",
]

# Made-up Ottawa addresses. Street names are common in Ottawa; numbers and postal codes are invented.
OTTAWA_STREETS = [
    "Bank St", "Elgin St", "Somerset St W", "Rideau St", "Carling Ave", "Baseline Rd",
    "Merivale Rd", "St. Laurent Blvd", "Montreal Rd", "Bronson Ave", "Preston St", "Woodroffe Ave",
]
OTTAWA_FSAS = ["K1A", "K1N", "K1P", "K1R", "K1S", "K1Y", "K1Z", "K2A", "K2B", "K2C", "K1G", "K1K"]


def date_of_birth_for_age(age: int, today: date, spread: int) -> date:
    """A birthday that makes the patient exactly `age` today.

    `spread` (0-364) picks how many days before their latest birthday they were born.
    It is not drawn from the seeded rng, so the rest of the demo data stays the same.
    """
    try:
        birthday_today = today.replace(year=today.year - age)
    except ValueError:  # today is 29 Feb and that year has none
        birthday_today = date(today.year - age, 2, 28)
    return birthday_today - timedelta(days=spread % 365)


def contact_details(i: int, last_name: str) -> dict:
    """Fake address, emergency contact and family doctor for patient number i.

    Picked by index, not from the seeded rng, so the rest of the demo data stays the same.
    No health card data is seeded.
    """
    fsa = OTTAWA_FSAS[i % len(OTTAWA_FSAS)]
    ldu = f"{i % 10}{'ABCEGHJKLMNPRSTVWXYZ'[i % 20]}{(i * 7) % 10}"  # letters valid in postal codes
    return {
        "street": f"{100 + (i * 37) % 900} {OTTAWA_STREETS[i % len(OTTAWA_STREETS)]}",
        "city": "Ottawa",
        "postal_code": f"{fsa} {ldu}",
        "emergency_contact_name": f"{FIRST_NAMES[(i * 5) % len(FIRST_NAMES)]} {last_name}",
        "emergency_contact_phone": f"555-01{(i + 50) % 100:02d}",
        "family_doctor": PROVIDERS[i % len(PROVIDERS)],
        "consent_privacy": True,
        "consent_cancellation": i % 3 != 0,
    }


def make_patients(rng: random.Random, n: int) -> list[Patient]:
    patients = []
    today = date.today()
    for i in range(n):
        age = rng.randint(1, 90)
        first, last = rng.choice(FIRST_NAMES), rng.choice(LAST_NAMES)
        patients.append(
            Patient(
                id=i + 1,
                display_name=f"{first} {last}",
                first_name=first,
                last_name=last,
                age=age,
                date_of_birth=date_of_birth_for_age(age, today, spread=i * 37),
                phone=f"555-01{i % 100:02d}",  # 555-01xx is reserved for fiction
                gender=rng.choice(["F", "M"]),
                preferred_language=rng.choice(LANGUAGES),
                sms_consent=rng.random() > 0.1,
                scholarship=rng.random() < 0.1,
                hypertension=rng.random() < 0.2,
                diabetes=rng.random() < 0.07,
                **contact_details(i, last),
            )
        )
    return patients


def make_appointments(
    rng: random.Random, patients: list[Patient], per_day: dict[date, int]
) -> list[Appointment]:
    appts = []
    next_id = 1
    for day, count in per_day.items():
        for _ in range(count):
            slot = time(hour=rng.randint(8, 16), minute=rng.choice([0, 15, 30, 45]))
            appointment_at = datetime.combine(day, slot)
            lead = rng.choice([0, 1, 2, 3, 7, 10, 14, 21, 30, 45, 60])
            appts.append(
                Appointment(
                    id=next_id,
                    patient_id=rng.choice(patients).id,
                    booked_at=appointment_at - timedelta(days=lead, hours=rng.randint(1, 8)),
                    appointment_at=appointment_at,
                    visit_type=rng.choice(VISIT_TYPES),
                    provider=rng.choice(PROVIDERS),
                    status="booked",
                )
            )
            next_id += 1
    return appts


def make_placeholder_scores(rng: random.Random, appts: list[Appointment]) -> list[Prediction]:
    preds = []
    for a in appts:
        score = round(rng.betavariate(2, 6), 3)  # mostly low, a few high, like real no-show rates
        # Same bands as the trained model: high >= 0.35, medium >= 0.20
        band = "high" if score >= 0.35 else "medium" if score >= 0.2 else "low"
        preds.append(
            Prediction(
                appointment_id=a.id,
                risk_score=score,
                risk_band=band,
                top_reasons=rng.sample(REASONS, 3),
                model_version="placeholder-v0",
            )
        )
    return preds


def make_waitlist(rng: random.Random, patients: list[Patient], n: int = 18) -> list[WaitlistEntry]:
    entries = []
    chosen = rng.sample(patients, k=min(n, len(patients)))
    for i, patient in enumerate(chosen):
        entries.append(
            WaitlistEntry(
                id=i + 1,
                patient_id=patient.id,
                visit_type=rng.choice(VISIT_TYPES),
                preferred_time=rng.choice(PREFERRED_TIMES),
                status="waiting",
                notes=None,
                # Every third entry only wants their own family doctor (by index, not rng).
                provider_preference="only_my_doctor" if i % 3 == 0 else "any",
                preferred_provider=patient.family_doctor if i % 3 == 0 else None,
                concern=SAMPLE_CONCERNS[i % len(SAMPLE_CONCERNS)],
                concern_duration=schemas.CONCERN_DURATIONS[i % len(schemas.CONCERN_DURATIONS)],
            )
        )
    return entries


def make_sample_reminders(appts: list[Appointment], preds: list[Prediction]) -> list[Reminder]:
    """A few empty draft shells on high-risk appointments for Pratik to fill later."""
    high_ids = {p.appointment_id for p in preds if p.risk_band == "high"}
    high_appts = [a for a in appts if a.id in high_ids][:5]
    return [
        Reminder(
            id=i + 1,
            appointment_id=appt.id,
            channel="sms",
            language="English",
            body="",
            status="draft",
        )
        for i, appt in enumerate(high_appts)
    ]


def seed(demo_scores: bool = False, seed_value: int = 42) -> dict:
    rng = random.Random(seed_value)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    today = date.today()
    per_day = {
        today - timedelta(days=1): 20,
        today: 30,
        today + timedelta(days=1): 60,  # "tomorrow" = the demo board
        today + timedelta(days=2): 30,
    }
    patients = make_patients(rng, 120)
    appts = make_appointments(rng, patients, per_day)
    preds = make_placeholder_scores(rng, appts) if demo_scores else []
    waitlist = make_waitlist(rng, patients)
    reminders = make_sample_reminders(appts, preds) if demo_scores else []

    with SessionLocal() as db:
        db.add_all(patients)
        db.add_all(appts)
        db.add_all(preds)
        db.add_all(waitlist)
        db.add_all(reminders)
        db.commit()
        policy_chunks = rag_service.reindex(db)

    return {
        "patients": len(patients),
        "appointments": len(appts),
        "predictions": len(preds),
        "waitlist": len(waitlist),
        "reminders": len(reminders),
        "policy_chunks": policy_chunks,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reset the database and load synthetic demo data.")
    parser.add_argument("--demo-scores", action="store_true", help="add placeholder risk scores")
    args = parser.parse_args()
    counts = seed(demo_scores=args.demo_scores)
    print(
        f"Seeded {counts['patients']} patients, {counts['appointments']} appointments, "
        f"{counts['predictions']} placeholder predictions, {counts['waitlist']} waitlist, "
        f"{counts['reminders']} reminder drafts, {counts['policy_chunks']} policy chunks."
    )
