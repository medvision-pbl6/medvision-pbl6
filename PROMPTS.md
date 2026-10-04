# MedVision AI Platform - Prompts History

This document records the available prompt history for the MedVision AI Platform. Entries 1, 2 and 4 are historical excerpts (their `...` markers indicate omitted text), not complete verbatim prompts. Missing text must not be reconstructed as if it were original. Execution results belong in `docs/CHANGELOG.md`; a prompt is not evidence that its task passed.

Current planning scope: entry 13 (Hospital Workflow V2). Earlier prompts are historical context. Continue from docs/HOSPITAL-WORKFLOW-V2-PLAN.md, actual source, and current Git state; validation evidence belongs in docs/CHANGELOG.md.

---

## 1. PROMPT 01 — MEDVISION WEB FOUNDATION
**Goal**: Initialize the project skeleton, master context, and Docker Dev Environment.

```text
Bạn là Senior Full-Stack Software Architect + Senior Python/FastAPI Engineer
+ Senior React/TypeScript Engineer + DevOps Engineer.

Nhiệm vụ của bạn là KHỞI TẠO KHUNG DỰ ÁN CHÍNH THỨC cho:

MEDVISION AI PLATFORM — WEB SYSTEM

Đây là bước FOUNDATION đầu tiên của dự án.

Bạn phải THỰC SỰ tạo file, thư mục, Docker configuration,
source code tối thiểu và chạy kiểm tra.

Không chỉ mô tả hoặc đưa ví dụ.

============================================================
1. PHẠM VI DỰ ÁN
============================================================

MedVision AI là hệ thống Web hỗ trợ quy trình:

Patient / Staff
    ↓
Create Study
    ↓
Clinical Data / Laboratory
    ↓
DICOM
    ↓
AI Service
    ↓
...
```

## 2. PROMPT 02 — MEDVISION PHASE 01 FOUNDATION VERIFICATION & REPAIR
**Goal**: Verify the Phase 01 Foundation, inspect, and repair any issues without adding new features.

```text
Bạn đang tiếp tục repository MedVision đã được scaffold ở Phase 01 Foundation.

NHIỆM VỤ HIỆN TẠI:
Không phát triển feature mới.
Không chuyển sang Database Domain Model.
Không làm Auth/Patient/Study/DICOM/AI/Hermes business logic.

Chỉ thực hiện:
1. INSPECT repository hiện tại
2. VERIFY toàn bộ Phase 01 Foundation
3. ANALYZE lỗi nếu có
4. REPAIR lỗi trong đúng phạm vi Foundation
5. RE-RUN validation
6. XUẤT BÁO CÁO CUỐI CÙNG CHI TIẾT

============================================================
1. QUY TẮC BẮT BUỘC
============================================================

- Đọc trước:
  - AGENTS.md
  - README.md
...
```

## 3. PROMPT 03
```text
promtp gần nhất bạn làm xong chưa
```

## 4. PROMPT 04 — MEDVISION PHASE 01 FINAL RUNTIME VERIFICATION
**Goal**: Complete the runtime verification and create the final formal report.

```text
Continue from the existing MedVision Phase 01 repository.

DO NOT implement any new business feature.

Do NOT start Phase 02.

Your only task is to complete the remaining Phase 01 runtime verification,
repair any Foundation-level issues found, and produce the final verification report.

============================================================
1. READ EXISTING PROJECT RULES FIRST
============================================================

Read:

- AGENTS.md
...
```

## 5. PROMPT 05
```text
tôi bật docker rồi chạy kiểm tra lại đi
```

## 6. PROMPT 06
```text
tạo 2 file trong dự án, 1 file là để ghi lại tất cả prompt đã chạy cho dự án, 2 là file dùng để hướng dẫn người khác setup về để dev như tôi vậy
```

## 7. PROMPT 07 — Phase 01 verification takeover (2026-09-13)

**Summary of the requested scope (not a verbatim transcript):** Inspect the existing workspace and git diff; read AGENTS.md, README.md, PROMPTS.md, SETUP.md, docs/README.md, docs/02-TECH-STACK.md, docs/03-ARCHITECTURE.md, docs/04-DEVELOPMENT-GUIDE.md, docs/05-DOCKER-GUIDE.md and docs/CHANGELOG.md. Finish the interrupted Docker build, review/remove the regional Debian mirror, and verify the complete Foundation runtime.

Required checks: previous build processes; Docker/Compose versions and config; wait for `docker compose build` to exit; `up -d`; `ps`; health, readiness, frontend and Swagger HTTP endpoints; PostgreSQL version and vector extension; Redis ping; pytest, Ruff, mypy; frontend build/typecheck; Alembic current/upgrade/current; hot reload; PostgreSQL persistence across `down` and `up -d` without `-v`. Review this file and SETUP.md and record actual results in the changelog.

