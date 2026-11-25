# Real AI integration

## Current E2 model status (2026-11-10)

The sibling `Medvision_AI/AI_model` now selects `v4_e2` by default. Its
`models/v4_e2/inference_weights.pth` is an inference-only export of the supplied
V4 E2 checkpoint (source SHA-256
`87ae815b758b1b7425157d419da5a5e1d116d9d5f1225347274e3c84e7a97c19`).
The exported weights SHA-256 is
`cdbf31bec73904c334f39dd1bac3cd850cc1f3f43dc8a278b659109db12a804a`;
this is the value the Web adapter must compare with `AI_EXPECTED_CHECKPOINT_SHA256`.
The 14 labels keep their canonical order. E2's validation-optimized thresholds
are versioned in the AI checkout. They were tuned and evaluated on the same
validation set, so their decisions are exploratory. The provided E2 folder
does not include the training inference preprocessing package; the current AI
loader uses the documented cached grayscale/three-channel/ImageNet tensor
path. Exact DICOM-to-cache equivalence for new inputs remains **unverified**.
The config SHA embedded in the checkpoint differs from the SHA of the
packaged config JSON; both are recorded in the E2 manifest.

The sibling AI checkout now includes `ai_service` with the Web `/v1/analyze`
contract. Run `./scripts/ai-service-e2.sh start` from this repository to build
and start only the E2 service on the host's native CPU architecture; see the
sibling `ai_service/README.md` for details. The
default Web development provider remains `mock` until explicitly configured.
The local development run on 2026-11-10 used `AI_PROVIDER=http` and
`HERMES_PROVIDER=mock`: a generated DICOM passed staff upload, Celery E2
inference, 14 stored findings and RGBA Grad-CAM artifacts. The current workflow
rejects a Hermes request for that real AI result, creates no mock assessment,
then follows independent doctor review, report sign/release and patient isolation. Headless
Chrome also displayed the E2 result and heatmap in the doctor viewer. Run the
two verification commands in the README to create a new synthetic study and
inspect it. The safe local evidence is under ignored
`.runtime/e2-web-workflow/`; the test does not authorize real patient input.
To select the old checkpoint for the standalone AI demo, set
`MEDVISION_AI_MODEL=baseline` before starting it.

The following section records the earlier real-AI integration design. Its
historical validation evidence does not certify the new E2 checkpoint or
service image; use the E2 service README and current tests for those claims.

## Historical repositories and setup

Web baseline: f393eb6, branch dev. AI source: 760e49d26dd3df5ff71c20fa26168114024a995a, branch hoi. The new ai_service directory is an uncommitted addition in the AI checkout; it must accompany this Web handoff. Cloning the upstream AI commit alone does not yet include the service wrapper. Nothing was committed or pushed.

1. Place the audited AI checkout at ../Medvision_AI (or set AI_REPOSITORY_PATH). The historical setup additionally required a reviewed `ai_service` directory.
2. In the ignored Web .env set AI_PROVIDER=http, HERMES_PROVIDER=mock, AI_SERVICE_BASE_URL=http://ai-service:8001, AI_DEVICE=cpu. Generate a private AI_SERVICE_TOKEN shared by backend/worker/service; do not put it in documentation or Git.
3. For E2, set `AI_EXPECTED_CHECKPOINT_SHA256=cdbf31bec73904c334f39dd1bac3cd850cc1f3f43dc8a278b659109db12a804a` after an E2 service exists and reports this artifact hash.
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
