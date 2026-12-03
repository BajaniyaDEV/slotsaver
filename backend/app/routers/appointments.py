"""Appointment endpoints: the day's schedule, one appointment, cancel, and book from the waitlist."""

from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from ..database import get_db
from ..models import ActionLog, Appointment, WaitlistEntry
from ..schemas import AppointmentList, AppointmentOut, BookFromWaitlistIn, CancelIn

router = APIRouter(prefix="/appointments", tags=["appointments"])


def to_out(appt: Appointment) -> AppointmentOut:
    latest = appt.predictions[0] if appt.predictions else None
    return AppointmentOut(
        id=appt.id,
        patient_id=appt.patient_id,
        patient_name=appt.patient.display_name,
        preferred_language=appt.patient.preferred_language,
        appointment_at=appt.appointment_at,
        booked_at=appt.booked_at,
        lead_days=(appt.appointment_at.date() - appt.booked_at.date()).days,
        visit_type=appt.visit_type,
        provider=appt.provider,
        status=appt.status,
        risk_score=latest.risk_score if latest else None,
        risk_band=latest.risk_band if latest else None,
        top_reasons=latest.top_reasons if latest else [],
    )


@router.get("", response_model=AppointmentList)
def list_appointments(
    day: date | None = Query(
        None, alias="date", description="Day to show, YYYY-MM-DD. Defaults to tomorrow."
    ),
    min_risk: float | None = Query(
        None, ge=0, le=1, description="Only appointments with risk score at or above this (0 to 1)."
    ),
    db: Session = Depends(get_db),
):
    day = day or (date.today() + timedelta(days=1))
    start = datetime.combine(day, time.min)
    end = start + timedelta(days=1)

    stmt = (
        select(Appointment)
        .options(joinedload(Appointment.patient), selectinload(Appointment.predictions))
        .where(Appointment.appointment_at >= start, Appointment.appointment_at < end)
        .order_by(Appointment.appointment_at)
    )
    items = [to_out(a) for a in db.scalars(stmt).unique()]

    if min_risk is not None:
        items = [a for a in items if a.risk_score is not None and a.risk_score >= min_risk]

    # Highest risk first; unscored appointments keep time order at the end.
    items.sort(key=lambda a: (a.risk_score is None, -(a.risk_score or 0), a.appointment_at))
    return AppointmentList(date=day, count=len(items), appointments=items)


def _load(db: Session, appointment_id: int) -> Appointment:
    appt = db.get(
        Appointment,
        appointment_id,
        options=[joinedload(Appointment.patient), selectinload(Appointment.predictions)],
    )
    if appt is None:
        raise HTTPException(status_code=404, detail=f"Appointment {appointment_id} not found")
    return appt


def _local_naive(value: datetime) -> datetime:
    """Stored times are naive local time; convert an aware input to match."""
    if value.tzinfo is not None:
        return value.astimezone().replace(tzinfo=None)
    return value


@router.get("/{appointment_id}", response_model=AppointmentOut)
def get_appointment(appointment_id: int, db: Session = Depends(get_db)):
    return to_out(_load(db, appointment_id))


CLOSED_STATUSES = ("cancelled", "attended", "no_show")
BOOKABLE_WAITLIST_STATUSES = ("waiting", "approved")


@router.post("/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel_appointment(appointment_id: int, body: CancelIn, db: Session = Depends(get_db)):
    appt = _load(db, appointment_id)
    if body.patient_id is not None and appt.patient_id != body.patient_id:
        raise HTTPException(status_code=403, detail="You can only cancel your own appointments.")
    if appt.status in CLOSED_STATUSES:
        raise HTTPException(
            status_code=409,
            detail=f"Appointment {appointment_id} is already {appt.status} and cannot be cancelled",
        )

    appt.status = "cancelled"
    db.add(ActionLog(
        action_type="cancel_appointment",
        target_type="appointment",
        target_id=appt.id,
        decision="approved",
        actor=body.actor,
        note=body.reason,
    ))
    db.commit()
    db.refresh(appt)
    return to_out(appt)


@router.post("", response_model=AppointmentOut, status_code=201)
def book_from_waitlist(body: BookFromWaitlistIn, db: Session = Depends(get_db)):
    entry = db.get(WaitlistEntry, body.waitlist_entry_id)
    if entry is None:
        raise HTTPException(status_code=404, detail=f"Waitlist entry {body.waitlist_entry_id} not found")
    if entry.status not in BOOKABLE_WAITLIST_STATUSES:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Waitlist entry {entry.id} is {entry.status}; "
                "only waiting or approved entries can be booked"
            ),
        )
    if entry.provider_preference == "only_my_doctor" and body.provider != entry.preferred_provider:
        raise HTTPException(
            status_code=409,
            detail=f"This patient asked to see only {entry.preferred_provider}.",
        )

    now = datetime.now()
    appointment_at = _local_naive(body.appointment_at)
    if appointment_at < now:
        raise HTTPException(status_code=400, detail="appointment_at is in the past")

    clash = db.scalar(
        select(Appointment.id).where(
            Appointment.provider == body.provider,
            Appointment.appointment_at == appointment_at,
            Appointment.status != "cancelled",
        )
    )
    if clash is not None:
        raise HTTPException(
            status_code=409,
            detail=f"{body.provider} already has appointment {clash} at {appointment_at.isoformat()}",
        )

    appt = Appointment(
        patient_id=entry.patient_id,
        booked_at=now,
        appointment_at=appointment_at,
        visit_type=entry.visit_type,
        provider=body.provider,
        status="booked",
    )
    db.add(appt)
    entry.status = "booked"
    db.flush()
    db.add(ActionLog(
        action_type="book_from_waitlist",
        target_type="appointment",
        target_id=appt.id,
        decision="approved",
        actor=body.actor,
        note=f"Booked from waitlist entry {entry.id}",
    ))
    db.commit()
    return to_out(_load(db, appt.id))
