"""Waitlist endpoints: list open entries and suggest a match for a freed slot."""

from datetime import time

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..models import Appointment, WaitlistEntry
from ..schemas import WaitlistList, WaitlistOut, WaitlistSuggestOut

router = APIRouter(prefix="/waitlist", tags=["waitlist"])


def to_out(entry: WaitlistEntry) -> WaitlistOut:
    return WaitlistOut(
        id=entry.id,
        patient_id=entry.patient_id,
        patient_name=entry.patient.display_name,
        preferred_language=entry.patient.preferred_language,
        visit_type=entry.visit_type,
        preferred_time=entry.preferred_time,
        status=entry.status,
        notes=entry.notes,
        provider_preference=entry.provider_preference or "any",
        preferred_provider=entry.preferred_provider,
        concern=entry.concern,
        concern_duration=entry.concern_duration,
        created_at=entry.created_at,
    )


def _time_bucket(t: time) -> str:
    return "Morning" if t.hour < 12 else "Afternoon"


@router.get("", response_model=WaitlistList)
def list_waitlist(
    status: str | None = Query(None, description="Filter by status, e.g. waiting"),
    db: Session = Depends(get_db),
):
    stmt = select(WaitlistEntry).options(joinedload(WaitlistEntry.patient)).order_by(WaitlistEntry.created_at)
    if status:
        stmt = stmt.where(WaitlistEntry.status == status)
    entries = [to_out(e) for e in db.scalars(stmt).unique()]
    return WaitlistList(count=len(entries), entries=entries)


@router.get("/suggestions", response_model=WaitlistSuggestOut)
def suggest_for_appointment(
    appointment_id: int = Query(..., ge=1),
    limit: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    appt = db.get(Appointment, appointment_id, options=[joinedload(Appointment.patient)])
    if appt is None:
        raise HTTPException(status_code=404, detail=f"Appointment {appointment_id} not found")

    bucket = _time_bucket(appt.appointment_at.time())
    stmt = (
        select(WaitlistEntry)
        .options(joinedload(WaitlistEntry.patient))
        .where(WaitlistEntry.status == "waiting", WaitlistEntry.visit_type == appt.visit_type)
        .order_by(WaitlistEntry.created_at)
    )
    # Patients who only want their own family doctor are not offered another provider's slot.
    candidates = [
        e
        for e in db.scalars(stmt).unique()
        if e.provider_preference != "only_my_doctor" or e.preferred_provider == appt.provider
    ]

    def rank(entry: WaitlistEntry) -> tuple[int, int]:
        # Prefer matching time preference, then earlier signup.
        time_ok = entry.preferred_time in (bucket, "Anytime")
        return (0 if time_ok else 1, entry.id)

    candidates.sort(key=rank)
    suggestions = [to_out(e) for e in candidates[:limit]]
    return WaitlistSuggestOut(
        appointment_id=appt.id,
        visit_type=appt.visit_type,
        appointment_at=appt.appointment_at,
        suggestions=suggestions,
    )