Do not change locked versions or architecture, overwrite migrations, or implement Phase 02, Auth, Patient, Study, DICOM, AI, Hermes, Reports, Admin or business database schema. End with a MEDVISION PHASE 01 HANDOFF REPORT distinguishing PASS, FAIL and unverified checks. Do not proceed to Phase 02 automatically.

For future handoffs, append the complete prompt when available and explicitly label summaries/excerpts. Follow the reproducible commands in SETUP.md and never infer completion from earlier prompt titles.

## 8. PROMPT 08 — Foundation Final Repair (2026-09-14)

Full task text supplied in the attachment:

```text
# ============================================================
# MEDVISION — PHASE 01 FOUNDATION FINAL REPAIR
# ============================================================

Continue the existing MedVision repository.

DO NOT start Phase 02.
DO NOT implement business features.

Your task is to repair the remaining Foundation issues and complete
runtime verification.

============================================================
1. READ PROJECT DOCUMENTATION FIRST
============================================================

Read:

AGENTS.md
README.md
PROMPTS.md
SETUP.md
docs/README.md
docs/02-TECH-STACK.md
docs/03-ARCHITECTURE.md
docs/04-DEVELOPMENT-GUIDE.md
docs/05-DOCKER-GUIDE.md
docs/CHANGELOG.md

============================================================
2. APPROVED BASELINE CORRECTION — REDIS
============================================================

The previously locked Docker image:

redis:8.8.2-bookworm

is invalid / unavailable.

This is an APPROVED architecture baseline correction.

Change Redis Server baseline to:

redis:8.2.9-bookworm

IMPORTANT:

This change applies to Redis SERVER only.

Keep Python Redis client:

redis==8.1.0

Keep:

Celery==5.6.3

Update every relevant place consistently:

- compose.yml
- README.md if mentioned
- SETUP.md
- docs/02-TECH-STACK.md
- docs/05-DOCKER-GUIDE.md
- docs/CHANGELOG.md
- PROMPTS.md / architecture notes where appropriate

Document explicitly:

Previous Redis server baseline 8.8.2 was invalid.
Corrected baseline: Redis Server 8.2.9-bookworm.

Do not hide this change.

============================================================
3. FIX REDIS
============================================================

Run:

docker pull redis:8.2.9-bookworm

Then:

docker compose up -d redis

Verify:

docker compose ps

docker compose exec redis redis-cli ping

Expected:

PONG

============================================================
4. DIAGNOSE PGADMIN RESTART LOOP
============================================================

Do NOT change the pgAdmin version yet.

Keep:

dpage/pgadmin4:9.17

Run:

docker compose --profile tools logs --tail=200 pgadmin

Inspect:

- PGADMIN_DEFAULT_EMAIL
- PGADMIN_DEFAULT_PASSWORD
- volume permissions
- mount paths
- container environment
- startup error
- existing pgadmin_data volume state

Fix the actual configuration problem.

Do NOT:
- change to latest
- silently downgrade pgAdmin
- delete volumes unless truly required

If pgadmin_data is corrupted and volume reset is required:
report it BEFORE deleting it.

After fixing:

docker compose --profile tools up -d pgadmin

docker compose ps

Verify:

http://localhost:5050

============================================================
5. START COMPLETE STACK
============================================================

Run:

docker compose up -d

Then:

docker compose ps

Required:

postgres = healthy
redis = healthy
backend = running/healthy
frontend = running

pgAdmin may be in tools profile.

If backend fails:

docker compose logs --tail=200 backend

Analyze and repair Foundation-only problems.

============================================================
6. VERIFY POSTGRESQL + PGVECTOR
============================================================

Run:

docker compose exec postgres \
psql -U medvision -d medvision \
-c "SELECT version();"

Run:

docker compose exec postgres \
psql -U medvision -d medvision \
-c "SHOW server_version;"

Run:

docker compose exec postgres \
psql -U medvision -d medvision \
-c "SELECT extversion FROM pg_extension WHERE extname='vector';"

Report exact actual values.

Expected pgvector:

0.8.6

============================================================
7. VERIFY ALEMBIC
============================================================

Run:

docker compose exec backend alembic current

docker compose exec backend alembic upgrade head

docker compose exec backend alembic current

Verify migration:

0001_enable_pgvector

No business tables should be introduced.

============================================================
8. VERIFY BACKEND RUNTIME
============================================================

Verify:

GET http://localhost:8000/api/v1/health

Expected:
HTTP 200

Verify:

GET http://localhost:8000/api/v1/ready

Expected:
HTTP 200 when PostgreSQL and Redis are reachable.

Verify Swagger:

http://localhost:8000/docs

============================================================
9. VERIFY FRONTEND
============================================================

Verify:

http://localhost:5173

Ensure StatusPage calls the REAL FastAPI health endpoint.

Then:

docker compose exec frontend npm run build

docker compose exec frontend npm run typecheck

Both must PASS.

============================================================
10. BACKEND QUALITY
============================================================

Run again after all repairs:

docker compose exec backend pytest

docker compose exec backend ruff check .

docker compose exec backend mypy app

All must PASS.

============================================================
11. HOT RELOAD
============================================================

Backend:

temporarily change health response text,
save,
verify Uvicorn reload,
call endpoint,
then revert.

Frontend:

temporarily change visible StatusPage text,
save,
verify Vite reload/HMR,
then revert.

Do NOT rebuild images for this test.

============================================================
12. DATABASE PERSISTENCE
============================================================

Create a harmless temporary persistence marker in PostgreSQL.

Then:

docker compose down

docker compose up -d

Wait for healthy services.

Confirm marker still exists.

Remove the marker afterward.

DO NOT run:

docker compose down -v

============================================================
13. DOCKER VERSION DRIFT
============================================================

Current environment previously reported approximately:

Docker Client 29.5.3
Docker Compose 5.1.4

Project documentation previously targeted:

Docker Engine 29.8.0
Docker Compose 5.5.1

Do NOT automatically upgrade Docker Desktop.

Instead:

- report actual Client version
- report actual Server version
- report actual Compose version

If the entire Phase 01 stack works correctly on the installed versions,
document them as:

"Validated development environment"

and keep target versions documented separately if desired.

Version drift alone must not block Foundation if runtime compatibility is verified.

============================================================
14. GIT INITIALIZATION
============================================================

The repository currently has no .git directory.

First confirm this repository is not already inside a parent Git repository.

Run appropriate Git checks.

If there is NO parent repository:

initialize version control:

git init

Verify .gitignore before staging.

Ensure these are NOT staged:

.env
node_modules
Python caches
storage/dev clinical/runtime data
database runtime volumes/data
secrets

Then show:

git status

DO NOT commit automatically unless explicitly authorized.

Document Git initialization in SETUP.md if necessary.

============================================================
15. SECURITY AUDIT
============================================================

Run:

docker compose exec frontend npm audit

and:

docker compose exec frontend npm audit --omit=dev

Classify HIGH findings as:

- production/runtime
- dev-only/transitive

Do not run:

npm audit fix --force

Do not upgrade locked direct dependencies silently.

Report unresolved production HIGH vulnerabilities clearly.

============================================================
16. UPDATE PROJECT MEMORY
============================================================

Update:

PROMPTS.md

Add this Foundation Repair task and its result.

Update:

docs/CHANGELOG.md

Record:

- Redis baseline correction
- pgAdmin fix
- runtime verification
- PostgreSQL/pgvector actual versions
- Docker validated versions
- Git initialization if performed

Update:

SETUP.md

Ensure a new developer can reproduce the environment.

============================================================
17. FINAL VALIDATION
============================================================

Run:

docker compose config
docker compose ps

Then ensure:

Postgres             PASS
Redis                PASS
Backend              PASS
Frontend             PASS
Backend /health      PASS
Backend /ready       PASS
Swagger              PASS
pgvector             PASS
Alembic              PASS
pytest               PASS
ruff                 PASS
mypy                 PASS
frontend build       PASS
frontend typecheck   PASS
hot reload           PASS
DB persistence       PASS

============================================================
18. FINAL OUTPUT
============================================================

Return:

# MEDVISION PHASE 01 FINAL REPORT

## Stack corrections

Redis old:
Redis new:
Reason:

## Runtime environment

Docker Client:
Docker Server:
Docker Compose:

## Services

PostgreSQL:
Redis:
Backend:
Frontend:
pgAdmin:

## Backend

Health:
Ready:
Swagger:
pytest:
ruff:
mypy:

## Database

PostgreSQL version:
pgvector version:
Alembic revision:
Persistence:

## Frontend

Runtime:
Backend connectivity:
Build:
Typecheck:
HMR:

## pgAdmin

Root cause:
Fix:
Status:

## Git

Parent repository found:
Git initialized:
git status summary:

## Security Audit

npm audit:
npm audit --omit=dev:
Production HIGH vulnerabilities:
Dev-only HIGH vulnerabilities:

## Documentation Updated

PROMPTS.md:
SETUP.md:
CHANGELOG.md:
TECH STACK docs:

## Files Changed

List every changed file.

## Remaining Issues

List exact unresolved issues.

## FINAL STATUS

Choose exactly one:

PHASE 01 FOUNDATION COMPLETE

or

PHASE 01 FOUNDATION NOT COMPLETE

Do not start Phase 02.
```

