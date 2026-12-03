"""Request and response shapes (Pydantic)."""

from datetime import date, datetime

from pydantic import BaseModel, Field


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
