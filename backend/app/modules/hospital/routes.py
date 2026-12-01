import re
import secrets
import unicodedata
from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated, Any
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import case, func, or_, select, update
from sqlalchemy.exc import IntegrityError

from app.core.errors import DomainError
from app.core.rate_limit import client_ip, enforce_rate_limit
from app.db.base import utcnow
from app.modules.audit.service import record
from app.modules.auth.dependencies import Actor, CurrentActor, Db, require
from app.modules.auth.models import (
    AuthSession,
    PasswordRecoveryRequest,
    Role,
    User,
    UserRole,
)
from app.modules.auth.security import hash_password
from app.modules.hospital.insurance import insurance_adapter
from app.modules.hospital.models import (
    Admission,
    Bed,
    CareInstruction,
    ClinicalSystemCatalog,
    Department,
    Diagnosis,
    DiagnosticOrder,
    DiagnosticOrderItem,
    DiagnosticResult,
    Encounter,
    EncounterEvent,
    Floor,
    InsurancePolicy,
    Invoice,
    Notification,
    Prescription,
    PrescriptionItem,
    QueueTicket,
    Room,
    ServiceCatalog,
    StaffAssignment,
)
from app.modules.hospital.schemas import (
    BedInput,
    ClinicalSystemInput,
    ConsultationInput,
    DepartmentInput,
    EncounterInput,
    FloorInput,
    InsuranceInput,
    IntakeInput,
    PasswordRecoveryCompletionInput,
    PatientRegistrationInput,
    QueueTransferInput,
    ReceptionCheckInInput,
    RoomInput,
    ServiceInput,
    StaffAssignmentInput,
)
from app.modules.hospital.state_machine import transition_encounter, transition_ticket
from app.modules.laboratory.models import ClinicalDocument
from app.modules.patients.models import MedicalHistory, Medication, Patient
from app.modules.reports.models import Report, ReportVersion
from app.modules.studies.models import Study
from app.repositories.common import get_row, serialize

router = APIRouter(tags=["hospital-workflow"])
EncounterReader = Annotated[Actor, Depends(require("encounters.read"))]
EncounterWriter = Annotated[Actor, Depends(require("encounters.write"))]
QueueReader = Annotated[Actor, Depends(require("queues.read"))]
QueueWriter = Annotated[Actor, Depends(require("queues.write"))]
CatalogAdmin = Annotated[Actor, Depends(require("hospital.admin"))]


def mask_citizen_id(value: str | None) -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        return ""
    visible = min(4, len(cleaned))
    return "*" * (len(cleaned) - visible) + cleaned[-visible:]


def mask_identifier(value: str | None) -> str:
    """Return only the last four characters of an identifier for staff lookup UI."""
    return mask_citizen_id(value)


def ensure_room_service_permission(actor: Actor, room: Room) -> None:
    required_perm = {
        "CONSULTATION": "consultations.write",
        "LAB": "results.write",
        "IMAGING": "results.write",
        "BILLING": "billing.write",
        "PHARMACY": "pharmacy.write",
        "WARD": "admissions.write",
        "INPATIENT": "admissions.write",
    }.get(room.room_type)
    if required_perm is None or required_perm not in actor.permissions:
        raise DomainError("SERVICE_ROLE_REQUIRED", "Your role cannot operate this room queue", 403)
    required_role = {"LAB": "LAB_STAFF", "IMAGING": "IMAGING_STAFF"}.get(room.room_type)
    if required_role and required_role not in actor.roles:
        raise DomainError("SERVICE_ROLE_REQUIRED", "Your role cannot operate this diagnostic room queue", 403)


def _masked_patient_projection(patient: Patient) -> dict[str, Any]:
    data = serialize(patient)
    data.pop("citizen_id", None)
    data.pop("insurance_number", None)
    data["citizen_id_masked"] = mask_citizen_id(patient.citizen_id)
    data["insurance_number_masked"] = mask_identifier(patient.insurance_number)
    return data


def ensure_ticket_service_permission(actor: Actor, ticket: QueueTicket) -> None:
    required = {
        "CONSULTATION": "consultations.write",
        "RECONSULTATION": "consultations.write",
        "LAB": "results.write",
        "IMAGING": "results.write",
        "FUNCTIONAL_TEST": "results.write",
        "BILLING": "billing.write",
        "PHARMACY": "pharmacy.write",
    }.get(ticket.queue_kind)
    if required is None or required not in actor.permissions:
        raise DomainError("SERVICE_ROLE_REQUIRED", "Your role cannot serve this queue", 403)
    required_role = {"LAB": "LAB_STAFF", "IMAGING": "IMAGING_STAFF"}.get(ticket.queue_kind)
    if required_role and required_role not in actor.roles:
        raise DomainError("SERVICE_ROLE_REQUIRED", "Your role cannot serve this diagnostic queue", 403)


def ensure_queue_coordination_permission(actor: Actor, ticket: QueueTicket) -> None:
    if "encounters.write" in actor.permissions:
        return
    ensure_ticket_service_permission(actor, ticket)


VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")


def username_base(full_name: str) -> str:
    normalized = unicodedata.normalize("NFKD", full_name.replace("đ", "d").replace("Đ", "D"))
    ascii_name = "".join(char for char in normalized if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]", "", ascii_name.lower())[:50] or "benhnhan"


async def unique_patient_username(db: Db, full_name: str) -> str:
    base = username_base(full_name)
    for _ in range(50):
        candidate = f"{base}.{secrets.randbelow(10000):04d}"
        if not await db.scalar(select(User.id).where(func.lower(User.username) == candidate.lower())):
            return candidate
    raise DomainError("USERNAME_GENERATION_FAILED", "Could not create a unique patient username", 503)


async def default_patient_credentials(
    db: Db, full_name: str, citizen_id: str | None, phone: str
) -> tuple[str, str]:
    """Default patient username to citizen_id (CCCD) and password to phone number when provided."""
    if citizen_id:
        taken = await db.scalar(select(User.id).where(func.lower(User.username) == citizen_id.lower()))
        username = citizen_id if taken is None else await unique_patient_username(db, full_name)
    else:
        username = await unique_patient_username(db, full_name)
    cleaned_phone = phone.strip()
    initial_password = cleaned_phone if cleaned_phone else (secrets.token_urlsafe(12) + "aA1!")
    return username, initial_password


async def fallback_patient_email(db: Db, username: str) -> str:
    local = re.sub(r"[^a-z0-9._-]", "", username.lower())[:50] or "patient"
    candidate = f"{local}@patients.medvision.invalid"
    if not await db.scalar(select(User.id).where(User.email == candidate)):
        return candidate
    return f"{local}.{secrets.randbelow(10000):04d}@patients.medvision.invalid"

async def accessible_encounter(db: Db, encounter_id: UUID, actor: Actor, *, lock: bool = False) -> Encounter:
    statement = select(Encounter).where(Encounter.id == encounter_id)
    if lock:
        statement = statement.with_for_update()
    encounter = await db.scalar(statement)
    if encounter is None:
        raise DomainError("NOT_FOUND", "Encounter not found", 404)
    if "encounters.read" not in actor.permissions:
        patient = await db.get(Patient, encounter.patient_id)
        if patient is None or patient.user_id != actor.id:
            raise DomainError("NOT_FOUND", "Encounter not found", 404)
    return encounter


def ensure_assigned_doctor(encounter: Encounter, actor: Actor) -> None:
    if (
        encounter.primary_doctor_id is not None
        and encounter.primary_doctor_id != actor.id
    ):
        raise DomainError(
            "ENCOUNTER_DOCTOR_MISMATCH",
            "Another doctor is actively handling this consultation",
            403,
        )


async def ensure_room_access(db: Db, actor: Actor, room_id: UUID) -> None:
    assignments = int(await db.scalar(select(func.count()).select_from(StaffAssignment).where(
        StaffAssignment.user_id == actor.id, StaffAssignment.is_active)) or 0)
    if assignments and not await db.scalar(select(StaffAssignment.id).where(
            StaffAssignment.user_id == actor.id, StaffAssignment.room_id == room_id,
            StaffAssignment.is_active)):
        raise DomainError("ROOM_NOT_ASSIGNED", "You are not assigned to this room", 403)

