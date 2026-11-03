#!/usr/bin/env python3
"""Benchmark MedVision DenseNet121 model against the 100-image ground truth test set."""

import csv
import sys
from pathlib import Path
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
AI_DIR = Path("/Users/ngovanhuy/PBL6/Medvision_AI/AI_model")
sys.path.insert(0, str(AI_DIR))

import inference

def main():
    csv_path = PROJECT_ROOT / "test_data" / "ground_truth_14_labels.csv"
    dicom_base = PROJECT_ROOT / "test_data" / "dicom"

    if not csv_path.exists() or not dicom_base.exists():
        print("Test data not found. Please run scripts/convert_test_images_to_dicom.py first.")
        return

    classes, thresholds, _ = inference.load_configuration()
    model = inference.load_model()

    with open(csv_path, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    print(f"Loaded {len(rows)} cases. Running inference through DenseNet121...")

    stats = {c: {"TP": 0, "FP": 0, "TN": 0, "FN": 0} for c in classes}
    all_zero_fp_count = 0
    total_all_zero = 0

    for idx, r in enumerate(rows, 1):
        rel_file = r["file"]
        grp = r["group"]
        stem = Path(rel_file).stem
        sub = "all_zero" if grp == "ALL_ZERO" else "positive"
        dcm_path = dicom_base / sub / f"{stem}.dcm"

        raw_bytes = dcm_path.read_bytes()
        gray = inference.read_dicom(raw_bytes)
        # Use predict_findings directly on array/bytes
        tensor = inference.prepare_tensor(gray).unsqueeze(0).to(inference.get_device())
        
        with inference.torch.no_grad():
            logits = model(tensor)
            probs = inference.torch.sigmoid(logits)[0].cpu().numpy()

        case_fp = 0
        for class_id, c in enumerate(classes):
            prob = float(probs[class_id])
            pred_positive = prob >= thresholds[c]
            gt_positive = int(r.get(c, 0)) == 1

            if gt_positive and pred_positive:
                stats[c]["TP"] += 1
            elif not gt_positive and pred_positive:
                stats[c]["FP"] += 1
                case_fp += 1
            elif not gt_positive and not pred_positive:
                stats[c]["TN"] += 1
            else:
                stats[c]["FN"] += 1

        if grp == "ALL_ZERO":
            total_all_zero += 1
            if case_fp > 0:
                all_zero_fp_count += 1

    print("\n" + "=" * 78)
    print(f"{'Finding':24s} | {'TP':4s} | {'FP':4s} | {'TN':4s} | {'FN':4s} | {'Sens/Rec':8s} | {'Spec':8s}")
    print("=" * 78)
    for c in classes:
        tp = stats[c]["TP"]
        fp = stats[c]["FP"]
        tn = stats[c]["TN"]
        fn = stats[c]["FN"]
        sens = (tp / (tp + fn)) * 100 if (tp + fn) > 0 else 0.0
        spec = (tn / (tn + fp)) * 100 if (tn + fp) > 0 else 0.0
        print(f"{c:24s} | {tp:4d} | {fp:4d} | {tn:4d} | {fn:4d} | {sens:7.1f}% | {spec:7.1f}%")

    print("=" * 78)
    all_zero_spec = ((total_all_zero - all_zero_fp_count) / total_all_zero) * 100 if total_all_zero else 0
    print(f"Nhóm đối chứng ALL_ZERO: {total_all_zero} ca | Đúng chuẩn âm tính hoàn toàn: {total_all_zero - all_zero_fp_count}/{total_all_zero} ({all_zero_spec:.1f}%)")
    print("=" * 78)

if __name__ == "__main__":
    main()