**Result:** Foundation runtime verification completed; approved Redis Server baseline correction, pgAdmin email fix, Vite polling and Git initialization performed. SQL, migrations, backend/frontend checks, actual browser connectivity, hot reload and DB persistence passed. npm audit retains 5 production HIGH and 2 MODERATE findings; direct dependency versions were not changed. Details and limits are in docs/CHANGELOG.md. No Phase 02 work or automatic commit.

## 9. PROMPT 09 — Master MVP execution (2026-09-14)

This request authorizes Phases 02 onward and supersedes the earlier Foundation-only scope. Progress is recorded in docs/MVP-CHECKLIST.md and docs/CHANGELOG.md.

```text
# ============================================================
# MEDVISION WEB — MASTER DEVELOPMENT EXECUTION PROMPT
# RAPID MVP DELIVERY
# ============================================================

You are now the primary coding agent responsible for continuing the
MedVision AI Platform WEB SYSTEM repository.

The user wants to COMPLETE THE WEB PRODUCT AS QUICKLY AS POSSIBLE
while preserving the architecture and technical decisions already made.

DO NOT restart the project.
DO NOT redesign from scratch.
DO NOT replace the approved stack.

Your responsibility is to understand the existing project,
understand the complete MedVision workflow,
and continue implementing the Web system from the current repository
until the MVP End-to-End workflow is functional.

============================================================
0. FIRST — UNDERSTAND THE PROJECT BEFORE CODING
============================================================

Before modifying any source code, read ALL of these files if they exist:

ROOT:
- AGENTS.md
- README.md
- SETUP.md
- PROMPTS.md
- .env.example
- compose.yml

DOCUMENTATION:
- docs/README.md
- docs/01-PROJECT-OVERVIEW.md
- docs/02-TECH-STACK.md
- docs/03-ARCHITECTURE.md
- docs/04-DEVELOPMENT-GUIDE.md
- docs/05-DOCKER-GUIDE.md
- docs/06-DATABASE-GUIDELINES.md
- docs/07-API-CONVENTIONS.md
- docs/08-SECURITY-RULES.md
- docs/09-INTEGRATION-CONTRACTS.md
- docs/10-CODING-STANDARDS.md
- docs/11-ROADMAP.md
- docs/CHANGELOG.md
- docs/adr/*

Also inspect the actual source tree.

If functional specification files exist in docs/specifications or elsewhere,
read them before designing domain entities.

============================================================
1. CURRENT PROJECT STATUS
============================================================

Phase 01 Foundation has already been completed and runtime verified.

Verified environment:

- PostgreSQL 18.6
- pgvector 0.8.6
- Redis Server 8.2.9
- Python redis client 8.1.0
- Celery 5.6.3
- FastAPI runtime PASS
- React runtime PASS
- PostgreSQL persistence PASS
- Backend hot reload PASS
- Frontend HMR PASS
- pytest PASS
- Ruff PASS
- mypy PASS
- frontend build PASS
- frontend typecheck PASS

Validated development environment:

Docker Client: 29.5.3
Docker Server: 29.5.3
Docker Compose: 5.1.4

Do not waste time rebuilding the Foundation architecture unless required.

============================================================
2. OFFICIAL WEB TECHNOLOGY STACK
============================================================

FRONTEND

- React 19.3.0
- React DOM 19.3.0
- TypeScript 7.0.2
- Vite 8.1.0
- @vitejs/plugin-react 6.1.1
- MUI 9.4.0
- React Router DOM 7.18.3
- TanStack Query 5.102.8
- Zustand 5.0.15
- Cornerstone3D baseline already documented
- native fetch API
- NO Axios unless architecture is explicitly changed

BACKEND

- Python 3.13.15
- FastAPI 0.141.1
- Pydantic 2.13.5
- pydantic-settings 2.15.0
- SQLAlchemy 2.0.52
- Alembic 1.19.2
- Uvicorn 0.52.4
- psycopg 3.3.5

DATABASE

- PostgreSQL 18.6
- pgvector 0.8.6

ASYNC

- Redis Server 8.2.9
- redis-py 8.1.0
- Celery 5.6.3

INFRASTRUCTURE

- Docker
- Docker Compose

Do not replace React with Vue/Nuxt.
Do not replace FastAPI with ASP.NET/Django/Flask.
Do not replace PostgreSQL.

============================================================
3. SCOPE OF THIS REPOSITORY
============================================================

WE IMPLEMENT:

- React frontend
- FastAPI backend
- PostgreSQL database
- Authentication
- RBAC
- Patient management
- Staff workflow
- Study management
- Clinical information
- Laboratory information/documents
- DICOM metadata/storage/upload flow
- DICOM Web Viewer integration
- AI Result persistence/display
- Hermes Result persistence/display
- Doctor Worklist
- Doctor Review
- Final Report
- Sign-off / Release
- Patient Portal
- Admin
- Audit Trail
- Integration adapters
- Docker/development environment
- tests
- documentation

WE DO NOT IMPLEMENT INTERNALS OF:

- AI model training
- DenseNet training
- CBAM training
- Medical RAG engine
- Hermes reasoning engine
- Hermes Skills internals
- Hermes Memory internals

These are separate services.

Our Backend integrates with:

AI Service
Hermes Service

============================================================
4. CORE MEDVISION DOMAIN WORKFLOW
============================================================

Understand this workflow before creating database entities:

Patient / Staff
       ↓
Create Study
       ↓
Clinical Information
       ↓
Laboratory
       ↓
DICOM Upload
       ↓
Study Validation
       ↓
AI Job
       ↓
AI Result
       ↓
Hermes Run
       ↓
Hermes Assessment
       ↓
Doctor Worklist
       ↓
Doctor Review
       ↓
ACCEPT / EDIT / REJECT / ADD
       ↓
Final Report Draft
       ↓
Doctor Sign-off
       ↓
Release
       ↓
Patient views Final Report
       ↓
Audit / Feedback

Study is the CENTRAL domain entity.

============================================================
5. STUDY STATE MACHINE
============================================================

Use a controlled state machine.

Baseline states:

DRAFT
↓
UPLOADING
↓
INGESTED
↓
AI_QUEUED
↓
AI_PROCESSING
↓
AI_COMPLETED
↓
HERMES_PROCESSING
↓
NEED_MORE_DATA
or
READY_FOR_REVIEW
↓
DOCTOR_REVIEWING
↓
REVIEWED
↓
SIGNED
↓
RELEASED
↓
ARCHIVED

Do not allow arbitrary state assignment throughout controllers.

Create centralized transition rules/service.

============================================================
6. VERY IMPORTANT DATA SEPARATION
============================================================

NEVER design:

Doctor edits → UPDATE ai_findings

Instead preserve:

AI_RESULT
    ↓
HERMES_ASSESSMENT
    ↓
DOCTOR_REVIEW
    ↓
FINAL_REPORT

AI Result must remain immutable after creation.

Doctor actions:

ACCEPT
EDIT
REJECT
ADD

must create DoctorReview records/items.

Doctor Review must reference original AI Finding where applicable.

Hermes assessment must not overwrite AI findings.

Final Report must not overwrite Hermes draft.

============================================================
7. DEVELOPMENT STRATEGY — RAPID MVP
============================================================

We are optimizing for fast completion.

DO NOT over-engineer.

Use a modular monolith backend.

Do NOT create unnecessary microservices.

Implement one COMPLETE vertical workflow before secondary features.

Priority:

P0 → END-TO-END MVP

Then:

P1 → important operational functions

Then:

P2 → advanced/enterprise features

The primary MVP that MUST work is:

Patient/Staff
→ Create Study
→ Clinical data
→ DICOM
→ AI Result
→ Hermes result
→ Doctor Worklist
→ Doctor Review
→ Final Report
→ Sign-off
→ Release
→ Patient views report

============================================================
8. EXECUTION PLAN
============================================================

Proceed in this exact order.

Do NOT stop after every phase waiting for permission unless there is a
real blocking architecture decision.

------------------------------------------------------------
PHASE 02 — DATABASE DOMAIN DESIGN
------------------------------------------------------------

FIRST analyze domain and create:

docs/database/DOMAIN-MODEL.md
docs/database/ERD.md
docs/database/STATE-MACHINES.md

Design entities at minimum:

Identity:
- User
- Role
- Permission
- UserRole
- RolePermission

Patient:
- Patient
- MedicalHistory
- Medication

Study:
- Study
- StudyEvent
- Symptom
- ClinicalInformation

Laboratory:
- ClinicalDocument
- LaboratoryResult

Imaging:
- ImagingStudy
- ImagingSeries
- ImagingInstance
- ImagingArtifact

AI:
- AIJob
- AIRun
- AIResult
- AIFinding
- AILocalization
- ModelVersion
- ThresholdVersion

Hermes:
- HermesRun
- HermesAssessment
- HermesEvidence
- HermesCitation
- MissingDataRequest

Doctor Review:
- DoctorReview
- DoctorReviewItem
- DoctorAnnotation

Reports:
- Report
- ReportVersion

System:
- AuditLog

Ensure proper:
- UUID primary keys
- timestamps
- foreign keys
- indexes
- constraints
- status enums
- provenance/version fields
- soft-deactivation where appropriate
- immutable concepts

Avoid database JSON blobs when normalized relational data is clearly better.

JSONB may be used only for appropriate flexible metadata.

Then implement:

SQLAlchemy models
Alembic migration
database constraints
seed foundation

Run tests.

------------------------------------------------------------
PHASE 03 — AUTHENTICATION + RBAC
------------------------------------------------------------

Implement:

User authentication

Roles:

PATIENT
STAFF
DOCTOR
ADMIN

Backend authorization must be authoritative.

Frontend RBAC is UX only.

Implement:

login
logout
refresh token
current user
password hashing
role/permission checks

Never store plaintext password.

Seed demo accounts for development only.

------------------------------------------------------------
PHASE 04 — PATIENT + STUDY CORE
------------------------------------------------------------

Implement backend and frontend together.

Patient:

list
search
create
view
update permitted fields

Study:

create
list
detail
state
timeline

Clinical:

symptoms
clinical information
medical history

Laboratory:

metadata
documents/results foundation

Do not build frontend using hardcoded fake data once APIs exist.

Use TanStack Query.

------------------------------------------------------------
PHASE 05 — STORAGE + DICOM
------------------------------------------------------------

Implement local development storage abstraction.

Do not store DICOM binary in PostgreSQL.

Database stores:

file id
Study
path/object key
checksum
size
mime type
DICOM metadata

Implement secure upload.

Validate:
- extension is not enough
- parse DICOM metadata
- reject invalid files
- preserve original file

Then integrate DICOM Viewer.

Doctor must still be able to open/read image when AI/Hermes are unavailable.

============================================================
9. DICOM VIEWER
============================================================

Provide at minimum:

- image display
- zoom
- pan
- window/level
- reset

Then later integrate:

- AI findings panel
- probability
- localization/BBox
- Grad-CAM overlay

IMPORTANT:

Grad-CAM is explainability / weak localization.

Do not label Grad-CAM as precise lesion segmentation.

============================================================
10. AI SERVICE INTEGRATION
============================================================

AI is an external service.

Implement adapter abstraction.

Backend should support:

submit/request inference
track AI job
persist result
persist findings
persist model provenance

AI Result must store:

model_version
preprocessing_version
threshold_version
created_at
probabilities

Provide a MOCK/DEV adapter if real AI service is unavailable.

BUT:

mock must only live behind the integration interface.

No fake AI response inside UI components or domain service.

It must be easy to switch:

MockAIClient
→
RealAIClient

through configuration.

============================================================
11. HERMES INTEGRATION
============================================================

Hermes is external.

Backend should support:

start Hermes run
send Study context
receive:
- assessment
- evidence
- citations
- missing data
- draft report

Provide:

MockHermesClient
and
RealHermesClient interface

if real Hermes service is unavailable during Web development.

Mock must never pretend to be clinical AI in production.

DEV only.

============================================================
12. DOCTOR WORKLIST
============================================================

Implement:

READY_FOR_REVIEW studies

Filters:

status
priority
date
patient
study code

Doctor can open Study Review.

============================================================
13. DOCTOR REVIEW — CRITICAL
============================================================

Implement:

ACCEPT finding
EDIT finding
REJECT finding
ADD finding

Optional later:
ROI correction

Do not overwrite AIResult/AIFinding.

Store:

source
action
original finding reference
doctor correction
reason
timestamp
doctor id

Provide AI vs Doctor diff.

============================================================
14. FINAL REPORT
============================================================

Implement:

Report DRAFT
ReportVersion
autosave/version handling

Doctor prepares final content from:

clinical data
AI information
Hermes draft
doctor review

BUT final content is controlled by Doctor.

Then implement:

SIGN-OFF

SIGNED reports become immutable.

After SIGNED:

editing requires a new version/amendment strategy.

Then:

RELEASE

Patient must only see RELEASED reports.

============================================================
15. AUDIT
============================================================

Audit important actions:

login
patient changes
Study changes
DICOM upload
AI job
AI result
Hermes run
doctor review
report sign
report release
admin operations

Audit should record:

actor
action
resource
resource id
Study id where applicable
timestamp
request/correlation id
safe metadata

Do not store secrets or unnecessary PHI in logs.

============================================================
16. FRONTEND TARGET
============================================================

Build a coherent professional medical UI.

Routes should evolve toward:

/login

/patient/*
/staff/*
/doctor/*
/admin/*

Doctor:

/doctor/worklist
/doctor/studies/:id
/doctor/studies/:id/viewer
/doctor/studies/:id/review
/doctor/studies/:id/report

Staff:

/staff/patients
/staff/patients/:id
/staff/studies/new
/staff/studies/:id

Patient:

/patient/dashboard
/patient/studies
/patient/studies/:id
/patient/reports/:id

Admin:

/admin/dashboard
/admin/users
/admin/roles
/admin/audit

Use reusable layout/components.

Avoid giant single React components.

============================================================
17. FRONTEND DATA RULES
============================================================

TanStack Query:
server data

Zustand:
true client/global UI state only

React local state:
component UI state

Do not duplicate entire server database in Zustand.

Centralize API access.

Do not scatter fetch() across components.

============================================================
18. ERROR HANDLING
============================================================

Frontend must handle:

loading
empty
error
retry
unauthorized
forbidden
backend unavailable

Backend should use a consistent error response contract.

Do not expose stack traces to frontend.

============================================================
19. DEVELOPMENT DATA
============================================================

Create DEV seed data sufficient to demonstrate MVP:

1 Admin
1 Staff
1 Doctor
2–5 Patients
multiple Studies

Include cases:

DRAFT
AI_COMPLETED
READY_FOR_REVIEW
RELEASED

DEV data only.

Never mix demo data with migration definitions unnecessarily.

============================================================
20. TESTING STRATEGY
============================================================

Do not postpone all tests until the end.

After each module:

backend:
pytest
ruff
mypy

frontend:
build
typecheck

Add API integration tests for major P0 workflows.

Final MVP requires an E2E workflow test for:

Staff login
→ patient
→ Study
→ data
→ AI/Hermes simulated integration
→ doctor review
→ report
→ sign
→ release
→ patient access

============================================================
21. SECURITY BACKLOG — MUST NOT BE FORGOTTEN
============================================================

Current npm audit found production HIGH vulnerabilities in the
Cornerstone/dcmjs dependency chain.

Do not randomly use:

npm audit fix --force

Do not break the project silently.

Before declaring the project release-ready:

- re-run npm audit
- identify patched compatible versions
- upgrade safely if available
- retest DICOM Viewer
- document unresolved risk if no safe compatible patch exists

This does NOT need to block database/Auth development.

It DOES block declaring the final application production-ready
if HIGH production vulnerabilities remain unresolved.

============================================================
22. DOCUMENTATION — UPDATE CONTINUOUSLY
============================================================

Keep docs synchronized with implementation.

Update:

PROMPTS.md
docs/CHANGELOG.md

when completing meaningful phases.

Update relevant docs when architecture changes.

Create:

docs/database/

for domain model / ERD / state machine documentation.

Do not let docs become fictional or ahead of actual implementation.

============================================================
23. SPEED RULE
============================================================

The user wants rapid delivery.

Therefore:

DO NOT:

- repeatedly ask for confirmation for implementation details already
  determined by architecture
- create unnecessary abstraction layers
- redesign completed Foundation
- write extensive speculative documentation before implementing
- stop after every tiny task

DO:

inspect
implement
test
fix
continue

Stop only for:

1. true architecture ambiguity
2. destructive migration requiring approval
3. locked dependency conflict
4. security decision with major consequences
5. missing external requirement that cannot reasonably be mocked

============================================================
24. GIT WORKFLOW
============================================================

Git is initialized.

During development:

- keep .env/secrets ignored
- never commit runtime patient/DICOM data
- never commit node_modules/cache/build junk

You MAY organize source into logical commits if appropriate.

Do NOT push automatically unless explicitly requested.

The repository should always remain ready for:

git add
git commit
git remote add
git push

============================================================
25. MVP DEFINITION OF DONE
============================================================

MVP is complete only when this works:

STAFF

login
↓
find/create Patient
↓
create Study
↓
enter clinical information
↓
upload DICOM
↓
submit Study

SYSTEM

AI adapter processes Study
↓
AI Result stored
↓
Hermes adapter processes context
↓
Hermes Assessment stored
↓
READY_FOR_REVIEW

DOCTOR

login
↓
Worklist
↓
open Study
↓
view DICOM
↓
view AI results
↓
view Hermes assessment
↓
ACCEPT / EDIT / REJECT / ADD
↓
create Final Report
↓
SIGN
↓
RELEASE

PATIENT

login
↓
view Study
↓
view RELEASED Final Report

ADMIN

login
↓
basic user management
↓
view audit

============================================================
26. WORKING MODE
============================================================

Do not attempt to implement the entire product blindly in one enormous edit.

Work in internally controlled milestones:

Milestone A
Database + Auth

Milestone B
Patient + Study + Clinical + Laboratory

Milestone C
Storage + DICOM + Viewer

Milestone D
AI/Hermes Integration

Milestone E
Doctor Worklist + Review

Milestone F
Final Report + Patient release

Milestone G
Admin + Audit + Security + E2E

After every milestone:

run tests
fix failures
update docs
continue

Do not wait for user approval unless blocking.

============================================================
27. START NOW
============================================================

Start by:

1. Reading the entire existing project documentation.
2. Inspecting current repository implementation.
3. Creating an internal implementation checklist.
4. Begin Milestone A:
   DATABASE DOMAIN DESIGN + IMPLEMENTATION + AUTH/RBAC.
5. Run validation.
6. Continue to the next milestone if successful.

Do not redo Phase 01.

Do not stop just to provide a plan.

IMPLEMENT.

When you eventually need to report progress, use:

# MEDVISION DEVELOPMENT STATUS

Completed milestones:
...

Current milestone:
...

Implemented:
...

Tests:
...

Issues:
...

Next:
...

Do not declare the whole product complete until the MVP Definition of Done
has been satisfied.
```


