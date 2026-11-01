# MEDVISION AI PLATFORM — ROLE INTEGRATION REPORT

**Date:** 2026-11-01  
**Scope:** All 10 Hospital Roles & 9 Operational Workspaces + Public Portal & Queue Display

---

## 1. Role & Permission Matrix (10 Roles, 35 Permissions)

| Role | Seed Account | Primary Workspace Routes | Granted Permissions | Verification Status |
|---|---|---|---|---|
| **PATIENT** | `patient1@example.com`, `patient2@example.com` | `/patient/today`, `/patient/visits`, `/patient/dashboard`, `/patient/studies`, `/patient/reports` | `encounters.read-own`, `notifications.read-own`, `reports.read-own`, `studies.read-own` | **PASS** |
| **RECEPTIONIST** | `receptionist@example.com` | `/reception/dashboard`, `/reception/patients`, `/reception/queue` | `patients.read`, `patients.write`, `encounters.read`, `encounters.write`, `queues.read`, `queues.write` | **PASS** |
| **STAFF** | `staff@example.com` | `/staff/dashboard`, `/reception/*`, `/staff/patients`, `/staff/studies` | `patients.read/write`, `encounters.read/write`, `queues.read/write`, `studies.read/write`, `clinical.read/write`, `images.read/write`, `jobs.write` | **PASS** |
| **DOCTOR** | `doctor@example.com` | `/doctor/dashboard`, `/doctor/queue`, `/doctor/encounters/:id`, `/doctor/worklist`, `/doctor/studies/:id` | `patients.read`, `encounters.read`, `consultations.write`, `orders.read/write`, `results.read`, `queues.read/write`, `studies.read`, `images.read`, `clinical.read`, `reviews.write`, `reports.write/sign/release`, `jobs.write` | **PASS** |
| **LAB_STAFF** | `lab_staff@example.com` | `/lab/queue` | `patients.read`, `encounters.read`, `orders.read`, `results.write`, `queues.read`, `queues.write` | **PASS** |
| **IMAGING_STAFF** | `imaging_staff@example.com` | `/imaging/queue`, `/staff/studies`, `/staff/studies/:id/setup`, `/staff/studies/:id` | `patients.read`, `encounters.read`, `orders.read`, `results.write`, `queues.read/write`, `studies.read/write`, `images.read/write`, `jobs.write` | **PASS** |
| **CASHIER** | `cashier@example.com` | `/cashier/queue` | `encounters.read`, `billing.read`, `billing.write`, `queues.read`, `queues.write` | **PASS** |
| **PHARMACIST** | `pharmacist@example.com` | `/pharmacy/queue` | `encounters.read`, `pharmacy.read`, `pharmacy.write` | **PASS** |
| **INPATIENT_STAFF** | `inpatient_staff@example.com` | `/inpatient/admissions` | `patients.read`, `encounters.read`, `queues.read`, `queues.write`, `admissions.read`, `admissions.write` | **PASS** |
| **ADMIN** | `admin@example.com` | `/admin/dashboard`, `/admin/hospital`, `/admin/public-content`, `/admin/users`, `/admin/roles`, `/admin/permissions`, `/admin/ai-jobs`, `/admin/audit` | All operational read/write permissions + `admin.manage`, `audit.read`, `hospital.admin` | **PASS** |

---

## 2. Detailed Role-by-Role Integration Verification

### 2.1. `RECEPTIONIST` (`/reception/*`)
- **Patient Lookup & Minimum-Necessary Privacy:** `GET /patients?q=...` and `GET /reception/patients/{id}/summary` return masked CCCD (`citizen_id_masked`) and masked BHYT (`insurance_number_masked`) without exposing clinical history or medications.
- **Duplicate Identity Prevention:** `POST /reception/patients` rejects duplicate active `citizen_id` (`409 DUPLICATE_CITIZEN_ID`) and duplicate active `insurance_number` (`409 DUPLICATE_INSURANCE_NUMBER`).
- **Auto-Generated Portal Credentials:** Generates a readable username (`<slug>.<4digits>`) and a one-time password with `must_change_password = true`.
- **Encounter & Intake Routing:** `POST /encounters` prevents duplicate unrouted `REGISTERED` encounters (`409 ACTIVE_ENCOUNTER_EXISTS`), and `POST /encounters/{id}/intake` routes the patient to a consultation room and issues a priority-ordered `QueueTicket`.
- **Evidence:** `EVIDENCE/06-reception-wizard.png`.

