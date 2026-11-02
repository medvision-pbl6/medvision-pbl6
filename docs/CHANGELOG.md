# Changelog

## 2026-10-20 — Post-audit hardening (in progress)

Added server-side diagnostic service-category and destination-room assignment
checks for start/result/attachment/imaging-study actions. Diagnostic orders now
reject incompatible destinations and payments must match the full pending
invoice total. Added a reception-only patient summary endpoint and workspace
lookup page that show masked CCCD/BHYT only. The related regression evidence
and incomplete slices are documented in `POST-AUDIT-HARDENING-2026-10.md`.

## 2026-10-20 — Hospital workflow audit

Performed a non-mutating workflow audit using synthetic, isolated backend test
databases. The report records completed test evidence and identified diagnostic
scope, duplicate-identity, diagnostic-routing, staff-assignment, and payment
policy findings. No hospital business logic was changed by this audit.

## 2026-10-20 — Patient QR login and recovery verification

Added a local QR code to the public homepage for the existing patient login
route. The code appears only when `VITE_PUBLIC_APP_URL` is a valid non-localhost
HTTP(S) origin, and contains only `<origin>/login`. `share-lan.ps1` now supplies
that value while LAN sharing is active, clears it in `-LocalOnly` mode, and
prints the patient-login URL. LAN mode now disables Swagger/ReDoc/OpenAPI while
leaving them available locally. Added the maintained `qrcode.react==4.2.0`
dependency to render QR codes entirely in the browser, without an external QR
service. The reception recovery panel now shows a pending count and request
timestamp without exposing raw CCCD values. Password recovery tests now cover
duplicate requests, one-time completion, revoked old refresh sessions,
temporary-password sign-in, and forced password change.

## 2026-10-19 — Identity matching and password recovery

Reception search responses now expose a masked CCCD projection only, and the
reception wizard shows the patient code, name, date of birth, and masked CCCD
for an in-person identity comparison. Added a password-recovery request queue:
patients submit username/email, CCCD, and date of birth; reception completes
recovery only after document verification and receives a one-time temporary
password. Completion revokes active sessions, requires a password change, and
creates audit events. The public request response is generic and rate-limited
to avoid account enumeration.

## 2026-10-19 — Public website and dynamic content slice

Added a responsive Clinical Calm public homepage at `/`, a public article detail route,
and an Admin content workspace. Hospital identity, contact/opening hours, active clinical
departments, news, and announcements now come from backend data. Draft, published,
unpublished, archived, expiry, and plain-text/XSS validation rules are enforced by the
backend. Public projections omit author/account identifiers and all clinical data.

Added the independent `public_content` backend module and migration
`0011_public_content`. Admin mutations require `hospital.admin` and create audit records;
public reads require no session and return only published, non-expired content. Added
`rfc8785==0.1.4` to backend requirements because existing Case canonicalization imports it
and the Hermes handoff already pins this exact version; this restores reproducible runtime
and mypy checks without changing Hermes internals.

Verification: Compose build and startup PASS; Alembic at `0011_public_content`; all 32
backend tests PASS; Ruff and mypy (91 sources) PASS; frontend typecheck and production
build PASS; frontend, public API, health and Swagger return HTTP 200. Windows browser
automation could not initialize because its sandbox helper failed, so automated viewport
screenshots remain pending. The existing large Vite chunk and Starlette TestClient
deprecation warnings remain nonblocking. `npm audit --omit=dev` currently reports two
HIGH denial-of-service advisories in transitive `brace-expansion` and `source-map-js`;
locked frontend versions were not changed. The configured lint script cannot run because
ESLint is not declared in this repository.

## 2026-09-23 — Real AI integration finalized

Integrated the unchanged team DenseNet121 baseline checkpoint (14 labels) through the separate AI service; independent real AI/mock Hermes providers, immutable model provenance and thresholds, protected real Grad-CAM artifacts, and Cornerstone full-image alignment. Added migration 0005 after 0004; no historical migration/result was rewritten.

CPU/RTX 3050 FP32 equivalence PASS (max absolute score difference 1.2517e-6). All 14 CAMs measured at 19.743 s CPU and 2.697 s GPU total. Original/service scores match exactly. OpenCV headless and matching CPU/CUDA PyTorch pins are reproducible in the sibling AI repository.

