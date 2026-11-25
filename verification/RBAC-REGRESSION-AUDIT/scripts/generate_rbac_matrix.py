"""Verify live PostgreSQL RBAC state and generate exhaustive RBAC_TEST_MATRIX.csv.

Sanitized handover archive copy of the RBAC matrix verification script used in the
2026-11-25 Post-RBAC Regression Audit. Requires explicit environment variables
(DATABASE_URL, DEV_SEED_PASSWORD) and contains no embedded secrets or personal paths.
"""
from __future__ import annotations

import csv
import os
from pathlib import Path
from uuid import uuid4

import psycopg
from fastapi.testclient import TestClient

from app.main import app
from app.modules.auth.seed import ROLE_GRANTS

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


def main() -> None:
    db_url = os.environ["DATABASE_URL"].replace("postgresql+psycopg://", "postgresql://")
    pw = os.environ["DEV_SEED_PASSWORD"]
    default_out_dir = Path(__file__).resolve().parent.parent
    out_dir = Path(os.environ.get("OUT_DIR", str(default_out_dir)))
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "RBAC_TEST_MATRIX.csv"

    # 1. Verify PostgreSQL RBAC tables directly
    with psycopg.connect(db_url) as conn:
        alembic_ver = conn.execute("SELECT version_num FROM alembic_version").fetchall()
        db_roles = {
            r[0]: set(r[1].split(",")) if r[1] else set()
            for r in conn.execute(
                """
                SELECT r.name, string_agg(p.code, ',' ORDER BY p.code)
                FROM roles r
                LEFT JOIN role_permissions rp ON rp.role_id = r.id
                LEFT JOIN permissions p ON p.id = rp.permission_id
                GROUP BY r.name
                """
            ).fetchall()
        }
        all_db_perms = sorted(
            r[0] for r in conn.execute("SELECT code FROM permissions ORDER BY code").fetchall()
        )

    expected_all_perms = sorted(set.union(*ROLE_GRANTS.values()))
    assert len(expected_all_perms) == 35, f"Expected 35 perms, got {len(expected_all_perms)}"
    assert all_db_perms == expected_all_perms, f"DB perms mismatch: {set(all_db_perms) ^ set(expected_all_perms)}"
    assert set(db_roles.keys()) == set(ROLES_ORDER), f"DB roles mismatch: {db_roles.keys()}"
    for r in ROLES_ORDER:
        assert db_roles[r] == ROLE_GRANTS[r], f"Role {r} DB drift: {db_roles[r] ^ ROLE_GRANTS[r]}"

    print(f"[PASS] PostgreSQL UAT DB verified: alembic={alembic_ver}, 10 roles, 35 unique permissions.")

    rows: list[dict[str, str]] = []

    with TestClient(app, headers={"Origin": "http://localhost:5173"}, client=("matrix-" + uuid4().hex[:8], 50000)) as client:
        headers_by_role: dict[str, dict[str, str]] = {}
        me_by_role: dict[str, dict] = {}
        for role in ROLES_ORDER:
            resp = client.post("/api/v1/auth/login", json={"email": ROLE_EMAIL[role], "password": pw})
            assert resp.status_code == 200, f"Login failed for {role}: {resp.text}"
            tok = resp.json()["access_token"]
            headers_by_role[role] = {"Authorization": f"Bearer {tok}"}
            me = client.get("/api/v1/auth/me", headers=headers_by_role[role])
            assert me.status_code == 200
            me_json = me.json()
            me_by_role[role] = me_json
            assert set(me_json["permissions"]) == ROLE_GRANTS[role], f"/auth/me mismatch for {role}"

        p2_tok = client.post("/api/v1/auth/login", json={"email": "patient2@example.com", "password": pw}).json()["access_token"]
        patient2_headers = {"Authorization": f"Bearer {p2_tok}"}

        # Part 1: 35 Permissions x 10 Roles = 350 Role-Permission Combinations (DB + /auth/me verified)
        for perm in expected_all_perms:
            row: dict[str, str] = {
                "Category": "PERMISSION_GRANT",
                "Target": perm,
                "Description": f"Permission '{perm}' in PostgreSQL role_permissions & GET /api/v1/auth/me",
                "Unauthenticated": "DENIED (401)",
            }
            for role in ROLES_ORDER:
                has_db = perm in db_roles[role]
                has_me = perm in me_by_role[role]["permissions"]
                expected = perm in ROLE_GRANTS[role]
                ok = (has_db == expected) and (has_me == expected)
                state = "GRANTED" if has_me else "NOT_GRANTED"
                row[role] = f"{state} ({'PASS' if ok else 'FAIL'})"
            row["Overall_Status"] = "PASS" if all("PASS" in row[r] for r in ROLES_ORDER) else "FAIL"
            rows.append(row)

        depts = client.get("/api/v1/hospital/departments", headers=headers_by_role["ADMIN"]).json()
        gen_dept = next(d for d in depts if d["code"] == "GENERAL")
        room_k01 = next(r for r in gen_dept["rooms"] if r["code"] == "K01")
        room_lab = next(r for d in depts for r in d["rooms"] if r["room_type"] == "LAB")
        room_bill = next(r for d in depts for r in d["rooms"] if r["room_type"] == "BILLING")

        with psycopg.connect(db_url) as conn:
            p1_id = str(
                conn.execute(
                    "SELECT p.id FROM patients p JOIN users u ON u.id = p.user_id WHERE u.email = 'patient1@example.com'"
                ).fetchone()[0]
            )
            p2_id = str(
                conn.execute(
                    "SELECT p.id FROM patients p JOIN users u ON u.id = p.user_id WHERE u.email = 'patient2@example.com'"
                ).fetchone()[0]
            )
            existing_p1_row = conn.execute(
                "SELECT id FROM encounters WHERE patient_id = %s ORDER BY created_at DESC LIMIT 1", (p1_id,)
            ).fetchone()
            existing_p2_row = conn.execute(
                "SELECT id FROM encounters WHERE patient_id = %s ORDER BY created_at DESC LIMIT 1", (p2_id,)
            ).fetchone()

        if existing_p1_row:
            enc_id = str(existing_p1_row[0])
        else:
            enc_resp = client.post(
                "/api/v1/encounters",
                headers=headers_by_role["RECEPTIONIST"],
                json={
                    "patient_id": p1_id,
                    "reason_for_visit": "Ho khan kiểm thử ma trận RBAC",
                    "symptom_duration": "3 ngày",
                    "initial_symptoms": "Ho khan, tức ngực nhẹ",
                    "priority": "ROUTINE",
                },
            )
            assert enc_resp.status_code == 201, enc_resp.text
            enc_id = enc_resp.json()["id"]
            intake_resp = client.post(
                f"/api/v1/encounters/{enc_id}/intake",
                headers=headers_by_role["RECEPTIONIST"],
                json={"department_id": gen_dept["id"], "room_id": room_k01["id"], "priority": "ROUTINE"},
            )
            assert intake_resp.status_code in (200, 201), intake_resp.text

        if existing_p2_row:
            enc2_id = str(existing_p2_row[0])
        else:
            enc2_resp = client.post(
                "/api/v1/encounters",
                headers=headers_by_role["RECEPTIONIST"],
                json={
                    "patient_id": p2_id,
                    "reason_for_visit": "Đau đầu kiểm thử Anti-IDOR",
                    "priority": "ROUTINE",
                },
            )
            assert enc2_resp.status_code == 201, enc2_resp.text
            enc2_id = enc2_resp.json()["id"]

        study_resp = client.post(
            "/api/v1/studies",
            headers=headers_by_role["IMAGING_STAFF"],
            json={"patient_id": p1_id, "description": "Matrix RBAC check"},
        )
        assert study_resp.status_code == 201, study_resp.text
        study_id = study_resp.json()["id"]

        study2_resp = client.post(
            "/api/v1/studies",
            headers=headers_by_role["IMAGING_STAFF"],
            json={"patient_id": p2_id, "description": "Matrix Anti-IDOR"},
        )
        assert study2_resp.status_code == 201, study2_resp.text
        study2_id = study2_resp.json()["id"]

        # Part 2: 27 Representative API Endpoint Probes x 10 Roles (+ Unauthenticated)
        probes = [
            ("GET", lambda r: "/api/v1/auth/me", None, "Current authenticated actor profile & live grants", set(ROLES_ORDER)),
            ("GET", lambda r: "/api/v1/admin/users", None, "System user management list", {"ADMIN"}),
            ("GET", lambda r: "/api/v1/admin/audit", None, "Immutable security audit log viewer", {"ADMIN"}),
            (
                "POST",
                lambda r: "/api/v1/admin/services",
                lambda: {
                    "code": "MTX-" + uuid4().hex[:5].upper(),
                    "name_vi": "Dịch vụ test",
                    "name_en": "Test service",
                    "category": "LAB",
                    "price": 10000,
                },
                "Create hospital service catalog item",
                {"ADMIN"},
            ),
            ("GET", lambda r: "/api/v1/patients", None, "List/search patient directory (PII redacted by role)", {"DOCTOR", "RECEPTIONIST", "STAFF", "LAB_STAFF", "IMAGING_STAFF", "INPATIENT_STAFF"}),
            (
                "POST",
                lambda r: "/api/v1/reception/patients",
                lambda: {
                    "full_name": "Bệnh Nhân Matrix " + uuid4().hex[:4],
                    "date_of_birth": "1995-04-10",
                    "sex": "FEMALE",
                    "phone": "0905" + str(uuid4().int)[:6],
                },
                "Register new patient at reception",
                {"RECEPTIONIST"},
            ),
            (
                "POST",
                lambda r: f"/api/v1/patients/{p1_id}/history",
                lambda: {"condition": "Dị ứng thời tiết", "status": "ACTIVE", "notes": "Kiểm thử RBAC"},
                "Record longitudinal patient medical history (DOCTOR only)",
                {"DOCTOR"},
            ),
            (
                "POST",
                lambda r: f"/api/v1/patients/{p1_id}/medications",
                lambda: {"name": "Vitamin C", "dosage": "500mg", "frequency": "1 lần/ngày", "active": True},
                "Record longitudinal patient medication (DOCTOR only)",
                {"DOCTOR"},
            ),
            ("GET", lambda r: "/api/v1/encounters", None, "List encounters (clinical fields redacted for non-clinical)", {"DOCTOR", "RECEPTIONIST", "STAFF", "CASHIER", "PHARMACIST", "LAB_STAFF", "IMAGING_STAFF", "INPATIENT_STAFF"}),
            (
                "GET",
                lambda r: f"/api/v1/encounters/{enc_id}",
                None,
                "Get encounter detail (scoped/redacted per role; own encounter for PATIENT)",
                {"DOCTOR", "RECEPTIONIST", "STAFF", "CASHIER", "PHARMACIST", "LAB_STAFF", "IMAGING_STAFF", "INPATIENT_STAFF", "PATIENT"},
            ),
            (
                "GET",
                lambda r: f"/api/v1/encounters/{enc2_id}",
                None,
                "Get ANOTHER patient's encounter (Anti-IDOR 404 for PATIENT1)",
                {"DOCTOR", "RECEPTIONIST", "STAFF", "CASHIER", "PHARMACIST", "LAB_STAFF", "IMAGING_STAFF", "INPATIENT_STAFF"},
            ),
            ("GET", lambda r: f"/api/v1/encounters/{enc_id}/decision-support", None, "Clinical decision support context", {"DOCTOR"}),
            (
                "POST",
                lambda r: f"/api/v1/encounters/{enc_id}/diagnosis",
                lambda: {"code": "J00", "name": "Viêm mũi họng cấp", "notes": "Test"},
                "Record clinical ICD diagnosis",
                {"DOCTOR"},
            ),
            ("GET", lambda r: f"/api/v1/queue/rooms/{room_k01['id']}", None, "Read room queue board (CASHIER excluded from queues.read)", {"DOCTOR", "RECEPTIONIST", "STAFF", "LAB_STAFF", "IMAGING_STAFF", "INPATIENT_STAFF"}),
            ("POST", lambda r: f"/api/v1/queue/rooms/{room_k01['id']}/call-next", None, "Call next ticket in CONSULTATION room (DOCTOR only)", {"DOCTOR"}),
            ("POST", lambda r: f"/api/v1/queue/rooms/{room_lab['id']}/call-next", None, "Call next ticket in LAB room (LAB_STAFF only)", {"LAB_STAFF"}),
            ("POST", lambda r: f"/api/v1/queue/rooms/{room_bill['id']}/call-next", None, "Call next ticket in BILLING room (CASHIER only)", {"CASHIER"}),
            ("GET", lambda r: "/api/v1/diagnostic-orders/queue", None, "Read diagnostic orders queue (LAB/IMAGING/DOCTOR)", {"DOCTOR", "LAB_STAFF", "IMAGING_STAFF"}),
            ("GET", lambda r: "/api/v1/studies?own=false", None, "List imaging studies (staff/doctor all; patient server-forced to own only)", {"DOCTOR", "IMAGING_STAFF", "PATIENT"}),
            ("GET", lambda r: "/api/v1/studies?own=true", None, "List own imaging studies (patient portal)", {"PATIENT"}),
            ("GET", lambda r: f"/api/v1/studies/{study2_id}?own=true", None, "Read another patient's study via ?own=true (Anti-IDOR 404)", set()),
            (
                "POST",
                lambda r: "/api/v1/studies",
                lambda: {"patient_id": p1_id, "description": "Probe study"},
                "Create standalone/imaging study",
                {"IMAGING_STAFF"},
            ),
            (
                "PUT",
                lambda r: f"/api/v1/studies/{study_id}/clinical",
                lambda: {"chief_complaint": "Ho", "history": "Không", "notes": "Kỹ thuật viên ghi nhận trước chụp", "symptoms": []},
                "Save pre-scan study clinical info",
                {"IMAGING_STAFF"},
            ),
            ("GET", lambda r: "/api/v1/billing/queue", None, "Read billing invoice queue", {"CASHIER"}),
            ("GET", lambda r: "/api/v1/pharmacy/queue", None, "Read pharmacy prescription queue", {"PHARMACIST"}),
            ("GET", lambda r: "/api/v1/admissions/queue", None, "Read inpatient admissions & bed map", {"INPATIENT_STAFF"}),
            ("GET", lambda r: "/api/v1/patient/today", None, "Read patient today portal & notifications", {"PATIENT"}),
        ]

        for method, path_fn, json_fn, desc, allowed_roles in probes:
            sample_path = path_fn("ADMIN")
            unauth_resp = client.request(method, sample_path, json=json_fn() if json_fn else None)
            unauth_ok = unauth_resp.status_code == 401
            row = {
                "Category": "API_ENDPOINT",
                "Target": f"{method} {sample_path}",
                "Description": desc,
                "Unauthenticated": f"{unauth_resp.status_code} ({'PASS' if unauth_ok else 'FAIL'})",
            }
            all_ok = unauth_ok
            for role in ROLES_ORDER:
                p = path_fn(role)
                resp = client.request(method, p, headers=headers_by_role[role], json=json_fn() if json_fn else None)
                code = resp.status_code
                if role in allowed_roles:
                    ok = code not in (401, 403) and code < 500
                else:
                    ok = code in (403, 404)
                if not ok:
                    all_ok = False
                row[role] = f"HTTP {code} ({'PASS' if ok else 'FAIL'})"
            row["Overall_Status"] = "PASS" if all_ok else "FAIL"
            rows.append(row)

        idor_enc = client.get(f"/api/v1/encounters/{enc_id}", headers=patient2_headers).status_code
        idor_study = client.get(f"/api/v1/studies/{study_id}?own=true", headers=patient2_headers).status_code
        assert idor_enc == 404 and idor_study == 404, f"Anti-IDOR failed: enc={idor_enc}, study={idor_study}"

    fieldnames = ["Category", "Target", "Description", "Unauthenticated", *ROLES_ORDER, "Overall_Status"]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    failed = [r for r in rows if r["Overall_Status"] != "PASS"]
    print(f"[DONE] Wrote {len(rows)} matrix rows to {csv_path}. Failed rows: {len(failed)}")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
