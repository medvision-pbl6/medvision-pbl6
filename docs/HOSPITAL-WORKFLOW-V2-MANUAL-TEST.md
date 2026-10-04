# Hospital Workflow V2 — Manual testing guide

Updated: 2026-09-26

## Start and verify

```powershell
docker compose up -d
docker compose ps
docker compose exec -T backend alembic current
```

Open `http://localhost:5173`. Demo accounts use the password in `DEV_SEED_PASSWORD` from `.env`; the application never prints that value. Available development identities are:

- `receptionist@example.com`
- `doctor@example.com`
- `lab_staff@example.com`
- `imaging_staff@example.com`
- `cashier@example.com`
- `pharmacist@example.com`
- `inpatient_staff@example.com`
- `admin@example.com`
- `patient1@example.com`, `patient2@example.com`

New patient accounts use the generated username and one-time password shown once after registration. Their first login must change that password before business screens become available.

## Outpatient path

1. Sign in as receptionist and open **Tiếp đón và tạo ca khám**.
2. Search by patient code, name, phone, CCCD, or BHYT. Select an existing patient or create a new one.
3. Enter manual insurance data, reason for visit, symptoms, priority, department, and room. Review, then complete intake.
4. Record the queue number. Open `/queue-display/{room-id}` in a separate display and confirm it contains queue numbers only, without patient names.
5. Sign in as doctor, choose the consultation room, call the next patient, start the visit, and open the encounter.
6. Confirm the doctor screen shows patient summary, history/current medication, event timeline, and previous encounters.
7. Save examination details and organ system. Run the clearly labelled **DEVELOPMENT MOCK** CDS. Add suggested catalog codes to the order draft, then review priority, destination room, and clinical question before submitting.
8. Complete the consultation queue turn. Sign in as lab or imaging staff, start each diagnostic item, upload a valid PDF/JPEG/PNG where applicable, and record a result.
9. Return as doctor, call/start the reconsultation, inspect results and authenticated attachment download, record the final diagnosis, and enter at least two medicines plus activity, diet, follow-up, and warning signs.
10. Sign in as cashier. Call the patient, start service, inspect invoice lines, choose payment method, enter reference/note if needed, and confirm payment. Payment must be rejected before the billing ticket is `IN_SERVICE`.
11. Sign in as pharmacist. Move the prescription to preparing, confirm every medicine separately, mark ready, and dispense. The encounter should become `COMPLETED`.
12. Sign in as the patient and verify queue guidance, unread notifications, diagnostic checklist, visit history, and one-time opt-in queue sound.

## Admission branch

1. During consultation, select an inpatient department and enter the admission reason.
2. Sign in as inpatient staff. Verify the suggested free beds, then explicitly assign one.
3. Transfer to another available bed and verify the former bed becomes available.
4. Sign in as the patient and verify the inpatient card shows department, floor, room, and bed.
5. Discharge the patient. Verify the discharge time/instructions card and that the encounter is completed.

## Queue and failure cases

- Create routine and emergency tickets in one empty room; emergency must be called first.
- Skip a waiting/called ticket only after the confirmation prompt.
- Transfer a ticket to a different room; destination and reason are mandatory, and the patient receives a room-change notification.
- At 390 px viewport width, the public display must have no horizontal scrolling.
- Cashier cannot create encounters; patients cannot open another patient's encounter.
- Temporary-password accounts receive `PASSWORD_CHANGE_REQUIRED` for business endpoints.
- Invalid attachment MIME/signature/size is rejected.
- A second active service in one room and payment before cashier start are rejected.

## Automated reproduction

```powershell
node scripts/verify-hospital-workflow-v2.mjs
node scripts/verify-hospital-workflow-v2-full.mjs
docker compose exec -T backend pytest
docker compose exec -T backend ruff check app tests
docker compose exec -T backend mypy app
cd frontend
npm run typecheck
npm run build
npm audit --audit-level=high
```

The focused browser script checks all operational workspaces, patient notifications, and the mobile public display. The full script creates an isolated catalog and executes registration, consultation, CDS, diagnostics, attachment, reconsultation, diagnosis, multi-medication treatment, cashier queue/payment, pharmacy, emergency priority, admission, bed transfer/discharge, and a negative RBAC case.

## Chia sẻ dự án cho thiết bị khác trong mạng LAN

Frontend và backend có thể được chia sẻ cho điện thoại hoặc máy tính cùng Wi-Fi/LAN bằng công cụ tự phát hiện IPv4:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\share-lan.ps1
```

Công cụ chỉ khởi động lại backend, worker và frontend với CORS/API URL phù hợp rồi in địa chỉ dạng `http://192.168.x.x:5173`. Dữ liệu PostgreSQL, Redis và file upload không bị xóa. PostgreSQL và Redis chỉ ở trong mạng Docker; pgAdmin đang chạy sẽ được dừng trong lúc chia sẻ. Chỉ Web 5173 và API 8000 được công khai trên LAN.

Nếu Windows Firewall chặn thiết bị khác và đây là mạng tin cậy, đặt Windows network profile thành **Private**, mở PowerShell bằng **Run as administrator** rồi chạy:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\share-lan.ps1 -OpenFirewall
```

Có thể chọn IP thủ công khi máy có nhiều card mạng:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\share-lan.ps1 -IpAddress 192.168.1.20
```

Trở về cấu hình localhost:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\share-lan.ps1 -LocalOnly
```

Các thiết bị phải ở cùng mạng. Công cụ này không công khai dự án ra Internet. Khi kiểm thử nhiều role, dùng profile trình duyệt hoặc cửa sổ ẩn danh riêng vì các tab cùng profile dùng chung refresh cookie.