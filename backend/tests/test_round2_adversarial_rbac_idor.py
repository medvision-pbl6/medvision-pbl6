"""Round 2 Deep Adversarial RBAC, IDOR Red-Team, PR #8 Hermes Security & Input Fuzzing Suite."""

from __future__ import annotations

import asyncio
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.core.errors import DomainError
from app.integrations.canonical_v1 import CANONICAL_CLASSES
from app.modules.auth.models import User
from app.modules.doctor_review.models import DoctorReview
from app.modules.hermes import demo_routes
from app.modules.studies.models import Study
from tests.conftest import TEST_PASSWORD, login
from tests.test_imaging import synthetic_dicom


def _create_user_and_login(
    client: TestClient,
    admin_headers: dict[str, str],
    *,
    prefix: str,
    roles: list[str],
) -> tuple[str, dict[str, str]]:
    email = f"{prefix}-{uuid4().hex[:6]}@example.com"
    created = client.post(
        "/api/v1/admin/users",
        headers=admin_headers,
        json={
            "email": email,
            "display_name": f"User {prefix}",
            "password": TEST_PASSWORD,
            "roles": roles,
        },
    )
    assert created.status_code == 201, created.text
    user_id = created.json()["id"]
    tok = client.post(
        "/api/v1/auth/login",
        headers={"Origin": "http://localhost:5173"},
        json={"email": email, "password": TEST_PASSWORD},
    )
    assert tok.status_code == 200, tok.text
    return user_id, {
        "Authorization": f"Bearer {tok.json()['access_token']}",
        "Origin": "http://localhost:5173",
    }


