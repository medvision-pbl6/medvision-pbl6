# AI model audit

Audit started 2026-09-22. This file distinguishes repository evidence from executed validation.

## Source and artifacts

- Repository: https://github.com/hoi936/Medvision_AI
- Checkout: sibling `../Medvision_AI`, separate Git history, default branch `hoi`.
- Commit: `760e49d26dd3df5ff71c20fa26168114024a995a`.
- Original inference: `AI_model/inference.py`; metadata: `class_names.json`, `preprocessing.json`, `thresholds.json`.
- Checkpoint: `AI_model/model.pth`, 28,401,175 bytes.
- SHA256: `515c268fc1472dfa58d66beb8275c15d11ab793af8b4d8ecc4cc0d76b43e46e9`.
- Source architecture: torchvision DenseNet121, Linear(1024,14), strict state-dict loading. No CBAM in this inference implementation.
- Source claims: baseline BEST epoch 8. The included training report selects baseline over the CBAM ablation.
- Checkpoint verified by original code: classifier.weight shape [14,1024], strict load succeeds, all 14 sigmoid scores finite. Executed evidence: verification/real-ai/model-audit.json.

## Exact ordered labels declared by the source

0. Aortic enlargement
1. Atelectasis
2. Calcification
3. Cardiomegaly
4. Consolidation
5. ILD
6. Infiltration
7. Lung Opacity
8. Nodule/Mass
9. Other lesion
10. Pleural effusion
11. Pleural thickening
12. Pneumothorax
13. Pulmonary fibrosis

The current Web accepts a list of findings; it does not hardcode a 12- or 14-output classifier. No labels will be padded, reordered by guess, or invented. The actual checkpoint confirms 14 outputs; the 12/14 ambiguity is resolved without padding.

## Preprocessing in the supplied inference implementation

Raw DICOM: pydicom pixel_array → float32 → MONOCHROME1 inversion (max minus pixels) → sanitize nonfinite pixels → p0.5/p99.5 clip, with min/max fallback → scale to [0,1] → OpenCV INTER_AREA resize to 384×384 → uint8 truncation → stack grayscale into RGB → torchvision ToTensor → Normalize.

- ImageNet mean: [0.485, 0.456, 0.406]; std: [0.229, 0.224, 0.225]. These values are explicitly supplied by the team.
- No rescale slope/intercept, modality LUT, VOI LUT/windowing, crop, orientation rotation or letterbox is applied by the original code.
- Signed pixel decoding is delegated to pydicom; values are converted to float32 before normalization.
- Cached PNG/JPG skips percentile normalization; external PNG/JPG applies it once.
- DICOM must decode to a two-dimensional grayscale array; multi-frame is rejected.
- No PA/AP/lateral admission checks exist in original inference. Supported clinical view coverage is not proven by this permissive parser.

## Thresholds and uncertainty

The shipped JSON has fourteen class-specific thresholds, not 0.5. The included report says these were optimized for F1 on validation. Full precision values and metadata hashes are recorded in ai_service/model_manifest.json and verification/real-ai/service-info.json. Scores are uncalibrated sigmoid scores.

The training report describes majority vote (at least 2/3 readers), exclusion of 42 uncertain-only images, 14,958 retained images, 11,966 train / 2,992 validation, no image overlap. These are reported facts, not re-computed here. No finding is represented by fourteen zero labels.

## Grad-CAM

Original function: `generate_gradcam_for_class`; target layer `model.features.norm5`. Backpropagate one class logit; spatial-average gradients; weighted activations; ReLU; bilinear interpolation to 384×384 with align_corners=False; min/max normalization. This is weak localization, not segmentation or detector boxes. Original pseudo-box helpers will not be presented as genuine predicted bounding boxes.

## Evaluation evidence and limits

Source: `Bao_cao_chi_tiet_MedVision_AI_VinBigData_hien_tai.docx` in the audited commit. Training/evaluation notebooks, raw validation predictions and the CSV artifacts named in that report are not present in the checkout. See AI-QUALITY-GATE.md for reported metrics and their limits.

Executed original/service inference matches all 14 scores exactly on the safe 512x768 synthetic PA DICOM. Four signed/unsigned MONOCHROME1/2 preprocessing comparisons match element-for-element. The real Celery workflow persists 14 findings and 14 heatmaps; see verification/real-ai. Clinical validation is not established. The supplied inference pipeline matches the team report; missing training notebooks prevent independent reproduction of the original training run.
