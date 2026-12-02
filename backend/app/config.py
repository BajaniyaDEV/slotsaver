"""App settings, read from environment variables (.env)."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

REPO_ROOT = Path(__file__).resolve().parents[2]

# PostgreSQL by default (see docker-compose.yml). For a quick start without Docker,
# set DATABASE_URL=sqlite:///./slotsaver.db in .env.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://slotsaver:slotsaver@localhost:5432/slotsaver",
)

# Comma-separated list of frontend origins allowed to call the API.
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]

LOG_DIR = os.getenv("LOG_DIR", "logs")

# Slack: real webhook posts; missing or placeholder URL stays in dry-run (log only).
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "").strip()
SLACK_PLACEHOLDER = "https://hooks.slack.com/services/XXX/YYY/ZZZ"
# Match Amal's model cutoff (high band >= 0.35). Override in .env if needed.
HIGH_RISK_THRESHOLD = float(os.getenv("HIGH_RISK_THRESHOLD", "0.35"))

# Scheduler: hour (0-23) local time for the daily high-risk digest. 0 disables auto-run.
ALERT_SCHEDULE_HOUR = int(os.getenv("ALERT_SCHEDULE_HOUR", "7"))

# RAG: clinic policy markdown files and the on-disk FAISS index.
POLICIES_DIR = Path(os.getenv("POLICIES_DIR", str(REPO_ROOT / "data" / "policies")))
RAG_INDEX_DIR = Path(os.getenv("RAG_INDEX_DIR", str(REPO_ROOT / "data" / "rag_index")))
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "3"))
