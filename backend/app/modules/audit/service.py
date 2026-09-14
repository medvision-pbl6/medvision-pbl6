from uuid import UUID, uuid4

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditLog


def record(db: AsyncSession, actor_id: UUID | None, action: str, resource: str,
           resource_id: UUID | None = None, study_id: UUID | None = None,
           request: Request | None = None) -> None:
    db.add(AuditLog(actor_id=actor_id, action=action, resource=resource,
                    resource_id=resource_id, study_id=study_id,
                    request_id=getattr(request.state, "request_id", uuid4()) if request else uuid4(),
                    safe_metadata={}))
