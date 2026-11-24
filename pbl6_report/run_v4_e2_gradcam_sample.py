"""Run real MedVision AI V4 E2 inference + Grad-CAM on real positive test DICOMs from test_data/."""
import json
import sys
from pathlib import Path
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

AI_MODEL_DIR = Path(r"e:\ĐHNAM4HK1\Medvision_AI\AI_model")
sys.path.insert(0, str(AI_MODEL_DIR))

from inference import (
    RAW_DICOM_MODE,
    create_overlay,
    draw_bboxes_on_image,
    extract_pseudo_bboxes_from_cam,
    generate_gradcam_for_class,
    get_device,
    load_model,
    predict_findings,
)

OUT_DIR = Path(r"e:\ĐHNAM4HK1\PBL6\pbl6_report\figures")
OUT_DIR.mkdir(parents=True, exist_ok=True)
DICOM_DIR = Path(r"e:\ĐHNAM4HK1\PBL6\test_data\dicom\positive")


def find_case(prefix: str) -> Path:
    matches = sorted(DICOM_DIR.glob(f"{prefix}*.dcm"))
    assert matches, f"No DICOM found matching {prefix}"
    return matches[0]


def run_case(dcm_path: Path, target_finding: str, out_png: Path, case_title: str, model, device):
    raw_bytes = dcm_path.read_bytes()
    gray, results, debug_info, input_tensor = predict_findings(
        file_bytes=raw_bytes,
        filename=dcm_path.name,
        input_mode=RAW_DICOM_MODE,
        model=model,
        device=device,
        model_id="e2",
    )
    target_item = next(r for r in results if r["finding"] == target_finding)
    cam = generate_gradcam_for_class(model, input_tensor, int(target_item["class_id"]))
    overlay = create_overlay(gray, cam, original_weight=0.6)
    bboxes = extract_pseudo_bboxes_from_cam(cam, cam_threshold=0.5, min_area_ratio=0.01)
    boxed = draw_bboxes_on_image(gray, bboxes)

    fig = plt.figure(figsize=(13.2, 4.3), dpi=220)
    fig.patch.set_facecolor("white")

    ax1 = fig.add_subplot(1, 4, 1)
    ax1.imshow(gray, cmap="gray")
    ax1.set_title("1. Ảnh DICOM chuẩn hóa (384×384)", fontsize=10, fontweight="bold", color="#0f3d66")
    ax1.axis("off")

    ax2 = fig.add_subplot(1, 4, 2)
    ax2.imshow(overlay)
    ax2.set_title(f"2. Grad-CAM ({target_finding})", fontsize=10, fontweight="bold", color="#0f3d66")
    ax2.axis("off")

    ax3 = fig.add_subplot(1, 4, 3)
    ax3.imshow(boxed)
    ax3.set_title(f"3. Pseudo-BBox (n={len(bboxes)}, cam>=0.5)", fontsize=10, fontweight="bold", color="#0f3d66")
    ax3.axis("off")

    ax4 = fig.add_subplot(1, 4, 4)
    top5 = results[:6]
    names = [f"{r['finding']} ({'POS' if r['positive'] else 'NEG'})" for r in reversed(top5)]
    scores = [r["score"] for r in reversed(top5)]
    colors = ["#dc2626" if r["positive"] else "#64748b" for r in reversed(top5)]
    y = np.arange(len(names))
    bars = ax4.barh(y, scores, color=colors, height=0.58)
    ax4.set_yticks(y)
    ax4.set_yticklabels(names, fontsize=8.5, fontweight="bold")
    ax4.set_xlim(0, 1.08)
    ax4.set_xlabel("Sigmoid Score", fontsize=8.5)
    ax4.set_title("4. Top-6 Dự đoán V4 E2", fontsize=10, fontweight="bold", color="#0f3d66")
    ax4.grid(axis="x", linestyle="--", alpha=0.4)
    for b, r in zip(bars, reversed(top5)):
        ax4.text(b.get_width() + 0.02, b.get_y() + b.get_height() / 2, f"{r['score']:.3f} (t={r['threshold']:.2f})", va="center", fontsize=7.5)

    fig.suptitle(case_title, fontsize=11.5, fontweight="bold", color="#0f172a", y=1.01)
    plt.tight_layout()
    fig.savefig(out_png, bbox_inches="tight")
    plt.close(fig)

    summary = {
        "file": dcm_path.name,
        "target_finding": target_finding,
        "target_score": round(target_item["score"], 4),
        "target_threshold": round(target_item["threshold"], 4),
        "target_positive": target_item["positive"],
        "pseudo_bboxes": bboxes,
        "top5": [{"finding": r["finding"], "score": round(r["score"], 4), "threshold": round(r["threshold"], 4), "positive": r["positive"]} for r in results[:5]],
    }
    print("CASE DONE:", json.dumps(summary, ensure_ascii=False))
    return summary


def main():
    device = get_device()
    model = load_model(device=device, model_id="e2")
    cases = [
        ("061_POSITIVE_Cardiomegaly", "Cardiomegaly", OUT_DIR / "v4_e2_gradcam_cardiomegaly.png",
         "Ca kiểm chứng thực tế 1: Bệnh nhân có nhãn Cardiomegaly — Dự đoán mô hình DenseNet121 V4 E2 & Grad-CAM"),
        ("046_POSITIVE_Pleural_effusion", "Pleural effusion", OUT_DIR / "v4_e2_gradcam_pleural_effusion.png",
         "Ca kiểm chứng thực tế 2: Bệnh nhân có nhãn Pleural effusion — Dự đoán mô hình DenseNet121 V4 E2 & Grad-CAM"),
    ]
    out_meta = []
    for prefix, finding, png, title in cases:
        dcm = find_case(prefix)
        out_meta.append(run_case(dcm, finding, png, title, model, device))
    (OUT_DIR / "v4_e2_inference_samples.json").write_text(json.dumps(out_meta, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
