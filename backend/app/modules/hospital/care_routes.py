from decimal import Decimal
from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import FileResponse
from sqlalchemy import func, select

from app.core.errors import DomainError
from app.db.base import utcnow
from app.modules.audit.service import record
from app.modules.auth.dependencies import Actor, CurrentActor, Db, require
from app.modules.hospital.cds import clinical_decision_support_client
from app.modules.hospital.models import (
    Admission,
    Bed,
    CareInstruction,
    ClinicalDecisionRun,
    Department,
    Diagnosis,
    DiagnosticOrder,
    DiagnosticOrderItem,
    DiagnosticResult,
    DifferentialSuggestion,
    Encounter,
    Invoice,
    InvoiceItem,
    Notification,
    PharmacyDispense,
    Prescription,
    PrescriptionItem,
    QueueTicket,
    Room,
    ServiceCatalog,
    StaffAssignment,
)
from app.modules.hospital.routes import (
    accessible_encounter,
    ensure_assigned_doctor,
    room_ticket,
)
from app.modules.hospital.schemas import (
    AdmissionInput,
    BedAssignmentInput,
    DiagnosisInput,
    OrderInput,
    PaymentInput,
    ResultInput,
    TreatmentInput,
)
from app.modules.hospital.state_machine import transition_encounter, transition_ticket
from app.modules.laboratory.models import ClinicalDocument
from app.modules.patients.models import Patient
from app.modules.studies.models import Study, StudyEvent
from app.repositories.common import get_row, serialize
from app.services.storage import storage

router = APIRouter(tags=["hospital-care"])
Doctor = Annotated[Actor, Depends(require("consultations.write"))]
OrderWriter = Annotated[Actor, Depends(require("orders.write"))]
ResultWriter = Annotated[Actor, Depends(require("results.write"))]
Cashier = Annotated[Actor, Depends(require("billing.write"))]
Pharmacist = Annotated[Actor, Depends(require("pharmacy.write"))]
AdmissionWriter = Annotated[Actor, Depends(require("admissions.write"))]


async def encounter_orders(db: Db, encounter_id: UUID) -> list[DiagnosticOrderItem]:
    return list(await db.scalars(select(DiagnosticOrderItem).join(
        DiagnosticOrder, DiagnosticOrder.id == DiagnosticOrderItem.order_id)
        .where(DiagnosticOrder.encounter_id == encounter_id)))


async def close_consultation_tickets(
    db: Db,
    encounter_id: UUID,
    actor_id: UUID,
    request: Request | None = None,
) -> None:
    open_tickets = list(
        await db.scalars(
            select(QueueTicket)
            .where(
                QueueTicket.encounter_id == encounter_id,
                QueueTicket.queue_kind.in_(["CONSULTATION", "RECONSULTATION"]),
                QueueTicket.status.in_(["WAITING", "CALLED", "IN_SERVICE"]),
            )
            .with_for_update()
        )
    )
    for ticket in open_tickets:
        if ticket.status == "WAITING":
            transition_ticket(db, ticket, "CALLED", actor_id, request)
            transition_ticket(db, ticket, "IN_SERVICE", actor_id, request)
        elif ticket.status == "CALLED":
            transition_ticket(db, ticket, "IN_SERVICE", actor_id, request)
        transition_ticket(db, ticket, "COMPLETED", actor_id, request)
        ticket.service_ended_at = utcnow()


async def ensure_diagnostic_item_access(db: Db, item: DiagnosticOrderItem, actor: Actor) -> ServiceCatalog:
    """Check service category and the operator's active destination-room assignment."""
    service = await get_row(db, ServiceCatalog, item.service_id)
    required_role = {"LAB": "LAB_STAFF", "IMAGING": "IMAGING_STAFF"}.get(service.category)
    if required_role is None or required_role not in actor.roles:
        raise DomainError("DIAGNOSTIC_SERVICE_SCOPE_DENIED", "Your role cannot process this diagnostic service", 403)
    assignments = int(await db.scalar(select(func.count()).select_from(StaffAssignment).where(
        StaffAssignment.user_id == actor.id, StaffAssignment.is_active)) or 0)
    if assignments:
        assignment_id = await db.scalar(select(StaffAssignment.id).where(
            StaffAssignment.user_id == actor.id,
            StaffAssignment.room_id == item.destination_room_id,
            StaffAssignment.is_active,
        ))
        if assignment_id is None:
            raise DomainError("ROOM_NOT_ASSIGNED", "You are not assigned to this diagnostic room", 403)
    return service


async def verify_diagnostic_item(
    db: Db,
    item: DiagnosticOrderItem,
    actor_id: UUID,
    request: Request | None = None,
    verifier_name: str = "",
) -> None:
    item.status = "VERIFIED"; item.verified_by = actor_id; item.verified_at = utcnow()
    if verifier_name:
        item.verified_by_name = verifier_name
    if item.received_by is None:
        item.received_by = actor_id
        item.received_at = utcnow()
        if verifier_name:
            item.received_by_name = verifier_name
    ticket = await db.scalar(select(QueueTicket).where(
        QueueTicket.diagnostic_order_item_id == item.id,
        QueueTicket.status.in_(["WAITING", "CALLED", "IN_SERVICE"])).with_for_update())
    if ticket:
        if ticket.status == "WAITING":
            transition_ticket(db, ticket, "CALLED", actor_id, request)
            transition_ticket(db, ticket, "IN_SERVICE", actor_id, request)
        elif ticket.status == "CALLED":
            transition_ticket(db, ticket, "IN_SERVICE", actor_id, request)
        transition_ticket(db, ticket, "COMPLETED", actor_id, request)
        ticket.service_ended_at = utcnow()
    order = await get_row(db, DiagnosticOrder, item.order_id)
    encounter = await get_row(db, Encounter, order.encounter_id, lock=True)
    all_items = await encounter_orders(db, encounter.id)
    if all(row.status == "VERIFIED" for row in all_items):
        order.status = "COMPLETED"
        if encounter.status in {"WAITING_DIAGNOSTIC", "DIAGNOSTIC_IN_PROGRESS", "RESULTS_PENDING"}:
            if encounter.status == "WAITING_DIAGNOSTIC":
                transition_encounter(db, encounter, "DIAGNOSTIC_IN_PROGRESS", actor_id, request=request)
            transition_encounter(db, encounter, "RESULTS_READY", actor_id, request=request)
            if encounter.room_id:
                room = await get_row(db, Room, encounter.room_id)
                transition_encounter(db, encounter, "WAITING_RECONSULTATION", actor_id, request=request)
                ticket_obj = await room_ticket(db, encounter, room, actor_id, kind="RECONSULTATION")
                db.add(Notification(patient_id=encounter.patient_id, encounter_id=encounter.id,
                                    type="RETURN_TO_DOCTOR", title="Quay lại phòng khám",
                                    message=f"Kết quả đã sẵn sàng. Số thứ tự {ticket_obj.ticket_number}"))
    else:
        if encounter.status == "DIAGNOSTIC_IN_PROGRESS":
            transition_encounter(db, encounter, "RESULTS_PENDING", actor_id, request=request)
    # A doctor-approved Hermes workup becomes locally ready only when every
    # selected item has an application-verified result. This never calls an LLM.
    from app.modules.hermes.workup_handoff import mark_application_results_verified
    await mark_application_results_verified(db, order.id, actor_id)


