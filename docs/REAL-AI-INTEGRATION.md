# Real AI integration

The Web calls a separate FastAPI service in the sibling Medvision_AI repository. The service reuses the team's unchanged DenseNet121 baseline inference code and checkpoint. No CBAM replacement, label padding, fake predictions or inference code was added to the Web backend.

## Repositories and reproducible setup

Web baseline: f393eb6, branch dev. AI source: 760e49d26dd3df5ff71c20fa26168114024a995a, branch hoi. The new ai_service directory is an uncommitted addition in the AI checkout; it must accompany this Web handoff. Cloning the upstream AI commit alone does not yet include the service wrapper. Nothing was committed or pushed.

1. Place the audited AI checkout at ../Medvision_AI (or set AI_REPOSITORY_PATH). Keep its AI_model artifacts unchanged and include the reviewed ai_service directory.
2. In the ignored Web .env set AI_PROVIDER=http, HERMES_PROVIDER=mock, AI_SERVICE_BASE_URL=http://ai-service:8001, AI_DEVICE=cpu. Generate a private AI_SERVICE_TOKEN shared by backend/worker/service; do not put it in documentation or Git.
3. Keep AI_EXPECTED_CHECKPOINT_SHA256=515c268fc1472dfa58d66beb8275c15d11ab793af8b4d8ecc4cc0d76b43e46e9.
4. Run docker compose --profile real-ai build ai-service, then docker compose --profile real-ai up -d. Backend startup applies Alembic migrations; worker uses the same backend image.
5. Check docker compose ps. The service has no host-published port: http://ai-service:8001 is reachable inside the Compose network. The browser talks only to the Web API.
6. To return to mock development, set AI_PROVIDER=mock and HERMES_PROVIDER=mock, recreate backend/worker. Ordinary docker compose up -d --build still works with .env.example defaults and without the optional AI profile.

Read timeout is 120 seconds, connection timeout 5 seconds, claim recovery lease 180 seconds, maximum attempts 3. Lease must exceed read timeout. Increase both together for slower hardware or larger admitted studies. Service accepts at most 4 single-frame PA/AP DX/CR images and 64 MiB total original bytes; raw request cap is 90 MiB including base64.

## Canonical API and output

POST /v1/analyze is the canonical Web contract. POST /v1/predict is an intentional compatibility alias to the same handler, not a second schema. GET /health and /ready are unauthenticated internal probes. GET /model-info and prediction require the shared Bearer token. Idempotency-Key and X-Request-ID contain the persistent AI job UUID; the response preserves correlation.

Input is the original base64 DICOM, checksum, instance UUID and dimensions. No path or URL is accepted as an image source. Clinical/lab context remains in the existing adapter payload but the image classifier does not use those fields.

Each image produces 14 canonical findings with raw sigmoid score (legacy wire field probability), its full-precision class threshold, comparison decision, instance ID and a class-specific HEATMAP. Scores are not calibrated probabilities of disease. The service generates all 14 real Grad-CAMs; failed CAM generation produces a warning and no fabricated localization. No detector boxes are synthesized.

Manifest validates checkpoint/source/metadata SHA-256, exact labels/order, thresholds, preprocessing and startup inference. Explicit unavailable CUDA fails readiness; auto falls back to CPU. FP32 is the default; no FP16 optimization is enabled.

## Persistence and failure handling

Migration 0005_real_ai_provenance follows 0004_evidence_category. Old migrations and historical immutable results are preserved. New results store provider, checkpoint hash, repository commit, service/model/preprocessing/threshold versions, request ID, device and timing. AIResult.run_id links to AIRun.job_id and timestamps. Per-image findings retain threshold/positive values.

Historical mock rows retain is_mock=true; their provenance may be empty because they predate the new column. Their effective provider is mock, never real. New mock results explicitly store provider=mock. No historical row is rewritten.

The worker commits a PROCESSING claim before the network call. Expired claims recover after a worker crash; attempts remain bounded. It holds row locks while writing each attempt, and a unique run/result relationship prevents duplicate official results. Transient transport/5xx/408/429 failures retry; malformed output/other 4xx do not. Failed attempts return the study to INGESTED after exhaustion and leave original DICOM available.

Heatmaps are bounded PNG files in existing protected storage. Database localization rows hold checksum, full-image geometry and a private storage key. The API exposes a permission-checked artifact URL instead of the storage key. Patient accounts cannot read internal AI, review or heatmap endpoints.

## Viewer transform

The complete source image is resized to 384x384; there is no crop, padding or anatomical reorientation. For CAM pixel centre (u,v), original index is ((u+.5)*columns/384-.5, (v+.5)*rows/384-.5). SVG boundaries use source indices -0.5 to columns/rows-0.5 and Cornerstone index→world→canvas. This preserves source pixel spacing and current viewer transforms. MONOCHROME1 and window/level change intensities, not coordinates.

The viewer shows one selected class heatmap, labels weak localization explicitly, preserves legacy mock BOX overlays and independent doctor notes. VI translations affect presentation only.

## Verification

Machine-readable evidence is in verification/real-ai. model-audit.json records strict original checkpoint loading and 14 scores; e2e.json records the first real Celery/API workflow; browser.json contains measured coordinate errors. final-browser-e2e.json and benchmark results are recorded by the final continuation when successful.

Reproduction scripts:
- AI checkout: ai_service/scripts/benchmark.py (same DICOM, original/service tensor and score comparison, all 14 Grad-CAMs).
- Web: backend/scripts/verify_real_ai.py (live API/Celery workflow; expects /tmp/medvision-synthetic.dcm and /tmp/model-audit.json prepared from the audit).
- Web: scripts/verify-real-ai-e2e.mjs (Chrome CDP, fresh Staff/Doctor/Patient/Admin browser workflow; development seed credentials are read privately from .env).

See AI-INFERENCE-BENCHMARK.md for measured performance and AI-QUALITY-GATE.md for evidence limits.

Final continuation: CUDA FP32 equivalence PASS; fresh browser E2E PASS; clean AI test image 20/20 PASS; Web backend 28/28 PASS; restart persistence PASS. Current source state remains uncommitted in both repos.
