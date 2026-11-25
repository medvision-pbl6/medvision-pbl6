"""Wave 2 TDD tests for High-severity findings (HIGH-01 .. HIGH-11)."""
import asyncio
import logging
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from app.main import app
from tests.conftest import login

PASSWORD = "Test-only-password-2026!"


def _create_isolated_catalog(client: TestClient) -> dict[str, str]:
    sfx = uuid4().hex[:6].upper()
    admin = login(client, "admin")
    floor = client.post(
        "/api/v1/admin/floors",
        headers=admin,
        json={"code": f"W2F-{sfx}", "name": f"Tầng {sfx}", "sort_order": 1},
    ).json()
    clinic = client.post(
        "/api/v1/admin/departments",
        headers=admin,
        json={"code": f"W2C-{sfx}", "name_vi": f"Khoa Nội {sfx}", "name_en": f"Clinic {sfx}", "kind": "CLINICAL"},
    ).json()
    lab_dept = client.post(
        "/api/v1/admin/departments",
        headers=admin,
        json={"code": f"W2L-{sfx}", "name_vi": f"Khoa XN {sfx}", "name_en": f"Lab {sfx}", "kind": "DIAGNOSTIC"},
    ).json()
    clinic_room = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={
            "department_id": clinic["id"],
            "floor_id": floor["id"],
            "code": f"W2P1-{sfx}",
            "name": f"Phòng khám 1 {sfx}",
            "room_type": "CONSULTATION",
        },
    ).json()
    clinic_room_2 = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={
            "department_id": clinic["id"],
            "floor_id": floor["id"],
            "code": f"W2P2-{sfx}",
            "name": f"Phòng khám 2 {sfx}",
            "room_type": "CONSULTATION",
        },
    ).json()
    lab_room = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={
            "department_id": lab_dept["id"],
            "floor_id": floor["id"],
            "code": f"W2XN-{sfx}",
            "name": f"Phòng XN {sfx}",
            "room_type": "LAB",
        },
    ).json()
    lab_service = client.post(
        "/api/v1/admin/services",
        headers=admin,
        json={
            "code": f"W2CBC-{sfx}",
            "name_vi": f"Công thức máu {sfx}",
            "name_en": f"CBC {sfx}",
            "category": "LAB",
            "default_department_id": lab_dept["id"],
            "default_room_id": lab_room["id"],
            "unit": "G/L",
            "price": "120000.00",
        },
    ).json()
    return {
        "sfx": sfx,
        "floor_id": floor["id"],
        "clinic_id": clinic["id"],
        "lab_dept_id": lab_dept["id"],
        "clinic_room_id": clinic_room["id"],
        "clinic_room_2_id": clinic_room_2["id"],
        "lab_room_id": lab_room["id"],
        "lab_service_id": lab_service["id"],
    }


def test_high01_and_high08_atomic_reception_checkin_rolls_back_cleanly_on_invalid_room(client: TestClient) -> None:
    cat = _create_isolated_catalog(client)
    receptionist = login(client, "receptionist")

    # 1. Invalid destination room (LAB room instead of CONSULTATION room) MUST rollback the entire check-in atomically:
    # No orphan Patient or User with citizen_id "048201999111" may remain!
    failed_checkin = client.post(
        "/api/v1/reception/check-in",
        headers=receptionist,
        json={
            "new_patient": {
                "full_name": "Bệnh Nhân Rollback Nguyên Tử",
                "date_of_birth": "1991-06-15",
                "sex": "MALE",
                "phone": "0905123456",
                "citizen_id": "048201999111",
                "insurance_number": "DN4482019991112",
            },
            "reason_for_visit": "Đau đầu chóng mặt",
            "initial_symptoms": "Chóng mặt 2 ngày",
            "priority": "ROUTINE",
            "department_id": cat["clinic_id"],
            "room_id": cat["lab_room_id"],  # Mismatched department/room -> 422 INVALID_DESTINATION
        },
    )
    assert failed_checkin.status_code == 422

    # 2. Retry with valid clinic_room_id MUST succeed (proving citizen_id "048201999111" was cleanly rolled back!)
    ok_checkin = client.post(
        "/api/v1/reception/check-in",
        headers=receptionist,
        json={
            "new_patient": {
                "full_name": "Bệnh Nhân Rollback Nguyên Tử",
                "date_of_birth": "1991-06-15",
                "sex": "MALE",
                "phone": "0905123456",
                "citizen_id": "048201999111",
                "insurance_number": "DN4482019991112",
            },
            "reason_for_visit": "Đau đầu chóng mặt",
            "initial_symptoms": "Chóng mặt 2 ngày",
            "priority": "ROUTINE",
            "department_id": cat["clinic_id"],
            "room_id": cat["clinic_room_id"],
        },
    )
    assert ok_checkin.status_code == 201, ok_checkin.text
    body = ok_checkin.json()
    assert body["encounter"]["status"] == "WAITING_CONSULTATION"
    assert body["ticket"]["ticket_number"]
    assert body["credentials"]["username"]
    assert body["credentials"]["temporary_password"]