async def _ensure_attachment_read_access(db: Db, item: DiagnosticOrderItem, actor: Actor) -> None:
    order = await get_row(db, DiagnosticOrder, item.order_id)
    encounter = await get_row(db, Encounter, order.encounter_id)
    if "results.read" in actor.permissions or "consultations.write" in actor.permissions:
        return
    if "results.write" in actor.permissions:
        await ensure_diagnostic_item_access(db, item, actor)
        return
    patient = await db.get(Patient, encounter.patient_id)
    if patient is not None and patient.user_id == actor.id:
        if item.status != "VERIFIED":
            raise DomainError("RESULT_NOT_VERIFIED", "Diagnostic attachment is available after result verification", 403)
        return
    if "PATIENT" in actor.roles:
        raise DomainError("NOT_FOUND", "Attachment not found", 404)
    raise DomainError("FORBIDDEN", "You do not have permission for this action", 403)


@router.post("/encounters/{encounter_id}/decision-support", status_code=201)
async def run_decision_support(encounter_id: UUID, request: Request, db: Db, actor: Doctor) -> dict[str, Any]:
    encounter = await accessible_encounter(db, encounter_id, actor)
    if encounter.status not in {"IN_CONSULTATION", "IN_RECONSULTATION"}:
        raise DomainError("CONSULTATION_NOT_ACTIVE", "Start consultation before requesting suggestions", 409)
    ensure_assigned_doctor(encounter, actor)
    client = clinical_decision_support_client()
    suggestions = await client.suggest(organ_system=encounter.organ_system,
                                       symptoms=encounter.initial_symptoms,
                                       examination=encounter.physical_examination)
    run = ClinicalDecisionRun(encounter_id=encounter.id, requested_by=actor.id,
                              provider=client.name, provider_version=client.version,
                              status="COMPLETED", limitations=client.limitations,
                              input_summary=f"{encounter.organ_system}: {encounter.initial_symptoms[:1000]}")
    db.add(run); await db.flush()
    rows = [DifferentialSuggestion(run_id=run.id, **suggestion.__dict__) for suggestion in suggestions]
    db.add_all(rows); await db.flush()
    record(db, actor.id, "clinical_decision_support.run", "encounter", encounter.id, request=request)
    await db.commit()
    return {"run": serialize(run), "suggestions": [serialize(row) for row in rows]}


@router.get("/encounters/{encounter_id}/decision-support")
async def decision_support_history(encounter_id: UUID, db: Db, actor: Doctor) -> list[dict[str, Any]]:
    await accessible_encounter(db, encounter_id, actor)
    runs = list((await db.scalars(select(ClinicalDecisionRun).where(
        ClinicalDecisionRun.encounter_id == encounter_id).order_by(ClinicalDecisionRun.created_at.desc()))).all())
    run_ids = [r.id for r in runs]
    suggestions_by_run: dict[UUID, list[dict[str, Any]]] = {}
    if run_ids:
        for suggestion in await db.scalars(select(DifferentialSuggestion).where(DifferentialSuggestion.run_id.in_(run_ids))):
            suggestions_by_run.setdefault(suggestion.run_id, []).append(serialize(suggestion))
    return [{"run": serialize(run), "suggestions": suggestions_by_run.get(run.id, [])} for run in runs]


async def place_diagnostic_order(
    db: Db,
    encounter: Encounter,
    payload: OrderInput,
    actor: Actor,
    request: Request | None = None,
) -> tuple[DiagnosticOrder, list[DiagnosticOrderItem]]:
    """Create an order and queue tickets in the caller's transaction."""
    if encounter.status not in {"IN_CONSULTATION", "IN_RECONSULTATION"}:
        raise DomainError("CONSULTATION_NOT_ACTIVE", "Diagnostic orders require an active consultation", 409)
    ensure_assigned_doctor(encounter, actor)
    resolved_items: list[tuple[Any, ServiceCatalog, UUID, str]] = []
    for requested in payload.items:
        service = await get_row(db, ServiceCatalog, requested.service_id)
        if not service.is_active:
            raise DomainError("SERVICE_INACTIVE", "Diagnostic service is inactive", 422)
        expected_room_type = {"LAB": "LAB", "IMAGING": "IMAGING"}.get(service.category)
        if expected_room_type is None:
            raise DomainError("INVALID_DIAGNOSTIC_SERVICE", "Service is not a supported diagnostic category", 422)
        room_id = requested.destination_room_id or service.default_room_id
        if room_id is None:
            raise DomainError("ORDER_DESTINATION_REQUIRED", "Diagnostic service has no destination room", 422)
        resolved_items.append((requested, service, room_id, expected_room_type))

    # Deterministic ascending lock order on destination rooms to eliminate multi-item deadlocks (CRIT-07)
    distinct_room_ids = sorted({r_id for _, _, r_id, _ in resolved_items})
    locked_rooms = {
        r.id: r
        for r in await db.scalars(
            select(Room).where(Room.id.in_(distinct_room_ids)).order_by(Room.id).with_for_update()
        )
    }

    order = DiagnosticOrder(encounter_id=encounter.id, ordered_by=actor.id,
                            ordered_by_name=actor.display_name,
                            reason=payload.reason, status="ORDERED")
    db.add(order); await db.flush()
    items = []
    for requested, service, room_id, expected_room_type in resolved_items:
        room = locked_rooms.get(room_id)
        if room is None:
            raise DomainError("NOT_FOUND", "Resource not found", 404)
        if (not room.is_active or room.room_type != expected_room_type
                or room.department_id != service.default_department_id):
            raise DomainError("INVALID_ORDER_DESTINATION", "Destination room is incompatible with the diagnostic service", 422)
        item = DiagnosticOrderItem(order_id=order.id, service_id=service.id,
                                   destination_room_id=room.id, priority=requested.priority,
                                   notes=requested.notes, status="WAITING")
        db.add(item); await db.flush()
        await room_ticket(db, encounter, room, actor.id, kind=service.category, order_item_id=item.id)
        items.append(item)
    await close_consultation_tickets(db, encounter.id, actor.id, request=request)
    transition_encounter(db, encounter, "ORDERS_PENDING", actor.id, request=request)
    transition_encounter(db, encounter, "WAITING_DIAGNOSTIC", actor.id, request=request)
    order.status = "WAITING"
    record(db, actor.id, "diagnostic_order.create", "diagnostic_order", order.id, request=request)
    return order, items