async def room_ticket(db: Db, encounter: Encounter, room: Room, actor_id: UUID,
                      *, kind: str = "CONSULTATION", order_item_id: UUID | None = None) -> QueueTicket:
    await db.scalar(select(Room).where(Room.id == room.id).with_for_update())
    sequence = int(await db.scalar(select(func.coalesce(func.max(QueueTicket.sequence_number), 0))
                                   .where(QueueTicket.room_id == room.id)) or 0) + 1
    ticket = QueueTicket(encounter_id=encounter.id, room_id=room.id,
                         diagnostic_order_item_id=order_item_id,
                         ticket_number=f"{room.code}-{sequence:03d}", sequence_number=sequence,
                         queue_kind=kind, priority=encounter.priority, status="WAITING")
    db.add(ticket)
    await db.flush()
    record(db, actor_id, "queue.create", "queue_ticket", ticket.id)
    return ticket


@router.get("/hospital/departments")
async def departments(db: Db, actor: CurrentActor) -> list[dict[str, Any]]:
    from collections import defaultdict

    dept_rows = list(await db.scalars(select(Department).where(Department.is_active).order_by(Department.name_vi)))
    room_rows = list(await db.scalars(select(Room).where(Room.is_active).order_by(Room.code)))
    rooms_by_dept: dict[UUID, list[dict[str, Any]]] = defaultdict(list)
    for room in room_rows:
        rooms_by_dept[room.department_id].append(serialize(room))
    return [{**serialize(row), "rooms": rooms_by_dept.get(row.id, [])} for row in dept_rows]


@router.get("/hospital/floors")
async def floors(db: Db, actor: CurrentActor) -> list[dict[str, Any]]:
    return [serialize(row) for row in await db.scalars(select(Floor).where(Floor.is_active).order_by(Floor.sort_order))]


@router.get("/hospital/services")
async def services(db: Db, actor: CurrentActor, category: str | None = None) -> list[dict[str, Any]]:
    statement = select(ServiceCatalog).where(ServiceCatalog.is_active)
    if category:
        statement = statement.where(ServiceCatalog.category == category)
    return [serialize(row) for row in await db.scalars(statement.order_by(ServiceCatalog.category, ServiceCatalog.name_vi))]


@router.get("/hospital/clinical-systems")
async def clinical_systems(db: Db, actor: CurrentActor) -> list[dict[str, Any]]:
    rows = await db.scalars(select(ClinicalSystemCatalog).where(
        ClinicalSystemCatalog.is_active).order_by(ClinicalSystemCatalog.code))
    return [serialize(row) for row in rows]


@router.post("/admin/clinical-systems", status_code=201)
async def create_clinical_system(payload: ClinicalSystemInput, request: Request,
                                 db: Db, actor: CatalogAdmin) -> dict[str, Any]:
    row = ClinicalSystemCatalog(**payload.model_dump())
    db.add(row)
    await db.flush()
    record(db, actor.id, "clinical_system.create", "clinical_system", row.id, request=request)
    await db.commit()
    return serialize(row)


@router.get("/admin/staff-assignments")
async def staff_assignments(db: Db, actor: CatalogAdmin) -> list[dict[str, Any]]:
    rows = (await db.execute(select(StaffAssignment, User.display_name, Department.name_vi, Room.name)
        .join(User, User.id == StaffAssignment.user_id)
        .join(Department, Department.id == StaffAssignment.department_id)
        .outerjoin(Room, Room.id == StaffAssignment.room_id)
        .where(StaffAssignment.is_active)
        .order_by(Department.name_vi, User.display_name))).all()
    return [{**serialize(row), "user_name": user_name, "department_name": department_name,
             "room_name": room_name} for row, user_name, department_name, room_name in rows]


@router.post("/admin/staff-assignments", status_code=201)
async def create_staff_assignment(payload: StaffAssignmentInput, request: Request,
                                  db: Db, actor: CatalogAdmin) -> dict[str, Any]:
    await get_row(db, User, payload.user_id)
    await get_row(db, Department, payload.department_id)
    if payload.room_id:
        room = await get_row(db, Room, payload.room_id)
        if room.department_id != payload.department_id:
            raise DomainError("ROOM_DEPARTMENT_MISMATCH", "Room is outside the selected department", 422)
    row = StaffAssignment(**payload.model_dump())
    db.add(row)
    await db.flush()
    record(db, actor.id, "staff_assignment.create", "staff_assignment", row.id, request=request)
    await db.commit()
    return serialize(row)

@router.post("/admin/departments", status_code=201)
async def create_department(payload: DepartmentInput, request: Request, db: Db, actor: CatalogAdmin) -> dict[str, Any]:
    row = Department(**payload.model_dump())
    db.add(row); await db.flush()
    record(db, actor.id, "department.create", "department", row.id, request=request)
    await db.commit()
    return serialize(row)


@router.post("/admin/floors", status_code=201)
async def create_floor(payload: FloorInput, request: Request, db: Db, actor: CatalogAdmin) -> dict[str, Any]:
    row = Floor(**payload.model_dump())
    db.add(row); await db.flush()
    record(db, actor.id, "floor.create", "floor", row.id, request=request)
    await db.commit()
    return serialize(row)


@router.post("/admin/rooms", status_code=201)
async def create_room(payload: RoomInput, request: Request, db: Db, actor: CatalogAdmin) -> dict[str, Any]:
    await get_row(db, Department, payload.department_id)
    await get_row(db, Floor, payload.floor_id)
    row = Room(**payload.model_dump())
    db.add(row); await db.flush()
    record(db, actor.id, "room.create", "room", row.id, request=request)
    await db.commit()
    return serialize(row)


@router.post("/admin/services", status_code=201)
async def create_service(payload: ServiceInput, request: Request, db: Db, actor: CatalogAdmin) -> dict[str, Any]:
    data = payload.model_dump()
    if data.get("default_room_id"):
        room = await get_row(db, Room, data["default_room_id"])
        if data.get("default_department_id") is None:
            data["default_department_id"] = room.department_id
        elif room.department_id != data["default_department_id"]:
            raise DomainError("ROOM_DEPARTMENT_MISMATCH", "Default room is outside the selected default department", 422)
    elif data.get("default_department_id"):
        await get_row(db, Department, data["default_department_id"])
    row = ServiceCatalog(**data)
    db.add(row); await db.flush()
    record(db, actor.id, "service.create", "service", row.id, request=request)
    await db.commit()
    return serialize(row)


@router.post("/reception/patients", status_code=201)
async def register_patient(payload: PatientRegistrationInput, request: Request,
                           db: Db, actor: EncounterWriter) -> dict[str, Any]:
    normalized_citizen_id = payload.citizen_id.strip() or None
    if normalized_citizen_id:
        existing_citizen = await db.scalar(select(Patient).where(
            Patient.citizen_id == normalized_citizen_id, Patient.is_active))
        if existing_citizen is not None:
            raise DomainError("DUPLICATE_CITIZEN_ID", "A patient with this citizen identifier already exists", 409)
    normalized_insurance = payload.insurance_number.strip().upper() or None
    if normalized_insurance:
        existing_insurance = await db.scalar(select(Patient).where(
            func.upper(Patient.insurance_number) == normalized_insurance, Patient.is_active))
        if existing_insurance is not None:
            raise DomainError("DUPLICATE_INSURANCE_NUMBER", "A patient with this insurance number already exists", 409)
    username, temporary_password = await default_patient_credentials(
        db, payload.full_name, normalized_citizen_id, payload.phone
    )
    supplied_email = payload.portal_email.strip().lower() if payload.portal_email else None
    if supplied_email and ("@" not in supplied_email or await db.scalar(select(User).where(User.email == supplied_email))):
        raise DomainError("INVALID_PORTAL_EMAIL", "Portal email is invalid or already registered", 422)
    email = supplied_email or await fallback_patient_email(db, username)
    patient_data = payload.model_dump(exclude={"portal_email", "insurance_valid_from", "insurance_valid_to", "insurance_notes"})
    patient_data["citizen_id"] = normalized_citizen_id
    patient_data["insurance_number"] = normalized_insurance
    patient = Patient(code="P-" + uuid4().hex[:12].upper(), **patient_data)
    role = await db.scalar(select(Role).where(Role.name == "PATIENT"))
    if role is None:
        raise DomainError("PATIENT_ROLE_MISSING", "PATIENT role has not been seeded", 503)
    user = User(email=email, username=username, display_name=payload.full_name,
                password_hash=await hash_password(temporary_password), must_change_password=True)
    db.add(user)
    try:
        await db.flush()
        db.add(UserRole(user_id=user.id, role_id=role.id))
        patient.user_id = user.id
        db.add(patient)
        await db.flush()
        policy = None
        if normalized_insurance:
            policy = InsurancePolicy(
                patient_id=patient.id, provider="BHYT", policy_number=normalized_insurance,
                coverage_type="MANUAL", valid_from=payload.insurance_valid_from,
                valid_to=payload.insurance_valid_to, notes=payload.insurance_notes,
            )
            db.add(policy)
            await db.flush()
        record(db, actor.id, "patient.register", "patient", patient.id, request=request)
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        detail = str(exc.orig or exc).lower()
        if "uq_patients_active_citizen_id" in detail:
            raise DomainError("DUPLICATE_CITIZEN_ID", "A patient with this citizen identifier already exists", 409) from None
        if "uq_patients_active_insurance_number" in detail:
            raise DomainError("DUPLICATE_INSURANCE_NUMBER", "A patient with this insurance number already exists", 409) from None
        raise
    return {"patient": serialize(patient), "portal_email": supplied_email,
            "username": username, "temporary_password": temporary_password,
            "insurance_policy": serialize(policy) if policy else None}


