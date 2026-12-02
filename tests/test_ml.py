"""ML tests. They train a tiny model on made-up rows, so no Kaggle CSV or saved model is needed."""

from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd
import pytest
from xgboost import XGBClassifier

from backend.app.models import Appointment, Prediction
from ml.features import FEATURES, add_history, build_features
from ml.predict import band, score_features
from ml.score import score_appointments
from ml.train import pick_threshold


def visits(*rows):
    return pd.DataFrame(rows, columns=["patient_id", "appointment_day", "no_show"]).assign(
        appointment_day=lambda d: pd.to_datetime(d["appointment_day"])
    )


def test_history_only_counts_earlier_days():
    df = visits(
        ("p1", "2016-05-02", 1),
        ("p1", "2016-05-02", 0),  # same day as the one above: neither sees the other
        ("p1", "2016-05-09", 0),
        ("p1", "2016-05-16", 1),
        ("p2", "2016-05-09", 1),
    )
    out = add_history(df).sort_values(["patient_id", "appointment_day"]).reset_index(drop=True)
    assert out["prior_appts"].tolist() == [0, 0, 2, 3, 0]
    assert out["prior_no_shows"].tolist() == [0, 0, 1, 1, 0]


def test_build_features_lead_time_and_rate():
    rows = pd.DataFrame({
        "age": [30, 70],
        "booked_at": pd.to_datetime(["2016-05-01 15:30", "2016-05-10 08:00"]),
        "appointment_day": pd.to_datetime(["2016-05-11", "2016-05-10"]),
        "hypertension": [0, 1],
        "diabetes": [0, 0],
        "prior_appts": [4, 0],
        "prior_no_shows": [1, 0],
    })
    X = build_features(rows)
    assert list(X.columns) == FEATURES
    assert X["lead_days"].tolist() == [10, 0]
    assert X["same_day"].tolist() == [0, 1]
    assert X["prior_no_show_rate"].tolist() == [0.25, 0.0]  # no history -> 0, not NaN


def test_threshold_respects_flag_cap():
    scores = np.linspace(0, 1, 1000)
    t = pick_threshold(scores)
    assert (scores >= t).mean() <= 0.25


def test_bands():
    assert band(0.50, threshold=0.35) == "high"
    assert band(0.25, threshold=0.35) == "medium"
    assert band(0.10, threshold=0.35) == "low"


@pytest.fixture(scope="module")
def tiny_bundle():
    # Long lead time and earlier no-shows mean more no-shows, like the real data.
    rng = np.random.default_rng(0)
    n = 2000
    X = pd.DataFrame({
        "age": rng.integers(0, 90, n),
        "lead_days": rng.integers(0, 60, n),
        "weekday": rng.integers(0, 5, n),
        "hypertension": rng.integers(0, 2, n),
        "diabetes": rng.integers(0, 2, n),
        "prior_appts": rng.integers(0, 6, n),
    })
    X["same_day"] = (X["lead_days"] == 0).astype(int)
    X["prior_no_shows"] = (X["prior_appts"] * rng.random(n) * 0.5).astype(int)
    X["prior_no_show_rate"] = (X["prior_no_shows"] / X["prior_appts"].where(X["prior_appts"] > 0)).fillna(0)
    X = X[FEATURES]
    p = 1 / (1 + np.exp(-(-2.5 + X["lead_days"] / 20 + X["prior_no_shows"])))
    y = (rng.random(n) < p).astype(int)
    model = XGBClassifier(n_estimators=40, max_depth=3, random_state=0).fit(X, y)
    return {"model": model, "features": FEATURES, "threshold": 0.35, "version": "test-xgb"}


def test_scores_come_with_reasons(tiny_bundle):
    X = pd.DataFrame([
        {"age": 25, "lead_days": 50, "same_day": 0, "weekday": 0, "hypertension": 0, "diabetes": 0,
         "prior_appts": 4, "prior_no_shows": 3, "prior_no_show_rate": 0.75},
        {"age": 60, "lead_days": 0, "same_day": 1, "weekday": 2, "hypertension": 1, "diabetes": 0,
         "prior_appts": 3, "prior_no_shows": 0, "prior_no_show_rate": 0.0},
    ])
    out = score_features(X, tiny_bundle)
    risky, safe = out.iloc[0], out.iloc[1]
    assert risky["risk_score"] > safe["risk_score"]
    assert risky["risk_band"] == "high"
    assert "Booked 50 days ahead" in risky["top_reasons"]
    assert "Missed 3 of 4 earlier appointments" in risky["top_reasons"]
    assert len(risky["top_reasons"]) <= 3


def test_score_appointments_writes_predictions(db_session, tiny_bundle):
    tomorrow = date.today() + timedelta(days=1)
    # appointment 2 (patient 2) gets a resolved no-show in the past to count as history
    db_session.add(Appointment(
        patient_id=2, booked_at=datetime.now() - timedelta(days=40),
        appointment_at=datetime.now() - timedelta(days=30), visit_type="Follow-up",
        provider="Dr. Test", status="no_show",
    ))
    db_session.commit()

    n = score_appointments(db_session, tomorrow, tomorrow + timedelta(days=1), bundle=tiny_bundle)
    assert n == 2
    newest = (
        db_session.query(Prediction)
        .filter_by(appointment_id=2, model_version="test-xgb")
        .one()
    )
    assert 0 <= newest.risk_score <= 1
    assert newest.risk_band in ("low", "medium", "high")
