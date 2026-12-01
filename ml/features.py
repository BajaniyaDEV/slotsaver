"""Cleaning and feature building for the no-show model.

The same feature function is used for training (Kaggle rows) and for scoring
the app's own appointments, so both sides see features computed the same way.

Features we deliberately leave out:
- Gender, Scholarship (welfare), Neighbourhood: we report results by these groups
  instead of letting the model use them. Neighbourhood is also not in the app.
- Alcoholism, Handcap: not stored in the app and too sensitive for what they add.
- SMS_received: in the Kaggle data SMS were only sent for appointments booked
  days ahead, so it mostly re-encodes lead time. The app has sms_consent, which
  is a different thing.
"""

from pathlib import Path

import pandas as pd

RAW_CSV = Path(__file__).resolve().parents[1] / "data" / "raw" / "KaggleV2-May-2016.csv"

FEATURES = [
    "age",
    "lead_days",
    "same_day",
    "weekday",
    "hypertension",
    "diabetes",
    "prior_appts",
    "prior_no_shows",
    "prior_no_show_rate",
]


def load_raw(path: Path = RAW_CSV) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Download the Kaggle 'Medical Appointment No Shows' CSV "
            "into data/raw/ (see data/download.py)."
        )
    return pd.read_csv(path)


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Rename columns, fix types and drop rows that can't be real."""
    df = raw.rename(
        columns={
            "PatientId": "patient_id",
            "AppointmentID": "appointment_id",
            "Gender": "gender",
            "ScheduledDay": "booked_at",
            "AppointmentDay": "appointment_day",
            "Age": "age",
            "Neighbourhood": "neighbourhood",
            "Scholarship": "scholarship",
            "Hipertension": "hypertension",
            "Diabetes": "diabetes",
            "Alcoholism": "alcoholism",
            "Handcap": "handicap",
            "SMS_received": "sms_received",
            "No-show": "no_show",
        }
    )
    # PatientId comes in as a float like 2.98e13; keep it as an exact string key.
    df["patient_id"] = df["patient_id"].map(lambda v: f"{v:.0f}")
    # Both columns are UTC timestamps; AppointmentDay never has a time (always 00:00).
    for col in ("booked_at", "appointment_day"):
        df[col] = pd.to_datetime(df[col], utc=True).dt.tz_localize(None)
    df["appointment_day"] = df["appointment_day"].dt.normalize()
    df["no_show"] = (df["no_show"] == "Yes").astype(int)

    df = df[(df["age"] >= 0) & (df["age"] <= 110)]
    # A handful of rows are "booked" after the appointment day. Data entry errors.
    df = df[df["booked_at"].dt.normalize() <= df["appointment_day"]]
    df = df.drop_duplicates(subset="appointment_id")

    return df.sort_values(["appointment_day", "appointment_id"]).reset_index(drop=True)


def add_history(df: pd.DataFrame) -> pd.DataFrame:
    """Prior appointment counts per patient, using only earlier appointment days.

    Appointments on the same day as the current one are not counted, since on the
    evening before we wouldn't know whether those were attended yet.
    """
    daily = (
        df.groupby(["patient_id", "appointment_day"])["no_show"]
        .agg(appts="size", no_shows="sum")
        .reset_index()
        .sort_values(["patient_id", "appointment_day"])
    )
    by_patient = daily.groupby("patient_id")
    daily["prior_appts"] = by_patient["appts"].cumsum() - daily["appts"]
    daily["prior_no_shows"] = by_patient["no_shows"].cumsum() - daily["no_shows"]

    out = df.merge(
        daily[["patient_id", "appointment_day", "prior_appts", "prior_no_shows"]],
        on=["patient_id", "appointment_day"],
        how="left",
    )
    return out


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Turn rows with the columns below into the model's feature matrix.

    Needs: age, booked_at, appointment_day, hypertension, diabetes,
    prior_appts, prior_no_shows.
    """
    booked_day = pd.to_datetime(df["booked_at"]).dt.normalize()
    appt_day = pd.to_datetime(df["appointment_day"]).dt.normalize()
    lead = (appt_day - booked_day).dt.days

    X = pd.DataFrame(index=df.index)
    X["age"] = df["age"].astype(int)
    X["lead_days"] = lead.clip(lower=0).astype(int)
    X["same_day"] = (lead == 0).astype(int)
    X["weekday"] = appt_day.dt.day_of_week.astype(int)  # 0 = Monday
    X["hypertension"] = df["hypertension"].astype(int)
    X["diabetes"] = df["diabetes"].astype(int)
    X["prior_appts"] = df["prior_appts"].astype(int)
    X["prior_no_shows"] = df["prior_no_shows"].astype(int)
    X["prior_no_show_rate"] = (X["prior_no_shows"] / X["prior_appts"].where(X["prior_appts"] > 0)).fillna(0.0)
    return X[FEATURES]


def load_dataset(path: Path = RAW_CSV) -> pd.DataFrame:
    """Cleaned Kaggle rows with history columns, ready for build_features()."""
    return add_history(clean(load_raw(path)))
