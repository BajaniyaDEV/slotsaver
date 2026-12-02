"""Serve the trained model's card so the UI can show real metrics."""

import json

from fastapi import APIRouter, HTTPException

from ..config import REPO_ROOT

router = APIRouter(tags=["model"])

_CARD_PATH = REPO_ROOT / "ml" / "artifacts" / "model_card.json"


@router.get("/model")
def get_model_card():
    if not _CARD_PATH.is_file():
        raise HTTPException(status_code=404, detail="model_card.json not found")
    try:
        return json.loads(_CARD_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=500, detail="model_card.json is invalid JSON") from exc