Fresh Chrome Staff→real Celery AI→mock Hermes→Doctor ACCEPT/EDIT/REJECT/ADD→sign/release→Patient→Admin E2E PASS, with class/artifact checksum verification, alignment error below 0.00008 CSS pixel, AI-down manual viewer and patient isolation. DB/result/14 artifact checksums/released report survive PostgreSQL/backend/worker restart.

Regression: backend 28 tests, Ruff, mypy 74 sources PASS; AI clean test image 20 tests PASS; frontend build/typecheck PASS; npm audit and npm audit --omit=dev report zero vulnerabilities. Existing nonblocking Vite bundle/externalized URL and Starlette test deprecation warnings remain.

Engineering READY_FOR_DEMO; NOT_CLINICALLY_VALIDATED. Detailed metrics, limits, setup and evidence are in the five AI documents and verification/real-ai. Web and AI changes remain uncommitted; no push.


## 2026-09-17 — Final Functional Web Handoff

The functional Web MVP is complete. All roles (Admin, Staff, Doctor, Patient) are fully functional and browser-verified.
Admin UI additions include multi-role user management, permissions grid, AI job tracking, and immutable audit logs.
UX issues related to unsaved form state, empty states (using DataTable), and pagination search on large data were resolved.

Verification: Full browser end-to-end (E2E) workflow passed (Staff -> AI -> Hermes -> Doctor Review -> Patient -> Admin Audit).
All backend tests (pytest), type checks (mypy), and linter (ruff) passed.
All frontend checks (tsc, vite build) passed.
Security audit: `npm audit` and `npm audit --omit=dev` reported 0 vulnerabilities.
Database migrations are up to date and correct.

## 2026-09-14 — MVP milestones B–G verified

The end-to-end development MVP is functional. Added patient/study/clinical/lab/PDF flows; original DICOM storage and a Cornerstone viewer; typed external HTTP and development mock AI/Hermes adapters; durable Celery consumption; immutable provenance; independent doctor review and image notes; revision-aware reports/sign/release; patient ownership checks; users/roles/audit/dashboard.

Verification: 21 pytest tests pass, Ruff and mypy (74 sources) pass, frontend build/typecheck pass. Chrome passed the real-worker workflow through report release and patient/admin access, including image controls, AI overlay and doctor annotation. Full Compose build completed. PostgreSQL18.6/pgvector0.8.6 and original-file checksums survived down/up without volume deletion; Alembic remains at 0003_immutable_guards.

Runtime verification found and fixed two issues: Cornerstone's xmlbuilder2 import needed events3.3.0; the standalone Celery process needed the complete model registry for foreign keys. Added a standalone-worker regression test and backend readiness dependency.

Security: targeted adm-zip0.6.1 and fflate0.7.5 overrides resolve the historical production HIGH chain without changing Cornerstone5.8.2; both full and production npm audits now report 0 vulnerabilities. See ADR-0007 and docs/verification/mvp-audit*.json.

SETUP.md now describes private env setup, seeding, worker behavior, new patient linking, actual UI workflow, tests and persistence. PROMPTS.md distinguishes current master scope from historical Phase01 restrictions. No secrets or clinical binaries are tracked. No commit/push: Git author identity is unset.

Development mocks are not clinical AI. Live external services and production/clinical validation remain outside the verified result. Detailed limits and evidence: docs/verification/MVP-HANDOFF.md.


## 2026-09-14 — MVP Milestone A

Domain models/ERD/state rules, normalized schema migration and immutable-record guards implemented. JWT/Argon2 authentication, refresh rotation/replay revocation, origin checks, DB RBAC and dev seed implemented. Login UI uses real APIs. Validation: 14 tests pass using a disposable database, Ruff/mypy pass, frontend build/typecheck pass. Online migrations serialize with a transaction advisory lock after detecting concurrent startup/manual execution. No existing migration was overwritten. Next milestone: Patient/Study/Clinical/Laboratory.


## 2026-09-14 — Phase 01 final repair and runtime verification

**Result: PHASE 01 FOUNDATION COMPLETE (development Foundation verification).**
All required runtime checks passed. The npm audit findings below remain unresolved;
this is not a clean security-audit result. No Phase 02 or business features were added.

