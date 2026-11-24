"""Generate high-DPI comparison chart for MedVision AI V1 -> V4 E2 from verified model registry/evidence."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path(r"e:\ĐHNAM4HK1\PBL6\pbl6_report\figures\ai_v1_to_v4_comparison.png")
OUT.parent.mkdir(parents=True, exist_ok=True)

plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Segoe UI"]
plt.rcParams["axes.edgecolor"] = "#cbd5e1"

versions = [
    "V1\nBaseline",
    "V2\n+CBAM",
    "V3\nCheXpert",
    "V4 E0\nControl",
    "V4 E1\nSqrt Wt",
    "V4 E2\nEffNum β=0.99",
]
macro_pr = [53.68, 52.07, 57.56, 58.91, 60.48, 60.62]
macro_f1 = [55.34, 54.07, 57.71, 59.28, 60.27, 61.30]
micro_pr = [64.73, 68.00, 79.29, 79.34, 78.99, 79.11]

x = np.arange(len(versions))
w = 0.25

fig, ax = plt.subplots(figsize=(11.5, 4.8), dpi=220)
fig.patch.set_facecolor("white")

b1 = ax.bar(x - w, macro_pr, w, label="Macro PR-AUC (%)", color="#1d4ed8")
b2 = ax.bar(x, macro_f1, w, label="Macro F1 Val-tuned (%)", color="#0f766e")
b3 = ax.bar(x + w, micro_pr, w, label="Micro PR-AUC (%)", color="#d97706")

ax.set_title(
    "TIẾN HÓA HIỆU NĂNG MÔ HÌNH PHÂN LOẠI 14 BẤT THƯỜNG X-QUANG NGỰC (V1 → V4 E2)",
    fontweight="bold",
    fontsize=11.8,
    color="#0f3d66",
    pad=12,
)
ax.set_xticks(x)
ax.set_xticklabels(versions, fontsize=9.5, fontweight="bold")
ax.set_ylabel("Giá trị chỉ số (%)", fontsize=10)
ax.set_ylim(40, 88)
ax.grid(axis="y", linestyle="--", alpha=0.4)
ax.legend(loc="upper left", fontsize=9.2, ncol=3)

for bar in list(b1) + list(b2) + list(b3):
    h = bar.get_height()
    ax.annotate(
        f"{h:.2f}",
        xy=(bar.get_x() + bar.get_width() / 2, h),
        xytext=(0, 3),
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=7.6,
        fontweight="bold",
    )

plt.tight_layout()
fig.savefig(OUT, bbox_inches="tight")
plt.close(fig)
print("Saved AI V1->V4 chart cleanly:", OUT)