@router.post("/reception/check-in", status_code=201)
async def reception_check_in(
    payload: ReceptionCheckInInput,
    request: Request,
    db: Db,
    actor: EncounterWriter,
) -> dict[str, Any]:
    """Single-transaction check-in: patient creation/selection + BHYT policy + encounter + room intake."""
    department = await get_row(db, Department, payload.department_id)
    room = await get_row(db, Room, payload.room_id, lock=True)
    if (
        room.department_id != department.id
        or not room.is_active
        or not department.is_active
        or room.room_type != "CONSULTATION"
    ):
        raise DomainError("INVALID_DESTINATION", "Room is not an active consultation room in the selected department", 422)

    credentials: dict[str, str] | None = None
    policy: InsurancePolicy | None = None

    try:
        if payload.new_patient is not None:
            reg = payload.new_patient
            normalized_citizen_id = reg.citizen_id.strip() or None
            if normalized_citizen_id:
                existing_citizen = await db.scalar(
                    select(Patient).where(Patient.citizen_id == normalized_citizen_id, Patient.is_active)
                )
                if existing_citizen is not None:
                    raise DomainError("DUPLICATE_CITIZEN_ID", "A patient with this citizen identifier already exists", 409)
            normalized_insurance = reg.insurance_number.strip().upper() or None
            if normalized_insurance:
                existing_insurance = await db.scalar(
                    select(Patient).where(func.upper(Patient.insurance_number) == normalized_insurance, Patient.is_active)
                )
                if existing_insurance is not None:
                    raise DomainError("DUPLICATE_INSURANCE_NUMBER", "A patient with this insurance number already exists", 409)
            username, temporary_password = await default_patient_credentials(
                db, reg.full_name, normalized_citizen_id, reg.phone
            )
            supplied_email = reg.portal_email.strip().lower() if reg.portal_email else None
            if supplied_email and ("@" not in supplied_email or await db.scalar(select(User).where(User.email == supplied_email))):
                raise DomainError("INVALID_PORTAL_EMAIL", "Portal email is invalid or already registered", 422)
            email = supplied_email or await fallback_patient_email(db, username)
            patient_data = reg.model_dump(exclude={"portal_email", "insurance_valid_from", "insurance_valid_to", "insurance_notes"})
            patient_data["citizen_id"] = normalized_citizen_id
            patient_data["insurance_number"] = normalized_insurance
            patient = Patient(code="P-" + uuid4().hex[:12].upper(), **patient_data)
            role = await db.scalar(select(Role).where(Role.name == "PATIENT"))
            if role is None:
                raise DomainError("PATIENT_ROLE_MISSING", "PATIENT role has not been seeded", 503)
            user = User(
                email=email,
                username=username,
                display_name=reg.full_name,
                password_hash=await hash_password(temporary_password),
                must_change_password=True,
            )
            db.add(user)
            await db.flush()
            db.add(UserRole(user_id=user.id, role_id=role.id))
            patient.user_id = user.id
            db.add(patient)
            await db.flush()
            if normalized_insurance:
                policy = InsurancePolicy(
                    patient_id=patient.id,
                    provider="BHYT",
                    policy_number=normalized_insurance,
                    coverage_type="MANUAL",
                    valid_from=reg.insurance_valid_from,
                    valid_to=reg.insurance_valid_to,
                    notes=reg.insurance_notes,
                )
                db.add(policy)
                await db.flush()
            record(db, actor.id, "patient.register", "patient", patient.id, request=request)
            credentials = {"username": username, "temporary_password": temporary_password}
        else:
            assert payload.patient_id is not None
            patient = await get_row(db, Patient, payload.patient_id, lock=True)
            if not patient.is_active:
                raise DomainError("INACTIVE_PATIENT", "Patient is inactive", 422)
            extra_insurance = payload.insurance_number.strip().upper() or None
            if extra_insurance:
                existing_policy = await db.scalar(
                    select(InsurancePolicy)
                    .where(
                        InsurancePolicy.patient_id == patient.id,
                        func.upper(InsurancePolicy.policy_number) == extra_insurance,
                        InsurancePolicy.is_active,
                    )
                    .order_by(InsurancePolicy.created_at.desc())
                    .limit(1)
                )
                if existing_policy is not None:
                    policy = existing_policy
                    if payload.insurance_valid_from is not None:
                        policy.valid_from = payload.insurance_valid_from
                    if payload.insurance_valid_to is not None:
                        policy.valid_to = payload.insurance_valid_to
                    if payload.insurance_notes:
                        policy.notes = payload.insurance_notes
                else:
                    policy = InsurancePolicy(
                        patient_id=patient.id,
                        provider="BHYT",
                        policy_number=extra_insurance,
                        coverage_type="MANUAL",
                        valid_from=payload.insurance_valid_from,
                        valid_to=payload.insurance_valid_to,
                        notes=payload.insurance_notes,
                    )
                    db.add(policy)
                    await db.flush()
                    record(db, actor.id, "insurance.create", "insurance_policy", policy.id, request=request)
                if patient.insurance_number != extra_insurance:
                    patient.insurance_number = extra_insurance
            else:
                policy = await db.scalar(
                    select(InsurancePolicy)
                    .where(InsurancePolicy.patient_id == patient.id, InsurancePolicy.is_active)
                    .order_by(InsurancePolicy.created_at.desc())
                    .limit(1)
                )

        # Block duplicate active encounters in the target department on check-in; resume an unrouted REGISTERED draft if present
        existing_active = await db.scalar(
            select(Encounter)
            .where(
                Encounter.patient_id == patient.id,
                Encounter.status != "COMPLETED",
                (Encounter.department_id == department.id) | (Encounter.status == "REGISTERED"),
            )
            .order_by(Encounter.created_at.desc())
            .limit(1)
            .with_for_update()
        )
        if existing_active is not None and existing_active.status != "REGISTERED":
            raise DomainError(
                "ACTIVE_ENCOUNTER_EXISTS",
                "Patient already has an active encounter in progress",
                409,
            )
        encounter = existing_active
        if encounter is None:
            encounter = Encounter(
                code="E-" + uuid4().hex[:12].upper(),
                patient_id=patient.id,
                created_by=actor.id,
                registered_by_name=actor.display_name,
                reason_for_visit=payload.reason_for_visit,
                initial_symptoms=payload.initial_symptoms,
                symptom_duration=payload.symptom_duration,
                initial_notes=payload.initial_notes,
                priority=payload.priority,
                insurance_policy_id=policy.id if policy else None,
            )
            db.add(encounter)
            await db.flush()
            db.add(
                EncounterEvent(
                    encounter_id=encounter.id,
                    actor_id=actor.id,
                    from_state="",
                    to_state="REGISTERED",
                    reason="Created",
                )
            )
            record(db, actor.id, "encounter.create", "encounter", encounter.id, request=request)
        else:
            encounter.reason_for_visit = payload.reason_for_visit
            encounter.initial_symptoms = payload.initial_symptoms
            encounter.symptom_duration = payload.symptom_duration
            encounter.initial_notes = payload.initial_notes
            encounter.priority = payload.priority
            if policy is not None:
                encounter.insurance_policy_id = policy.id

        encounter.department_id = department.id
        encounter.room_id = room.id
        encounter.priority = payload.priority
        transition_encounter(db, encounter, "INTAKE", actor.id, request=request)
        transition_encounter(db, encounter, "ROUTED", actor.id, request=request)
        transition_encounter(db, encounter, "WAITING_CONSULTATION", actor.id, request=request)
        ticket = await room_ticket(db, encounter, room, actor.id)
        db.add(
            Notification(
                patient_id=encounter.patient_id,
                encounter_id=encounter.id,
                type="ROOM_CHANGED",
                title="Điểm đến khám",
                message=f"Vui lòng đến {room.name}, số thứ tự {ticket.ticket_number}",
            )
        )
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        detail = str(exc.orig or exc).lower()
        if "uq_patients_active_citizen_id" in detail:
            raise DomainError("DUPLICATE_CITIZEN_ID", "A patient with this citizen identifier already exists", 409) from None
        if "uq_patients_active_insurance_number" in detail:
            raise DomainError("DUPLICATE_INSURANCE_NUMBER", "A patient with this insurance number already exists", 409) from None
        raise

    return {
        "patient": _masked_patient_projection(patient),
        "encounter": serialize(encounter),
        "ticket": serialize(ticket),
        "credentials": credentials,
        "insurance_policy": serialize(policy) if policy else None,
    }


