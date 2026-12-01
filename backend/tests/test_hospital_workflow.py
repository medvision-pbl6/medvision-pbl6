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
    assert registration["username"] == "TEST-CCCD-001"
    assert registration["temporary_password"] == "0900000001"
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


    duplicate_cccd = client.post("/api/v1/reception/patients", headers=receptionist, json={
        "full_name": "Duplicate CCCD Patient", "date_of_birth": "1993-03-03", "sex": "MALE",
        "phone": "0900000009", "citizen_id": "TEST-SUMMARY-0002",
    })
    assert duplicate_cccd.status_code == 409
    assert duplicate_cccd.json()["error"]["code"] == "DUPLICATE_CITIZEN_ID"

    duplicate_bhyt = client.post("/api/v1/reception/patients", headers=receptionist, json={
        "full_name": "Duplicate BHYT Patient", "date_of_birth": "1993-03-03", "sex": "MALE",
        "phone": "0900000010", "insurance_number": "BHYT-SUMMARY-1234",
    })
    assert duplicate_bhyt.status_code == 409
    assert duplicate_bhyt.json()["error"]["code"] == "DUPLICATE_INSURANCE_NUMBER"


def test_role_queue_scoping_bed_double_assign_and_admin_all_roles(client: TestClient) -> None:
    admin = login(client, "admin")
    floor = post(client, "/admin/floors", admin, {"code": "GUARD-F1", "name": "Tầng bảo vệ", "sort_order": 20})
    clinic = post(client, "/admin/departments", admin, {
        "code": "GUARD-CL", "name_vi": "Khoa khám bảo vệ", "name_en": "Guard clinic", "kind": "CLINICAL",
    })
    inpatient = post(client, "/admin/departments", admin, {
        "code": "GUARD-WD", "name_vi": "Khoa nội trú bảo vệ", "name_en": "Guard ward", "kind": "INPATIENT",
    })
    imaging_dept = post(client, "/admin/departments", admin, {
        "code": "GUARD-IM", "name_vi": "Chẩn đoán hình ảnh bảo vệ", "name_en": "Guard imaging", "kind": "DIAGNOSTIC",
    })
    clinic_room = post(client, "/admin/rooms", admin, {
        "department_id": clinic["id"], "floor_id": floor["id"], "code": "PK-G", "name": "Phòng khám G", "room_type": "CONSULTATION",
    })
    imaging_room = post(client, "/admin/rooms", admin, {
        "department_id": imaging_dept["id"], "floor_id": floor["id"], "code": "CD-G", "name": "Phòng XQ G", "room_type": "IMAGING",
    })
    ward_room = post(client, "/admin/rooms", admin, {
        "department_id": inpatient["id"], "floor_id": floor["id"], "code": "NT-G", "name": "Phòng nội trú G", "room_type": "WARD",
    })
    auto_service = post(client, "/admin/services", admin, {
        "code": "XR-GUARD", "name_vi": "X-quang ngực bảo vệ", "name_en": "Guard CXR",
        "category": "IMAGING", "default_room_id": imaging_room["id"], "price": "150000",
    })
    assert auto_service["default_department_id"] == imaging_dept["id"]

    bed_a = post(client, "/admin/beds", admin, {"room_id": ward_room["id"], "code": "G-01"})
    bed_b = post(client, "/admin/beds", admin, {"room_id": ward_room["id"], "code": "G-02"})

    lab_staff = login(client, "lab_staff")
    imaging_staff = login(client, "imaging_staff")
    assert client.get("/api/v1/diagnostic-orders/queue?category=IMAGING", headers=lab_staff).status_code == 403
    assert client.get("/api/v1/diagnostic-orders/queue?category=LAB", headers=imaging_staff).status_code == 403

    receptionist = login(client, "receptionist")
    reg = post(client, "/reception/patients", receptionist, {
        "full_name": "Bệnh Nhân Bảo Vệ", "date_of_birth": "1988-08-08", "sex": "MALE",
        "citizen_id": "GUARD-CCCD-8888",
    })
    patient_id = reg["patient"]["id"]
    enc = post(client, "/encounters", receptionist, {
        "patient_id": patient_id, "reason_for_visit": "Đau ngực", "priority": "URGENT",
    })
    dup_enc = client.post("/api/v1/encounters", headers=receptionist, json={
        "patient_id": patient_id, "reason_for_visit": "Bấm nhầm lần 2", "priority": "URGENT",
    })
    assert dup_enc.status_code == 409
    assert dup_enc.json()["error"]["code"] == "ACTIVE_ENCOUNTER_EXISTS"

    post(client, f"/encounters/{enc['id']}/intake", receptionist, {
        "department_id": clinic["id"], "room_id": clinic_room["id"], "priority": "URGENT",
    })
    doctor = login(client, "doctor")
    called = post(client, f"/queue/rooms/{clinic_room['id']}/call-next", doctor)
    post(client, f"/queue/tickets/{called['id']}/start", doctor)
    adm = post(client, f"/encounters/{enc['id']}/admission", doctor, {
        "department_id": inpatient["id"], "reason": "Theo dõi nội trú",
    })
    inpatient_staff = login(client, "inpatient_staff")
    post(client, f"/admissions/{adm['id']}/assign-bed", inpatient_staff, {"bed_id": bed_a["id"]})
    double_assign = client.post(
        f"/api/v1/admissions/{adm['id']}/assign-bed",
        headers=inpatient_staff,
        json={"bed_id": bed_b["id"]},
    )
    assert double_assign.status_code == 409
    assert double_assign.json()["error"]["code"] == "ADMISSION_ALREADY_ASSIGNED"

    all_roles_user = client.post("/api/v1/admin/users", headers=admin, json={
        "email": "hospital-ops-multi@example.com",
        "display_name": "Hospital Ops Multi Role",
        "password": "Test-only-password-2026!",
        "roles": ["RECEPTIONIST", "CASHIER", "PHARMACIST", "INPATIENT_STAFF", "LAB_STAFF", "IMAGING_STAFF"],
    })
    assert all_roles_user.status_code == 201, all_roles_user.text
    assert set(all_roles_user.json()["roles"]) == {
        "RECEPTIONIST", "CASHIER", "PHARMACIST", "INPATIENT_STAFF", "LAB_STAFF", "IMAGING_STAFF",
    }