@router.post("/encounters/{encounter_id}/orders", status_code=201)
async def create_order(encounter_id: UUID, payload: OrderInput, request: Request,
                       db: Db, actor: OrderWriter) -> dict[str, Any]:
    encounter = await accessible_encounter(db, encounter_id, actor, lock=True)
    order, items = await place_diagnostic_order(db, encounter, payload, actor, request)
    await db.commit()
    return {"order": serialize(order), "items": [serialize(item) for item in items]}


@router.get("/diagnostic-orders/queue")
async def diagnostic_queue(db: Db, actor: Annotated[Actor, Depends(require("orders.read"))],
                           category: str | None = None) -> list[dict[str, Any]]:
    allowed_categories: set[str] | None = None
    if "DOCTOR" not in actor.roles:
        allowed_categories = set()
        if "LAB_STAFF" in actor.roles:
            allowed_categories.add("LAB")
        if "IMAGING_STAFF" in actor.roles:
            allowed_categories.add("IMAGING")
        if category and category.upper() not in allowed_categories:
            raise DomainError("DIAGNOSTIC_SERVICE_SCOPE_DENIED", "Your role cannot view this diagnostic queue", 403)
    statement = (select(DiagnosticOrderItem, DiagnosticOrder, Encounter, Patient.full_name, ServiceCatalog, Study, DiagnosticResult)
        .join(DiagnosticOrder, DiagnosticOrder.id == DiagnosticOrderItem.order_id)
        .join(Encounter, Encounter.id == DiagnosticOrder.encounter_id)
        .join(Patient, Patient.id == Encounter.patient_id)
        .join(ServiceCatalog, ServiceCatalog.id == DiagnosticOrderItem.service_id)
        .outerjoin(Study, Study.diagnostic_order_item_id == DiagnosticOrderItem.id)
        .outerjoin(DiagnosticResult, DiagnosticResult.order_item_id == DiagnosticOrderItem.id)
        .where(DiagnosticOrderItem.status.in_(["WAITING", "IN_PROGRESS", "COMPLETED", "VERIFIED"])))
    if category:
        statement = statement.where(ServiceCatalog.category == category.upper())
    elif allowed_categories is not None:
        statement = statement.where(ServiceCatalog.category.in_(allowed_categories or {"__NONE__"}))
    rows = (await db.execute(statement.order_by(DiagnosticOrderItem.created_at))).all()
    return [{**serialize(item), "order": serialize(order), "encounter_code": encounter.code,
             "patient_name": patient_name, "service": serialize(service),
             "study": serialize(study) if study else None,
             "result": serialize(result) if result else None}
            for item, order, encounter, patient_name, service, study, result in rows]


@router.post("/diagnostic-items/{item_id}/start")
async def start_diagnostic(item_id: UUID, request: Request, db: Db, actor: ResultWriter) -> dict[str, Any]:
    item = await get_row(db, DiagnosticOrderItem, item_id, lock=True)
    await ensure_diagnostic_item_access(db, item, actor)
    if item.status != "WAITING":
        raise DomainError("INVALID_ORDER_STATUS", "Only waiting items can start", 409)
    order = await get_row(db, DiagnosticOrder, item.order_id)
    encounter = await get_row(db, Encounter, order.encounter_id, lock=True)
    if encounter.status in {"WAITING_DIAGNOSTIC", "RESULTS_PENDING"}:
        transition_encounter(db, encounter, "DIAGNOSTIC_IN_PROGRESS", actor.id, request=request)
    ticket = await db.scalar(select(QueueTicket).where(
        QueueTicket.diagnostic_order_item_id == item.id,
        QueueTicket.status.in_(["WAITING", "CALLED"])).with_for_update())
    if ticket:
        if ticket.status == "WAITING":
            transition_ticket(db, ticket, "CALLED", actor.id, request)
            ticket.called_at = utcnow()
        transition_ticket(db, ticket, "IN_SERVICE", actor.id, request)
        ticket.service_started_at = utcnow()
    item.status = "IN_PROGRESS"; order.status = "IN_PROGRESS"
    item.received_by = actor.id
    item.received_by_name = actor.display_name
    item.received_at = utcnow()
    record(db, actor.id, "diagnostic_item.start", "diagnostic_order_item", item.id, request=request)
    await db.commit()
    return serialize(item)


