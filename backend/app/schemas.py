"""Request and response shapes (Pydantic)."""

import re
from datetime import date, datetime

from pydantic import BaseModel, Field, SecretStr, ValidationInfo, field_validator
from pydantic_core import PydanticCustomError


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
    provider_preference: str = "any"
    preferred_provider: str | None = None
    concern: str | None = None
    concern_duration: str | None = None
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

# Options patients can pick. Visit types, times and providers match seed.py.
PATIENT_LANGUAGES = ("English", "French", "Punjabi", "Mandarin", "Arabic", "Spanish", "Tagalog")
VISIT_TYPES = ("Follow-up", "New patient", "Chronic care", "Vaccination", "Lab review", "Prenatal")
PREFERRED_TIMES = ("Morning", "Afternoon", "Anytime")
PROVIDERS = ("Dr. Rivera", "Dr. Okoye", "Dr. Lam", "NP Morgan")
SEX_ON_HEALTH_CARD = ("F", "M", "X")  # stored in Patient.gender
PROVIDER_PREFERENCES = ("only_my_doctor", "any", "new_patient")
CONCERN_DURATIONS = ("<1 week", "1-4 weeks", ">1 month")

_PHONE_RE = re.compile(r"^[0-9 +\-()]{7,20}$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_POSTAL_RE = re.compile(r"^[A-Za-z]\d[A-Za-z][ -]?\d[A-Za-z]\d$")
_VERSION_RE = re.compile(r"^[A-Z]{0,2}$")


def age_on(born: date, today: date) -> int:
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


def mask_health_card(last3: str | None, version: str | None) -> str | None:
    """Shown back to the patient, e.g. "•••••••123 AB". We never hold the full number."""
    if not last3:
        return None
    return f"{'•' * 7}{last3}" + (f" {version}" if version else "")


def _one_of(value: str, options: tuple[str, ...]) -> str:
    if value not in options:
        raise ValueError(f"must be one of: {', '.join(options)}")
    return value


def _phone_ok(v: str) -> str:
    v = v.strip()
    if not _PHONE_RE.match(v):
        raise ValueError("must be 7 to 20 characters: digits, spaces, +, -, ( or )")
    return v


def _blank_to_none(v: str | None) -> str | None:
    if v is None:
        return None
    v = " ".join(v.split())
    return v or None


class _RequestDetails(BaseModel):
    """What the patient wants: shared by registration and later appointment requests.

    Field order matters: validators below read earlier fields from `info.data`.
    """

    visit_type: str
    preferred_time: str
    provider_preference: str = "any"
    preferred_provider: str | None = Field(default=None, validate_default=True)
    concern: str | None = Field(default=None, max_length=500)
    concern_duration: str | None = None

    @field_validator("visit_type")
    @classmethod
    def _visit_type(cls, v: str) -> str:
        return _one_of(v, VISIT_TYPES)

    @field_validator("preferred_time")
    @classmethod
    def _preferred_time(cls, v: str) -> str:
        return _one_of(v, PREFERRED_TIMES)

    @field_validator("provider_preference")
    @classmethod
    def _provider_preference(cls, v: str) -> str:
        return _one_of(v, PROVIDER_PREFERENCES)

    @field_validator("preferred_provider")
    @classmethod
    def _preferred_provider(cls, v: str | None, info: ValidationInfo) -> str | None:
        if info.data.get("provider_preference") != "only_my_doctor":
            return None  # only meaningful for "only my doctor"
        if not v:
            raise ValueError("please choose your family doctor")
        return _one_of(v, PROVIDERS)

    @field_validator("concern")
    @classmethod
    def _concern(cls, v: str | None) -> str | None:
        return v.strip() or None if v is not None else None

    @field_validator("concern_duration")
    @classmethod
    def _concern_duration(cls, v: str | None) -> str | None:
        return _one_of(v, CONCERN_DURATIONS) if v else None


class PatientRegisterIn(_RequestDetails):
    # 1 About you
    first_name: str
    last_name: str
    date_of_birth: date
    sex: str  # as on the health card: F, M or X
    phone: str
    email: str | None = Field(default=None, max_length=120)
    street: str = Field(..., max_length=120)
    city: str = Field(..., max_length=60)
    postal_code: str
    preferred_language: str = "English"
    needs_interpreter: bool = False
    emergency_contact_name: str = Field(..., max_length=80)
    emergency_contact_phone: str
    accessibility_needs: str | None = Field(default=None, max_length=255)
    # 2 Ontario health card. The full number is checked here and never stored or logged:
    # SecretStr keeps it out of reprs and error reports; only the last 3 digits are kept.
    has_ontario_health_card: bool = True
    health_card_number: SecretStr | None = Field(default=None, validate_default=True)
    health_card_version: str | None = Field(default=None, validate_default=True)
    health_card_expiry: date | None = Field(default=None, validate_default=True)
    # 5 Consent
    sms_consent: bool = False
    consent_cancellation: bool = False
    # Optional in the type so a missing/null value gets the friendly message below.
    consent_privacy: bool | None = Field(default=None, validate_default=True)

    @field_validator("first_name", "last_name")
    @classmethod
    def _name(cls, v: str) -> str:
        v = " ".join(v.split())
        if not 1 <= len(v) <= 40:
            raise ValueError("must be 1 to 40 characters")
        return v

    @field_validator("street", "city", "emergency_contact_name")
    @classmethod
    def _required_text(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("is required")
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

    @field_validator("phone", "emergency_contact_phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        return _phone_ok(v)

    @field_validator("email")
    @classmethod
    def _email(cls, v: str | None) -> str | None:
        if v is None or not v.strip():
            return None
        v = v.strip()
        if not _EMAIL_RE.match(v):
            raise ValueError("is not a valid email address")
        return v

    @field_validator("postal_code")
    @classmethod
    def _postal_code(cls, v: str) -> str:
        v = v.strip()
        if not _POSTAL_RE.match(v):
            raise ValueError("must look like A1A 1A1")
        v = v.upper().replace(" ", "").replace("-", "")
        return f"{v[:3]} {v[3:]}"

    @field_validator("preferred_language")
    @classmethod
    def _language(cls, v: str) -> str:
        return _one_of(v, PATIENT_LANGUAGES)

    @field_validator("accessibility_needs")
    @classmethod
    def _accessibility(cls, v: str | None) -> str | None:
        return _blank_to_none(v)

    @field_validator("health_card_number")
    @classmethod
    def _health_card_number(cls, v: SecretStr | None, info: ValidationInfo) -> SecretStr | None:
        if not info.data.get("has_ontario_health_card"):
            return None
        # Spaces and dashes are allowed as printed on the card ("1234-567-890").
        digits = re.sub(r"[ -]", "", v.get_secret_value()) if v else ""
        if not (len(digits) == 10 and digits.isdigit()):
            raise ValueError("must be exactly 10 digits")  # never echo the value
        return SecretStr(digits)

    @field_validator("health_card_version")
    @classmethod
    def _health_card_version(cls, v: str | None, info: ValidationInfo) -> str | None:
        if not info.data.get("has_ontario_health_card"):
            return None
        v = (v or "").strip().upper()
        if not _VERSION_RE.match(v):
            raise ValueError("must be 0 to 2 letters")
        return v or None

    @field_validator("health_card_expiry")
    @classmethod
    def _health_card_expiry(cls, v: date | None, info: ValidationInfo) -> date | None:
        if not info.data.get("has_ontario_health_card"):
            return None
        if v is None:
            raise ValueError("is required")
        if v < date.today():
            raise ValueError("this health card has expired")
        return v

    @field_validator("consent_privacy")
    @classmethod
    def _consent_privacy(cls, v: bool | None) -> bool:
        if v is not True:
            raise PydanticCustomError("consent_required", "Please accept the privacy notice")
        return v

    def health_card_last3(self) -> str | None:
        if self.health_card_number is None:
            return None
        return self.health_card_number.get_secret_value()[-3:]


class PatientRegisterOut(BaseModel):
    patient_id: int
    full_name: str
    waitlist_entry_id: int
    health_card_masked: str | None = None


class PatientSignInIn(BaseModel):
    patient_id: int = Field(..., ge=1)
    date_of_birth: date


class PatientOut(BaseModel):
    """Profile a patient can see about themselves. No health flags or risk."""

    id: int
    full_name: str
    first_name: str | None = None
    last_name: str | None = None
    date_of_birth: date | None = None
    age: int
    phone: str | None = None
    email: str | None = None
    street: str | None = None
    city: str | None = None
    postal_code: str | None = None
    preferred_language: str
    needs_interpreter: bool
    sms_consent: bool
    accessibility_needs: str | None = None
    family_doctor: str | None = None
    health_card_masked: str | None = None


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


class AppointmentRequestIn(_RequestDetails):
    note: str | None = Field(default=None, max_length=255)
