"""Integration tests use a unique disposable database, never the dev database."""
import asyncio
import os
import subprocess
from collections.abc import AsyncIterator, Iterator
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.db.session import get_db
from app.main import app
from app.modules.auth.seed import seed

TEST_PASSWORD = "Test-only-password-2026!"


@pytest.fixture(scope="session")
def test_database_url() -> Iterator[str]:
    if settings.APP_ENV != "development":
        pytest.fail("Integration tests require the development environment")
    base = make_url(settings.DATABASE_URL)
    name = "medvision_test_" + uuid4().hex[:12]
    admin_url = base.set(drivername="postgresql", database="postgres").render_as_string(hide_password=False)
    test_url = base.set(database=name).render_as_string(hide_password=False)
    with psycopg.connect(admin_url, autocommit=True) as connection:
        connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    try:
        subprocess.run(["alembic", "upgrade", "head"],
                       env={**os.environ, "DATABASE_URL": test_url}, check=True, capture_output=True)
        yield test_url
    finally:
        assert name.startswith("medvision_test_")
        with psycopg.connect(admin_url, autocommit=True) as connection:
            connection.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))


@pytest.fixture
def client(test_database_url: str) -> Iterator[TestClient]:
    engine = create_async_engine(test_database_url, poolclass=NullPool)
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def initialize() -> None:
        async with sessions() as db:
            await seed(db, TEST_PASSWORD)
    asyncio.run(initialize())

    async def override_db() -> AsyncIterator[AsyncSession]:
        async with sessions() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    with TestClient(app, headers={"Origin": "http://localhost:5173"}, client=("tests-" + uuid4().hex, 50000)) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def login(client: TestClient, role: str = "staff") -> dict[str, str]:
    response = client.post("/api/v1/auth/login", json={
        "email": f"{role}@example.com", "password": TEST_PASSWORD,
    })
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture(autouse=True)
def isolate_integration_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "AI_PROVIDER", None)
    monkeypatch.setattr(settings, "HERMES_PROVIDER", None)