@router.get("/reception/patients/{patient_id}/summary")
async def reception_patient_summary(patient_id: UUID, request: Request, db: Db,
                                    actor: EncounterReader) -> dict[str, Any]:
    """Read-only, minimum-necessary patient data for reception identity checks.

    This intentionally does not delegate to ``/patients/{id}``: that endpoint is
    used by clinical staff and includes raw identifiers and clinical history.
    """
    patient = await get_row(db, Patient, patient_id)
    encounters = list(await db.scalars(select(Encounter).where(
        Encounter.patient_id == patient.id).order_by(Encounter.created_at.desc()).limit(10)))
    active_policy = await db.scalar(
        select(InsurancePolicy)
        .where(InsurancePolicy.patient_id == patient.id, InsurancePolicy.is_active)
        .order_by(InsurancePolicy.created_at.desc())
        .limit(1)
    )
    record(db, actor.id, "reception.patient_summary.view", "patient", patient.id, request=request)
    await db.commit()
    return {
        "id": patient.id,
        "code": patient.code,
        "full_name": patient.full_name,
        "date_of_birth": patient.date_of_birth,
        "sex": patient.sex,
        "phone": patient.phone,
        "address": patient.address,
        "citizen_id_masked": mask_identifier(patient.citizen_id),
        "insurance_number_masked": mask_identifier(patient.insurance_number),
        "active_insurance": {
            "id": active_policy.id,
            "provider": active_policy.provider,
            "policy_number_masked": mask_identifier(active_policy.policy_number),
            "valid_from": active_policy.valid_from,
            "valid_to": active_policy.valid_to,
            "notes": active_policy.notes,
        } if active_policy else None,
        "emergency_contact_name": patient.emergency_contact_name,
        "emergency_contact_phone": patient.emergency_contact_phone,
        "is_active": patient.is_active,
        "recent_encounters": [{
            "id": row.id,
            "code": row.code,
            "status": row.status,
            "reason_for_visit": row.reason_for_visit,
            "created_at": row.created_at,
        } for row in encounters],
    }


@router.get("/reception/password-recovery-requests")
async def password_recovery_requests(db: Db, actor: EncounterWriter) -> list[dict[str, Any]]:
    await db.execute(update(PasswordRecoveryRequest).where(
        PasswordRecoveryRequest.status == "PENDING",
        PasswordRecoveryRequest.expires_at <= utcnow(),
    ).values(status="EXPIRED"))
    rows = (await db.execute(select(PasswordRecoveryRequest, Patient, User)
        .join(Patient, Patient.id == PasswordRecoveryRequest.patient_id)
        .join(User, User.id == PasswordRecoveryRequest.user_id)
        .where(PasswordRecoveryRequest.status == "PENDING")
        .order_by(PasswordRecoveryRequest.created_at.asc()))).all()
    await db.commit()
    return [{
        "id": recovery.id,
        "patient_id": patient.id,
        "patient_code": patient.code,
        "patient_name": patient.full_name,
        "date_of_birth": patient.date_of_birth,
        "citizen_id_masked": mask_citizen_id(patient.citizen_id),
        "username": (
            mask_citizen_id(user.username)
            if (patient.citizen_id and user.username and user.username.lower() == patient.citizen_id.lower())
            else user.username
        ),
        "requested_at": recovery.created_at,
        "expires_at": recovery.expires_at,
    } for recovery, patient, user in rows]


@router.post("/reception/password-recovery-requests/{recovery_id}/complete")
async def complete_password_recovery(recovery_id: UUID, payload: PasswordRecoveryCompletionInput,
                                     request: Request, db: Db, actor: EncounterWriter) -> dict[str, str]:
    await enforce_rate_limit(f"recovery_complete_ip:{client_ip(request)}", 30, 900)
    recovery = await get_row(db, PasswordRecoveryRequest, recovery_id, lock=True)
    if recovery.status != "PENDING" or recovery.expires_at <= utcnow() or recovery.failed_attempts >= 5:
        if recovery.status == "PENDING":
            recovery.status = "EXPIRED"
            await db.commit()
        raise DomainError("RECOVERY_REQUEST_EXPIRED", "Recovery request is no longer active", 409)
    patient = await get_row(db, Patient, recovery.patient_id, lock=True)
    if (not patient.is_active or patient.user_id != recovery.user_id
            or not patient.citizen_id
            or patient.citizen_id != payload.citizen_id.strip()
            or patient.date_of_birth != payload.date_of_birth):
        recovery.failed_attempts += 1
        if recovery.failed_attempts >= 5:
            recovery.status = "EXPIRED"
        record(db, actor.id, "password.recovery.verification_failed", "patient", patient.id, request=request)
        await db.commit()
        raise DomainError("IDENTITY_VERIFICATION_FAILED", "Citizen identifier or date of birth does not match", 422)
    user = await get_row(db, User, recovery.user_id, lock=True)
    temporary_password = secrets.token_urlsafe(12) + "aA1!"
    user.password_hash = await hash_password(temporary_password)
    user.must_change_password = True
    user.token_version += 1
    await db.execute(update(AuthSession).where(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None))
                     .values(revoked_at=utcnow()))
    recovery.status = "COMPLETED"
    recovery.completed_by = actor.id
    recovery.completed_at = utcnow()
    await db.execute(update(PasswordRecoveryRequest).where(
        PasswordRecoveryRequest.user_id == user.id,
        PasswordRecoveryRequest.id != recovery.id,
        PasswordRecoveryRequest.status == "PENDING",
    ).values(status="EXPIRED"))
    record(db, actor.id, "password.recovery.complete", "user", user.id, request=request)
    await db.commit()
    return {"username": user.username or user.email, "temporary_password": temporary_password}

@router.post("/admin/beds", status_code=201)
async def create_bed(payload: BedInput, request: Request, db: Db,
                     actor: CatalogAdmin) -> dict[str, Any]:
    await get_row(db, Room, payload.room_id)
    row = Bed(**payload.model_dump())
    db.add(row)
    await db.flush()
    record(db, actor.id, "bed.create", "bed", row.id, request=request)
    await db.commit()
    return serialize(row)

@router.post("/patients/{patient_id}/insurance", status_code=201)
async def add_insurance(patient_id: UUID, payload: InsuranceInput, request: Request,
                        db: Db, actor: EncounterWriter) -> dict[str, Any]:
    await get_row(db, Patient, patient_id)
    row = InsurancePolicy(patient_id=patient_id, **payload.model_dump())
    db.add(row); await db.flush()
    record(db, actor.id, "insurance.create", "insurance_policy", row.id, request=request)
    await db.commit()
    return serialize(row)


@router.post("/insurance/{policy_id}/verify")
async def verify_insurance(policy_id: UUID, request: Request, db: Db,
                           actor: EncounterWriter) -> dict[str, Any]:
    policy = await get_row(db, InsurancePolicy, policy_id, lock=True)
    result = await insurance_adapter(policy.provider).verify(policy, datetime.now(UTC).date())
    record(db, actor.id, "insurance.verify", "insurance_policy", policy.id, request=request)
    await db.commit()
    return {"verified": result.verified, "source": result.source, "message": result.message}

