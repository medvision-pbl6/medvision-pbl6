from decimal import Decimal
from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select

from app.core.errors import DomainError
from app.db.base import utcnow
from app.modules.audit.service import record
from app.modules.auth.dependencies import Actor, CurrentActor, Db, require
from app.modules.hospital.models import (
    Admission,
    Bed,
    CareInstruction,
    Department,
    Diagnosis,
    DiagnosticOrder,
    DiagnosticOrderItem,
    DiagnosticResult,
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
)
from app.modules.hospital.routes import accessible_encounter, room_ticket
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
from app.modules.patients.models import Patient
from app.modules.studies.models import Study, StudyEvent
from app.repositories.common import get_row, serialize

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


async def verify_diagnostic_item(db: Db, item: DiagnosticOrderItem, actor_id: UUID, request: Request | None = None) -> None:
    item.status = "VERIFIED"; item.verified_by = actor_id; item.verified_at = utcnow()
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
        if encounter.status == "WAITING_DIAGNOSTIC":
            transition_encounter(db, encounter, "DIAGNOSTIC_IN_PROGRESS", actor_id, request=request)
            transition_encounter(db, encounter, "RESULTS_READY", actor_id, request=request)
        elif encounter.status == "DIAGNOSTIC_IN_PROGRESS" or encounter.status == "RESULTS_PENDING":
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


@router.post("/encounters/{encounter_id}/orders", status_code=201)
async def create_order(encounter_id: UUID, payload: OrderInput, request: Request,
                       db: Db, actor: OrderWriter) -> dict[str, Any]:
    encounter = await accessible_encounter(db, encounter_id, actor, lock=True)
    if encounter.status not in {"IN_CONSULTATION", "IN_RECONSULTATION"}:
        raise DomainError("CONSULTATION_NOT_ACTIVE", "Diagnostic orders require an active consultation", 409)
    order = DiagnosticOrder(encounter_id=encounter.id, ordered_by=actor.id,
                            reason=payload.reason, status="ORDERED")
    db.add(order); await db.flush()
    items = []
    for requested in payload.items:
        service = await get_row(db, ServiceCatalog, requested.service_id)
        room_id = requested.destination_room_id or service.default_room_id
        if room_id is None:
            raise DomainError("ORDER_DESTINATION_REQUIRED", "Diagnostic service has no destination room", 422)
        room = await get_row(db, Room, room_id)
        item = DiagnosticOrderItem(order_id=order.id, service_id=service.id,
                                   destination_room_id=room.id, priority=requested.priority,
                                   notes=requested.notes, status="WAITING")
        db.add(item); await db.flush()
        await room_ticket(db, encounter, room, actor.id, kind=service.category, order_item_id=item.id)
        items.append(item)
    transition_encounter(db, encounter, "ORDERS_PENDING", actor.id, request=request)
    transition_encounter(db, encounter, "WAITING_DIAGNOSTIC", actor.id, request=request)
    order.status = "WAITING"
    record(db, actor.id, "diagnostic_order.create", "diagnostic_order", order.id, request=request)
    await db.commit()
    return {"order": serialize(order), "items": [serialize(item) for item in items]}


@router.get("/diagnostic-orders/queue")
async def diagnostic_queue(db: Db, actor: Annotated[Actor, Depends(require("orders.read"))],
                           category: str | None = None) -> list[dict[str, Any]]:
    statement = (select(DiagnosticOrderItem, DiagnosticOrder, Encounter, Patient.full_name, ServiceCatalog)
        .join(DiagnosticOrder, DiagnosticOrder.id == DiagnosticOrderItem.order_id)
        .join(Encounter, Encounter.id == DiagnosticOrder.encounter_id)
        .join(Patient, Patient.id == Encounter.patient_id)
        .join(ServiceCatalog, ServiceCatalog.id == DiagnosticOrderItem.service_id)
        .where(DiagnosticOrderItem.status.in_(["WAITING", "IN_PROGRESS", "COMPLETED"])))
    if category:
        statement = statement.where(ServiceCatalog.category == category)
    rows = (await db.execute(statement.order_by(DiagnosticOrderItem.created_at))).all()
    return [{**serialize(item), "order": serialize(order), "encounter_code": encounter.code,
             "patient_name": patient_name, "service": serialize(service)}
            for item, order, encounter, patient_name, service in rows]


@router.post("/diagnostic-items/{item_id}/start")
async def start_diagnostic(item_id: UUID, request: Request, db: Db, actor: ResultWriter) -> dict[str, Any]:
    item = await get_row(db, DiagnosticOrderItem, item_id, lock=True)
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
    record(db, actor.id, "diagnostic_item.start", "diagnostic_order_item", item.id, request=request)
    await db.commit()
    return serialize(item)


