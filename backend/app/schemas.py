"""Request and response shapes (Pydantic)."""

import re
from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator


class HealthOut(BaseModel):
    status: str
    database: str
    model: str


class AppointmentOut(BaseModel):
    id: int
    patient_id: int
    patient_name: str
    preferred_language: str
    appointment_at: datetime
    booked_at: datetime
    lead_days: int
    visit_type: str
    provider: str
    status: str
    risk_score: float | None = None
    risk_band: str | None = None
    top_reasons: list[str] = []


class CancelIn(BaseModel):
    actor: str = Field(default="front_desk", min_length=1, max_length=80)
    reason: str | None = Field(default=None, max_length=255)
    # Set when a patient cancels: the appointment must belong to this patient.
    patient_id: int | None = Field(default=None, ge=1)


class BookFromWaitlistIn(BaseModel):
    waitlist_entry_id: int = Field(..., ge=1)
    appointment_at: datetime
    provider: str = Field(..., min_length=1, max_length=100)
    actor: str = Field(..., min_length=1, max_length=80)


class AppointmentList(BaseModel):
    date: date
    count: int
    appointments: list[AppointmentOut]


class WaitlistOut(BaseModel):
    id: int
    patient_id: int
    patient_name: str
    preferred_language: str
    visit_type: str
    preferred_time: str
    status: str
    notes: str | None = None
    created_at: datetime


class WaitlistList(BaseModel):
    count: int
    entries: list[WaitlistOut]


class WaitlistSuggestOut(BaseModel):
    appointment_id: int
    visit_type: str
    appointment_at: datetime
    suggestions: list[WaitlistOut]


class ActionIn(BaseModel):
    action_type: str = Field(..., min_length=1, max_length=40)
    target_type: str = Field(..., min_length=1, max_length=40)
    target_id: int = Field(..., ge=1)
    decision: str = Field(..., pattern="^(approved|rejected)$")
    actor: str = Field(default="front_desk", max_length=80)
    note: str | None = Field(default=None, max_length=255)


class ActionOut(BaseModel):
    id: int
    action_type: str
    target_type: str
    target_id: int
    decision: str
    actor: str
    note: str | None = None
    created_at: datetime


class ReminderIn(BaseModel):
    appointment_id: int = Field(..., ge=1)
    channel: str = Field(default="sms", max_length=20)
    language: str = Field(default="English", max_length=30)
    body: str = Field(default="", max_length=4000)
    status: str = Field(default="draft", pattern="^(draft|approved|sent|rejected)$")


class ReminderOut(BaseModel):
    id: int
    appointment_id: int
    channel: str
    language: str
    body: str
    status: str
    created_at: datetime
    updated_at: datetime


class RagQueryIn(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    top_k: int | None = Field(default=None, ge=1, le=10)


class RagSource(BaseModel):
    source_file: str
    title: str
    chunk_index: int
    score: float
    content: str


class RagQueryOut(BaseModel):
    question: str
    match: bool
    answer: str
    sources: list[RagSource]


class AlertDigestOut(BaseModel):
    date: date
    high_risk_count: int
    threshold: float
    dry_run: bool
    message: str
    slack_status: str


class ErrorOut(BaseModel):
    error: str
    detail: str | list | None = None


# ---- Patient self-service -------------------------------------------------

# Options patients can pick. Visit types and times match seed.py.
PATIENT_LANGUAGES = ("English", "French", "Punjabi", "Mandarin", "Arabic", "Spanish", "Tagalog")
VISIT_TYPES = ("Follow-up", "New patient", "Chronic care", "Vaccination", "Lab review", "Prenatal")
PREFERRED_TIMES = ("Morning", "Afternoon", "Anytime")
SEX_ON_HEALTH_CARD = ("F", "M", "X")  # stored in Patient.gender

_PHONE_RE = re.compile(r"^[0-9 +\-()]{7,20}$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def age_on(born: date, today: date) -> int:
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


def _one_of(value: str, options: tuple[str, ...]) -> str:
    if value not in options:
        raise ValueError(f"must be one of: {', '.join(options)}")
    return value


class _VisitChoice(BaseModel):
    visit_type: str
    preferred_time: str

    @field_validator("visit_type")
    @classmethod
    def _visit_type(cls, v: str) -> str:
        return _one_of(v, VISIT_TYPES)

    @field_validator("preferred_time")
    @classmethod
    def _preferred_time(cls, v: str) -> str:
        return _one_of(v, PREFERRED_TIMES)


class PatientRegisterIn(_VisitChoice):
    full_name: str = Field(..., min_length=2, max_length=80)
    date_of_birth: date
    sex: str  # as on the health card: F, M or X
    phone: str
    email: str | None = Field(default=None, max_length=120)
    preferred_language: str = "English"
    needs_interpreter: bool = False
    sms_consent: bool = False
    accessibility_needs: str | None = Field(default=None, max_length=255)

    @field_validator("full_name")
    @classmethod
    def _full_name(cls, v: str) -> str:
        v = " ".join(v.split())
        if not 2 <= len(v) <= 80:
            raise ValueError("must be 2 to 80 characters")
        return v

    @field_validator("date_of_birth")
    @classmethod
    def _dob(cls, v: date) -> date:
        today = date.today()
        if v >= today:
            raise ValueError("must be in the past")
        if age_on(v, today) > 120:
            raise ValueError("age must be between 0 and 120")
        return v

    @field_validator("sex")
    @classmethod
    def _sex(cls, v: str) -> str:
        return _one_of(v, SEX_ON_HEALTH_CARD)

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        v = v.strip()
        if not _PHONE_RE.match(v):
            raise ValueError("must be 7 to 20 characters: digits, spaces, +, -, ( or )")
        return v

    @field_validator("email")
    @classmethod
    def _email(cls, v: str | None) -> str | None:
        if v is None or not v.strip():
            return None
        v = v.strip()
        if not _EMAIL_RE.match(v):
            raise ValueError("is not a valid email address")
        return v

    @field_validator("preferred_language")
    @classmethod
    def _language(cls, v: str) -> str:
        return _one_of(v, PATIENT_LANGUAGES)

    @field_validator("accessibility_needs")
    @classmethod
    def _accessibility(cls, v: str | None) -> str | None:
        return v.strip() or None if v is not None else None


class PatientRegisterOut(BaseModel):
    patient_id: int
    full_name: str
    waitlist_entry_id: int


class PatientSignInIn(BaseModel):
    patient_id: int = Field(..., ge=1)
    date_of_birth: date


class PatientOut(BaseModel):
    """Profile a patient can see about themselves. No health flags or risk."""

    id: int
    full_name: str
    date_of_birth: date | None = None
    age: int
    phone: str | None = None
    email: str | None = None
    preferred_language: str
    needs_interpreter: bool
    sms_consent: bool
    accessibility_needs: str | None = None


class PatientAppointmentOut(BaseModel):
    """An appointment as the patient sees it. Deliberately no risk score, band or reasons."""

    id: int
    appointment_at: datetime
    visit_type: str
    provider: str
    status: str


class PatientAppointmentList(BaseModel):
    patient_id: int
    count: int
    appointments: list[PatientAppointmentOut]


class AppointmentRequestIn(_VisitChoice):
    note: str | None = Field(default=None, max_length=255)