### 2.2. `DOCTOR` (`/doctor/*`)
- **Priority Room Queue:** `POST /queue/rooms/{room_id}/call-next` calls `EMERGENCY` tickets before `URGENT` and `ROUTINE`, and `POST /queue/tickets/{id}/start` transitions the encounter to `IN_CONSULTATION` (or `IN_RECONSULTATION`).
- **Clinical Assessment & Auto-BMI:** Section 2 (`Khám lâm sàng & Dấu hiệu sinh tồn`) provides structured inputs for Pulse, Temperature, Blood Pressure, Respiratory Rate, SpO2, Height (cm), and Weight (kg), automatically computing BMI and classification (`Thiếu cân`, `Bình thường`, `Thừa cân`, `Béo phì`) and syncing into `vital_signs`.
- **Clinical Decision Support:** `POST /encounters/{id}/decision-support` records a `ClinicalDecisionRun` and `DifferentialSuggestion` rows with one-click test selection into the order builder.
- **Diagnostic Orders (LAB & IMAGING):** `POST /encounters/{id}/orders` validates room-service compatibility, creates `DiagnosticOrderItem` rows, issues room queue tickets, and transitions the encounter to `WAITING_DIAGNOSTIC`.
- **Unified Results & Linked Imaging Studies:** Section 4 (`4. Kết quả CLS`) renders LAB results with `value`, `unit`, `reference_range`, `flag` (`HIGH`/`CRITICAL`/`NORMAL`), `notes`, and PDF attachments, plus linked Imaging `Study` cards with direct navigation to `/doctor/studies/{id}` and `/doctor/studies/{id}/viewer`.
- **Independent Review, Report Sign/Release, Diagnosis & Treatment:** Doctor claims study review, records `ACCEPT`/`EDIT`/`REJECT`/`ADD` without mutating `AIResult`, authors/signs/releases the report (which automatically marks the linked `DiagnosticOrderItem` as `VERIFIED` and routes the encounter to `WAITING_RECONSULTATION`), finalizes ICD-10 diagnosis, and creates multi-item prescriptions + care instructions + billing invoice.
- **Evidence:** `EVIDENCE/08-doctor-queue.png`, `EVIDENCE/09-doctor-encounter-vitals-bmi-cds.png`, `EVIDENCE/12-doctor-study-ai-hermes-panel.png`, `EVIDENCE/13-doctor-encounter-results-and-linked-study.png`.

### 2.3. `LAB_STAFF` (`/lab/queue`)
- **Strict Category Isolation:** `GET /diagnostic-orders/queue?category=LAB` is accessible to `LAB_STAFF`, whereas `?category=IMAGING` returns `403 DIAGNOSTIC_SERVICE_SCOPE_DENIED`.
- **Rich Result & Attachment Entry:** `LAB_STAFF` starts the item (`POST /diagnostic-items/{id}/start`), uploads verified PDF/JPEG/PNG lab reports (`POST /diagnostic-items/{id}/attachments`), and submits structured results (`value`, `unit`, `reference_range`, `flag`, `notes`) via `POST /diagnostic-items/{id}/result`.
- **Evidence:** `EVIDENCE/10-lab-queue-rich-inputs.png`.

### 2.4. `IMAGING_STAFF` (`/imaging/queue` & `/staff/studies/*`)
- **Strict Category Isolation:** `GET /diagnostic-orders/queue?category=IMAGING` is scoped to `IMAGING_STAFF`; `?category=LAB` returns `403 DIAGNOSTIC_SERVICE_SCOPE_DENIED`.
- **Order-to-Study Pipeline:** Clicking `Tạo Study` (`POST /diagnostic-items/{id}/imaging-study`) creates a `Study` linked via `diagnostic_order_item_id` and automatically populates `ClinicalInformation` (`chief_complaint`, `history`, `notes`) from the parent `Encounter`.
- **DICOM Upload, AI & Hermes Queueing:** `IMAGING_STAFF` uploads original DICOM files (`POST /studies/{id}/dicom`), locks images via `POST /studies/{id}/ingest`, and triggers `POST /studies/{id}/ai-jobs` and `POST /studies/{id}/hermes-runs`.
- **Evidence:** `EVIDENCE/11-imaging-queue-linked-study.png`.