def test_high02_lab_attachments_accessible_to_lab_staff_doctor_and_verified_own_patient_only(
    client: TestClient,
) -> None:
    cat = _create_isolated_catalog(client)
    admin = login(client, "admin")
    receptionist = login(client, "receptionist")
    doctor = login(client, "doctor")
    patient1 = login(client, "patient1")
    patient2 = login(client, "patient2")
    cashier = login(client, "cashier")

    # Create a dedicated unassigned lab operator so room scoping from earlier tests does not interfere
    lab_email = f"lab-w2-{cat['sfx'].lower()}@example.com"
    client.post(
        "/api/v1/admin/users",
        headers=admin,
        json={"email": lab_email, "display_name": "Lab W2", "password": PASSWORD, "roles": ["LAB_STAFF"]},
    )
    lab_login = client.post(
        "/api/v1/auth/login", headers={"Origin": "http://localhost:5173"}, json={"email": lab_email, "password": PASSWORD}
    ).json()
    lab_headers = {"Authorization": f"Bearer {lab_login['access_token']}", "Origin": "http://localhost:5173"}

    p1 = next(
        row for row in client.get("/api/v1/patients?q=DEMO-P001", headers=receptionist).json()["items"] if row["code"] == "DEMO-P001"
    )
    checkin = client.post(
        "/api/v1/reception/check-in",
        headers=receptionist,
        json={
            "patient_id": p1["id"],
            "reason_for_visit": "Xét nghiệm máu tổng quát",
            "initial_symptoms": "Mệt mỏi",
            "priority": "ROUTINE",
            "department_id": cat["clinic_id"],
            "room_id": cat["clinic_room_id"],
        },
    )
    assert checkin.status_code == 201, checkin.text
    enc_id = checkin.json()["encounter"]["id"]
    ticket_id = checkin.json()["ticket"]["id"]

    client.post(f"/api/v1/queue/rooms/{cat['clinic_room_id']}/call-next", headers=doctor)
    client.post(f"/api/v1/queue/tickets/{ticket_id}/start", headers=doctor)
    order = client.post(
        f"/api/v1/encounters/{enc_id}/orders",
        headers=doctor,
        json={"reason": "Kiểm tra huyết học", "items": [{"service_id": cat["lab_service_id"]}]},
    ).json()
    item_id = order["items"][0]["id"]

    client.post(f"/api/v1/diagnostic-items/{item_id}/start", headers=lab_headers)
    uploaded = client.post(
        f"/api/v1/diagnostic-items/{item_id}/attachments?title=cbc-report.pdf",
        headers={**lab_headers, "Content-Type": "application/pdf"},
        content=b"%PDF-1.4 lab result",
    )
    assert uploaded.status_code == 201, uploaded.text
    doc_id = uploaded.json()["id"]

    # 1. LAB_STAFF can list AND download the attachment they just uploaded
    lab_list = client.get(f"/api/v1/diagnostic-items/{item_id}/attachments", headers=lab_headers)
    assert lab_list.status_code == 200, lab_list.text
    assert len(lab_list.json()) == 1
    assert client.get(f"/api/v1/diagnostic-attachments/{doc_id}/file", headers=lab_headers).status_code == 200

    # 2. Before verification, own patient CANNOT read or download unverified lab attachment; other patient & cashier blocked
    assert client.get(f"/api/v1/diagnostic-items/{item_id}/attachments", headers=patient1).status_code in {403, 404}
    assert client.get(f"/api/v1/diagnostic-attachments/{doc_id}/file", headers=patient1).status_code in {403, 404}
    assert client.get(f"/api/v1/diagnostic-attachments/{doc_id}/file", headers=patient2).status_code in {403, 404}
    assert client.get(f"/api/v1/diagnostic-attachments/{doc_id}/file", headers=cashier).status_code in {403, 404}

    # 3. After verification, own patient AND doctor CAN list & download, while patient2 STILL gets 404!
    assert (
        client.post(
            f"/api/v1/diagnostic-items/{item_id}/result",
            headers=lab_headers,
            json={"value": "13.2", "unit": "G/L", "flag": "NORMAL"},
        ).status_code
        == 200
    )
    assert client.get(f"/api/v1/diagnostic-items/{item_id}/attachments", headers=patient1).status_code == 200
    assert client.get(f"/api/v1/diagnostic-attachments/{doc_id}/file", headers=patient1).status_code == 200
    assert client.get(f"/api/v1/diagnostic-attachments/{doc_id}/file", headers=doctor).status_code == 200
    assert client.get(f"/api/v1/diagnostic-attachments/{doc_id}/file", headers=patient2).status_code == 404


