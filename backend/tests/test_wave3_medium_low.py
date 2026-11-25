"""Wave 3 TDD tests for Medium and Low findings (MED-01, MED-04, LOW-03, LOW-04)."""
import asyncio
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import Settings
from app.modules.auth.models import User
from app.modules.doctor_review.models import DoctorReview
from app.modules.studies.models import Study
from tests.conftest import login


def test_med01_security_headers_and_sanitized_readiness_503(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 1. Verify standard security headers on API responses
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "Permissions-Policy" in res.headers
    assert "Content-Security-Policy" in res.headers

    # 2. Verify /api/v1/ready does NOT leak raw internal DSN/host exception strings when Redis/DB fails
    import redis.asyncio as redis_async

    class BrokenRedis:
        async def __aenter__(self):  # type: ignore[no-untyped-def]
            raise RuntimeError("Connection refused to internal-secret-redis-node.medvision.local:6379")

        async def __aexit__(self, *args):  # type: ignore[no-untyped-def]
            return False

    monkeypatch.setattr(redis_async, "from_url", lambda *_a, **_kw: BrokenRedis())
    ready_res = client.get("/api/v1/ready")
    assert ready_res.status_code == 503
    assert "internal-secret-redis-node" not in ready_res.text


def test_med04_and_low03_report_release_after_technician_verification_is_idempotent_and_returns_signer_name(
    client: TestClient, test_database_url: str
) -> None:
    sfx = uuid4().hex[:6].upper()
    admin = login(client, "admin")
    receptionist = login(client, "receptionist")
    doctor = login(client, "doctor")
    imaging_staff = login(client, "imaging_staff")

    floor = client.post(
        "/api/v1/admin/floors", headers=admin, json={"code": f"W3F-{sfx}", "name": f"Tầng {sfx}", "sort_order": 1}
    ).json()
    clinic = client.post(
        "/api/v1/admin/departments",
        headers=admin,
        json={"code": f"W3C-{sfx}", "name_vi": f"Khoa Nội {sfx}", "name_en": "Clinic", "kind": "CLINICAL"},
    ).json()
    img_dept = client.post(
        "/api/v1/admin/departments",
        headers=admin,
        json={"code": f"W3I-{sfx}", "name_vi": f"Khoa CĐHA {sfx}", "name_en": "Imaging", "kind": "DIAGNOSTIC"},
    ).json()
    clinic_room = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={"department_id": clinic["id"], "floor_id": floor["id"], "code": f"W3P-{sfx}", "name": "PK W3", "room_type": "CONSULTATION"},
    ).json()
    img_room = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={"department_id": img_dept["id"], "floor_id": floor["id"], "code": f"W3X-{sfx}", "name": "XQ W3", "room_type": "IMAGING"},
    ).json()
    xr_svc = client.post(
        "/api/v1/admin/services",
        headers=admin,
        json={
            "code": f"W3XR-{sfx}",
            "name_vi": f"X-quang W3 {sfx}",
            "category": "IMAGING",
            "default_department_id": img_dept["id"],
            "default_room_id": img_room["id"],
            "price": "150000.00",
        },
    ).json()

    p1 = next(
        row for row in client.post("/api/v1/patients/lookup", headers=receptionist, json={"q": "DEMO-P001"}).json()["items"]
        if row["code"] == "DEMO-P001"
    )
    checkin = client.post(
        "/api/v1/reception/check-in",
        headers=receptionist,
        json={
            "patient_id": p1["id"],
            "reason_for_visit": "Ho sốt",
            "initial_symptoms": "Ho có đờm",
            "priority": "ROUTINE",
            "department_id": clinic["id"],
            "room_id": clinic_room["id"],
        },
    ).json()
    enc_id = checkin["encounter"]["id"]
    client.post(f"/api/v1/queue/rooms/{clinic_room['id']}/call-next", headers=doctor)
    client.post(f"/api/v1/queue/tickets/{checkin['ticket']['id']}/start", headers=doctor)

    order = client.post(
        f"/api/v1/encounters/{enc_id}/orders",
        headers=doctor,
        json={"reason": "Chụp XQ", "items": [{"service_id": xr_svc["id"]}, {"service_id": xr_svc["id"]}]},
    ).json()
    item1_id = order["items"][0]["id"]
    item2_id = order["items"][1]["id"]

    study1 = client.post(f"/api/v1/diagnostic-items/{item1_id}/imaging-study", headers=imaging_staff).json()
    study2 = client.post(f"/api/v1/diagnostic-items/{item2_id}/imaging-study", headers=imaging_staff).json()

    # Complete item 1 via technician result AND start doctor reconsultation early / verify item 2 concurrently
    client.post(f"/api/v1/diagnostic-items/{item1_id}/start", headers=imaging_staff)
    client.post(
        f"/api/v1/diagnostic-items/{item1_id}/result",
        headers=imaging_staff,
        json={"value": "Bình thường", "flag": "NORMAL"},
    )
    client.post(f"/api/v1/diagnostic-items/{item2_id}/start", headers=imaging_staff)
    client.post(
        f"/api/v1/diagnostic-items/{item2_id}/result",
        headers=imaging_staff,
        json={"value": "Đã có kết quả KTV", "flag": "NORMAL"},
    )
    # Start reconsultation so encounter is already IN_RECONSULTATION when radiology report on study2 is released
    re_called = client.post(f"/api/v1/queue/rooms/{clinic_room['id']}/call-next", headers=doctor).json()
    client.post(f"/api/v1/queue/tickets/{re_called['id']}/start", headers=doctor)

    async def _mark_reviewed_and_reset_item_in_progress() -> None:
        eng = create_async_engine(test_database_url, poolclass=NullPool)
        sessions = async_sessionmaker(eng, expire_on_commit=False)
        async with sessions() as db:
            doc = await db.scalar(select(User).where(User.email == "doctor@example.com"))
            for sid in (study1["id"], study2["id"]):
                st = await db.get(Study, sid)
                assert st is not None and doc is not None
                st.status = "REVIEWED"
                st.assigned_doctor_id = doc.id
                db.add(DoctorReview(study_id=st.id, doctor_id=doc.id, status="COMPLETED"))
            # Simulate concurrent race where item1 was still IN_PROGRESS while encounter already moved to IN_RECONSULTATION
            from app.modules.hospital.models import DiagnosticOrderItem

            it1 = await db.get(DiagnosticOrderItem, item1_id)
            assert it1 is not None
            it1.status = "IN_PROGRESS"
            await db.commit()
        await eng.dispose()

    asyncio.run(_mark_reviewed_and_reset_item_in_progress())

    draft = client.post(
        f"/api/v1/studies/{study1['id']}/reports",
        headers=doctor,
        json={"content": "Kết luận X-quang chính thức"},
    ).json()
    signed = client.post(
        f"/api/v1/reports/{draft['id']}/sign",
        headers=doctor,
        json={"confirmed": True, "revision": draft["revision"]},
    )
    assert signed.status_code == 200, signed.text
    # LOW-03: Signer display name must be returned (not just UUID)
    assert signed.json().get("signed_by_name")

    # MED-04: Releasing report while encounter is already IN_RECONSULTATION / WAITING_RECONSULTATION must NOT fail 409!
    released = client.post(
        f"/api/v1/reports/{draft['id']}/release",
        headers=doctor,
        json={"confirmed": True, "revision": signed.json()["revision"]},
    )
    assert released.status_code == 200, released.text

    report_list = client.get(f"/api/v1/studies/{study1['id']}/reports", headers=doctor).json()
    assert report_list["versions"][0]["signed_by_name"]


def test_low04_production_settings_reject_docs_enabled() -> None:
    with pytest.raises(ValueError, match="DOCS_ENABLED|OpenAPI|docs"):
        Settings(
            APP_ENV="production",
            DOCS_ENABLED=True,
            DATABASE_URL="postgresql+psycopg://u:p@localhost:5432/db",
            REDIS_URL="redis://localhost:6379/0",
            AUTH_SECRET_KEY="a" * 48,
            COOKIE_SECURE=True,
            INTEGRATION_MODE="http",
        )
