"""Staff approval / rejection log. Every outbound action needs a row here."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ActionLog, Reminder, WaitlistEntry
from ..schemas import ActionIn, ActionOut

router = APIRouter(prefix="/actions", tags=["actions"])


def _apply_side_effects(db: Session, body: ActionIn) -> None:
    if body.target_type == "waitlist_entry":
        entry = db.get(WaitlistEntry, body.target_id)
        if entry is None:
            raise HTTPException(status_code=404, detail=f"Waitlist entry {body.target_id} not found")
        entry.status = "approved" if body.decision == "approved" else "declined"
    elif body.target_type == "reminder":
        reminder = db.get(Reminder, body.target_id)
        if reminder is None:
            raise HTTPException(status_code=404, detail=f"Reminder {body.target_id} not found")
        reminder.status = "approved" if body.decision == "approved" else "rejected"
    # appointment targets are logged only (status changes stay with appointment owners)


@router.post("", response_model=ActionOut, status_code=201)
def create_action(body: ActionIn, db: Session = Depends(get_db)):
    _apply_side_effects(db, body)
    row = ActionLog(
        action_type=body.action_type,
        target_type=body.target_type,
        target_id=body.target_id,
        decision=body.decision,
        actor=body.actor,
        note=body.note,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return ActionOut(
        id=row.id,
        action_type=row.action_type,
        target_type=row.target_type,
        target_id=row.target_id,
        decision=row.decision,
        actor=row.actor,
        note=row.note,
        created_at=row.created_at,
    )
