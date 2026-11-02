# PHASE 2 — BACKEND PATCH REVIEW & HARDENING REPORT

**Timestamp:** 2026-11-02T00:14:00+07:00  
**Scope:** Deep Code Review, Edge-Case Hardening, and Automated Test Verification of the 6 Backend Patch Areas

---

## 1. Summary of Audited Areas & Hardening Applied

| # | Area | Source File(s) | Audit Finding | Hardening Applied | Verification Test |
|---|---|---|---|---|---|
| **2.1** | **Admin `RoleName` & `roles` Field** | [`backend/app/modules/admin/routes.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/modules/admin/routes.py#L32-L74) | `RoleName` literal includes all 10 roles; `roles: list[RoleName] = Field(min_length=1, max_length=10)` validates list cardinality (1..10 items). However, duplicate role strings in the input array (e.g. `["ADMIN", "ADMIN"]`) were returned un-deduplicated in the response payload. | Added `@field_validator("roles")` on both `UserInput` and `UserUpdate` (`list(dict.fromkeys(value))`) to deduplicate roles while preserving order before DB persistence and response serialization. | `test_role_queue_scoping_bed_double_assign_and_admin_all_roles` + `test_phase2_backend_hardening_edge_cases` + `verify-admin-browser.mjs` |
| **2.2** | **Patient Registration & Update** | [`backend/app/modules/hospital/routes.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/modules/hospital/routes.py#L273-L322), [`backend/app/modules/patients/routes.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/modules/patients/routes.py#L54-L115) | `POST /reception/patients` stripped `citizen_id` and `insurance_number`, but did not uppercase-normalize `insurance_number` (`dn479...` vs `DN479...`), used raw `payload.insurance_number` when creating `InsurancePolicy`, and `POST /patients` / `PATCH /patients/{id}` lacked duplicate `citizen_id` / `insurance_number` guards. | Normalized `insurance_number` with `.strip().upper()` across `register_patient`, `create_patient`, and `update_patient`; used `normalized_insurance` for `InsurancePolicy` creation; ensured empty `citizen_id=""` and `insurance_number=""` (or whitespace-only `"   "`) never trigger false-positive `409` conflicts. | `test_reception_patient_summary_is_minimized_and_audited` + `test_phase2_backend_hardening_edge_cases` |
| **2.3** | **Encounter Creation (`POST /encounters`)** | [`backend/app/modules/hospital/routes.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/modules/hospital/routes.py#L469-L509) | `create_encounter` locks the `Patient` row (`lock=True` → `SELECT ... FOR UPDATE`) and blocks duplicate unrouted `REGISTERED` encounters (`409 ACTIVE_ENCOUNTER_EXISTS`), while allowing subsequent encounters once an encounter is routed (`WAITING_CONSULTATION`, etc.) or `COMPLETED`. `Encounter.status` (`ENCOUNTER_STATES`) and `QueueTicket.status` (`WAITING`, `CALLED`, `IN_SERVICE`, `SKIPPED`, `COMPLETED`) are tracked in separate state machines. | Verified transaction row locking (`get_row(db, Patient, payload.patient_id, lock=True)`), duplicate `REGISTERED` prevention (`409`), and subsequent encounter creation after completion/routing. | `test_role_queue_scoping_bed_double_assign_and_admin_all_roles` + `test_phase2_backend_hardening_edge_cases` |
| **2.4** | **Cashier (`GET /billing/queue`, `POST /invoices/{id}/pay`)** | [`backend/app/modules/hospital/care_routes.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/modules/hospital/care_routes.py#L406-L475), [`frontend/src/features/hospital/HospitalPages.tsx`](file:///e:/ĐHNAM4HK1/PBL6/frontend/src/features/hospital/HospitalPages.tsx#L735-L766) | `billing_queue` computed line item `amount` using `Decimal` (`str(item.unit_price * item.quantity)`), while `outstanding_amount` was only computed on the frontend via `Number(invoice.total) - Number(invoice.paid_amount)`. | Added backend `Decimal`-computed `"outstanding_amount": str(max(Decimal(0), invoice.total - invoice.paid_amount))` to `GET /billing/queue` and updated `BillingPage` + `Invoice` TypeScript interface to consume `invoice.outstanding_amount`. Verified under/over-payment rejection (`422 INVALID_PAYMENT`) and duplicate payment rejection (`422 INVALID_PAYMENT`). | `test_phase2_backend_hardening_edge_cases` + `verify-hospital-workflow-v2-full.mjs` |
| **2.5** | **Inpatient (`assign-bed`, `transfer-bed`, `discharge`)** | [`backend/app/modules/hospital/care_routes.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/modules/hospital/care_routes.py#L586-L645) | `assign_bed`, `transfer_bed`, and `discharge` acquire row-level locks (`lock=True`) on `Admission`, `Bed` (both old and new beds on transfer), and `Encounter`. Duplicate assignment raises `409 ADMISSION_ALREADY_ASSIGNED`; unavailable bed raises `409 BED_UNAVAILABLE`; cross-department bed raises `422 BED_DEPARTMENT_MISMATCH`. | Verified full lifecycle in automated test: `assign-bed` marks `bed_1` `OCCUPIED`, `transfer-bed` releases `bed_1` back to `AVAILABLE` and marks `bed_2` `OCCUPIED`, and `discharge` releases `bed_2` to `AVAILABLE` and transitions `Encounter` to `COMPLETED`. | `test_role_queue_scoping_bed_double_assign_and_admin_all_roles` + `test_phase2_backend_hardening_edge_cases` |
| **2.6** | **ClinicalInformation Auto-Creation in `create_imaging_study`** | [`backend/app/modules/hospital/care_routes.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/modules/hospital/care_routes.py#L321-L351) | Previously used `chief = (encounter.reason_for_visit or order.reason or service.name_vi).strip()`, which could fall back to the service catalog name (`service.name_vi`) if clinical reasons were empty, and did not explicitly query `ClinicalInformation` before inserting. | Removed `service.name_vi` fallback (`chief = (encounter.reason_for_visit or order.reason or "").strip()`) so clinical text is never fabricated from catalog names, and added an explicit `existing_clinical = await db.scalar(select(ClinicalInformation).where(ClinicalInformation.study_id == study.id))` guard so existing clinical information is never overwritten. | `test_phase2_backend_hardening_edge_cases` + `verify-final-system-completion.mjs` |

---

## 2. Detailed Checklist Verification

### 2.1. Admin `RoleName` (`backend/app/modules/admin/routes.py`)
- **`RoleName` Literal:** Contains all 10 system roles: `PATIENT`, `RECEPTIONIST`, `STAFF`, `DOCTOR`, `LAB_STAFF`, `IMAGING_STAFF`, `CASHIER`, `PHARMACIST`, `INPATIENT_STAFF`, `ADMIN`.
- **`Field(min_length=1, max_length=10)` on `list[RoleName]`:** In Pydantic v2, `min_length` / `max_length` on a `list[...]` field constrains the **number of list elements** (1 to 10 roles), while each element is validated against the `RoleName` literal.
- **Tested Scenarios:**
  - Creating user with 1 role (`RECEPTIONIST`, `IMAGING_STAFF`, `INPATIENT_STAFF`, `PHARMACIST`, `ADMIN`): **201 Created** (`PASS`).
  - Creating user with 6 roles (`["RECEPTIONIST", "CASHIER", "PHARMACIST", "INPATIENT_STAFF", "LAB_STAFF", "IMAGING_STAFF"]`): **201 Created** (`PASS`).
  - Creating user with duplicate roles (`[role_name, role_name]`): Deduplicated to `[role_name]` (`PASS`).
  - Creating user with invalid role (`["SUPER_ROOT"]`) or empty list (`[]`): **422 Unprocessable Entity** (`PASS`).
  - Removing last active `ADMIN`: Blocked with `LAST_ADMIN` error (`PASS`).

### 2.2. Patient Registration (`POST /reception/patients`) & Update (`PATCH /patients/{id}`)
- **Tested Scenarios:**
  - New patient with unique `citizen_id` and `insurance_number`: **201 Created**, creates `Patient`, portal `User`, and `InsurancePolicy` (`PASS`).
  - Duplicate `citizen_id` (including with leading/trailing spaces): **409 Conflict `DUPLICATE_CITIZEN_ID`** (`PASS`).
  - Duplicate `insurance_number` (including case-insensitive `dn479...` vs `DN479...` and whitespace): **409 Conflict `DUPLICATE_INSURANCE_NUMBER`** (`PASS`).
  - Multiple patients without BHYT or CCCD (`citizen_id=""`, `insurance_number=""` or `"   "`): Both succeed with **201 Created** and `insurance_policy: null` (`PASS`).
  - Updating a patient (`PATCH /api/v1/patients/{id}`) to another active patient's `citizen_id` or `insurance_number`: **409 Conflict** (`PASS`).

### 2.3. Encounter Creation (`POST /encounters`)
- **State Machine Design:**
  - `POST /api/v1/encounters` locks the `Patient` row (`SELECT ... FOR UPDATE`) and checks `Encounter.status == "REGISTERED"`.
  - If the patient already has an unrouted `REGISTERED` encounter (e.g., rapid double-click at reception before routing), it returns **409 Conflict `ACTIVE_ENCOUNTER_EXISTS`**.
  - Once the encounter is routed via `POST /encounters/{id}/intake` (moving `Encounter.status` to `WAITING_CONSULTATION` and creating a `QueueTicket` with `status="WAITING"`), or after the encounter reaches `COMPLETED`, subsequent encounters can be created cleanly.
  - `Encounter.status` (21 clinical workflow states) and `QueueTicket.status` (`WAITING`, `CALLED`, `IN_SERVICE`, `SKIPPED`, `COMPLETED`) are completely separate columns on separate tables (`encounters` vs `queue_tickets`).

### 2.4. Cashier (`GET /billing/queue` & `POST /invoices/{id}/pay`)
- **Precision & Protection:**
  - `ServiceCatalog.price`, `Invoice.total`, `Invoice.paid_amount`, `InvoiceItem.unit_price`, and `PaymentInput.amount` all use `Decimal` (`Numeric(12, 2)` in PostgreSQL).
  - `GET /api/v1/billing/queue` returns exact `Decimal`-computed strings for `outstanding_amount` (`str(max(Decimal(0), invoice.total - invoice.paid_amount))`) and each line item's `amount` (`str(item.unit_price * item.quantity)`).
  - `POST /api/v1/invoices/{id}/pay` locks the `Invoice`, `Encounter`, and active `BILLING` `QueueTicket` (`with_for_update()`), rejects payment if the billing ticket is not yet `IN_SERVICE` (`409 PAYMENT_NOT_STARTED`), rejects partial/excess payment (`422 INVALID_PAYMENT`), and rejects duplicate payment on an already `PAID` invoice (`422 INVALID_PAYMENT`).

### 2.5. Inpatient (`assign-bed`, `transfer-bed`, `discharge`)
- **Concurrency & State Integrity:**
  - `assign_bed` locks `Admission`, `Bed`, and `Encounter` (`lock=True`), verifies `admission.status in {"REQUESTED", "BED_ASSIGNMENT"}` and `admission.bed_id is None` (otherwise `409 ADMISSION_ALREADY_ASSIGNED`), verifies `bed.is_active and bed.status == "AVAILABLE"` (otherwise `409 BED_UNAVAILABLE`), verifies department match (`422 BED_DEPARTMENT_MISMATCH`), sets `bed.status = "OCCUPIED"`, `admission.status = "ADMITTED"`, and transitions `Encounter` to `ADMITTED`.
  - `transfer_bed` locks `Admission`, `old_bed`, and `new_bed`, sets `old_bed.status = "AVAILABLE"`, `new_bed.status = "OCCUPIED"`, and updates `admission.bed_id = new_bed.id`.
  - `discharge` locks `Admission`, `Bed`, and `Encounter`, sets `bed.status = "AVAILABLE"`, `admission.status = "DISCHARGED"`, `admission.discharged_at = utcnow()`, and transitions `Encounter` to `COMPLETED`.

### 2.6. Clinical Information in `create_imaging_study` (`care_routes.py`)
- **Linkage & Non-Fabrication:**
  - `study.patient_id == encounter.patient_id`
  - `study.encounter_id == encounter.id`
  - `study.diagnostic_order_item_id == item.id`
  - Checks `existing_clinical = await db.scalar(select(ClinicalInformation).where(ClinicalInformation.study_id == study.id))` before inserting so existing `ClinicalInformation` is never overwritten.
  - Uses `chief = (encounter.reason_for_visit or order.reason or "").strip()`, never fabricating clinical complaints from `service.name_vi`.

