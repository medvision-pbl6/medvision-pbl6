# PHASE 3 — 10-ROLE UI/UX & RESPONSIVE VERIFICATION CHECKLIST

**Timestamp:** 2026-11-02T00:14:30+07:00  
**Scope:** Typography, Forms, Tables, Navigation, UI Feedback, and 6-Viewport Responsive Audit (`360px`, `390px`, `768px`, `1024px`, `1440px`, `1920px`) Across All 10 Roles

---

## 1. Global Design & Component Quality Checklist

| Category | Requirement | Status | Implementation & Verification Evidence |
|---|---|---|---|
| **1. Typography** | Clear heading hierarchy (`h4`/`h5`/`h6` vs `body1`/`body2`/`caption`), no garbled Vietnamese diacritics, no broken line wraps on status chips, no raw database enum codes (`WAITING_CONSULTATION`, `IN_SERVICE`, etc.) exposed to users. | **PASS** | `workflowLabel()` in [`labels.ts`](file:///e:/ĐHNAM4HK1/PBL6/frontend/src/features/hospital/labels.ts) and `useWorkflowI18n()` translate all 21 encounter states, queue states, roles, and error codes into Vietnamese and English. Status `<Chip>` components use `fontWeight: 700` with single-line labels. |
| **2. Forms** | Every input has a clear label, required fields enforce validation, invalid inputs show error alerts (`ErrorLine` / `QueryState`), submit buttons disable while `isPending` is true, and forms reset cleanly after submission. | **PASS** | Verified across `ReceptionWizard.tsx`, `HospitalPages.tsx`, `UsersPage.tsx`, `StudyDetailPage.tsx`, and `ViewerPage.tsx`. All mutation buttons bind `disabled={... || action.isPending}`. |
| **3. Tables & Cards** | Numeric and currency columns are right-aligned (`toLocaleString('vi-VN') ₫`), long text wraps cleanly without overflowing cards, empty states display informative `<Alert severity="info">` messages, and pagination/filtering works up to 100 rows. | **PASS** | `BillingPage` right-aligns invoice totals, paid amounts, outstanding amounts, and line item amounts. `AccessPages.tsx` loads `pageSize={50}` so newly created accounts are immediately visible. |
| **4. Navigation** | Sidebar highlights the active route, displays only links permitted for the logged-in role, supports instant `VI` / `EN` language switching, and logs out cleanly (`POST /auth/logout` + session revocation). | **PASS** | Verified in [`AppShell.tsx`](file:///e:/ĐHNAM4HK1/PBL6/frontend/src/components/layout/AppShell.tsx) across all 10 roles and tested in all 7 browser E2E scripts. |
| **5. UI Feedback** | Loading states render `<CircularProgress>`, API errors display human-readable messages + error codes in `<QueryState>`, and workflow state transitions immediately invalidate React Query caches. | **PASS** | Hardened [`QueryState.tsx`](file:///e:/ĐHNAM4HK1/PBL6/frontend/src/components/common/QueryState.tsx) to include both translated workflow messages and API error messages/codes so both users and automated checks get clear feedback. |

---

## 2. Role-by-Role Workspace Verification Matrix (10 Roles)

| # | Role | Primary Routes | Core Interactive Flows Verified | Evidence Screenshot(s) | Status |
|---|---|---|---|---|---|
| 1 | **`ADMIN`** | `/admin/dashboard`, `/admin/hospital`, `/admin/users`, `/admin/access`, `/admin/ai-jobs`, `/admin/audit` | Create/edit multi-role users (`RECEPTIONIST`, `IMAGING_STAFF`, `INPATIENT_STAFF`, `PHARMACIST`, `ADMIN`), manage departments/floors/rooms/beds/services, inspect AI job attempts & audit logs. | `01-admin-dashboard.png`, `02-admin-hospital-catalog.png`, `03-admin-users.png`, `04-admin-audit.png` | **PASS** |
| 2 | **`RECEPTIONIST`** | `/staff/reception`, `/staff/patient-lookup`, `/staff/queue`, `/staff/patients` | 3-step Reception Wizard (register patient with CCCD/BHYT, create encounter, route to consultation room & issue queue ticket), masked patient lookup, password recovery queue. | `05-reception-wizard.png`, `06-reception-routed.png`, `07-reception-patient-lookup.png` | **PASS** |
| 3 | **`STAFF`** | `/staff/dashboard`, `/staff/studies`, `/staff/patients`, `/staff/queue` | Create imaging study, enter clinical information & lab results, upload DICOM file, finish ingestion, trigger AI Vision & Hermes runs, transfer queue tickets. | `08-staff-dashboard.png`, `09-staff-queue.png` | **PASS** |
| 4 | **`DOCTOR`** | `/doctor/dashboard`, `/doctor/queue`, `/doctor/encounters/:id`, `/doctor/worklist`, `/doctor/studies/:id`, `/doctor/studies/:id/viewer` | Call & start consultation, record vitals/exam, run CDS, order LAB & IMAGING, inspect real DenseNet121 14-class probabilities & Grad-CAM heatmaps, record `ACCEPT`/`EDIT`/`REJECT`/`ADD` review actions, sign & release report, finalize ICD-10 diagnosis, prescribe multi-medication treatment or request inpatient admission. | `10-doctor-queue.png`, `11-doctor-encounter-workspace.png`, `14-doctor-imaging-report-signed.png`, `15-doctor-reconsultation-treatment.png`, `24-real-ai-gradcam-viewer.png` | **PASS** |
| 5 | **`LAB_STAFF`** | `/lab/queue`, `/staff/queue` | Scoped strictly to `category=LAB` (`403` on `IMAGING`), call & start lab ticket, enter numeric result + unit + reference range + flag, upload lab attachment, complete ticket. | `12-lab-queue-workspace.png` | **PASS** |
| 6 | **`IMAGING_STAFF`** | `/imaging/queue`, `/staff/studies`, `/staff/studies/:id`, `/staff/studies/:id/viewer` | Scoped strictly to `category=IMAGING` (`403` on `LAB`), create imaging study from diagnostic order item (`POST /diagnostic-items/{id}/imaging-study`), upload DICOM, finish ingestion, trigger AI & Hermes, record imaging execution result. | `13-imaging-queue-workspace.png` | **PASS** |
| 7 | **`CASHIER`** | `/billing/queue`, `/staff/queue` | View pending invoices with itemized services (`unit_price × quantity = amount`), `total`, `paid_amount`, and `outstanding_amount`, call & start billing ticket, record payment (`CASH`/`CARD`/`TRANSFER`), auto-route to Pharmacy or complete encounter. | `16-cashier-billing-workspace.png` | **PASS** |
| 8 | **`PHARMACIST`** | `/pharmacy/queue`, `/staff/queue` | Advance dispense status (`WAITING` → `PREPARING` → `READY`), confirm individual prescription items (`dispensed=true`), complete dispense (`DISPENSED` + encounter `COMPLETED`). | `17-pharmacist-dispense-workspace.png` | **PASS** |
| 9 | **`INPATIENT_STAFF`** | `/admissions/queue` | View admission requests with department-filtered `AVAILABLE` beds, assign bed (`ADMITTED`), transfer bed (releases old bed, occupies new bed), discharge patient (releases bed, completes encounter). | `18-inpatient-admissions-workspace.png`, `19-inpatient-discharged.png` | **PASS** |
| 10 | **`PATIENT`** | `/patient/today`, `/patient/visits`, `/patient/dashboard`, `/patient/studies`, `/patient/reports`, `/queue/display` | Change temporary password on first login, view live queue ticket & notifications on Today page, view visit history, read released radiology reports, strict isolation from other patients (`404`) and internal AI/Hermes/review endpoints (`403`). | `20-patient-today-guidance.png`, `21-patient-visits-history.png`, `22-patient-released-reports.png` | **PASS** |

---

## 3. Multi-Viewport Responsive Audit (`360px` to `1920px`)

Verified programmatically in `scripts/verify-final-system-completion.mjs` (`scrollWidth <= innerWidth + 2`) and `scripts/verify-hospital-workflow-v2.mjs`:

| Viewport Width | Device Class | Horizontal Overflow (`scrollWidth > innerWidth`) | Layout & Controls Status |
|---|---|---|---|
| **`360px` × `800px`** | Compact Android Phone | **None (`360px:OK`)** | Collapsible navigation drawer, stacked cards, full-width form controls. |
| **`390px` × `844px`** | iPhone 14 / 15 | **None (`390px:OK`)** | Public queue display & patient portal cards stack cleanly without clipping (`23-public-queue-mobile-390px.png`). |
| **`768px` × `1024px`** | Tablet Portrait (iPad Mini/Air) | **None (`768px:OK`)** | 2-column grid cards and responsive action bars. |
| **`1024px` × `768px`** | Tablet Landscape / Small Laptop | **None (`1024px:OK`)** | Persistent sidebar + scrollable main workspace. |
| **`1440px` × `900px`** | Standard Desktop | **None (`1440px:OK`)** | Multi-panel Doctor Encounter & Radiology Viewer layout. |
| **`1920px` × `1080px`** | Full HD Clinical Workstation | **None (`1920px:OK`)** | Full-width PACS viewer, side-by-side AI/Hermes/Report panels. |