@router.get("/encounters")
async def list_encounters(
    db: Db,
    actor: EncounterReader,
    q: str = Query("", max_length=100),
    status: str | None = None,
    department_id: UUID | None = None,
    room_id: UUID | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict[str, Any]:
    if from_date is not None and to_date is not None and to_date < from_date:
        raise DomainError("INVALID_DATE_RANGE", "to_date cannot be earlier than from_date", 422)

    statement = (
        select(
            Encounter,
            Patient.full_name,
            Patient.code,
            Patient.phone,
            Department.name_vi,
            Room.code,
            Room.name,
        )
        .join(Patient, Patient.id == Encounter.patient_id)
        .outerjoin(Department, Department.id == Encounter.department_id)
        .outerjoin(Room, Room.id == Encounter.room_id)
    )
    term = q.strip()
    if term:
        statement = statement.where(
            or_(
                Encounter.code.ilike(f"%{term}%"),
                Patient.full_name.ilike(f"%{term}%"),
                Patient.code.ilike(f"%{term}%"),
                Patient.phone.ilike(f"%{term}%"),
            )
        )
    if status:
        statement = statement.where(Encounter.status == status)
    if department_id:
        statement = statement.where(Encounter.department_id == department_id)
    if room_id:
        statement = statement.where(Encounter.room_id == room_id)
    if from_date is not None:
        start_utc = datetime.combine(from_date, time.min, tzinfo=VN_TZ).astimezone(UTC)
        statement = statement.where(Encounter.created_at >= start_utc)
    if to_date is not None:
        end_utc = datetime.combine(to_date + timedelta(days=1), time.min, tzinfo=VN_TZ).astimezone(UTC)
        statement = statement.where(Encounter.created_at < end_utc)

    total = int(await db.scalar(select(func.count()).select_from(statement.subquery())) or 0)
    rows = (
        await db.execute(
            statement.order_by(Encounter.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        )
    ).all()

    enc_ids = [row.id for row, *_ in rows]
    ticket_map: dict[UUID, tuple[str, str]] = {}
    if enc_ids:
        ticket_rows = (
            await db.execute(
                select(QueueTicket.encounter_id, QueueTicket.ticket_number, QueueTicket.status)
                .where(
                    QueueTicket.encounter_id.in_(enc_ids),
                    QueueTicket.queue_kind.in_(("CONSULTATION", "RECONSULTATION")),
                )
                .order_by(QueueTicket.created_at.asc())
            )
        ).all()
        for enc_id, t_num, t_status in ticket_rows:
            if enc_id not in ticket_map:
                ticket_map[enc_id] = (t_num, t_status)

    is_clinical = bool(
        {"consultations.write", "clinical.read", "results.read", "orders.read", "admissions.read"} & actor.permissions
    )
    items = []
    for row, name, patient_code, patient_phone, dept_name, room_code, room_name in rows:
        t_info = ticket_map.get(row.id)
        item = {
            **serialize(row),
            "patient_name": name,
            "patient_code": patient_code,
            "patient_phone": patient_phone,
            "department_name": dept_name,
            "room_code": room_code,
            "room_name": room_name,
            "ticket_number": t_info[0] if t_info else None,
            "ticket_status": t_info[1] if t_info else None,
        }
        if not is_clinical:
            for clinical_field in ("physical_examination", "vital_signs", "organ_system", "initial_notes"):
                item.pop(clinical_field, None)
            if "encounters.write" not in actor.permissions:
                item.pop("initial_symptoms", None)
                item.pop("symptom_duration", None)
        items.append(item)
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.post("/encounters", status_code=201)
async def create_encounter(payload: EncounterInput, request: Request, db: Db, actor: EncounterWriter) -> dict[str, Any]:
    patient = await get_row(db, Patient, payload.patient_id, lock=True)
    if not patient.is_active:
        raise DomainError("INACTIVE_PATIENT", "Patient is inactive", 422)
    existing_registered = await db.scalar(select(Encounter.id).where(
        Encounter.patient_id == patient.id,
        Encounter.status == "REGISTERED",
    ))
    if existing_registered is not None:
        raise DomainError("ACTIVE_ENCOUNTER_EXISTS", "Patient already has an unrouted registered encounter", 409)
    if payload.insurance_policy_id:
        policy = await get_row(db, InsurancePolicy, payload.insurance_policy_id)
        if policy.patient_id != patient.id or not policy.is_active:
            raise DomainError("INVALID_INSURANCE", "Insurance policy does not belong to this patient", 422)
    row = Encounter(code="E-" + uuid4().hex[:12].upper(), created_by=actor.id,
                    registered_by_name=actor.display_name, **payload.model_dump())
    db.add(row); await db.flush()
    db.add(EncounterEvent(encounter_id=row.id, actor_id=actor.id, from_state="", to_state="REGISTERED", reason="Created"))
    record(db, actor.id, "encounter.create", "encounter", row.id, request=request)
    await db.commit()
    return serialize(row)


@router.post("/encounters/{encounter_id}/intake")
async def complete_intake(encounter_id: UUID, payload: IntakeInput, request: Request,
                          db: Db, actor: EncounterWriter) -> dict[str, Any]:
    encounter = await accessible_encounter(db, encounter_id, actor, lock=True)
    department = await get_row(db, Department, payload.department_id)
    room = await get_row(db, Room, payload.room_id)
    if room.department_id != department.id or not room.is_active or not department.is_active:
        raise DomainError("INVALID_DESTINATION", "Room is not active in the selected department", 422)
    if room.room_type != "CONSULTATION":
        raise DomainError("INVALID_DESTINATION_ROOM_TYPE", "Initial outpatient intake must route to a consultation room", 422)
    encounter.department_id = department.id; encounter.room_id = room.id; encounter.priority = payload.priority
    transition_encounter(db, encounter, "INTAKE", actor.id, request=request)
    transition_encounter(db, encounter, "ROUTED", actor.id, request=request)
    transition_encounter(db, encounter, "WAITING_CONSULTATION", actor.id, request=request)
    ticket = await room_ticket(db, encounter, room, actor.id)
    db.add(Notification(patient_id=encounter.patient_id, encounter_id=encounter.id, type="ROOM_CHANGED",
                        title="Điểm đến khám", message=f"Vui lòng đến {room.name}, số thứ tự {ticket.ticket_number}"))
    await db.commit()
    return {"encounter": serialize(encounter), "ticket": serialize(ticket)}


@router.get("/encounters/{encounter_id}")
async def encounter_detail(encounter_id: UUID, request: Request, db: Db, actor: CurrentActor) -> dict[str, Any]:
    encounter = await accessible_encounter(db, encounter_id, actor)
    patient = await get_row(db, Patient, encounter.patient_id)
    is_clinical_doctor = "consultations.write" in actor.permissions
    is_own_patient = (patient.user_id == actor.id) and not is_clinical_doctor

    tickets = list(await db.scalars(select(QueueTicket).where(QueueTicket.encounter_id == encounter.id)
                                    .order_by(QueueTicket.created_at)))
    event_rows = (await db.execute(select(EncounterEvent, User.display_name)
        .outerjoin(User, User.id == EncounterEvent.actor_id)
        .where(EncounterEvent.encounter_id == encounter.id)
        .order_by(EncounterEvent.created_at))).all()

    prescription = await db.scalar(select(Prescription).where(Prescription.encounter_id == encounter.id))
    prescription_items = [] if prescription is None else [serialize(row) for row in await db.scalars(
        select(PrescriptionItem).where(PrescriptionItem.prescription_id == prescription.id))]
    instruction = await db.scalar(select(CareInstruction).where(CareInstruction.encounter_id == encounter.id))
    invoice = await db.scalar(select(Invoice).where(Invoice.encounter_id == encounter.id))
    is_inpatient_clinical = ("admissions.read" in actor.permissions) and not is_clinical_doctor

    def _serialize_report_version(rv: ReportVersion | None) -> dict[str, Any] | None:
        if rv is None:
            return None
        v_status = (
            "RELEASED"
            if rv.released_at is not None
            else ("SIGNED" if rv.signed_at is not None else "DRAFT")
        )
        return {**serialize(rv), "status": v_status}

    if is_clinical_doctor or is_own_patient or is_inpatient_clinical:
        order_rows = (await db.execute(select(DiagnosticOrderItem, DiagnosticResult, ServiceCatalog)
            .join(DiagnosticOrder, DiagnosticOrder.id == DiagnosticOrderItem.order_id)
            .join(ServiceCatalog, ServiceCatalog.id == DiagnosticOrderItem.service_id)
            .outerjoin(DiagnosticResult, DiagnosticResult.order_item_id == DiagnosticOrderItem.id)
            .where(DiagnosticOrder.encounter_id == encounter.id))).all()
        item_ids = [item.id for item, _, _ in order_rows]
        docs_by_item: dict[UUID, list[dict[str, Any]]] = {}
        if item_ids:
            for doc in await db.scalars(
                select(ClinicalDocument)
                .where(ClinicalDocument.diagnostic_order_item_id.in_(item_ids))
                .order_by(ClinicalDocument.created_at)
            ):
                if doc.diagnostic_order_item_id is not None:
                    docs_by_item.setdefault(doc.diagnostic_order_item_id, []).append(serialize(doc))
        diagnoses = list(await db.scalars(select(Diagnosis).where(Diagnosis.encounter_id == encounter.id)))
        studies_rows = (await db.execute(select(Study, Report, ReportVersion)
            .outerjoin(Report, Report.study_id == Study.id)
            .outerjoin(ReportVersion, (ReportVersion.report_id == Report.id) & (ReportVersion.number == Report.latest_version))
            .where(Study.encounter_id == encounter.id))).all()
        medications = list(await db.scalars(select(Medication).where(
            Medication.patient_id == patient.id, Medication.is_active).order_by(Medication.created_at.desc())))
    else:
        order_rows = []
        docs_by_item = {}
        diagnoses = []
        studies_rows = []
        medications = list(await db.scalars(select(Medication).where(
            Medication.patient_id == patient.id, Medication.is_active).order_by(Medication.created_at.desc()))) if "pharmacy.read" in actor.permissions else []

    if is_clinical_doctor:
        studies = [
            {**serialize(study), "report_version": _serialize_report_version(report_version)}
            for study, _, report_version in studies_rows
        ]
        histories = list(await db.scalars(select(MedicalHistory).where(
            MedicalHistory.patient_id == patient.id, MedicalHistory.is_active).order_by(MedicalHistory.created_at.desc())))
        previous_rows = list((await db.scalars(select(Encounter).where(
            Encounter.patient_id == patient.id, Encounter.id != encounter.id)
            .order_by(Encounter.created_at.desc()).limit(10))).all())
        prior_ids = [p.id for p in previous_rows]
        prior_diag_map: dict[UUID, Diagnosis] = {}
        prior_meds_map: dict[UUID, list[str]] = {}
        prior_lab_map: dict[UUID, list[dict[str, Any]]] = {}
        prior_studies_map: dict[UUID, list[dict[str, Any]]] = {}
        if prior_ids:
            from app.modules.ai_results.models import AIFinding, AIResult
            from app.modules.hermes.models import HermesDemoWorkup

            for diag in await db.scalars(
                select(Diagnosis)
                .where(Diagnosis.encounter_id.in_(prior_ids), Diagnosis.is_final)
                .order_by(Diagnosis.created_at.desc())
            ):
                prior_diag_map.setdefault(diag.encounter_id, diag)
            for enc_id_val, med_name in (
                await db.execute(
                    select(Prescription.encounter_id, PrescriptionItem.medication)
                    .join(PrescriptionItem, PrescriptionItem.prescription_id == Prescription.id)
                    .where(Prescription.encounter_id.in_(prior_ids))
                    .order_by(PrescriptionItem.created_at)
                )
            ).all():
                prior_meds_map.setdefault(enc_id_val, []).append(med_name)
            for enc_id_val, item_row, res_row, svc_row in (
                await db.execute(
                    select(DiagnosticOrder.encounter_id, DiagnosticOrderItem, DiagnosticResult, ServiceCatalog)
                    .join(DiagnosticOrderItem, DiagnosticOrderItem.order_id == DiagnosticOrder.id)
                    .join(ServiceCatalog, ServiceCatalog.id == DiagnosticOrderItem.service_id)
                    .outerjoin(DiagnosticResult, DiagnosticResult.order_item_id == DiagnosticOrderItem.id)
                    .where(DiagnosticOrder.encounter_id.in_(prior_ids))
                    .order_by(DiagnosticOrderItem.created_at)
                )
            ).all():
                prior_lab_map.setdefault(enc_id_val, []).append({
                    "id": str(item_row.id),
                    "service_code": svc_row.code,
                    "service_name": svc_row.name_vi,
                    "category": svc_row.category,
                    "status": item_row.status,
                    "received_by_name": item_row.received_by_name,
                    "verified_by_name": item_row.verified_by_name,
                    "value": res_row.value if res_row else "",
                    "unit": res_row.unit if res_row else svc_row.unit,
                    "reference_range": res_row.reference_range if res_row else svc_row.reference_range,
                    "flag": res_row.flag if res_row else "",
                    "notes": res_row.notes if res_row else "",
                })
            prior_study_rows = (
                await db.execute(
                    select(Study, Report, ReportVersion, HermesDemoWorkup)
                    .outerjoin(Report, Report.study_id == Study.id)
                    .outerjoin(ReportVersion, (ReportVersion.report_id == Report.id) & (ReportVersion.number == Report.latest_version))
                    .outerjoin(HermesDemoWorkup, HermesDemoWorkup.study_id == Study.id)
                    .where(Study.encounter_id.in_(prior_ids))
                    .order_by(Study.created_at.desc())
                )
            ).all()
            prior_study_ids = [s.id for s, _, _, _ in prior_study_rows]
            ai_pos_by_study: dict[UUID, list[str]] = {}
            if prior_study_ids:
                for st_id, lbl, prob in (
                    await db.execute(
                        select(AIResult.study_id, AIFinding.label, AIFinding.probability)
                        .join(AIFinding, AIFinding.result_id == AIResult.id)
                        .where(AIResult.study_id.in_(prior_study_ids), AIFinding.positive.is_(True))
                        .order_by(AIFinding.probability.desc())
                    )
                ).all():
                    ai_pos_by_study.setdefault(st_id, []).append(f"{lbl} ({prob * 100:.1f}%)")
            for st_row, _, rv_row, hw_row in prior_study_rows:
                if st_row.encounter_id is None:
                    continue
                prior_studies_map.setdefault(st_row.encounter_id, []).append({
                    "id": str(st_row.id),
                    "code": st_row.code,
                    "status": st_row.status,
                    "description": st_row.description,
                    "performed_by_name": st_row.performed_by_name,
                    "ai_positive_findings": ai_pos_by_study.get(st_row.id, []),
                    "report_content": rv_row.content if rv_row else "",
                    "report_signed_at": rv_row.signed_at.isoformat() if (rv_row and rv_row.signed_at) else None,
                    "hermes_round1": hw_row.round1_message if hw_row else "",
                    "hermes_round2": hw_row.round2_message if hw_row else "",
                })
        previous = [
            {
                **serialize(prior),
                "final_diagnosis": serialize(prior_diag_map[prior.id]) if prior.id in prior_diag_map else None,
                "medications": prior_meds_map.get(prior.id, []),
                "diagnostic_items": prior_lab_map.get(prior.id, []),
                "studies": prior_studies_map.get(prior.id, []),
            }
            for prior in previous_rows
        ]
        admission_row = await db.scalar(select(Admission).where(Admission.encounter_id == encounter.id))
        base_enc = serialize(encounter)
        result = {
            **base_enc,
            "patient": serialize(patient),
            "tickets": [serialize(row) for row in tickets],
            "diagnostic_items": [
                {
                    **serialize(item),
                    "service": serialize(service),
                    "result": serialize(value) if value else None,
                    "attachments": docs_by_item.get(item.id, []),
                }
                for item, value, service in order_rows
            ],
            "studies": studies,
            "diagnoses": [serialize(row) for row in diagnoses],
            "prescription": serialize(prescription) if prescription else None,
            "prescription_items": prescription_items,
            "care_instruction": serialize(instruction) if instruction else None,
            "invoice": serialize(invoice) if invoice else None,
            "admission": serialize(admission_row) if admission_row else None,
            "medical_history": [serialize(row) for row in histories],
            "current_medications": [serialize(row) for row in medications],
            "previous_encounters": previous,
            "events": [{**serialize(event), "actor_name": actor_name or "Hệ thống"}
                       for event, actor_name in event_rows],
        }
    elif is_inpatient_clinical:
        studies = [
            {**serialize(study), "report_version": _serialize_report_version(report_version)}
            for study, _, report_version in studies_rows
        ]
        histories = list(await db.scalars(select(MedicalHistory).where(
            MedicalHistory.patient_id == patient.id, MedicalHistory.is_active).order_by(MedicalHistory.created_at.desc())))
        base_enc = serialize(encounter)
        result = {
            **base_enc,
            "patient": _masked_patient_projection(patient),
            "tickets": [serialize(row) for row in tickets],
            "diagnostic_items": [
                {
                    **serialize(item),
                    "service": serialize(service),
                    "result": serialize(value) if value else None,
                    "attachments": docs_by_item.get(item.id, []),
                }
                for item, value, service in order_rows
            ],
            "studies": studies,
            "diagnoses": [serialize(row) for row in diagnoses],
            "prescription": serialize(prescription) if prescription else None,
            "prescription_items": prescription_items,
            "care_instruction": serialize(instruction) if instruction else None,
            "invoice": None,
            "medical_history": [serialize(row) for row in histories],
            "current_medications": [serialize(row) for row in medications],
            "previous_encounters": [],
            "events": [{**serialize(event), "actor_name": actor_name or "Hệ thống"}
                       for event, actor_name in event_rows],
        }
    elif is_own_patient:
        # CRIT-01: Patients only see officially RELEASED radiology reports and never internal clinician notes
        studies = [
            {
                **serialize(study),
                "report_version": _serialize_report_version(report_version)
                if (report_version is not None and report_version.released_at is not None)
                else None,
            }
            for study, _, report_version in studies_rows
        ]
        base_enc = serialize(encounter)
        base_enc["initial_notes"] = ""
        base_enc["physical_examination"] = ""
        result = {
            **base_enc,
            "patient": _masked_patient_projection(patient),
            "tickets": [serialize(row) for row in tickets],
            "diagnostic_items": [
                {
                    **serialize(item),
                    "notes": "",
                    "service": serialize(service),
                    "result": {**serialize(value), "notes": ""} if (value is not None and item.status == "VERIFIED") else None,
                    "attachments": docs_by_item.get(item.id, []) if item.status == "VERIFIED" else [],
                }
                for item, value, service in order_rows
            ],
            "studies": studies,
            "diagnoses": [{**serialize(row), "notes": ""} for row in diagnoses],
            "prescription": serialize(prescription) if prescription else None,
            "prescription_items": prescription_items,
            "care_instruction": serialize(instruction) if instruction else None,
            "invoice": serialize(invoice) if invoice else None,
            "medical_history": [],
            "current_medications": [serialize(row) for row in medications],
            "previous_encounters": [],
        }
    else:
        # CRIT-02: Non-clinical operational staff (CASHIER, PHARMACIST, RECEPTIONIST, STAFF, etc.) receive minimum-necessary operational DTO
        can_pharmacy = "pharmacy.read" in actor.permissions
        can_billing = "billing.read" in actor.permissions
        base_enc = serialize(encounter)
        base_enc["initial_notes"] = ""
        base_enc["physical_examination"] = ""
        base_enc["initial_symptoms"] = ""
        result = {
            **base_enc,
            "patient": _masked_patient_projection(patient),
            "tickets": [serialize(row) for row in tickets],
            "diagnostic_items": [],
            "studies": [],
            "diagnoses": [],
            "prescription": serialize(prescription) if (prescription and can_pharmacy) else None,
            "prescription_items": prescription_items if can_pharmacy else [],
            "care_instruction": serialize(instruction) if (instruction and can_pharmacy) else None,
            "invoice": serialize(invoice) if (invoice and can_billing) else None,
            "medical_history": [],
            "current_medications": [serialize(row) for row in medications] if can_pharmacy else [],
            "previous_encounters": [],
            "events": [{**serialize(event), "actor_name": actor_name or "Hệ thống"}
                       for event, actor_name in event_rows],
        }

    record(db, actor.id, "encounter.view", "encounter", encounter.id, request=request)
    await db.commit()
    return result


@router.put("/encounters/{encounter_id}/consultation")
async def save_consultation(encounter_id: UUID, payload: ConsultationInput, request: Request,
                            db: Db, actor: Annotated[Actor, Depends(require("consultations.write"))]) -> dict[str, Any]:
    encounter = await accessible_encounter(db, encounter_id, actor, lock=True)
    if encounter.status not in {"IN_CONSULTATION", "IN_RECONSULTATION"}:
        raise DomainError("CONSULTATION_NOT_ACTIVE", "Start consultation before recording clinical information", 409)
    ensure_assigned_doctor(encounter, actor)
    for key, value in payload.model_dump().items():
        setattr(encounter, key, value)
    encounter.primary_doctor_id = actor.id
    if not encounter.attending_doctor_name:
        encounter.attending_doctor_name = actor.display_name
    if encounter.claimed_at is None:
        encounter.claimed_at = utcnow()
    record(db, actor.id, "consultation.update", "encounter", encounter.id, request=request)
    await db.commit()
    return serialize(encounter)


@router.get("/queue/rooms/{room_id}")
async def room_queue(room_id: UUID, db: Db, actor: QueueReader) -> list[dict[str, Any]]:
    await ensure_room_access(db, actor, room_id)
    priority = case((QueueTicket.priority == "EMERGENCY", 0), (QueueTicket.priority == "URGENT", 1), else_=2)
    rows = (await db.execute(select(QueueTicket, Encounter, Patient.full_name, Patient.date_of_birth)
        .join(Encounter, Encounter.id == QueueTicket.encounter_id)
        .join(Patient, Patient.id == Encounter.patient_id)
        .where(QueueTicket.room_id == room_id, QueueTicket.status.in_(["WAITING", "CALLED", "IN_SERVICE"]))
        .order_by(priority, QueueTicket.sequence_number))).all()
    today = datetime.now(UTC).date()
    return [{**serialize(ticket), "encounter_code": encounter.code, "patient_name": name,
             "patient_age": today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day)),
             "reason_for_visit": encounter.reason_for_visit} for ticket, encounter, name, dob in rows]


