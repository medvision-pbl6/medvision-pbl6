import re

from fastapi.testclient import TestClient

from tests.conftest import login


def post(client: TestClient, path: str, headers: dict[str, str], body: dict | None = None):
    response = client.post("/api/v1" + path, headers=headers, json=body)
    assert response.status_code in {200, 201, 204}, response.text
    return response.json() if response.content else None


def put(client: TestClient, path: str, headers: dict[str, str], body: dict):
    response = client.put("/api/v1" + path, headers=headers, json=body)
    assert response.status_code == 200, response.text
    return response.json()


def test_outpatient_flow_returns_results_and_completes_pharmacy(client: TestClient) -> None:
    admin = login(client, "admin")
    floor = post(client, "/admin/floors", admin, {"code": "TEST-F1", "name": "Tầng kiểm thử", "sort_order": 1})
    clinic = post(client, "/admin/departments", admin, {
        "code": "TEST-CLINIC", "name_vi": "Khoa khám kiểm thử", "name_en": "Test clinic", "kind": "CLINICAL",
    })
    laboratory = post(client, "/admin/departments", admin, {
        "code": "TEST-LAB", "name_vi": "Xét nghiệm kiểm thử", "name_en": "Test laboratory", "kind": "DIAGNOSTIC",
    })
    clinic_room = post(client, "/admin/rooms", admin, {
        "department_id": clinic["id"], "floor_id": floor["id"], "code": "PK-T", "name": "Phòng khám T", "room_type": "CONSULTATION",
    })
    lab_room = post(client, "/admin/rooms", admin, {
        "department_id": laboratory["id"], "floor_id": floor["id"], "code": "XN-T", "name": "Phòng xét nghiệm T", "room_type": "LAB",
    })
    service = post(client, "/admin/services", admin, {
        "code": "CBC-TEST", "name_vi": "Công thức máu kiểm thử", "name_en": "Test CBC", "category": "LAB",
        "default_department_id": laboratory["id"], "default_room_id": lab_room["id"], "unit": "G/L", "price": "100000",
    })

    receptionist = login(client, "receptionist")
    registration = post(client, "/reception/patients", receptionist, {
        "full_name": "Nguyễn Bệnh Nhân", "date_of_birth": "1990-01-01", "sex": "FEMALE",
        "phone": "0900000001", "citizen_id": "TEST-CCCD-001", "insurance_number": "TEST-BHYT-001",
        "portal_email": "hospital-flow-patient@example.com",
    })
    patient = registration["patient"]
    assert registration["temporary_password"]
    assert re.fullmatch(r"[a-z0-9]+\.\d{4}", registration["username"])
    encounter = post(client, "/encounters", receptionist, {
        "patient_id": patient["id"], "reason_for_visit": "Ho và sốt", "initial_symptoms": "Ho", "priority": "ROUTINE",
    })
    intake = post(client, f"/encounters/{encounter['id']}/intake", receptionist, {
        "department_id": clinic["id"], "room_id": clinic_room["id"], "priority": "ROUTINE",
    })
    assert intake["encounter"]["status"] == "WAITING_CONSULTATION"

    doctor = login(client, "doctor")
    called = post(client, f"/queue/rooms/{clinic_room['id']}/call-next", doctor)
    post(client, f"/queue/tickets/{called['id']}/start", doctor)
    put(client, f"/encounters/{encounter['id']}/consultation", doctor, {
        "initial_symptoms": "Ho, sốt", "symptom_duration": "2 ngày", "physical_examination": "Phổi có ran",
        "vital_signs": "Mạch 80, nhiệt độ 38", "initial_notes": "Theo dõi nhiễm trùng", "organ_system": "RESPIRATORY",
    })
    cds = post(client, f"/encounters/{encounter['id']}/decision-support", doctor)
    assert cds["run"]["provider"] == "development-mock"
    assert cds["suggestions"][0]["support_level"] == "UNASSESSED"
    wrong_destination = client.post(f"/api/v1/encounters/{encounter['id']}/orders", headers=doctor, json={
        "reason": "Không được điều đến phòng khám", "items": [{"service_id": service["id"], "destination_room_id": clinic_room["id"]}],
    })
    assert wrong_destination.status_code == 422
    assert wrong_destination.json()["error"]["code"] == "INVALID_ORDER_DESTINATION"
    order = post(client, f"/encounters/{encounter['id']}/orders", doctor, {
        "reason": "Đánh giá nhiễm trùng", "items": [{"service_id": service["id"]}],
    })
    users = client.get("/api/v1/admin/users?q=lab_staff", headers=admin).json()["items"]
    lab_user = next(row for row in users if row["email"].startswith("lab_staff"))
    post(client, "/admin/staff-assignments", admin, {
        "user_id": lab_user["id"], "department_id": laboratory["id"], "room_id": lab_room["id"], "role_context": "LAB",
    })
    lab_staff = login(client, "lab_staff")
    item = order["items"][0]
    imaging_staff = login(client, "imaging_staff")
    cross_access = client.post(f"/api/v1/diagnostic-items/{item['id']}/start", headers=imaging_staff)
    assert cross_access.status_code == 403
    assert cross_access.json()["error"]["code"] == "DIAGNOSTIC_SERVICE_SCOPE_DENIED"
    post(client, f"/diagnostic-items/{item['id']}/start", lab_staff)
    attachment = client.post(f"/api/v1/diagnostic-items/{item['id']}/attachments?title=result.pdf", headers={**lab_staff, "Content-Type": "application/pdf"}, content=b"%PDF-1.4 test")
    assert attachment.status_code == 201
    result = post(client, f"/diagnostic-items/{item['id']}/result", lab_staff, {
        "value": "12.5", "unit": "G/L", "reference_range": "4-10", "flag": "HIGH", "notes": "Đã xác nhận",
    })
    assert result["value"] == "12.5"

    recalled = post(client, f"/queue/rooms/{clinic_room['id']}/call-next", doctor)
    post(client, f"/queue/tickets/{recalled['id']}/start", doctor)
    active_queue = client.get(f"/api/v1/queue/rooms/{clinic_room['id']}", headers=doctor)
    assert active_queue.status_code == 200
    assert called["id"] not in {row["id"] for row in active_queue.json()}
    detail = client.get(f"/api/v1/encounters/{encounter['id']}", headers=doctor)
    assert detail.status_code == 200
    assert detail.json()["diagnostic_items"][0]["result"]["flag"] == "HIGH"
    post(client, f"/encounters/{encounter['id']}/diagnosis", doctor, {
        "code": "J18", "name": "Viêm phổi", "notes": "Chẩn đoán sau xét nghiệm",
    })
    treatment = post(client, f"/encounters/{encounter['id']}/treatment", doctor, {
        "prescriptions": [{
            "medication": "Amoxicillin", "dose": "500 mg", "frequency": "3 lần/ngày", "duration": "7 ngày",
            "quantity": 21, "strength": "500 mg", "form": "Viên", "route": "Uống", "instructions": "Sau ăn", "notes": "",
        }, {
            "medication": "Paracetamol", "dose": "500 mg", "frequency": "Khi sốt", "duration": "3 ngày",
            "quantity": 6, "strength": "500 mg", "form": "Viên", "route": "Uống", "instructions": "Cách nhau 6 giờ", "notes": "",
        }],
        "activity_advice": "Nghỉ ngơi", "diet_advice": "Uống đủ nước", "follow_up": "Sau 7 ngày",
        "warning_signs": "Khó thở", "notes": "",
    })
    assert treatment["invoice"]["status"] == "PENDING"

    cashier = login(client, "cashier")
    invoice = treatment["invoice"]
    overpayment = client.post(f"/api/v1/invoices/{invoice['id']}/pay", headers=cashier, json={
        "amount": str(int(invoice["total"]) + 1),
    })
    assert overpayment.status_code == 422
    assert overpayment.json()["error"]["code"] == "INVALID_PAYMENT"
    post(client, f"/invoices/{invoice['id']}/pay", cashier, {"amount": invoice["total"]})
    pharmacist = login(client, "pharmacist")
    queue = client.get("/api/v1/pharmacy/queue", headers=pharmacist)
    assert queue.status_code == 200 and len(queue.json()) == 1
    dispense = queue.json()[0]
    dispense_id = dispense["id"]
    post(client, f"/pharmacy/{dispense_id}/preparing", pharmacist)
    for medication in dispense["items"]:
        post(client, f"/pharmacy/{dispense_id}/items/{medication['id']}/dispense", pharmacist)
    post(client, f"/pharmacy/{dispense_id}/ready", pharmacist)
    post(client, f"/pharmacy/{dispense_id}/dispensed", pharmacist)

    patient_login = client.post("/api/v1/auth/login", json={
        "email": registration["username"], "password": registration["temporary_password"],
    })
    assert patient_login.status_code == 200 and patient_login.json()["user"]["must_change_password"]
    patient_headers = {"Authorization": f"Bearer {patient_login.json()['access_token']}"}
    assert client.get("/api/v1/auth/me", headers=patient_headers).status_code == 200
    blocked_visits = client.get("/api/v1/patient/visits", headers=patient_headers)
    assert blocked_visits.status_code == 403
    assert blocked_visits.json()["error"]["code"] == "PASSWORD_CHANGE_REQUIRED"
    changed = client.post("/api/v1/auth/change-password", headers=patient_headers, json={
        "current_password": registration["temporary_password"], "new_password": "Patient-new-password-2026!",
    })
    assert changed.status_code == 204
    visits = client.get("/api/v1/patient/visits", headers=patient_headers)
    assert visits.status_code == 200 and visits.json()[0]["id"] == encounter["id"]
    final = client.get(f"/api/v1/encounters/{encounter['id']}", headers=doctor)
    assert final.json()["status"] == "COMPLETED"