def test_high03_change_password_revokes_other_active_sessions_immediately(client: TestClient) -> None:
    admin = login(client, "admin")
    email = f"pw-revoke-{uuid4().hex[:6]}@example.com"
    client.post(
        "/api/v1/admin/users",
        headers=admin,
        json={"email": email, "display_name": "Session Revoke User", "password": PASSWORD, "roles": ["DOCTOR"]},
    )
    origin = {"Origin": "http://localhost:5173"}

    # Session A (e.g., stolen session on another browser)
    login_a = client.post("/api/v1/auth/login", headers=origin, json={"email": email, "password": PASSWORD})
    assert login_a.status_code == 200
    token_a = login_a.json()["access_token"]
    refresh_a = login_a.cookies.get("medvision_refresh")

    # Session B (user's active session changing password)
    login_b = client.post("/api/v1/auth/login", headers=origin, json={"email": email, "password": PASSWORD})
    assert login_b.status_code == 200
    token_b = login_b.json()["access_token"]

    changed = client.post(
        "/api/v1/auth/change-password",
        headers={**origin, "Authorization": f"Bearer {token_b}"},
        json={"current_password": PASSWORD, "new_password": "Updated-Secure-Password-2026!"},
    )
    assert changed.status_code == 204

    # Session B remains authenticated, while Session A's access token AND refresh token are IMMEDIATELY revoked!
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_b}"}).status_code == 200
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_a}"}).status_code == 401
    assert (
        client.post("/api/v1/auth/refresh", headers={**origin, "Cookie": f"medvision_refresh={refresh_a}"}).status_code
        == 401
    )


def test_high04_decision_support_history_restricted_to_clinical_doctors(client: TestClient) -> None:
    cat = _create_isolated_catalog(client)
    receptionist = login(client, "receptionist")
    doctor = login(client, "doctor")
    patient1 = login(client, "patient1")
    cashier = login(client, "cashier")

    p1 = next(
        row for row in client.get("/api/v1/patients?q=DEMO-P001", headers=receptionist).json()["items"] if row["code"] == "DEMO-P001"
    )
    enc = client.post(
        "/api/v1/encounters",
        headers=receptionist,
        json={"patient_id": p1["id"], "reason_for_visit": "Đau ngực", "initial_symptoms": "Đau ngực trái"},
    ).json()
    intake = client.post(
        f"/api/v1/encounters/{enc['id']}/intake",
        headers=receptionist,
        json={"department_id": cat["clinic_id"], "room_id": cat["clinic_room_id"]},
    ).json()
    client.post(f"/api/v1/queue/rooms/{cat['clinic_room_id']}/call-next", headers=doctor)
    client.post(f"/api/v1/queue/tickets/{intake['ticket']['id']}/start", headers=doctor)
    assert client.post(f"/api/v1/encounters/{enc['id']}/decision-support", headers=doctor).status_code == 201

    assert client.get(f"/api/v1/encounters/{enc['id']}/decision-support", headers=doctor).status_code == 200
    assert client.get(f"/api/v1/encounters/{enc['id']}/decision-support", headers=patient1).status_code == 403
    assert client.get(f"/api/v1/encounters/{enc['id']}/decision-support", headers=cashier).status_code == 403
    assert client.get(f"/api/v1/encounters/{enc['id']}/decision-support", headers=receptionist).status_code == 403


