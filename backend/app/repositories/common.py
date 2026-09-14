from typing import Any
from uuid import UUID

from fastapi.encoders import jsonable_encoder
from sqlalchemy import inspect, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DomainError
from app.db.base import Base


def serialize(row: Base) -> dict[str, Any]:
    hidden = {"password_hash", "refresh_digest", "storage_key"}
    return jsonable_encoder({c.key: getattr(row, c.key) for c in inspect(type(row)).columns if c.key not in hidden})


async def get_row[T: Base](db: AsyncSession, model: type[T], resource_id: UUID, lock: bool = False) -> T:
    statement = select(model).where(model.id == resource_id)
    if lock:
        statement = statement.with_for_update()
    row = await db.scalar(statement)
    if row is None:
        raise DomainError("NOT_FOUND", "Resource not found", 404)
    return row
