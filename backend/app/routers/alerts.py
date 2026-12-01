"""On-demand high-risk digest (same payload the scheduler sends to Slack)."""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas import AlertDigestOut
from ..services.alerts import send_high_risk_digest

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.post("/high-risk-digest", response_model=AlertDigestOut)
def high_risk_digest(
    day: date | None = Query(None, description="Day to scan, YYYY-MM-DD. Defaults to tomorrow."),
    threshold: float | None = Query(None, ge=0, le=1, description="Override HIGH_RISK_THRESHOLD."),
    db: Session = Depends(get_db),
):
    result = send_high_risk_digest(db, day=day, threshold=threshold)
    return AlertDigestOut(**result)
