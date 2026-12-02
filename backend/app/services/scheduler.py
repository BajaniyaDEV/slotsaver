"""APScheduler job for the daily high-risk Slack digest."""

from __future__ import annotations

import logging
from datetime import date, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from ..config import ALERT_SCHEDULE_HOUR
from ..database import SessionLocal
from .alerts import send_high_risk_digest

logger = logging.getLogger("slotsaver.scheduler")

_scheduler: BackgroundScheduler | None = None


def _score_tomorrow_if_possible(db) -> None:
    """Refresh tomorrow's scores before the digest when a trained model is on disk."""
    try:
        from ml.predict import model_available
        from ml.score import score_appointments
    except ImportError:
        logger.info("Pre-digest scoring skipped (ml package not importable)")
        return

    if not model_available():
        logger.info("Pre-digest scoring skipped (model not loaded)")
        return

    tomorrow = date.today() + timedelta(days=1)
    try:
        n = score_appointments(db, tomorrow, tomorrow + timedelta(days=1))
        logger.info("Pre-digest scored %s appointments for %s", n, tomorrow.isoformat())
    except Exception:  # noqa: BLE001 - digest should still run if scoring fails
        logger.exception("Pre-digest scoring failed; continuing with existing predictions")


def _run_digest() -> None:
    db = SessionLocal()
    try:
        _score_tomorrow_if_possible(db)
        result = send_high_risk_digest(db)
        logger.info(
            "Scheduled digest: %s high-risk, slack=%s",
            result["high_risk_count"],
            result["slack_status"],
        )
    except Exception:  # noqa: BLE001 - never crash the API process from a cron job
        logger.exception("Scheduled high-risk digest failed")
    finally:
        db.close()


def start_scheduler() -> BackgroundScheduler | None:
    """Start the background scheduler. No-op when ALERT_SCHEDULE_HOUR < 0."""
    global _scheduler
    if ALERT_SCHEDULE_HOUR < 0:
        logger.info("Alert scheduler disabled (ALERT_SCHEDULE_HOUR < 0)")
        return None
    if _scheduler is not None:
        return _scheduler

    # Local machine timezone keeps demo laptops simple (no extra tz database required).
    _scheduler = BackgroundScheduler()
    _scheduler.add_job(
        _run_digest,
        CronTrigger(hour=ALERT_SCHEDULE_HOUR, minute=0),
        id="high_risk_digest",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("Alert scheduler started (daily at %02d:00 machine local time)", ALERT_SCHEDULE_HOUR)
    return _scheduler


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
        logger.info("Alert scheduler stopped")
