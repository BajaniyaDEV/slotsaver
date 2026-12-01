"""High-risk appointment digest for Slack (and dry-run logs)."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from ..config import HIGH_RISK_THRESHOLD
from ..models import Appointment
from .slack import post_message


def _latest_score(appt: Appointment) -> float | None:
    if not appt.predictions:
        return None
    return appt.predictions[0].risk_score


def collect_high_risk(
    db: Session,
    day: date | None = None,
    threshold: float | None = None,
) -> tuple[date, float, list[Appointment]]:
    day = day or (date.today() + timedelta(days=1))
    threshold = HIGH_RISK_THRESHOLD if threshold is None else threshold
    start = datetime.combine(day, time.min)
    end = start + timedelta(days=1)

    stmt = (
        select(Appointment)
        .options(joinedload(Appointment.patient), selectinload(Appointment.predictions))
        .where(Appointment.appointment_at >= start, Appointment.appointment_at < end)
        .order_by(Appointment.appointment_at)
    )
    high = []
    for appt in db.scalars(stmt).unique():
        score = _latest_score(appt)
        if score is not None and score >= threshold:
            high.append(appt)
    high.sort(key=lambda a: -(_latest_score(a) or 0))
    return day, threshold, high


def format_digest(day: date, threshold: float, appointments: list[Appointment]) -> str:
    lines = [
        f"*SlotSaver high-risk digest* for {day.isoformat()}",
        f"Threshold: {threshold:.0%} · Count: {len(appointments)}",
        "",
    ]
    if not appointments:
        lines.append("No appointments at or above the threshold.")
        return "\n".join(lines)

    for appt in appointments[:15]:
        score = _latest_score(appt) or 0
        when = appt.appointment_at.strftime("%H:%M")
        name = appt.patient.display_name
        lines.append(f"• {when} · {name} · {appt.visit_type} · risk {score:.0%}")
    if len(appointments) > 15:
        lines.append(f"…and {len(appointments) - 15} more")
    lines.append("")
    lines.append("Scores are for planning reminders only. Staff approve every action.")
    return "\n".join(lines)


def send_high_risk_digest(
    db: Session,
    day: date | None = None,
    threshold: float | None = None,
) -> dict:
    day, threshold, high = collect_high_risk(db, day=day, threshold=threshold)
    message = format_digest(day, threshold, high)
    slack = post_message(message)
    return {
        "date": day,
        "high_risk_count": len(high),
        "threshold": threshold,
        "message": message,
        **slack,
    }