def test_r2_pr8_hermes_endpoints_rbac_idor_non_dev_and_ssrf(
    client: TestClient,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    staff = login(client, "staff")
    doctor = login(client, "doctor")
    patient1 = login(client, "patient1")
    patient2 = login(client, "patient2")
    receptionist = login(client, "receptionist")
    cashier = login(client, "cashier")
    pharmacist = login(client, "pharmacist")
    lab_staff = login(client, "lab_staff")
    imaging_staff = login(client, "imaging_staff")

    p1 = next(
        row
        for row in client.get("/api/v1/patients?q=DEMO-P001", headers=staff).json()["items"]
        if row["code"] == "DEMO-P001"
    )
    study = client.post(
        "/api/v1/studies",
        headers=imaging_staff,
        json={"patient_id": p1["id"], "description": "SYNTHETIC E2 WEB TEST R2"},
    ).json()
    study_id = study["id"]

    # 1. Anonymous callers MUST receive 401 on every PR #8 Hermes demo & clinical workup endpoint
    for method, path, body in [
        ("GET", f"/api/v1/studies/{study_id}/hermes-demo", None),
        ("GET", f"/api/v1/studies/{study_id}/hermes-demo/workup", None),
        ("POST", f"/api/v1/studies/{study_id}/hermes-demo", {"idempotency_key": str(uuid4())}),
        ("POST", f"/api/v1/studies/{study_id}/hermes-demo/workup/approve", {"codes": ["CBC"]}),
        ("POST", f"/api/v1/studies/{study_id}/hermes-demo/workup/results", {"code": "CBC", "result": "NORMAL"}),
        ("POST", f"/api/v1/studies/{study_id}/hermes-demo/workup/reassess", {"idempotency_key": str(uuid4())}),
        ("POST", f"/api/v1/studies/{study_id}/hermes-demo/workup/reset", None),
        ("GET", f"/api/v1/studies/{study_id}/hermes-workup", None),
        (
            "POST",
            f"/api/v1/studies/{study_id}/hermes-workup/approve",
            {"assessment_id": str(uuid4()), "service_codes": ["CBC"]},
        ),
    ]:
        anon_res = client.request(method, path, json=body)
        assert anon_res.status_code == 401, f"{method} {path} -> {anon_res.status_code}"

    # 2. Every non-DOCTOR role (including ADMIN/STAFF/PATIENT/CASHIER/RECEPTIONIST/PHARMACIST/LAB/IMAGING) MUST be blocked with 403
    admin = login(client, "admin")
    for role_name, headers in [
        ("patient1", patient1),
        ("patient2", patient2),
        ("receptionist", receptionist),
        ("cashier", cashier),
        ("pharmacist", pharmacist),
        ("lab_staff", lab_staff),
        ("imaging_staff", imaging_staff),
        ("staff", staff),
        ("admin", admin),
    ]:
        assert client.get(f"/api/v1/studies/{study_id}/hermes-demo", headers=headers).status_code == 403, role_name
        assert client.get(f"/api/v1/studies/{study_id}/hermes-workup", headers=headers).status_code == 403, role_name
        assert (
            client.post(
                f"/api/v1/studies/{study_id}/hermes-demo",
                headers=headers,
                json={"idempotency_key": str(uuid4())},
            ).status_code
            == 403
        ), role_name
        assert (
            client.post(
                f"/api/v1/studies/{study_id}/hermes-workup/approve",
                headers=headers,
                json={"assessment_id": str(uuid4()), "service_codes": ["CBC"]},
            ).status_code
            == 403
        ), role_name

    # 3. For DOCTOR on a normal non-demo study (or when HERMES_DEMO_STUDY_ID is unset),
    # GET /hermes-demo MUST return 200 {"available": False, "clinical_use_allowed": False} without noisy 404s,
    # whereas POST /hermes-demo MUST still reject with 404 HERMES_SYNTHETIC_DEMO_UNAVAILABLE!
    avail_unconfigured = client.get(f"/api/v1/studies/{study_id}/hermes-demo", headers=doctor)
    assert avail_unconfigured.status_code == 200, avail_unconfigured.text
    assert avail_unconfigured.json() == {"available": False, "clinical_use_allowed": False}

    post_unconfigured = client.post(
        f"/api/v1/studies/{study_id}/hermes-demo",
        headers=doctor,
        json={"idempotency_key": str(uuid4())},
    )
    assert post_unconfigured.status_code == 404

    # 4. Non-development environment MUST disable synthetic demo even when study_id/base_url/token are configured
    monkeypatch.setattr(settings, "APP_ENV", "production")
    monkeypatch.setattr(settings, "HERMES_DEMO_STUDY_ID", study_id)
    monkeypatch.setattr(settings, "HERMES_DEMO_BASE_URL", "http://127.0.0.1:18762")
    monkeypatch.setattr(settings, "HERMES_DEMO_TOKEN_FILE", "/tmp/nonexistent-token")
    avail_prod = client.get(f"/api/v1/studies/{study_id}/hermes-demo", headers=doctor)
    assert avail_prod.status_code == 200
    assert avail_prod.json()["available"] is False
    assert (
        client.post(
            f"/api/v1/studies/{study_id}/hermes-demo",
            headers=doctor,
            json={"idempotency_key": str(uuid4())},
        ).status_code
        == 404
    )
    monkeypatch.setattr(settings, "APP_ENV", "development")

    # 5. SSRF guard on _base_url() MUST block external hosts, cloud metadata IPs, wrong ports, credentials, paths & queries
    for malicious_url in [
        "https://127.0.0.1:18762",
        "http://169.254.169.254:18762",
        "http://evil.internal:18762",
        "http://127.0.0.1:8000",
        "http://user:secret@127.0.0.1:18762",
        "http://127.0.0.1:18762/v1/admin",
        "http://127.0.0.1:18762?redirect=http://evil",
    ]:
        monkeypatch.setattr(settings, "HERMES_DEMO_BASE_URL", malicious_url)
        with pytest.raises(DomainError) as exc_info:
            demo_routes._base_url()
        assert exc_info.value.code == "HERMES_DEMO_ENDPOINT_INVALID"
        assert exc_info.value.status_code == 503

    # Verify non-existent study still returns 404 to DOCTOR on GET /hermes-demo (preserving resource-existence semantics)
    assert client.get(f"/api/v1/studies/{uuid4()}/hermes-demo", headers=doctor).status_code == 404

    # Unused parameter check: confirm real E2 constants match canonical classes length
    assert len(CANONICAL_CLASSES) == 14
    assert test_database_url.startswith("postgresql")


def test_r2_horizontal_idor_across_patients_and_room_assigned_doctors(
    client: TestClient,
    test_database_url: str,
) -> None:
    sfx = uuid4().hex[:6].upper()
    admin = login(client, "admin")
    receptionist = login(client, "receptionist")
    patient1 = login(client, "patient1")
    patient2 = login(client, "patient2")

    floor = client.post(
        "/api/v1/admin/floors", headers=admin, json={"code": f"R2F-{sfx}", "name": f"Tầng {sfx}", "sort_order": 1}
    ).json()
    clinic = client.post(
        "/api/v1/admin/departments",
        headers=admin,
        json={"code": f"R2C-{sfx}", "name_vi": f"Khoa Nội {sfx}", "name_en": f"Clinic {sfx}", "kind": "CLINICAL"},
    ).json()
    lab_dept = client.post(
        "/api/v1/admin/departments",
        headers=admin,
        json={"code": f"R2L-{sfx}", "name_vi": f"Khoa XN {sfx}", "name_en": f"Lab {sfx}", "kind": "DIAGNOSTIC"},
    ).json()
    img_dept = client.post(
        "/api/v1/admin/departments",
        headers=admin,
        json={"code": f"R2I-{sfx}", "name_vi": f"Khoa CĐHA {sfx}", "name_en": f"Imaging {sfx}", "kind": "DIAGNOSTIC"},
    ).json()
    room1 = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={"department_id": clinic["id"], "floor_id": floor["id"], "code": f"R2P1-{sfx}", "name": "PK 1", "room_type": "CONSULTATION"},
    ).json()
    room2 = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={"department_id": clinic["id"], "floor_id": floor["id"], "code": f"R2P2-{sfx}", "name": "PK 2", "room_type": "CONSULTATION"},
    ).json()
    lab_room = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={"department_id": lab_dept["id"], "floor_id": floor["id"], "code": f"R2LB-{sfx}", "name": "XN", "room_type": "LAB"},
    ).json()
    img_room = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={"department_id": img_dept["id"], "floor_id": floor["id"], "code": f"R2IM-{sfx}", "name": "XQ", "room_type": "IMAGING"},
    ).json()
    lab_svc = client.post(
        "/api/v1/admin/services",
        headers=admin,
        json={
            "code": f"R2CBC-{sfx}",
            "name_vi": "Công thức máu",
            "category": "LAB",
            "default_department_id": lab_dept["id"],
            "default_room_id": lab_room["id"],
            "price": "100000.00",
        },
    ).json()
    img_svc = client.post(
        "/api/v1/admin/services",
        headers=admin,
        json={
            "code": f"R2CXR-{sfx}",
            "name_vi": "X-quang ngực",
            "category": "IMAGING",
            "default_department_id": img_dept["id"],
            "default_room_id": img_room["id"],
            "price": "180000.00",
        },
    ).json()

    doc1_id, doc1 = _create_user_and_login(client, admin, prefix="doc-r1", roles=["DOCTOR"])
    doc2_id, doc2 = _create_user_and_login(client, admin, prefix="doc-r2", roles=["DOCTOR"])
    _, lab_op = _create_user_and_login(client, admin, prefix="lab-r2", roles=["LAB_STAFF"])
    _, img_op = _create_user_and_login(client, admin, prefix="img-r2", roles=["IMAGING_STAFF"])

    assert (
        client.post(
            "/api/v1/admin/staff-assignments",
            headers=admin,
            json={"user_id": doc1_id, "department_id": clinic["id"], "room_id": room1["id"]},
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/admin/staff-assignments",
            headers=admin,
            json={"user_id": doc2_id, "department_id": clinic["id"], "room_id": room2["id"]},
        ).status_code
        == 201
    )

    p2 = next(
        row
        for row in client.get("/api/v1/patients?q=DEMO-P002", headers=receptionist).json()["items"]
        if row["code"] == "DEMO-P002"
    )
    checkin_b = client.post(
        "/api/v1/reception/check-in",
        headers=receptionist,
        json={
            "patient_id": p2["id"],
            "reason_for_visit": "Khó thở về đêm",
            "initial_symptoms": "Ho kéo dài",
            "priority": "URGENT",
            "department_id": clinic["id"],
            "room_id": room2["id"],
        },
    )
    assert checkin_b.status_code == 201, checkin_b.text
    enc_b_id = checkin_b.json()["encounter"]["id"]
    ticket_b_id = checkin_b.json()["ticket"]["id"]

    # Horizontal IDOR between room-scoped doctors: DOCTOR_ROOM_1 CANNOT read/call/start Room 2's queue!
    assert client.get(f"/api/v1/queue/rooms/{room2['id']}", headers=doc1).status_code == 403
    assert client.post(f"/api/v1/queue/rooms/{room2['id']}/call-next", headers=doc1).status_code == 403
    assert client.post(f"/api/v1/queue/tickets/{ticket_b_id}/start", headers=doc1).status_code == 403

    # DOCTOR_ROOM_2 legitimately calls & starts consultation on PATIENT_B
    assert client.post(f"/api/v1/queue/rooms/{room2['id']}/call-next", headers=doc2).status_code == 200
    assert client.post(f"/api/v1/queue/tickets/{ticket_b_id}/start", headers=doc2).status_code == 200
    assert (
        client.put(
            f"/api/v1/encounters/{enc_b_id}/consultation",
            headers=doc2,
            json={"initial_symptoms": "Ho đờm", "physical_examination": "Ran ẩm đáy phổi", "organ_system": "RESPIRATORY"},
        ).status_code
        == 200
    )

    # DOCTOR_ROOM_1 CANNOT hijack DOCTOR_ROOM_2's active consultation, CDS, orders, or diagnosis!
    assert (
        client.put(
            f"/api/v1/encounters/{enc_b_id}/consultation",
            headers=doc1,
            json={"initial_symptoms": "Hijack"},
        ).status_code
        == 403
    )
    assert client.post(f"/api/v1/encounters/{enc_b_id}/decision-support", headers=doc1).status_code == 403
    assert (
        client.post(
            f"/api/v1/encounters/{enc_b_id}/orders",
            headers=doc1,
            json={"reason": "Hijack", "items": [{"service_id": lab_svc["id"]}]},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/encounters/{enc_b_id}/diagnosis",
            headers=doc1,
            json={"code": "J18", "name": "Hijack"},
        ).status_code
        == 403
    )

    # DOCTOR_ROOM_2 places Lab + Imaging orders; Lab uploads PDF & verifies; Imaging uploads DICOM & DOCTOR_ROOM_2 releases report
    orders = client.post(
        f"/api/v1/encounters/{enc_b_id}/orders",
        headers=doc2,
        json={
            "reason": "Tầm soát viêm phổi",
            "items": [
                {"service_id": lab_svc["id"], "priority": "URGENT"},
                {"service_id": img_svc["id"], "priority": "EMERGENCY"},
            ],
        },
    ).json()
    lab_item_id = orders["items"][0]["id"]
    img_item_id = orders["items"][1]["id"]

    assert client.post(f"/api/v1/diagnostic-items/{lab_item_id}/start", headers=lab_op).status_code == 200
    doc_b = client.post(
        f"/api/v1/diagnostic-items/{lab_item_id}/attachments?title=patient-b-cbc.pdf",
        headers={**lab_op, "Content-Type": "application/pdf"},
        content=b"%PDF-1.4 confidential patient B lab",
    ).json()
    assert (
        client.post(
            f"/api/v1/diagnostic-items/{lab_item_id}/result",
            headers=lab_op,
            json={"value": "16.4", "unit": "G/L", "flag": "HIGH"},
        ).status_code
        == 200
    )

    study_b = client.post(f"/api/v1/diagnostic-items/{img_item_id}/imaging-study", headers=img_op).json()
    study_b_id = study_b["id"]
    inst_b = client.post(
        f"/api/v1/studies/{study_b_id}/dicom",
        headers={**img_op, "Content-Type": "application/dicom"},
        content=synthetic_dicom(),
    ).json()
    assert client.post(f"/api/v1/studies/{study_b_id}/ingest", headers=img_op).status_code == 200

    async def _assign_doc2_reviewed() -> None:
        eng = create_async_engine(test_database_url, poolclass=NullPool)
        sessions = async_sessionmaker(eng, expire_on_commit=False)
        async with sessions() as db:
            st = await db.get(Study, study_b_id)
            u2 = await db.get(User, doc2_id)
            assert st is not None and u2 is not None
            st.status = "REVIEWED"
            st.assigned_doctor_id = u2.id
            db.add(DoctorReview(study_id=st.id, doctor_id=u2.id, status="COMPLETED"))
            await db.commit()
        await eng.dispose()

    asyncio.run(_assign_doc2_reviewed())

    # DOCTOR_ROOM_1 CANNOT author, sign, or release a report on DOCTOR_ROOM_2's assigned study!
    assert (
        client.post(f"/api/v1/studies/{study_b_id}/reports", headers=doc1, json={"content": "Hijack report"}).status_code
        == 403
    )
    ver_b = client.post(
        f"/api/v1/studies/{study_b_id}/reports",
        headers=doc2,
        json={"content": "Phổi phải có đám mờ thùy dưới."},
    ).json()
    assert (
        client.post(
            f"/api/v1/reports/{ver_b['id']}/sign",
            headers=doc1,
            json={"confirmed": True, "revision": ver_b["revision"]},
        ).status_code
        == 403
    )
    signed_b = client.post(
        f"/api/v1/reports/{ver_b['id']}/sign",
        headers=doc2,
        json={"confirmed": True, "revision": ver_b["revision"]},
    ).json()
    assert (
        client.post(
            f"/api/v1/reports/{ver_b['id']}/release",
            headers=doc1,
            json={"confirmed": True, "revision": signed_b["revision"]},
        ).status_code
        == 403
    )
    released_b = client.post(
        f"/api/v1/reports/{ver_b['id']}/release",
        headers=doc2,
        json={"confirmed": True, "revision": signed_b["revision"]},
    )
    assert released_b.status_code == 200, released_b.text

    notif_b = client.get("/api/v1/patient/today", headers=patient2).json()["notifications"][0]

    # Horizontal IDOR across patients: PATIENT_A (patient1) MUST get 403/404 on EVERY resource of PATIENT_B (patient2)!
    assert client.get(f"/api/v1/encounters/{enc_b_id}", headers=patient1).status_code == 404
    assert client.get(f"/api/v1/diagnostic-items/{lab_item_id}/attachments", headers=patient1).status_code == 404
    assert client.get(f"/api/v1/diagnostic-attachments/{doc_b['id']}/file", headers=patient1).status_code == 404
    assert client.get(f"/api/v1/studies/{study_b_id}", headers=patient1).status_code == 404
    assert client.get(f"/api/v1/studies/{study_b_id}?own=true", headers=patient1).status_code == 404
    assert client.get(f"/api/v1/studies/{study_b_id}/reports", headers=patient1).status_code == 404
    assert client.get(f"/api/v1/reports/released/{ver_b['id']}", headers=patient1).status_code == 404
    assert client.get(f"/api/v1/imaging/instances/{inst_b['id']}/file", headers=patient1).status_code in {403, 404}
    assert client.post(f"/api/v1/notifications/{notif_b['id']}/read", headers=patient1).status_code == 404


