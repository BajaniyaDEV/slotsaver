"""Database tables.

Check-in 1: patients, appointments, predictions.
Jatin's slice: waitlist, reminders, action_log, policy_chunks.
agent_runs stays for Pratik when the agent lands.
"""

from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    display_name: Mapped[str] = mapped_column(String(100))  # "first last"; synthetic, never a real person
    first_name: Mapped[str | None] = mapped_column(String(40), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(40), nullable=True)
    age: Mapped[int] = mapped_column(Integer)
    # "F" or "M" (as in the Kaggle data); "U" when a patient registers online without saying
    gender: Mapped[str] = mapped_column(String(1))
    preferred_language: Mapped[str] = mapped_column(String(30), default="English")
    sms_consent: Mapped[bool] = mapped_column(Boolean, default=True)
    scholarship: Mapped[bool] = mapped_column(Boolean, default=False)  # welfare enrolment
    hypertension: Mapped[bool] = mapped_column(Boolean, default=False)
    diabetes: Mapped[bool] = mapped_column(Boolean, default=False)
    # Contact and access details (patient self-registration). All synthetic in the demo.
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    email: Mapped[str | None] = mapped_column(String(120), nullable=True)
    needs_interpreter: Mapped[bool] = mapped_column(Boolean, default=False)
    accessibility_needs: Mapped[str | None] = mapped_column(String(255), nullable=True)
    street: Mapped[str | None] = mapped_column(String(120), nullable=True)
    city: Mapped[str | None] = mapped_column(String(60), nullable=True)
    postal_code: Mapped[str | None] = mapped_column(String(7), nullable=True)  # "A1A 1A1"
    emergency_contact_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    emergency_contact_phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    # Ontario health card. Only the last 3 digits are kept, never the full number.
    has_ontario_health_card: Mapped[bool] = mapped_column(Boolean, default=True)
    health_card_last3: Mapped[str | None] = mapped_column(String(3), nullable=True)
    health_card_version: Mapped[str | None] = mapped_column(String(2), nullable=True)
    health_card_expiry: Mapped[date | None] = mapped_column(Date, nullable=True)
    family_doctor: Mapped[str | None] = mapped_column(String(100), nullable=True)
    consent_cancellation: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_privacy: Mapped[bool] = mapped_column(Boolean, default=False)

    appointments: Mapped[list["Appointment"]] = relationship(back_populates="patient")
    waitlist_entries: Mapped[list["WaitlistEntry"]] = relationship(back_populates="patient")


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    booked_at: Mapped[datetime] = mapped_column(DateTime)
    appointment_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    visit_type: Mapped[str] = mapped_column(String(50))
    provider: Mapped[str] = mapped_column(String(100))
    # booked, confirmed, cancelled, attended, no_show
    status: Mapped[str] = mapped_column(String(20), default="booked")

    patient: Mapped[Patient] = relationship(back_populates="appointments")
    predictions: Mapped[list["Prediction"]] = relationship(
        back_populates="appointment", order_by="Prediction.created_at.desc()"
    )
    reminders: Mapped[list["Reminder"]] = relationship(back_populates="appointment")


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    appointment_id: Mapped[int] = mapped_column(ForeignKey("appointments.id"), index=True)
    risk_score: Mapped[float] = mapped_column(Float)  # probability of no-show, 0 to 1
    risk_band: Mapped[str] = mapped_column(String(10))  # low, medium, high
    top_reasons: Mapped[list] = mapped_column(JSON, default=list)
    model_version: Mapped[str] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    appointment: Mapped[Appointment] = relationship(back_populates="predictions")


class WaitlistEntry(Base):
    __tablename__ = "waitlist_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    visit_type: Mapped[str] = mapped_column(String(50))
    # Morning / Afternoon / Anytime
    preferred_time: Mapped[str] = mapped_column(String(20), default="Anytime")
    # waiting, offered, approved, declined, expired, booked
    status: Mapped[str] = mapped_column(String(20), default="waiting", index=True)
    notes: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # only_my_doctor, any, new_patient
    provider_preference: Mapped[str] = mapped_column(String(20), default="any")
    preferred_provider: Mapped[str | None] = mapped_column(String(100), nullable=True)
    concern: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # <1 week, 1-4 weeks, >1 month
    concern_duration: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    patient: Mapped[Patient] = relationship(back_populates="waitlist_entries")


class Reminder(Base):
    """Storage for reminder drafts. LLM wording is Pratik's; we only hold the record."""

    __tablename__ = "reminders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    appointment_id: Mapped[int] = mapped_column(ForeignKey("appointments.id"), index=True)
    channel: Mapped[str] = mapped_column(String(20), default="sms")  # sms or call_script
    language: Mapped[str] = mapped_column(String(30), default="English")
    body: Mapped[str] = mapped_column(Text, default="")
    # draft, approved, sent, rejected
    status: Mapped[str] = mapped_column(String(20), default="draft", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)

    appointment: Mapped[Appointment] = relationship(back_populates="reminders")


class ActionLog(Base):
    """Staff approve / reject steps. Nothing leaves the clinic without a row here."""

    __tablename__ = "action_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    action_type: Mapped[str] = mapped_column(String(40), index=True)  # e.g. approve_waitlist, send_reminder
    target_type: Mapped[str] = mapped_column(String(40))  # waitlist_entry, reminder, appointment
    target_id: Mapped[int] = mapped_column(Integer)
    decision: Mapped[str] = mapped_column(String(20))  # approved, rejected
    actor: Mapped[str] = mapped_column(String(80), default="front_desk")
    note: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class PolicyChunk(Base):
    """Clinic policy text for RAG. Vectors sit in FAISS; this table holds the text."""

    __tablename__ = "policy_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_file: Mapped[str] = mapped_column(String(120), index=True)
    title: Mapped[str] = mapped_column(String(200))
    chunk_index: Mapped[int] = mapped_column(Integer, default=0)
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
