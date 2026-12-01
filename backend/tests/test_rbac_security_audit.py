"""Comprehensive Phase 2-5 RBAC, Data-Minimization, Queue-Scope & Anti-IDOR Regression Suite."""
import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.modules.auth.models import Permission, Role, RolePermission
from app.modules.auth.seed import ROLE_GRANTS, seed
from app.modules.hospital.seed import seed as seed_hospital
from app.workers import tasks
from tests.conftest import TEST_PASSWORD, login
from tests.test_imaging import synthetic_dicom
from tests.test_integrations import consume

EXPECTED_COUNTS = {
    "ADMIN": 3,
    "DOCTOR": 16,
    "RECEPTIONIST": 6,
    "STAFF": 3,
    "CASHIER": 4,
    "PHARMACIST": 3,
    "LAB_STAFF": 6,
    "IMAGING_STAFF": 12,
    "INPATIENT_STAFF": 6,
    "PATIENT": 4,
}


def seed_catalog(database_url: str) -> None:
    async def _run() -> None:
        engine = create_async_engine(database_url, poolclass=NullPool)
        try:
            async with async_sessionmaker(engine, expire_on_commit=False)() as db:
                await seed_hospital(db)
        finally:
            await engine.dispose()

    asyncio.run(_run())


def test_seed_idempotency_revokes_stale_permissions_and_live_tokens(
    client: TestClient, test_database_url: str
) -> None:
    # 1. Inject legacy over-privileged RolePermission rows into DB to simulate pre-upgrade state
    async def _inject_stale() -> None:
        engine = create_async_engine(test_database_url, poolclass=NullPool)
        try:
            async with async_sessionmaker(engine, expire_on_commit=False)() as db:
                admin_role = await db.scalar(select(Role).where(Role.name == "ADMIN"))
                staff_role = await db.scalar(select(Role).where(Role.name == "STAFF"))
                cashier_role = await db.scalar(select(Role).where(Role.name == "CASHIER"))
                assert admin_role and staff_role and cashier_role
                for role_obj, code in [
                    (admin_role, "consultations.write"),
                    (admin_role, "patients.read"),
                    (staff_role, "studies.write"),
                    (cashier_role, "queues.read"),
                ]:
                    perm = await db.scalar(select(Permission).where(Permission.code == code))
                    assert perm is not None
                    exists = await db.scalar(
                        select(RolePermission).where(
                            RolePermission.role_id == role_obj.id,
                            RolePermission.permission_id == perm.id,
                        )
                    )
                    if exists is None:
                        db.add(RolePermission(role_id=role_obj.id, permission_id=perm.id))
                await db.commit()
        finally:
            await engine.dispose()

    asyncio.run(_inject_stale())

    # Issue tokens BEFORE re-running seed()
    admin_pre_token = login(client, "admin")
    staff_pre_token = login(client, "staff")
    assert client.get("/api/v1/patients", headers=admin_pre_token).status_code == 200

    # 2. Run seed() 3 times consecutively -> must revoke stale rows & produce zero duplicates
    async def _reseed_thrice() -> dict[str, set[str]]:
        engine = create_async_engine(test_database_url, poolclass=NullPool)
        try:
            async with async_sessionmaker(engine, expire_on_commit=False)() as db:
                for _ in range(3):
                    await seed(db, TEST_PASSWORD)
                db_matrix: dict[str, set[str]] = {}
                for role_obj in await db.scalars(select(Role)):
                    codes = set(
                        await db.scalars(
                            select(Permission.code)
                            .join(RolePermission, RolePermission.permission_id == Permission.id)
                            .where(RolePermission.role_id == role_obj.id)
                        )
                    )
                    db_matrix[role_obj.name] = codes
                return db_matrix
        finally:
            await engine.dispose()

    db_matrix = asyncio.run(_reseed_thrice())
    assert {k: len(v) for k, v in db_matrix.items()} == EXPECTED_COUNTS
    assert db_matrix == ROLE_GRANTS
    assert len(set.union(*db_matrix.values())) == 35

    # 3. Pre-issued tokens immediately lose revoked permissions without requiring logout
    assert client.get("/api/v1/patients", headers=admin_pre_token).status_code == 403
    assert client.get("/api/v1/studies", headers=staff_pre_token).status_code == 403