@router.post("/diagnostic-items/{item_id}/result")
async def complete_result(item_id: UUID, payload: ResultInput, request: Request,
                          db: Db, actor: ResultWriter) -> dict[str, Any]:
    item = await get_row(db, DiagnosticOrderItem, item_id, lock=True)
    service = await ensure_diagnostic_item_access(db, item, actor)
    if item.status not in {"WAITING", "IN_PROGRESS"}:
        raise DomainError("INVALID_ORDER_STATUS", "Only active diagnostic items can complete", 409)
    existing = await db.scalar(select(DiagnosticResult).where(DiagnosticResult.order_item_id == item.id))
    if existing:
        raise DomainError("RESULT_ALREADY_EXISTS", "Diagnostic result already exists", 409)
    signer = payload.signer_name.strip() or actor.display_name
    result = DiagnosticResult(order_item_id=item.id, entered_by=actor.id,
                              entered_by_name=signer,
                              unit=payload.unit or service.unit,
                              reference_range=payload.reference_range or service.reference_range,
                              value=payload.value, flag=payload.flag, notes=payload.notes)
    db.add(result); await db.flush()
    await verify_diagnostic_item(db, item, actor.id, request=request, verifier_name=signer)
    record(db, actor.id, "diagnostic_item.verify", "diagnostic_result", result.id, request=request)
    await db.commit()
    return serialize(result)


@router.get("/diagnostic-items/{item_id}/attachments")
async def diagnostic_attachments(item_id: UUID, db: Db, actor: CurrentActor) -> list[dict[str, Any]]:
    item = await get_row(db, DiagnosticOrderItem, item_id)
    await _ensure_attachment_read_access(db, item, actor)
    rows = await db.scalars(select(ClinicalDocument).where(
        ClinicalDocument.diagnostic_order_item_id == item_id).order_by(ClinicalDocument.created_at))
    return [serialize(row) for row in rows]


@router.post("/diagnostic-items/{item_id}/attachments", status_code=201)
async def upload_diagnostic_attachment(item_id: UUID, request: Request, db: Db, actor: ResultWriter,
                                       title: Annotated[str, Query(min_length=1, max_length=255)]) -> dict[str, Any]:
    item = await get_row(db, DiagnosticOrderItem, item_id)
    service = await ensure_diagnostic_item_access(db, item, actor)
    if service.category != "LAB":
        raise DomainError("ATTACHMENT_NOT_ALLOWED", "Attachments are supported for laboratory results", 422)
    mime = request.headers.get("content-type", "").split(";")[0].lower()
    signatures = {"application/pdf": (b"%PDF-",), "image/jpeg": (b"\xff\xd8\xff",),
                  "image/png": (b"\x89PNG\r\n\x1a\n",)}
    if mime not in signatures:
        raise DomainError("UNSUPPORTED_MEDIA_TYPE", "Only PDF, JPEG and PNG files are accepted", 415)
    saved = await storage.save(item.id, request.stream())
    committed = False
    try:
        with storage.path(saved.key).open("rb") as stream:
            header = stream.read(8)
        if not any(header.startswith(signature) for signature in signatures[mime]):
            raise DomainError("INVALID_DOCUMENT", "File content does not match its MIME type", 422)
        row = ClinicalDocument(study_id=None, diagnostic_order_item_id=item.id, title=title,
                               storage_key=saved.key, checksum=saved.checksum, size_bytes=saved.size,
                               mime_type=mime, uploaded_by=actor.id)
        db.add(row); await db.flush()
        record(db, actor.id, "diagnostic_attachment.upload", "clinical_document", row.id, request=request)
        await db.commit(); committed = True
        return serialize(row)
    finally:
        if not committed:
            storage.delete(saved.key)


@router.get("/diagnostic-attachments/{document_id}/file")
async def download_diagnostic_attachment(
    document_id: UUID,
    request: Request,
    db: Db,
    actor: CurrentActor,
) -> FileResponse:
    row = await get_row(db, ClinicalDocument, document_id)
    if row.diagnostic_order_item_id is None:
        raise DomainError("NOT_FOUND", "Attachment not found", 404)
    item = await get_row(db, DiagnosticOrderItem, row.diagnostic_order_item_id)
    await _ensure_attachment_read_access(db, item, actor)
    record(db, actor.id, "diagnostic_attachment.download", "clinical_document", row.id, request=request)
    await db.commit()
    return FileResponse(storage.path(row.storage_key), media_type=row.mime_type,
                        filename=row.title, headers={"X-Content-Type-Options": "nosniff"})


@router.post("/diagnostic-items/{item_id}/imaging-study", status_code=201)
async def create_imaging_study(item_id: UUID, request: Request, db: Db,
                               actor: Annotated[Actor, Depends(require("images.write"))]) -> dict[str, Any]:
    item = await get_row(db, DiagnosticOrderItem, item_id, lock=True)
    service = await ensure_diagnostic_item_access(db, item, actor)
    if service.category != "IMAGING":
        raise DomainError("NOT_IMAGING_ORDER", "This diagnostic item is not imaging", 422)
    order = await get_row(db, DiagnosticOrder, item.order_id)
    encounter = await get_row(db, Encounter, order.encounter_id)
    existing = await db.scalar(select(Study).where(Study.diagnostic_order_item_id == item.id))
    if existing:
        return serialize(existing)
    if item.received_by is None:
        item.received_by = actor.id
        item.received_by_name = actor.display_name
        item.received_at = utcnow()
    study = Study(code="S-" + uuid4().hex[:12].upper(), patient_id=encounter.patient_id,
                  encounter_id=encounter.id, diagnostic_order_item_id=item.id,
                  created_by=actor.id,
                  performed_by=actor.id, performed_by_name=actor.display_name, performed_at=utcnow(),
                  description=service.name_vi,
                  modality="CT" if service.code == "CHEST_CT" else "DX",
                  priority=item.priority, status="DRAFT")
    db.add(study); await db.flush()
    from app.modules.clinical.models import ClinicalInformation
    existing_clinical = await db.scalar(select(ClinicalInformation).where(ClinicalInformation.study_id == study.id))
    chief = (encounter.reason_for_visit or order.reason or "").strip()
    history_parts = [part for part in [encounter.initial_symptoms, encounter.physical_examination] if part]
    note_parts = [part for part in [
        f"Sinh hiệu: {encounter.vital_signs}" if encounter.vital_signs else "",
        encounter.initial_notes,
    ] if part]
    if existing_clinical is None and chief:
        db.add(ClinicalInformation(
            study_id=study.id,
            chief_complaint=chief,
            history="\n".join(history_parts),
            notes=item.notes or "\n".join(note_parts),
            updated_by=actor.id,
        ))
    db.add(StudyEvent(study_id=study.id, actor_id=actor.id, from_state="", to_state="DRAFT", reason="Created from imaging order"))
    record(db, actor.id, "study.create_from_order", "study", study.id, study.id, request)
    await db.commit()
    return serialize(study)