@router.post("/queue/rooms/{room_id}/call-next")
async def call_next(room_id: UUID, request: Request, db: Db, actor: QueueWriter) -> dict[str, Any]:
    room = await get_row(db, Room, room_id, lock=True)
    ensure_room_service_permission(actor, room)
    priority = case((QueueTicket.priority == "EMERGENCY", 0), (QueueTicket.priority == "URGENT", 1), else_=2)
    ticket = await db.scalar(select(QueueTicket).where(QueueTicket.room_id == room_id, QueueTicket.status == "WAITING")
                             .order_by(priority, QueueTicket.sequence_number).with_for_update(skip_locked=True).limit(1))
    if ticket is None:
        raise DomainError("QUEUE_EMPTY", "No waiting patient in this room", 409)
    ensure_ticket_service_permission(actor, ticket)
    await ensure_room_access(db, actor, room_id)
    transition_ticket(db, ticket, "CALLED", actor.id, request)
    ticket.called_at = utcnow()
    encounter = await get_row(db, Encounter, ticket.encounter_id)
    db.add(Notification(patient_id=encounter.patient_id, encounter_id=encounter.id, type="QUEUE_CALLED",
                        title="Đến lượt của bạn", message=f"Mời số {ticket.ticket_number} vào phòng"))
    await db.commit()
    return serialize(ticket)


