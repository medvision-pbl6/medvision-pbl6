# PHASE 4 — CROSS-ROLE DATA FLOW & NEGATIVE RBAC REGRESSION REPORT

**Timestamp:** 2026-11-02T00:15:00+07:00  
**Scope:** End-to-End Verification of Workflows A, B, C, and D Across All 10 Roles

---

## 1. Workflow A — Outpatient + Lab + Pharmacy (`PASS`)

Verified in `scripts/verify-hospital-workflow-v2-full.mjs`, `scripts/verify-final-system-completion.mjs`, and `backend/tests/test_hospital_workflow.py`:

| Step | Actor | Action & Endpoint | State Transition | Cross-Role Data Verified |
|---|---|---|---|---|
| 1 | `RECEPTIONIST` | `POST /api/v1/reception/patients` | `Patient` + `User(PATIENT)` + `InsurancePolicy` created | Normalized `citizen_id` and `insurance_number`, generated portal credentials (`must_change_password=true`). |
| 2 | `RECEPTIONIST` | `POST /api/v1/encounters` → `POST /api/v1/encounters/{id}/intake` | `REGISTERED` → `INTAKE` → `ROUTED` → `WAITING_CONSULTATION` | `QueueTicket` (`CONSULTATION`, `WAITING`) + `Notification(ROOM_CHANGED)` immediately visible on Doctor Queue and Patient Today page. |
| 3 | `DOCTOR` | `POST /queue/rooms/{id}/call-next` → `POST /queue/tickets/{id}/start` → `PUT /encounters/{id}/consultation` | `WAITING_CONSULTATION` → `IN_CONSULTATION` | Vitals, physical exam, symptoms, and `primary_doctor_id` persisted on `Encounter`. |
| 4 | `DOCTOR` | `POST /encounters/{id}/orders` (LAB service) | `IN_CONSULTATION` → `ORDERS_PENDING` → `WAITING_DIAGNOSTIC` | `DiagnosticOrderItem` + `QueueTicket(LAB, WAITING)` visible in `LAB_STAFF` `/lab/queue`. |
| 5 | `LAB_STAFF` | `POST /queue/rooms/{id}/call-next` → `start` → `POST /diagnostic-items/{id}/start` → `POST /diagnostic-items/{id}/attachments` → `POST /diagnostic-items/{id}/result` | `WAITING_DIAGNOSTIC` → `DIAGNOSTIC_IN_PROGRESS` → `RESULTS_READY` → `WAITING_RECONSULTATION` | `DiagnosticResult` (`value`, `unit`, `reference_range`, `flag`) + `ClinicalDocument` attachment + `QueueTicket(RECONSULTATION)` visible in Doctor Encounter workspace. |
| 6 | `DOCTOR` | Call & start reconsultation → `POST /encounters/{id}/diagnosis` → `POST /encounters/{id}/treatment` | `WAITING_RECONSULTATION` → `IN_RECONSULTATION` → `DIAGNOSED` → `TREATMENT_PLANNED` → `WAITING_PAYMENT` | Final `Diagnosis`, `Prescription` + `PrescriptionItem`s, `CareInstruction`, `Invoice(PENDING)` + `InvoiceItem`s, and `QueueTicket(BILLING)` created. |
| 7 | `CASHIER` | `POST /queue/rooms/{id}/call-next` → `start` → `POST /invoices/{id}/pay` | `WAITING_PAYMENT` → `PAID` → `PHARMACY_WAITING` | `Invoice(PAID, paid_amount=total)` + `PharmacyDispense(WAITING)` + `QueueTicket(PHARMACY)` created. |
| 8 | `PHARMACIST` | `POST /pharmacy/{id}/preparing` → `POST /pharmacy/{id}/items/{item_id}/dispense` → `POST /pharmacy/{id}/ready` → `POST /pharmacy/{id}/dispensed` | `PHARMACY_WAITING` → `DISPENSED` → `COMPLETED` | Every `PrescriptionItem.dispensed == True` enforced before `DISPENSED`; `Encounter.status == "COMPLETED"`. |
| 9 | `PATIENT` | `GET /patient/today`, `GET /patient/visits` | Read-only portal view | Patient sees completed encounter, diagnosis, prescriptions, care instructions, and invoice status. |

