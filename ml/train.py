"""Train the no-show model.

    python -m ml.train

Splits the Kaggle data by appointment date (train / validation / test), fits a
logistic regression baseline and an XGBoost model, picks the flag threshold on
validation, and saves ml/artifacts/model.joblib plus model_card.json.
The test split is not touched here; ml/evaluate.py opens it once.
"""

import json
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from .features import FEATURES, build_features, load_dataset

ARTIFACTS = Path(__file__).resolve().parent / "artifacts"
MODEL_PATH = ARTIFACTS / "model.joblib"
CARD_PATH = ARTIFACTS / "model_card.json"
MODEL_VERSION = "xgb-v1"
SEED = 42

# The front desk can follow up on roughly one appointment in four. The threshold is
# the lowest score that keeps the flagged share under that on validation, which
# catches as many no-shows as the staff time allows. (Maximising F1/F2 instead
# flags 45-65% of the day here, because the classes overlap a lot.)
MAX_FLAG_RATE = 0.25


def split_by_date(df: pd.DataFrame, train_frac: float = 0.70, val_frac: float = 0.15) -> dict:
    """Whole appointment days go to one split, in time order (about 70/15/15 of rows)."""
    per_day = df.groupby("appointment_day").size().sort_index()
    share = per_day.cumsum() / per_day.sum()
    train_end = share[share <= train_frac].index.max()
    val_end = share[share <= train_frac + val_frac].index.max()
    return {
        "train": df[df["appointment_day"] <= train_end],
        "val": df[(df["appointment_day"] > train_end) & (df["appointment_day"] <= val_end)],
        "test": df[df["appointment_day"] > val_end],
    }


def metrics_at(y_true, scores, threshold: float) -> dict:
    flagged = (scores >= threshold).astype(int)
    precision = precision_score(y_true, flagged, zero_division=0)
    return {
        "roc_auc": round(roc_auc_score(y_true, scores), 4),
        "pr_auc": round(average_precision_score(y_true, scores), 4),
        "precision": round(precision, 4),
        "recall": round(recall_score(y_true, flagged), 4),
        "f1": round(f1_score(y_true, flagged), 4),
        "flag_rate": round(float(flagged.mean()), 4),
        # how much more often a flagged appointment is a no-show than an average one
        "lift": round(precision / float(np.mean(y_true)), 2),
    }


def pick_threshold(scores) -> float:
    candidates = np.round(np.arange(0.05, 0.95, 0.01), 2)
    for t in candidates:
        if (scores >= t).mean() <= MAX_FLAG_RATE:
            return float(t)
    return float(candidates[-1])


def describe_split(part: pd.DataFrame) -> dict:
    return {
        "rows": len(part),
        "from": str(part["appointment_day"].min().date()),
        "to": str(part["appointment_day"].max().date()),
        "no_show_rate": round(float(part["no_show"].mean()), 4),
    }


def main() -> None:
    df = load_dataset()
    splits = split_by_date(df)
    X = {name: build_features(part) for name, part in splits.items()}
    y = {name: part["no_show"].to_numpy() for name, part in splits.items()}

    baseline = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    baseline.fit(X["train"], y["train"])

    xgb = XGBClassifier(
        n_estimators=1000,
        learning_rate=0.03,
        max_depth=4,
        min_child_weight=10,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric="aucpr",
        early_stopping_rounds=50,
        random_state=SEED,
    )
    xgb.fit(X["train"], y["train"], eval_set=[(X["val"], y["val"])], verbose=False)

    results = {}
    thresholds = {}
    for name, model in [("baseline_logreg", baseline), ("xgboost", xgb)]:
        val_scores = model.predict_proba(X["val"])[:, 1]
        t = pick_threshold(val_scores)
        thresholds[name] = t
        results[name] = {
            "threshold": t,
            "train": metrics_at(y["train"], model.predict_proba(X["train"])[:, 1], t),
            "val": metrics_at(y["val"], val_scores, t),
        }

    threshold = thresholds["xgboost"]
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {"model": xgb, "baseline": baseline, "features": FEATURES, "threshold": threshold,
         "version": MODEL_VERSION},
        MODEL_PATH,
    )

    card = {
        "model_version": MODEL_VERSION,
        "trained_on": str(date.today()),
        "data": "Kaggle 'Medical Appointment No Shows' (Brazil, 2016), public",
        "rows_after_cleaning": len(df),
        "splits": {name: describe_split(part) for name, part in splits.items()},
        "features": FEATURES,
        "excluded_features": {
            "gender, scholarship, neighbourhood": "not used by the model, results reported by group instead",
            "alcoholism, handicap": "not stored in the app, sensitive",
            "sms_received": "mostly a proxy for lead time in this dataset",
        },
        "xgboost_best_iteration": int(xgb.best_iteration),
        "threshold": threshold,
        "threshold_rule": f"lowest score that flags at most {MAX_FLAG_RATE:.0%} of validation appointments",
        "results": results,
    }
    CARD_PATH.write_text(json.dumps(card, indent=2) + "\n", encoding="utf-8")

    print(f"Saved {MODEL_PATH.name} and {CARD_PATH.name} (no test results yet: run python -m ml.evaluate)")
    for name, r in results.items():
        print(f"  {name:16s} threshold {r['threshold']:.2f}  train {r['train']}  val {r['val']}")


if __name__ == "__main__":
    main()
