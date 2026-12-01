"""Reminder draft storage. LLM text generation is Pratik's; this holds the records."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Appointment, Reminder
from ..schemas import ReminderIn, ReminderOut

router = APIRouter(prefix="/reminders", tags=["reminders"])


def to_out(row: Reminder) -> ReminderOut:
    return ReminderOut(
        id=row.id,
        appointment_id=row.appointment_id,
        channel=row.channel,
        language=row.language,
        body=row.body,
        status=row.status,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@router.get("", response_model=list[ReminderOut])
def list_reminders(
    appointment_id: int | None = Query(None, ge=1),
    db: Session = Depends(get_db),
):
    stmt = select(Reminder).order_by(Reminder.created_at.desc())
    if appointment_id is not None:
        stmt = stmt.where(Reminder.appointment_id == appointment_id)
    return [to_out(r) for r in db.scalars(stmt)]


@router.post("", response_model=ReminderOut, status_code=201)
def create_reminder(body: ReminderIn, db: Session = Depends(get_db)):
    if db.get(Appointment, body.appointment_id) is None:
        raise HTTPException(status_code=404, detail=f"Appointment {body.appointment_id} not found")
    row = Reminder(
        appointment_id=body.appointment_id,
        channel=body.channel,
        language=body.language,
        body=body.body,
        status=body.status,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return to_out(row)
