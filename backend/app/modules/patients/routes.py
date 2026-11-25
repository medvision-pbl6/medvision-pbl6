from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError

from app.core.errors import DomainError
from app.modules.audit.service import record
from app.modules.auth.dependencies import Actor, Db, require
from app.modules.auth.models import User
from app.modules.auth.repository import grants
from app.modules.patients.models import MedicalHistory, Medication, Patient
from app.modules.patients.schemas import (
    HistoryInput,
    MedicationInput,
    PatientInput,
    PatientLookupInput,
    PatientUpdate,
)
from app.repositories.common import get_row, serialize

router = APIRouter(prefix="/patients", tags=["patients"])
Reader = Annotated[Actor, Depends(require("patients.read"))]
Writer = Annotated[Actor, Depends(require("patients.write"))]

CLINICAL_PATIENT_PERMS = {"consultations.write", "clinical.read", "orders.read", "admissions.read"}
ClinicalWriter = Annotated[Actor, Depends(require("consultations.write"))]


def mask_citizen_id(value: str | None) -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        return ""
    visible = min(4, len(cleaned))
    return "*" * (len(cleaned) - visible) + cleaned[-visible:]


def _normalize_optional_id(value: str | None, *, upper: bool = False) -> str | None:
    cleaned = (value or "").strip()
    if not cleaned:
        return None
    return cleaned.upper() if upper else cleaned


def _raise_for_patient_unique_violation(exc: IntegrityError) -> None:
    detail = str(exc.orig or exc).lower()
    if "uq_patients_active_citizen_id" in detail:
        raise DomainError("DUPLICATE_CITIZEN_ID", "A patient with this citizen identifier already exists", 409) from None
    if "uq_patients_active_insurance_number" in detail:
        raise DomainError("DUPLICATE_INSURANCE_NUMBER", "A patient with this insurance number already exists", 409) from None


def patient_list_projection(patient: Patient) -> dict[str, Any]:
    data = serialize(patient)
    data.pop("citizen_id", None)
    data.pop("insurance_number", None)
    data["citizen_id_masked"] = mask_citizen_id(patient.citizen_id)
    data["insurance_number_masked"] = mask_citizen_id(patient.insurance_number)
    return data


async def _query_patients(db: Db, q: str, page: int, page_size: int) -> dict[str, Any]:
    stmt = select(Patient)
    count_stmt = select(func.count()).select_from(Patient)
    term = q.strip()
    if term:
        where = or_(
            Patient.full_name.ilike(f"%{term}%"),
            Patient.code.ilike(f"%{term}%"),
            Patient.phone.ilike(f"%{term}%"),
            Patient.citizen_id.ilike(f"%{term}%"),
            Patient.insurance_number.ilike(f"%{term}%"),
        )
        stmt = stmt.where(where)
        count_stmt = count_stmt.where(where)
    total = await db.scalar(count_stmt)
    rows = await db.scalars(
        stmt.order_by(Patient.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    )
    return {"items": [patient_list_projection(r) for r in rows], "total": total, "page": page, "page_size": page_size}


@router.get("")
async def patients(db: Db, actor: Reader, q: str = Query("", max_length=100),
                   page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)) -> dict[str, Any]:
    return await _query_patients(db, q, page, page_size)


@router.post("/lookup")
async def lookup_patients(payload: PatientLookupInput, db: Db, actor: Reader) -> dict[str, Any]:
    """Search patients using a POST body so CCCD/BHYT are never sent in URL query strings."""
    return await _query_patients(db, payload.q, payload.page, payload.page_size)


@router.post("", status_code=201)
async def create_patient(payload: PatientInput, request: Request, db: Db, actor: Writer) -> dict[str, Any]:
    normalized_citizen_id = _normalize_optional_id(payload.citizen_id)
    if normalized_citizen_id:
        existing_citizen = await db.scalar(select(Patient).where(
            Patient.citizen_id == normalized_citizen_id, Patient.is_active))
        if existing_citizen is not None:
            raise DomainError("DUPLICATE_CITIZEN_ID", "A patient with this citizen identifier already exists", 409)
    normalized_insurance = _normalize_optional_id(payload.insurance_number, upper=True)
    if normalized_insurance:
        existing_insurance = await db.scalar(select(Patient).where(
            func.upper(Patient.insurance_number) == normalized_insurance, Patient.is_active))
        if existing_insurance is not None:
            raise DomainError("DUPLICATE_INSURANCE_NUMBER", "A patient with this insurance number already exists", 409)
    if payload.user_id:
        user = await get_row(db, User, payload.user_id)
        roles, _ = await grants(db, user.id)
        if "PATIENT" not in roles or not user.is_active:
            raise DomainError("INVALID_PORTAL_USER", "Portal user must be an active patient", 422)
    data = payload.model_dump()
    data["citizen_id"] = normalized_citizen_id
    data["insurance_number"] = normalized_insurance
    patient = Patient(code="P-" + uuid4().hex[:12].upper(), **data)
    db.add(patient)
    try:
        await db.flush()
        record(db, actor.id, "patient.create", "patient", patient.id, request=request)
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        _raise_for_patient_unique_violation(exc)
        raise
    return serialize(patient)


