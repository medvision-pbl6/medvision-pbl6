# Hospital workflow logic audit — 2026-10-20

## Scope and safety

This audit inspected the active working tree without resetting, cleaning, or
changing application business logic. Automated backend tests use a unique,
disposable `medvision_test_*` PostgreSQL database created by
`backend/tests/conftest.py`; they use synthetic data only.

The repository browser scripts `verify-hospital-workflow-v2*.mjs` create
catalog, encounter, payment, and admission records against the running
development database. They were not run in this audit because that database is
not isolated. This is an intentional safety block, not a PASS result.

## Functional inventory

| Area | Roles | UI route | API/module | Main data/state | Evidence |
|---|---|---|---|---|---|
| Authentication and sessions | all authenticated roles | `/login`, `/change-password` | `auth/routes.py` | `User`, `AuthSession` | API tests PASS |
| Password recovery | patient, receptionist | `/login`, `/reception/dashboard` | `auth/routes.py`, `hospital/routes.py` | `PasswordRecoveryRequest` | API tests PASS |
| Reception and intake | receptionist, admin | `/reception/dashboard` | `hospital/routes.py` | `Patient`, `Encounter`, `QueueTicket` | Hospital V2 test PASS |
| Consultation and CDS mock | doctor | `/doctor/queue`, `/doctor/encounters/:id` | `hospital/care_routes.py` | `Encounter`, `ClinicalDecisionRun` | Hospital V2 test PASS |
| Diagnostics | doctor, lab, imaging | `/lab/queue`, `/imaging/queue` | `hospital/care_routes.py` | order/item/result/ticket | LAB happy-path PASS; scope findings below |
| Billing | cashier | `/cashier/queue` | `hospital/care_routes.py` | `Invoice`, `InvoiceItem` | Hospital V2 test PASS |
| Pharmacy | pharmacist | `/pharmacy/queue` | `hospital/care_routes.py` | prescription/dispense | Hospital V2 test PASS |
| Admissions | doctor, inpatient staff | `/inpatient/admissions` | `hospital/care_routes.py` | `Admission`, `Bed` | Hospital V2 test PASS |
| Patient portal/guidance | patient | `/patient/today`, `/patient/visits` | `hospital/routes.py` | encounters/notifications | ownership path PASS |
| Study, AI, review, reports | staff, doctor, patient | study/reports routes | existing feature modules | Study/AIResult/review/report | targeted tests exist; no live provider run |
| Administration | admin | `/admin/*` | `admin/routes.py`, hospital catalog APIs | RBAC/catalog/audit | API tests PASS |

The table records implemented modules and evidence; it does not claim every
negative/concurrency path is fully verified.

## Automated evidence

| Command | Result |
|---|---|
| Isolated backend suite, executed by test file groups | PASS — 34/34 tests |
| `pytest -q tests/test_hospital_workflow.py` | PASS — 2 tests |
| `pytest -q tests/test_auth.py tests/test_password_recovery.py tests/test_admin.py` | PASS — 9 tests |
| `pytest --collect-only -q` | PASS — 34 tests collected |
| `ruff check app tests alembic` | PASS |
| `mypy app` | PASS — 91 source files |
| `npm run typecheck` | PASS |
| `npm run build` | PASS; existing large-chunk warning |
| `git diff --check` | PASS |
| Browser V2 scripts | BLOCKED — mutate shared development DB |
| Real AI/Hermes provider test | NOT RUN — provider gates remain closed |

The suite was split into file groups because the execution runner did not
return a final summary for one all-in-one invocation. The completed isolated
groups cover all 34 collected tests and are the PASS evidence reported here.

## Findings

### A-01 — Diagnostic role and modality boundary is not enforced

**Severity: High. Status: confirmed by code inspection; missing negative test.**

`LAB_STAFF` and `IMAGING_STAFF` both receive `results.write`. The endpoints
`POST /diagnostic-items/{id}/start` and `/result` check item status but do not
check service category, item destination room, department, or the acting
operator's assignment. The queue endpoint also accepts an arbitrary `category`
parameter after only checking `orders.read`.

Effect: a LAB account can request an IMAGING queue and may start or result an
imaging item if it knows its ID. This crosses operational scope and can produce
wrong workflow ownership.

Recommended fix slice: centralize diagnostic-item access verification. It
should validate the service category against role context, destination room,
and active staff assignment before listing, starting, uploading, creating an
imaging study, or recording a result. Add isolated negative tests for LAB ↔
IMAGING cross-access and unassigned operators.

### A-02 — Patient registration permits duplicate CCCD and insurance numbers

**Severity: High. Status: confirmed by model/route inspection.**

`Patient.citizen_id` and `insurance_number` are indexed but not unique, and
both patient creation routes create records without a duplicate-resolution
step. This can create separate patient records with the same identity data.

Recommended fix slice: server-side duplicate candidate detection and a
reception resolution workflow. Do not silently merge records. This is already
listed as follow-up work in `IDENTITY-ACCESS-SAFETY.md`.

### A-03 — Diagnostic order destination is not constrained to the service

**Severity: High. Status: confirmed by code inspection.**

An order accepts an optional arbitrary `destination_room_id`; the code verifies
only that the room exists. It does not require a LAB/IMAGING-compatible room,
the service's default department, or an active service. A doctor can route a
service to an unrelated active room, leaving an operationally invalid queue.

Recommended fix slice: validate `ServiceCatalog.is_active`, allowed category,
destination room type, and department relationship atomically before creating
the item/ticket.

### A-04 — Staff-assignment scope is permissive when no assignment exists

**Severity: Medium. Status: confirmed by code inspection.**

`ensure_room_access` enforces a room only after the actor has at least one
active assignment. An unassigned non-admin actor is therefore allowed through.
`accessible_encounter` also grants any role with `encounters.read` access to
all encounter details without department/room filtering.

Recommended fix slice: decide and document a bootstrap policy. For normal
operation, deny operational queue/encounter access without an active matching
assignment; retain an explicitly audited development override only if needed.

### A-05 — Payment accepts overpayment without explicit handling

**Severity: Medium. Status: confirmed by code inspection.**

Payment rejects amounts below the invoice total but accepts values above it and
stores the supplied amount. No overpayment/refund/credit workflow exists.
Database row locking prevents two successful payments of the same pending
invoice, but the amount policy needs an explicit business decision.

Recommended fix slice: require exact payment for the current demo workflow, or
add a separate audited overpayment/refund model with idempotency handling.

## Known scope gaps, not classified as implementation defects

- Cancellation, refund/void, medication inventory, stock shortage, and
  substitution workflows are not implemented; they are roadmap work.
- The public queue intentionally omits patient name in the existing test.
- Browser UI E2E and real-device LAN/mobile tests require an isolated browser
  dataset or an explicit developer-owned disposable environment.
- Hermes clinical provider gates remain closed; synthetic/mock boundaries were
  not changed.

## Recommended next order

1. Resolve A-01 and A-03 together with isolated authorization/routing tests.
2. Design the duplicate-patient resolution boundary for A-02.
3. Decide staff-assignment bootstrap policy and resolve A-04.
4. Decide the payment amount policy and resolve A-05.
5. Create a disposable development database/profile for browser E2E, then run
   the existing browser scripts without touching shared development records.
