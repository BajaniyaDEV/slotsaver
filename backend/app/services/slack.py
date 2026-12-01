"""Slack incoming webhook helper.

Posts when SLACK_WEBHOOK_URL is a real webhook.
Logs the payload when the URL is missing or still the .env.example placeholder.
"""

from __future__ import annotations

import logging

import requests

from ..config import SLACK_PLACEHOLDER, SLACK_WEBHOOK_URL

logger = logging.getLogger("slotsaver.slack")


def webhook_is_live() -> bool:
    url = SLACK_WEBHOOK_URL
    if not url:
        return False
    if url == SLACK_PLACEHOLDER or "XXX/YYY/ZZZ" in url:
        return False
    return url.startswith("https://hooks.slack.com/")


def post_message(text: str) -> dict:
    """Send text to Slack, or dry-run. Returns status info for the API response."""
    if not webhook_is_live():
        logger.info("Slack dry-run (no live webhook):\n%s", text)
        return {"dry_run": True, "slack_status": "dry_run_logged"}

    try:
        res = requests.post(SLACK_WEBHOOK_URL, json={"text": text}, timeout=10)
        res.raise_for_status()
        logger.info("Slack webhook accepted (%s)", res.status_code)
        return {"dry_run": False, "slack_status": "posted"}
    except requests.RequestException as exc:
        logger.exception("Slack webhook failed")
        return {"dry_run": False, "slack_status": f"error: {exc}"}
