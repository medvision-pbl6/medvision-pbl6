"""Generate comparison charts (BEFORE vs AFTER N+1 fix) for Artillery Load Testing."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT_DIR = Path(r"e:\ĐHNAM4HK1\PBL6\verification\FINAL-WEB-REPORT\EVIDENCE\ARTILLERY")
before_data = json.loads((OUT_DIR / "artillery-before-perf-fix.json").read_text(encoding="utf-8"))
after_data = json.loads((OUT_DIR / "artillery-summary.json").read_text(encoding="utf-8"))

plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Segoe UI"]
plt.rcParams["axes.edgecolor"] = "#cbd5e1"

labels_map = {
    "01-baseline": "Baseline\n(5-15 VUs/s)",
    "02-load": "Load\n(10-30 VUs/s)",
    "03-stress": "Stress\n(20-80 VUs/s)",
    "04-spike": "Spike\n(10->100->10)",
}

b_map = {s["scenario"]: s["metrics"] for s in before_data["scenarios"]}
a_map = {s["scenario"]: s["metrics"] for s in after_data["scenarios"]}
keys = ["01-baseline", "02-load", "03-stress", "04-spike"]
x = np.arange(len(keys))
w = 0.35

# Chart 1: Error Rate (%) & Successful HTTP 200 Responses
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=220)
fig.patch.set_facecolor("white")

b_err = [b_map[k]["error_rate_pct"] for k in keys]
a_err = [a_map[k]["error_rate_pct"] for k in keys]
bars1 = ax1.bar(x - w/2, b_err, w, label="Trước tối ưu (N+1 Query)", color="#dc2626", alpha=0.88)
bars2 = ax1.bar(x + w/2, a_err, w, label="Sau tối ưu (Bulk SQL)", color="#16a34a", alpha=0.9)
ax1.set_title("Tỷ lệ lỗi timeout (ERR_SOCKET_TIMEOUT %)", fontweight="bold", fontsize=11.5, color="#0f3d66")
ax1.set_xticks(x)
ax1.set_xticklabels([labels_map[k] for k in keys], fontsize=9.5)
ax1.set_ylabel("Error Rate (%)")
ax1.set_ylim(0, 82)
ax1.grid(axis="y", linestyle="--", alpha=0.4)
ax1.legend(fontsize=8.5)
for bar in list(bars1) + list(bars2):
    h = bar.get_height()
    ax1.annotate(f"{h:.1f}%", xy=(bar.get_x() + bar.get_width()/2, h), xytext=(0, 3),
                 textcoords="offset points", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

b_ok = [b_map[k]["http_200"] for k in keys]
a_ok = [a_map[k]["http_200"] for k in keys]
bars3 = ax2.bar(x - w/2, b_ok, w, label="Trước tối ưu", color="#94a3b8")
bars4 = ax2.bar(x + w/2, a_ok, w, label="Sau tối ưu", color="#1d4ed8")
ax2.set_title("Số phản hồi thành công (HTTP 200 OK)", fontweight="bold", fontsize=11.5, color="#0f3d66")
ax2.set_xticks(x)
ax2.set_xticklabels([labels_map[k] for k in keys], fontsize=9.5)
ax2.set_ylabel("Số request HTTP 200")
ax2.set_ylim(0, 3100)
ax2.grid(axis="y", linestyle="--", alpha=0.4)
ax2.legend(fontsize=8.5)
for bar in list(bars3) + list(bars4):
    h = bar.get_height()
    ax2.annotate(f"{int(h)}", xy=(bar.get_x() + bar.get_width()/2, h), xytext=(0, 3),
                 textcoords="offset points", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

fig.suptitle("ĐỐI CHIẾU HIỆU NĂNG ARTILLERY — TỶ LỆ LỖI & SỐ PHẢN HỒI HTTP 200 (BEFORE vs AFTER)", fontweight="bold", fontsize=12.5, color="#0f172a", y=0.99)
plt.tight_layout()
fig.savefig(OUT_DIR / "chart-artillery-errors-throughput.png", bbox_inches="tight")
plt.close(fig)

# Chart 2: Baseline Latency Improvement + /hospital/departments 4.76x Speedup
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.6), dpi=220)
fig.patch.set_facecolor("white")

metrics_lbl = ["Mean", "p50\n(Median)", "p95", "p99", "Max"]
b_lat = [b_map["01-baseline"]["rt_mean_ms"], b_map["01-baseline"]["rt_p50_ms"], b_map["01-baseline"]["rt_p95_ms"], b_map["01-baseline"]["rt_p99_ms"], b_map["01-baseline"]["rt_max_ms"]]
a_lat = [a_map["01-baseline"]["rt_mean_ms"], a_map["01-baseline"]["rt_p50_ms"], a_map["01-baseline"]["rt_p95_ms"], a_map["01-baseline"]["rt_p99_ms"], a_map["01-baseline"]["rt_max_ms"]]
xl = np.arange(len(metrics_lbl))
b1 = ax1.bar(xl - w/2, b_lat, w, label="Trước tối ưu (ms)", color="#ea580c", alpha=0.88)
b2 = ax1.bar(xl + w/2, a_lat, w, label="Sau tối ưu (ms)", color="#0284c7", alpha=0.92)
ax1.set_title("Độ trễ kịch bản Baseline (5-15 VUs/s)", fontweight="bold", fontsize=11.5, color="#0f3d66")
ax1.set_xticks(xl)
ax1.set_xticklabels(metrics_lbl, fontsize=9.5)
ax1.set_ylabel("Thời gian phản hồi (ms)")
ax1.set_ylim(0, 17500)
ax1.grid(axis="y", linestyle="--", alpha=0.4)
ax1.legend(fontsize=8.5)
for bar in list(b1) + list(b2):
    h = bar.get_height()
    ax1.annotate(f"{int(round(h))}", xy=(bar.get_x() + bar.get_width()/2, h), xytext=(0, 3),
                 textcoords="offset points", ha="center", va="bottom", fontsize=8, fontweight="bold")

# Endpoint latency + RPS comparison
cats = ["GET /departments\n(Avg Latency ms)", "Baseline RPS\n(req/s)", "Spike RPS\n(req/s)"]
b_ep = [331.5, b_map["01-baseline"]["rps_mean"], b_map["04-spike"]["rps_mean"]]
a_ep = [after_data["endpoint_departments_probe"]["avg_ms"], a_map["01-baseline"]["rps_mean"], a_map["04-spike"]["rps_mean"]]
xe = np.arange(len(cats))
e1 = ax2.bar(xe - w/2, b_ep, w, label="Trước tối ưu", color="#94a3b8")
e2 = ax2.bar(xe + w/2, a_ep, w, label="Sau tối ưu", color="#0f766e")
ax2.set_title("Tối ưu API N+1 (/hospital/departments) & Thông lượng (RPS)", fontweight="bold", fontsize=11.5, color="#0f3d66")
ax2.set_xticks(xe)
ax2.set_xticklabels(cats, fontsize=9.5)
ax2.set_ylim(0, 385)
ax2.grid(axis="y", linestyle="--", alpha=0.4)
ax2.legend(fontsize=8.5)
for bar in list(e1) + list(e2):
    h = bar.get_height()
    ax2.annotate(f"{h:.1f}" if h != int(h) else f"{int(h)}", xy=(bar.get_x() + bar.get_width()/2, h), xytext=(0, 3),
                 textcoords="offset points", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

fig.suptitle("HIỆU QUẢ KHẮC PHỤC BUG-PERF-001 (N+1 SQL) TRÊN ĐỘ TRỄ & THÔNG LƯỢNG", fontweight="bold", fontsize=12.5, color="#0f172a", y=0.99)
plt.tight_layout()
fig.savefig(OUT_DIR / "chart-artillery-latency-speedup.png", bbox_inches="tight")
plt.close(fig)
print("Generated Artillery comparison charts successfully!")
