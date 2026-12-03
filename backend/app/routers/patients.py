"""Patient self-service: register, see own appointments, request a visit.

Requests go onto the waitlist; staff still choose the time and book it.
Patients never see risk scores, risk bands or reasons.

Demo only: patients sign in with patient ID + date of birth, with no password or
session. The other endpoints still take a patient ID alone, and IDs are sequential,
so the data must stay synthetic until real authentication exists.
"""

from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Appointment, Patient, WaitlistEntry
from ..schemas import (
    AppointmentRequestIn,
    PatientAppointmentList,
    PatientAppointmentOut,
    PatientOut,
    PatientRegisterIn,
    PatientRegisterOut,
    PatientSignInIn,
    WaitlistOut,
    age_on,
    mask_health_card,
)
from .waitlist import to_out as waitlist_to_out

router = APIRouter(prefix="/patients", tags=["patients"])

ONLINE_NOTE = "Requested online by patient"


def _get_patient(db: Session, patient_id: int) -> Patient:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")
    return patient


@router.post("", response_model=PatientRegisterOut, status_code=201)
def register_patient(body: PatientRegisterIn, db: Session = Depends(get_db)):
    # The full health card number is only in `body`; we keep the last 3 digits and drop the rest.
    patient = Patient(
        display_name=f"{body.first_name} {body.last_name}",
        first_name=body.first_name,
        last_name=body.last_name,
        date_of_birth=body.date_of_birth,
        age=age_on(body.date_of_birth, date.today()),
        gender=body.sex,
        phone=body.phone,
        email=body.email,
        street=body.street,
        city=body.city,
        postal_code=body.postal_code,
        preferred_language=body.preferred_language,
        needs_interpreter=body.needs_interpreter,
        emergency_contact_name=body.emergency_contact_name,
        emergency_contact_phone=body.emergency_contact_phone,
        accessibility_needs=body.accessibility_needs,
        has_ontario_health_card=body.has_ontario_health_card,
        health_card_last3=body.health_card_last3(),
        health_card_version=body.health_card_version,
        health_card_expiry=body.health_card_expiry,
        family_doctor=body.preferred_provider,  # set only for "only my family doctor"
        sms_consent=body.sms_consent,
        consent_cancellation=body.consent_cancellation,
        consent_privacy=body.consent_privacy,
    )
    db.add(patient)
    db.flush()
    entry = _new_request(patient, body, ONLINE_NOTE)
    db.add(entry)
    db.commit()
    return PatientRegisterOut(
        patient_id=patient.id,
        full_name=patient.display_name,
        waitlist_entry_id=entry.id,
        health_card_masked=mask_health_card(patient.health_card_last3, patient.health_card_version),
    )


def _new_request(patient: Patient, body, notes: str) -> WaitlistEntry:
    return WaitlistEntry(
        patient_id=patient.id,
        visit_type=body.visit_type,
        preferred_time=body.preferred_time,
        provider_preference=body.provider_preference,
        preferred_provider=body.preferred_provider,
        concern=body.concern,
        concern_duration=body.concern_duration,
        status="waiting",
        notes=notes,
    )


def _profile(p: Patient) -> PatientOut:
    return PatientOut(
        id=p.id,
        full_name=p.display_name,
        first_name=p.first_name,
        last_name=p.last_name,
        date_of_birth=p.date_of_birth,
        age=p.age,
        phone=p.phone,
        email=p.email,
        street=p.street,
        city=p.city,
        postal_code=p.postal_code,
        preferred_language=p.preferred_language,
        needs_interpreter=bool(p.needs_interpreter),
        sms_consent=bool(p.sms_consent),
        accessibility_needs=p.accessibility_needs,
        family_doctor=p.family_doctor,
        health_card_masked=mask_health_card(p.health_card_last3, p.health_card_version),
    )


@router.post("/sign-in", response_model=PatientOut)
def sign_in(body: PatientSignInIn, db: Session = Depends(get_db)):
    patient = db.get(Patient, body.patient_id)
    # One message for a wrong ID or a wrong date, so it doesn't reveal which ID exists.
    if patient is None or patient.date_of_birth != body.date_of_birth:
        raise HTTPException(status_code=404, detail="No patient found with those details")
    return _profile(patient)


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(patient_id: int, db: Session = Depends(get_db)):
    return _profile(_get_patient(db, patient_id))


@router.get("/{patient_id}/appointments", response_model=PatientAppointmentList)
def list_patient_appointments(patient_id: int, db: Session = Depends(get_db)):
    _get_patient(db, patient_id)
    stmt = (
        select(Appointment)
        .where(Appointment.patient_id == patient_id, Appointment.appointment_at >= datetime.now())
        .order_by(Appointment.appointment_at)
    )
    items = [
        PatientAppointmentOut(
            id=a.id,
            appointment_at=a.appointment_at,
            visit_type=a.visit_type,
            provider=a.provider,
            status=a.status,
        )
        for a in db.scalars(stmt)
    ]
    return PatientAppointmentList(patient_id=patient_id, count=len(items), appointments=items)


@router.post("/{patient_id}/appointment-requests", response_model=WaitlistOut, status_code=201)
def request_appointment(patient_id: int, body: AppointmentRequestIn, db: Session = Depends(get_db)):
    patient = _get_patient(db, patient_id)
    existing = db.scalar(
        select(WaitlistEntry.id).where(
            WaitlistEntry.patient_id == patient_id,
            WaitlistEntry.visit_type == body.visit_type,
            WaitlistEntry.status == "waiting",
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=409,
            detail=(
                f"You already have a {body.visit_type} request waiting. "
                "The clinic will contact you about it."
            ),
        )

    note = body.note.strip() if body.note else ""
    entry = _new_request(patient, body, f"{ONLINE_NOTE}: {note}"[:255] if note else ONLINE_NOTE)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return waitlist_to_out(entry)