def test_high05_post_patient_lookup_masks_cccd_and_bhyt_and_log_filter_redacts_pii(client: TestClient) -> None:
    receptionist = login(client, "receptionist")
    reg = client.post(
        "/api/v1/reception/patients",
        headers=receptionist,
        json={
            "full_name": "Bệnh Nhân Tra Cứu POST",
            "date_of_birth": "1987-07-17",
            "sex": "FEMALE",
            "phone": "0912345678",
            "citizen_id": "079187004321",
            "insurance_number": "DN4791870043219",
        },
    )
    assert reg.status_code == 201, reg.text

    # POST lookup avoids putting CCCD/BHYT in URL query string and masks BOTH citizen_id AND insurance_number
    lookup = client.post(
        "/api/v1/patients/lookup",
        headers=receptionist,
        json={"q": "079187004321", "page": 1, "page_size": 10},
    )
    assert lookup.status_code == 200, lookup.text
    item = lookup.json()["items"][0]
    assert item["citizen_id_masked"].endswith("4321")
    assert item["insurance_number_masked"].endswith("3219")
    assert "citizen_id" not in item
    assert "insurance_number" not in item
    assert "079187004321" not in lookup.text
    assert "DN4791870043219" not in lookup.text

    # Verify PII redaction filter scrubs CCCD, BHYT, and Bearer tokens from log records
    from app.core.logging import PiiRedactingFilter

    filt = PiiRedactingFilter()
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="GET /api/v1/patients?q=079187004321 bhyt=DN4791870043219 Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.abc.def",
        args=(),
        exc_info=None,
    )
    assert filt.filter(record) is True
    rendered = record.getMessage()
    assert "079187004321" not in rendered
    assert "DN4791870043219" not in rendered
    assert "eyJhbGciOiJIUzI1NiJ9" not in rendered


def test_high06_and_high07_vietnamese_medical_boundary_validation_and_decimal_caps(client: TestClient) -> None:
    receptionist = login(client, "receptionist")
    admin = login(client, "admin")

    # 1. Impossible ancient birth date (< 1900-01-01) and future birth date rejected across endpoints
    for bad_dob in ("1850-01-01", "2099-12-31"):
        res = client.post(
            "/api/v1/reception/patients",
            headers=receptionist,
            json={"full_name": "Ngày Sinh Lỗi", "date_of_birth": bad_dob, "sex": "MALE"},
        )
        assert res.status_code == 422, res.text

    # 2. Invalid Vietnamese phone numbers rejected
    for bad_phone in ("12345", "0000000000", "abcdef"):
        res = client.post(
            "/api/v1/reception/patients",
            headers=receptionist,
            json={"full_name": "SĐT Lỗi", "date_of_birth": "1990-01-01", "sex": "MALE", "phone": bad_phone},
        )
        assert res.status_code == 422, f"Expected 422 for phone={bad_phone}"

    # 3. Invalid CCCD (not 9 or 12 digits) and invalid BHYT rejected
    for bad_cccd in ("123456", "07920100123", "0792010012345", "07920100123X"):
        res = client.post(
            "/api/v1/reception/patients",
            headers=receptionist,
            json={"full_name": "CCCD Lỗi", "date_of_birth": "1990-01-01", "sex": "MALE", "citizen_id": bad_cccd},
        )
        assert res.status_code == 422, f"Expected 422 for citizen_id={bad_cccd}"

    for bad_bhyt in ("XX123", "INVALID_BHYT", "12345"):
        res = client.post(
            "/api/v1/reception/patients",
            headers=receptionist,
            json={"full_name": "BHYT Lỗi", "date_of_birth": "1990-01-01", "sex": "MALE", "insurance_number": bad_bhyt},
        )
        assert res.status_code == 422, f"Expected 422 for insurance_number={bad_bhyt}"

    # 4. Inverted insurance validity dates (valid_to < valid_from) rejected
    inv_dates = client.post(
        "/api/v1/reception/patients",
        headers=receptionist,
        json={
            "full_name": "Hạn Thẻ Ngược",
            "date_of_birth": "1990-01-01",
            "sex": "FEMALE",
            "insurance_number": "DN4792018887771",
            "insurance_valid_from": "2026-12-31",
            "insurance_valid_to": "2026-01-01",
        },
    )
    assert inv_dates.status_code == 422

    # 5. HIGH-07: Overflowing Numeric(14,2) (> 999,999,999,999.99) returns 422 instead of 500
    overflow_svc = client.post(
        "/api/v1/admin/services",
        headers=admin,
        json={
            "code": f"OVF-{uuid4().hex[:6].upper()}",
            "name_vi": "Dịch vụ tràn số",
            "category": "LAB",
            "price": "10000000000000.00",
        },
    )
    assert overflow_svc.status_code == 422


