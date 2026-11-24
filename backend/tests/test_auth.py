from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.errors import DomainError
from app.modules.auth.dependencies import Actor, require
from app.modules.auth.models import User
from app.modules.auth.security import hash_password, verify_password
from tests.conftest import TEST_PASSWORD, login


def test_login_me_logout_revokes_access(client: TestClient) -> None:
    headers = login(client)
    response = client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["roles"] == ["STAFF"]
    assert "password_hash" not in response.text
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_refresh_rotation_and_replay_revoke_family(client: TestClient) -> None:
    login(client, "doctor")
    old = client.cookies.get("medvision_refresh")
    refreshed = client.post("/api/v1/auth/refresh")
    assert refreshed.status_code == 200
    new_access = refreshed.json()["access_token"]
    # Explicitly replay an old cookie; never log it.
    client.cookies.clear()
    client.cookies.set("medvision_refresh", old)
    assert client.post("/api/v1/auth/refresh").status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_access}"}).status_code == 401
    client.cookies.clear()


def test_bad_credentials_and_origin(client: TestClient) -> None:
    response = client.post("/api/v1/auth/login", json={"email": "missing@example.com", "password": "wrong"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"
    assert "request_id" in response.json()
    assert client.post("/api/v1/auth/login", headers={"Origin": "https://attacker.invalid"},
                       json={"email": "staff@example.com", "password": TEST_PASSWORD}).status_code == 403


def test_validation_does_not_echo_password(client: TestClient) -> None:
    response = client.post("/api/v1/auth/login", json={"email": "bad", "password": "sensitive-input"})
    assert response.status_code == 401
    assert "sensitive-input" not in response.text


def test_permission_denial() -> None:
    import asyncio
    actor = Actor(User(id=uuid4()), ["PATIENT"], {"reports.read-own"})
    with pytest.raises(DomainError):
        asyncio.run(require("admin.manage")(actor))  # type: ignore[arg-type]


def test_argon2_hash_and_verify() -> None:
    import asyncio
    encoded = asyncio.run(hash_password(TEST_PASSWORD))
    assert encoded.startswith("$argon2id$")
    assert asyncio.run(verify_password(TEST_PASSWORD, encoded))
    assert not asyncio.run(verify_password("incorrect", encoded))


def test_decode_access_tolerates_minor_clock_skew() -> None:
    from datetime import timedelta

    import jwt

    from app.core.config import settings
    from app.db.base import utcnow
    from app.modules.auth.security import decode_access

    now = utcnow()
    uid, sid = uuid4(), uuid4()
    skewed_token = jwt.encode(
        {
            "sub": str(uid),
            "sid": str(sid),
            "iat": now + timedelta(seconds=2),
            "exp": now + timedelta(minutes=15),
            "iss": "medvision",
            "aud": "medvision-web",
            "type": "access",
        },
        settings.AUTH_SECRET_KEY,
        algorithm="HS256",
    )
    decoded_uid, decoded_sid = decode_access(skewed_token)
    assert decoded_uid == uid and decoded_sid == sid