@router.post("/encounters/{encounter_id}/diagnosis", status_code=201)
async def finalize_diagnosis(encounter_id: UUID, payload: DiagnosisInput, request: Request,
                             db: Db, actor: Doctor) -> dict[str, Any]:
    encounter = await accessible_encounter(db, encounter_id, actor, lock=True)
    if encounter.status not in {"IN_CONSULTATION", "IN_RECONSULTATION"}:
        raise DomainError("CONSULTATION_NOT_ACTIVE", "Final diagnosis requires an active consultation", 409)
    ensure_assigned_doctor(encounter, actor)
    row = Diagnosis(encounter_id=encounter.id, doctor_id=actor.id, **payload.model_dump(), is_final=True)
    db.add(row); await db.flush()
    transition_encounter(db, encounter, "DIAGNOSED", actor.id, request=request)
    record(db, actor.id, "diagnosis.finalize", "diagnosis", row.id, request=request)
    await db.commit()
    return serialize(row)


@router.post("/encounters/{encounter_id}/treatment", status_code=201)
async def treatment_plan(encounter_id: UUID, payload: TreatmentInput, request: Request,
                         db: Db, actor: Doctor) -> dict[str, Any]:
    encounter = await accessible_encounter(db, encounter_id, actor, lock=True)
    if encounter.status != "DIAGNOSED":
        raise DomainError("DIAGNOSIS_REQUIRED", "Finalize diagnosis before treatment", 409)
    ensure_assigned_doctor(encounter, actor)
    prescription = Prescription(encounter_id=encounter.id, doctor_id=actor.id)
    db.add(prescription); await db.flush()
    for item in payload.prescriptions:
        db.add(PrescriptionItem(prescription_id=prescription.id, **item.model_dump()))
    instruction = CareInstruction(encounter_id=encounter.id, approved_by=actor.id,
                                  **payload.model_dump(exclude={"prescriptions"}))
    db.add(instruction)
    await close_consultation_tickets(db, encounter.id, actor.id, request=request)
    transition_encounter(db, encounter, "TREATMENT_PLANNED", actor.id, request=request)
    transition_encounter(db, encounter, "WAITING_PAYMENT", actor.id, request=request)
    services = (await db.execute(select(ServiceCatalog.name_vi, ServiceCatalog.price)
        .join(DiagnosticOrderItem, DiagnosticOrderItem.service_id == ServiceCatalog.id)
        .join(DiagnosticOrder, DiagnosticOrder.id == DiagnosticOrderItem.order_id)
        .where(DiagnosticOrder.encounter_id == encounter.id))).all()
    total = sum((price for _, price in services), Decimal(0))
    invoice = Invoice(encounter_id=encounter.id, total=total, paid_amount=0, status="PENDING")
    db.add(invoice); await db.flush()
    for name, price in services:
        db.add(InvoiceItem(invoice_id=invoice.id, description=name, quantity=1, unit_price=price))
    billing_room = await db.scalar(select(Room).where(
        Room.room_type == "BILLING", Room.is_active).order_by(Room.code).limit(1))
    if billing_room:
        billing_ticket = await room_ticket(db, encounter, billing_room, actor.id, kind="BILLING")
        payment_message = f"Vui lòng đến {billing_room.name}, số {billing_ticket.ticket_number}"
    else:
        payment_message = "Vui lòng đến quầy thanh toán"
    db.add(Notification(patient_id=encounter.patient_id, encounter_id=encounter.id,
                        type="PAYMENT_REQUIRED", title="Thanh toán", message=payment_message))
    record(db, actor.id, "treatment.create", "prescription", prescription.id, request=request)
    await db.commit()
    return {"prescription": serialize(prescription), "care_instruction": serialize(instruction), "invoice": serialize(invoice)}


@router.get("/billing/queue")
async def billing_queue(
    db: Db,
    actor: Annotated[Actor, Depends(require("billing.read"))],
    include_paid: bool = Query(default=False),
) -> list[dict[str, Any]]:
    statuses = ["PENDING", "PAID"] if include_paid else ["PENDING"]
    rows = (await db.execute(select(Invoice, Encounter, Patient.full_name)
        .join(Encounter, Encounter.id == Invoice.encounter_id)
        .join(Patient, Patient.id == Encounter.patient_id)
        .where(Invoice.status.in_(statuses))
        .order_by(Invoice.created_at.desc() if include_paid else Invoice.created_at)
        .limit(200))).all()
    if not rows:
        return []
    enc_ids = [enc.id for _, enc, _ in rows]
    inv_ids = [inv.id for inv, _, _ in rows]
    ticket_rows = (
        await db.execute(
            select(QueueTicket, Room.name)
            .join(Room, Room.id == QueueTicket.room_id)
            .where(
                QueueTicket.encounter_id.in_(enc_ids),
                QueueTicket.queue_kind == "BILLING",
                QueueTicket.status.in_(["WAITING", "CALLED", "IN_SERVICE"]),
            )
        )
    ).all()
    ticket_by_enc = {
        ticket.encounter_id: {
            "room": room_name,
            "room_id": ticket.room_id,
            "ticket_number": ticket.ticket_number,
            "ticket_id": ticket.id,
            "ticket_status": ticket.status,
        }
        for ticket, room_name in ticket_rows
    }
    items_by_inv: dict[UUID, list[InvoiceItem]] = {}
    for item in await db.scalars(
        select(InvoiceItem).where(InvoiceItem.invoice_id.in_(inv_ids)).order_by(InvoiceItem.created_at)
    ):
        items_by_inv.setdefault(item.invoice_id, []).append(item)

    output = []
    for invoice, encounter, name in rows:
        items = items_by_inv.get(invoice.id, [])
        outstanding = max(Decimal(0), invoice.total - invoice.paid_amount)
        output.append({
            **serialize(invoice),
            "encounter_code": encounter.code,
            "patient_name": name,
            "location": ticket_by_enc.get(encounter.id),
            "outstanding_amount": str(outstanding),
            "items": [{**serialize(item), "amount": str(item.unit_price * item.quantity)} for item in items],
        })
    return output


