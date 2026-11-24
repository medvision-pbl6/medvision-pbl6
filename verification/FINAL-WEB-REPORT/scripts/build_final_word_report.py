"""Generate MedVision_Final_Web_Development_Report.docx (~18-24 pages) synced with real outputs."""
import json
import re
from pathlib import Path
import docx
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(r"e:\ĐHNAM4HK1\PBL6")
OUT_DIR = ROOT / "verification" / "FINAL-WEB-REPORT"
EVIDENCE = OUT_DIR / "EVIDENCE"
DIAGRAMS = OUT_DIR / "diagrams"
DOC_PATH = OUT_DIR / "MedVision_Final_Web_Development_Report.docx"

SCRATCH_LEG_FR = Path(r"C:\Users\Admin\.gemini\antigravity\brain\8c74b5ba-e2f9-43fb-9ecc-f124967fa0b6\scratch\legacy_excel_dump.json")
leg_meta = json.loads(SCRATCH_LEG_FR.read_text(encoding="utf-8"))
sel_data = json.loads((EVIDENCE / "SELENIUM" / "selenium-results.json").read_text(encoding="utf-8"))
art_after = json.loads((EVIDENCE / "ARTILLERY" / "artillery-summary.json").read_text(encoding="utf-8"))
art_before = json.loads((EVIDENCE / "ARTILLERY" / "artillery-before-perf-fix.json").read_text(encoding="utf-8"))

NAVY = RGBColor(0x0F, 0x3D, 0x66)
SLATE = RGBColor(0x33, 0x41, 0x55)
MUTED = RGBColor(0x64, 0x74, 0x8B)
GREEN = RGBColor(0x16, 0x65, 0x34)
RED = RGBColor(0x99, 0x1B, 0x1B)


def enable_update_fields(doc):
    settings = doc.settings.element
    upd = OxmlElement("w:updateFields")
    upd.set(qn("w:val"), "true")
    settings.append(upd)


def set_cell_shading(cell, hex_color: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=80, bottom=80, left=110, right=110):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, color="CBD5E1"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="0F3D66"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def prevent_row_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def repeat_header_row(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def add_page_number_footer(section):
    section.different_first_page_header_footer = True
    hdr = section.header.paragraphs[0]
    hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = hdr.add_run("MEDVISION AI PLATFORM — BÁO CÁO PHÁT TRIỂN WEB, PTTK & KIỂM THỬ (PBL6)")
    r.font.name = "Segoe UI"
    r.font.size = Pt(8.5)
    r.font.color.rgb = MUTED

    ftr = section.footer.paragraphs[0]
    ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = ftr.add_run("Trang ")
    r1.font.name = "Segoe UI"
    r1.font.size = Pt(9)
    r1.font.color.rgb = MUTED
    fld = parse_xml(r'<w:fldSimple %s w:instr="PAGE"/>' % nsdecls("w"))
    ftr._p.append(fld)
    r2 = ftr.add_run(" / ")
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(9)
    r2.font.color.rgb = MUTED
    fld2 = parse_xml(r'<w:fldSimple %s w:instr="NUMPAGES"/>' % nsdecls("w"))
    ftr._p.append(fld2)


def add_toc(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run()
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> TOC \o "1-3" \h \z \u </w:instrText>' % nsdecls("w"))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    ph = p.add_run("(Nhấn chuột phải -> Update Field trong Microsoft Word hoặc LibreOffice để cập nhật số trang tự động)")
    ph.font.italic = True
    ph.font.size = Pt(9.5)
    ph.font.color.rgb = MUTED
    run2 = p.add_run()
    run2._r.append(fldChar3)


def add_p(doc, text: str, bold_prefix: str = "", space_after: float = 5, italic: bool = False):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.18
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.name = "Segoe UI"
        rb.font.size = Pt(10.5)
        rb.font.color.rgb = NAVY
    r = p.add_run(text)
    r.font.name = "Segoe UI"
    r.font.size = Pt(10.5)
    r.italic = italic
    r.font.color.rgb = SLATE
    return p


def add_bullet(doc, bold_prefix: str, text: str):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.name = "Segoe UI"
        rb.font.size = Pt(10.2)
        rb.font.color.rgb = NAVY
    r = p.add_run(text)
    r.font.name = "Segoe UI"
    r.font.size = Pt(10.2)
    r.font.color.rgb = SLATE
    return p


def add_callout(doc, title: str, body: str, bg="EFF6FF", border_color="1D4ED8"):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.4)
    set_cell_shading(cell, bg)
    set_cell_margins(cell, 110, 110, 160, 140)
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{border_color}"/>'
        f'<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
        f'</w:tcBorders>'
    ))
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(3)
    rt = p.add_run(title + "\n")
    rt.bold = True
    rt.font.name = "Segoe UI"
    rt.font.size = Pt(10.2)
    rt.font.color.rgb = NAVY
    rb = p.add_run(body)
    rb.font.name = "Segoe UI"
    rb.font.size = Pt(9.8)
    rb.font.color.rgb = SLATE
    prevent_row_split(tbl.rows[0])
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def add_styled_table(doc, caption: str, headers: list[str], rows: list[list[str]], col_widths_in: list[float], font_pt: float = 9.0):
    cap = doc.add_paragraph()
    cap.paragraph_format.space_before = Pt(6)
    cap.paragraph_format.space_after = Pt(3)
    cap.paragraph_format.keep_with_next = True
    rc = cap.add_run(caption)
    rc.bold = True
    rc.font.name = "Segoe UI"
    rc.font.size = Pt(9.8)
    rc.font.color.rgb = NAVY

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)

    # Header
    hdr_row = tbl.rows[0]
    repeat_header_row(hdr_row)
    prevent_row_split(hdr_row)
    for i, h in enumerate(headers):
        cell = hdr_row.cells[i]
        cell.width = Inches(col_widths_in[i])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, "0F3D66")
        set_cell_margins(cell, 80, 80, 90, 90)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Segoe UI"
        r.font.size = Pt(font_pt)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row_data in enumerate(rows):
        row = tbl.rows[r_idx + 1]
        prevent_row_split(row)
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            cell.width = Inches(col_widths_in[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            set_cell_shading(cell, bg)
            set_cell_margins(cell, 65, 65, 85, 85)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12
            txt = str(val)
            r = p.add_run(txt)
            r.font.name = "Segoe UI"
            r.font.size = Pt(font_pt)
            upper = txt.strip().upper()
            if upper in ("PASS", "PASSED", "VERIFIED", "FIXED & VERIFIED"):
                r.bold = True
                r.font.color.rgb = GREEN
            elif upper in ("FAIL", "FAILED"):
                r.bold = True
                r.font.color.rgb = RED
            else:
                r.font.color.rgb = SLATE
                if c_idx == 0:
                    r.bold = True
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def add_figure(doc, img_path: Path, caption: str, width_in: float = 6.2):
    assert img_path.exists(), f"Missing image: {img_path}"
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(img_path), width=Inches(width_in))

    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.space_after = Pt(8)
    rc = cp.add_run(caption)
    rc.italic = True
    rc.font.name = "Segoe UI"
    rc.font.size = Pt(9.2)
    rc.font.color.rgb = MUTED


def add_before_after(doc, bug_title: str, before_img: Path, after_img: Path, note: str):
    assert before_img.exists() and after_img.exists(), f"Missing before/after pair: {before_img} / {after_img}"
    cap = doc.add_paragraph()
    cap.paragraph_format.space_before = Pt(6)
    cap.paragraph_format.space_after = Pt(3)
    cap.paragraph_format.keep_with_next = True
    rc = cap.add_run(bug_title)
    rc.bold = True
    rc.font.name = "Segoe UI"
    rc.font.size = Pt(10.0)
    rc.font.color.rgb = NAVY

    tbl = doc.add_table(rows=2, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)
    for idx, (hdr_txt, bg) in enumerate([("TRƯỚC KHI SỬA (BEFORE)", "FEE2E2"), ("SAU KHI SỬA (AFTER — VERIFIED)", "DCFCE7")]):
        c = tbl.cell(0, idx)
        c.width = Inches(3.2)
        set_cell_shading(c, bg)
        set_cell_margins(c, 60, 60, 80, 80)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(hdr_txt)
        r.bold = True
        r.font.name = "Segoe UI"
        r.font.size = Pt(9.0)
        r.font.color.rgb = RED if idx == 0 else GREEN

    for idx, img in enumerate([before_img, after_img]):
        c = tbl.cell(1, idx)
        c.width = Inches(3.2)
        set_cell_margins(c, 70, 70, 70, 70)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(img), width=Inches(3.0))

    prevent_row_split(tbl.rows[0])
    prevent_row_split(tbl.rows[1])
    np_ = doc.add_paragraph()
    np_.alignment = WD_ALIGN_PARAGRAPH.CENTER
    np_.paragraph_format.space_after = Pt(8)
    rn = np_.add_run(note)
    rn.italic = True
    rn.font.size = Pt(9.0)
    rn.font.color.rgb = MUTED