def test_phase2_backend_hardening_edge_cases(client: TestClient) -> None:
    admin = login(client, "admin")
    receptionist = login(client, "receptionist")
    doctor = login(client, "doctor")
    imaging_staff = login(client, "imaging_staff")
    cashier = login(client, "cashier")
    inpatient_staff = login(client, "inpatient_staff")

    # 1. Admin RoleName: single role, duplicate role deduplication, and invalid role rejection
    for role_name in ("RECEPTIONIST", "IMAGING_STAFF", "INPATIENT_STAFF", "PHARMACIST", "ADMIN"):
        res = client.post("/api/v1/admin/users", headers=admin, json={
            "email": f"single-{role_name.lower()}@example.com",
            "display_name": f"Single {role_name}",
            "password": "Test-only-password-2026!",
            "roles": [role_name, role_name],
        })
        assert res.status_code == 201, res.text
        assert res.json()["roles"] == [role_name]

    invalid_role = client.post("/api/v1/admin/users", headers=admin, json={
        "email": "invalid-role@example.com",
        "display_name": "Invalid Role",
        "password": "Test-only-password-2026!",
        "roles": ["SUPER_ROOT"],
    })
    assert invalid_role.status_code == 422

    empty_roles = client.post("/api/v1/admin/users", headers=admin, json={
        "email": "empty-roles@example.com",
        "display_name": "Empty Roles",
        "password": "Test-only-password-2026!",
        "roles": [],
    })
    assert empty_roles.status_code == 422

    # 2. Patient Registration & Update: multiple empty CCCD/BHYT allowed, case/space normalized duplicate rejected
    no_bhyt_1 = post(client, "/reception/patients", receptionist, {
        "full_name": "Bệnh Nhân Không BHYT 1", "date_of_birth": "1995-01-01", "sex": "FEMALE",
        "citizen_id": "", "insurance_number": "",
    })
    no_bhyt_2 = post(client, "/reception/patients", receptionist, {
        "full_name": "Bệnh Nhân Không BHYT 2", "date_of_birth": "1996-02-02", "sex": "MALE",
        "citizen_id": "   ", "insurance_number": "   ",
    })
    assert no_bhyt_1["patient"]["id"] != no_bhyt_2["patient"]["id"]
    assert no_bhyt_1["insurance_policy"] is None
    assert no_bhyt_2["insurance_policy"] is None

    with_ids = post(client, "/reception/patients", receptionist, {
        "full_name": "Bệnh Nhân Có CCCD BHYT", "date_of_birth": "1990-05-10", "sex": "FEMALE",
        "citizen_id": "  079090009999  ", "insurance_number": "  dn479090009999  ",
    })
    assert with_ids["patient"]["citizen_id"] == "079090009999"
    assert with_ids["patient"]["insurance_number"] == "DN479090009999"
    assert with_ids["insurance_policy"]["policy_number"] == "DN479090009999"

    dup_bhyt_case = client.post("/api/v1/reception/patients", headers=receptionist, json={
        "full_name": "Trùng BHYT Khác Hoa Thường", "date_of_birth": "1991-01-01", "sex": "MALE",
        "insurance_number": "DN479090009999",
    })
    assert dup_bhyt_case.status_code == 409
    assert dup_bhyt_case.json()["error"]["code"] == "DUPLICATE_INSURANCE_NUMBER"

    patch_dup = client.patch(f"/api/v1/patients/{no_bhyt_1['patient']['id']}", headers=receptionist, json={
        "full_name": "Bệnh Nhân Không BHYT 1", "citizen_id": "079090009999", "insurance_number": "",
    })
    assert patch_dup.status_code == 409
    assert patch_dup.json()["error"]["code"] == "DUPLICATE_CITIZEN_ID"

    # 3. Setup rooms/services for Encounter + ClinicalInformation + Cashier + Inpatient checks
    floor = post(client, "/admin/floors", admin, {"code": "P2-F1", "name": "Tầng P2", "sort_order": 30})
    clinic = post(client, "/admin/departments", admin, {
        "code": "P2-CL", "name_vi": "Khoa Nội P2", "name_en": "P2 Clinic", "kind": "CLINICAL",
    })
    imaging_dept = post(client, "/admin/departments", admin, {
        "code": "P2-IM", "name_vi": "Khoa CĐHA P2", "name_en": "P2 Imaging", "kind": "DIAGNOSTIC",
    })
    billing_dept = post(client, "/admin/departments", admin, {
        "code": "P2-BL", "name_vi": "Tài chính P2", "name_en": "P2 Billing", "kind": "ADMIN",
    })
    inpatient_dept = post(client, "/admin/departments", admin, {
        "code": "P2-IP", "name_vi": "Nội trú P2", "name_en": "P2 Inpatient", "kind": "INPATIENT",
    })
    clinic_room = post(client, "/admin/rooms", admin, {
        "department_id": clinic["id"], "floor_id": floor["id"], "code": "P2-PK", "name": "Phòng khám P2", "room_type": "CONSULTATION",
    })
    imaging_room = post(client, "/admin/rooms", admin, {
        "department_id": imaging_dept["id"], "floor_id": floor["id"], "code": "P2-XQ", "name": "Phòng XQ P2", "room_type": "IMAGING",
    })
    post(client, "/admin/rooms", admin, {
        "department_id": billing_dept["id"], "floor_id": floor["id"], "code": "P2-VP", "name": "Viện phí P2", "room_type": "BILLING",
    })
    ward_room = post(client, "/admin/rooms", admin, {
        "department_id": inpatient_dept["id"], "floor_id": floor["id"], "code": "P2-NT", "name": "Buồng bệnh P2", "room_type": "WARD",
    })
    bed_1 = post(client, "/admin/beds", admin, {"room_id": ward_room["id"], "code": "P2-B01"})
    bed_2 = post(client, "/admin/beds", admin, {"room_id": ward_room["id"], "code": "P2-B02"})
    xr_service = post(client, "/admin/services", admin, {
        "code": "P2-CXR", "name_vi": "Chụp X-quang ngực P2", "name_en": "P2 CXR",
        "category": "IMAGING", "default_room_id": imaging_room["id"], "price": "175000.00",
    })

    # 4. Encounter creation -> intake -> consultation -> imaging study with exact ClinicalInformation linkage
    enc1 = post(client, "/encounters", receptionist, {
        "patient_id": with_ids["patient"]["id"],
        "reason_for_visit": "Ho kéo dài và khó thở khi gắng sức",
        "initial_symptoms": "Ho khan 10 ngày, tức ngực nhẹ",
        "initial_notes": "Không sốt",
        "priority": "ROUTINE",
    })
    intake1 = post(client, f"/encounters/{enc1['id']}/intake", receptionist, {
        "department_id": clinic["id"], "room_id": clinic_room["id"], "priority": "ROUTINE",
    })
    assert intake1["encounter"]["status"] == "WAITING_CONSULTATION"
    assert intake1["ticket"]["status"] == "WAITING"

    called1 = post(client, f"/queue/rooms/{clinic_room['id']}/call-next", doctor)
    post(client, f"/queue/tickets/{called1['id']}/start", doctor)
    order1 = post(client, f"/encounters/{enc1['id']}/orders", doctor, {
        "reason": "Đánh giá nhu mô phổi",
        "items": [{"service_id": xr_service["id"], "priority": "URGENT", "notes": "Tư thế thẳng PA"}],
    })
    item1_id = order1["items"][0]["id"]
    study1 = post(client, f"/diagnostic-items/{item1_id}/imaging-study", imaging_staff)
    assert study1["patient_id"] == with_ids["patient"]["id"]
    assert study1["encounter_id"] == enc1["id"]
    assert study1["diagnostic_order_item_id"] == item1_id

    study1_clinical = client.get(f"/api/v1/studies/{study1['id']}/clinical", headers=doctor)
    assert study1_clinical.status_code == 200
    clinical_info = study1_clinical.json()
    assert clinical_info["chief_complaint"] == "Ho kéo dài và khó thở khi gắng sức"
    assert clinical_info["history"] == "Ho khan 10 ngày, tức ngực nhẹ"
    assert clinical_info["notes"] == "Tư thế thẳng PA"

    # Calling create_imaging_study again returns existing study without overwriting ClinicalInformation
    study1_again = post(client, f"/diagnostic-items/{item1_id}/imaging-study", imaging_staff)
    assert study1_again["id"] == study1["id"]

    # Complete imaging item so doctor can reconsult, diagnose, plan treatment, and bill
    img_called = post(client, f"/queue/rooms/{imaging_room['id']}/call-next", imaging_staff)
    post(client, f"/queue/tickets/{img_called['id']}/start", imaging_staff)
    post(client, f"/diagnostic-items/{item1_id}/start", imaging_staff)
    post(client, f"/diagnostic-items/{item1_id}/result", imaging_staff, {
        "value": "Không thấy tổn thương đông đặc nhu mô phổi", "flag": "NORMAL", "notes": "Đã chụp PA",
    })
    re_called = post(client, f"/queue/rooms/{clinic_room['id']}/call-next", doctor)
    post(client, f"/queue/tickets/{re_called['id']}/start", doctor)
    post(client, f"/encounters/{enc1['id']}/diagnosis", doctor, {
        "code": "J20", "name": "Viêm phế quản cấp", "notes": "Điều trị ngoại trú",
    })
    treatment1 = post(client, f"/encounters/{enc1['id']}/treatment", doctor, {
        "prescriptions": [],
        "activity_advice": "Nghỉ ngơi",
        "follow_up": "Tái khám sau 5 ngày",
    })
    invoice1 = treatment1["invoice"]
    assert float(invoice1["total"]) == 175000.0
    assert float(invoice1["paid_amount"]) == 0.0

    # 5. Cashier queue Decimal precision, under/over payment rejection, and duplicate payment protection
    b_queue = client.get("/api/v1/billing/queue", headers=cashier).json()
    queued_inv = next(row for row in b_queue if row["id"] == invoice1["id"])
    assert float(queued_inv["total"]) == 175000.0
    assert float(queued_inv["paid_amount"]) == 0.0
    assert queued_inv["outstanding_amount"] == "175000.00"
    assert float(queued_inv["items"][0]["unit_price"]) == 175000.0
    assert queued_inv["items"][0]["quantity"] == 1
    assert queued_inv["items"][0]["amount"] == "175000.00"

    if queued_inv.get("location"):
        b_room_id = queued_inv["location"]["room_id"]
        b_called = post(client, f"/queue/rooms/{b_room_id}/call-next", cashier)
        post(client, f"/queue/tickets/{b_called['id']}/start", cashier)

    wrong_amount = client.post(f"/api/v1/invoices/{invoice1['id']}/pay", headers=cashier, json={
        "amount": "100000.00", "payment_method": "CASH",
    })
    assert wrong_amount.status_code == 422
    assert wrong_amount.json()["error"]["code"] == "INVALID_PAYMENT"

    paid_inv = post(client, f"/invoices/{invoice1['id']}/pay", cashier, {
        "amount": "175000.00", "payment_method": "TRANSFER", "reference": "TXN-P2-001",
    })
    assert paid_inv["status"] == "PAID"
    assert float(paid_inv["paid_amount"]) == 175000.0

    duplicate_pay = client.post(f"/api/v1/invoices/{invoice1['id']}/pay", headers=cashier, json={
        "amount": "175000.00", "payment_method": "TRANSFER",
    })
    assert duplicate_pay.status_code == 422
    assert duplicate_pay.json()["error"]["code"] == "INVALID_PAYMENT"

    # 6. Subsequent encounter for same patient after completion + Inpatient assign/transfer/discharge bed states
    enc2 = post(client, "/encounters", receptionist, {
        "patient_id": with_ids["patient"]["id"],
        "reason_for_visit": "Khó thở tăng, xin nhập viện theo dõi",
        "priority": "URGENT",
    })
    assert enc2["id"] != enc1["id"]
    post(client, f"/encounters/{enc2['id']}/intake", receptionist, {
        "department_id": clinic["id"], "room_id": clinic_room["id"], "priority": "URGENT",
    })
    called2 = post(client, f"/queue/rooms/{clinic_room['id']}/call-next", doctor)
    post(client, f"/queue/tickets/{called2['id']}/start", doctor)
    adm2 = post(client, f"/encounters/{enc2['id']}/admission", doctor, {
        "department_id": inpatient_dept["id"], "reason": "Theo dõi hô hấp nội trú",
    })
    assigned = post(client, f"/admissions/{adm2['id']}/assign-bed", inpatient_staff, {"bed_id": bed_1["id"]})
    assert assigned["status"] == "ADMITTED"
    assert assigned["bed_id"] == bed_1["id"]

    transferred = post(client, f"/admissions/{adm2['id']}/transfer-bed", inpatient_staff, {"bed_id": bed_2["id"]})
    assert transferred["bed_id"] == bed_2["id"]

    # After transfer, bed_1 is AVAILABLE again and bed_2 is OCCUPIED
    adm_queue = client.get("/api/v1/admissions/queue", headers=inpatient_staff).json()
    current_adm = next(row for row in adm_queue if row["id"] == adm2["id"])
    available_bed_ids = {b["id"] for b in current_adm["available_beds"]}
    assert bed_1["id"] in available_bed_ids
    assert bed_2["id"] not in available_bed_ids

    discharged = post(client, f"/admissions/{adm2['id']}/discharge", inpatient_staff)
    assert discharged["status"] == "DISCHARGED"
    enc2_after = client.get(f"/api/v1/encounters/{enc2['id']}", headers=doctor).json()
    assert enc2_after["status"] == "COMPLETED"