@router.post("/invoices/{invoice_id}/pay")
async def pay_invoice(invoice_id: UUID, payload: PaymentInput, request: Request,
                      db: Db, actor: Cashier) -> dict[str, Any]:
    invoice = await get_row(db, Invoice, invoice_id, lock=True)
    if invoice.status != "PENDING" or payload.amount != invoice.total:
        raise DomainError("INVALID_PAYMENT", "Payment must equal the pending invoice total", 422)
    encounter = await get_row(db, Encounter, invoice.encounter_id, lock=True)
    active_billing_ticket = await db.scalar(select(QueueTicket).where(
        QueueTicket.encounter_id == encounter.id, QueueTicket.queue_kind == "BILLING",
        QueueTicket.status.in_(["WAITING", "CALLED", "IN_SERVICE"])).with_for_update())
    if active_billing_ticket and active_billing_ticket.status != "IN_SERVICE":
        raise DomainError("PAYMENT_NOT_STARTED", "Call and start payment before confirming", 409)
    invoice.paid_amount = payload.amount; invoice.status = "PAID"; invoice.paid_at = utcnow()
    invoice.cashier_id = actor.id; invoice.cashier_name = actor.display_name
    invoice.payment_method = payload.payment_method; invoice.payment_reference = payload.reference
    invoice.payment_note = payload.note
    transition_encounter(db, encounter, "PAID", actor.id, request=request)
    billing_ticket = await db.scalar(select(QueueTicket).where(
        QueueTicket.encounter_id == encounter.id, QueueTicket.queue_kind == "BILLING",
        QueueTicket.status.in_(["WAITING", "CALLED", "IN_SERVICE"])).with_for_update())
    if billing_ticket:
        if billing_ticket.status == "WAITING":
            transition_ticket(db, billing_ticket, "CALLED", actor.id, request)
            transition_ticket(db, billing_ticket, "IN_SERVICE", actor.id, request)
        elif billing_ticket.status == "CALLED":
            transition_ticket(db, billing_ticket, "IN_SERVICE", actor.id, request)
        transition_ticket(db, billing_ticket, "COMPLETED", actor.id, request)
        billing_ticket.service_ended_at = utcnow()
    prescription = await db.scalar(select(Prescription).where(Prescription.encounter_id == encounter.id))
    if prescription and await db.scalar(select(func.count()).select_from(PrescriptionItem).where(PrescriptionItem.prescription_id == prescription.id)):
        transition_encounter(db, encounter, "PHARMACY_WAITING", actor.id, request=request)
        dispense = PharmacyDispense(prescription_id=prescription.id, status="WAITING")
        db.add(dispense)
        pharmacy_room = await db.scalar(select(Room).where(
            Room.room_type == "PHARMACY", Room.is_active).order_by(Room.code).limit(1))
        if pharmacy_room:
            pharmacy_ticket = await room_ticket(db, encounter, pharmacy_room, actor.id, kind="PHARMACY")
            pharmacy_message = f"Vui lòng đến {pharmacy_room.name}, số {pharmacy_ticket.ticket_number}"
        else:
            pharmacy_message = "Vui lòng đến quầy nhà thuốc"
        db.add(Notification(patient_id=encounter.patient_id, encounter_id=encounter.id,
                            type="PHARMACY_READY", title="Nhận thuốc", message=pharmacy_message))
    else:
        transition_encounter(db, encounter, "COMPLETED", actor.id, request=request)
    record(db, actor.id, "invoice.pay", "invoice", invoice.id, request=request)
    await db.commit()
    return serialize(invoice)


@router.get("/pharmacy/queue")
async def pharmacy_queue(
    db: Db,
    actor: Annotated[Actor, Depends(require("pharmacy.read"))],
    include_dispensed: bool = Query(default=False),
) -> list[dict[str, Any]]:
    statuses = ["WAITING", "PREPARING", "READY", "DISPENSED"] if include_dispensed else ["WAITING", "PREPARING", "READY"]
    rows = (await db.execute(select(PharmacyDispense, Prescription, Encounter, Patient.full_name)
        .join(Prescription, Prescription.id == PharmacyDispense.prescription_id)
        .join(Encounter, Encounter.id == Prescription.encounter_id)
        .join(Patient, Patient.id == Encounter.patient_id)
        .where(PharmacyDispense.status.in_(statuses))
        .order_by(PharmacyDispense.created_at.desc() if include_dispensed else PharmacyDispense.created_at)
        .limit(200))).all()
    if not rows:
        return []
    presc_ids = [presc.id for _, presc, _, _ in rows]
    items_by_presc: dict[UUID, list[dict[str, Any]]] = {}
    for item in await db.scalars(
        select(PrescriptionItem)
        .where(PrescriptionItem.prescription_id.in_(presc_ids))
        .order_by(PrescriptionItem.created_at)
    ):
        items_by_presc.setdefault(item.prescription_id, []).append(serialize(item))
    return [
        {
            **serialize(dispense),
            "encounter_code": encounter.code,
            "patient_name": name,
            "items": items_by_presc.get(prescription.id, []),
        }
        for dispense, prescription, encounter, name in rows
    ]


