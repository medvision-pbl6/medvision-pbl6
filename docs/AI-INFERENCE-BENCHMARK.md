# AI inference benchmark — 2026-09-23

Machine: AMD Ryzen 7 5800H, NVIDIA GeForce RTX 3050 Laptop GPU (4096 MiB), Windows Docker Desktop Linux containers, NVIDIA driver 596.08. PyTorch CPU 2.8.0+cpu / CUDA 2.8.0+cu128, CUDA runtime 12.8, torchvision 0.23.0. No host CUDA toolkit was installed. OpenCV headless 4.12.0.88 is a declared runtime dependency.

Checkpoint: AI_model/model.pth, SHA256 515c268fc1472dfa58d66beb8275c15d11ab793af8b4d8ecc4cc0d76b43e46e9. DenseNet121 baseline, 14 findings, features.norm5 Grad-CAM. Input: identical nonclinical 512x768 PA DICOM bytes (SHA256 dc036157b8b3951a6234ecced23f16018ac92d8ed366d3d5f2e7a6d46e428c9a), resized by original code to 3x384x384.

Protocol: FP32, no autocast/FP16/TF32; two warmup forward passes and one CAM, then one measured request generating all 14 CAMs and PNGs. CUDA synchronization is performed; returning scores/CAMs to CPU also synchronizes each operation. Load includes manifest validation and startup self-test. These are single-request observations, not p95/throughput claims. Other development services were running.

| Measurement | CPU | RTX 3050 |
|---|---:|---:|
| Preprocessing | 15.162 ms | 32.965 ms |
| Forward inference | 501.066 ms | 46.780 ms |
| 14 Grad-CAMs + PNG encoding | 19226.550 ms | 2616.520 ms |
| Total request | 19743.157 ms | 2696.633 ms |
| Startup load/self-test | 2790.147 ms | 2605.260 ms |
| Process peak RSS | 1489.5 MiB | 1294.3 MiB |
| Peak PyTorch VRAM allocated | N/A | 451.9 MiB |
| Peak PyTorch VRAM reserved | N/A | 492.0 MiB |

VRAM values are PyTorch allocator measurements, not total GPU memory including driver/display allocations. Original/service tensors and scores match exactly on each device. All 14 CUDA CAMs are finite 384x384 maps in [0,1], with class index/label recorded in benchmark-cuda.json. Some classes legitimately produce all-zero CAM after ReLU; no synthetic activation is added.

## CPU/GPU equivalence

Tolerance: absolute 1e-4. Maximum difference: 0.0000012516975402832031. Mean: 2.8658126081739154e-7. Result: PASS. Label order, thresholds, checkpoint and original image hashes match.

| Label | CPU score | GPU score | Absolute difference |
|---|---:|---:|---:|
| Aortic enlargement | 0.315923870 | 0.315924257 | 3.874e-7 |
| Atelectasis | 0.116042547 | 0.116042443 | 1.043e-7 |
| Calcification | 0.078266084 | 0.078266099 | 1.490e-8 |
| Cardiomegaly | 0.292696714 | 0.292696744 | 2.980e-8 |
| Consolidation | 0.138370886 | 0.138370648 | 2.384e-7 |
| ILD | 0.114093080 | 0.114093244 | 1.639e-7 |
| Infiltration | 0.361579865 | 0.361579984 | 1.192e-7 |
| Lung Opacity | 0.541201293 | 0.541200638 | 6.557e-7 |
| Nodule/Mass | 0.216647148 | 0.216647729 | 5.811e-7 |
| Other lesion | 0.200191721 | 0.200191751 | 2.980e-8 |
| Pleural effusion | 0.370823532 | 0.370822281 | 1.252e-6 |
| Pleural thickening | 0.310553312 | 0.310553282 | 2.980e-8 |
| Pneumothorax | 0.058732428 | 0.058732349 | 7.823e-8 |
| Pulmonary fibrosis | 0.340809107 | 0.340809435 | 3.278e-7 |

## Grad-CAM strategies

| Strategy | Benefit | Tradeoff | Decision |
|---|---|---|---|
| All 14 immediately | Every class is available and immutable with the result | Main cost: 19.23 s CPU / 2.62 s GPU here | Retained |
| Positive classes only | Fewer maps when few scores exceed thresholds | Removes negative-class explanations; this sample has no positives | Not implemented |
| On demand | Faster initial scores | Requires authenticated jobs/cache/provenance and delayed maps; no measured latency yet | Future recommendation after workload profiling |

No measured speed claims are made for unimplemented alternatives. Keep all 14 for current demo; GPU is optional and production Compose remains CPU. Reproduction: ../Medvision_AI/ai_service/README.md and scripts/benchmark.py. Raw evidence: verification/real-ai/benchmark-cpu.json, benchmark-cuda.json, cpu-gpu-equivalence.json. Download/build time is excluded.