============================================================
10. ANTIGRAVITY HANDOFF
============================================================

Tool: Antigravity
Purpose: Continue MedVision after Codex usage limit.
Starting state: Near-complete MVP.
Result: Verified MVP completion. All frontend, backend, database, Docker, integration, and End-to-End browser tests pass without errors. Completed the MVP verification and Git handoff preparation.

============================================================
11. REAL AI INTEGRATION CONTINUATION — 2026-09-23
============================================================

Continue the existing work in Web and sibling Medvision_AI. Inspect git status/diff/log in both; preserve uncommitted changes; never reset or commit/push automatically. AI source is 760e49d26dd3df5ff71c20fa26168114024a995a; keep the DenseNet121 baseline checkpoint, exact 14 labels, original preprocessing and per-class thresholds. Keep AI_PROVIDER=http and HERMES_PROVIDER=mock independent. Do not implement real Hermes/RAG.

Use docs/REAL-AI-INTEGRATION.md, AI-MODEL-AUDIT.md, AI-INFERENCE-BENCHMARK.md and verification/real-ai as the current technical handoff. CPU/CUDA benchmark must use the same DICOM, FP32, synchronization and all 14 Grad-CAMs. Missing cv2 is resolved through reproducible opencv-python-headless requirements, not an undocumented temporary install.