@router.post("/pharmacy/{dispense_id}/items/{item_id}/dispense")
async def dispense_item(dispense_id: UUID, item_id: UUID, request: Request,
                        db: Db, actor: Pharmacist) -> dict[str, Any]:
    dispense = await get_row(db, PharmacyDispense, dispense_id, lock=True)
    item = await get_row(db, PrescriptionItem, item_id, lock=True)
    if item.prescription_id != dispense.prescription_id:
        raise DomainError("PRESCRIPTION_ITEM_MISMATCH", "Medication is outside this dispense", 422)
    if dispense.status not in {"PREPARING", "READY"}:
        raise DomainError("PHARMACY_NOT_ACTIVE", "Start preparing before confirming medication", 409)
    item.dispensed = True
    record(db, actor.id, "pharmacy.item_dispense", "prescription_item", item.id, request=request)
    await db.commit()
    return serialize(item)


@router.post("/pharmacy/{dispense_id}/{target}")
async def update_dispense(dispense_id: UUID, target: str, request: Request,
                          db: Db, actor: Pharmacist) -> dict[str, Any]:
    dispense = await get_row(db, PharmacyDispense, dispense_id, lock=True)
    transitions = {"WAITING": {"PREPARING"}, "PREPARING": {"READY"}, "READY": {"DISPENSED"}}
    target = target.upper()
    if target not in transitions.get(dispense.status, set()):
        raise DomainError("INVALID_PHARMACY_TRANSITION", "Invalid pharmacy status transition", 409)
    dispense.status = target; dispense.pharmacist_id = actor.id; dispense.pharmacist_name = actor.display_name
    prescription = await get_row(db, Prescription, dispense.prescription_id)
    encounter = await get_row(db, Encounter, prescription.encounter_id, lock=True)
    if target == "READY":
        dispense.ready_at = utcnow()
        db.add(Notification(patient_id=encounter.patient_id, encounter_id=encounter.id,
                            type="PHARMACY_READY", title="Thuốc đã sẵn sàng", message="Vui lòng đến quầy nhận thuốc"))
    if target == "DISPENSED":
        pending_items = int(await db.scalar(select(func.count()).select_from(PrescriptionItem).where(
            PrescriptionItem.prescription_id == prescription.id, ~PrescriptionItem.dispensed)) or 0)
        if pending_items:
            raise DomainError("MEDICATIONS_NOT_CONFIRMED", "Confirm every medication before dispensing", 409)
        dispense.dispensed_at = utcnow()
        pharmacy_ticket = await db.scalar(select(QueueTicket).where(
            QueueTicket.encounter_id == encounter.id, QueueTicket.queue_kind == "PHARMACY",
            QueueTicket.status.in_(["WAITING", "CALLED", "IN_SERVICE"])).with_for_update())
        if pharmacy_ticket:
            if pharmacy_ticket.status == "WAITING":
                transition_ticket(db, pharmacy_ticket, "CALLED", actor.id, request)
                transition_ticket(db, pharmacy_ticket, "IN_SERVICE", actor.id, request)
            elif pharmacy_ticket.status == "CALLED":
                transition_ticket(db, pharmacy_ticket, "IN_SERVICE", actor.id, request)
            transition_ticket(db, pharmacy_ticket, "COMPLETED", actor.id, request)
            pharmacy_ticket.service_ended_at = utcnow()
        transition_encounter(db, encounter, "DISPENSED", actor.id, request=request)
        transition_encounter(db, encounter, "COMPLETED", actor.id, request=request)
    record(db, actor.id, f"pharmacy.{target.lower()}", "pharmacy_dispense", dispense.id, request=request)
    await db.commit()
    return serialize(dispense)


@router.get("/admissions/queue")
async def admissions_queue(
    db: Db,
    actor: Annotated[Actor, Depends(require("admissions.read"))],
    include_discharged: bool = Query(default=False),
) -> list[dict[str, Any]]:
    statuses = ["REQUESTED", "BED_ASSIGNMENT", "ADMITTED", "DISCHARGED"] if include_discharged else ["REQUESTED", "BED_ASSIGNMENT", "ADMITTED"]
    rows = (await db.execute(select(Admission, Encounter, Patient.full_name, Department.name_vi)
        .join(Encounter, Encounter.id == Admission.encounter_id)
        .join(Patient, Patient.id == Encounter.patient_id)
        .join(Department, Department.id == Admission.department_id)
        .where(Admission.status.in_(statuses))
        .order_by(Admission.created_at.desc() if include_discharged else Admission.created_at)
        .limit(200))).all()
    if not rows:
        return []
    dept_ids = list({adm.department_id for adm, _, _, _ in rows})
    beds_by_dept: dict[UUID, list[dict[str, Any]]] = {}
    for bed, room_name, dept_id in (
        await db.execute(
            select(Bed, Room.name, Room.department_id)
            .join(Room, Room.id == Bed.room_id)
            .where(Room.department_id.in_(dept_ids), Bed.is_active, Bed.status == "AVAILABLE")
            .order_by(Room.code, Bed.code)
        )
    ).all():
        beds_by_dept.setdefault(dept_id, []).append({**serialize(bed), "room_name": room_name})
    return [
        {
            **serialize(admission),
            "encounter_code": encounter.code,
            "patient_name": patient_name,
            "department_name": department_name,
            "available_beds": beds_by_dept.get(admission.department_id, []),
        }
        for admission, encounter, patient_name, department_name in rows
    ]


@router.post("/encounters/{encounter_id}/admission", status_code=201)
async def request_admission(encounter_id: UUID, payload: AdmissionInput, request: Request,
                            db: Db, actor: Doctor) -> dict[str, Any]:
    encounter = await accessible_encounter(db, encounter_id, actor, lock=True)
    ensure_assigned_doctor(encounter, actor)
    if encounter.status not in {"IN_CONSULTATION", "IN_RECONSULTATION", "DIAGNOSED", "TREATMENT_PLANNED"}:
        raise DomainError("INVALID_ADMISSION_STATE", "Admission cannot be requested from this state", 409)
    await get_row(db, Department, payload.department_id)
    row = Admission(encounter_id=encounter.id, department_id=payload.department_id,
                    requested_by=actor.id, requested_by_name=actor.display_name, reason=payload.reason)
    db.add(row); await db.flush()
    await close_consultation_tickets(db, encounter.id, actor.id, request=request)
    transition_encounter(db, encounter, "ADMISSION_REQUESTED", actor.id, request=request)
    transition_encounter(db, encounter, "BED_ASSIGNMENT", actor.id, request=request)
    record(db, actor.id, "admission.request", "admission", row.id, request=request)
    await db.commit()
    return serialize(row)


