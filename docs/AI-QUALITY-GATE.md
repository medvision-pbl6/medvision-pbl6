# AI quality gate

Engineering readiness and clinical validity are separate. The deployed architecture is **DenseNet121 baseline**, not the CBAM ablation. The original checkpoint strictly loads with a [14,1024] classifier head. Engineering tests use nonclinical synthetic DICOM images and demonstrate software integration, not diagnostic accuracy.

Clinical status: **NOT_CLINICALLY_VALIDATED**. No external clinical validation evidence was found in the audited repository.

## Reported validation evidence

Source: Bao_cao_chi_tiet_MedVision_AI_VinBigData_hien_tai.docx in AI commit 760e49d26dd3df5ff71c20fa26168114024a995a. Values below are transcribed from the team's report, not recomputed. The named raw predictions, CSV metrics and training notebooks are not in the checkout.

Reported dataset: VinBigData/VinDr-CXR, 42 uncertain-only images excluded, 14,958 retained, 11,966 train and 2,992 validation, no image overlap; image labels use at least 2/3 reader agreement. Baseline BEST epoch 8 was selected over CBAM epoch 7. Per-class thresholds were optimized for F1 on this validation set.

| Baseline metric | Reported value |
|---|---:|
| Macro ROC-AUC | 95.98% |
| Macro PR-AUC | 53.68% |
| Macro precision | 54.13% |
| Macro recall / sensitivity | 58.71% |
| Macro F1 | 55.34% |
| Micro PR-AUC | 64.73% |
| Micro ROC-AUC | 97.25% |

| Canonical finding | PR-AUC % | F1 % | Recall % |
|---|---:|---:|---:|
| Aortic enlargement | 86.57 | 79.75 | 82.73 |
| Atelectasis | 32.57 | 38.46 | 41.67 |
| Calcification | 33.40 | 39.08 | 48.57 |
| Cardiomegaly | 86.67 | 79.95 | 86.23 |
| Consolidation | 35.17 | 41.38 | 50.00 |
| ILD | 52.05 | 53.85 | 70.00 |
| Infiltration | 45.16 | 53.06 | 53.06 |
| Lung Opacity | 48.30 | 52.17 | 55.05 |
| Nodule/Mass | 33.76 | 41.35 | 53.09 |
| Other lesion | 19.45 | 28.57 | 30.56 |
| Pleural effusion | 91.20 | 86.05 | 87.40 |
| Pleural thickening | 61.01 | 61.79 | 64.77 |
| Pneumothorax | 62.93 | 63.16 | 50.00 |
| Pulmonary fibrosis | 63.29 | 56.09 | 48.77 |

Specificity and per-class precision were not recovered from the inspected evidence; none is inferred. On 1,762 image-finding pairs, the report gives macro/micro pointing accuracy 54.09%/50.51%, macro/micro IoU 25.17%/21.26%, median IoU 16.53%, with CAM mask threshold 0.50 tuned on validation. These localization metrics do not establish precise detection or segmentation.

## Limits

The service reproduces supplied inference preprocessing exactly, including omission of rescale/window/VOI LUT and use of percentile normalization. The report describes this pipeline; the original training run cannot be independently reproduced without missing training/evaluation artifacts. No claim of independently retrained or externally validated performance is made.

PA/AP DX/CR is a conservative service admission rule, not proof of clinical coverage. Sigmoid outputs are uncalibrated model scores. Negative threshold decisions do not rule out disease. Synthetic E2E images cannot test sensitivity, specificity, generalization or clinical usefulness.

Engineering/demo decision is recorded in the final handoff after CUDA, browser and regression checks; it does not change the clinical status.

## Final engineering decision (2026-09-23)

READY_FOR_INTEGRATION / READY_FOR_DEMO. CPU and RTX 3050 inference/equivalence, all 14 Grad-CAMs, fresh browser E2E, failure fallback, immutable persistence and regression passed. See benchmark and verification/real-ai. Clinical status remains NOT_CLINICALLY_VALIDATED.