def test_ten_roles_api_security_redaction_and_queue_isolation(
    client: TestClient, test_database_url: str, tmp_path, monkeypatch
) -> None:
    from app.modules.imaging import routes as imaging_routes
    from app.services.storage import LocalStorage

    local = LocalStorage(str(tmp_path))
    monkeypatch.setattr(imaging_routes, "storage", local)
    monkeypatch.setattr(tasks, "storage", local)
    monkeypatch.setattr(settings, "INTEGRATION_MODE", "mock")
    seed_catalog(test_database_url)

    admin = login(client, "admin")
    receptionist = login(client, "receptionist")
    staff = login(client, "staff")
    doctor = login(client, "doctor")
    lab_staff = login(client, "lab_staff")
    imaging_staff = login(client, "imaging_staff")
    cashier = login(client, "cashier")
    pharmacist = login(client, "pharmacist")
    inpatient_staff = login(client, "inpatient_staff")
    patient2 = login(client, "patient2")

    # Unauthenticated & Expired token checks -> 401
    assert client.get("/api/v1/patients").status_code == 401
    expired_jwt = jwt.encode(
        {
            "sub": str(uuid4()),
            "sid": str(uuid4()),
            "iat": datetime.now(UTC) - timedelta(hours=2),
            "exp": datetime.now(UTC) - timedelta(hours=1),
            "iss": "medvision",
            "aud": "medvision-web",
            "type": "access",
        },
        settings.AUTH_SECRET_KEY,
        algorithm="HS256",
    )
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_jwt}"}).status_code == 401

    # Add second consultation room K02 for valid queue transfer testing
    depts = client.get("/api/v1/hospital/departments", headers=admin).json()
    floors = client.get("/api/v1/hospital/floors", headers=admin).json()
    gen_dept = next(d for d in depts if d["code"] == "GENERAL")
    inpatient_dept = next(d for d in depts if d["code"] == "INPATIENT")
    room_k01 = next(r for r in gen_dept["rooms"] if r["code"] == "K01")
    room_k02 = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={
            "department_id": gen_dept["id"],
            "floor_id": floors[0]["id"],
            "code": "K02-" + uuid4().hex[:4].upper(),
            "name": "Phòng khám 02 Audit",
            "room_type": "CONSULTATION",
        },
    ).json()
    all_rooms = [r for d in client.get("/api/v1/hospital/departments", headers=staff).json() for r in d["rooms"]]
    room_lab = next(r for r in all_rooms if r["code"] == "XN01")
    room_ward = next(r for r in all_rooms if r["code"] == "NT-A")
    lab_user = next(
        u for u in client.get("/api/v1/admin/users?q=lab_staff", headers=admin).json()["items"]
        if u["email"] == "lab_staff@example.com"
    )
    assert (
        client.post(
            "/api/v1/admin/staff-assignments",
            headers=admin,
            json={
                "user_id": lab_user["id"],
                "department_id": room_lab["department_id"],
                "room_id": room_lab["id"],
                "role_context": "LAB",
            },
        ).status_code
        == 201
    )

    # RECEPTIONIST registers patient + creates encounter
    reg = client.post(
        "/api/v1/reception/patients",
        headers=receptionist,
        json={
            "full_name": "Nguyễn Kiểm Toán RBAC",
            "date_of_birth": "1993-06-15",
            "sex": "MALE",
            "phone": "0912345678",
            "citizen_id": "048093009988",
            "insurance_number": "DN4790099887766",
            "address": "Đà Nẵng",
        },
    )
    assert reg.status_code == 201, reg.text
    pt = reg.json()["patient"]
    pt_username = reg.json()["username"]
    pt_temp_pw = reg.json()["temporary_password"]

    # First-login password change enforcement for new PATIENT
    pt_login = client.post("/api/v1/auth/login", json={"email": pt_username, "password": pt_temp_pw})
    assert pt_login.status_code == 200
    pt_temp_headers = {"Authorization": f"Bearer {pt_login.json()['access_token']}"}
    assert client.get("/api/v1/patient/today", headers=pt_temp_headers).status_code == 403
    new_pt_pw = "Safe-Patient-Pass-2026!"
    assert (
        client.post(
            "/api/v1/auth/change-password",
            headers=pt_temp_headers,
            json={"current_password": pt_temp_pw, "new_password": new_pt_pw},
        ).status_code
        == 204
    )
    pt_headers = {
        "Authorization": f"Bearer {client.post('/api/v1/auth/login', json={'email': pt_username, 'password': new_pt_pw}).json()['access_token']}"
    }

    # PII masking & history write separation on /patients*
    search_items = client.get("/api/v1/patients?q=048093009988", headers=staff).json()["items"]
    assert len(search_items) == 1
    assert "citizen_id" not in search_items[0] and "insurance_number" not in search_items[0]
    assert search_items[0]["citizen_id_masked"].endswith("9988")
    assert search_items[0]["insurance_number_masked"].endswith("7766")

    assert client.get(f"/api/v1/patients/{pt['id']}", headers=staff).status_code == 403
    rec_pt_detail = client.get(f"/api/v1/patients/{pt['id']}", headers=receptionist)
    assert rec_pt_detail.status_code == 200
    assert "citizen_id" not in rec_pt_detail.json() and rec_pt_detail.json()["medical_history"] == []

    # IMAGING_STAFF & RECEPTIONIST blocked from master medical history/medications; DOCTOR allowed
    for denied_actor in (receptionist, imaging_staff, staff, cashier, admin):
        assert (
            client.post(
                f"/api/v1/patients/{pt['id']}/history",
                headers=denied_actor,
                json={"description": "Unauthorized history"},
            ).status_code
            == 403
        )
        assert (
            client.post(
                f"/api/v1/patients/{pt['id']}/medications",
                headers=denied_actor,
                json={"name": "Metformin", "dose": "500mg"},
            ).status_code
            == 403
        )
    assert (
        client.post(
            f"/api/v1/patients/{pt['id']}/history",
            headers=doctor,
            json={"description": "Tăng huyết áp độ 1"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/v1/patients/{pt['id']}/medications",
            headers=doctor,
            json={"name": "Amlodipin", "dose": "5mg"},
        ).status_code
        == 201
    )

    # Create Encounter + validate intake room_type guard
    enc = client.post(
        "/api/v1/encounters",
        headers=receptionist,
        json={
            "patient_id": pt["id"],
            "reason_for_visit": "Đau ngực khó thở",
            "initial_symptoms": "Đau âm ỉ vùng ngực trái",
            "symptom_duration": "3 ngày",
            "initial_notes": "Ghi chú tiếp nhận",
            "priority": "URGENT",
        },
    ).json()
    assert (
        client.post(
            f"/api/v1/encounters/{enc['id']}/intake",
            headers=receptionist,
            json={"department_id": inpatient_dept["id"], "room_id": room_ward["id"], "priority": "URGENT"},
        ).status_code
        == 422
    )
    intake = client.post(
        f"/api/v1/encounters/{enc['id']}/intake",
        headers=receptionist,
        json={"department_id": gen_dept["id"], "room_id": room_k01["id"], "priority": "URGENT"},
    )
    assert intake.status_code == 200, intake.text
    ticket_k01 = intake.json()["ticket"]

    # Queue RBAC & Destination Room-Type Validation (Phase 5)
    assert client.get(f"/api/v1/queue/rooms/{room_k01['id']}", headers=staff).status_code == 200
    assert client.get(f"/api/v1/queue/rooms/{room_k01['id']}", headers=cashier).status_code == 403  # CASHIER lacks queues.read
    assert client.post(f"/api/v1/queue/rooms/{room_k01['id']}/call-next", headers=staff).status_code == 403
    assert client.post(f"/api/v1/queue/rooms/{room_k01['id']}/call-next", headers=cashier).status_code == 403
    assert client.post(f"/api/v1/queue/tickets/{ticket_k01['id']}/skip", headers=cashier).status_code == 403
    assert (
        client.post(
            f"/api/v1/queue/tickets/{ticket_k01['id']}/transfer",
            headers=receptionist,
            json={"destination_room_id": room_lab["id"], "reason": "Wrong room type"},
        ).status_code
        == 422
    )
    xfer = client.post(
        f"/api/v1/queue/tickets/{ticket_k01['id']}/transfer",
        headers=receptionist,
        json={"destination_room_id": room_k02["id"], "reason": "Điều phối giảm tải"},
    )
    assert xfer.status_code == 200
    ticket_k02 = xfer.json()["ticket"]

    # DOCTOR calls, starts consultation, records clinical exam, runs CDS, orders LAB + IMAGING
    assert client.post(f"/api/v1/queue/rooms/{room_k02['id']}/call-next", headers=doctor).status_code == 200
    assert client.post(f"/api/v1/queue/tickets/{ticket_k02['id']}/start", headers=doctor).status_code == 200
    assert (
        client.put(
            f"/api/v1/encounters/{enc['id']}/consultation",
            headers=doctor,
            json={
                "organ_system": "RESPIRATORY",
                "initial_symptoms": "Khó thở khi gắng sức",
                "symptom_duration": "3 ngày",
                "vital_signs": "HA 130/85, Mạch 88",
                "physical_examination": "Rì rào phế nang giảm đáy phổi",
                "initial_notes": "Nghi tràn dịch màng phổi",
            },
        ).status_code
        == 200
    )
    assert client.post(f"/api/v1/encounters/{enc['id']}/decision-support", headers=doctor).status_code == 201
    assert client.get(f"/api/v1/encounters/{enc['id']}/decision-support", headers=doctor).status_code == 200

    # CDS leakage blocked for ALL non-doctor roles including owning PATIENT
    for non_doc in (pt_headers, staff, receptionist, cashier, pharmacist, lab_staff, imaging_staff, admin):
        assert client.get(f"/api/v1/encounters/{enc['id']}/decision-support", headers=non_doc).status_code == 403

    # Encounter list redaction check for STAFF / CASHIER
    staff_enc_list = client.get(f"/api/v1/encounters?q={enc['code']}", headers=staff).json()["items"][0]
    assert "physical_examination" not in staff_enc_list and "vital_signs" not in staff_enc_list
    assert "initial_symptoms" not in staff_enc_list

    # Order LAB (GLU) + IMAGING (CXR)
    svcs = client.get("/api/v1/hospital/services", headers=doctor).json()
    svc_glu = next(s for s in svcs if s["code"] == "GLU")
    svc_cxr = next(s for s in svcs if s["code"] == "CXR")
    ord_res = client.post(
        f"/api/v1/encounters/{enc['id']}/orders",
        headers=doctor,
        json={
            "reason": "Kiểm tra đường huyết & X-quang",
            "items": [{"service_id": svc_glu["id"]}, {"service_id": svc_cxr["id"]}],
        },
    )
    assert ord_res.status_code == 201, ord_res.text

    # LAB_STAFF vs IMAGING_STAFF strict category isolation
    lab_q = client.get("/api/v1/diagnostic-orders/queue", headers=lab_staff).json()
    img_q = client.get("/api/v1/diagnostic-orders/queue", headers=imaging_staff).json()
    glu_item = next(i for i in lab_q if i["encounter_code"] == enc["code"])
    cxr_item = next(i for i in img_q if i["encounter_code"] == enc["code"])

    assert client.post(f"/api/v1/diagnostic-items/{cxr_item['id']}/start", headers=lab_staff).status_code == 403
    assert client.post(f"/api/v1/diagnostic-items/{glu_item['id']}/start", headers=imaging_staff).status_code == 403

    assert client.post(f"/api/v1/diagnostic-items/{glu_item['id']}/start", headers=lab_staff).status_code == 200
    assert (
        client.post(
            f"/api/v1/diagnostic-items/{glu_item['id']}/result",
            headers=lab_staff,
            json={"value": "6.4", "unit": "mmol/L", "reference_range": "3.9 - 6.1", "flag": "HIGH", "notes": "Tăng nhẹ"},
        ).status_code
        == 200
    )

    # IMAGING_STAFF creates linked Study, uploads DICOM, completes CXR diagnostic item
    assert client.post(f"/api/v1/diagnostic-items/{cxr_item['id']}/start", headers=imaging_staff).status_code == 200
    linked_study = client.post(
        f"/api/v1/diagnostic-items/{cxr_item['id']}/imaging-study", headers=imaging_staff
    ).json()
    study_id = linked_study["id"]
    assert (
        client.post(
            f"/api/v1/studies/{study_id}/dicom",
            headers={**imaging_staff, "Content-Type": "application/dicom"},
            content=synthetic_dicom(),
        ).status_code
        == 201
    )
    assert client.post(f"/api/v1/studies/{study_id}/ingest", headers=imaging_staff).status_code == 200
    assert (
        client.post(
            f"/api/v1/diagnostic-items/{cxr_item['id']}/result",
            headers=imaging_staff,
            json={"value": "Đã chụp X-quang ngực thẳng", "flag": "NORMAL"},
        ).status_code
        == 200
    )

    # DOCTOR creates DRAFT report (not yet signed/released) -> verify PATIENT cannot see DRAFT report!
    assert client.post(f"/api/v1/studies/{study_id}/reports", headers=imaging_staff, json={"content": "Nope"}).status_code == 403
    # Cross-diagnostic & reception room call-next strict 403 checks
    assert client.post(f"/api/v1/queue/rooms/{room_lab['id']}/call-next", headers=imaging_staff).status_code == 403
    assert client.post(f"/api/v1/queue/rooms/{room_k02['id']}/call-next", headers=receptionist).status_code == 403
    assert client.post(f"/api/v1/queue/rooms/{room_ward['id']}/call-next", headers=cashier).status_code == 403

    # Start & complete reconsultation -> diagnosis -> prescription -> creates PENDING billing invoice + ticket
    called_re = client.post(f"/api/v1/queue/rooms/{room_k02['id']}/call-next", headers=doctor)
    assert called_re.status_code == 200, called_re.text
    re_t = called_re.json()
    assert re_t["queue_kind"] == "RECONSULTATION"
    assert client.post(f"/api/v1/queue/tickets/{re_t['id']}/start", headers=doctor).status_code == 200
    assert (
        client.post(
            f"/api/v1/encounters/{enc['id']}/diagnosis",
            headers=doctor,
            json={"code": "J90", "name": "Tràn dịch màng phổi", "notes": "Theo dõi sát"},
        ).status_code
        == 201
    )
    treat = client.post(
        f"/api/v1/encounters/{enc['id']}/treatment",
        headers=doctor,
        json={
            "prescriptions": [
                {
                    "medication": "Paracetamol",
                    "strength": "500mg",
                    "dose": "1 viên",
                    "frequency": "2 lần/ngày",
                    "duration": "5 ngày",
                    "quantity": 10,
                    "form": "Viên",
                    "route": "Uống",
                    "instructions": "Sau ăn",
                    "notes": "",
                }
            ],
            "activity_advice": "Nghỉ ngơi",
        },
    )
    assert treat.status_code == 201, treat.text

    # Inspect GET /encounters/{id} redaction across CASHIER, PHARMACIST, STAFF, PATIENT, and PATIENT2 (Anti-IDOR)
    cashier_enc = client.get(f"/api/v1/encounters/{enc['id']}", headers=cashier).json()
    assert cashier_enc["invoice"] is not None
    assert cashier_enc["diagnoses"] == [] and cashier_enc["prescription_items"] == []
    assert cashier_enc["medical_history"] == [] and cashier_enc["diagnostic_items"] == []
    assert "citizen_id" not in cashier_enc["patient"]

    pharm_enc = client.get(f"/api/v1/encounters/{enc['id']}", headers=pharmacist).json()
    assert len(pharm_enc["prescription_items"]) == 1 and pharm_enc["invoice"] is None
    assert pharm_enc["diagnoses"] == [] and pharm_enc["diagnostic_items"] == []

    staff_enc = client.get(f"/api/v1/encounters/{enc['id']}", headers=staff).json()
    assert staff_enc["invoice"] is None and staff_enc["prescription_items"] == [] and staff_enc["diagnoses"] == []

    # INPATIENT_STAFF sees clinical context for admissions, cannot bill/dispense/prescribe
    inpatient_enc = client.get(f"/api/v1/encounters/{enc['id']}", headers=inpatient_staff).json()
    assert len(inpatient_enc["diagnoses"]) == 1 and inpatient_enc["invoice"] is None
    assert client.get("/api/v1/admissions/queue", headers=inpatient_staff).status_code == 200
    assert client.get("/api/v1/billing/queue", headers=inpatient_staff).status_code == 403
    assert client.get("/api/v1/pharmacy/queue", headers=inpatient_staff).status_code == 403

    # Anti-IDOR for PATIENT2 -> 404 Not Found
    assert client.get(f"/api/v1/encounters/{enc['id']}", headers=patient2).status_code == 404
    assert client.get(f"/api/v1/studies/{study_id}?own=true", headers=patient2).status_code == 404

    # Owning PATIENT sees own diagnoses & lab result, NO internal events, NO medical_history leak
    own_enc = client.get(f"/api/v1/encounters/{enc['id']}", headers=pt_headers).json()
    assert len(own_enc["diagnoses"]) == 1 and own_enc["diagnostic_items"][0]["result"]["value"] == "6.4"
    assert "events" not in own_enc

    # CASHIER workflow at BILLING room without queues.read -> call-next, start, pay, block double-pay
    bill_q = client.get("/api/v1/billing/queue", headers=cashier).json()
    inv = next(b for b in bill_q if b["encounter_code"] == enc["code"])
    assert inv["location"] is not None
    b_room_id = inv["location"]["room_id"]
    assert client.post(f"/api/v1/queue/rooms/{b_room_id}/call-next", headers=doctor).status_code == 403
    for _ in range(30):
        called_b = client.post(f"/api/v1/queue/rooms/{b_room_id}/call-next", headers=cashier)
        assert called_b.status_code == 200
        if called_b.json()["id"] == inv["location"]["ticket_id"]:
            break
        client.post(f"/api/v1/queue/tickets/{called_b.json()['id']}/skip", headers=cashier)
    assert client.post(f"/api/v1/queue/tickets/{inv['location']['ticket_id']}/start", headers=cashier).status_code == 200
    assert (
        client.post(
            f"/api/v1/invoices/{inv['id']}/pay",
            headers=cashier,
            json={"amount": inv["total"], "payment_method": "CASH"},
        ).status_code
        == 200
    )
    # Double pay blocked
    assert (
        client.post(
            f"/api/v1/invoices/{inv['id']}/pay",
            headers=cashier,
            json={"amount": inv["total"], "payment_method": "CASH"},
        ).status_code
        == 422
    )

    # PHARMACIST dispenses PAID prescription & blocks double-dispense
    ph_q = client.get("/api/v1/pharmacy/queue", headers=pharmacist).json()
    disp = next(d for d in ph_q if d["encounter_code"] == enc["code"])
    assert client.post(f"/api/v1/pharmacy/{disp['id']}/preparing", headers=pharmacist).status_code == 200
    med_item_id = disp["items"][0]["id"]
    assert client.post(f"/api/v1/pharmacy/{disp['id']}/items/{med_item_id}/dispense", headers=pharmacist).status_code == 200
    assert client.post(f"/api/v1/pharmacy/{disp['id']}/ready", headers=pharmacist).status_code == 200
    assert client.post(f"/api/v1/pharmacy/{disp['id']}/dispensed", headers=pharmacist).status_code == 200
    assert client.post(f"/api/v1/pharmacy/{disp['id']}/dispensed", headers=pharmacist).status_code == 409

    # ADMIN strictly blocked from clinical/financial/patient endpoints & audit logs contain no raw PII/clinical leaks
    for forbidden_url in (
        "/api/v1/patients",
        "/api/v1/encounters",
        f"/api/v1/encounters/{enc['id']}",
        "/api/v1/billing/queue",
        "/api/v1/pharmacy/queue",
        "/api/v1/admissions/queue",
        "/api/v1/diagnostic-orders/queue",
    ):
        assert client.get(forbidden_url, headers=admin).status_code in (403, 404), forbidden_url
    audit_resp = client.get("/api/v1/admin/audit", headers=admin)
    assert audit_resp.status_code == 200
    assert "048093009988" not in audit_resp.text and "Tràn dịch màng phổi" not in audit_resp.text

    # Regression check for BUG-LIVE-001, BUG-LIVE-002, BUG-LIVE-010 & BUG-LIVE-011:
    # 1) VERIFIED lab/imaging items remain queryable in GET /diagnostic-orders/queue for "Đã hoàn tất" UI filter
    verified_lab_q = client.get("/api/v1/diagnostic-orders/queue?category=LAB", headers=lab_staff).json()
    assert any(item["id"] == glu_item["id"] and item["status"] == "VERIFIED" for item in verified_lab_q)
    assert client.get(f"/api/v1/diagnostic-items/{glu_item['id']}/attachments", headers=lab_staff).status_code == 200
    assert client.get(f"/api/v1/diagnostic-items/{glu_item['id']}/attachments", headers=imaging_staff).status_code == 403
    assert client.get(f"/api/v1/diagnostic-items/{glu_item['id']}/attachments", headers=cashier).status_code == 403

    # 2) Consultation & Reconsultation tickets in room K02 were auto-closed to COMPLETED upon handoff (no zombie IN_SERVICE tickets)
    k02_active = client.get(f"/api/v1/queue/rooms/{room_k02['id']}", headers=doctor).json()
    assert k02_active == []
    assert client.get(f"/api/v1/queue-display/{room_k02['id']}").json()["currently_serving"] is None

    # 3) V3 RBAC: IMAGING_STAFF cannot queue AI jobs (403); DOCTOR queues AI jobs (202), and Patient owner viewing GET /encounters/{id} with a Study + ReportVersion must NOT crash 500
    assert (
        client.post(
            f"/api/v1/studies/{study_id}/ai-jobs",
            headers=imaging_staff,
            json={"idempotency_key": "audit-bug-live-001-denied"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/studies/{study_id}/ai-jobs",
            headers=doctor,
            json={"idempotency_key": "audit-bug-live-001"},
        ).status_code
        == 202
    )
    consume(test_database_url)
    assert client.post(f"/api/v1/studies/{study_id}/hermes-runs", headers=imaging_staff).status_code == 403
    assert client.post(f"/api/v1/studies/{study_id}/hermes-runs", headers=doctor).status_code == 202
    consume(test_database_url, hermes=True)
    assert client.post(f"/api/v1/studies/{study_id}/review/start", headers=doctor).status_code == 200
    ai_findings = client.get(f"/api/v1/studies/{study_id}/ai", headers=doctor).json()["results"][0]["findings"]
    for finding in ai_findings:
        assert (
            client.post(
                f"/api/v1/studies/{study_id}/review/items",
                headers=doctor,
                json={"action": "ACCEPT", "original_finding_id": finding["id"], "reason": "Xác nhận độc lập"},
            ).status_code
            == 201
        )
    assert client.post(f"/api/v1/studies/{study_id}/review/complete", headers=doctor).status_code == 200
    draft_v = client.post(
        f"/api/v1/studies/{study_id}/reports",
        headers=doctor,
        json={"content": "Bản nháp chưa phát hành"},
    ).json()

    # Before release: Patient owner gets 200 (NO 500!) and report_version is hidden (None); Doctor sees status="DRAFT"
    p_enc_draft = client.get(f"/api/v1/encounters/{enc['id']}", headers=pt_headers)
    assert p_enc_draft.status_code == 200, p_enc_draft.text
    assert p_enc_draft.json()["studies"][0]["report_version"] is None
    doc_enc_draft = client.get(f"/api/v1/encounters/{enc['id']}", headers=doctor).json()
    assert doc_enc_draft["studies"][0]["report_version"]["status"] == "DRAFT"

    # After sign & release: Patient owner gets 200 and sees report_version.status == "RELEASED"
    assert client.post(f"/api/v1/reports/{draft_v['id']}/sign", headers=doctor, json={"confirmed": True, "revision": 1}).status_code == 200
    assert client.post(f"/api/v1/reports/{draft_v['id']}/release", headers=doctor, json={"confirmed": True, "revision": 1}).status_code == 200
    p_enc_rel = client.get(f"/api/v1/encounters/{enc['id']}", headers=pt_headers)
    assert p_enc_rel.status_code == 200, p_enc_rel.text
    assert p_enc_rel.json()["studies"][0]["report_version"]["status"] == "RELEASED"