@router.get("/{patient_id}")
async def patient_detail(patient_id: UUID, request: Request, db: Db, actor: Reader) -> dict[str, Any]:
    if not (CLINICAL_PATIENT_PERMS & actor.permissions) and "patients.write" not in actor.permissions:
        raise DomainError("FORBIDDEN", "Guidance staff must use the masked reception summary endpoint", 403)
    patient = await get_row(db, Patient, patient_id)
    if "consultations.write" not in actor.permissions:
        result = {**patient_list_projection(patient), "medical_history": [], "medications": []}
        record(db, actor.id, "patient.view", "patient", patient.id, request=request)
        await db.commit()
        return result
    result = serialize(patient)
    result["medical_history"] = [serialize(r) for r in await db.scalars(select(MedicalHistory).where(
        MedicalHistory.patient_id == patient_id, MedicalHistory.is_active))]
    result["medications"] = [serialize(r) for r in await db.scalars(select(Medication).where(
        Medication.patient_id == patient_id, Medication.is_active))]
    record(db, actor.id, "patient.view", "patient", patient.id, request=request)
    await db.commit()
    return result


@router.patch("/{patient_id}")
async def update_patient(patient_id: UUID, payload: PatientUpdate, request: Request, db: Db, actor: Writer) -> dict[str, Any]:
    patient = await get_row(db, Patient, patient_id, lock=True)
    updates = payload.model_dump(exclude_unset=True)
    if "full_name" in updates and updates["full_name"] is None:
        raise DomainError("VALIDATION_ERROR", "Full name cannot be null", 422)
    for str_field in ("phone", "address", "emergency_contact_name", "emergency_contact_phone"):
        if str_field in updates and updates[str_field] is None:
            updates[str_field] = ""
    if "is_active" in updates and updates["is_active"] is None:
        updates.pop("is_active")

    if "citizen_id" in updates:
        updates["citizen_id"] = _normalize_optional_id(updates["citizen_id"])
    if "insurance_number" in updates:
        updates["insurance_number"] = _normalize_optional_id(updates["insurance_number"], upper=True)

    target_active = updates.get("is_active", patient.is_active)
    effective_citizen_id = updates.get("citizen_id", patient.citizen_id)
    effective_insurance = updates.get("insurance_number", patient.insurance_number)

    if effective_citizen_id and target_active:
        existing_citizen = await db.scalar(select(Patient).where(
            Patient.citizen_id == effective_citizen_id, Patient.is_active, Patient.id != patient.id))
        if existing_citizen is not None:
            raise DomainError("DUPLICATE_CITIZEN_ID", "A patient with this citizen identifier already exists", 409)
    if effective_insurance and target_active:
        existing_insurance = await db.scalar(select(Patient).where(
            func.upper(Patient.insurance_number) == effective_insurance, Patient.is_active, Patient.id != patient.id))
        if existing_insurance is not None:
            raise DomainError("DUPLICATE_INSURANCE_NUMBER", "A patient with this insurance number already exists", 409)

    for key, value in updates.items():
        setattr(patient, key, value)
    record(db, actor.id, "patient.update", "patient", patient.id, request=request)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        _raise_for_patient_unique_violation(exc)
        raise
    return serialize(patient)


@router.post("/{patient_id}/history", status_code=201)
async def add_history(patient_id: UUID, payload: HistoryInput, request: Request, db: Db, actor: ClinicalWriter) -> dict[str, Any]:
    await get_row(db, Patient, patient_id)
    row = MedicalHistory(patient_id=patient_id, description=payload.description)
    db.add(row)
    await db.flush()
    record(db, actor.id, "patient.history", "patient", patient_id, request=request)
    await db.commit()
    return serialize(row)


@router.post("/{patient_id}/medications", status_code=201)
async def add_medication(patient_id: UUID, payload: MedicationInput, request: Request, db: Db, actor: ClinicalWriter) -> dict[str, Any]:
    await get_row(db, Patient, patient_id)
    row = Medication(patient_id=patient_id, **payload.model_dump())
    db.add(row)
    await db.flush()
    record(db, actor.id, "patient.medication", "patient", patient_id, request=request)
    await db.commit()
    return serialize(row)

class PortalLinkInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=3, max_length=254)


@router.post("/{patient_id}/portal-account")
async def link_portal(patient_id: UUID, payload: PortalLinkInput, request: Request,
                      db: Db, actor: Writer) -> dict[str, Any]:
    patient = await get_row(db, Patient, patient_id, lock=True)
    if patient.user_id is not None:
        raise DomainError("ALREADY_LINKED", "Patient already has a portal account")
    user = await db.scalar(select(User).where(User.email == payload.email.strip().lower()).with_for_update())
    if user is None or not user.is_active or "PATIENT" not in (await grants(db, user.id))[0]:
        raise DomainError("INVALID_PORTAL_USER", "An active PATIENT account with this email is required", 422)
    patient.user_id = user.id
    record(db, actor.id, "patient.portal.link", "patient", patient.id, request=request)
    await db.commit()
    return serialize(patient)