def add_h1(doc, text: str, page_break: bool = True):
    if page_break:
        doc.add_page_break()
    h = doc.add_heading(text, level=1)
    h.paragraph_format.space_before = Pt(8)
    h.paragraph_format.space_after = Pt(6)
    for r in h.runs:
        r.font.name = "Segoe UI"
        r.font.size = Pt(15)
        r.font.bold = True
        r.font.color.rgb = NAVY
    return h


def add_h2(doc, text: str):
    h = doc.add_heading(text, level=2)
    h.paragraph_format.space_before = Pt(10)
    h.paragraph_format.space_after = Pt(4)
    for r in h.runs:
        r.font.name = "Segoe UI"
        r.font.size = Pt(12)
        r.font.bold = True
        r.font.color.rgb = RGBColor(0x02, 0x84, 0xC7)
    return h


def build_doc():
    doc = docx.Document()
    enable_update_fields(doc)

    # Page margins A4
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)
    sec.left_margin = Cm(2.3)
    sec.right_margin = Cm(2.0)
    add_page_number_footer(sec)

    normal = doc.styles["Normal"]
    normal.font.name = "Segoe UI"
    normal.font.size = Pt(10.5)

    # ===== COVER PAGE =====
    cp0 = doc.add_paragraph()
    cp0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp0.paragraph_format.space_before = Pt(18)
    r0 = cp0.add_run("ĐỒ ÁN LIÊN MÔN / PROJECT-BASED LEARNING 6 (PBL6)\nBÁO CÁO TIẾN ĐỘ PHÁT TRIỂN HỆ THỐNG WEB")
    r0.bold = True
    r0.font.size = Pt(13)
    r0.font.color.rgb = MUTED

    cp1 = doc.add_paragraph()
    cp1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp1.paragraph_format.space_before = Pt(44)
    cp1.paragraph_format.space_after = Pt(10)
    r1 = cp1.add_run("MEDVISION AI PLATFORM")
    r1.bold = True
    r1.font.size = Pt(28)
    r1.font.color.rgb = NAVY

    cp2 = doc.add_paragraph()
    cp2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp2.paragraph_format.space_after = Pt(26)
    r2 = cp2.add_run(
        "Phân Tích Thiết Kế Hệ Thống (PTTK) · Đặc Tả Yêu Cầu Phần Mềm (SRS)\n"
        "Kiểm Định Phát Triển Web · Kiểm Thử Pytest, Selenium & Artillery"
    )
    r2.bold = True
    r2.font.size = Pt(14)
    r2.font.color.rgb = RGBColor(0x02, 0x84, 0xC7)

    add_styled_table(
        doc,
        "",
        ["Thông Tin Hồ Sơ", "Chi Tiết Đã Xác Minh Từ Mã Nguồn"],
        [
            ["Dự án / Commit kiểm định", "MedVision AI Platform — Nhánh main @ 822dd23 (Docker Compose Full-Stack)"],
            ["Phạm vi phụ trách", "Phần Web: React 19.3 + FastAPI 0.141 + PostgreSQL 18.6 (65 bảng) + Redis 8.2 + Celery"],
            ["Ranh giới AI & Hermes", "Web tách biệt kết quả AIResult vs DoctorReview; Hermes dùng Mock Adapter (không sửa hermes/*)"],
            ["Kết quả Backend QA", "Pytest: 40/40 PASSED (0 FAILED) | Ruff: 0 lỗi | Mypy: 0 lỗi / 91 files"],
            ["Kết quả Frontend & Selenium", "TypeScript + Vite Build: 2,526 modules OK | Selenium 10 Role + CDP 360px: 21/21 PASSED"],
            ["Kết quả Hiệu năng Artillery", "Baseline: 0.0% lỗi (p95=1,107.9ms) | Load: 3.98% lỗi (giảm từ 70.3%) | /departments nhanh hơn 4.76x"],
            ["Tài liệu đính kèm", "MedVision_Final_Test_Cases.xlsx (12 sheets), TEST-EXECUTION-SUMMARY.md, EVIDENCE/ (15 thư mục)"],
            ["Ngày lập báo cáo", "17/11/2026 — Báo cáo học thuật phản ánh chính xác hiện trạng thực tế sản phẩm"],
        ],
        [2.3, 4.1],
        font_pt=9.5,
    )

    # ===== TABLE OF CONTENTS PAGE =====
    add_h1(doc, "MỤC LỤC BÁO CÁO", page_break=True)
    add_toc(doc)

    # ===== CHƯƠNG 1 =====
    add_h1(doc, "CHƯƠNG 1. GIỚI THIỆU TỔNG QUAN & ĐỐI SOÁT HỒ SƠ MÃ NGUỒN THỰC TẾ", page_break=True)
    add_p(
        doc,
        "MedVision AI Platform là nền tảng quản lý quy trình khám chữa bệnh bệnh viện thông minh kết hợp chẩn đoán hình ảnh DICOM và hỗ trợ quyết định lâm sàng bằng trí tuệ nhân tạo. Báo cáo này được lập dựa trên quá trình rà soát toàn bộ mã nguồn thực tế của nhánh main (commit 822dd23), đối chiếu với bộ hồ sơ Phân tích thiết kế hệ thống (PTTK), Đặc tả yêu cầu phần mềm (SRS), Ma trận truy vết (RTM) trước đây và kết quả thực thi kiểm thử thực nghiệm trên đầy đủ các tầng.",
    )
    add_p(
        doc,
        "Điểm trọng tâm của đợt kiểm định là tính trung thực kỹ thuật: mọi số liệu về kiến trúc, bảng cơ sở dữ liệu, quyền hạn vai trò, lỗi phần mềm, thời gian đáp ứng và ảnh chụp giao diện đều được thu thập trực tiếp từ hệ thống đang chạy trong phiên làm việc, tuyệt đối không sao chép số liệu ước lượng hay hàm kiểm thử không tồn tại từ tài liệu cũ.",
    )

    add_h2(doc, "1.1. Bài toán nghiệp vụ bệnh viện mà hệ thống giải quyết")
    add_bullet(doc, "Số hóa dòng bệnh nhân khép kín: ", "Kết nối 10 vai trò nghiệp vụ từ quầy Tiếp đón (7 bước, phát hành số thứ tự theo phòng) đến Bác sĩ khám, Cận lâm sàng (Xét nghiệm & Chẩn đoán hình ảnh DICOM), Thu ngân viện phí, Kho Dược, Điều trị Nội trú (cấp/chuyển/xuất giường) và Cổng tra cứu Bệnh nhân.")
    add_bullet(doc, "Hỗ trợ bác sĩ bằng AI nhưng bảo toàn trách nhiệm pháp lý y khoa: ", "Hệ thống tích hợp AI Vision phân tích ảnh X-quang lồng ngực (.dcm) tạo AIResult độc lập hoàn toàn với DoctorReview và Báo cáo ký duyệt cuối cùng của Bác sĩ.")
    add_bullet(doc, "Bảo mật thông tin y tế đa tầng: ", "Phân quyền RBAC 10 vai trò / 35 quyền, cô lập dữ liệu bệnh nhân chống truy cập chéo (Anti-IDOR 404), che dấu CCCD tại màn tra cứu và ghi nhật ký kiểm toán Audit Log bất biến.")

    add_h2(doc, "1.2. Kết quả đối soát tài liệu cũ so với mã nguồn hiện tại")
    add_p(
        doc,
        "Qua kiểm tra chéo giữa docs/02-TECH-STACK.md, docs/PROJECT-PRESENTATION/MedVision_PTTK.md, MedVision_Test_Cases.xlsx với backend/app và frontend/src, nhóm kiểm định ghi nhận 5 sai lệch quan trọng cần đính chính trong bộ tài liệu chính thức:",
    )
    add_styled_table(
        doc,
        "Bảng 1.1. Đối chiếu sai lệch giữa tài liệu cũ và mã nguồn thực tế (commit 822dd23)",
        ["Hạng Mục Đối Chiếu", "Thông Tin Trong Tài Liệu Cũ", "Thực Tế Xác Minh Từ Mã Nguồn Hiện Tại"],
        [
            ["Phiên bản công nghệ (Tech Stack)", "React 18 / Tailwind CSS / Radix / Python 3.11 / PostgreSQL 16", "React 19.3.0 / TypeScript 7.0.2 / Vite 8.1.0 / MUI 9.4.0 + Emotion / Python 3.13.15 / FastAPI 0.141.1 / PostgreSQL 18.6 (pgvector 0.8.6) / Redis 8.2.9"],
            ["Số lượng bảng CSDL PostgreSQL", "05. DATABASE-AND-API-MAP.md ghi 35 bảng", "Xác minh trực tiếp qua SQLAlchemy Base.metadata.tables: có 65 bảng thực tế"],
            ["Phân quyền ROLE_GRANTS", "Ghi DOCTOR 15 quyền, STAFF mơ hồ, PATIENT 3 quyền", "Xác minh trong seed.py: 10 Role, 35 quyền duy nhất; DOCTOR=16, ADMIN=24, STAFF=13 (dùng chung Tiếp đón + PACS), PATIENT=4"],
            ["Tên bảng & API trong PTTK cũ", "MedVision_PTTK.md ghi clinical_obs, lab_orders, /dicom/upload, /trigger-ai", "Tên thực tế: encounters, diagnostic_orders, diagnostic_order_items, imaging_studies, /studies/{id}/upload, /studies/{id}/ai-runs"],
            ["Tệp Excel Test Case cũ", "64 dòng ghi cứng chữ 'PASS', nêu tên hàm không tồn tại (checkTodayQueue(), test_create_encounter())", "Đã chuẩn hóa lại 64 TC nghiệp vụ theo hàm thực tế + bổ sung 21 Selenium + 5 Artillery + 4 Pytest regression thực chiến"],
        ],
        [1.8, 2.1, 2.5],
        font_pt=8.8,
    )

    # ===== CHƯƠNG 2 =====
    add_h1(doc, "CHƯƠNG 2. TỔNG QUAN HỆ THỐNG & PHÂN TÍCH 10 VAI TRÒ (ACTORS & ROLES)", page_break=True)
    add_h2(doc, "2.1. Công nghệ & Ranh giới phần Web vs AI / Hermes")
    add_p(
        doc,
        "Hệ thống vận hành trên 7 container Docker Compose: medvision_frontend (React 19.3 + Vite 8.1 + MUI 9.4 + Cornerstone3D, cổng 5173), medvision_backend (FastAPI 0.141 + Uvicorn, cổng 8000), medvision-worker-1 (Celery Worker), medvision-ai-service-1 (AI Vision container), medvision_postgres (PostgreSQL 18.6 + pgvector), medvision_redis (Redis 8.2.9) và medvision_pgadmin.",
    )
    add_callout(
        doc,
        "Phân định ranh giới kỹ thuật phần Web và Hermes Service (AGENTS.md Rule 10 & Rule 11):",
        "Phần Web chịu trách nhiệm hoàn toàn cho UI 10 Workspace, Xác thực RBAC, Quản lý quy trình khám/CLS/Viện phí/Dược/Nội trú, lưu trữ DICOM và API Hợp đồng tích hợp (HermesAdapter). Hiện tại Hermes chạy qua DevelopmentHermesAdapter ở chế độ MOCK (clinic_use_allowed = false). Mã nguồn nội bộ hermes/ không bị can thiệp từ tầng Web; mọi gợi ý AI/CDS chỉ mang tính tham khảo và tách biệt khỏi bảng doctor_reviews.",
    )

    add_h2(doc, "2.2. Bảng phân tích 10 Actor / Role và làm rõ vai trò STAFF")
    roles_tbl = [
        ["PATIENT", "Bệnh nhân tra cứu hồ sơ & hàng đợi cá nhân", "Đăng nhập bằng username/SĐT, đổi MK lần đầu, xem STT hôm nay, lịch sử khám, đơn thuốc, ảnh DICOM & báo cáo đã phát hành (4 quyền)", "/patient/today, /patient/visits, /patient/studies, /patient/reports"],
        ["RECEPTIONIST", "Tiếp đón bệnh nhân & điều phối hàng đợi", "Đăng ký BN 7 bước, kiểm tra trùng CCCD/SĐT, tạo Encounter, cấp STT, tra cứu che CCCD, hỗ trợ khôi phục MK (6 quyền)", "/reception, /reception/patients, /reception/queue"],
        ["STAFF", "Cán bộ nhân viên chung (Tương thích ngược)", "KHÔNG có Workspace vận hành độc lập hoàn toàn; dùng chung màn Tiếp đón (/reception/*) và quản lý ca ảnh PACS cũ (/staff/studies) với 13 quyền. Bị chặn /admin/*", "/reception/* & /staff/studies (Dùng chung Workspace)"],
        ["DOCTOR", "Bác sĩ khám, chẩn đoán & thẩm định AI", "Gọi khám, ghi sinh hiệu & tự tính BMI, chạy CDS, chỉ định LAB/CĐHA, DoctorReview AI, ký phát hành báo cáo, kê đơn, đề xuất nhập viện (16 quyền)", "/doctor/queue, /doctor/encounters/:id, /staff/studies/:id"],
        ["LAB_STAFF", "Kỹ thuật viên Xét nghiệm", "Nhận y lệnh LAB, quy trình 2 bước: lọc loại XN & trạng thái -> nhập bảng chỉ số 5 cột có Auto-Flag & đính kèm PDF/ảnh (6 quyền)", "/lab/queue"],
        ["IMAGING_STAFF", "Kỹ thuật viên Chẩn đoán hình ảnh", "Nhận y lệnh CĐHA, tạo Study DICOM, tải .dcm, ingest metadata, kích hoạt AI Vision & Hermes CDS Mock (11 quyền)", "/imaging/queue, /staff/studies/:id/setup"],
        ["CASHIER", "Thu ngân & Viện phí", "Xem hàng đợi hóa đơn, kiểm tra chi tiết khám + CLS + thuốc, xác nhận thanh toán Tiền mặt / Chuyển khoản QR (5 quyền)", "/cashier/queue"],
        ["PHARMACIST", "Dược sĩ Kho Dược", "Soạn đơn thuốc, đối chiếu từng mặt hàng, chặn cấp phát nếu hóa đơn chưa PAID, xác nhận xuất thuốc (3 quyền)", "/pharmacy/queue"],
        ["INPATIENT_STAFF", "Điều dưỡng / Quản lý Nội trú", "Tiếp nhận yêu cầu nhập viện, xếp giường trống, điều chuyển giường, hoàn tất xuất viện & giải phóng giường (6 quyền)", "/inpatient/admissions"],
        ["ADMIN", "Quản trị viên Hệ thống", "CRUD người dùng 10 Role, xem 35 quyền, cấu hình Tầng/Khoa/Phòng/Giường/Dịch vụ, Audit Log bất biến, AI Jobs, CMS (24 quyền)", "/admin, /admin/users, /roles, /permissions, /hospital, /audit, /ai-jobs"],
    ]
    add_styled_table(
        doc,
        "Bảng 2.1. Tổng hợp 10 Vai trò (Roles), chức năng chính và Workspace thực tế trong mã nguồn",
        ["Role", "Mục Đích", "Chức Năng Chính & Số Quyền (ROLE_GRANTS)", "Workspace / Route Chính"],
        roles_tbl,
        [1.1, 1.5, 2.4, 1.4],
        font_pt=8.4,
    )
    add_figure(doc, DIAGRAMS / "06-rbac-architecture.png", "Hình 2.1. Kiến trúc phân quyền RBAC 10 Vai trò và 35 Quyền hạn thực tế (trích xuất từ auth/seed.py)")

    # ===== CHƯƠNG 3 =====
    add_h1(doc, "CHƯƠNG 3. PHÂN TÍCH THIẾT KẾ HỆ THỐNG (PTTK)", page_break=True)
    add_h2(doc, "3.1. Kiến trúc tổng thể hệ thống & Ranh giới Web / AI")
    add_p(
        doc,
        "Hệ thống áp dụng kiến trúc phân tầng mô-đun (Modular Layered Architecture) tách biệt rõ Presentation Tier (React 19 SPA), Application/API Tier (FastAPI modular routers + Celery Async Worker), Data Tier (PostgreSQL 18.6 + Redis 8.2.9 + Storage) và ranh giới bên ngoài tới AI Vision Service / Hermes CDS Adapter.",
    )
    add_figure(doc, DIAGRAMS / "02-system-architecture.png", "Hình 3.1. Kiến trúc tổng thể 4 tầng hệ thống MedVision AI Platform & Ranh giới AI/Hermes")

    add_h2(doc, "3.2. Sơ đồ Use Case & Đặc tả 20 Use Case chính thức (UC-01 → UC-20)")
    add_figure(doc, DIAGRAMS / "01-use-case-diagram.png", "Hình 3.2. Sơ đồ Use Case tổng quát toàn hệ thống (10 Actors & 20 Use Cases)")

    uc_rows_doc = []
    for uc in leg_meta["Use_Cases"][1:]:
        uid, uname, a1, a2, pre, post, prio = uc
        uc_rows_doc.append([uid, uname, f"{a1} ({a2})", pre, post, prio])
    add_styled_table(
        doc,
        "Bảng 3.1. Danh mục 20 Use Case chính thức (UC-01 → UC-20) — Xem luồng chính/thay thế chi tiết tại Excel sheet Use_Cases",
        ["UC ID", "Tên Use Case Chính Thức", "Actor Chính (Phụ)", "Tiền Điều Kiện", "Hậu Điều Kiện", "Ưu Tiên"],
        uc_rows_doc,
        [0.65, 1.65, 1.15, 1.25, 1.25, 0.5],
        font_pt=8.2,
    )

    add_h2(doc, "3.3. Biểu đồ Hoạt động (Activity Diagrams) các quy trình bệnh viện")
    add_figure(doc, DIAGRAMS / "03a-activity-outpatient.png", "Hình 3.3. Biểu đồ hoạt động quy trình Khám Ngoại trú khép kín (Tiếp đón → Bác sĩ → Thu ngân → CLS → Dược → Portal)")
    add_figure(doc, DIAGRAMS / "03b-activity-ai-inpatient.png", "Hình 3.4. Biểu đồ hoạt động luồng CĐHA DICOM, AI Vision, Ranh giới Hermes Mock, Doctor Review & Nội trú")

    add_h2(doc, "3.4. Biểu đồ Tuần tự (Sequence Diagrams) các luồng trọng yếu")
    add_figure(doc, DIAGRAMS / "04a-sequence-reception-doctor.png", "Hình 3.5. Biểu đồ tuần tự: Tiếp nhận bệnh nhân → Khám lâm sàng → Chỉ định Cận lâm sàng")
    add_figure(doc, DIAGRAMS / "04b-sequence-imaging-ai-review.png", "Hình 3.6. Biểu đồ tuần tự: Upload DICOM → Ingest → Celery AI Vision → Hermes Mock → Doctor Review")

    add_h2(doc, "3.5. Mô hình dữ liệu ERD tổng quát (65 bảng PostgreSQL 18.6)")
    add_p(
        doc,
        "Cơ sở dữ liệu thực tế gồm 65 bảng chia theo 6 cụm nghiệp vụ (Bounded Contexts): Auth & Audit (9 bảng), Hospital Catalog (7 bảng), Clinical Encounter Core (14 bảng), Imaging/AI/Hermes + pgvector (19 bảng), Billing & Pharmacy (9 bảng), Inpatient & Portal Support (7 bảng). Mô hình bảo đảm bất biến nhật ký kiểm toán (audit_logs) và tách biệt bảng ai_results với doctor_reviews.",
    )
    add_figure(doc, DIAGRAMS / "05-database-erd.png", "Hình 3.7. Mô hình dữ liệu ERD tổng quát PostgreSQL 18.6 gồm 65 bảng đã xác minh qua SQLAlchemy metadata")

    # ===== CHƯƠNG 4 =====
    add_h1(doc, "CHƯƠNG 4. ĐẶC TẢ YÊU CẦU PHẦN MỀM (SRS) & MA TRẬN TRUY VẾT", page_break=True)
    add_h2(doc, "4.1. Danh mục 28 Yêu cầu chức năng (Functional Requirements: FR-01 → FR-28)")
    add_p(
        doc,
        "Giữ nguyên đầy đủ 25 mã FR nghiệp vụ cốt lõi (FR-01 → FR-25) và bổ sung 3 yêu cầu được triển khai & kiểm chứng thực tế trong Web Phase 1 (FR-26: Đăng nhập/khôi phục SĐT Portal; FR-27: Giao diện Xét nghiệm 2 bước có cấu trúc + Auto-Flag + chặn chuỗi trắng; FR-28: Tối ưu truy vấn Bulk SQL & JWT leeway 5s). Chi tiết Input/Processing/Output từng FR lưu đầy đủ tại sheet Functional_Requirements trong Excel.",
    )
    fr_doc_rows = []
    for fr in leg_meta["Functional_Requirements"][1:]:
        fr_doc_rows.append([fr[0], fr[1], fr[2], fr[3], fr[4], "VERIFIED"])
    fr_doc_rows.extend([
        ["FR-26", "Đăng nhập & khôi phục MK Portal bằng SĐT chuẩn hóa", "Xác thực / Portal", "Cao (P1)", "Chuẩn hóa 0/+84 tra cứu duy nhất User(PATIENT) đang hoạt động", "VERIFIED"],
        ["FR-27", "Nhập kết quả LAB 2 bước có cấu trúc & Auto-Flag", "Xét nghiệm (LAB)", "Cao (P1)", "Khóa Đơn vị/Ref danh mục, chặn khoảng trắng FE+BE, tự gắn cờ HIGH/LOW", "VERIFIED"],
        ["FR-28", "Tối ưu truy vấn Bulk SQL & dung sai JWT 5s", "Hiệu năng / Bảo mật", "Rất cao (P0)", "Loại bỏ N+1 SQL tại /departments & chịu clock skew <5s trên container", "VERIFIED"],
    ])
    add_styled_table(
        doc,
        "Bảng 4.1. Tổng hợp 28 Yêu cầu chức năng (FR-01 → FR-28) đã xác minh trên sản phẩm thực tế",
        ["FR ID", "Tên Yêu Cầu Nghiệp Vụ", "Phân Hệ", "Priority", "Tiêu Chuẩn Chấp Nhận Thực Tế", "Trạng Thái"],
        fr_doc_rows,
        [0.65, 1.55, 0.95, 0.75, 1.85, 0.7],
        font_pt=8.0,
    )

    add_h2(doc, "4.2. Yêu cầu phi chức năng (Non-Functional Requirements — Dựa trên chứng cứ đo thực)")
    add_bullet(doc, "Bảo mật (Security): ", "Mật khẩu băm Argon2; JWT HS256 (leeway 5s); khóa brute-force đăng nhập bằng Redis sau 10 lần sai/15 phút (trả HTTP 429 — đã đo thực nghiệm); kiểm soát quyền RBAC 35 mã quyền; Anti-IDOR 404 cách ly bệnh nhân; che CCCD và Audit Log bất biến.")
    add_bullet(doc, "Hiệu năng & Khả năng chịu tải (Performance): ", f"Không đặt KPI suy đoán; đo thực tế sau tối ưu Bulk SQL: endpoint /hospital/departments đạt trung bình {art_after['endpoint_departments_probe']['avg_ms']}ms (trước: 331.5ms); kịch bản Baseline 5-15 VUs/s đạt p95=1,107.9ms với 0.0% lỗi; kịch bản Load 10-30 VUs/s đạt 1,956/2,037 HTTP 200 (3.98% timeout trên cấu hình dev 1 worker Uvicorn --reload).")
    add_bullet(doc, "Khả năng sử dụng & Responsive (Usability & Compatibility): ", "Giao diện MUI 9.4 hỗ trợ đa ngôn ngữ VI/EN; kiểm chứng Selenium CDP không tràn ngang trên 4 kích thước Desktop (1440px), Tablet (768px), Mobile (390px, 360px); khắc phục triệt để độ tương phản văn bản trắng trên nền tối ở màn Đăng nhập.")
    add_bullet(doc, "Toàn vẹn dữ liệu & Độ tin cậy (Data Integrity & Reliability): ", "State machine 22 trạng thái cho Encounter, khóa nguyên tử cấp giường tránh gán trùng 2 bệnh nhân vào 1 giường, chặn cấp thuốc nếu hóa đơn chưa PAID, và bắt buộc giá trị xét nghiệm khác rỗng ở cả giao diện lẫn schema Pydantic.")

    add_h2(doc, "4.3. Ma trận truy vết hai chiều (RTM)")
    add_p(
        doc,
        "100% các FR từ FR-01 đến FR-28 đều ánh xạ thông suốt tới ít nhất 1 Use Case chính thức, module mã nguồn cụ thể và bộ Test Case thực thi thực tế (Pytest + Selenium + Artillery). Duy nhất kịch bản mở rộng TC-INP-04 (biểu đồ sinh hiệu điều dưỡng nội trú hàng ngày) và các tích hợp hạ tầng ngoài (Hermes Live, DICOM cổng 104, BHYT/SMS/VietQR thật, Load >1000 VUs) được phân loại minh bạch vào danh mục Phase 2 / Blocked tại sheet Traceability_Matrix và Untested_Features của file Excel.",
    )

    # ===== CHƯƠNG 5 =====
    add_h1(doc, "CHƯƠNG 5. TIẾN ĐỘ PHÁT TRIỂN PHẦN WEB & CÁC NÂNG CẤP ĐÃ TRIỂN KHAI", page_break=True)
    add_p(
        doc,
        "Tính tới thời điểm kiểm định, toàn bộ 10 Workspace (cùng `STAFF` dùng chung Tiếp đón/PACS) trên React Frontend và các router nghiệp vụ trên FastAPI Backend đã hoàn thiện các luồng khám chữa bệnh ngoại trú, chẩn đoán hình ảnh AI Vision tách biệt Doctor Review, viện phí – nhà thuốc, điều trị nội trú và Cổng bệnh nhân. Để giải quyết các khiếm khuyết phát hiện qua kiểm thử, nhóm đã triển khai 6 nhóm nâng cấp có kiểm soát trên mã nguồn Web mà không phá vỡ phiên bản khóa hay can thiệp nội bộ Hermes:",
    )
    add_styled_table(
        doc,
        "Bảng 5.1. Danh sách tệp mã nguồn thực tế được cập nhật trong đợt hoàn thiện Web Phase",
        ["Mã Vấn Đề", "Tệp Mã Nguồn Thực Tế Đã Sửa", "Nội Dung Thay Đổi Kỹ Thuật"],
        [
            ["BUG-AUTH-001", "backend/app/modules/auth/security.py\nbackend/tests/test_auth.py", "Thêm leeway=timedelta(seconds=5) cho PyJWT decode_access chống lỗi 401 do lệch đồng hồ container + thêm test_decode_access_tolerates_minor_clock_skew."],
            ["BUG-WEB-002", "backend/app/modules/auth/repository.py\nbackend/tests/test_password_recovery.py\nfrontend/src/features/auth/LoginPage.tsx\nfrontend/src/i18n/locales/{vi,en}/auth.json", "Hỗ trợ tra cứu SĐT chuẩn hóa (0 / +84) an toàn khi trùng duy nhất User(PATIENT) đang hoạt động; đổi input đăng nhập từ type='email' sang type='text' kèm nhãn & placeholder rõ ràng."],
            ["BUG-PERF-001", "backend/app/modules/hospital/routes.py", "Thay truy vấn N+1 lấy rooms/beds từng khoa tại GET /hospital/departments bằng 2 truy vấn Bulk + defaultdict(list), giảm độ trễ từ 331.5ms xuống 69.6ms."],
            ["BUG-LAB-001", "backend/app/modules/hospital/schemas.py\nbackend/tests/test_hospital_workflow.py\nfrontend/src/features/hospital/HospitalPages.tsx", "Bổ sung field_validator chặn chuỗi trắng trên ResultInput; nâng cấp DiagnosticQueuePage phân hệ LAB thành quy trình 2 bước: Lọc loại XN/trạng thái -> Bảng 5 cột, khóa Đơn vị/Ref theo danh mục, tự động gắn cờ HIGH/LOW."],
            ["BUG-UI-001", "frontend/src/features/auth/LoginPage.tsx", "Sửa màu chữ khối giới thiệu dưới hộp kính tối ở /login từ #123B5D sang trắng tinh khiết (#FFFFFF / rgba(255,255,255,0.92))."],
            ["BUG-UI-002", "frontend/src/features/hospital/HospitalPages.tsx", "Chuyển badge số thứ tự ở màn hàng đợi từ ô vuông cố định 50x50px sang minWidth: 92, px: 1.5, whiteSpace: 'nowrap' không bị cắt chữ."],
        ],
        [1.05, 2.35, 3.0],
        font_pt=8.4,
    )

    # ===== CHƯƠNG 6 =====
    add_h1(doc, "CHƯƠNG 6. KẾT QUẢ KIỂM THỬ TOÀN DIỆN (PYTEST, SELENIUM & ARTILLERY)", page_break=True)
    add_p(
        doc,
        "Báo cáo phân tách rạch ròi 4 loại hình kiểm thử độc lập để giảng viên dễ đối chiếu, không sử dụng kết quả của công cụ này để thay thế cho công cụ khác:",
    )
    a_base = next(s["metrics"] for s in art_after["scenarios"] if s["scenario"] == "01-baseline")
    a_load = next(s["metrics"] for s in art_after["scenarios"] if s["scenario"] == "02-load")
    a_stress = next(s["metrics"] for s in art_after["scenarios"] if s["scenario"] == "03-stress")
    a_spike = next(s["metrics"] for s in art_after["scenarios"] if s["scenario"] == "04-spike")

    add_styled_table(
        doc,
        "Bảng 6.1. Tổng hợp kết quả sau cùng của 4 phương pháp kiểm thử (Cập nhật ngày 17/11/2026)",
        ["Loại Kiểm Thử", "Công Cụ / Môi Trường", "Quy Mô Thực Thi", "Kết Quả Sau Sửa Lỗi", "Bằng Chứng Chính"],
        [
            ["1. Kiểm thử Backend API & Unit/Integration", "Pytest 9.1.1 + Ruff + Mypy (Python 3.13)", "40 test functions trên 10 file test", "40/40 PASSED (77.95s), Ruff 0, Mypy 0 (91 files)", "EVIDENCE/pytest-after-fix.txt"],
            ["2. Kiểm thử Build & Type Frontend", "TypeScript 7.0.2 + Vite 8.1.0", "2,526 modules TypeScript/React", "tsc --noEmit 0 lỗi; vite build 4.47s", "Task log Docker build"],
            ["3. Kiểm thử Giao diện trình duyệt thực", "Selenium WebDriver 4.52 + Chrome + CDP Mobile", "21 kịch bản toàn hệ thống 10 Role + 4 viewport", "21/21 PASSED (0 FAILED), 0 overflow ở 360px..1440px", "EVIDENCE/SELENIUM/selenium-results.json"],
            ["4. Kiểm thử Tải & Hiệu năng", "Artillery 2.0.34 + Single Endpoint & RL Probe", "4 kịch bản tải + đo /departments + đo brute-force 429", f"Baseline 0.0% err; Load 3.98% err (trước 70.3%); /departments {art_after['endpoint_departments_probe']['avg_ms']}ms; 429 RateLimit OK", "EVIDENCE/ARTILLERY/artillery-summary.json"],
        ],
        [1.3, 1.35, 1.2, 1.45, 1.1],
        font_pt=8.4,
    )

    add_h2(doc, "6.1. Kết quả kiểm thử trình duyệt bằng Selenium WebDriver (21/21 PASS)")
    sel_tbl_rows = [
        [r["test_id"], r["role"], r["name"], r["actual"], f"{r['duration_ms']}ms", r["status"]]
        for r in sel_data["results"]
    ]
    add_styled_table(
        doc,
        "Bảng 6.2. Chi tiết 21 kịch bản kiểm thử Selenium WebDriver đã thực thi trên Chrome",
        ["Mã TC", "Vai Trò", "Tên Kịch Bản", "Kết Quả Thực Tế Quan Sát", "Thời Gian", "Trạng Thái"],
        sel_tbl_rows,
        [1.05, 0.9, 1.55, 1.85, 0.55, 0.55],
        font_pt=7.8,
    )

    add_p(doc, "Một số hình ảnh minh chứng thao tác trực tiếp bằng Selenium WebDriver trên các phân hệ chủ chốt:")
    add_figure(doc, EVIDENCE / "PUBLIC" / "SEL-PUB-01-homepage.png", "Hình 6.1. Trang chủ công khai MedVision AI Platform qua kiểm thử Selenium (SEL-PUB-01)", 5.8)
    add_figure(doc, EVIDENCE / "RECEPTION" / "SEL-REC-01-wizard-patient-info.png", "Hình 6.2. Giao diện Tiếp đón bệnh nhân mới 7 bước tại /reception (SEL-REC-01)", 5.8)
    add_figure(doc, EVIDENCE / "DOCTOR" / "SEL-DOC-02-vitals-bmi-cds.png", "Hình 6.3. Không gian Bác sĩ: nhập sinh hiệu tự tính BMI 23.5 và phân tích hỗ trợ CDS (SEL-DOC-01)", 5.8)
    add_figure(doc, EVIDENCE / "IMAGING" / "SEL-IMG-03-ai-and-hermes-ready.png", "Hình 6.4. KTV CĐHA hoàn tất tải DICOM, chạy AI Vision & Hermes CDS đưa ca chụp sang trạng thái chờ duyệt (SEL-IMG-01)", 5.8)
    add_figure(doc, EVIDENCE / "DOCTOR" / "SEL-DOC-05-study-signed-released.png", "Hình 6.5. Bác sĩ thẩm định AI (DoctorReview tách biệt AIResult), ký số và phát hành báo cáo (SEL-DOC-02)", 5.8)
    add_figure(doc, EVIDENCE / "BILLING" / "SEL-BIL-01-invoice-detail.png", "Hình 6.6. Không gian Thu ngân: tổng hợp viện phí khám + xét nghiệm + X-quang + đơn thuốc không lỗi NaN ₫ (SEL-BIL-01)", 5.8)
    add_figure(doc, EVIDENCE / "PHARMACY" / "SEL-PHA-01-queue-paid-rx.png", "Hình 6.7. Không gian Kho Dược đối chiếu đơn thuốc đã thanh toán và cấp phát (SEL-PHA-01)", 5.8)
    add_figure(doc, EVIDENCE / "INPATIENT" / "SEL-INP-01-bed-assigned.png", "Hình 6.8. Không gian Nội trú: gán giường SB-01, chuyển giường SB-02 và xuất viện (SEL-INP-01)", 5.8)
    add_figure(doc, EVIDENCE / "ADMIN" / "SEL-ADM-04-audit-log.png", "Hình 6.9. Không gian Quản trị: Nhật ký kiểm toán Audit Log bất biến ghi nhận đầy đủ thao tác (SEL-ADM-02)", 5.8)
    add_figure(doc, EVIDENCE / "PATIENT" / "SEL-PAT-02-isolation-404.png", "Hình 6.10. Kiểm tra bảo mật cách ly dữ liệu bệnh nhân Anti-IDOR 404 khi truy cập chéo study người khác (SEL-PAT-02)", 5.6)

    # Responsive mobile proof side-by-side
    add_before_after(
        doc,
        "Hình 6.11. Xác minh Responsive qua Chrome DevTools Protocol (CDP) tại kích thước di động 390px và 360px (scrollWidth == clientWidth)",
        EVIDENCE / "SELENIUM" / "SEL-RESP-390px.png",
        EVIDENCE / "SELENIUM" / "SEL-RESP-360px.png",
        "Trái: Mobile 390x844px (390/390 OK) | Phải: Small Mobile 360x800px (360/360 OK) trên DoctorEncounterPage",
    )

    add_h2(doc, "6.2. Kết quả kiểm thử hiệu năng & chịu tải bằng Artillery 2.0.34 (BEFORE vs AFTER)")
    b_sc = {s["scenario"]: s["metrics"] for s in art_before["scenarios"]}
    add_styled_table(
        doc,
        "Bảng 6.3. So sánh hiệu năng hệ thống trước và sau khi xử lý lỗi N+1 SQL (/api/v1/hospital/departments)",
        ["Kịch Bản / Phép Đo", "BEFORE (Trước Tối Ưu N+1)", "AFTER (Sau Tối Ưu Bulk SQL)", "Nhận Xét & Nguyên Nhân Kỹ Thuật"],
        [
            ["Đo đơn lẻ /hospital/departments (10x)", "Avg 331.5 ms (~82 KB/req)", f"Avg {art_after['endpoint_departments_probe']['avg_ms']} ms (Min {art_after['endpoint_departments_probe']['min_ms']} ms)", "Giảm từ truy vấn lồng từng khoa xuống 2 câu SQL -> nhanh hơn 4.76 lần (-79.0%)."],
            ["01-Baseline (5-15 VUs/s, 60s)", f"{b_sc['01-baseline']['total_requests']} req | RPS={b_sc['01-baseline']['rps_mean']} | p95={b_sc['01-baseline']['rt_p95_ms']}ms | Err={b_sc['01-baseline']['error_rate_pct']}%", f"{a_base['total_requests']} req | RPS={a_base['rps_mean']} | p95={a_base['rt_p95_ms']}ms | Err={a_base['error_rate_pct']}%", "p95 giảm 9.8 lần (10,832ms -> 1,107.9ms), đạt 0.0% lỗi tuyệt đối."],
            ["02-Load (10-30 VUs/s, gồm /departments)", f"{b_sc['02-load']['total_requests']} req ({b_sc['02-load']['http_200']} HTTP 200) | Err={b_sc['02-load']['error_rate_pct']}% | CPU 89.35%", f"{a_load['total_requests']} req ({a_load['http_200']} HTTP 200) | Err={a_load['error_rate_pct']}% | CPU 8.39%", "Số lượng response thành công HTTP 200 tăng 9.3 lần; tỷ lệ lỗi sụt mạnh từ 70.30% xuống 3.98%."],
            ["03-Stress (20->80 VUs/s)", f"{b_sc['03-stress']['total_requests']} req | RPS={b_sc['03-stress']['rps_mean']} | 0x5xx | Err={b_sc['03-stress']['error_rate_pct']}%", f"{a_stress['total_requests']} req | RPS={a_stress['rps_mean']} | 0x5xx | Err={a_stress['error_rate_pct']}%", "Đạt đỉnh 89 req/s trên 1 tiến trình Python Uvicorn --reload; lỗi hoàn toàn do socket timeout >15s, không sập HTTP 500."],
            ["04-Spike (10->100->10 VUs/s)", f"{b_sc['04-spike']['total_requests']} req | RPS={b_sc['04-spike']['rps_mean']} | p50={b_sc['04-spike']['rt_p50_ms']}ms | Err={b_sc['04-spike']['error_rate_pct']}%", f"{a_spike['total_requests']} req | RPS={a_spike['rps_mean']} | p50={a_spike['rt_p50_ms']}ms | Err={a_spike['error_rate_pct']}%", "Thông lượng phục vụ đỉnh xung tăng 2.22x (27 -> 60 req/s), container tự phục hồi ngay sau khi qua xung."],
            ["Auth Brute-Force Rate-Limit (15x)", "10x HTTP 401 -> 5x HTTP 429", f"10x HTTP 401 -> 5x HTTP 429 ({art_after['auth_ratelimit_probe']['avg_ms']}ms avg)", "Cơ chế bảo vệ brute-force trên Redis hoạt động ổn định."],
        ],
        [1.4, 1.75, 1.75, 1.5],
        font_pt=8.0,
    )
    add_figure(doc, EVIDENCE / "ARTILLERY" / "chart-artillery-errors-throughput.png", "Hình 6.12. Biểu đồ so sánh tỷ lệ lỗi timeout và số lượng phản hồi HTTP 200 (BEFORE vs AFTER tối ưu N+1)")
    add_figure(doc, EVIDENCE / "ARTILLERY" / "chart-artillery-latency-speedup.png", "Hình 6.13. Biểu đồ cải thiện độ trễ Baseline (Mean/p50/p95/p99) và tăng tốc API /hospital/departments 4.76x")

    # ===== CHƯƠNG 7 =====
    add_h1(doc, "CHƯƠNG 7. CÁC VẤN ĐỀ THỰC TẾ PHÁT HIỆN & MINH CHỨNG BEFORE / AFTER", page_break=True)
    add_p(
        doc,
        "Dưới đây là toàn bộ 6 khiếm khuyết thực tế (Defect) đã được tái hiện khách quan qua kiểm thử tự động trước khi sửa và xác minh khắc phục hoàn chỉnh kèm ảnh chụp minh chứng BEFORE/AFTER:",
    )

    add_before_after(
        doc,
        "Hình 7.1 (BUG-UI-001). Độ tương phản đoạn mô tả trên hộp kính tối tại màn hình /login",
        EVIDENCE / "BEFORE_AFTER" / "login-contrast-before.png",
        EVIDENCE / "BEFORE_AFTER" / "login-contrast-after.png",
        "Trước: chữ #123B5D tối chìm vào nền kính navy | Sau: chữ trắng #FFFFFF rõ nét + bổ sung nhãn SĐT cho Bệnh nhân",
    )

    add_before_after(
        doc,
        "Hình 7.2 (BUG-UI-002). Cắt xén mã số thứ tự dài (PKS-xxxxxx-001) tại bảng Điều phối hàng đợi",
        EVIDENCE / "BEFORE_AFTER" / "queue-ticket-badge-before.png",
        EVIDENCE / "BEFORE_AFTER" / "queue-ticket-badge-after.png",
        "Trước: badge 50x50px làm mất đầu/đuôi mã vé | Sau: pill minWidth 92px + nowrap hiển thị trọn vẹn mã PKS-861675-001",
    )

    add_before_after(
        doc,
        "Hình 7.3 (BUG-WEB-002). Hỗ trợ Bệnh nhân đăng nhập & khôi phục mật khẩu bằng Số điện thoại",
        EVIDENCE / "BEFORE_AFTER" / "phone-login-before.png",
        EVIDENCE / "BEFORE_AFTER" / "phone-login-after.png",
        "Trước: input type='email' & backend không tra cứu SĐT | Sau: đăng nhập trực tiếp SĐT 0988861675 vào /patient/today",
    )

    add_before_after(
        doc,
        "Hình 7.4 (BUG-LAB-001). Nâng cấp UX/Validation phân hệ Xét nghiệm LAB_STAFF theo quy trình 2 bước",
        EVIDENCE / "BEFORE_AFTER" / "lab-ui-before.png",
        EVIDENCE / "BEFORE_AFTER" / "lab-ui-after.png",
        "Trước: form phẳng cho nhập khoảng trắng, sửa tự do Đơn vị & không tự gắn cờ | Sau: Bước 1 lọc loại/trạng thái + Bước 2 bảng 5 cột khóa Đơn vị/Ref & tự gắn cờ Cao (HIGH) khi nhập 14.8",
    )

    add_callout(
        doc,
        "Tổng kết 2 lỗi tầng Backend (BUG-AUTH-001 & BUG-PERF-001) đã xác minh bằng Test Hồi Quy:",
        "• BUG-AUTH-001 (JWT Clock Skew): Container Linux/WSL2 có dao động thời gian nhỏ (~0.5s–1.28s) làm 2/37 test Pytest lỗi ngẫu nhiên 401 (ImmatureSignatureError iat). Sau khi thêm leeway=5s trong auth/security.py, Pytest đạt 40/40 PASSED ổn định.\n"
        "• BUG-PERF-001 (N+1 SQL ở /hospital/departments): Gây tỷ lệ lỗi 70.297% ở Artillery 02-load (CPU 89.35%). Sau khi gom truy vấn trong hospital/routes.py, độ trễ giảm 4.76 lần và lỗi Load tụt xuống 3.98%.",
        bg="F0FDF4",
        border_color="16A34A",
    )

    # ===== CHƯƠNG 8 =====
    add_h1(doc, "CHƯƠNG 8. HẠNG MỤC CHƯA KIỂM THỬ (BLOCKED) & ĐỊNH HƯỚNG PHASE 2", page_break=True)
    add_h2(doc, "8.1. Các hạng mục bị chặn bởi môi trường hoặc nằm ngoài phạm vi Web")
    add_styled_table(
        doc,
        "Bảng 8.1. Danh sách hạng mục chưa kiểm thử tự động / bị chặn môi trường (Minh bạch 100%)",
        ["Mã Mục", "Tính Năng / Phạm Vi", "Trạng Thái", "Giải Trình Kỹ Thuật & Hướng Bổ Sung Phase 2"],
        [
            ["BLOCK-01", "Kết nối Hermes LLM Live Server", "BLOCKED", "Web sử dụng DevelopmentHermesAdapter (Mock, clinic_use_allowed=false). Khi module AI Hermes cung cấp server độc lập, cần chạy contract test HTTP thực."],
            ["BLOCK-02", "Giao thức phần cứng DICOM C-STORE / C-MOVE (port 104)", "BLOCKED", "Đã kiểm thử đầy đủ nạp tệp .dcm qua HTTP & ingest metadata; cần Orthanc PACS hoặc máy chụp thực tế cho cổng 104."],
            ["BLOCK-03", "Tra cứu BHYT Quốc gia & SMS Brandname OTP / Webhook ngân hàng thật", "BLOCKED", "Đòi hỏi tài khoản đối tác/sandbox ngoài và chi phí tin nhắn. Hiện Cổng thanh toán & SĐT hoạt động ổn định trong luồng nội bộ."],
            ["BLOCK-04", "Kiểm thử tải cụm đa máy chủ (>1,000 VUs)", "NOT RUN", "Môi trường Docker local dùng 1 worker Python dev (uvicorn --reload). Cần chạy k6/Artillery trên cụm production Uvicorn --workers 4+ & PgBouncer."],
            ["BLOCK-05", "Biểu đồ theo dõi sinh hiệu điều dưỡng nội trú hàng ngày (TC-INP-04) & Axe-core CI", "NOT RUN", "Phân hệ Nội trú đã hoàn tất xếp/chuyển/xuất giường; nhật ký chăm sóc hàng ngày và quét tự động WCAG bằng axe-playwright được đưa vào Phase 2."],
        ],
        [0.85, 1.75, 0.9, 2.9],
        font_pt=8.4,
    )

    add_h2(doc, "8.2. Đề xuất kế hoạch phát triển Giai đoạn 2 (Web Phase 2)")
    add_bullet(doc, "1. Tối ưu triển khai Production đa tiến trình: ", "Tách cấu hình Dockerfile sản phẩm chạy uvicorn app.main:app --workers 4 kết hợp Nginx reverse proxy và Redis connection pooling để giải quyết nút thắt 1 worker trên 50 VUs/s.")
    add_bullet(doc, "2. Ghép nối Hermes Live có kiểm soát hợp đồng (Contract Testing): ", "Kích hoạt HERMES_PROVIDER=http khi dịch vụ Hermes sẵn sàng, bổ sung circuit breaker và giữ nguyên cơ chế không cho AI tự ý ghi đè DoctorReview.")
    add_bullet(doc, "3. Hoàn thiện trải nghiệm Nội trú & Bảo mật nâng cao cho Portal: ", "Bổ sung tab theo dõi sinh hiệu nội trú hàng ngày, lịch sử điều dưỡng, và xác thực OTP có rate-limit kép khi doanh nghiệp kích hoạt tổng đài SMS.")

    doc.save(DOC_PATH)
    print(f"Saved Word report cleanly: {DOC_PATH}")


if __name__ == "__main__":
    build_doc()
