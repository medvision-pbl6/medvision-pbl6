# MedVision — local MVP setup

The active scope is the master MVP request archived in PROMPTS.md entry 9. Phase 01 is historical and complete. Read AGENTS.md, README.md, docs/02-TECH-STACK.md and docs/03-ARCHITECTURE.md before editing. Keep the approved framework versions.

## Prerequisites

- Docker Desktop with Linux containers on Windows/macOS, or Docker Engine on Linux.
- Git. Host Python/Node are unnecessary for the app; the optional Chrome smoke test needs Node24 and Chrome.
- Ports 5432, 6379, 8000, 5173; optional pgAdmin 5050.
- The verified Windows environment is Docker Client/Server 29.5.3, Compose 5.1.4, Desktop 4.78.0. Target versions remain separately documented in the stack guide.

## Configure

From the directory containing compose.yml, copy .env.example only if .env does not exist:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Linux/macOS: `test -f .env || cp .env.example .env`.

Set POSTGRES_PASSWORD and the matching DATABASE_URL, PGADMIN_DEFAULT_PASSWORD, a random AUTH_SECRET_KEY of at least 32 characters, and DEV_SEED_PASSWORD of at least 12 characters. Replace CHANGE_ME placeholders. Keep .env private and untracked. Changing environment passwords does not update an already initialized PostgreSQL volume.

Generate a secret in PowerShell without external packages:

```powershell
$secretBytes = New-Object byte[] 48
$rng = [Security.Cryptography.RandomNumberGenerator]::Create()
$rng.GetBytes($secretBytes)
[Convert]::ToBase64String($secretBytes)
$rng.Dispose()
```

Copy the generated value into AUTH_SECRET_KEY; do not paste it into Git or issue logs.

Use APP_ENV=development, COOKIE_SECURE=false for local HTTP, and INTEGRATION_MODE=mock for the standalone demo. Mock outputs are visibly labeled and perform no medical inference/reasoning. Production rejects mock mode and requires secure cookies and a generated auth secret.

DATABASE_URL and REDIS_URL use service hosts postgres/redis inside Compose. VITE_API_BASE_URL is the browser URL, normally http://localhost:8000. CORS_ORIGINS must include the actual frontend origin. If ports change, update these values together. CORS accepts CSV or JSON array.

## Build and start

Run each command only after the previous one succeeds:

```bash
docker version
docker compose version
docker compose config --quiet
docker compose build
docker compose up -d
docker compose exec -T backend python -m app.modules.auth.seed
docker compose ps
```

Wait for builds to finish. Backend automatically applies Alembic migrations under a PostgreSQL advisory lock. The explicit seed is development-only, idempotent, and never resets existing passwords.

- Login: http://localhost:5173/login
- Development status: http://localhost:5173/dev/status
- Health/ready: http://localhost:8000/api/v1/health and /api/v1/ready
- Swagger: http://localhost:8000/docs
- Optional pgAdmin: `docker compose --profile tools up -d pgadmin`, http://localhost:5050. Use admin@example.com rather than a reserved .local email.

Demo logins share the DEV_SEED_PASSWORD configured before seeding: staff@example.com, doctor@example.com, patient1@example.com, patient2@example.com, admin@example.com. Patient accounts are linked to DEMO-P001/DEMO-P002.

## End-to-end demo

1. Staff: select a patient, create study, save clinical information/labs, optionally upload PDF documents.
2. Upload original DICOM files, then Finish ingestion. Request AI analysis; poll results and provenance.
3. Request Hermes assessment. If more data is requested, fill the listed clinical fields and resubmit.
4. Doctor: open worklist, claim study, inspect original images and toggle AI/doctor overlays. Start review before adding image notes. Record ACCEPT/EDIT/REJECT and optional ADD findings. Complete review.
5. Author and save the report, explicitly sign the saved revision, then explicitly release it.
6. Linked patient: view their study and released report. Unsigned/unreleased versions and internal AI/Hermes/review data are not exposed.
7. Admin: create/deactivate accounts, assign roles, inspect audit and job/provenance dashboard. To enable a new patient portal, create a PATIENT account, then staff links its email from the patient detail page. Existing patient links cannot be silently reassigned.