def test_high09_per_ip_spray_rate_limit_and_recovery_brute_force_expiry(client: TestClient) -> None:
    # 1. Per-IP credential-stuffing spray across distinct usernames from a single IP gets 429
    origin = {"Origin": "http://localhost:5173"}
    with TestClient(app, client=("198.51.100.88", 54321)) as attacker_client:
        statuses = []
        for i in range(25):
            r = attacker_client.post(
                "/api/v1/auth/login",
                headers=origin,
                json={"email": f"spray-victim-{i}@example.com", "password": "WrongPassword123!"},
            )
            statuses.append(r.status_code)
            if r.status_code == 429:
                break
        assert 429 in statuses

    # 2. Password recovery completion expires request after 5 failed CCCD verification attempts
    receptionist = login(client, "receptionist")
    cccd = f"079195{uuid4().int % 1000000:06d}"
    reg = client.post(
        "/api/v1/reception/patients",
        headers=receptionist,
        json={"full_name": "Bệnh Nhân Chống Dò CCCD", "date_of_birth": "1995-05-05", "sex": "MALE", "citizen_id": cccd},
    )
    assert reg.status_code == 201, reg.text
    username = reg.json()["username"]
    patient_code = reg.json()["patient"]["code"]

    assert (
        client.post(
            "/api/v1/auth/password-recovery-requests",
            headers=origin,
            json={"identity": username, "citizen_id": cccd, "date_of_birth": "1995-05-05"},
        ).status_code
        == 202
    )
    pending = client.get("/api/v1/reception/password-recovery-requests", headers=receptionist).json()
    req_id = next(row["id"] for row in pending if row["patient_code"] == patient_code)

    for _ in range(5):
        wrong = client.post(
            f"/api/v1/reception/password-recovery-requests/{req_id}/complete",
            headers=receptionist,
            json={"citizen_id": "079195000000" if cccd != "079195000000" else "079195999999", "date_of_birth": "1995-05-05"},
        )
        assert wrong.status_code in {409, 422}

    # 6th attempt even with the TRUE CCCD MUST fail with 409 RECOVERY_REQUEST_EXPIRED!
    locked_out = client.post(
        f"/api/v1/reception/password-recovery-requests/{req_id}/complete",
        headers=receptionist,
        json={"citizen_id": cccd, "date_of_birth": "1995-05-05"},
    )
    assert locked_out.status_code == 409
    assert locked_out.json()["error"]["code"] == "RECOVERY_REQUEST_EXPIRED"