@router.post("/diagnostic-items/{item_id}/result")
async def complete_result(item_id: UUID, payload: ResultInput, request: Request,
                          db: Db, actor: ResultWriter) -> dict[str, Any]:
    item = await get_row(db, DiagnosticOrderItem, item_id, lock=True)
    if item.status not in {"WAITING", "IN_PROGRESS"}:
        raise DomainError("INVALID_ORDER_STATUS", "Only active diagnostic items can complete", 409)
    existing = await db.scalar(select(DiagnosticResult).where(DiagnosticResult.order_item_id == item.id))
    if existing:
        raise DomainError("RESULT_ALREADY_EXISTS", "Diagnostic result already exists", 409)
    service = await get_row(db, ServiceCatalog, item.service_id)
    result = DiagnosticResult(order_item_id=item.id, entered_by=actor.id,
                              unit=payload.unit or service.unit,
                              reference_range=payload.reference_range or service.reference_range,
                              value=payload.value, flag=payload.flag, notes=payload.notes)
    db.add(result); await db.flush()
    await verify_diagnostic_item(db, item, actor.id, request=request)
    record(db, actor.id, "diagnostic_item.verify", "diagnostic_result", result.id, request=request)
    await db.commit()
    return serialize(result)


@router.post("/diagnostic-items/{item_id}/imaging-study", status_code=201)
async def create_imaging_study(item_id: UUID, request: Request, db: Db,
                               actor: Annotated[Actor, Depends(require("images.write"))]) -> dict[str, Any]:
    item = await get_row(db, DiagnosticOrderItem, item_id, lock=True)
    service = await get_row(db, ServiceCatalog, item.service_id)
    if service.category != "IMAGING":
        raise DomainError("NOT_IMAGING_ORDER", "This diagnostic item is not imaging", 422)
    order = await get_row(db, DiagnosticOrder, item.order_id)
    encounter = await get_row(db, Encounter, order.encounter_id)
    existing = await db.scalar(select(Study).where(Study.diagnostic_order_item_id == item.id))
    if existing:
        return serialize(existing)
    study = Study(code="S-" + uuid4().hex[:12].upper(), patient_id=encounter.patient_id,
                  encounter_id=encounter.id, diagnostic_order_item_id=item.id,
                  created_by=actor.id, description=service.name_vi,
                  modality="DX", priority=item.priority, status="DRAFT")
    db.add(study); await db.flush()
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
    prescription = Prescription(encounter_id=encounter.id, doctor_id=actor.id)
    db.add(prescription); await db.flush()
    for item in payload.prescriptions:
        db.add(PrescriptionItem(prescription_id=prescription.id, **item.model_dump()))
    instruction = CareInstruction(encounter_id=encounter.id, approved_by=actor.id,
                                  **payload.model_dump(exclude={"prescriptions"}))
    db.add(instruction)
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
async def billing_queue(db: Db, actor: Annotated[Actor, Depends(require("billing.read"))]) -> list[dict[str, Any]]:
    rows = (await db.execute(select(Invoice, Encounter, Patient.full_name)
        .join(Encounter, Encounter.id == Invoice.encounter_id)
        .join(Patient, Patient.id == Encounter.patient_id)
        .where(Invoice.status == "PENDING").order_by(Invoice.created_at))).all()
    return [{**serialize(invoice), "encounter_code": encounter.code, "patient_name": name}
            for invoice, encounter, name in rows]


