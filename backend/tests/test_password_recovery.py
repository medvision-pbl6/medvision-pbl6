from fastapi.testclient import TestClient

from tests.conftest import login


def test_reception_completes_verified_patient_password_recovery(client: TestClient) -> None:
    receptionist = login(client, "receptionist")
    registered = client.post("/api/v1/reception/patients", headers=receptionist, json={
        "full_name": "Nguyễn Khôi Phục", "date_of_birth": "1992-08-17", "sex": "MALE",
        "citizen_id": "079092001234", "portal_email": "recovery-patient@example.com",
    })
    assert registered.status_code == 201, registered.text
    account = registered.json()

    initial_patient_login = client.post("/api/v1/auth/login", json={
        "email": account["username"], "password": account["temporary_password"],
    })
    assert initial_patient_login.status_code == 200, initial_patient_login.text
    old_refresh_token = client.cookies.get("medvision_refresh")
    assert old_refresh_token

    requested = client.post("/api/v1/auth/password-recovery-requests", json={
        "identity": account["username"], "citizen_id": "079092001234", "date_of_birth": "1992-08-17",
    })
    assert requested.status_code == 202, requested.text
    assert "password" not in requested.text.lower()

    duplicate = client.post("/api/v1/auth/password-recovery-requests", json={
        "identity": account["username"], "citizen_id": "079092001234", "date_of_birth": "1992-08-17",
    })
    assert duplicate.status_code == 202

    pending = client.get("/api/v1/reception/password-recovery-requests", headers=receptionist)
    assert pending.status_code == 200, pending.text
    row = next(item for item in pending.json() if item["patient_code"] == account["patient"]["code"])
    assert len([item for item in pending.json() if item["patient_code"] == account["patient"]["code"]]) == 1
    assert row["citizen_id_masked"] == "********1234"
    assert "079092001234" not in pending.text

    invalid = client.post(f"/api/v1/reception/password-recovery-requests/{row['id']}/complete", headers=receptionist, json={
        "citizen_id": "079092009999", "date_of_birth": "1992-08-17",
    })
    assert invalid.status_code == 422

    completed = client.post(f"/api/v1/reception/password-recovery-requests/{row['id']}/complete", headers=receptionist, json={
        "citizen_id": "079092001234", "date_of_birth": "1992-08-17",
    })
    assert completed.status_code == 200, completed.text
    temporary_password = completed.json()["temporary_password"]
    assert len(temporary_password) >= 12

    replay = client.post(f"/api/v1/reception/password-recovery-requests/{row['id']}/complete", headers=receptionist, json={
        "citizen_id": "079092001234", "date_of_birth": "1992-08-17",
    })
    assert replay.status_code == 409

    revoked = client.post("/api/v1/auth/refresh", headers={"Cookie": f"medvision_refresh={old_refresh_token}"})
    assert revoked.status_code == 401

    sign_in = client.post("/api/v1/auth/login", json={"email": account["username"], "password": temporary_password})
    assert sign_in.status_code == 200, sign_in.text
    assert sign_in.json()["user"]["must_change_password"] is True
    patient_headers = {"Authorization": "Bearer " + sign_in.json()["access_token"]}
    changed = client.post("/api/v1/auth/change-password", headers=patient_headers, json={
        "current_password": temporary_password, "new_password": "ChangedPassword!2026",
    })
    assert changed.status_code == 204, changed.text
    me = client.get("/api/v1/auth/me", headers=patient_headers)
    assert me.status_code == 200
    assert me.json()["must_change_password"] is False


def test_patient_list_masks_citizen_identifier(client: TestClient) -> None:
    receptionist = login(client, "receptionist")
    created = client.post("/api/v1/reception/patients", headers=receptionist, json={
        "full_name": "Nguyễn Che CCCD", "date_of_birth": "1994-01-01", "sex": "FEMALE",
        "citizen_id": "012345678901",
    })
    assert created.status_code == 201
    listing = client.get("/api/v1/patients?q=Nguyễn Che CCCD", headers=receptionist)
    assert listing.status_code == 200
    item = listing.json()["items"][0]
    assert item["citizen_id_masked"] == "********8901"
    assert "citizen_id" not in item
    assert "012345678901" not in listing.text


def test_patient_phone_login_and_recovery_by_phone(client: TestClient) -> None:
    receptionist = login(client, "receptionist")
    registered = client.post("/api/v1/reception/patients", headers=receptionist, json={
        "full_name": "Trần Bệnh Nhân SĐT", "date_of_birth": "1995-05-20", "sex": "FEMALE",
        "phone": "0987654321", "citizen_id": "079095009876",
        "portal_email": "patient-phone-test@example.com",
    })
    assert registered.status_code == 201, registered.text
    account = registered.json()
    temp_pw = account["temporary_password"]

    login_local = client.post("/api/v1/auth/login", json={"email": "0987654321", "password": temp_pw})
    assert login_local.status_code == 200, login_local.text
    assert login_local.json()["user"]["display_name"] == "Trần Bệnh Nhân SĐT"

    login_intl = client.post("/api/v1/auth/login", json={"email": "+84987654321", "password": temp_pw})
    assert login_intl.status_code == 200, login_intl.text
    assert login_intl.json()["user"]["display_name"] == "Trần Bệnh Nhân SĐT"

    bad_login = client.post("/api/v1/auth/login", json={"email": "0987654321", "password": "WrongPassword123!"})
    assert bad_login.status_code == 401

    recovery_req = client.post("/api/v1/auth/password-recovery-requests", json={
        "identity": "0987654321", "citizen_id": "079095009876", "date_of_birth": "1995-05-20",
    })
    assert recovery_req.status_code == 202, recovery_req.text