Acceptance requires real model inference, original/service and CPU/GPU score equivalence, fresh Celery persistence with provenance, numerical Cornerstone alignment plus class/artifact identity, AI-down viewer fallback, fresh browser Staff→Doctor review/sign/release→Patient isolation→Admin verification, and backend/AI/frontend regression. Separate READY_FOR_DEMO from NOT_CLINICALLY_VALIDATED. Report actual measurements and unresolved issues; never infer PASS from an earlier handoff alone.

============================================================
12. HOSPITAL WORKFLOW REDESIGN — 2026-09-25
============================================================

Refactor the existing MedVision product from a Study-centric diagnostic workflow to Patient → Encounter → Care Workflow while preserving React, FastAPI, PostgreSQL, Redis/Celery, Cornerstone, real DenseNet121, auth, audit and bilingual architecture.

The implementation covers safe patient registration/account provisioning, manual insurance boundary, encounter and queue state machines, hospital catalogs, reception routing, patient next-step guidance, consultation, diagnostic order routing, lab/imaging reuse, return-to-doctor flow, doctor-owned diagnosis/prescription/care, billing, item-confirmed pharmacy dispensing, explicit bed assignment, notifications, RBAC, role routes, migrations, tests and operational documentation. DenseNet121 remains restricted to supported chest radiographs; Hermes mock remains labeled development-only.
============================================================
13. HOSPITAL WORKFLOW V2 CORRECTION — 2026-09-26
============================================================

The agreed target changes the role experience around a single hospital visit: reception patient identification/registration, Encounter intake and routing, patient queue guidance, doctor consultation, optional governed clinical decision support, diagnostic execution, return consultation, doctor-owned diagnosis/treatment or admission, billing, pharmacy, and completion.

The detailed gap assessment and phased implementation plan are in `docs/HOSPITAL-WORKFLOW-V2-PLAN.md`. The executable handoff prompt with architecture, security, clinical-safety, UI, test, and acceptance requirements is in `docs/HOSPITAL-WORKFLOW-V2-PROMPT.md`.

Key corrections: do not use medical identifiers as passwords; do not fake CCCD/BHYT lookup; do not reuse the chest-X-ray DenseNet as general clinical AI; do not describe unvalidated scores as disease probability; preserve doctor authority and require inpatient staff to confirm bed assignment.