---

## 2. Workflow B — Outpatient + Imaging + Real AI Vision + Hermes + Doctor Report (`PASS`)

Verified in `scripts/verify-real-ai-e2e.mjs` (Real DenseNet121 + 14 Grad-CAMs), `scripts/verify-doctor-browser.mjs`, `scripts/verify-final-system-completion.mjs`, and `test_phase2_backend_hardening_edge_cases`:

| Step | Actor | Action & Endpoint | State Transition | Cross-Role Data Verified |
|---|---|---|---|---|
| 1 | `DOCTOR` | `POST /encounters/{id}/orders` (IMAGING service) | `Encounter`: `WAITING_DIAGNOSTIC` | `DiagnosticOrderItem` (`category=IMAGING`) routed to `IMAGING_STAFF` queue. |
| 2 | `IMAGING_STAFF` | `POST /diagnostic-items/{id}/imaging-study` | `Study`: `DRAFT` | Creates `Study` linked to `patient_id`, `encounter_id`, and `diagnostic_order_item_id`, and auto-populates `ClinicalInformation` (`chief_complaint`, `history`, `notes`) from `Encounter` without overwriting existing records or fabricating text from service names. |
| 3 | `IMAGING_STAFF` / `STAFF` | `POST /studies/{id}/dicom` → `POST /studies/{id}/complete-ingestion` | `Study`: `DRAFT` → `IMAGES_UPLOADED` → `AI_PENDING` | Validates DICOM metadata (`StudyInstanceUID`, `SeriesInstanceUID`, `SOPInstanceUID`, dimensions, modality) and stores pixel data in `/data/medvision-storage`. |
| 4 | `IMAGING_STAFF` / `STAFF` | `POST /studies/{id}/ai-jobs` | `AIJob`: `QUEUED` → `PROCESSING` → `COMPLETED`; `Study`: `AI_COMPLETED` | With `AI_PROVIDER=http`, `ai-service` runs real **DenseNet121** inference (`checkpoint_sha256=515c26...`) and persists `AIResult(is_mock=False)` + **14 `AIFinding`s** + **14 `AILocalization(HEATMAP)` Grad-CAM PNGs**. |
| 5 | `IMAGING_STAFF` / `STAFF` | `POST /studies/{id}/hermes-runs` | `HermesRun`: `QUEUED` → `COMPLETED`; `Study`: `READY_FOR_REVIEW` (or `NEED_MORE_DATA` if `chief_complaint` missing) | Persists `HermesAssessment` linked to `ai_result_id`, `HermesEvidence`, and `MissingDataRequest`s. |
| 6 | `DOCTOR` | `POST /studies/{id}/claim-review` → `POST /studies/{id}/review/findings` (`ACCEPT`, `EDIT`, `REJECT`, `ADD`) → `POST /studies/{id}/complete-review` | `Study`: `IN_REVIEW` → `REVIEWED` | Doctor review actions are stored in `ReviewSession` / `ReviewedFinding` / `ImageAnnotation`; **original `AIResult` and `AIFinding` rows remain 100% immutable** (`JSON.stringify(finalAI.results[0]) === snapshot`). |
| 7 | `DOCTOR` | `POST /studies/{id}/reports` → `POST /studies/{id}/reports/sign` → `POST /studies/{id}/reports/release` | `Study`: `REPORT_SIGNED` → `RELEASED` | Creates immutable signed `ReportVersion` (`released_at` set) visible in Doctor Encounter (`encounter.studies[0].report_version`) and Patient Portal (`/patient/reports`). |

---

## 3. Workflow C — Outpatient → Inpatient Admission → Transfer → Discharge (`PASS`)

Verified in `scripts/verify-hospital-workflow-v2-full.mjs`, `scripts/verify-final-system-completion.mjs`, and `test_phase2_backend_hardening_edge_cases`:

| Step | Actor | Action & Endpoint | State Transition | Cross-Role Data Verified |
|---|---|---|---|---|
| 1 | `DOCTOR` | `POST /encounters/{id}/admission` | `Encounter`: `ADMISSION_REQUESTED` → `BED_ASSIGNMENT`; `Admission`: `REQUESTED` | Admission request appears in `INPATIENT_STAFF` `/admissions/queue` with department-filtered `AVAILABLE` beds. |
| 2 | `INPATIENT_STAFF` | `POST /admissions/{id}/assign-bed` | `Admission`: `ADMITTED`; `Bed 1`: `OCCUPIED`; `Encounter`: `ADMITTED` | Duplicate `assign-bed` on same admission returns `409 ADMISSION_ALREADY_ASSIGNED`; assigning an occupied bed returns `409 BED_UNAVAILABLE`. |
| 3 | `INPATIENT_STAFF` | `POST /admissions/{id}/transfer-bed` | `Bed 1`: `AVAILABLE`; `Bed 2`: `OCCUPIED`; `Admission.bed_id = Bed 2` | Old bed immediately returns to `available_beds` pool; `Notification(ADMISSION_ASSIGNED)` sent to patient. |
| 4 | `INPATIENT_STAFF` | `POST /admissions/{id}/discharge` | `Admission`: `DISCHARGED`; `Bed 2`: `AVAILABLE`; `Encounter`: `COMPLETED` | Bed released to `AVAILABLE`, `discharged_at` recorded, encounter completed, and `Notification(DISCHARGED)` sent to patient. |

---

## 4. Workflow D — Negative & RBAC Boundary Enforcement (`PASS`)

Verified across `backend/tests/test_rbac_audit.py`, `backend/tests/test_hospital_workflow.py`, `scripts/verify-real-ai-e2e.mjs`, and `scripts/verify-hospital-workflow-v2-full.mjs`:

| # | Negative / Security Test Case | Expected HTTP Status & Code | Verified Result |
|---|---|---|---|
| 1 | `PATIENT` requests internal AI result (`GET /api/v1/studies/{id}/ai`) | `403 FORBIDDEN` | **403 (`PASS`)** |
| 2 | `PATIENT` requests internal doctor review (`GET /api/v1/studies/{id}/review`) | `403 FORBIDDEN` | **403 (`PASS`)** |
| 3 | `PATIENT` requests Grad-CAM heatmap artifact (`GET /api/v1/studies/{id}/ai/artifacts/{loc_id}`) | `403 FORBIDDEN` | **403 (`PASS`)** |
| 4 | `PATIENT` requests another patient's study or released report (`patient2` accessing `patient1`) | `404 NOT_FOUND` | **404 (`PASS`)** |
| 5 | `LAB_STAFF` requests imaging queue (`GET /api/v1/diagnostic-orders/queue?category=IMAGING`) | `403 DIAGNOSTIC_CATEGORY_FORBIDDEN` | **403 (`PASS`)** |
| 6 | `IMAGING_STAFF` requests lab queue (`GET /api/v1/diagnostic-orders/queue?category=LAB`) | `403 DIAGNOSTIC_CATEGORY_FORBIDDEN` | **403 (`PASS`)** |
| 7 | `CASHIER` attempts to finalize clinical diagnosis (`POST /api/v1/encounters/{id}/diagnosis`) | `403 FORBIDDEN` | **403 (`PASS`)** |
| 8 | `PHARMACIST` attempts to dispense before confirming all medication items (`POST /pharmacy/{id}/dispensed`) | `409 MEDICATIONS_NOT_CONFIRMED` | **409 (`PASS`)** |
| 9 | `INPATIENT_STAFF` attempts to assign a second bed to an already-admitted patient (`POST /admissions/{id}/assign-bed`) | `409 ADMISSION_ALREADY_ASSIGNED` | **409 (`PASS`)** |
| 10 | `RECEPTIONIST` attempts to create a second unrouted `REGISTERED` encounter for the same patient | `409 ACTIVE_ENCOUNTER_EXISTS` | **409 (`PASS`)** |
| 11 | `RECEPTIONIST` attempts to register duplicate CCCD or duplicate BHYT (even with different case/whitespace) | `409 DUPLICATE_CITIZEN_ID` / `409 DUPLICATE_INSURANCE_NUMBER` | **409 (`PASS`)** |
| 12 | `ADMIN` attempts to deactivate or remove `ADMIN` role from the last active administrator | `422 LAST_ADMIN` | **422 (`PASS`)** |

