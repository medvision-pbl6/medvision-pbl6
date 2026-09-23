# ADR-0008: Real AI provenance and heatmaps

Status: accepted for development integration, 2026-09-23.

Keep AI/Hermes external as established by ADR-0004. Add an optional real-ai Compose profile using the separately versioned Medvision_AI service; no ML runtime dependency enters the Web image.

AI_PROVIDER and HERMES_PROVIDER independently override the legacy INTEGRATION_MODE fallback, permitting real AI with clearly marked mock Hermes. Keep canonical /v1/analyze; /v1/predict is an alias in the same service.

Append migration 0005 for immutable provenance, per-image finding identity and threshold decisions. Existing localization storage gains HEATMAP through the negotiated contract, with authenticated artifact delivery. Original code generates Grad-CAM, not detection boxes. All 14 heatmaps are retained to preserve negative-class explainability.

Make processing claims visible before network I/O and recover expired claims after worker termination with bounded attempts. Keep the existing durable PostgreSQL job queue and Celery wake-up mechanism. This does not provide a general distributed inference scheduler; high-concurrency deployment requires separate capacity planning.

Reuse Cornerstone's index/world/canvas mapping and half-pixel full-image resize coordinates. Do not rotate, crop, relabel or change preprocessing to make overlays appear plausible. Numerical browser verification is required.

New dependencies live only in AI ai_service/requirements.txt: matching torch 2.8.0 / torchvision 0.23.0, NumPy 2.2.6, OpenCV headless 4.12.0.88 and Pillow 11.3.0 support the original model/preprocessing/PNG pipeline. CPU and CUDA wheels use the same public versions; the build argument selects the official PyTorch wheel index. See https://pytorch.org/get-started/previous-versions/. Web locked versions are unchanged.
