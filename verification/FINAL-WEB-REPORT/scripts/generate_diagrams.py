"""Render verified PTTK & Architecture SVG/HTML diagrams to high-res PNGs via headless Chrome."""
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

OUT_DIR = Path(r"e:\ĐHNAM4HK1\PBL6\verification\FINAL-WEB-REPORT\diagrams")
OUT_DIR.mkdir(parents=True, exist_ok=True)
SCRATCH_HTML = OUT_DIR / "_tmp_render.html"


def render_svg_to_png(filename: str, width: int, height: int, title: str, subtitle: str, svg_body: str) -> Path:
    html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; font-family: 'Segoe UI', 'Inter', Arial, sans-serif; }}
  body {{ margin: 0; padding: 20px; background: #ffffff; color: #0f172a; }}
  .frame {{
    width: {width}px; border: 1.5px solid #cbd5e1; border-radius: 12px;
    background: #ffffff; padding: 18px 22px;
  }}
  .hdr {{ border-bottom: 2px solid #0f4c81; padding-bottom: 8px; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: baseline; }}
  .title {{ font-size: 20px; font-weight: 800; color: #0f3d66; }}
  .sub {{ font-size: 12px; font-weight: 600; color: #475569; }}
  svg {{ display: block; width: 100%; height: auto; }}
  text {{ font-family: 'Segoe UI', Arial, sans-serif; }}
</style>
</head>
<body>
  <div class="frame">
    <div class="hdr">
      <div class="title">{title}</div>
      <div class="sub">{subtitle}</div>
    </div>
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">
      <defs>
        <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#1e40af" />
        </marker>
        <marker id="arrow-gray" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b" />
        </marker>
        <marker id="arrow-green" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#0f766e" />
        </marker>
        <marker id="arrow-amber" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#b45309" />
        </marker>
      </defs>
      {svg_body}
    </svg>
  </div>
</body>
</html>"""
    SCRATCH_HTML.write_text(html, encoding="utf-8")
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument(f"--window-size={width + 80},{height + 160}")
    driver = webdriver.Chrome(options=opts)
    try:
        driver.execute_cdp_cmd(
            "Emulation.setDeviceMetricsOverride",
            {"width": width + 60, "height": height + 130, "deviceScaleFactor": 2, "mobile": False},
        )
        driver.get(SCRATCH_HTML.as_uri())
        el = driver.find_element("css selector", ".frame")
        out_path = OUT_DIR / filename
        el.screenshot(str(out_path))
        return out_path
    finally:
        driver.quit()


def box(x, y, w, h, title, lines=None, fill="#eff6ff", stroke="#1d4ed8", title_color="#0f3d66", dash=""):
    lines = lines or []
    dash_attr = f'stroke-dasharray="{dash}"' if dash else ""
    parts = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{fill}" stroke="{stroke}" stroke-width="1.8" {dash_attr} />',
        f'<text x="{x + w/2}" y="{y + 22}" text-anchor="middle" font-size="13.5" font-weight="800" fill="{title_color}">{title}</text>',
    ]
    for idx, line in enumerate(lines):
        parts.append(
            f'<text x="{x + w/2}" y="{y + 42 + idx * 17}" text-anchor="middle" font-size="11.2" font-weight="500" fill="#334155">{line}</text>'
        )
    return "\n".join(parts)


def arrow(x1, y1, x2, y2, label="", marker="arrow", color="#1e40af", dash="", ly_offset=-6):
    dash_attr = f'stroke-dasharray="{dash}"' if dash else ""
    parts = [
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.8" {dash_attr} marker-end="url(#{marker})" />'
    ]
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2 + ly_offset
        parts.append(
            f'<rect x="{mx - len(label)*3.3 - 4}" y="{my - 11}" width="{len(label)*6.6 + 8}" height="15" rx="3" fill="#ffffff" fill-opacity="0.95" />'
        )
        parts.append(
            f'<text x="{mx}" y="{my}" text-anchor="middle" font-size="10.8" font-weight="700" fill="{color}">{label}</text>'
        )
    return "\n".join(parts)


def ortho_arrow(points, label="", lx=None, ly=None, marker="arrow", color="#1e40af", dash=""):
    pts = " ".join(f"{x},{y}" for x, y in points)
    dash_attr = f'stroke-dasharray="{dash}"' if dash else ""
    parts = [
        f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="1.9" {dash_attr} marker-end="url(#{marker})" />'
    ]
    if label:
        mx = lx if lx is not None else points[1][0]
        my = ly if ly is not None else points[1][1] - 6
        parts.append(
            f'<rect x="{mx - len(label)*3.3 - 5}" y="{my - 11}" width="{len(label)*6.6 + 10}" height="15" rx="3" fill="#ffffff" fill-opacity="0.96" />'
        )
        parts.append(
            f'<text x="{mx}" y="{my}" text-anchor="middle" font-size="10.8" font-weight="700" fill="{color}">{label}</text>'
        )
    return "\n".join(parts)


def build_all():
    # 1. System Architecture Diagram (Actual Verified Codebase)
    s_arch = []
    # Tier backgrounds
    s_arch.append('<rect x="10" y="10" width="230" height="500" rx="10" fill="#f8fafc" stroke="#94a3b8" stroke-dasharray="5,4" />')
    s_arch.append('<text x="125" y="32" text-anchor="middle" font-size="12.5" font-weight="800" fill="#334155">1. PRESENTATION TIER</text>')
    s_arch.append('<rect x="260" y="10" width="330" height="500" rx="10" fill="#f0f9ff" stroke="#38bdf8" stroke-dasharray="5,4" />')
    s_arch.append('<text x="425" y="32" text-anchor="middle" font-size="12.5" font-weight="800" fill="#0369a1">2. WEB API & WORKER TIER (PHẠM VI ĐỒ ÁN WEB)</text>')
    s_arch.append('<rect x="610" y="10" width="270" height="500" rx="10" fill="#f0fdf4" stroke="#4ade80" stroke-dasharray="5,4" />')
    s_arch.append('<text x="745" y="32" text-anchor="middle" font-size="12.5" font-weight="800" fill="#15803d">3. DATA & CACHE TIER</text>')
    s_arch.append('<rect x="900" y="10" width="280" height="500" rx="10" fill="#fffbeb" stroke="#f59e0b" stroke-width="2" stroke-dasharray="6,4" />')
    s_arch.append('<text x="1040" y="32" text-anchor="middle" font-size="12.5" font-weight="800" fill="#b45309">4. AI VISION & HERMES BOUNDARY</text>')

    # Boxes
    s_arch.append(box(25, 55, 200, 120, "React 19.3 + Vite 8.1", ["MUI 9.4 + Emotion + i18n", "10 Workspaces & Public Portal", "Cornerstone3D DICOM Viewer", "Port 5173 (Nginx/Dev)"], "#ffffff", "#2563eb"))
    s_arch.append(box(25, 210, 200, 100, "Tác nhân kiểm thử QA", ["Selenium WebDriver 4.52", "Artillery 2.0.34 Load Tool", "Pytest 40 Integration Tests"], "#ffffff", "#475569"))
    s_arch.append(box(25, 345, 200, 130, "10 Vai trò người dùng", ["PATIENT (Portal cá nhân)", "8 Vai trò lâm sàng / vận hành", "ADMIN (RBAC & Catalog)", "STAFF (Tiếp đón + PACS)"], "#eff6ff", "#1d4ed8"))

    s_arch.append(box(280, 55, 290, 155, "FastAPI 0.141.1 (Python 3.13)", ["REST API /api/v1/* + OpenAPI", "JWT HS256 (leeway 5s) + RBAC", "10 Roles / 35 Permissions", "Phone Identity Lookup (+84/0)", "Port 8000 (SQLAlchemy Async)"], "#ffffff", "#0284c7"))
    s_arch.append(box(280, 240, 290, 110, "Web Domain Modules", ["Hospital (Encounter 22 states)", "Studies / DICOM Ingest / Review", "Patient Portal (Anti-IDOR 404)", "Billing / Pharmacy / Inpatient"], "#ffffff", "#0284c7"))
    s_arch.append(box(280, 380, 290, 110, "Celery Worker & Hermes Adapter", ["medvision-worker-1 (Async Tasks)", "HermesAdapter Protocol Boundary", "Timeout / Graceful Degradation", "Read-only — Không tự duyệt bệnh án"], "#fefce8", "#ca8a04"))

    s_arch.append(box(625, 55, 240, 135, "PostgreSQL 18.6 + pgvector", ["65 Bảng thực tế (models.py)", "Clinical + Study + Billing + Audit", "Vector Embeddings (pgvector 0.8.6)", "Immutable AuditLogs"], "#ffffff", "#16a34a"))
    s_arch.append(box(625, 220, 240, 115, "Redis 8.2.9", ["Rate Limit Login (10 req / 15m)", "Celery Message Broker / State", "OTP / Cache Layer"], "#ffffff", "#16a34a"))
    s_arch.append(box(625, 365, 240, 125, "DICOM & Clinical Storage", ["File DICOM (.dcm) Uploaded", "Lab Attachments & Reports", "Preprocessed Previews"], "#ffffff", "#16a34a"))

    s_arch.append(box(920, 65, 240, 165, "AI Vision Service", ["Container: medvision-ai-service-1", "Phân tích ảnh DICOM X-quang", "Xuất AIResult + Heatmaps/Boxes", "Độc lập hoàn toàn DoctorReview"], "#fef3c7", "#d97706"))
    s_arch.append(box(920, 270, 240, 215, "Hermes CDS Service (Ngoài Web)", ["Hiện tại: DevelopmentHermesAdapter", "Chế độ: MOCK (clinic_use=false)", "Đóng băng: Không sửa hermes/*", "Web chỉ nhận suggestion JSON", "Tách biệt AI Result vs BS ký"], "#ffedd5", "#ea580c", dash="5,3"))

    # Arrows
    s_arch.append(arrow(225, 115, 280, 115, "HTTPS/JSON"))
    s_arch.append(arrow(225, 255, 280, 160, "E2E / Load", "arrow-gray", "#64748b"))
    s_arch.append(arrow(425, 210, 425, 240, "DI/Router"))
    s_arch.append(arrow(425, 350, 425, 380, "Enqueue"))
    s_arch.append(arrow(570, 120, 625, 120, "SQLAlchemy"))
    s_arch.append(arrow(570, 275, 625, 275, "RateLimit/Q"))
    s_arch.append(arrow(570, 315, 625, 425, "DCM I/O", "arrow-green", "#0f766e"))
    # Clean orthogonal routing under Data Tier so lines never intersect Redis/Storage text
    s_arch.append(ortho_arrow([(425, 490), (425, 514), (890, 514), (890, 150), (920, 150)], "Async AI Job", lx=745, ly=508, marker="arrow-amber", color="#b45309"))
    s_arch.append(ortho_arrow([(570, 445), (595, 445), (595, 526), (898, 526), (898, 375), (920, 375)], "CDS Adapter (Mock JSON)", lx=745, ly=538, marker="arrow-amber", color="#b45309", dash="5,3"))

    render_svg_to_png(
        "02-system-architecture.png", 1200, 550,
        "KIẾN TRÚC TỔNG THỂ HỆ THỐNG MEDVISION AI PLATFORM (4 TẦNG & RANH GIỚI AI/HERMES)",
        "Đối chiếu source code: React 19.3 / FastAPI 0.141 / PostgreSQL 18.6 (65 bảng) / Redis 8.2 / Celery",
        "\n".join(s_arch),
    )

    # 2. RBAC & 10 Roles Diagram (exact ROLE_GRANTS counts from modules/auth/seed.py)
    s_rbac = []
    roles = [
        ("ADMIN", "24 quyền", "Quản trị User, Catalog, Audit Log, Backup Quyền"),
        ("DOCTOR", "16 quyền", "Khám, Chỉ định, Đơn thuốc, Review AI, Sign/Release"),
        ("RECEPTIONIST", "6 quyền", "Tiếp đón 7 bước, Tra cứu BN, Hàng đợi"),
        ("STAFF (Shared)", "13 quyền", "Dùng chung Tiếp đón + PACS Study cũ"),
        ("LAB_STAFF", "6 quyền", "Hàng đợi XN, Nhập KQ 2 bước, Đính kèm PDF/ảnh"),
        ("IMAGING_STAFF", "11 quyền", "Study, Upload DICOM, Kích hoạt AI Job"),
        ("CASHIER", "5 quyền", "Lập hóa đơn, Thu tiền mặt / VietQR"),
        ("PHARMACIST", "3 quyền", "Hàng đợi đơn thuốc, Xuất kho dược"),
        ("INPATIENT_STAFF", "6 quyền", "Nhận nội trú, Cấp/Đổi giường, Xuất viện"),
        ("PATIENT", "4 quyền", "Portal cá nhân + Anti-IDOR 404 (read-own)"),
    ]
    s_rbac.append(box(420, 20, 360, 75, "FastAPI RBAC Guard & Identity Engine", ["JWT Bearer (HS256, leeway 5s) + Brute-force 10 req/15p", "require_permission(...) trên 35 quyền độc nhất"], "#eff6ff", "#1d4ed8"))
    for i, (rname, pcount, desc) in enumerate(roles):
        col = i % 2
        row = i // 2
        rx = 40 if col == 0 else 640
        ry = 130 + row * 82
        fill = "#f0fdf4" if rname == "PATIENT" else ("#fef3c7" if "STAFF (" in rname else ("#fef2f2" if rname == "ADMIN" else "#ffffff"))
        stroke = "#16a34a" if rname == "PATIENT" else ("#d97706" if "STAFF (" in rname else ("#dc2626" if rname == "ADMIN" else "#2563eb"))
        s_rbac.append(box(rx, ry, 520, 66, f"{rname}  —  [{pcount}]", [desc], fill, stroke))
        target_x = rx + 520 if col == 0 else rx
        s_rbac.append(arrow(600, 95, target_x, ry + 33, "", "arrow-gray", "#64748b"))

    render_svg_to_png(
        "06-rbac-architecture.png", 1200, 560,
        "PHÂN QUYỀN RBAC — 10 VAI TRÒ & 35 QUYỀN HẠN",
        "Trích xuất chính xác từ backend/app/modules/auth/seed.py",
        "\n".join(s_rbac),
    )

    # 3. Use Case Overview Diagram (10 Actors + 20 Official UCs)
    s_uc = []
    s_uc.append('<rect x="215" y="15" width="770" height="585" rx="14" fill="#f8fafc" stroke="#1e40af" stroke-width="2" />')
    s_uc.append('<text x="600" y="42" text-anchor="middle" font-size="14" font-weight="800" fill="#0f3d66">HỆ THỐNG MEDVISION AI PLATFORM (20 USE CASE CHÍNH THỨC: UC-01 → UC-20)</text>')

    clusters = [
        (235, 65, 355, 110, "Tiếp đón & Khởi tạo khám", ["UC-01: Đăng ký khám & Cấp số thứ tự", "UC-02: Khởi tạo lượt khám (Encounter)"], "#eff6ff", "#2563eb"),
        (615, 65, 355, 155, "Khám Lâm sàng, Review & Kê đơn", ["UC-03: Khám lâm sàng & Ghi nhận Sinh hiệu (BMI)", "UC-04: Chỉ định Cận lâm sàng Xét nghiệm", "UC-08: Doctor Review, Thẩm định AI & Ký duyệt", "UC-09: Kê đơn thuốc điện tử ngoại trú"], "#eff6ff", "#2563eb"),
        (235, 190, 355, 125, "Cận lâm sàng (LAB & DICOM/AI)", ["UC-05: Tiếp nhận mẫu & Trả KQ Xét nghiệm (2 bước)", "UC-06: Chỉ định & Thu nhận Ảnh X-quang DICOM", "UC-07: Kích hoạt AI & Grad-CAM (AIResult riêng BS)"], "#f0fdf4", "#15803d"),
        (615, 235, 355, 155, "Viện phí, Dược & Điều trị Nội trú", ["UC-10: Lập hóa đơn & Quyết toán viện phí", "UC-11: Kiểm tra hóa đơn & Cấp phát thuốc", "UC-12: Chỉ định Nhập viện · UC-13: Bố trí Buồng/Giường", "UC-14: Theo dõi hàng ngày · UC-15: Chuyển · UC-16: Ra viện"], "#f0fdf4", "#15803d"),
        (235, 335, 355, 115, "Cổng Bệnh Nhân (Patient Portal)", ["UC-17: Tra cứu STT, Lịch sử, Đơn thuốc & Ảnh", "(Mở rộng: Đăng nhập SĐT + Anti-IDOR 404)"], "#fefce8", "#ca8a04"),
        (615, 410, 355, 115, "Quản trị Hệ thống & Audit", ["UC-18: Quản lý Người dùng & Phân quyền RBAC", "UC-19: Giám sát AI Jobs & Audit Log bất biến", "UC-20: Cấu hình Danh mục BV & Nội dung Cổng TT"], "#fef2f2", "#dc2626"),
    ]
    for cx, cy, cw, ch, ctitle, clines, cfill, cstroke in clusters:
        s_uc.append(box(cx, cy, cw, ch, ctitle, clines, cfill, cstroke))

    left_actors = [
        (12, 85, "RECEPTIONIST / STAFF", "Tiếp đón & PACS chung"),
        (12, 215, "LAB_STAFF", "Kỹ thuật viên Xét nghiệm"),
        (12, 345, "IMAGING_STAFF", "Kỹ thuật viên CĐHA"),
        (12, 475, "PATIENT", "Bệnh nhân (Cổng tra cứu)"),
    ]
    right_actors = [
        (1002, 85, "DOCTOR", "Bác sĩ khám & Duyệt AI"),
        (1002, 215, "CASHIER & DƯỢC SĨ", "Thu ngân & Cấp phát thuốc"),
        (1002, 345, "INPATIENT_STAFF", "Điều dưỡng Nội trú"),
        (1002, 475, "ADMIN & AI SERVICE", "Quản trị & AI Vision"),
    ]
    for ax, ay, atitle, adesc in left_actors:
        s_uc.append(box(ax, ay, 186, 68, atitle, [adesc], "#ffffff", "#334155"))
        s_uc.append(arrow(ax + 186, ay + 34, 235, min(430, max(120, ay + 34)), "", "arrow-gray", "#475569"))
    for ax, ay, atitle, adesc in right_actors:
        s_uc.append(box(ax, ay, 186, 68, atitle, [adesc], "#ffffff", "#334155"))
        s_uc.append(arrow(ax, ay + 34, 970, min(445, max(120, ay + 34)), "", "arrow-gray", "#475569"))

    render_svg_to_png(
        "01-use-case-diagram.png", 1200, 615,
        "SƠ ĐỒ USE CASE TỔNG QUÁT (10 ACTORS & 20 USE CASE: UC-01 → UC-20)",
        "Ánh xạ chính xác các vai trò trong hệ thống MedVision AI Web Platform",
        "\n".join(s_uc),
    )

    # 4. Activity Diagram - Outpatient & Clinical Flow
    s_act1 = []
    lanes = ["RECEPTIONIST", "DOCTOR", "CASHIER", "LAB / IMAGING", "PHARMACIST / PATIENT"]
    lw = 228
    for idx, lname in enumerate(lanes):
        lx = 20 + idx * (lw + 10)
        s_act1.append(f'<rect x="{lx}" y="15" width="{lw}" height="485" rx="8" fill="#f8fafc" stroke="#cbd5e1" />')
        s_act1.append(f'<rect x="{lx}" y="15" width="{lw}" height="32" rx="8" fill="#0f4c81" />')
        s_act1.append(f'<text x="{lx + lw/2}" y="36" text-anchor="middle" font-size="12" font-weight="800" fill="#ffffff">{lname}</text>')

    s_act1.append(box(32, 65, 204, 68, "1. Tiếp đón 7 bước", ["Tạo Patient + CCCD/SĐT", "Gán Khoa/Phòng + STT"], "#eff6ff", "#2563eb"))
    s_act1.append(box(32, 165, 204, 68, "2. Đẩy vào Hàng đợi", ["Ticket: WAITING", "Encounter: PLANNED"], "#eff6ff", "#2563eb"))
    s_act1.append(box(270, 165, 204, 68, "3. Gọi & Bắt đầu khám", ["call-next -> CALLED", "start -> IN_CONSULTATION"], "#eff6ff", "#1d4ed8"))
    s_act1.append(box(270, 265, 204, 72, "4. Sinh hiệu & Chỉ định", ["Tự tính BMI + CDS Mock", "Tạo DiagnosticOrder"], "#eff6ff", "#1d4ed8"))
    s_act1.append(box(508, 265, 204, 72, "5. Thu tiền Cận lâm sàng", ["Hóa đơn PAID (Cash/QR)", "Cho phép thực hiện CLS"], "#f0fdf4", "#15803d"))
    s_act1.append(box(746, 265, 204, 76, "6. Thực hiện LAB / CĐHA", ["LAB 2 bước + Auto-flag", "IMAGING -> AI -> BS Review"], "#f0fdf4", "#15803d"))
    s_act1.append(box(270, 398, 204, 80, "7. Kết luận & Kê đơn", ["Hoàn tất Encounter", "Kê Prescription + Release"], "#eff6ff", "#1d4ed8"))
    s_act1.append(box(508, 402, 204, 72, "8. Thanh toán đơn thuốc", ["Tạo/Thu hóa đơn thuốc", "Invoice -> PAID"], "#f0fdf4", "#15803d"))
    s_act1.append(box(984, 398, 204, 80, "9. Phát thuốc & Portal", ["PHARMACY -> DISPENSED", "PATIENT xem SĐT Portal"], "#fefce8", "#ca8a04"))

    s_act1.append(arrow(134, 133, 134, 165))
    s_act1.append(arrow(236, 199, 270, 199, "STT"))
    s_act1.append(arrow(372, 233, 372, 265))
    s_act1.append(arrow(474, 300, 508, 300, "Order"))
    s_act1.append(arrow(712, 300, 746, 300, "PAID"))
    s_act1.append(ortho_arrow([(848, 341), (848, 368), (372, 368), (372, 398)], "Kết quả CLS đã hoàn tất", lx=610, ly=362))
    s_act1.append(arrow(474, 438, 508, 438, "Đơn thuốc"))
    s_act1.append(arrow(712, 438, 984, 438, "Đã thu tiền"))

    render_svg_to_png(
        "03a-activity-outpatient.png", 1210, 515,
        "BIỂU ĐỒ HOẠT ĐỘNG (ACTIVITY DIAGRAM) — QUY TRÌNH KHÁM NGOẠI TRÚ KHÉP KÍN",
        "Theo trạng thái thực tế trong hospital/state_machine.py (Encounter & Queue Ticket & DiagnosticItem)",
        "\n".join(s_act1),
    )

    # 4b. Sequence Diagram — Reception -> Doctor Consultation -> Orders
    s_seq_rec = []
    p_rec = [
        (75, "RECEPTIONIST\n(React)"),
        (315, "FastAPI\nHospital/Queue"),
        (560, "PostgreSQL\n(Encounter/Ticket)"),
        (805, "DOCTOR\n(React Workspace)"),
        (1090, "Hermes / CDS\n(Mock Adapter)"),
    ]
    for px, pname in p_rec:
        lines = pname.split("\n")
        s_seq_rec.append(f'<rect x="{px - 68}" y="15" width="136" height="46" rx="7" fill="#0f4c81" />')
        s_seq_rec.append(f'<text x="{px}" y="35" text-anchor="middle" font-size="11.5" font-weight="800" fill="#ffffff">{lines[0]}</text>')
        if len(lines) > 1:
            s_seq_rec.append(f'<text x="{px}" y="50" text-anchor="middle" font-size="10.5" font-weight="600" fill="#bae6fd">{lines[1]}</text>')
        s_seq_rec.append(f'<line x1="{px}" y1="61" x2="{px}" y2="450" stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="5,4" />')

    msgs_rec = [
        (95, 75, 315, "1. POST /api/v1/patients (Kiểm tra CCCD/SĐT trùng)", "arrow", "#1e40af"),
        (135, 315, 560, "2. Lưu Patient + User(PATIENT) + mật khẩu tạm", "arrow-green", "#15803d"),
        (175, 75, 315, "3. POST /api/v1/encounters (Gán Khoa/Phòng)", "arrow", "#1e40af"),
        (215, 315, 560, "4. Tạo Encounter(PLANNED) + QueueTicket(WAITING)", "arrow-green", "#15803d"),
        (255, 805, 315, "5. POST /queue/rooms/{id}/call-next & /start", "arrow", "#1e40af"),
        (295, 315, 560, "6. Cập nhật Encounter -> IN_CONSULTATION", "arrow-green", "#15803d"),
        (335, 805, 315, "7. POST /encounters/{id}/vitals (Auto BMI)", "arrow", "#1e40af"),
        (375, 315, 1090, "8. POST /clinical-copilot (CDS hỗ trợ gợi ý Mock)", "arrow-amber", "#b45309"),
        (415, 805, 315, "9. POST /encounters/{id}/diagnostic-orders (LAB/IMG)", "arrow", "#1e40af"),
    ]
    for y, x1, x2, lbl, mk, col in msgs_rec:
        s_seq_rec.append(arrow(x1, y, x2, y, lbl, mk, col, ly_offset=-5))

    render_svg_to_png(
        "04a-sequence-reception-doctor.png", 1210, 470,
        "BIỂU ĐỒ TUẦN TỰ — TIẾP NHẬN BỆNH NHÂN → KHÁM LÂM SÀNG → CHỈ ĐỊNH CẬN LÂM SÀNG",
        "Theo endpoint thực tế trong modules/hospital/routes.py và care_routes.py",
        "\n".join(s_seq_rec),
    )

    # 5. Activity / Workflow Diagram - AI Vision, Hermes Boundary & Inpatient
    s_act2 = []
    lanes2 = ["IMAGING_STAFF", "CELERY & AI VISION", "HERMES (MOCK CDS)", "DOCTOR", "INPATIENT_STAFF"]
    for idx, lname in enumerate(lanes2):
        lx = 20 + idx * (lw + 10)
        fill = "#fffbeb" if idx in (1, 2) else "#f8fafc"
        hdr_bg = "#b45309" if idx in (1, 2) else "#0f4c81"
        s_act2.append(f'<rect x="{lx}" y="15" width="{lw}" height="430" rx="8" fill="{fill}" stroke="#cbd5e1" />')
        s_act2.append(f'<rect x="{lx}" y="15" width="{lw}" height="32" rx="8" fill="{hdr_bg}" />')
        s_act2.append(f'<text x="{lx + lw/2}" y="36" text-anchor="middle" font-size="11.5" font-weight="800" fill="#ffffff">{lname}</text>')

    s_act2.append(box(32, 65, 204, 65, "1. Tạo Ca ảnh DICOM", ["POST imaging-study", "Study status: ORDERED"], "#ffffff", "#2563eb"))
    s_act2.append(box(32, 165, 204, 70, "2. Tải & Ingest .dcm", ["Upload DICOM binary", "Ingest Metadata -> READY"], "#ffffff", "#2563eb"))
    s_act2.append(box(270, 165, 204, 75, "3. Chạy AI Vision", ["POST /studies/{id}/ai-runs", "Lưu AIResult (Confidence)"], "#fef3c7", "#d97706"))
    s_act2.append(box(508, 165, 204, 75, "4. Gợi ý CDS (Mock)", ["DevelopmentHermesAdapter", "clinic_use_allowed = false"], "#ffedd5", "#ea580c", dash="4,3"))
    s_act2.append(box(746, 165, 204, 85, "5. Bác sĩ đối soát", ["Xem Viewer + AIResult riêng", "Ký DoctorReview (Độc lập AI)"], "#eff6ff", "#1d4ed8"))
    s_act2.append(box(746, 290, 204, 75, "6. Chỉ định Nhập viện", ["Nếu nặng: Admission Req", "Status: REQUESTED"], "#eff6ff", "#1d4ed8"))
    s_act2.append(box(984, 290, 204, 120, "7. Cấp/Đổi giường & Xuất", ["Xếp giường (OCCUPIED)", "Chuyển giường (Trả cũ)", "Xuất viện (AVAILABLE)"], "#f0fdf4", "#15803d"))

    s_act2.append(arrow(134, 130, 134, 165))
    s_act2.append(arrow(236, 200, 270, 200, "Trigger AI", "arrow-amber", "#b45309"))
    s_act2.append(arrow(474, 200, 508, 200, "Context", "arrow-amber", "#b45309", dash="4,3"))
    s_act2.append(arrow(712, 200, 746, 200, "Tóm tắt", "arrow-amber", "#b45309"))
    s_act2.append(arrow(848, 250, 848, 290))
    s_act2.append(arrow(950, 330, 984, 330, "Admission", "arrow-green", "#15803d"))

    render_svg_to_png(
        "03b-activity-ai-inpatient.png", 1210, 465,
        "BIỂU ĐỒ HOẠT ĐỘNG — LUỒNG CĐHA DICOM, AI VISION, RANH GIỚI HERMES & NỘI TRÚ",
        "Thể hiện nguyên tắc tách biệt AIResult và DoctorReview (AGENTS.md Rule 11)",
        "\n".join(s_act2),
    )

    # 6. Sequence Diagram — Imaging, AI Vision, Hermes & Doctor Review
    s_seq = []
    participants = [
        (70, "IMAGING_STAFF\n(React)"),
        (285, "FastAPI\nBackend"),
        (500, "PostgreSQL /\nStorage"),
        (715, "Celery +\nAI Vision"),
        (930, "Hermes\nAdapter (Mock)"),
        (1125, "DOCTOR\n(Viewer)"),
    ]
    for px, pname in participants:
        lines = pname.split("\n")
        s_seq.append(f'<rect x="{px - 62}" y="15" width="124" height="46" rx="7" fill="#0f4c81" />')
        s_seq.append(f'<text x="{px}" y="35" text-anchor="middle" font-size="11.5" font-weight="800" fill="#ffffff">{lines[0]}</text>')
        if len(lines) > 1:
            s_seq.append(f'<text x="{px}" y="50" text-anchor="middle" font-size="10.5" font-weight="600" fill="#bae6fd">{lines[1]}</text>')
        s_seq.append(f'<line x1="{px}" y1="61" x2="{px}" y2="495" stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="5,4" />')

    msgs = [
        (95, 70, 285, "1. POST /studies/{id}/upload (file .dcm)", "arrow", "#1e40af"),
        (135, 285, 500, "2. Lưu file DICOM & imaging_instances", "arrow-green", "#15803d"),
        (175, 70, 285, "3. POST /studies/{id}/ingest & /ai-runs", "arrow", "#1e40af"),
        (215, 285, 715, "4. Dispatch Celery AIJob (async)", "arrow-amber", "#b45309"),
        (255, 715, 500, "5. Ghi AIInferenceRun & AIResult (Độc lập BS)", "arrow-green", "#15803d"),
        (300, 1125, 285, "6. GET /studies/{id} + GET /ai-runs (Tách biệt Review)", "arrow", "#1e40af"),
        (345, 285, 930, "7. POST /clinical-copilot (Hermes Mock Suggestion)", "arrow-amber", "#b45309"),
        (385, 930, 285, "8. JSON CDS (clinic_use_allowed=false)", "arrow-gray", "#64748b"),
        (430, 1125, 285, "9. POST /studies/{id}/reviews (DoctorReview cuối)", "arrow", "#1e40af"),
        (470, 285, 500, "10. Lưu DoctorReview + AuditLog + Release Report", "arrow-green", "#15803d"),
    ]
    for y, x1, x2, lbl, mk, col in msgs:
        s_seq.append(arrow(x1, y, x2, y, lbl, mk, col, ly_offset=-5))

    render_svg_to_png(
        "04b-sequence-imaging-ai-review.png", 1210, 515,
        "BIỂU ĐỒ TUẦN TỰ — UPLOAD DICOM, AI VISION, HERMES & DOCTOR REVIEW",
        "Đúng với endpoint thực tế trong imaging/routes.py và hospital/care_routes.py",
        "\n".join(s_seq),
    )

    # 7. Database ERD Summary (65 Tables Grouped by Bounded Context)
    s_erd = []
    erd_groups = [
        (20, 20, 275, 225, "1. Auth, RBAC & Audit (9 bảng)", ["users (id, email, phone, password_hash)", "roles (10) · permissions (35)", "role_permissions · user_roles", "refresh_tokens · user_sessions", "password_reset_tokens · audit_logs"], "#eff6ff", "#1d4ed8"),
        (315, 20, 275, 225, "2. Hospital Catalog (7 bảng)", ["floors · departments (CLINICAL/DIAG)", "rooms (room_type) · beds (status)", "service_catalog_items (unit, ref_range)", "doctor_schedules · queue_counters"], "#eff6ff", "#0284c7"),
        (610, 20, 285, 225, "3. Clinical Encounter Core (14 bảng)", ["patients (cccd, bhyt, phone, code)", "encounters (22 states, vitals, bmi)", "queue_tickets (ticket_no, status)", "diagnostic_orders & _order_items", "diagnostic_results (value, flag, notes)"], "#f0fdf4", "#15803d"),
        (915, 20, 265, 225, "4. Imaging, AI & Hermes (19 bảng)", ["imaging_studies · _series · _instances", "ai_jobs · ai_inference_runs", "ai_results (boxes/conf, riêng BS)", "doctor_reviews · medical_reports", "hermes_queries · embeddings (pgvector)"], "#fefce8", "#b45309"),
        (165, 275, 390, 175, "5. Billing & Pharmacy (9 bảng)", ["invoices (invoice_no, total, paid_status)", "invoice_items · payment_transactions (CASH/QR)", "prescriptions · prescription_items · dispense_logs"], "#f0fdf4", "#0f766e"),
        (615, 275, 390, 175, "6. Inpatient & Portal Support (7 bảng)", ["admissions (REQUESTED -> ADMITTED -> DISCHARGED)", "bed_assignments (assigned_at, released_at)", "report_releases · notifications · diagnostic_attachments"], "#fef2f2", "#dc2626"),
    ]
    for gx, gy, gw, gh, gt, gl, gf, gs in erd_groups:
        s_erd.append(box(gx, gy, gw, gh, gt, gl, gf, gs))
    s_erd.append(arrow(295, 130, 315, 130, "FK"))
    s_erd.append(arrow(590, 130, 610, 130, "FK"))
    s_erd.append(arrow(895, 130, 915, 130, "1..N"))
    s_erd.append(arrow(700, 245, 420, 275, "encounter_id"))
    s_erd.append(arrow(780, 245, 780, 275, "encounter_id / study_id"))

    render_svg_to_png(
        "05-database-erd.png", 1200, 470,
        "MÔ HÌNH DỮ LIỆU TỔNG QUÁT POSTGRESQL 18.6 (65 BẢNG ĐÃ XÁC MINH QUA METADATA)",
        "Cập nhật thay cho số liệu cũ 35 bảng trước đây — Đã kiểm chứng Base.metadata.tables",
        "\n".join(s_erd),
    )
    print("Generated all 6 PTTK/Architecture PNG diagrams cleanly.")


if __name__ == "__main__":
    build_all()
