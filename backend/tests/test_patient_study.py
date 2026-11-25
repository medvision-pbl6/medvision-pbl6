from fastapi.testclient import TestClient

from tests.conftest import login


def test_imaging_staff_patient_study_clinical_and_patient_isolation(client: TestClient) -> None:
    imaging_staff = login(client, "imaging_staff")
    patients = client.get("/api/v1/patients", headers=imaging_staff).json()["items"]
    patient1 = next(p for p in patients if p["code"] == "DEMO-P001")
    response = client.post("/api/v1/studies", headers=imaging_staff, json={
        "patient_id": patient1["id"], "description": "Test chest examination",
    })
    assert response.status_code == 201, response.text
    study_id = response.json()["id"]
    clinical = {"chief_complaint": "Synthetic test symptom", "symptoms": [{"name": "Synthetic cough"}]}
    assert client.put(f"/api/v1/studies/{study_id}/clinical", headers=imaging_staff, json=clinical).status_code == 200
    assert client.post(f"/api/v1/studies/{study_id}/laboratory", headers=imaging_staff,
                       json={"test_name": "Test lab", "value": "1", "unit": "unit"}).status_code == 201
    patient = login(client, "patient1")
    assert client.get(f"/api/v1/studies/{study_id}", headers=patient).status_code == 200
    assert client.get(f"/api/v1/studies/{study_id}/clinical", headers=patient).status_code == 403
    assert client.get("/api/v1/patients", headers=patient).status_code == 403
    assert client.post("/api/v1/studies", headers=patient, json={
        "patient_id": patient1["id"], "description": "Not permitted",
    }).status_code == 403
    other = login(client, "patient2")
    assert client.get(f"/api/v1/studies/{study_id}", headers=other).status_code == 404
    assert study_id not in {row["id"] for row in client.get("/api/v1/studies", headers=other).json()["items"]}


def test_staff_guidance_role_is_read_only(client: TestClient) -> None:
    staff = login(client, "staff")
    receptionist = login(client, "receptionist")
    doctor = login(client, "doctor")
    assert client.get("/api/v1/hospital/departments", headers=staff).status_code == 200
    patients = client.get("/api/v1/patients?q=DEMO", headers=staff)
    assert patients.status_code == 200
    patient1 = next(p for p in patients.json()["items"] if p["code"] == "DEMO-P001")
    assert "citizen_id" not in patient1 and "insurance_number" not in patient1
    assert "citizen_id_masked" in patient1 and "insurance_number_masked" in patient1

    summary = client.get(f"/api/v1/reception/patients/{patient1['id']}/summary", headers=staff)
    assert summary.status_code == 200
    assert "citizen_id_masked" in summary.json()

    # Guidance STAFF cannot fetch raw clinical patient detail, while DOCTOR can record medical history
    assert client.get(f"/api/v1/patients/{patient1['id']}", headers=staff).status_code == 403
    assert client.post(f"/api/v1/patients/{patient1['id']}/history", headers=receptionist,
                       json={"description": "Receptionist blocked from clinical history"}).status_code == 403
    assert client.post(f"/api/v1/patients/{patient1['id']}/history", headers=doctor,
                       json={"description": "Doctor recorded clinical history"}).status_code == 201

    # Write & clinical/DICOM operations are strictly blocked for guidance STAFF
    assert client.post("/api/v1/patients", headers=staff, json={
        "full_name": "Blocked Staff Write", "date_of_birth": "1990-01-01", "sex": "UNKNOWN",
    }).status_code == 403
    assert client.get("/api/v1/studies", headers=staff).status_code == 403
    assert client.post("/api/v1/studies", headers=staff, json={
        "patient_id": patient1["id"], "description": "Blocked study create",
    }).status_code == 403


def test_no_arbitrary_study_state_and_birthdate_validation(client: TestClient) -> None:
    imaging_staff = login(client, "imaging_staff")
    receptionist = login(client, "receptionist")
    patient = client.get("/api/v1/patients", headers=imaging_staff).json()["items"][0]
    assert client.post("/api/v1/studies", headers=imaging_staff, json={
        "patient_id": patient["id"], "description": "Invalid", "status": "RELEASED",
    }).status_code == 422
    assert client.post("/api/v1/patients", headers=receptionist, json={
        "full_name": "Test", "date_of_birth": "2999-01-01", "sex": "UNKNOWN",
    }).status_code == 422