@router.post("/queue/tickets/{ticket_id}/start")
async def start_service(ticket_id: UUID, request: Request, db: Db, actor: QueueWriter) -> dict[str, Any]:
    ticket = await get_row(db, QueueTicket, ticket_id, lock=True)
    ensure_ticket_service_permission(actor, ticket)
    await ensure_room_access(db, actor, ticket.room_id)
    if ticket.status == "WAITING":
        transition_ticket(db, ticket, "CALLED", actor.id, request)
        ticket.called_at = utcnow()
    transition_ticket(db, ticket, "IN_SERVICE", actor.id, request)
    ticket.service_started_at = utcnow()
    encounter = await get_row(db, Encounter, ticket.encounter_id, lock=True)
    if ticket.queue_kind == "RECONSULTATION":
        stale_tickets = list(await db.scalars(select(QueueTicket).where(
            QueueTicket.encounter_id == encounter.id,
            QueueTicket.id != ticket.id,
            QueueTicket.queue_kind.in_(["CONSULTATION", "RECONSULTATION"]),
            QueueTicket.status == "IN_SERVICE",
        ).with_for_update()))
        for stale in stale_tickets:
            transition_ticket(db, stale, "COMPLETED", actor.id, request)
            stale.service_ended_at = utcnow()
    target = "IN_RECONSULTATION" if encounter.status == "WAITING_RECONSULTATION" else "IN_CONSULTATION"
    if ticket.queue_kind in {"CONSULTATION", "RECONSULTATION"}:
        transition_encounter(db, encounter, target, actor.id, request=request)
        encounter.primary_doctor_id = actor.id
        encounter.attending_doctor_name = actor.display_name
        if encounter.claimed_at is None:
            encounter.claimed_at = utcnow()
    await db.commit()
    return serialize(ticket)


