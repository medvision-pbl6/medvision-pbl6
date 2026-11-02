# REAL AI VISION INTEGRATION STATUS

**Timestamp:** 2026-11-02T00:13:00+07:00  
**Scope:** Phase 1.1 & Phase 2/5 Verification of AI Vision (`AI_PROVIDER`, `ai-service`, DenseNet121 Checkpoint, Real DICOM Inference, 14-Class Grad-CAM)

---

## 1. Executive Status Summary

| Mode | `.env` Configuration | Status Classification | Verified Behavior |
|---|---|---|---|
| **Mock Mode (Default Dev Seed)** | `AI_PROVIDER=mock` (`INTEGRATION_MODE=mock`) | `MOCK_ONLY` (`AI VISION STATUS: MOCK / NOT VERIFIED WITH REAL INFERENCE`) | Uses [`DevelopmentAIAdapter`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/integrations/ai/client.py#L46-L78). Returns 1 synthetic `BOX` finding (`is_mock=True`, `model_name="DEVELOPMENT FIXTURE"`). No PyTorch model loaded; no Grad-CAM generated. |
| **Real AI Mode (`real-ai` Profile)** | `AI_PROVIDER=http` + `docker compose --profile real-ai up -d` | **`REAL_PROVIDER_VERIFIED`** | Uses [`HTTPAIAdapter`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/integrations/ai/client.py#L37-L44) calling `http://ai-service:8001/v1/analyze` (`medvision-ai-service` container built from `../Medvision_AI`). Loads pinned **DenseNet121** checkpoint, runs real PyTorch inference on 512×768 `DX` `PA` DICOM, and computes **14 class-specific 384×384 Grad-CAM PNG heatmaps** (`is_mock=False`). |

---

## 2. Detailed Answers to Phase 1.1 Audit Questions

### 2.1. Which service does `AI_PROVIDER` control?
- Defined in [`backend/app/core/config.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/core/config.py#L44-L53):
  - `settings.ai_provider` returns `self.AI_PROVIDER or self.INTEGRATION_MODE`.
- Consumed by [`get_ai_adapter()`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/integrations/ai/client.py#L81-L82) inside both `medvision_backend` and the Celery worker (`medvision-worker-1` via [`process_ai_job`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/workers/tasks.py#L140-L220)).
- When `settings.ai_provider == "mock"`, `get_ai_adapter()` returns `DevelopmentAIAdapter()`.
- When `settings.ai_provider == "http"`, `get_ai_adapter()` returns `HTTPAIAdapter()`, which sends authenticated HTTP `POST /v1/analyze` requests to `AI_SERVICE_BASE_URL` (`http://ai-service:8001`).

### 2.2. What happens when `AI_PROVIDER=mock`?
- When `.env` has `AI_PROVIDER=mock` (as it was during the fast hospital workflow regression suite):
  - `DevelopmentAIAdapter.analyze()` returns a hardcoded `AIResponse` with `model_name="DEVELOPMENT FIXTURE"`, `model_version="mock-1"`, `is_mock=True`, and 1 synthetic finding (`label="Synthetic demonstration finding"`, `probability=0.42`, `kind="BOX"`).
  - Therefore, any test run executed while `AI_PROVIDER=mock` is strictly:
    **`AI VISION STATUS: MOCK / NOT VERIFIED WITH REAL INFERENCE`**

### 2.3. Is real DenseNet121 loaded and verified with `AI_PROVIDER=http`?
- **YES (`REAL_PROVIDER_VERIFIED`).**
- The sibling repository `../Medvision_AI` (`E:\DHNAM4HK1\Medvision_AI`, commit `760e49d26dd3df5ff71c20fa26168114024a995a`) and container `medvision-ai-service-1` (`medvision-ai-service:latest`, `http://ai-service:8001`) are present and running on this machine.
- Health check output from `medvision-ai-service-1`:
  ```json
  {"status":"ready","output_count":14,"device":"cpu"}
  ```
- Pinned checkpoint verified by SHA-256 before and during inference:
  - **Model:** `DenseNet121` (`classifier_shape: [14, 1024]`, `strict_load: true`, `torch_version: 2.8.0+cpu`)
  - **Model Version:** `vinbigdata-baseline-epoch8-515c268fc147`
  - **Checkpoint SHA-256:** `515c268fc1472dfa58d66beb8275c15d11ab793af8b4d8ecc4cc0d76b43e46e9`
  - **Preprocessing Version:** `team-inference-760e49d-e71c2fc23f36` (384×384, `percentile_0.5_99.5`, `MONOCHROME1` inversion, ImageNet mean/std normalization)
  - **Threshold Version:** `validation-f1-982b44f9fd40` (per-class calibrated thresholds for all 14 VinBigData thoracic labels)

### 2.4. Does it perform real DICOM inference and compute real Grad-CAM heatmaps?
- **YES.** During live execution of `node scripts/verify-real-ai-e2e.mjs` with `AI_PROVIDER=http`:
  - **Study Created:** `f658decb-4f7b-445d-87a1-4eecc321735b` (`S-2F38CD913D60`)
  - **AI Job ID:** `43a78234-0bb3-4cf2-8b7a-c28b4902e0d6` (`QUEUED` → `PROCESSING` → `COMPLETED`)
  - **AI Run ID:** `f112795f-2548-4962-b706-0136f61376ec`
  - **AI Result ID:** `da45f4e8-d50d-4220-b532-6d0f9e882971`
  - **Max Score Difference vs. Reference PyTorch Audit (`docs/verification/real-ai/model-audit.json`):** `0` (`max_original_score_difference: 0`)
  - **Grad-CAM Computation:** Computed from `target_layer="features.norm5"` for all **14 classes** (`384×384` RGBA PNG overlays persisted and served via `/api/v1/studies/{study_id}/ai/artifacts/{localization_id}`, with SHA-256 verified in browser for `Aortic enlargement`, `Cardiomegaly`, and `Pneumothorax`).
  - **Viewer Coordinate Alignment:** Verified across `initial`, `Zoom in`, `Right`, `Down`, `Invert`, `Reset`, and `window_level` transforms with maximum CSS pixel error `0.0000305 px` (`< 0.01 px` threshold).
  - **Timing Breakdown (Live Run):** `preprocess: 67.51 ms`, `inference: 668.97 ms`, `gradcam (14 classes): 25,530.41 ms`, `total: 26,267.48 ms`.
  - **Provenance Persisted on `AIResult`:**
    - `is_mock: false`
    - `provenance.provider: "real"`
    - `provenance.checkpoint_sha256: "515c268fc1472dfa58d66beb8275c15d11ab793af8b4d8ecc4cc0d76b43e46e9"`
    - `provenance.ai_repository_commit: "760e49d26dd3df5ff71c20fa26168114024a995a"`
  - **Evidence Files:**
    - [`docs/verification/real-ai/final-browser-e2e.json`](file:///e:/ĐHNAM4HK1/PBL6/docs/verification/real-ai/final-browser-e2e.json)
    - [`verification/final-system-completion/EVIDENCE/24-real-ai-gradcam-viewer.png`](file:///e:/ĐHNAM4HK1/PBL6/verification/final-system-completion/EVIDENCE/24-real-ai-gradcam-viewer.png)

