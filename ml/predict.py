"""Score appointments with the trained model and explain each score in plain words.

    from ml.predict import score_rows
    scored = score_rows(rows)   # rows: DataFrame with the columns build_features() needs

Reasons come from XGBoost's own SHAP values (pred_contribs), so serving doesn't
need the shap package. Only factors that push the risk *up* become reasons.
"""

from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb

from .features import FEATURES, build_features

MODEL_PATH = Path(__file__).resolve().parent / "artifacts" / "model.joblib"

# Roughly the no-show rate in the training data. Below it the risk is "low".
MEDIUM_FROM = 0.20
# Contributions smaller than this (in log-odds) are noise, not a reason.
MIN_CONTRIBUTION = 0.02
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# Features that describe the same thing are explained together.
GROUPS = {
    "lead": ["lead_days", "same_day"],
    "history": ["prior_appts", "prior_no_shows", "prior_no_show_rate"],
    "age": ["age"],
    "weekday": ["weekday"],
    "hypertension": ["hypertension"],
    "diabetes": ["diabetes"],
}


@lru_cache(maxsize=1)
def load_model(path: Path = MODEL_PATH) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Train it first: python -m ml.train")
    return joblib.load(path)


def model_available(path: Path = MODEL_PATH) -> bool:
    return path.exists()


def band(score: float, threshold: float) -> str:
    if score >= threshold:
        return "high"
    return "medium" if score >= MEDIUM_FROM else "low"


def _reason(group: str, x: pd.Series) -> str | None:
    if group == "lead":
        days = int(x["lead_days"])
        return "Booked the same day" if days == 0 else f"Booked {days} day{'s' if days != 1 else ''} ahead"
    if group == "history":
        seen, missed = int(x["prior_appts"]), int(x["prior_no_shows"])
        if missed:
            return f"Missed {missed} of {seen} earlier appointments"
        return "No earlier appointments on record" if seen == 0 else None
    if group == "age":
        return f"Age {int(x['age'])}"
    if group == "weekday":
        return f"{WEEKDAYS[int(x['weekday'])]} appointment"
    # A condition being absent isn't something staff can act on.
    if group in ("hypertension", "diabetes") and x[group]:
        return f"Has {group}"
    return None


def explain(X: pd.DataFrame, contribs: np.ndarray, top_n: int = 3) -> list[list[str]]:
    col = {name: i for i, name in enumerate(X.columns)}
    out = []
    for row_i in range(len(X)):
        x = X.iloc[row_i]
        pushes = []
        for group, cols in GROUPS.items():
            value = sum(contribs[row_i, col[c]] for c in cols)
            if value > MIN_CONTRIBUTION:
                text = _reason(group, x)
                if text:
                    pushes.append((value, text))
        pushes.sort(reverse=True)
        out.append([text for _, text in pushes[:top_n]])
    return out


def score_features(X: pd.DataFrame, bundle: dict | None = None) -> pd.DataFrame:
    bundle = bundle or load_model()
    model = bundle["model"]
    X = X[FEATURES]
    scores = model.predict_proba(X)[:, 1].astype(float)  # float32 otherwise, 0.426 -> 0.42599999
    # last column of pred_contribs is the bias term
    contribs = model.get_booster().predict(xgb.DMatrix(X), pred_contribs=True)[:, :-1]
    return pd.DataFrame(
        {
            "risk_score": np.round(scores, 3),
            "risk_band": [band(s, bundle["threshold"]) for s in scores],
            "top_reasons": explain(X, contribs),
        },
        index=X.index,
    )


def score_rows(rows: pd.DataFrame, bundle: dict | None = None) -> pd.DataFrame:
    return score_features(build_features(rows), bundle)