### Approved corrections

- Redis Server: invalid/unavailable `redis:8.8.2-bookworm` corrected to
  `redis:8.2.9-bookworm` with explicit user approval, documented in ADR-0005.
  Pull succeeded; actual redis_version is 8.2.9; PING returns PONG.
  Python redis==8.1.0 and Celery==5.6.3 were not changed.
- pgAdmin remains dpage/pgadmin4:9.17. Startup rejected admin@medvision.local
  because .local is a reserved/special-use email domain. Changed sample/local
  PGADMIN_DEFAULT_EMAIL to admin@example.com; password was present and unchanged.
  Container user 5050 owned the writable, initially empty pgadmin_data volume at
  /var/lib/pgadmin. No corruption or permission repair was needed; no volume reset.
  The recreated service serves its login page with HTTP 200.
- Live browser testing found missing Windows bind-mount events in Vite.
  Enabled development polling (250 ms). TypeScript's config build now emits into
  node_modules/.cache/tsconfig-node instead of producing a vite.config.js that
  shadows vite.config.ts. Removed obsolete generated config/build-info outputs.
- Confirmed no parent Git repository using git rev-parse --show-toplevel; initialized
  Git as requested. No commits and nothing staged. Added narrow ignore rules for
  local env variants, database data/backups and key files. Ignore checks passed for
  .env, node_modules, Python caches, clinical storage and runtime database data.
  The sandbox-created .git ownership triggered Git's safety check; an owner change
  failed with Access denied, so only this exact workspace was added to the user's
  Git safe.directory. No wildcard trust setting.

### Validated development environment

- Docker Client: 29.5.3.
- Docker Server: 29.5.3.
- Docker Compose: 5.1.4.
- Docker Desktop: 4.78.0 on Windows/WSL2 Linux containers.
- Target Engine 29.8.0 / Compose 5.5.1 remain documented separately.
  Docker Desktop was not upgraded; installed versions passed runtime verification.

### Final results

| Check | Result/evidence |
| --- | --- |
| Docker build | PASS, backend/frontend final images built; waited for completion, exit 0 |
| Compose config / ps | PASS; resolved config validated without printing credentials; five services running |
| PostgreSQL | healthy; PostgreSQL 18.6 (Debian 18.6-1.pgdg12+2) on x86_64-pc-linux-gnu, compiled by gcc (Debian 12.2.0-14+deb12u1) 12.2.0, 64-bit |
| SHOW server_version | 18.6 (Debian 18.6-1.pgdg12+2) |
| pgvector | extversion 0.8.6 |
| Redis | healthy, actual server 8.2.9, PONG |
| Alembic | current / upgrade head / current all exit 0, 0001_enable_pgvector (head) |
| Backend health | HTTP 200; service medvision-backend, status ok, version 0.1.0 |
| Backend ready | HTTP 200; status ready |
| Swagger | HTTP 200 at localhost:8000/docs |
| pytest | 6 passed, 2 upstream deprecation warnings |
| Ruff | All checks passed |
| mypy | No issues in 32 source files |
| Frontend runtime | Chrome headless rendered StatusPage: Frontend ONLINE; Backend medvision-backend / 0.1.0 / ok |
| Frontend connectivity | Browser Network event confirmed real http://localhost:8000/api/v1/health HTTP 200; no JS exceptions |
| Frontend build/typecheck | PASS after final config repair (Vite 8.1.0, tsc -b / tsc --noEmit) |
| pgAdmin | Running, HTTP 200 at localhost:5050 |
| Frontend HMR | Changed visible text to MEDVISION HMR VERIFIED, browser updated with window sentinel preserved (no full reload), then restored original text |
| Backend reload | Changed service response to medvision-reload-verified, StatReload restarted server, HTTP returned new value; restored source and verified original response |
| Persistence | Marker survived docker compose down then up -d --wait; same PostgreSQL system_identifier 7685061271012364332 |
| Cleanup | Removed marker table after successful readback; public schema contains only alembic_version |

No image rebuild was used during the hot-reload tests. Source contents were restored.
Plain compose down left the optional tools-profile pgAdmin running, so Docker reported
the shared network still in use; all four core containers were removed and recreated.
No down -v was run and no named volumes were deleted.

### Security audit — unresolved findings

