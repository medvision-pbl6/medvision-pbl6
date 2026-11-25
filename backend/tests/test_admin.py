from uuid import uuid4

from fastapi.testclient import TestClient

from tests.conftest import login


def test_admin_lifecycle_revokes_sessions_and_audit_is_restricted(client: TestClient) -> None:
    staff = login(client)
    assert client.get("/api/v1/admin/users", headers=staff).status_code == 403
    assert client.get("/api/v1/admin/audit", headers=staff).status_code == 403
    assert client.get("/api/v1/admin/permissions", headers=staff).status_code == 403
    assert client.get("/api/v1/admin/ai-jobs", headers=staff).status_code == 403
    admin = login(client, "admin")
    permissions = client.get("/api/v1/admin/permissions", headers=admin).json()
    assert any(p["code"] == "reports.read-own" and "PATIENT" in p["roles"] for p in permissions)
    assert client.get("/api/v1/admin/ai-jobs?status=INVALID", headers=admin).status_code == 422
    assert client.get("/api/v1/admin/ai-jobs/" + str(uuid4()), headers=admin).status_code == 404
    me = client.get("/api/v1/auth/me", headers=admin).json()
    assert client.patch("/api/v1/admin/users/" + me["id"], headers=admin, json={
        "display_name": me["display_name"], "is_active": False, "roles": ["ADMIN"],
    }).status_code == 409
    email = "test-" + uuid4().hex + "@example.com"
    password = "Synthetic-admin-test-2026!"
    created = client.post("/api/v1/admin/users", headers=admin, json={
        "email": email, "display_name": "Synthetic account", "password": password, "roles": ["STAFF"],
    })
    assert created.status_code == 201, created.text
    user = created.json()
    assert "password_hash" not in user
    auth = client.post("/api/v1/auth/login", json={"email": email, "password": password}).json()
    token = {"Authorization": "Bearer " + auth["access_token"]}
    assert client.get("/api/v1/patients", headers=token).status_code == 200
    changed = client.patch("/api/v1/admin/users/" + user["id"], headers=admin, json={
        "display_name": "Synthetic account", "is_active": True, "roles": ["PATIENT"],
    })
    assert changed.status_code == 200, changed.text
    assert client.get("/api/v1/patients", headers=token).status_code == 401
    assert client.get("/api/v1/admin/roles", headers=admin).status_code == 200
    dashboard = client.get("/api/v1/admin/dashboard", headers=admin)
    assert dashboard.status_code == 200, dashboard.text
    assert "INTEGRATION_API_TOKEN" not in dashboard.text
    audit = client.get("/api/v1/admin/audit?action=admin.user", headers=admin).json()
    assert audit["total"] >= 2
    assert password not in str(audit)

    receptionist = login(client, "receptionist")
    imaging_staff = login(client, "imaging_staff")
    assert client.post("/api/v1/patients", headers=admin, json={
        "full_name": "Admin clinical write blocked", "date_of_birth": "1990-01-01", "sex": "UNKNOWN",
    }).status_code == 403
    assert client.get("/api/v1/patients", headers=admin).status_code == 403

    patient = client.post("/api/v1/patients", headers=receptionist, json={
        "full_name": "Synthetic linked patient", "date_of_birth": "1990-01-01", "sex": "UNKNOWN",
    }).json()
    linked = client.post(f"/api/v1/patients/{patient['id']}/portal-account", headers=receptionist, json={"email": email})
    assert linked.status_code == 200 and linked.json()["user_id"] == user["id"]
    assert client.post(f"/api/v1/patients/{patient['id']}/portal-account", headers=receptionist,
                       json={"email": email}).status_code == 409
    assert client.patch("/api/v1/admin/users/" + user["id"], headers=admin, json={
        "display_name": "Synthetic multi-role account", "is_active": True, "roles": ["PATIENT", "IMAGING_STAFF"],
    }).status_code == 200
    auth = client.post("/api/v1/auth/login", json={"email": email, "password": password}).json()
    combined = {"Authorization": "Bearer " + auth["access_token"]}
    other_patient = next(p for p in client.get("/api/v1/patients", headers=imaging_staff).json()["items"]
                         if p["code"] == "DEMO-P001")
    other_study = client.post("/api/v1/studies", headers=imaging_staff, json={
        "patient_id": other_patient["id"], "description": "Synthetic ownership test",
    }).json()
    assert client.get(f"/api/v1/studies/{other_study['id']}", headers=combined).status_code == 200
    assert client.get(f"/api/v1/studies/{other_study['id']}?own=true", headers=combined).status_code == 404
    assert all(row["patient_id"] == patient["id"] for row in client.get("/api/v1/studies?own=true", headers=combined).json()["items"])
    assert client.get(f"/api/v1/studies/{other_study['id']}/reports", headers=combined).status_code == 404