Signed content is immutable. An amendment creates a new report version with a reason; the previous released version remains available while the amendment is a draft. User access/role/password changes revoke all existing sessions.

## Images and documents

Original bytes remain unchanged under STORAGE_ROOT, mounted at ./storage/dev. Generated UUID keys prevent user filenames becoming filesystem paths. Keep database and storage backups together.

MAX_UPLOAD_BYTES defaults to 67108864 (64 MiB) per file and for the aggregate AI request. The initial DICOM decoder supports monochrome 8/16-bit native little-endian implicit/explicit VR, up to 4096×4096 pixels and 128 frames. Compressed/color DICOM is explicitly rejected (415). ZIP upload/extraction is not offered.

Viewer supports series/frame navigation, window center/width, zoom, pan, invert/reset, cyan AI boxes and amber doctor notes. Pixel spacing is honored when provided. It is a development viewer, not a clinically validated diagnostic device.

Clinical PDF uploads require a PDF signature and download as attachments. This check is not malware scanning.

## Worker and external integrations

The worker uses the backend image and existing Celery/Redis. PostgreSQL job rows are the durable queue; Beat wakes consumers every five seconds. Row locks prevent duplicate consumption. A crash rolls back the active transaction, leaving the job available. AI retries are bounded to three recorded attempts. Hermes failures permit explicit retry or independent doctor review.

Local worker source does not hot reload: `docker compose restart worker` after worker/adapter edits. Backend Uvicorn reloads; frontend Vite polls bind mounts every 250 ms on Windows.

For real services, set INTEGRATION_MODE=http, AI_SERVICE_BASE_URL, HERMES_SERVICE_BASE_URL, INTEGRATION_API_TOKEN as required, and INTEGRATION_TIMEOUT_SECONDS (default 30). Restart backend and worker. Exact request/response contracts are in docs/09-INTEGRATION-CONTRACTS.md. Live service compatibility and clinical validation require those external services; no engines are implemented here.

## Verification

```bash
docker compose exec -T backend pytest
docker compose exec -T backend ruff check .
docker compose exec -T backend mypy app
docker compose exec -T frontend npm run build
docker compose exec -T frontend npm run typecheck
docker compose exec -T frontend npm audit --omit=dev
docker compose exec -T backend alembic current
docker compose exec -T backend alembic upgrade head
docker compose exec -T backend alembic current
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT version();"'
docker compose exec -T redis redis-cli ping
```

For pgvector, run `SELECT extversion FROM pg_extension WHERE extname='vector';` in psql/pgAdmin.

Tests create a unique medvision_test_* database, migrate it, and drop only that database. They never reset the development DB or volumes. Test credentials are synthetic.

Optional browser smoke test from repo root: `node scripts/verify-mvp-browser.mjs`. Set CHROME_PATH if Chrome is not in the default Windows location. It reads local dev credentials without logging them and creates a clearly labeled synthetic study in the development database. It exercises actual Celery and role-specific UI. Browser profiles/screenshots go to the OS temporary directory.

## Persistence and troubleshooting

```bash
docker compose down
docker compose up -d
```

Never use down -v to troubleshoot; named PostgreSQL/Redis volumes survive ordinary down/up. PostgreSQL18 data is mounted at /var/lib/postgresql. Files remain in ./storage/dev.

If the Docker Linux named pipe is missing, start Docker Desktop, wait for docker version to return both client and server, then run compose up. Check service logs for failures. Never print full compose config into shared logs because it includes secrets.

Backend uses standard deb.debian.org sources; no regional mirror or silent apt fallback. Frontend uses npm ci and the lockfile. Version changes to dependencies require documentation; targeted adm-zip/fflate security overrides are recorded in ADR-0007.

This workspace was initialized without previous Git history. No commit was made because Git author identity is unset; configure your own user.name/user.email before committing. Existing staged foundation files and subsequent working-tree edits should be reviewed together. Never commit .env, storage data, node_modules or build caches.