@router.post("/admissions/{admission_id}/assign-bed")
async def assign_bed(admission_id: UUID, payload: BedAssignmentInput, request: Request,
                     db: Db, actor: AdmissionWriter) -> dict[str, Any]:
    admission = await get_row(db, Admission, admission_id, lock=True)
    if admission.status not in {"REQUESTED", "BED_ASSIGNMENT"} or admission.bed_id is not None:
        raise DomainError("ADMISSION_ALREADY_ASSIGNED", "Admission already has a bed or is not awaiting assignment", 409)
    bed = await get_row(db, Bed, payload.bed_id, lock=True)
    if not bed.is_active or bed.status != "AVAILABLE":
        raise DomainError("BED_UNAVAILABLE", "Selected bed is not available", 409)
    room = await get_row(db, Room, bed.room_id)
    if room.department_id != admission.department_id:
        raise DomainError("BED_DEPARTMENT_MISMATCH", "Bed is outside the admission department", 422)
    encounter = await get_row(db, Encounter, admission.encounter_id, lock=True)
    bed.status = "OCCUPIED"; admission.bed_id = bed.id; admission.status = "ADMITTED"
    admission.admitted_by = actor.id
    admission.admitted_by_name = payload.signer_name.strip() or actor.display_name
    admission.admitted_at = utcnow()
    admission.guardian_name = payload.guardian_name.strip()
    admission.guardian_phone = payload.guardian_phone.strip()
    admission.care_level = payload.care_level
    admission.expected_days = payload.expected_days
    admission.admission_notes = payload.admission_notes.strip()
    transition_encounter(db, encounter, "ADMITTED", actor.id, request=request)
    db.add(Notification(patient_id=encounter.patient_id, encounter_id=encounter.id,
                        type="ADMISSION_ASSIGNED", title="Đã xếp giường", message=f"Giường {bed.code}, phòng {room.name}"))
    record(db, actor.id, "admission.assign_bed", "admission", admission.id, request=request)
    await db.commit()
    return serialize(admission)


@router.post("/admissions/{admission_id}/transfer-bed")
async def transfer_bed(admission_id: UUID, payload: BedAssignmentInput, request: Request,
                       db: Db, actor: AdmissionWriter) -> dict[str, Any]:
    admission = await get_row(db, Admission, admission_id, lock=True)
    if admission.status != "ADMITTED" or admission.bed_id is None:
        raise DomainError("ADMISSION_NOT_ACTIVE", "Admission is not active", 409)
    if payload.bed_id == admission.bed_id:
        raise DomainError("BED_UNAVAILABLE", "Selected bed is not available", 409)
    # Deterministic ascending UUID lock order on [old_bed, new_bed] to prevent cross-transfer deadlocks (CRIT-07)
    ordered_bed_ids = sorted([admission.bed_id, payload.bed_id])
    locked_beds = {
        b.id: b
        for b in await db.scalars(
            select(Bed).where(Bed.id.in_(ordered_bed_ids)).order_by(Bed.id).with_for_update()
        )
    }
    old_bed = locked_beds.get(admission.bed_id)
    new_bed = locked_beds.get(payload.bed_id)
    if old_bed is None or new_bed is None:
        raise DomainError("NOT_FOUND", "Resource not found", 404)
    if not new_bed.is_active or new_bed.status != "AVAILABLE":
        raise DomainError("BED_UNAVAILABLE", "Selected bed is not available", 409)
    room = await get_row(db, Room, new_bed.room_id)
    if room.department_id != admission.department_id:
        raise DomainError("BED_DEPARTMENT_MISMATCH", "Bed is outside the admission department", 422)
    old_bed.status = "AVAILABLE"; new_bed.status = "OCCUPIED"; admission.bed_id = new_bed.id
    encounter = await get_row(db, Encounter, admission.encounter_id)
    db.add(Notification(patient_id=encounter.patient_id, encounter_id=encounter.id,
                        type="ADMISSION_ASSIGNED", title="Đã chuyển giường",
                        message=f"Giường {new_bed.code}, phòng {room.name}"))
    record(db, actor.id, "admission.transfer_bed", "admission", admission.id, request=request)
    await db.commit()
    return serialize(admission)


@router.post("/admissions/{admission_id}/discharge")
async def discharge(admission_id: UUID, request: Request, db: Db, actor: AdmissionWriter) -> dict[str, Any]:
    admission = await get_row(db, Admission, admission_id, lock=True)
    if admission.status != "ADMITTED" or admission.bed_id is None:
        raise DomainError("ADMISSION_NOT_ACTIVE", "Admission is not active", 409)
    bed = await get_row(db, Bed, admission.bed_id, lock=True)
    encounter = await get_row(db, Encounter, admission.encounter_id, lock=True)
    bed.status = "AVAILABLE"; admission.status = "DISCHARGED"; admission.discharged_at = utcnow()
    transition_encounter(db, encounter, "COMPLETED", actor.id, reason="Discharged", request=request)
    db.add(Notification(patient_id=encounter.patient_id, encounter_id=encounter.id,
                        type="DISCHARGED", title="Đã hoàn tất xuất viện",
                        message="Ca điều trị nội trú đã hoàn tất."))
    record(db, actor.id, "admission.discharge", "admission", admission.id, request=request)
    await db.commit()
    return serialize(admission)


@router.get("/patient/visits")
async def patient_visits(db: Db, actor: CurrentActor) -> list[dict[str, Any]]:
    patient = await db.scalar(select(Patient).where(Patient.user_id == actor.id))
    if patient is None:
        raise DomainError("NOT_FOUND", "Patient profile not found", 404)
    rows = (
        await db.execute(
            select(Encounter, Department.name_vi)
            .outerjoin(Department, Department.id == Encounter.department_id)
            .where(Encounter.patient_id == patient.id)
            .order_by(Encounter.created_at.desc())
        )
    ).all()
    return [{**serialize(row), "department_name": dept_name or ""} for row, dept_name in rows]