@router.post("/queue/tickets/{ticket_id}/complete")
async def complete_service(ticket_id: UUID, request: Request, db: Db, actor: QueueWriter) -> dict[str, Any]:
    ticket = await get_row(db, QueueTicket, ticket_id, lock=True)
    ensure_ticket_service_permission(actor, ticket)
    await ensure_room_access(db, actor, ticket.room_id)
    transition_ticket(db, ticket, "COMPLETED", actor.id, request)
    ticket.service_ended_at = utcnow()
    await db.commit()
    return serialize(ticket)


def queue_priority(ticket: QueueTicket) -> tuple[int, int]:
    return ({"EMERGENCY": 0, "URGENT": 1}.get(ticket.priority, 2), ticket.sequence_number)


async def queue_projection(db: Db, room_id: UUID, target: QueueTicket | None = None) -> dict[str, Any]:
    tickets = list((await db.scalars(select(QueueTicket).where(
        QueueTicket.room_id == room_id,
        QueueTicket.status.in_(["WAITING", "CALLED", "IN_SERVICE"]),
    ))).all())
    active = sorted((row for row in tickets if row.status in {"CALLED", "IN_SERVICE"}),
                    key=lambda row: (0 if row.status == "IN_SERVICE" else 1, row.sequence_number))
    waiting = sorted((row for row in tickets if row.status == "WAITING"), key=queue_priority)
    serving = active[0] if active else None
    people_ahead = None
    if target is not None:
        if target.status == "WAITING":
            people_ahead = len(active) + next((index for index, row in enumerate(waiting) if row.id == target.id), 0)
        elif target.status in {"CALLED", "IN_SERVICE"}:
            people_ahead = 0
    return {
        "currently_serving": serving.ticket_number if serving else None,
        "currently_serving_status": serving.status if serving else None,
        "people_ahead": people_ahead,
        "waiting_count": len(waiting),
        "next_tickets": [row.ticket_number for row in waiting[:3]],
    }


@router.get("/queue-display/{room_id}")
async def public_queue_display(room_id: UUID, request: Request, db: Db) -> dict[str, Any]:
    await enforce_rate_limit(f"queue_display_ip:{client_ip(request)}", 240, 60)
    room = await get_row(db, Room, room_id)
    floor = await get_row(db, Floor, room.floor_id)
    return {"room": room.name, "room_code": room.code, "floor": floor.name,
            **await queue_projection(db, room_id)}


@router.post("/queue/tickets/{ticket_id}/skip")
async def skip_ticket(ticket_id: UUID, request: Request, db: Db, actor: QueueWriter) -> dict[str, Any]:
    ticket = await get_row(db, QueueTicket, ticket_id, lock=True)
    ensure_queue_coordination_permission(actor, ticket)
    await ensure_room_access(db, actor, ticket.room_id)
    transition_ticket(db, ticket, "SKIPPED", actor.id, request)
    await db.commit()
    return serialize(ticket)


@router.post("/queue/tickets/{ticket_id}/transfer")
async def transfer_ticket(ticket_id: UUID, payload: QueueTransferInput, request: Request,
                          db: Db, actor: QueueWriter) -> dict[str, Any]:
    ticket = await get_row(db, QueueTicket, ticket_id, lock=True)
    ensure_queue_coordination_permission(actor, ticket)
    await ensure_room_access(db, actor, ticket.room_id)
    destination = await get_row(db, Room, payload.destination_room_id)
    expected_room_type = {
        "CONSULTATION": "CONSULTATION",
        "RECONSULTATION": "CONSULTATION",
        "LAB": "LAB",
        "IMAGING": "IMAGING",
        "BILLING": "BILLING",
        "PHARMACY": "PHARMACY",
    }.get(ticket.queue_kind)
    if (
        not destination.is_active
        or destination.id == ticket.room_id
        or (expected_room_type is not None and destination.room_type != expected_room_type)
    ):
        raise DomainError("INVALID_DESTINATION", "Choose another active compatible room", 422)
    encounter = await get_row(db, Encounter, ticket.encounter_id, lock=True)
    if ticket.queue_kind in {"CONSULTATION", "RECONSULTATION"}:
        encounter.room_id = destination.id
        encounter.department_id = destination.department_id
    elif ticket.diagnostic_order_item_id is not None:
        item = await get_row(db, DiagnosticOrderItem, ticket.diagnostic_order_item_id, lock=True)
        item.destination_room_id = destination.id
    ticket.transfer_reason = payload.reason
    transition_ticket(db, ticket, "TRANSFERRED", actor.id, request)
    replacement = await room_ticket(db, encounter, destination, actor.id,
                                    kind=ticket.queue_kind, order_item_id=ticket.diagnostic_order_item_id)
    db.add(Notification(patient_id=encounter.patient_id, encounter_id=encounter.id, type="ROOM_CHANGED",
                        title="Thay đổi phòng", message=f"Vui lòng đến {destination.name}, số {replacement.ticket_number}"))
    await db.commit()
    return {"previous": serialize(ticket), "ticket": serialize(replacement)}


@router.post("/notifications/{notification_id}/read")
async def mark_notification_read(notification_id: UUID, db: Db, actor: CurrentActor) -> dict[str, Any]:
    patient = await db.scalar(select(Patient).where(Patient.user_id == actor.id))
    notification = await get_row(db, Notification, notification_id, lock=True)
    if patient is None or notification.patient_id != patient.id:
        raise DomainError("NOT_FOUND", "Notification not found", 404)
    notification.is_read = True
    await db.commit()
    return serialize(notification)

@router.get("/patient/today")
async def patient_today(db: Db, actor: CurrentActor) -> dict[str, Any]:
    patient = await db.scalar(select(Patient).where(Patient.user_id == actor.id))
    if patient is None:
        raise DomainError("NOT_FOUND", "Patient profile not found", 404)
    encounter = await db.scalar(select(Encounter).where(Encounter.patient_id == patient.id,
                                Encounter.status != "COMPLETED")
                                .order_by(Encounter.created_at.desc()).limit(1))
    if encounter is None:
        encounter = await db.scalar(select(Encounter).where(Encounter.patient_id == patient.id)
                                    .order_by(Encounter.created_at.desc()).limit(1))
    if encounter is None:
        notifications = await db.scalars(select(Notification).where(Notification.patient_id == patient.id)
                                         .order_by(Notification.created_at.desc()).limit(20))
        return {"encounter": None, "next_step": None, "inpatient": None, "diagnostic_progress": [],
                "notifications": [serialize(row) for row in notifications]}
    ticket = await db.scalar(select(QueueTicket).where(QueueTicket.encounter_id == encounter.id,
                             QueueTicket.status.in_(["WAITING", "CALLED", "IN_SERVICE"]))
                             .order_by(QueueTicket.created_at.desc()).limit(1))
    next_step = None
    if ticket:
        room = await get_row(db, Room, ticket.room_id)
        department = await get_row(db, Department, room.department_id)
        floor = await get_row(db, Floor, room.floor_id)
        projection = await queue_projection(db, room.id, ticket)
        next_step = {"department": department.name_vi, "floor": floor.name, "room": room.name,
                     "queue_number": ticket.ticket_number, **projection,
                     "status": ticket.status, "is_your_turn": ticket.status == "CALLED"}
    inpatient = None
    admission = await db.scalar(select(Admission).where(Admission.encounter_id == encounter.id))
    if admission:
        department = await get_row(db, Department, admission.department_id)
        inpatient = {"status": admission.status, "department": department.name_vi,
                     "discharged_at": admission.discharged_at}
        if admission.bed_id:
            bed = await get_row(db, Bed, admission.bed_id)
            admission_room = await get_row(db, Room, bed.room_id)
            admission_floor = await get_row(db, Floor, admission_room.floor_id)
            inpatient.update({"floor": admission_floor.name, "room": admission_room.name,
                              "bed": bed.code})
    notifications = await db.scalars(select(Notification).where(Notification.patient_id == patient.id)
                                     .order_by(Notification.created_at.desc()).limit(20))
    diagnostic_rows = (await db.execute(select(DiagnosticOrderItem, ServiceCatalog)
        .join(DiagnosticOrder, DiagnosticOrder.id == DiagnosticOrderItem.order_id)
        .join(ServiceCatalog, ServiceCatalog.id == DiagnosticOrderItem.service_id)
        .where(DiagnosticOrder.encounter_id == encounter.id)
        .order_by(DiagnosticOrderItem.created_at))).all()
    return {"encounter": serialize(encounter), "next_step": next_step, "inpatient": inpatient,
            "diagnostic_progress": [{"id": item.id, "name": service.name_vi, "status": item.status}
                                    for item, service in diagnostic_rows],
            "notifications": [serialize(row) for row in notifications]}