Both `npm audit --json` and `npm audit --omit=dev --json` returned exit 1:
**5 HIGH, 2 MODERATE, 0 CRITICAL** each. These counts are affected package nodes,
not five independent HIGH root advisories. **Dev-only HIGH: 0.**

Production HIGH package nodes: @cornerstonejs/core, @cornerstonejs/metadata,
@cornerstonejs/utils, dcmjs and adm-zip. The chain is Cornerstone 5.8.2 →
metadata/utils 5.8.2 → dcmjs 0.52.0 → adm-zip 0.5.17.
The HIGH root finding is crafted ZIP memory allocation
([GHSA-xcpc-8h2w-3j85](https://github.com/advisories/GHSA-xcpc-8h2w-3j85)).
Production MODERATE nodes are @kitware/vtk.js 36.4.1 and fflate 0.7.3
([GHSA-px8p-9vwx-vf98](https://github.com/advisories/GHSA-px8p-9vwx-vf98));
adm-zip also carries a moderate symlink overwrite advisory
([GHSA-vwc7-r8mq-g2x9](https://github.com/advisories/GHSA-vwc7-r8mq-g2x9)).

The current Foundation status page does not import Cornerstone, but the dependencies
remain in the production dependency tree; they must not be classified as dev-only.
The audit's proposed direct-package downgrade to Cornerstone 0.19.2 was not applied.
No npm audit fix --force, lockfile edit, or silent direct dependency upgrade.
Saved raw audit evidence in docs/verification/phase01-audit.json and
docs/verification/phase01-audit-production.json.

Remaining work is a separately approved dependency remediation decision before
using the affected ZIP/DICOM dependency paths. pytest retains upstream Starlette/httpx
and AnyIO deprecation warnings. There are no outstanding required Foundation runtime checks.

## 2026-09-13 — Phase 01 verification takeover

**Result: PHASE 01 FOUNDATION NOT COMPLETE.** No Phase 02, business schema, architecture change, dependency addition or locked-version change.

### Workspace and repairs

- Read the required handoff documents. This supplied directory has no `.git`; git status/diff cannot establish a baseline or earlier changes. No Git repository was initialized.
- No previous Compose/buildx build process was running; build history showed completed/failed runs, including the interrupted backend attempt.
- Removed the hardcoded USTC Debian mirror and `|| true` from backend/Dockerfile.dev. Standard deb.debian.org downloads and the backend/frontend build completed with exit code 0.
- Fixed environment parsing of comma-separated/JSON CORS_ORIGINS with Pydantic NoDecode and added five regression cases; retained the existing health test.
- Used SQLAlchemy async_sessionmaker and the Pydantic mypy plugin. Added backend/pyproject.toml with narrow Ruff exceptions for Windows executable bind mounts and immutable migration typing. Fixed imports/unused import and readiness typing/logging/Redis resource cleanup. Existing migration content was not edited.
- Corrected PostgreSQL 18 volume target to /var/lib/postgresql after the image rejected the legacy /var/lib/postgresql/data mount. The named volume was newly created during this run; no volume was deleted.
- Ignored generated TypeScript build metadata/config output. Updated SETUP.md with reproducible checks, environment relationships, volume/dependency behavior and current blocker. Updated PROMPTS.md to distinguish historical excerpts from complete prompts and record this request's scope.

### Verification evidence

| Check | Result |
| --- | --- |
| Docker | Client/server 29.5.3, Desktop 4.78.0; operational, below documented target 29.8.0 |
| Compose | 5.1.4; operational, below documented target 5.5.1 |
| Compose config | PASS (`config --quiet`; inspected config without environment interpolation to avoid printing credentials) |
| Compose build | PASS, backend and frontend; initial build and final rebuild after repairs both completed with exit code 0 using standard Debian source; no build left running |
| Full stack up -d | FAIL: Docker Hub reports `redis:8.8.2-bookworm: not found` |
| PostgreSQL | Image pulled; initial legacy mount failed; final compose ps confirms healthy after mount repair. SQL version, vector and data persistence not verified |
| Redis | BLOCKED by unavailable locked image; redis-cli ping not run |
| Backend HTTP health/ready/docs | FAIL to connect at localhost:8000; backend not started by failed full-stack startup |
| pytest | PASS: 6 tests; 2 upstream deprecation warnings (Starlette/httpx and AnyIO) |
| Ruff | PASS: ruff check . after repairs; migration unchanged |
| mypy | PASS: no issues in 32 source files |
| Frontend build | PASS: tsc -b and Vite 8.1.0 production build |
| Frontend typecheck | PASS: tsc --noEmit |
| Frontend runtime | HTTP 200 at localhost:5173; browser render/HMR and successful backend connectivity not verified |
| pgAdmin | FAIL: final compose ps shows Restarting (1); HTTP localhost:5050 fails to connect. Root cause not diagnosed |
| Alembic current/upgrade/current | NOT VERIFIED: backend startup blocked; no migration execution claimed |
| Hot reload | Static configuration verified: bind mounts, Uvicorn --reload and Vite dev server; live reload not verified |
| Persistence down/up | NOT VERIFIED; no down -v or volume deletion performed |

Backend quality checks ran with `docker compose run --rm --no-deps backend`; frontend checks used the equivalent frontend command. These isolated successes do not certify full-stack readiness.

A permission request to start the backend independently with `--no-deps`, query PostgreSQL and inspect pgAdmin logs was rejected by the user. That action was not retried. Remaining runtime/SQL/migration/persistence checks are explicitly unverified.

Maintainer action: resolve the unavailable locked Redis image without silently substituting a version, diagnose the pgAdmin restart loop, then complete the SETUP.md runtime, SQL, migration, browser/hot-reload and down/up persistence checklist. Restore a real Git checkout for reviewable history. Do not proceed to Phase 02.

## 0.1.0
- Foundation initialized.
- Docker dev environment.
- React skeleton.
- FastAPI skeleton.
- PostgreSQL/pgvector.
- Redis.
- Documentation foundation.

## 2026-09-14 — MVP milestone B verified

Patient, study, clinical information, symptoms and laboratory APIs and UI added with permissions, patient isolation, pagination and workflow locks. Validation: 16 pytest tests, Ruff, mypy (60 sources), frontend build and typecheck passed.

## 2026-09-25 — Encounter-centered hospital workflow

- Refactored the business flow to Patient → Encounter → Care Workflow while preserving legacy Study/DICOM/real AI/Hermes/review/report functionality.
- Added migrations 0006_hospital_workflow and 0007_hospital_catalog for structure, insurance, encounters/events, queues, diagnostic orders/results, diagnosis, prescription/care, invoices, item-confirmed pharmacy dispensing, admission/bed assignment, notifications, clinical systems and staff assignments.
- Added least-privilege operational roles while retaining STAFF compatibility.
- Added receptionist registration with one-time secure temporary credentials and mandatory first-login password change.
- Added role workspaces for reception, queues, consultation, laboratory, imaging, billing, pharmacy, inpatient placement, patient next-step/visits and hospital administration.
- Patient guidance uses authenticated polling and an opt-in sound that plays once per called encounter. Billing and pharmacy issue location-aware queue tickets.
- Preserved real DenseNet121 scope checks for supported chest DX/CR PA/AP DICOM; doctor diagnosis stays separate from immutable AI output.
- Added outpatient integration coverage plus priority, ownership, RBAC and admission branch coverage. Final validation is recorded in the implementation report.
## 2026-09-26 — Hospital Workflow V2 verified

Completed and browser-verified the cross-role hospital workflow: generated patient credentials, reception wizard, priority/public queues, doctor patient context and per-item diagnostic ordering, persisted development-mock CDS suggestions, authenticated diagnostic attachments, results/reconsultation, multi-medicine treatment, cashier call/start/payment metadata, pharmacy dispensing, and inpatient assignment/transfer/discharge. Added migrations 0008–0010 without changing historical revisions, a bright hospital UI, central workflow labels, reproducible manual testing, and focused/full Chrome E2E scripts.

Validation: 30 pytest tests, Ruff, mypy (84 sources), frontend typecheck/build, npm audit, Alembic `0010_workflow_v2 (head)`, healthy Compose services, focused responsive role/browser checks, full outpatient/admission/RBAC browser E2E, and the existing real-AI browser E2E pass. Clinical Decision Support and Hermes remain explicitly mocked; the real DenseNet scope is unchanged.
