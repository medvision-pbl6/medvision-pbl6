# MedVision MVP handoff

Verification date: 2026-09-14 session. Scope: development MVP, milestones A–G.

## Completed workflow

Staff login → patient/study/clinical/laboratory/document intake → validated original DICOM upload → ingestion → durable AI job → immutable AI provenance/findings/localization → Hermes assessment/missing-data cycle → doctor claim/review/annotation → versioned report → sign → release → owning patient reads released report. Admin manages accounts/roles and views audit.

AI and Hermes development mocks are behind typed adapter interfaces, visibly labeled and prohibited outside development. The browser receives API data; it does not fabricate results.

## Evidence

- Docker Compose full backend/frontend build completed with exit code 0; fresh frontend image ran npm ci against the patched lockfile.
- Backend: 21 pytest tests passed; Ruff passed; mypy passed for 74 sources. Expanded portal/multi-role ownership regression also passed.
- Frontend: build and typecheck passed.
- Actual Chrome UI with real Celery worker: login, original-image rendering, zoom/pan/reset/invert, AI boxes, click-to-save doctor note, doctor review/report sign/release, patient visibility and cross-patient denial, admin users/audit all passed.
- PostgreSQL18.6, pgvector0.8.6, Redis PONG. Alembic current → upgrade head → current stayed at 0003_immutable_guards.
- Ordinary compose down/up preserved database counts, signed-report content digest and all original file checksums. See mvp-persistence.json.
- npm audit and npm audit --omit=dev both report zero vulnerabilities; normal ZIP roundtrips pass. See mvp-audit*.json and ADR-0007.
- Regression tests cover refresh rotation/replay, RBAC/session revocation, last-admin protection, raw upload size/cleanup, image decoding, idempotency, bounded failure retries, standalone worker model registration, missing clinical data, AI immutability, signed-content immutability and release ownership.

## Reproduction

See ../../SETUP.md. Scripts:
- scripts/verify-mvp-browser.mjs — optional Chrome/Node smoke test; creates synthetic development records.
- scripts/verify-dependency-audit.mjs — saves audit evidence and checks patched ZIP libraries.
- scripts/verify-persistence.mjs — restarts Compose without deleting volumes, compares DB/file snapshots.

## Limits and next work

This is a functional development MVP, not a clinically validated production deployment.

- External HTTP AI/Hermes adapters are implemented against the documented contract; live services, their credentials, real model outputs and clinical behavior have not been verified.
- DICOM currently supports native little-endian monochrome 8/16-bit files only; compressed/color formats are rejected explicitly. Bounding boxes are supported. Grad-CAM artifacts and advanced tools are future scope.
- The simplified worker holds the study transaction while contacting external services; queue/processing transitions become visible at commit. AI retries are bounded; Hermes retry is explicit.
- PDF signature validation is not malware scanning. Production storage, retention, backup/restore drills, deployment TLS/secrets, capacity testing and clinical acceptance remain.
- Vite warns about a large lazy Cornerstone chunk and an unused upstream Node URL import; tested viewer routes render correctly. Optimize/bundle-test additional upstream functionality when expanding viewer scope.
- Starlette emits deprecation warnings about its HTTPX TestClient transport; locked baseline versions were retained.
- Original DICOM and database data created by browser verification remain as clearly synthetic development records.
- No commit or push was performed. The repository has no prior commits; the initial Foundation is staged and MVP changes are unstaged/untracked because Git author identity was not configured.

Do not automatically begin advanced features or production deployment.
