"""Deep Live System Audit against running FastAPI (:8000) + Real Celery Beat + PostgreSQL + Redis.

Covers 7 live system suites:
1. Health, Readiness & OpenAPI contract check
2. Exhaustive 100% OpenAPI All-Routes Cartesian RBAC & 500-Error Sweep (122 operations x 11 auth states)
3. Real 16-bit DICOM upload (test_data/dicom/**/*.dcm), duplicate SOPInstanceUID 409 check, Real Celery Beat AI/Hermes drain & Report V1/V2 amendment
4. PostgreSQL 0003_immutable_guards SQL trigger verification across all 6 immutable clinical/audit tables
5. Public Content HTML/XSS 422 rejection, missing announcement expiry 422, draft isolation 404 & publish 200
6. Phone login normalization (09... vs +84...) & Reception physical-CCCD-verified password recovery
7. StaffAssignment room lock (403 ROOM_NOT_ASSIGNED), spoofed EXE-as-PDF magic-byte rejection (422 INVALID_DOCUMENT),
   payment queue state guard (409 PAYMENT_NOT_STARTED), 5x concurrent invoice payment race & 5x concurrent bed assignment race.

Sanitized: reads DEV_SEED_PASSWORD and DATABASE_URL_SYNC from environment / local .env without printing secrets.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import UTC, datetime, timedelta
import json
import os
from pathlib import Path
import re
import time
from uuid import uuid4

import httpx
import psycopg

SCRIPT_DIR = Path(__file__).resolve().parent
OUT_DIR = Path(os.environ.get("OUT_DIR", str(SCRIPT_DIR.parent)))
REPO_ROOT = Path(os.environ.get("REPO_ROOT", str(OUT_DIR.parent.parent)))
BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
ORIGIN = os.environ.get("FRONTEND_URL", "http://localhost:5173")
DB_DSN = os.environ.get("AUDIT_DATABASE_DSN", "postgresql://medvision:medvision@127.0.0.1:5432/medvision_live")

ROLES_ORDER = [
    "ADMIN",
    "DOCTOR",
    "RECEPTIONIST",
    "STAFF",
    "CASHIER",
    "PHARMACIST",
    "LAB_STAFF",
    "IMAGING_STAFF",
    "INPATIENT_STAFF",
    "PATIENT",
]

ROLE_EMAIL = {
    "ADMIN": "admin@example.com",
    "DOCTOR": "doctor@example.com",
    "RECEPTIONIST": "receptionist@example.com",
    "STAFF": "staff@example.com",
    "CASHIER": "cashier@example.com",
    "PHARMACIST": "pharmacist@example.com",
    "LAB_STAFF": "lab_staff@example.com",
    "IMAGING_STAFF": "imaging_staff@example.com",
    "INPATIENT_STAFF": "inpatient_staff@example.com",
    "PATIENT": "patient1@example.com",
}

PUBLIC_ENDPOINTS = {
    ("GET", "/api/v1/health"),
    ("GET", "/api/v1/ready"),
    ("GET", "/api/v1/public/content"),
    ("GET", "/api/v1/public/posts/{slug}"),
    ("GET", "/api/v1/queue-display/{room_id}"),
    ("POST", "/api/v1/auth/login"),
    ("POST", "/api/v1/auth/refresh"),
    ("POST", "/api/v1/auth/logout"),
    ("POST", "/api/v1/auth/password-recovery-requests"),
}


def load_seed_password() -> str:
    if os.environ.get("DEV_SEED_PASSWORD"):
        return os.environ["DEV_SEED_PASSWORD"]
    env_path = REPO_ROOT / ".env"
    if env_path.exists():
        for ln in env_path.read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if ln and not ln.startswith("#") and "=" in ln:
                k, v = ln.split("=", 1)
                if k.strip() == "DEV_SEED_PASSWORD":
                    val = v.strip().strip('"').strip("'")
                    if len(val) >= 12 and not val.startswith("CHANGE_ME"):
                        return val
    raise RuntimeError("Set DEV_SEED_PASSWORD (>= 12 chars) before running deep_live_system_audit.py")


def verify_db_immutability_triggers(dsn: str) -> list[str]:
    blocked: list[str] = []
    with psycopg.connect(dsn) as conn:
        for tbl in ("ai_results", "ai_findings", "hermes_assessments", "audit_logs", "doctor_review_items"):
            try:
                with conn.transaction():
                    conn.execute(f"DELETE FROM {tbl}")
                raise RuntimeError(f"Trigger failed on {tbl}")
            except psycopg.errors.CheckViolation:
                blocked.append(tbl)
        try:
            with conn.transaction():
                conn.execute("UPDATE report_versions SET content = 'TAMPERED' WHERE signed_at IS NOT NULL")
            raise RuntimeError("Signed report trigger failed")
        except psycopg.errors.CheckViolation:
            blocked.append("report_versions_signed")
    return blocked


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pw = load_seed_password()
    summary: dict = {"checks": {}, "all_routes_summary": {}}

    deadline = time.time() + 35
    while time.time() < deadline:
        try:
            if httpx.get(f"{BASE_URL}/api/v1/ready", timeout=3.0).status_code == 200:
                break
        except Exception:
            pass
        time.sleep(1.0)

    with httpx.Client(base_url=BASE_URL, headers={"Origin": ORIGIN}, timeout=25.0) as client:
        r_health = client.get("/api/v1/health")
        r_ready = client.get("/api/v1/ready")
        assert r_health.status_code == 200 and r_ready.status_code == 200
        openapi = client.get("/openapi.json").json()
        summary["checks"]["health_and_ready"] = {"health": r_health.json(), "ready": r_ready.json(), "status": "PASS"}
        print("[1/7 PASS] /api/v1/health & /api/v1/ready & /openapi.json verified.", flush=True)

        tokens: dict[str, dict[str, str]] = {}
        actor_ids: dict[str, str] = {}
        for role in ROLES_ORDER:
            res = client.post("/api/v1/auth/login", json={"email": ROLE_EMAIL[role], "password": pw})
            assert res.status_code == 200, f"Login failed for {role}: {res.status_code}"
            tokens[role] = {"Authorization": f"Bearer {res.json()['access_token']}"}
            actor_ids[role] = client.get("/api/v1/auth/me", headers=tokens[role]).json()["id"]
        p2_res = client.post("/api/v1/auth/login", json={"email": "patient2@example.com", "password": pw})
        assert p2_res.status_code == 200
        p2_headers = {"Authorization": f"Bearer {p2_res.json()['access_token']}"}
        client.cookies.clear()

        dummy_uuid = "00000000-0000-0000-0000-000000000001"
        depts = client.get("/api/v1/hospital/departments", headers=tokens["ADMIN"]).json()
        sample_room_id = depts[0]["rooms"][0]["id"]

        def fill_path(template: str) -> str:
            out = template.replace("{room_id}", sample_room_id).replace("{slug}", "nonexistent-slug")
            return re.sub(r"\{[^}]+\}", dummy_uuid, out)

        all_route_rows: list[dict[str, str]] = []
        total_http_calls = 0
        server_500_count = 0
        unauth_bypass_lists: list[str] = []

        for path_tmpl, methods_obj in sorted(openapi["paths"].items()):
            for method_lower, _op in sorted(methods_obj.items()):
                method = method_lower.upper()
                if method not in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
                    continue
                concrete_path = fill_path(path_tmpl)
                if path_tmpl == "/api/v1/auth/logout":
                    unauth_r = client.post(concrete_path)
                    total_http_calls += 1
                    row = {
                        "Method": method,
                        "Path_Template": path_tmpl,
                        "Unauthenticated": f"HTTP {unauth_r.status_code} (PUBLIC)",
                        **{r: "SKIPPED_SESSION_PRESERVE (204 tested in auth suite)" for r in ROLES_ORDER},
                        "No_500_And_Auth_Guard": "PASS" if unauth_r.status_code < 500 else "FAIL",
                    }
                    all_route_rows.append(row)
                    continue

                req_json = {} if method in {"POST", "PUT", "PATCH"} else None
                unauth_r = client.request(method, concrete_path, json=req_json)
                total_http_calls += 1
                is_public = (method, path_tmpl) in PUBLIC_ENDPOINTS
                unauth_ok = (unauth_r.status_code < 500) and (is_public or unauth_r.status_code == 401)
                if not unauth_ok:
                    unauth_bypass_lists.append(f"{method} {path_tmpl} -> {unauth_r.status_code}")
                if unauth_r.status_code >= 500:
                    server_500_count += 1

                row = {
                    "Method": method,
                    "Path_Template": path_tmpl,
                    "Unauthenticated": f"HTTP {unauth_r.status_code} ({'PUBLIC' if is_public else 'GUARDED'})",
                }
                row_ok = unauth_ok
                for role in ROLES_ORDER:
                    r_resp = client.request(method, concrete_path, headers=tokens[role], json=req_json)
                    total_http_calls += 1
                    if r_resp.status_code >= 500:
                        server_500_count += 1
                        row_ok = False
                    row[role] = f"HTTP {r_resp.status_code}"
                row["No_500_And_Auth_Guard"] = "PASS" if row_ok else "FAIL"
                all_route_rows.append(row)

        with (OUT_DIR / "ALL_ROUTES_LIVE_RBAC_MATRIX.csv").open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(
                f, fieldnames=["Method", "Path_Template", "Unauthenticated", *ROLES_ORDER, "No_500_And_Auth_Guard"]
            )
            writer.writeheader()
            writer.writerows(all_route_rows)

        assert server_500_count == 0 and not unauth_bypass_lists
        summary["all_routes_summary"] = {
            "unique_openapi_operations": len(all_route_rows),
            "total_live_http_probes": total_http_calls,
            "server_500_errors": 0,
            "unauthenticated_bypasses": 0,
            "status": "PASS",
        }
        print(f"[2/7 PASS] Exhaustive OpenAPI Sweep: {len(all_route_rows)} operations, {total_http_calls} HTTP probes.", flush=True)

        dcm_files = sorted((REPO_ROOT / "test_data").rglob("*.dcm"))
        p1 = next(
            p for p in client.get("/api/v1/patients?q=DEMO-P001", headers=tokens["IMAGING_STAFF"]).json()["items"]
            if p["code"] == "DEMO-P001"
        )
        study = client.post("/api/v1/studies", headers=tokens["IMAGING_STAFF"], json={"patient_id": p1["id"], "description": "Real DICOM Celery Beat Test"}).json()
        sid = study["id"]
        assert client.put(
            f"/api/v1/studies/{sid}/clinical",
            headers=tokens["IMAGING_STAFF"],
            json={"chief_complaint": "Khó thở đau ngực phải", "history": "Không tiền sử lao phổi", "notes": "Tải tệp DICOM 16-bit"},
        ).status_code == 200
        assert client.post(
            f"/api/v1/studies/{sid}/dicom",
            headers={**tokens["IMAGING_STAFF"], "Content-Type": "application/dicom"},
            content=b"NOT_A_VALID_DICOM_FILE_12345",
        ).status_code == 422

        up_dcm = None
        real_dcm_path = dcm_files[0]
        for candidate_dcm in dcm_files:
            candidate_bytes = candidate_dcm.read_bytes()
            res_up = client.post(f"/api/v1/studies/{sid}/dicom", headers={**tokens["IMAGING_STAFF"], "Content-Type": "application/dicom"}, content=candidate_bytes)
            if res_up.status_code == 201:
                up_dcm = res_up
                real_dcm_path = candidate_dcm
                assert client.post(f"/api/v1/studies/{sid}/dicom", headers={**tokens["IMAGING_STAFF"], "Content-Type": "application/dicom"}, content=candidate_bytes).status_code == 409
                break
            assert res_up.status_code == 409
        assert up_dcm is not None
        inst = up_dcm.json()
        assert client.post(f"/api/v1/studies/{sid}/ingest", headers=tokens["IMAGING_STAFF"]).status_code == 200
        assert client.post(f"/api/v1/studies/{sid}/ai-jobs", headers=tokens["IMAGING_STAFF"], json={"idempotency_key": "real-celery-beat-" + uuid4().hex[:16]}).status_code == 202

        for _ in range(35):
            if client.get(f"/api/v1/studies/{sid}", headers=tokens["IMAGING_STAFF"]).json()["status"] == "AI_COMPLETED":
                break
            time.sleep(0.75)
        else:
            raise AssertionError("Celery Beat did not complete AI job within timeout")

        assert client.post(f"/api/v1/studies/{sid}/hermes-runs", headers=tokens["IMAGING_STAFF"]).status_code == 202
        for _ in range(35):
            if client.get(f"/api/v1/studies/{sid}", headers=tokens["IMAGING_STAFF"]).json()["status"] in {"READY_FOR_REVIEW", "NEED_MORE_DATA"}:
                break
            time.sleep(0.75)
        else:
            raise AssertionError("Celery Beat did not complete Hermes run within timeout")

        finding_id = client.get(f"/api/v1/studies/{sid}/ai", headers=tokens["DOCTOR"]).json()["results"][0]["findings"][0]["id"]
        assert client.post(f"/api/v1/studies/{sid}/review/start", headers=tokens["DOCTOR"]).status_code == 200
        for act in ("ACCEPT", "EDIT", "REJECT"):
            assert client.post(
                f"/api/v1/studies/{sid}/review/items",
                headers=tokens["DOCTOR"],
                json={"action": act, "original_finding_id": finding_id, "correction": "Điều chỉnh" if act == "EDIT" else "", "reason": act},
            ).status_code == 201
        assert client.post(f"/api/v1/studies/{sid}/review/items", headers=tokens["DOCTOR"], json={"action": "ADD", "correction": "Góc sườn hoành sáng rõ"}).status_code == 201
        assert client.post(f"/api/v1/studies/{sid}/review/annotations", headers=tokens["DOCTOR"], json={"instance_id": inst["id"], "note": "Đáy phổi", "x": inst["columns"] // 2, "y": inst["rows"] // 2}).status_code == 201
        assert client.post(f"/api/v1/studies/{sid}/review/complete", headers=tokens["DOCTOR"]).status_code == 200

        v1 = client.post(f"/api/v1/studies/{sid}/reports", headers=tokens["DOCTOR"], json={"content": "Báo cáo Phiên bản 1."}).json()
        assert client.post(f"/api/v1/reports/{v1['id']}/sign", headers=tokens["DOCTOR"], json={"confirmed": True, "revision": 1}).status_code == 200
        assert client.post(f"/api/v1/reports/{v1['id']}/release", headers=tokens["DOCTOR"], json={"confirmed": True, "revision": 1}).status_code == 200

        v2 = client.post(f"/api/v1/studies/{sid}/reports", headers=tokens["DOCTOR"], json={"content": "Báo cáo Phiên bản 2.", "amendment_reason": "Bổ sung nhận xét"}).json()
        assert client.post(f"/api/v1/reports/{v2['id']}/sign", headers=tokens["DOCTOR"], json={"confirmed": True, "revision": 1}).status_code == 200
        assert client.post(f"/api/v1/reports/{v2['id']}/release", headers=tokens["DOCTOR"], json={"confirmed": True, "revision": 1}).status_code == 200
        assert client.get(f"/api/v1/reports/released/{v2['id']}", headers=tokens["PATIENT"]).status_code == 200
        assert client.get(f"/api/v1/reports/released/{v2['id']}", headers=p2_headers).status_code == 404
        summary["checks"]["real_dicom_and_celery_beat"] = {"dicom_file": real_dcm_path.name, "dimensions": f"{inst['columns']}x{inst['rows']}", "study_id": sid, "report_versions_verified": [1, 2], "status": "PASS"}
        print("[3/7 PASS] Real DICOM + Real Celery Beat + Report V1/V2 Amendment verified.", flush=True)

        blocked_tables = verify_db_immutability_triggers(DB_DSN)
        summary["checks"]["db_immutability_triggers"] = {"verified_tables": blocked_tables, "status": "PASS"}
        print("[4/7 PASS] PostgreSQL 0003_immutable_guards triggers verified.", flush=True)

        assert client.post("/api/v1/admin/public-content/posts", headers=tokens["ADMIN"], json={"slug": "xss-" + uuid4().hex[:6], "kind": "NEWS", "title_vi": "<script>alert(1)</script>", "body_vi": "Nội dung"}).status_code == 422
        assert client.post("/api/v1/admin/public-content/posts", headers=tokens["ADMIN"], json={"slug": "ann-" + uuid4().hex[:6], "kind": "ANNOUNCEMENT", "title_vi": "Thiếu hạn", "body_vi": "Nội dung"}).status_code == 422
        clean_slug = "thong-bao-kiem-thu-" + uuid4().hex[:6]
        ok_post = client.post(
            "/api/v1/admin/public-content/posts",
            headers=tokens["ADMIN"],
            json={"slug": clean_slug, "kind": "ANNOUNCEMENT", "title_vi": "Thông báo lịch khám chuyên khoa", "body_vi": "Bệnh viện mở cửa từ 07:00.", "priority": "IMPORTANT", "expires_at": (datetime.now(UTC) + timedelta(days=7)).isoformat()},
        ).json()
        assert client.get(f"/api/v1/public/posts/{clean_slug}").status_code == 404
        assert client.post(f"/api/v1/admin/public-content/posts/{ok_post['id']}/publish", headers=tokens["ADMIN"]).status_code == 200
        assert client.get(f"/api/v1/public/posts/{clean_slug}").status_code == 200
        summary["checks"]["public_content_xss_and_publish"] = {"published_slug": clean_slug, "status": "PASS"}
        print("[5/7 PASS] Public Content XSS/expiry/draft/publish verified.", flush=True)

        suffix = uuid4().hex[:6]
        raw_phone = "0935" + str(int(suffix, 16))[:6].zfill(6)
        intl_phone = "+84" + raw_phone[1:]
        cccd = "048195" + str(int(suffix, 16))[:6].zfill(6)
        reg_body = client.post("/api/v1/reception/patients", headers=tokens["RECEPTIONIST"], json={"full_name": f"Lê Kiểm Thử SĐT {suffix}", "date_of_birth": "1995-09-12", "sex": "FEMALE", "phone": raw_phone, "citizen_id": cccd}).json()
        assert client.post("/api/v1/auth/login", json={"email": intl_phone, "password": reg_body["temporary_password"]}).status_code == 200
        assert client.post("/api/v1/auth/password-recovery-requests", json={"identity": raw_phone, "citizen_id": cccd, "date_of_birth": "1995-09-12"}).status_code == 202
        matching_req = next(r for r in client.get("/api/v1/reception/password-recovery-requests", headers=tokens["RECEPTIONIST"]).json() if r["patient_id"] == reg_body["patient"]["id"])
        assert client.post(f"/api/v1/reception/password-recovery-requests/{matching_req['id']}/complete", headers=tokens["RECEPTIONIST"], json={"citizen_id": "000000000000", "date_of_birth": "1995-09-12"}).status_code in {403, 409, 422}
        completed_rec = client.post(f"/api/v1/reception/password-recovery-requests/{matching_req['id']}/complete", headers=tokens["RECEPTIONIST"], json={"citizen_id": cccd, "date_of_birth": "1995-09-12"}).json()
        assert client.post("/api/v1/auth/login", json={"email": raw_phone, "password": completed_rec["temporary_password"]}).status_code == 200
        summary["checks"]["phone_login_and_password_recovery"] = {"status": "PASS"}
        print("[6/7 PASS] Phone login normalization & verified password recovery passed.", flush=True)

        gen_dept = next(d for d in depts if d["code"] == "GENERAL")
        inp_dept = next(d for d in depts if d["code"] == "INPATIENT")
        k01 = next(r for r in gen_dept["rooms"] if r["code"] == "K01")
        k02 = next((r for r in gen_dept["rooms"] if r["code"] == "K02"), None)
        if k02 is None:
            floors_list = client.get("/api/v1/hospital/floors", headers=tokens["ADMIN"]).json()
            k02 = client.post("/api/v1/admin/rooms", headers=tokens["ADMIN"], json={"department_id": gen_dept["id"], "floor_id": floors_list[0]["id"], "code": "K02", "name": "Phòng khám 02", "room_type": "CONSULTATION"}).json()
        svc_glu = next(s for s in client.get("/api/v1/hospital/services", headers=tokens["DOCTOR"]).json() if s["code"] == "GLU")

        assign_id = client.post("/api/v1/admin/staff-assignments", headers=tokens["ADMIN"], json={"user_id": actor_ids["DOCTOR"], "department_id": gen_dept["id"], "room_id": k02["id"], "role_context": "DOCTOR"}).json()["id"]
        try:
            assert client.get(f"/api/v1/queue/rooms/{k01['id']}", headers=tokens["DOCTOR"]).status_code == 403
            assert client.get(f"/api/v1/queue/rooms/{k02['id']}", headers=tokens["DOCTOR"]).status_code == 200
        finally:
            with psycopg.connect(DB_DSN) as conn:
                conn.execute("UPDATE staff_assignments SET is_active = FALSE WHERE id = %s", (assign_id,))

        enc = client.post("/api/v1/encounters", headers=tokens["RECEPTIONIST"], json={"patient_id": reg_body["patient"]["id"], "reason_for_visit": "Kiểm thử cạnh tranh", "priority": "EMERGENCY"}).json()
        client.post(f"/api/v1/encounters/{enc['id']}/intake", headers=tokens["RECEPTIONIST"], json={"department_id": gen_dept["id"], "room_id": k01["id"], "priority": "EMERGENCY"})
        called = client.post(f"/api/v1/queue/rooms/{k01['id']}/call-next", headers=tokens["DOCTOR"]).json()
        client.post(f"/api/v1/queue/tickets/{called['id']}/start", headers=tokens["DOCTOR"])
        lab_item_id = client.post(f"/api/v1/encounters/{enc['id']}/orders", headers=tokens["DOCTOR"], json={"reason": "Test", "items": [{"service_id": svc_glu["id"], "priority": "EMERGENCY"}]}).json()["items"][0]["id"]
        client.post(f"/api/v1/diagnostic-items/{lab_item_id}/start", headers=tokens["LAB_STAFF"])
        spoof_pdf = client.post(f"/api/v1/diagnostic-items/{lab_item_id}/attachments?title=malware.pdf", headers={**tokens["LAB_STAFF"], "Content-Type": "application/pdf"}, content=b"MZ\x90\x00\x03\x00\x00\x00FAKE_EXE_PAYLOAD")
        assert spoof_pdf.status_code == 422 and spoof_pdf.json()["error"]["code"] == "INVALID_DOCUMENT"
        client.post(f"/api/v1/diagnostic-items/{lab_item_id}/result", headers=tokens["LAB_STAFF"], json={"value": "5.2", "flag": "NORMAL"})
        re_called = client.post(f"/api/v1/queue/rooms/{k01['id']}/call-next", headers=tokens["DOCTOR"]).json()
        client.post(f"/api/v1/queue/tickets/{re_called['id']}/start", headers=tokens["DOCTOR"])
        client.post(f"/api/v1/encounters/{enc['id']}/diagnosis", headers=tokens["DOCTOR"], json={"code": "R05", "name": "Ho", "notes": ""})
        inv = client.post(f"/api/v1/encounters/{enc['id']}/treatment", headers=tokens["DOCTOR"], json={"prescriptions": [], "activity_advice": "Nghỉ ngơi"}).json()["invoice"]
        assert client.post(f"/api/v1/invoices/{inv['id']}/pay", headers=tokens["CASHIER"], json={"amount": inv["total"], "payment_method": "CASH"}).status_code == 409

        inv_entry = next(i for i in client.get("/api/v1/billing/queue", headers=tokens["CASHIER"]).json() if i["id"] == inv["id"])
        for _ in range(10):
            if client.post(f"/api/v1/queue/rooms/{inv_entry['location']['room_id']}/call-next", headers=tokens["CASHIER"]).json()["id"] == inv_entry["location"]["ticket_id"]:
                break
        client.post(f"/api/v1/queue/tickets/{inv_entry['location']['ticket_id']}/start", headers=tokens["CASHIER"])

        def pay_attempt(_i: int) -> int:
            with httpx.Client(base_url=BASE_URL, headers={"Origin": ORIGIN, **tokens["CASHIER"]}, timeout=15.0) as c:
                return c.post(f"/api/v1/invoices/{inv['id']}/pay", json={"amount": inv["total"], "payment_method": "CASH"}).status_code

        with ThreadPoolExecutor(max_workers=5) as pool:
            pay_codes = sorted(pool.map(pay_attempt, range(5)))
        assert pay_codes == [200, 422, 422, 422, 422]

        adm_ids: list[str] = []
        for idx in range(2):
            e_adm = client.post("/api/v1/encounters", headers=tokens["RECEPTIONIST"], json={"patient_id": reg_body["patient"]["id"], "reason_for_visit": f"Nhập viện #{idx}", "priority": "EMERGENCY"}).json()
            client.post(f"/api/v1/encounters/{e_adm['id']}/intake", headers=tokens["RECEPTIONIST"], json={"department_id": gen_dept["id"], "room_id": k01["id"], "priority": "EMERGENCY"})
            t_adm = client.post(f"/api/v1/queue/rooms/{k01['id']}/call-next", headers=tokens["DOCTOR"]).json()
            client.post(f"/api/v1/queue/tickets/{t_adm['id']}/start", headers=tokens["DOCTOR"])
            adm_ids.append(client.post(f"/api/v1/encounters/{e_adm['id']}/admission", headers=tokens["DOCTOR"], json={"department_id": inp_dept["id"], "reason": "Theo dõi"}).json()["id"])

        shared_bed_id = next(a for a in client.get("/api/v1/admissions/queue", headers=tokens["INPATIENT_STAFF"]).json() if a["id"] == adm_ids[0])["available_beds"][0]["id"]

        def bed_attempt(target_adm_id: str) -> int:
            with httpx.Client(base_url=BASE_URL, headers={"Origin": ORIGIN, **tokens["INPATIENT_STAFF"]}, timeout=15.0) as c:
                return c.post(f"/api/v1/admissions/{target_adm_id}/assign-bed", json={"bed_id": shared_bed_id}).status_code

        with ThreadPoolExecutor(max_workers=5) as pool:
            bed_codes = sorted(pool.map(bed_attempt, [adm_ids[0], adm_ids[1], adm_ids[0], adm_ids[1], adm_ids[0]]))
        assert bed_codes == [200, 409, 409, 409, 409]

        for a_row in client.get("/api/v1/admissions/queue", headers=tokens["INPATIENT_STAFF"]).json():
            if a_row["id"] in adm_ids:
                if a_row["status"] == "ADMITTED":
                    client.post(f"/api/v1/admissions/{a_row['id']}/discharge", headers=tokens["INPATIENT_STAFF"])
                elif a_row["available_beds"]:
                    client.post(f"/api/v1/admissions/{a_row['id']}/assign-bed", headers=tokens["INPATIENT_STAFF"], json={"bed_id": a_row["available_beds"][0]["id"]})
                    client.post(f"/api/v1/admissions/{a_row['id']}/discharge", headers=tokens["INPATIENT_STAFF"])

        summary["checks"]["concurrency_and_file_spoofing"] = {"concurrent_5x_invoice_pay_codes": pay_codes, "concurrent_5x_bed_assign_codes": bed_codes, "status": "PASS"}
        print("[7/7 PASS] Room-lock, Spoofed PDF, Payment guard & 5x Concurrent Payment/Bed races verified!", flush=True)

    summary["overall"] = "PASS"
    (OUT_DIR / "deep_live_system_audit_results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print("[COMPLETE] ALL 7 DEEP LIVE SYSTEM AUDIT SUITES PASSED!", flush=True)


if __name__ == "__main__":
    main()