def test_priority_patient_ownership_and_admission_branch(client: TestClient) -> None:
    admin = login(client, "admin")
    floor = post(client, "/admin/floors", admin, {
        "code": "ADMIT-F1", "name": "Tầng nhập viện kiểm thử", "sort_order": 10,
    })
    clinic = post(client, "/admin/departments", admin, {
        "code": "ADMIT-CLINIC", "name_vi": "Khoa khám ưu tiên", "name_en": "Priority clinic", "kind": "CLINICAL",
    })
    inpatient = post(client, "/admin/departments", admin, {
        "code": "ADMIT-WARD", "name_vi": "Khoa nội trú kiểm thử", "name_en": "Test ward", "kind": "INPATIENT",
    })
    clinic_room = post(client, "/admin/rooms", admin, {
        "department_id": clinic["id"], "floor_id": floor["id"], "code": "PK-UU",
        "name": "Phòng khám ưu tiên", "room_type": "CONSULTATION",
    })
    ward_room = post(client, "/admin/rooms", admin, {
        "department_id": inpatient["id"], "floor_id": floor["id"], "code": "NOI-T",
        "name": "Phòng nội trú T", "room_type": "WARD",
    })
    bed = post(client, "/admin/beds", admin, {"room_id": ward_room["id"], "code": "T-01"})
    second_bed = post(client, "/admin/beds", admin, {"room_id": ward_room["id"], "code": "T-02"})
    receptionist = login(client, "receptionist")
    patients = client.get("/api/v1/patients", headers=receptionist).json()["items"]
    patient = next(row for row in patients if row["code"] == "DEMO-P002")

    created: dict[str, dict] = {}
    for priority in ("ROUTINE", "EMERGENCY"):
        encounter = post(client, "/encounters", receptionist, {
            "patient_id": patient["id"], "reason_for_visit": f"Kiểm thử {priority}", "priority": priority,
        })
        post(client, f"/encounters/{encounter['id']}/intake", receptionist, {
            "department_id": clinic["id"], "room_id": clinic_room["id"], "priority": priority,
        })
        created[priority] = encounter

    public_queue = client.get(f"/api/v1/queue-display/{clinic_room['id']}")
    assert public_queue.status_code == 200
    assert public_queue.json()["waiting_count"] == 2
    assert public_queue.json()["currently_serving"] is None
    assert "patient_name" not in public_queue.text

    cashier = login(client, "cashier")
    denied = client.post("/api/v1/encounters", headers=cashier, json={
        "patient_id": patient["id"], "reason_for_visit": "Không được phép",
    })
    assert denied.status_code == 403
    patient_one = login(client, "patient1")
    assert client.get(
        f"/api/v1/encounters/{created['EMERGENCY']['id']}", headers=patient_one,
    ).status_code == 404

    lab_operator = login(client, "lab_staff")
    wrong_role = client.post(f"/api/v1/queue/rooms/{clinic_room['id']}/call-next", headers=lab_operator)
    assert wrong_role.status_code == 403
    assert wrong_role.json()["error"]["code"] == "SERVICE_ROLE_REQUIRED"

    doctor = login(client, "doctor")
    called = post(client, f"/queue/rooms/{clinic_room['id']}/call-next", doctor)
    assert called["encounter_id"] == created["EMERGENCY"]["id"]
    post(client, f"/queue/tickets/{called['id']}/start", doctor)
    admission = post(client, f"/encounters/{created['EMERGENCY']['id']}/admission", doctor, {
        "department_id": inpatient["id"], "reason": "Cần theo dõi nội trú",
    })
    inpatient_staff = login(client, "inpatient_staff")
    queue = client.get("/api/v1/admissions/queue", headers=inpatient_staff)
    assert queue.status_code == 200
    assert any(row["id"] == admission["id"] for row in queue.json())
    assigned = post(
        client, f"/admissions/{admission['id']}/assign-bed",
        inpatient_staff, {"bed_id": bed["id"]},
    )
    assert assigned["status"] == "ADMITTED"
    transferred = post(client, f"/admissions/{admission['id']}/transfer-bed", inpatient_staff, {"bed_id": second_bed["id"]})
    assert transferred["bed_id"] == second_bed["id"]
    discharged = post(client, f"/admissions/{admission['id']}/discharge", inpatient_staff)
    assert discharged["status"] == "DISCHARGED"


def test_reception_can_view_minimum_necessary_patient_summary(client: TestClient) -> None:
    receptionist = login(client, "receptionist")
    created = post(client, "/reception/patients", receptionist, {
        "full_name": "Synthetic Summary Patient", "date_of_birth": "1992-02-02", "sex": "OTHER",
        "phone": "0900000002", "citizen_id": "TEST-SUMMARY-0002", "insurance_number": "BHYT-SUMMARY-1234",
    })["patient"]
    patients = client.get("/api/v1/patients?q=TEST-SUMMARY-0002", headers=receptionist)
    assert patients.status_code == 200
    patient = next(row for row in patients.json()["items"] if row["id"] == created["id"])
    assert "citizen_id" not in patient

    summary = client.get(f"/api/v1/reception/patients/{patient['id']}/summary", headers=receptionist)
    assert summary.status_code == 200
    body = summary.json()
    assert body["code"] == created["code"]
    assert body["citizen_id_masked"].endswith("0002")
    assert body["insurance_number_masked"].endswith("1234")
    assert "citizen_id" not in body
    assert "medical_history" not in body
    assert "medications" not in body
