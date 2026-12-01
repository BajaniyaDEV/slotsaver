"""Write real model predictions for the app's upcoming appointments.

    python -m ml.score                    # today onwards
    python -m ml.score --date 2026-12-02  # one day only

Uses the same database as the API (DATABASE_URL in .env). History features come
from each patient's earlier appointments that are already marked attended or
no_show; cancelled and still-booked ones don't count, as in training.
Adds new Prediction rows; the API always shows the newest one per appointment.
"""

import argparse
from collections import defaultdict
from datetime import date, datetime, time, timedelta

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backend.app.database import SessionLocal
from backend.app.models import Appointment, Prediction

from .predict import load_model, score_rows

RESOLVED = ("attended", "no_show")


def history_by_patient(db: Session) -> dict[int, list[tuple[date, bool]]]:
    rows = db.execute(
        select(Appointment.patient_id, Appointment.appointment_at, Appointment.status).where(
            Appointment.status.in_(RESOLVED)
        )
    )
    history = defaultdict(list)
    for patient_id, at, status in rows:
        history[patient_id].append((at.date(), status == "no_show"))
    return history


def to_rows(appointments: list[Appointment], history: dict) -> pd.DataFrame:
    records = []
    for a in appointments:
        day = a.appointment_at.date()
        earlier = [missed for d, missed in history.get(a.patient_id, []) if d < day]
        records.append({
            "appointment_id": a.id,
            "age": a.patient.age,
            "booked_at": a.booked_at,
            "appointment_day": pd.Timestamp(day),
            "hypertension": a.patient.hypertension,
            "diabetes": a.patient.diabetes,
            "prior_appts": len(earlier),
            "prior_no_shows": sum(earlier),
        })
    return pd.DataFrame.from_records(records)


def score_appointments(db: Session, start: date, end: date | None = None, bundle: dict | None = None) -> int:
    bundle = bundle or load_model()
    query = (
        select(Appointment)
        .options(selectinload(Appointment.patient))
        .where(Appointment.appointment_at >= datetime.combine(start, time.min))
        .where(Appointment.status.in_(("booked", "confirmed")))
    )
    if end is not None:
        query = query.where(Appointment.appointment_at < datetime.combine(end, time.min))
    appointments = db.scalars(query).all()
    if not appointments:
        return 0

    rows = to_rows(appointments, history_by_patient(db))
    scored = score_rows(rows, bundle)
    for appt_id, s in zip(rows["appointment_id"], scored.itertuples(index=False), strict=True):
        db.add(Prediction(
            appointment_id=int(appt_id),
            risk_score=float(s.risk_score),
            risk_band=s.risk_band,
            top_reasons=list(s.top_reasons),
            model_version=bundle["version"],
        ))
    db.commit()
    return len(appointments)


def main() -> None:
    parser = argparse.ArgumentParser(description="Score upcoming appointments with the trained model.")
    parser.add_argument("--date", type=date.fromisoformat, help="score only this day (YYYY-MM-DD)")
    args = parser.parse_args()

    start = args.date or date.today()
    end = start + timedelta(days=1) if args.date else None
    with SessionLocal() as db:
        n = score_appointments(db, start, end)
    print(f"Scored {n} appointments with {load_model()['version']}.")


if __name__ == "__main__":
    main()
