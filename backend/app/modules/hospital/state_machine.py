from uuid import UUID

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DomainError
from app.modules.audit.service import record
from app.modules.hospital.models import Encounter, EncounterEvent, QueueTicket

TRANSITIONS: dict[str, set[str]] = {
    "REGISTERED": {"INTAKE"},
    "INTAKE": {"ROUTED"},
    "ROUTED": {"WAITING_CONSULTATION"},
    "WAITING_CONSULTATION": {"IN_CONSULTATION"},
    "IN_CONSULTATION": {"ORDERS_PENDING", "DIAGNOSED", "ADMISSION_REQUESTED"},
    "ORDERS_PENDING": {"WAITING_DIAGNOSTIC"},
    "WAITING_DIAGNOSTIC": {"DIAGNOSTIC_IN_PROGRESS"},
    "DIAGNOSTIC_IN_PROGRESS": {"RESULTS_PENDING", "RESULTS_READY"},
    "RESULTS_PENDING": {"DIAGNOSTIC_IN_PROGRESS", "RESULTS_READY"},
    "RESULTS_READY": {"WAITING_RECONSULTATION"},
    "WAITING_RECONSULTATION": {"IN_RECONSULTATION"},
    "IN_RECONSULTATION": {"ORDERS_PENDING", "DIAGNOSED", "ADMISSION_REQUESTED"},
    "DIAGNOSED": {"TREATMENT_PLANNED", "ADMISSION_REQUESTED"},
    "TREATMENT_PLANNED": {"WAITING_PAYMENT", "ADMISSION_REQUESTED"},
    "WAITING_PAYMENT": {"PAID"},
    "PAID": {"PHARMACY_WAITING", "COMPLETED"},
    "PHARMACY_WAITING": {"DISPENSED"},
    "DISPENSED": {"COMPLETED"},
    "ADMISSION_REQUESTED": {"BED_ASSIGNMENT"},
    "BED_ASSIGNMENT": {"ADMITTED"},
    "ADMITTED": {"COMPLETED"},
}

QUEUE_TRANSITIONS = {
    "WAITING": {"CALLED", "SKIPPED", "TRANSFERRED"},
    "CALLED": {"IN_SERVICE", "SKIPPED", "TRANSFERRED"},
    "IN_SERVICE": {"COMPLETED", "TRANSFERRED"},
}


def transition_encounter(db: AsyncSession, encounter: Encounter, target: str, actor_id: UUID | None,
                         *, reason: str = "", request: Request | None = None) -> None:
    if target not in TRANSITIONS.get(encounter.status, set()):
        raise DomainError("INVALID_ENCOUNTER_TRANSITION",
                          f"Cannot transition encounter from {encounter.status} to {target}", 409)
    previous = encounter.status
    encounter.status = target
    db.add(EncounterEvent(encounter_id=encounter.id, actor_id=actor_id,
                          from_state=previous, to_state=target, reason=reason))
    record(db, actor_id, f"encounter.{target.lower()}", "encounter", encounter.id, request=request)


def transition_ticket(db: AsyncSession, ticket: QueueTicket, target: str, actor_id: UUID,
                      request: Request | None = None) -> None:
    if target not in QUEUE_TRANSITIONS.get(ticket.status, set()):
        raise DomainError("INVALID_QUEUE_TRANSITION",
                          f"Cannot transition queue ticket from {ticket.status} to {target}", 409)
    ticket.status = target
    record(db, actor_id, f"queue.{target.lower()}", "queue_ticket", ticket.id, request=request)