def test_r2_vertical_privilege_escalation_and_patient_detail_phi_redaction(
    client: TestClient,
    test_database_url: str,
) -> None:
    sfx = uuid4().hex[:6].upper()
    admin = login(client, "admin")
    staff = login(client, "staff")
    doctor = login(client, "doctor")
    receptionist = login(client, "receptionist")
    cashier = login(client, "cashier")
    pharmacist = login(client, "pharmacist")
    patient1 = login(client, "patient1")
    _, lab_op = _create_user_and_login(client, admin, prefix=f"vlab-{sfx.lower()}", roles=["LAB_STAFF"])
    _, img_op = _create_user_and_login(client, admin, prefix=f"vimg-{sfx.lower()}", roles=["IMAGING_STAFF"])

    p1 = next(
        row
        for row in client.get("/api/v1/patients?q=DEMO-P001", headers=staff).json()["items"]
        if row["code"] == "DEMO-P001"
    )
    assert (
        client.patch(
            f"/api/v1/patients/{p1['id']}",
            headers=receptionist,
            json={
                "full_name": "Demo Patient 1",
                "citizen_id": "048091888999",
                "insurance_number": "DN4480918889991",
                "is_active": True,
            },
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/patients/{p1['id']}/history",
            headers=doctor,
            json={"description": "Tiền sử HIV điều trị ARV nhạy cảm"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/v1/patients/{p1['id']}/medications",
            headers=doctor,
            json={"name": "Tenofovir 300mg", "dose": "1 viên mỗi ngày"},
        ).status_code
        == 201
    )

    # Non-clinical RECEPTIONIST, LAB_STAFF, IMAGING_STAFF calling GET /patients/{id} MUST NOT receive
    # clinical medical_history, medications, or unmasked citizen_id/insurance_number!
    for role_label, headers in [("receptionist", receptionist), ("lab_staff", lab_op), ("imaging_staff", img_op)]:
        detail = client.get(f"/api/v1/patients/{p1['id']}", headers=headers)
        assert detail.status_code == 200, f"{role_label}: {detail.text}"
        payload = detail.json()
        assert "citizen_id" not in payload, role_label
        assert "insurance_number" not in payload, role_label
        assert payload["citizen_id_masked"].endswith("8999"), role_label
        assert payload["medical_history"] == [], role_label
        assert payload["medications"] == [], role_label
        assert "Tiền sử HIV" not in detail.text, role_label

    # CASHIER, PHARMACIST, PATIENT1 MUST get 403 on GET /patients/{id}
    for headers in (cashier, pharmacist, patient1):
        assert client.get(f"/api/v1/patients/{p1['id']}", headers=headers).status_code == 403

    # DOCTOR & clinical STAFF STILL receive full clinical history on GET /patients/{id}
    doc_patient = client.get(f"/api/v1/patients/{p1['id']}", headers=doctor).json()
    assert doc_patient["citizen_id"] == "048091888999"
    assert len(doc_patient["medical_history"]) >= 1

    # Set up active consultation + Lab & Imaging items to verify vertical escalation blocks on clinical writes
    floor = client.post(
        "/api/v1/admin/floors", headers=admin, json={"code": f"VF-{sfx}", "name": "Tầng V", "sort_order": 1}
    ).json()
    clinic = client.post(
        "/api/v1/admin/departments",
        headers=admin,
        json={"code": f"VC-{sfx}", "name_vi": "Khoa V", "kind": "CLINICAL"},
    ).json()
    diag_dept = client.post(
        "/api/v1/admin/departments",
        headers=admin,
        json={"code": f"VD-{sfx}", "name_vi": "Khoa Cận LS", "kind": "DIAGNOSTIC"},
    ).json()
    c_room = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={"department_id": clinic["id"], "floor_id": floor["id"], "code": f"VCR-{sfx}", "name": "PK V", "room_type": "CONSULTATION"},
    ).json()
    l_room = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={"department_id": diag_dept["id"], "floor_id": floor["id"], "code": f"VLR-{sfx}", "name": "XN V", "room_type": "LAB"},
    ).json()
    i_room = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={"department_id": diag_dept["id"], "floor_id": floor["id"], "code": f"VIR-{sfx}", "name": "XQ V", "room_type": "IMAGING"},
    ).json()
    l_svc = client.post(
        "/api/v1/admin/services",
        headers=admin,
        json={"code": f"VL-{sfx}", "name_vi": "CRP", "category": "LAB", "default_department_id": diag_dept["id"], "default_room_id": l_room["id"], "price": "90000.00"},
    ).json()
    i_svc = client.post(
        "/api/v1/admin/services",
        headers=admin,
        json={"code": f"VI-{sfx}", "name_vi": "XQ", "category": "IMAGING", "default_department_id": diag_dept["id"], "default_room_id": i_room["id"], "price": "150000.00"},
    ).json()

    reg = client.post(
        "/api/v1/reception/check-in",
        headers=receptionist,
        json={
            "new_patient": {"full_name": "Trần Kiểm Quyền Dọc", "date_of_birth": "1988-08-08", "sex": "MALE", "phone": "0905666777"},
            "reason_for_visit": "Sốt cao",
            "department_id": clinic["id"],
            "room_id": c_room["id"],
        },
    ).json()
    enc_id = reg["encounter"]["id"]
    t_id = reg["ticket"]["id"]
    client.post(f"/api/v1/queue/rooms/{c_room['id']}/call-next", headers=doctor)
    client.post(f"/api/v1/queue/tickets/{t_id}/start", headers=doctor)
    client.post(f"/api/v1/encounters/{enc_id}/decision-support", headers=doctor)

    for non_doc in (receptionist, cashier, pharmacist, lab_op, img_op, patient1):
        assert client.get(f"/api/v1/encounters/{enc_id}/decision-support", headers=non_doc).status_code == 403
        assert client.post(f"/api/v1/encounters/{enc_id}/decision-support", headers=non_doc).status_code == 403
        assert client.put(f"/api/v1/encounters/{enc_id}/consultation", headers=non_doc, json={"initial_symptoms": "x"}).status_code == 403
        assert (
            client.post(
                f"/api/v1/encounters/{enc_id}/orders",
                headers=non_doc,
                json={"reason": "x", "items": [{"service_id": l_svc["id"]}]},
            ).status_code
            == 403
        )
        assert (
            client.post(f"/api/v1/encounters/{enc_id}/diagnosis", headers=non_doc, json={"code": "A00", "name": "x"}).status_code
            == 403
        )
        assert (
            client.post(f"/api/v1/encounters/{enc_id}/treatment", headers=non_doc, json={"prescriptions": []}).status_code
            == 403
        )

    ord_res = client.post(
        f"/api/v1/encounters/{enc_id}/orders",
        headers=doctor,
        json={"reason": "Cận LS", "items": [{"service_id": l_svc["id"]}, {"service_id": i_svc["id"]}]},
    ).json()
    lab_item = ord_res["items"][0]["id"]
    img_item = ord_res["items"][1]["id"]

    # Cross-category technician isolation: IMAGING_STAFF cannot enter LAB result; LAB_STAFF cannot create IMAGING study
    assert client.post(f"/api/v1/diagnostic-items/{lab_item}/result", headers=img_op, json={"value": "1"}).status_code == 403
    assert client.post(f"/api/v1/diagnostic-items/{img_item}/imaging-study", headers=lab_op).status_code == 403
    assert client.get("/api/v1/diagnostic-orders/queue?category=IMAGING", headers=lab_op).status_code == 403
    assert client.get("/api/v1/diagnostic-orders/queue?category=LAB", headers=img_op).status_code == 403
    assert test_database_url.startswith("postgresql")