@router.post("/invoices/{invoice_id}/pay")
async def pay_invoice(invoice_id: UUID, payload: PaymentInput, request: Request,
                      db: Db, actor: Cashier) -> dict[str, Any]:
    invoice = await get_row(db, Invoice, invoice_id, lock=True)
    if invoice.status != "PENDING" or payload.amount < invoice.total:
        raise DomainError("INVALID_PAYMENT", "Payment must cover the pending invoice total", 422)
    encounter = await get_row(db, Encounter, invoice.encounter_id, lock=True)
    invoice.paid_amount = payload.amount; invoice.status = "PAID"; invoice.paid_at = utcnow(); invoice.cashier_id = actor.id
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
async def pharmacy_queue(db: Db, actor: Annotated[Actor, Depends(require("pharmacy.read"))]) -> list[dict[str, Any]]:
    rows = (await db.execute(select(PharmacyDispense, Prescription, Encounter, Patient.full_name)
        .join(Prescription, Prescription.id == PharmacyDispense.prescription_id)
        .join(Encounter, Encounter.id == Prescription.encounter_id)
        .join(Patient, Patient.id == Encounter.patient_id)
        .where(PharmacyDispense.status.in_(["WAITING", "PREPARING", "READY"]))
        .order_by(PharmacyDispense.created_at))).all()
    output = []
    for dispense, prescription, encounter, name in rows:
        items = await db.scalars(select(PrescriptionItem).where(
            PrescriptionItem.prescription_id == prescription.id).order_by(PrescriptionItem.created_at))
        output.append({**serialize(dispense), "encounter_code": encounter.code,
                       "patient_name": name, "items": [serialize(item) for item in items]})
    return output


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
    dispense.status = target; dispense.pharmacist_id = actor.id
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
async def admissions_queue(db: Db, actor: Annotated[Actor, Depends(require("admissions.read"))]) -> list[dict[str, Any]]:
    rows = (await db.execute(select(Admission, Encounter, Patient.full_name, Department.name_vi)
        .join(Encounter, Encounter.id == Admission.encounter_id)
        .join(Patient, Patient.id == Encounter.patient_id)
        .join(Department, Department.id == Admission.department_id)
        .where(Admission.status.in_(["REQUESTED", "BED_ASSIGNMENT"]))
        .order_by(Admission.created_at))).all()
    output = []
    for admission, encounter, patient_name, department_name in rows:
        beds = (await db.execute(select(Bed, Room.name)
            .join(Room, Room.id == Bed.room_id)
            .where(Room.department_id == admission.department_id,
                   Bed.is_active, Bed.status == "AVAILABLE")
            .order_by(Room.code, Bed.code))).all()
        output.append({**serialize(admission), "encounter_code": encounter.code,
                       "patient_name": patient_name, "department_name": department_name,
                       "available_beds": [{**serialize(bed), "room_name": room_name}
                                          for bed, room_name in beds]})
    return output

@router.post("/encounters/{encounter_id}/admission", status_code=201)
async def request_admission(encounter_id: UUID, payload: AdmissionInput, request: Request,
                            db: Db, actor: Doctor) -> dict[str, Any]:
    encounter = await accessible_encounter(db, encounter_id, actor, lock=True)
    if encounter.status not in {"IN_CONSULTATION", "IN_RECONSULTATION", "DIAGNOSED", "TREATMENT_PLANNED"}:
        raise DomainError("INVALID_ADMISSION_STATE", "Admission cannot be requested from this state", 409)
    await get_row(db, Department, payload.department_id)
    row = Admission(encounter_id=encounter.id, department_id=payload.department_id,
                    requested_by=actor.id, reason=payload.reason)
    db.add(row); await db.flush()
    transition_encounter(db, encounter, "ADMISSION_REQUESTED", actor.id, request=request)
    transition_encounter(db, encounter, "BED_ASSIGNMENT", actor.id, request=request)
    record(db, actor.id, "admission.request", "admission", row.id, request=request)
    await db.commit()
    return serialize(row)


@router.post("/admissions/{admission_id}/assign-bed")
async def assign_bed(admission_id: UUID, payload: BedAssignmentInput, request: Request,
                     db: Db, actor: AdmissionWriter) -> dict[str, Any]:
    admission = await get_row(db, Admission, admission_id, lock=True)
    bed = await get_row(db, Bed, payload.bed_id, lock=True)
    if not bed.is_active or bed.status != "AVAILABLE":
        raise DomainError("BED_UNAVAILABLE", "Selected bed is not available", 409)
    room = await get_row(db, Room, bed.room_id)
    if room.department_id != admission.department_id:
        raise DomainError("BED_DEPARTMENT_MISMATCH", "Bed is outside the admission department", 422)
    encounter = await get_row(db, Encounter, admission.encounter_id, lock=True)
    bed.status = "OCCUPIED"; admission.bed_id = bed.id; admission.status = "ADMITTED"
    transition_encounter(db, encounter, "ADMITTED", actor.id, request=request)
    db.add(Notification(patient_id=encounter.patient_id, encounter_id=encounter.id,
                        type="ADMISSION_ASSIGNED", title="Đã xếp giường", message=f"Giường {bed.code}, phòng {room.name}"))
    record(db, actor.id, "admission.assign_bed", "admission", admission.id, request=request)
    await db.commit()
    return serialize(admission)


@router.get("/patient/visits")
async def patient_visits(db: Db, actor: CurrentActor) -> list[dict[str, Any]]:
    patient = await db.scalar(select(Patient).where(Patient.user_id == actor.id))
    if patient is None:
        raise DomainError("NOT_FOUND", "Patient profile not found", 404)
    return [serialize(row) for row in await db.scalars(select(Encounter).where(
        Encounter.patient_id == patient.id).order_by(Encounter.created_at.desc()))]