### 2.5. `CASHIER` (`/cashier/queue`)
- **Itemized Invoice & No `NaN ₫`:** Displays each `InvoiceItem` with accurate `amount` (`unit_price * quantity`), total invoice amount, paid amount, and remaining balance.
- **Queue & Exact Payment Enforcement:** Requires calling/starting the `BILLING` queue ticket (`IN_SERVICE`) and enforces `payload.amount == invoice.total` (`422 INVALID_PAYMENT` on under/over-payment). Automatically transitions the encounter to `PAID` → `PHARMACY_WAITING` and creates a `PharmacyDispense` + `PHARMACY` queue ticket.
- **Evidence:** `EVIDENCE/14-cashier-billing-no-nan.png`.

### 2.6. `PHARMACIST` (`/pharmacy/queue`)
- **Payment Gate & Line-by-Line Confirmation:** Only paid encounters with prescriptions appear in `/pharmacy/queue`. Pharmacist transitions `WAITING → PREPARING`, confirms every `PrescriptionItem` (`POST /pharmacy/{id}/items/{item_id}/dispense`), transitions to `READY`, and completes `DISPENSED` (which blocks with `409 MEDICATIONS_NOT_CONFIRMED` if any medication is unconfirmed). Completing dispense transitions the encounter to `COMPLETED`.
- **Evidence:** `EVIDENCE/15-pharmacist-queue.png`.

### 2.7. `INPATIENT_STAFF` (`/inpatient/admissions`)
- **Bed Assignment, Transfer & Discharge:** Displays `REQUESTED`/`BED_ASSIGNMENT`/`ADMITTED` admissions with department-matched `AVAILABLE` beds. Prevents double-assigning an already admitted record (`409 ADMISSION_ALREADY_ASSIGNED`), supports bed transfer (`POST /admissions/{id}/transfer-bed` freeing old bed and occupying new bed), and discharge (`POST /admissions/{id}/discharge` releasing the bed and completing the encounter).
- **Evidence:** `EVIDENCE/16-inpatient-admissions-queue.png`.

### 2.8. `PATIENT` (`/patient/*`)
- **Password Change Enforcement:** Newly registered patients with `must_change_password = true` are blocked from all business APIs (`403 PASSWORD_CHANGE_REQUIRED`) until they complete `POST /auth/change-password`.
- **Live Queue Guidance & Expanded Visit History:** `/patient/today` displays real-time queue ticket status, room/floor guidance, and notifications; `/patient/visits` provides an expandable detail drawer (`Xem chi tiết & Đơn thuốc`) showing Diagnoses, Lab Results, Prescriptions, Care Instructions, and Invoice status.
- **Strict Data Isolation & Released Reports Only:** Patients can only view `RELEASED` report versions (`GET /reports/released`) and never see internal `AIResult`, `HermesAssessment`, or `DoctorReview` data. Accessing another patient's encounter, study, or report returns `404`.
- **Evidence:** `EVIDENCE/17-patient-today.png`, `EVIDENCE/18-patient-visits-expanded-detail.png`, `EVIDENCE/19-patient-released-reports.png`.

### 2.9. `STAFF` (`/staff/*` & `/reception/*`)
- **Compatibility & Study Operations:** Supports reception operations and standalone Study creation (`POST /studies`), clinical data entry (`PUT /studies/{id}/clinical`), DICOM upload/ingestion, and AI/Hermes job submission while remaining blocked from doctor review/sign-off and admin endpoints.
- **Evidence:** `EVIDENCE/07-staff-dashboard.png`.

### 2.10. `ADMIN` (`/admin/*`)
- **Full 10-Role Governance & Hospital Catalog:** Manages users across all 10 roles, inspects localized Roles & Permissions, configures Floors, Departments, Rooms, Beds, Services, Clinical Systems, Staff Assignments, Public CMS Content, AI Jobs, and the immutable Audit Log.
- **Evidence:** `EVIDENCE/01-admin-dashboard.png` through `EVIDENCE/05-admin-hospital-catalog.png`.