def test_blank_diagnostic_result_value_is_rejected() -> None:
    import pytest
    from pydantic import ValidationError

    from app.modules.hospital.schemas import ResultInput

    with pytest.raises(ValidationError):
        ResultInput(value="   ", unit="G/L", reference_range="4.0 - 10.0", flag="NORMAL")


def test_reception_encounters_date_filter_and_cccd_phone_default_credentials(client: TestClient) -> None:
    from datetime import datetime
    from zoneinfo import ZoneInfo

    admin = login(client, "admin")
    receptionist = login(client, "receptionist")

    floor = post(client, "/admin/floors", admin, {"code": "REC-D-F1", "name": "Tầng Lễ tân Ngày", "sort_order": 40})
    clinic = post(client, "/admin/departments", admin, {
        "code": "REC-D-CL", "name_vi": "Khoa Khám Theo Ngày", "name_en": "Date Clinic", "kind": "CLINICAL",
    })
    clinic_room = post(client, "/admin/rooms", admin, {
        "department_id": clinic["id"], "floor_id": floor["id"], "code": "PK-RD",
        "name": "Phòng khám Theo Ngày", "room_type": "CONSULTATION",
    })

    checkin = post(client, "/reception/check-in", receptionist, {
        "new_patient": {
            "full_name": "Phạm Văn Tiếp Đón Ngày",
            "date_of_birth": "1994-09-12",
            "sex": "MALE",
            "phone": "0905667788",
            "citizen_id": "048094112233",
            "insurance_number": "DN4480941122334",
        },
        "reason_for_visit": "Khám tổng quát định kỳ",
        "initial_symptoms": "Mệt nhẹ buổi chiều",
        "priority": "ROUTINE",
        "department_id": clinic["id"],
        "room_id": clinic_room["id"],
    })
    assert checkin["credentials"]["username"] == "048094112233"
    assert checkin["credentials"]["temporary_password"] == "0905667788"

    # Patient signs in with CCCD as username and Phone as initial password
    patient_login = client.post("/api/v1/auth/login", json={
        "email": "048094112233",
        "password": "0905667788",
    })
    assert patient_login.status_code == 200, patient_login.text
    assert patient_login.json()["user"]["display_name"] == "Phạm Văn Tiếp Đón Ngày"

    today_vn = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date().isoformat()
    today_list = client.get(
        f"/api/v1/encounters?from_date={today_vn}&to_date={today_vn}&department_id={clinic['id']}",
        headers=receptionist,
    )
    assert today_list.status_code == 200, today_list.text
    items = today_list.json()["items"]
    assert len(items) == 1
    assert items[0]["id"] == checkin["encounter"]["id"]
    assert items[0]["department_name"] == "Khoa Khám Theo Ngày"
    assert items[0]["room_code"] == "PK-RD"
    assert items[0]["ticket_number"] == checkin["ticket"]["ticket_number"]
    assert "citizen_id" not in items[0]

    past_list = client.get(
        f"/api/v1/encounters?from_date=2020-01-01&to_date=2020-01-01&department_id={clinic['id']}",
        headers=receptionist,
    )
    assert past_list.status_code == 200
    assert past_list.json()["total"] == 0

    bad_range = client.get(
        "/api/v1/encounters?from_date=2026-11-27&to_date=2026-11-20",
        headers=receptionist,
    )
    assert bad_range.status_code == 422
    assert bad_range.json()["error"]["code"] == "INVALID_DATE_RANGE"
