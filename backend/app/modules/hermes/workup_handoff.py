"""Clinical workup order handoff; LLM reassessment remains provider-gated."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DomainError
from app.db.base import utcnow
from app.modules.audit.service import record
from app.modules.hermes.models import HermesClinicalWorkup, HermesClinicalWorkupTest
from app.modules.hospital.models import (
    DiagnosticOrderItem,
    DiagnosticResult,
    Room,
    ServiceCatalog,
)

EXPECTED_CATEGORY = {
    "CBC": "LAB", "CRP": "LAB", "SPUTUM_CULTURE": "LAB", "ABG": "LAB",
    "CHEST_CT": "IMAGING",
}


async def resolve_catalog_services(db: AsyncSession, codes: list[str]) -> dict[str, ServiceCatalog]:
    """Resolve the exact configured catalog and destination before making an order."""
    if not codes or len(codes) != len(set(codes)) or any(code not in EXPECTED_CATEGORY for code in codes):
        raise DomainError("HERMES_WORKUP_SELECTION_INVALID", "Select distinct proposed services", 422)
    services: dict[str, ServiceCatalog] = {}
    for code in codes:
        service = await db.scalar(select(ServiceCatalog).where(ServiceCatalog.code == code))
        if (service is None or not service.is_active or service.category != EXPECTED_CATEGORY[code]
                or service.default_room_id is None or service.default_department_id is None):
            raise DomainError("HERMES_WORKUP_SERVICE_UNCONFIGURED", "Approved service is not configured", 422)
        room = await db.get(Room, service.default_room_id)
        if (room is None or not room.is_active or room.department_id != service.default_department_id
                or room.room_type != EXPECTED_CATEGORY[code]):
            raise DomainError("HERMES_WORKUP_SERVICE_UNCONFIGURED", "Approved service has no valid destination", 422)
        services[code] = service
    return services


async def mark_application_results_verified(db: AsyncSession, order_id: UUID,
                                            actor_id: UUID) -> bool:
    """Record readiness only; never enqueue Hermes or send result contents."""
    workup = await db.scalar(select(HermesClinicalWorkup).where(
        HermesClinicalWorkup.order_id == order_id).with_for_update())
    if workup is None or workup.status != "ORDERED":
        return False
    tests = list(await db.scalars(select(HermesClinicalWorkupTest).where(
        HermesClinicalWorkupTest.workup_id == workup.id,
        HermesClinicalWorkupTest.status == "ORDERED")))
    if not tests:
        return False
    for test in tests:
        if test.order_item_id is None:
            return False
        item = await db.get(DiagnosticOrderItem, test.order_item_id)
        result = await db.scalar(select(DiagnosticResult).where(
            DiagnosticResult.order_item_id == test.order_item_id))
        if (item is None or item.order_id != order_id or item.status != "VERIFIED"
                or item.verified_by is None or item.verified_at is None or result is None):
            return False
    workup.status = "RESULTS_VERIFIED_APP"
    workup.results_verified_at = utcnow()
    workup.reassessment_state = "BLOCKED_PROVIDER"
    workup.reassessment_requested_at = utcnow()
    record(db, actor_id, "hermes_workup.results_verified_app", "hermes_clinical_workup",
           workup.id, workup.study_id)
    return True