def test_r2_session_replay_vietnamese_unicode_sqli_xss_and_numeric_fuzzing(
    client: TestClient,
) -> None:
    admin = login(client, "admin")
    receptionist = login(client, "receptionist")
    origin = {"Origin": "http://localhost:5173"}

    # 1. Refresh-token rotation replay detection & revocation after password change
    email = f"r2-replay-{uuid4().hex[:6]}@example.com"
    client.post(
        "/api/v1/admin/users",
        headers=admin,
        json={"email": email, "display_name": "Replay User", "password": TEST_PASSWORD, "roles": ["DOCTOR"]},
    )
    login_res = client.post("/api/v1/auth/login", headers=origin, json={"email": email, "password": TEST_PASSWORD})
    assert login_res.status_code == 200
    old_refresh = login_res.cookies.get("medvision_refresh")
    assert old_refresh

    # Rotate once -> succeeds and issues new refresh cookie
    rot_res = client.post("/api/v1/auth/refresh", headers=origin, cookies={"medvision_refresh": old_refresh})
    assert rot_res.status_code == 200
    rotated_refresh = rot_res.cookies.get("medvision_refresh")
    assert rotated_refresh and rotated_refresh != old_refresh

    # Replaying old_refresh MUST fail with 401 AND revoke the entire token family (invalidating rotated_refresh too!)
    replay_res = client.post("/api/v1/auth/refresh", headers=origin, cookies={"medvision_refresh": old_refresh})
    assert replay_res.status_code == 401
    family_revoked_res = client.post("/api/v1/auth/refresh", headers=origin, cookies={"medvision_refresh": rotated_refresh})
    assert family_revoked_res.status_code == 401

    # Fresh session B + Session C -> changing password in Session B revokes Session C's refresh token immediately
    sess_b = client.post("/api/v1/auth/login", headers=origin, json={"email": email, "password": TEST_PASSWORD})
    sess_c = client.post("/api/v1/auth/login", headers=origin, json={"email": email, "password": TEST_PASSWORD})
    refresh_c = sess_c.cookies.get("medvision_refresh")
    assert refresh_c
    pw_change = client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {sess_b.json()['access_token']}", **origin},
        json={"current_password": TEST_PASSWORD, "new_password": "New-Strong-Password-2026!"},
    )
    assert pw_change.status_code == 204
    assert client.post("/api/v1/auth/refresh", headers=origin, cookies={"medvision_refresh": refresh_c}).status_code == 401

    # 2. Complex Vietnamese Unicode, SQLi & XSS payloads safely stored/queried without 500 or raw HTML execution
    unicode_xss_name = "Nguyễn Thị Huyền Trân — Đặng Phúc <script>alert(1)</script> '; DROP TABLE patients;--"
    reg = client.post(
        "/api/v1/reception/patients",
        headers=receptionist,
        json={
            "full_name": unicode_xss_name,
            "date_of_birth": "1995-12-31",
            "sex": "FEMALE",
            "phone": "+84 912 345 678",
            "address": "123 Điện Biên Phủ, Quận Thanh Khê, Đà Nẵng <img src=x onerror=alert(1)>",
        },
    )
    assert reg.status_code == 201, reg.text
    assert reg.headers.get("content-type", "").startswith("application/json")
    assert reg.headers.get("x-content-type-options") == "nosniff"
    assert "default-src" in reg.headers.get("content-security-policy", "")
    assert reg.json()["patient"]["full_name"] == unicode_xss_name
    assert reg.json()["patient"]["phone"] == "0912345678"

    sqli_lookup = client.post(
        "/api/v1/patients/lookup",
        headers=receptionist,
        json={"q": "' OR 1=1; DROP TABLE patients; --", "page": 1, "page_size": 20},
    )
    assert sqli_lookup.status_code == 200

    # 3. Boundary validation: oversized strings, malformed CCCD/BHYT/DOB, negative numbers & Numeric(14,2) overflow -> 422 (0 500s!)
    for bad_patient in [
        {"full_name": "X" * 500, "date_of_birth": "1990-01-01"},  # > 150 chars
        {"full_name": "A", "date_of_birth": "1800-01-01"},  # pre-1900 DOB
        {"full_name": "A", "date_of_birth": "2099-01-01"},  # future DOB
        {"full_name": "A", "date_of_birth": "1990-01-01", "citizen_id": "12345"},  # invalid CCCD length
        {"full_name": "A", "date_of_birth": "1990-01-01", "insurance_number": "BAD!@#"},  # invalid BHYT
        {
            "full_name": "A",
            "date_of_birth": "1990-01-01",
            "insurance_valid_from": "2026-12-31",
            "insurance_valid_to": "2026-01-01",
        },
    ]:
        r = client.post("/api/v1/reception/patients", headers=receptionist, json=bad_patient)
        assert r.status_code == 422, f"{bad_patient} -> {r.status_code}"

    # Oversized notes (> 10000 chars) -> 422
    p_id = reg.json()["patient"]["id"]
    assert (
        client.post(
            "/api/v1/encounters",
            headers=receptionist,
            json={"patient_id": p_id, "reason_for_visit": "Khám", "initial_notes": "N" * 12000},
        ).status_code
        == 422
    )

    # Negative price & Numeric(14,2) overflow (> 999,999,999,999.99) -> 422 (never 500 NumericValueOutOfRange!)
    for bad_price in [str(Decimal("-0.01")), "1000000000000.00", "99999999999999999.99"]:
        svc_res = client.post(
            "/api/v1/admin/services",
            headers=admin,
            json={"code": f"FZ-{uuid4().hex[:6]}", "name_vi": "Fuzz Svc", "category": "LAB", "price": bad_price},
        )
        assert svc_res.status_code == 422, f"price={bad_price} -> {svc_res.status_code}"