def test_high10_queue_rbac_doctor_ownership_transfer_sync_and_ticket_autoclose(client: TestClient) -> None:
    cat = _create_isolated_catalog(client)
    admin = login(client, "admin")
    receptionist = login(client, "receptionist")
    doctor1 = login(client, "doctor")
    cashier = login(client, "cashier")

    doc2_email = f"doctor2-{cat['sfx'].lower()}@example.com"
    client.post(
        "/api/v1/admin/users",
        headers=admin,
        json={"email": doc2_email, "display_name": "Doctor 2", "password": PASSWORD, "roles": ["DOCTOR"]},
    )
    doc2_login = client.post(
        "/api/v1/auth/login", headers={"Origin": "http://localhost:5173"}, json={"email": doc2_email, "password": PASSWORD}
    ).json()
    doctor2 = {"Authorization": f"Bearer {doc2_login['access_token']}", "Origin": "http://localhost:5173"}

    p1 = next(
        row for row in client.get("/api/v1/patients?q=DEMO-P001", headers=receptionist).json()["items"] if row["code"] == "DEMO-P001"
    )
    enc = client.post(
        "/api/v1/encounters",
        headers=receptionist,
        json={"patient_id": p1["id"], "reason_for_visit": "Khám nội tổng quát"},
    ).json()
    intake = client.post(
        f"/api/v1/encounters/{enc['id']}/intake",
        headers=receptionist,
        json={"department_id": cat["clinic_id"], "room_id": cat["clinic_room_id"]},
    ).json()
    t1_id = intake["ticket"]["id"]

    # 1. Cashier CANNOT skip, complete, or transfer a CONSULTATION ticket!
    assert client.post(f"/api/v1/queue/tickets/{t1_id}/skip", headers=cashier).status_code == 403
    assert (
        client.post(
            f"/api/v1/queue/tickets/{t1_id}/transfer",
            headers=cashier,
            json={"destination_room_id": cat["clinic_room_2_id"], "reason": "Trái quyền"},
        ).status_code
        == 403
    )

    # 2. Cannot transfer CONSULTATION ticket to a LAB room; valid transfer updates encounter.room_id!
    assert (
        client.post(
            f"/api/v1/queue/tickets/{t1_id}/transfer",
            headers=doctor1,
            json={"destination_room_id": cat["lab_room_id"], "reason": "Sai loại phòng"},
        ).status_code
        == 422
    )
    transferred = client.post(
        f"/api/v1/queue/tickets/{t1_id}/transfer",
        headers=doctor1,
        json={"destination_room_id": cat["clinic_room_2_id"], "reason": "Điều phối sang phòng khám 2"},
    )
    assert transferred.status_code == 200, transferred.text
    t2_id = transferred.json()["ticket"]["id"]
    enc_after_transfer = client.get(f"/api/v1/encounters/{enc['id']}", headers=doctor1).json()
    assert enc_after_transfer["room_id"] == cat["clinic_room_2_id"]

    # 3. Doctor 1 starts consultation -> Doctor 2 CANNOT hijack/overwrite consultation or diagnosis!
    client.post(f"/api/v1/queue/rooms/{cat['clinic_room_2_id']}/call-next", headers=doctor1)
    client.post(f"/api/v1/queue/tickets/{t2_id}/start", headers=doctor1)
    hijack = client.put(
        f"/api/v1/encounters/{enc['id']}/consultation",
        headers=doctor2,
        json={"initial_symptoms": "Bác sĩ khác ghi đè trái phép", "organ_system": "OTHER"},
    )
    assert hijack.status_code == 403

    # 4. When Doctor 1 finalizes diagnosis & treatment, the IN_SERVICE consultation ticket auto-completes!
    assert (
        client.post(
            f"/api/v1/encounters/{enc['id']}/diagnosis",
            headers=doctor1,
            json={"code": "J00", "name": "Viêm mũi họng cấp"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/v1/encounters/{enc['id']}/treatment",
            headers=doctor1,
            json={"prescriptions": [], "activity_advice": "Nghỉ ngơi"},
        ).status_code
        == 201
    )
    room2_display = client.get(f"/api/v1/queue-display/{cat['clinic_room_2_id']}").json()
    assert room2_display["currently_serving"] is None


def test_high11_all_18_foreign_key_indexes_exist_in_postgres(client: TestClient, test_database_url: str) -> None:
    expected_fk_columns = [
        ("password_recovery_requests", "completed_by"),
        ("encounters", "insurance_policy_id"),
        ("service_catalog", "default_department_id"),
        ("service_catalog", "default_room_id"),
        ("diagnostic_order_items", "destination_room_id"),
        ("diagnostic_order_items", "verified_by"),
        ("diagnostic_results", "entered_by"),
        ("prescriptions", "doctor_id"),
        ("care_instructions", "approved_by"),
        ("invoices", "cashier_id"),
        ("pharmacy_dispenses", "pharmacist_id"),
        ("admissions", "department_id"),
        ("admissions", "requested_by"),
        ("admissions", "bed_id"),
        ("clinical_decision_runs", "requested_by"),
        ("hospital_profiles", "updated_by"),
        ("public_posts", "created_by"),
        ("public_posts", "updated_by"),
    ]

    async def _missing_indexes() -> list[tuple[str, str]]:
        eng = create_async_engine(test_database_url, poolclass=NullPool)
        missing: list[tuple[str, str]] = []
        async with eng.connect() as conn:
            rows = (
                await conn.execute(
                    text("SELECT tablename, indexdef FROM pg_indexes WHERE schemaname = 'public'")
                )
            ).all()
        await eng.dispose()
        by_table: dict[str, list[str]] = {}
        for tbl, idxdef in rows:
            by_table.setdefault(tbl, []).append(idxdef)
        for tbl, col in expected_fk_columns:
            defs = by_table.get(tbl, [])
            if not any(f"({col})" in d or f"({col}," in d for d in defs):
                missing.append((tbl, col))
        return missing

    assert asyncio.run(_missing_indexes()) == []
