import logging
from typing import Annotated

import redis.asyncio as redis
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/health")
async def check_health() -> dict[str, str]:
    return {
        "service": "medvision-backend",
        "status": "ok",
        "version": settings.APP_VERSION
    }

@router.get("/ready")
async def check_ready(db: Annotated[AsyncSession, Depends(get_db)]) -> dict[str, str]:
    ready = True
    errors = []

    # Check DB
    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        ready = False
        errors.append("database_unavailable")
        logger.exception("Database readiness check failed")

    # Check Redis
    try:
        async with redis.from_url(settings.REDIS_URL) as r:
            await r.ping()
    except Exception:
        ready = False
        errors.append("cache_unavailable")
        logger.exception("Redis readiness check failed")

    if not ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "SERVICE_UNAVAILABLE", "message": "One or more backing services are unavailable"},
        )
    return {"status": "ready"}
