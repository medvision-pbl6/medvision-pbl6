"""Build BaoCao_PBL6_HoanChinh.docx & BaoCao_PBL6_HoanChinh.md strictly matching DUT IT PBL6 official template."""
import json
from pathlib import Path
from lxml import etree
import docx
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor

PBL6_ROOT = Path(r"e:\ĐHNAM4HK1\PBL6")
AI_ROOT = Path(r"e:\ĐHNAM4HK1\Medvision_AI")
REPORT_DIR = PBL6_ROOT / "pbl6_report"
FIG_DIR = REPORT_DIR / "figures"
CLEAN_DIAGRAMS = FIG_DIR / "diagrams"
FINAL_WEB_EVIDENCE = PBL6_ROOT / "verification" / "FINAL-WEB-REPORT" / "EVIDENCE"
FINAL_WEB_DIAGRAMS = PBL6_ROOT / "verification" / "FINAL-WEB-REPORT" / "diagrams"
OUT_DOCX = REPORT_DIR / "BaoCao_PBL6_HoanChinh.docx"
OUT_MD = REPORT_DIR / "BaoCao_PBL6_HoanChinh.md"
MML2OMML_XSL = Path(r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL")

sel_data = json.loads((FINAL_WEB_EVIDENCE / "SELENIUM" / "selenium-results.json").read_text(encoding="utf-8"))
art_after = json.loads((FINAL_WEB_EVIDENCE / "ARTILLERY" / "artillery-summary.json").read_text(encoding="utf-8"))
art_before = json.loads((FINAL_WEB_EVIDENCE / "ARTILLERY" / "artillery-before-perf-fix.json").read_text(encoding="utf-8"))
v4_samples = json.loads((FIG_DIR / "v4_e2_inference_samples.json").read_text(encoding="utf-8"))

_MML_XSLT = etree.XSLT(etree.parse(str(MML2OMML_XSL))) if MML2OMML_XSL.exists() else None
MATH_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"

FONT_NAME = "Times New Roman"
BLACK = RGBColor(0x00, 0x00, 0x00)
NAVY = RGBColor(0x0F, 0x3D, 0x66)
SLATE = RGBColor(0x33, 0x41, 0x55)
MUTED = RGBColor(0x47, 0x55, 0x69)
GREEN = RGBColor(0x16, 0x65, 0x34)
RED = RGBColor(0x99, 0x1B, 0x1B)


def force_times_new_roman(run, size_pt: float, bold: bool = False, italic: bool = False,
                          underline: bool = False, color: RGBColor = BLACK):
    run.font.name = FONT_NAME
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.underline = underline
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), FONT_NAME)


def configure_styles(doc):
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is None:
        upd = OxmlElement("w:updateFields")
        upd.set(qn("w:val"), "true")
        settings.append(upd)

    for st_name in ("Normal", "List Bullet", "List Number", "Heading 1", "Heading 2", "Heading 3", "Caption"):
        if st_name in doc.styles:
            st = doc.styles[st_name]
            st.font.name = FONT_NAME
            st.font.size = Pt(14 if st_name == "Heading 1" else 13)
            st.font.color.rgb = BLACK
            if st_name == "Heading 1":
                st.font.bold = True
            elif st_name == "Heading 2":
                st.font.bold = True
            elif st_name == "Heading 3":
                st.font.bold = True
                st.font.italic = True
            elif st_name == "Caption":
                st.font.italic = True
                st.font.bold = False
            rPr = st.element.get_or_add_rPr()
            rFonts = rPr.find(qn("w:rFonts"))
            if rFonts is None:
                rFonts = OxmlElement("w:rFonts")
                rPr.insert(0, rFonts)
            for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                rFonts.set(qn(attr), FONT_NAME)

    for toc_name in ("TOC 1", "TOC 2", "TOC 3", "Table of Figures"):
        try:
            st = doc.styles[toc_name]
        except KeyError:
            st = doc.styles.add_style(toc_name, docx.enum.style.WD_STYLE_TYPE.PARAGRAPH)
        st.font.name = FONT_NAME
        st.font.size = Pt(12)
        st.font.color.rgb = BLACK
        st.paragraph_format.space_before = Pt(0)
        st.paragraph_format.space_after = Pt(1.5)
        st.paragraph_format.line_spacing = 1.15
        rPr = st.element.get_or_add_rPr()
        rFonts = rPr.find(qn("w:rFonts")) or OxmlElement("w:rFonts")
        if rFonts.getparent() is None:
            rPr.insert(0, rFonts)
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rFonts.set(qn(attr), FONT_NAME)


def set_a4_margins(sec):
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(2.0)
    sec.header_distance = Cm(1.2)
    sec.footer_distance = Cm(1.2)


def insert_sectpr_element(sectPr, elem):
    """Insert pgBorders / pgNumType in valid CT_SectPr schema order (before cols/docGrid)."""
    for idx, child in enumerate(list(sectPr)):
        if child.tag in (qn("w:cols"), qn("w:formProt"), qn("w:vAlign"), qn("w:docGrid")):
            sectPr.insert(idx, elem)
            return
    sectPr.append(elem)


def set_cover_double_border(sec):
    pgBorders = parse_xml(
        f'<w:pgBorders {nsdecls("w")} w:offsetFrom="page" w:display="firstPage">'
        f'<w:top w:val="double" w:sz="12" w:space="24" w:color="000000"/>'
        f'<w:left w:val="double" w:sz="12" w:space="24" w:color="000000"/>'
        f'<w:bottom w:val="double" w:sz="12" w:space="24" w:color="000000"/>'
        f'<w:right w:val="double" w:sz="12" w:space="24" w:color="000000"/>'
        f'</w:pgBorders>'
    )
    insert_sectpr_element(sec._sectPr, pgBorders)


def clear_page_borders(sec):
    existing = sec._sectPr.find(qn("w:pgBorders"))
    if existing is not None:
        sec._sectPr.remove(existing)
    pgBorders = parse_xml(
        f'<w:pgBorders {nsdecls("w")}>'
        f'<w:top w:val="none"/><w:left w:val="none"/>'
        f'<w:bottom w:val="none"/><w:right w:val="none"/>'
        f'</w:pgBorders>'
    )
    insert_sectpr_element(sec._sectPr, pgBorders)


def set_page_number_format(sec, fmt: str = "lowerRoman", start: int | None = None):
    existing = sec._sectPr.find(qn("w:pgNumType"))
    if existing is not None:
        sec._sectPr.remove(existing)
    start_attr = f' w:start="{start}"' if start is not None else ""
    node = parse_xml(f'<w:pgNumType {nsdecls("w")} w:fmt="{fmt}"{start_attr}/>')
    insert_sectpr_element(sec._sectPr, node)


def clear_header_footer(sec):
    sec.header.is_linked_to_previous = False
    sec.footer.is_linked_to_previous = False
    sec.header.paragraphs[0].text = ""
    sec.footer.paragraphs[0].text = ""


def set_project_header(sec):
    sec.header.is_linked_to_previous = False
    p = sec.header.paragraphs[0]
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run("Dự án chuyên ngành")
    force_times_new_roman(r, 11, italic=True, color=BLACK)
    pPr = p._p.get_or_add_pPr()
    pPr.append(parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="3" w:color="334155"/></w:pBdr>'
    ))


def set_centered_page_footer(sec):
    sec.footer.is_linked_to_previous = False
    ftr = sec.footer.paragraphs[0]
    ftr.text = ""
    ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld = parse_xml(
        f'<w:fldSimple {nsdecls("w")} w:instr=" PAGE \\* MERGEFORMAT ">'
        f'<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
        f'<w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:t>1</w:t></w:r>'
        f'</w:fldSimple>'
    )
    ftr._p.append(fld)


def set_cell_shading(cell, hex_color: str):
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def set_cell_margins(cell, top=70, bottom=70, left=100, right=100):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, color="94A3B8", top_bottom="0F3D66"):
    tblPr = table._tbl.tblPr
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{top_bottom}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{top_bottom}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'</w:tblBorders>'
    ))


def set_table_borderless(table):
    tblPr = table._tbl.tblPr
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
        f'<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    ))


class ReportBuilder:
    def __init__(self):
        self.doc = docx.Document()
        configure_styles(self.doc)
        self.fig_count = 0
        self.tbl_count = 0

        # Section 0: Cover Page (no header, no page number, outer double border)
        sec0 = self.doc.sections[0]
        set_a4_margins(sec0)
        clear_header_footer(sec0)
        set_cover_double_border(sec0)

    def add_cover_page(self):
        p_org = self.doc.add_paragraph()
        p_org.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_org.paragraph_format.space_before = Pt(14)
        p_org.paragraph_format.space_after = Pt(8)
        p_org.paragraph_format.line_spacing = 1.3
        r1 = p_org.add_run("TRƯỜNG ĐẠI HỌC BÁCH KHOA\n")
        force_times_new_roman(r1, 14, bold=True)
        r2 = p_org.add_run("KHOA CÔNG NGHỆ THÔNG TIN")
        force_times_new_roman(r2, 14, bold=True, underline=True)

        # IT FACULTY exact logo matching teacher PDF
        logo_path = FIG_DIR / "it_faculty_logo.jpg"
        assert logo_path.exists(), f"Missing logo: {logo_path}"
        p_logo = self.doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_before = Pt(4)
        p_logo.paragraph_format.space_after = Pt(16)
        p_logo.add_run().add_picture(str(logo_path), width=Inches(0.95))

        p_sub = self.doc.add_paragraph()
        p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_sub.paragraph_format.space_before = Pt(6)
        p_sub.paragraph_format.space_after = Pt(28)
        p_sub.paragraph_format.line_spacing = 1.3
        rs = p_sub.add_run("PBL6: DỰ ÁN CHUYÊN NGÀNH")
        force_times_new_roman(rs, 16, bold=True)

        # Title: Bold, size 23pt (within 20-30pt range)
        p_title = self.doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_title.paragraph_format.space_before = Pt(12)
        p_title.paragraph_format.space_after = Pt(42)
        p_title.paragraph_format.line_spacing = 1.35
        rt = p_title.add_run(
            "NỀN TẢNG BỆNH VIỆN SỐ VÀ HỖ TRỢ\n"
            "CHẨN ĐOÁN HÌNH ẢNH X-QUANG NGỰC\n"
            "(MEDVISION AI PLATFORM)"
        )
        force_times_new_roman(rt, 23, bold=True, color=BLACK)

        # Borderless info block matching exact labels from teacher template
        tbl = self.doc.add_table(rows=5, cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borderless(tbl)
        rows_data = [
            ("Người hướng dẫn:", "NINH KHÁNH DUY", True, True),
            ("Sinh viên thực hiện:", "", True, False),
            ("     Phan Đình Hồi", "LỚP: 23T_Nhat1      NHÓM: 2", False, False),
            ("     Trần Anh Đức", "LỚP: 23T_Nhat1      NHÓM: 2", False, False),
            ("     Ngô Văn Huy", "LỚP: 23T_Nhat1      NHÓM: 2", False, False),
        ]
        for idx, (left_txt, right_txt, l_italic, r_bold) in enumerate(rows_data):
            c0, c1 = tbl.rows[idx].cells[0], tbl.rows[idx].cells[1]
            c0.width, c1.width = Inches(2.55), Inches(3.25)
            set_cell_margins(c0, 45, 45, 90, 40)
            set_cell_margins(c1, 45, 45, 40, 60)
            p0 = c0.paragraphs[0]
            p0.paragraph_format.line_spacing = 1.3
            p0.paragraph_format.space_after = Pt(2)
            force_times_new_roman(p0.add_run(left_txt), 13, bold=(idx == 0), italic=l_italic)
            p1 = c1.paragraphs[0]
            p1.paragraph_format.line_spacing = 1.3
            p1.paragraph_format.space_after = Pt(2)
            force_times_new_roman(p1.add_run(right_txt), 13, bold=r_bold)

        p_loc = self.doc.add_paragraph()
        p_loc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_loc.paragraph_format.space_before = Pt(88)
        p_loc.paragraph_format.space_after = Pt(0)
        force_times_new_roman(p_loc.add_run("Đà Nẵng, 11/2026"), 13, bold=True)

    def start_front_matter_section(self):
        """Section 1: MỤC LỤC -> DANH MỤC HÌNH VẼ (Roman i, ii; NO header, NO border)."""
        sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        set_a4_margins(sec)
        clear_page_borders(sec)
        clear_header_footer(sec)
        set_centered_page_footer(sec)
        set_page_number_format(sec, fmt="lowerRoman", start=1)

    def start_mo_dau_section(self):
        """Section 2: MỞ ĐẦU (Roman continues iii, iv...; Header 'Dự án chuyên ngành' starts here)."""
        sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        set_a4_margins(sec)
        clear_page_borders(sec)
        set_project_header(sec)
        sec.footer.is_linked_to_previous = True
        set_page_number_format(sec, fmt="lowerRoman", start=None)

    def start_main_body_section(self):
        """Section 3: 1. TỔNG QUAN ĐỀ TÀI -> PHỤ LỤC (Arabic reset 1, 2, 3...; Header continues)."""
        sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        set_a4_margins(sec)
        clear_page_borders(sec)
        sec.header.is_linked_to_previous = True
        set_centered_page_footer(sec)
        set_page_number_format(sec, fmt="decimal", start=1)

    def add_front_title(self, text: str, page_break: bool = False):
        if page_break:
            self.doc.add_page_break()
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(14)
        p.paragraph_format.line_spacing = 1.3
        force_times_new_roman(p.add_run(text), 14, bold=True)
        return p

    def add_toc_field(self):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.3
        r_b = p.add_run()
        r_b._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="begin" w:dirty="true"/>' % nsdecls("w")))
        r_b._r.append(parse_xml(r'<w:instrText %s xml:space="preserve"> TOC \o "1-3" \h \z \u </w:instrText>' % nsdecls("w")))
        r_b._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w")))
        ph = p.add_run("Mục lục tự động (được cập nhật khi mở hoặc xuất trong Microsoft Word).")
        force_times_new_roman(ph, 12, italic=True, color=MUTED)
        r_e = p.add_run()
        r_e._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w")))

    def add_tof_field(self):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.3
        r_b = p.add_run()
        r_b._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="begin" w:dirty="true"/>' % nsdecls("w")))
        r_b._r.append(parse_xml(r'<w:instrText %s xml:space="preserve"> TOC \h \z \c "Hình" </w:instrText>' % nsdecls("w")))
        r_b._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w")))
        ph = p.add_run("Danh mục hình vẽ tự động theo nhãn Hình (cập nhật tự động trong Microsoft Word).")
        force_times_new_roman(ph, 12, italic=True, color=MUTED)
        r_e = p.add_run()
        r_e._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w")))

    def add_chapter_title(self, text: str, page_break: bool = True):
        """Major heading: Times New Roman 14pt, Bold, Centered, BLACK."""
        if page_break:
            self.doc.add_page_break()
        h = self.doc.add_heading(level=1)
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        h.paragraph_format.space_before = Pt(6)
        h.paragraph_format.space_after = Pt(12)
        h.paragraph_format.line_spacing = 1.3
        force_times_new_roman(h.add_run(text), 14, bold=True, color=BLACK)
        return h

    def add_h2(self, text: str):
        """Section 1.1, 2.1... Times New Roman 13pt, Bold, Left, BLACK."""
        h = self.doc.add_heading(level=2)
        h.alignment = WD_ALIGN_PARAGRAPH.LEFT
        h.paragraph_format.space_before = Pt(10)
        h.paragraph_format.space_after = Pt(5)
        h.paragraph_format.line_spacing = 1.3
        h.paragraph_format.keep_with_next = True
        force_times_new_roman(h.add_run(text), 13, bold=True, color=BLACK)
        return h

    def add_h3(self, text: str):
        """Subsection 4.5.1, 4.5.2, 4.5.3...: Times New Roman 13pt, Bold Italic, Left, BLACK."""
        h = self.doc.add_heading(level=3)
        h.alignment = WD_ALIGN_PARAGRAPH.LEFT
        h.paragraph_format.space_before = Pt(8)
        h.paragraph_format.space_after = Pt(4)
        h.paragraph_format.line_spacing = 1.3
        h.paragraph_format.keep_with_next = True
        force_times_new_roman(h.add_run(text), 13, bold=True, italic=True, color=BLACK)
        return h

    def add_subhead(self, text: str):
        """In-text bold subheader (keeps TOC clean like 3 levels in teacher PDF)."""
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.3
        p.paragraph_format.keep_with_next = True
        force_times_new_roman(p.add_run(text), 13, bold=True, italic=False, color=BLACK)
        return p

    def add_blank_line(self):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.3
        force_times_new_roman(p.add_run(""), 13)
        return p

    def add_body(self, text: str, bold_prefix: str = "", italic: bool = False):
        """Body text: Times New Roman 13pt, Regular, line_spacing 1.3, Justified."""
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.3
        if bold_prefix:
            force_times_new_roman(p.add_run(bold_prefix), 13, bold=True)
        force_times_new_roman(p.add_run(text), 13, bold=False, italic=italic)
        return p

    def add_bullet(self, bold_prefix: str, text: str):
        p = self.doc.add_paragraph(style="List Bullet")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.3
        if bold_prefix:
            force_times_new_roman(p.add_run(bold_prefix), 13, bold=True)
        force_times_new_roman(p.add_run(text), 13, bold=False)
        return p

    def add_omml_formula(self, mathml_inner: str, equation_tag: str = ""):
        """Convert MathML to native Microsoft Word OMML (<m:oMathPara><m:oMath>...</m:oMath></m:oMathPara>)."""
        assert _MML_XSLT is not None, "MML2OMML.XSL not found"
        mml_str = f'<math xmlns="http://www.w3.org/1998/Math/MathML">{mathml_inner}</math>'
        omath = _MML_XSLT(etree.fromstring(mml_str)).getroot()

        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.3

        omath_para = OxmlElement("m:oMathPara")
        omath_para.append(omath)
        p._p.append(omath_para)

        if equation_tag:
            force_times_new_roman(p.add_run(f"     ({equation_tag})"), 13, italic=False)
        return p

    def add_caption_hinh(self, title: str):
        """Word native SEQ 'Hình' caption so Word auto-populates DANH MỤC HÌNH VẼ."""
        self.fig_count += 1
        cp = self.doc.add_paragraph(style="Caption")
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_before = Pt(3)
        cp.paragraph_format.space_after = Pt(10)
        cp.paragraph_format.line_spacing = 1.3
        force_times_new_roman(cp.add_run("Hình "), 13, italic=True, color=BLACK)
        fld = parse_xml(
            f'<w:fldSimple {nsdecls("w")} w:instr=" SEQ Hình \\* ARABIC ">'
            f'<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
            f'<w:i/><w:sz w:val="26"/><w:szCs w:val="26"/></w:rPr><w:t>{self.fig_count}</w:t></w:r>'
            f'</w:fldSimple>'
        )
        cp._p.append(fld)
        force_times_new_roman(cp.add_run(f". {title}"), 13, italic=True, color=BLACK)

    def add_figure(self, img_path: Path, title: str, width_in: float = 5.9):
        assert img_path.exists(), f"Missing image: {img_path}"
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(img_path), width=Inches(width_in))
        self.add_caption_hinh(title)

    def add_before_after_pair(self, title: str, before_img: Path, after_img: Path):
        self.add_side_by_side_pair(
            title,
            "TRƯỚC KHI SỬA (BEFORE)", "FEE2E2", RED, before_img,
            "SAU KHI SỬA (AFTER — ĐÃ XÁC MINH)", "DCFCE7", GREEN, after_img,
        )

    def add_side_by_side_pair(self, title: str, left_lbl: str, left_bg: str, left_col: RGBColor, left_img: Path,
                              right_lbl: str, right_bg: str, right_col: RGBColor, right_img: Path, img_width_in: float = 2.95):
        assert left_img.exists() and right_img.exists(), f"Missing image pair: {left_img}, {right_img}"
        tbl = self.doc.add_table(rows=2, cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(tbl)
        for idx, (txt, bg, col) in enumerate([(left_lbl, left_bg, left_col), (right_lbl, right_bg, right_col)]):
            c = tbl.cell(0, idx)
            c.width = Inches(3.15)
            set_cell_shading(c, bg)
            set_cell_margins(c, 55, 55, 70, 70)
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.line_spacing = 1.2
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.keep_with_next = True
            force_times_new_roman(p.add_run(txt), 11, bold=True, color=col)
        for idx, img in enumerate([left_img, right_img]):
            c = tbl.cell(1, idx)
            c.width = Inches(3.15)
            set_cell_margins(c, 60, 60, 60, 60)
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(str(img), width=Inches(img_width_in))
        for r in tbl.rows:
            r._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        self.add_caption_hinh(title)

    def add_table(self, title: str, headers: list[str], rows: list[list[str]], col_widths_in: list[float], font_pt: float = 11.0):
        self.tbl_count += 1
        cp = self.doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.LEFT
        cp.paragraph_format.space_before = Pt(8)
        cp.paragraph_format.space_after = Pt(4)
        cp.paragraph_format.line_spacing = 1.3
        cp.paragraph_format.keep_with_next = True
        force_times_new_roman(cp.add_run(f"Bảng {self.tbl_count}. {title}"), 13, bold=True)

        tbl = self.doc.add_table(rows=len(rows) + 1, cols=len(headers))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(tbl)

        hdr_row = tbl.rows[0]
        hdr_row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        hdr_row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for i, h in enumerate(headers):
            c = hdr_row.cells[i]
            c.width = Inches(col_widths_in[i])
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(c, "0F3D66")
            set_cell_margins(c, 60, 60, 75, 75)
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            force_times_new_roman(p.add_run(h), font_pt, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))

        for r_idx, row_vals in enumerate(rows):
            row = tbl.rows[r_idx + 1]
            row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
            for c_idx, val in enumerate(row_vals):
                c = row.cells[c_idx]
                c.width = Inches(col_widths_in[c_idx])
                c.vertical_alignment = WD_ALIGN_VERTICAL.TOP
                set_cell_shading(c, bg)
                set_cell_margins(c, 50, 50, 70, 70)
                p = c.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.15
                txt = str(val)
                upper = txt.strip().upper()
                col = GREEN if upper in ("PASS", "PASSED", "VERIFIED", "MODEL CHÍNH") else (RED if upper in ("FAIL", "FAILED", "NOT RUN") else BLACK)
                force_times_new_roman(p.add_run(txt), font_pt, bold=(c_idx == 0 or col != BLACK), color=col)

        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(4)

    def add_code_block(self, source_label: str, code_text: str):
        """Appendix code: Times New Roman 12pt, Regular, line_spacing 1.3, LEFT-aligned with preserved indentation."""
        p_lbl = self.doc.add_paragraph()
        p_lbl.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_lbl.paragraph_format.space_before = Pt(10)
        p_lbl.paragraph_format.space_after = Pt(4)
        p_lbl.paragraph_format.line_spacing = 1.3
        p_lbl.paragraph_format.keep_with_next = True
        force_times_new_roman(p_lbl.add_run(source_label), 13, bold=True)

        tbl = self.doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = tbl.cell(0, 0)
        cell.width = Inches(6.3)
        set_cell_shading(cell, "F8FAFC")
        set_cell_margins(cell, 90, 90, 120, 120)
        set_table_borders(tbl, color="CBD5E1", top_bottom="CBD5E1")

        # Keep clean line-by-line paragraphs inside box so Word wraps/paginates gracefully and never justifies spaces
        lines = code_text.splitlines()
        for idx, ln in enumerate(lines):
            p = cell.paragraphs[0] if idx == 0 else cell.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.3
            lead = len(ln) - len(ln.lstrip(" "))
            formatted_ln = ("\u00A0" * lead) + ln.lstrip(" ")
            force_times_new_roman(p.add_run(formatted_ln if formatted_ln else " "), 12, bold=False, color=BLACK)

    def build_all(self):
        # 1. Cover Page (Section 0)
        self.add_cover_page()

        # 2. Front Matter (Section 1: MỤC LỤC -> DANH MỤC HÌNH VẼ, Roman i, ii)
        self.start_front_matter_section()
        self.add_front_title("MỤC LỤC", page_break=False)
        self.add_toc_field()

        self.add_front_title("DANH MỤC HÌNH VẼ", page_break=True)
        self.add_tof_field()

        # 3. MỞ ĐẦU (Section 2: Roman iii..., Header 'Dự án chuyên ngành' starts)
        self.start_mo_dau_section()
        self.add_chapter_title("MỞ ĐẦU", page_break=False)
        # Exact 2 blank lines required by DUT IT template before body text
        self.add_blank_line()
        self.add_blank_line()

        self.add_body(
            "Xây dựng nền tảng bệnh viện số tích hợp trí tuệ nhân tạo MedVision AI Platform nhằm giải quyết triệt để bài toán quy trình khám chữa bệnh rời rạc giữa các phòng ban, dữ liệu bệnh nhân phân tán và áp lực đọc phim X-quang lồng ngực tại cơ sở y tế. Hệ thống chuẩn hóa chuỗi nghiệp vụ khép kín từ Tiếp đón, Khám lâm sàng, Xét nghiệm, Chẩn đoán hình ảnh, Viện phí, Kho dược đến Điều trị nội trú và Cổng Bệnh nhân, đồng thời cung cấp mô-đun sàng lọc 14 bất thường X-quang ngực kèm bản đồ nhiệt giải thích Grad-CAM hỗ trợ bác sĩ nhưng vẫn bảo toàn quyền thẩm định lâm sàng độc lập.",
            bold_prefix="Mục đích thực hiện đề tài: ",
        )
        self.add_body(
            "Về phân hệ Web Bệnh viện số, đề tài hướng tới thiết kế và triển khai ứng dụng đa vai trò theo kiến trúc 4 tầng (React 19.3, FastAPI 0.141.1, PostgreSQL 18.6, Redis 8.2.9 và Celery), áp dụng phân quyền RBAC 10 vai trò / 35 quyền trên 65 bảng dữ liệu, chuẩn hóa nhận ảnh y khoa DICOM, cô lập dữ liệu cá nhân người bệnh (Anti-IDOR 404) và tách biệt bảng kết quả AI (ai_results) khỏi bảng thẩm định bác sĩ (doctor_reviews). Về phân hệ Trí tuệ Nhân tạo, đề tài tập trung tiền xử lý bộ dữ liệu VinDr-CXR (15.000 ảnh DICOM gốc còn 14.958 ảnh sạch) kết hợp pretrain miền X-quang CheXpert (181.274 ảnh frontal), thực nghiệm có kiểm soát qua các thế hệ V1 đến V4 E2 và đánh giá toàn diện bằng 4 tầng kiểm thử Pytest, TypeScript/Vite, Selenium WebDriver và Artillery.",
            bold_prefix="Mục tiêu đề tài: ",
        )
        self.add_body(
            "Đối tượng nghiên cứu gồm quy trình vận hành bệnh viện 10 vai trò, định dạng ảnh y khoa DICOM, mạng nơ-ron tích chập đa nhãn DenseNet121, mô-đun chú ý CBAM, hàm mất mát Asymmetric Loss kết hợp Effective Number Weighting và kỹ thuật giải thích Grad-CAM. Về phạm vi kỹ thuật, phần Web vận hành hoàn chỉnh trên Docker Compose 7 container tích hợp dịch vụ AI Vision; phân hệ hỗ trợ lâm sàng Hermes giao tiếp qua hợp đồng HermesAdapter (chế độ mô phỏng DevelopmentHermesAdapter, clinic_use_allowed = false); mô hình AI được đánh giá định lượng trên tập VinDr-CXR ở mức nguyên mẫu nghiên cứu hỗ trợ chẩn đoán.",
            bold_prefix="Phạm vi và đối tượng nghiên cứu: ",
        )
        self.add_body(
            "Nhóm áp dụng ba phương pháp xuyên suốt: (1) Phân tích đặc tả hệ thống chuẩn qua sơ đồ Use Case (UC-01 đến UC-20), Activity Diagram, Sequence Diagram, ERD 65 bảng và ma trận RBAC; (2) Thực nghiệm đối chứng có kiểm soát (Controlled Ablation) trên phân chia VinDr-CXR không chồng lấp (11.966 train / 2.992 validation) kết hợp kiểm tra Export Parity trên 94 ảnh; và (3) Kiểm thử dựa trên yêu cầu thông qua Ma trận truy vết RTM ánh xạ 28 FR tới 94 Test Cases, 40 bài test Pytest, 21 kịch bản Selenium và 4 kịch bản tải Artillery.",
            bold_prefix="Phương pháp nghiên cứu: ",
        )
        self.add_body(
            "Ngoài Trang bìa, Mục lục, Danh mục hình vẽ và Mở đầu, báo cáo được tổ chức thành 5 chương nội dung chính: Phần 1 trình bày Tổng quan đề tài; Phần 2 trình bày Cơ sở lý thuyết; Phần 3 trình bày Thuật toán triển khai; Phần 4 trình bày Chương trình và kết quả thực nghiệm trên cả Web lẫn AI; Phần 5 nêu Kết luận và hướng phát triển tiếp theo; cuối cùng là Tài liệu tham khảo và Phụ lục mã nguồn.",
            bold_prefix="Cấu trúc của đồ án: ",
        )

        # 4. MAIN BODY (Section 3: Arabic 1, 2, 3..., Header continues)
        self.start_main_body_section()

        # ================= 1. TỔNG QUAN ĐỀ TÀI =================
        self.add_chapter_title("1. TỔNG QUAN ĐỀ TÀI", page_break=False)
        self.add_h2("1.1. Bối cảnh và bài toán nghiệp vụ bệnh viện")
        self.add_body(
            "Thực tiễn vận hành tại nhiều cơ sở khám chữa bệnh tuyến vừa và cơ sở cho thấy ba nút thắt lớn về công nghệ thông tin và chuyên môn lâm sàng. Thứ nhất, quy trình liên phòng ban từ khâu Tiếp đón, Phòng khám, Xét nghiệm (LAB), Chẩn đoán hình ảnh (CĐHA), Thu ngân, Kho dược đến khu điều trị Nội trú thường rời rạc, làm phát sinh thất lạc y lệnh hoặc cấp phát nhầm khi bệnh nhân chưa hoàn tất thanh toán. Thứ hai, áp lực đọc phim X-quang lồng ngực lớn khiến bác sĩ dễ bỏ sót các bất thường có tỷ lệ xuất hiện thấp (như Pneumothorax hay Atelectasis), trong khi định dạng ảnh y khoa DICOM (uint16, phân biệt MONOCHROME1/MONOCHROME2) không thể đưa trực tiếp vào các mô hình thị giác thông thường. Thứ ba, dữ liệu bệnh án nhạy cảm đòi hỏi cơ chế phân quyền theo vai trò nghiêm ngặt và tách biệt hoàn toàn giữa kết quả gợi ý AI với kết luận có trách nhiệm pháp lý của bác sĩ."
        )
        self.add_body(
            "Nhằm giải quyết đồng bộ ba vấn đề nêu trên, Nhóm 2 (Lớp 23T_Nhat1) phát triển hệ thống MedVision AI Platform kết hợp nền tảng Web bệnh viện số đa vai trò với mô hình học sâu hỗ trợ phát hiện 14 bất thường X-quang ngực kèm bản đồ giải thích vùng chú ý Grad-CAM."
        )

        self.add_h2("1.2. Kiến trúc liên thông Web Platform và Mô hình AI")
        self.add_body(
            "Hệ thống được thiết kế theo cấu trúc hai phân hệ phối hợp chặt chẽ nhưng tách lớp rõ ràng về trách nhiệm kỹ thuật. Phân hệ Web Platform đảm nhiệm toàn bộ 10 không gian làm việc nghiệp vụ, quản lý vòng đời lượt khám qua máy trạng thái 22 trạng thái, cung cấp Cổng Bệnh nhân (hỗ trợ đăng nhập bằng username, email hoặc số điện thoại chuẩn hóa; chống truy cập chéo Anti-IDOR 404), trình xem ảnh DICOM phía client qua Cornerstone3D và hàng đợi xử lý bất đồng bộ bằng Celery kết hợp Redis."
        )
        self.add_body(
            "Phân hệ Mô hình Trí tuệ Nhân tạo phụ trách tiền xử lý ảnh DICOM chuẩn 16-bit về tensor 384×384, suy luận 14 xác suất bệnh lý bằng mô hình DenseNet121 V4 E2 và tạo bản đồ nhiệt Grad-CAM cùng khung bao tham khảo. Đối với phân hệ suy luận lâm sàng Hermes, phần Web giao tiếp thông qua lớp adapter chuẩn hóa (HermesAdapter); trong cấu hình kiểm định hiện tại, runtime vận hành bằng DevelopmentHermesAdapter ở chế độ mô phỏng (clinic_use_allowed = false) và luôn lưu kết quả AI ở bảng ai_results tách biệt khỏi bảng đánh giá của bác sĩ doctor_reviews."
        )

        self.add_h2("1.3. Phân tích 10 vai trò hệ thống và ma trận phân quyền")
        self.add_body(
            "Đối chiếu trực tiếp từ mã nguồn khởi tạo phân quyền (backend/app/modules/auth/seed.py), hệ thống phân tách chính xác 10 vai trò nghiệp vụ dựa trên tập 35 quyền truy cập đơn lẻ (ROLE_GRANTS). Bảng 1 tổng hợp phạm vi làm việc, số lượng quyền thực tế và nhiệm vụ của từng vai trò."
        )
        roles_tbl = [
            ["PATIENT", "4", "/patient/today, /visits, /studies, /reports", "Đăng nhập username/email/SĐT, đổi MK lần đầu, xem STT, lịch sử khám, đơn thuốc, ảnh DICOM và báo cáo đã phát hành (Anti-IDOR 404)."],
            ["RECEPTIONIST", "6", "/reception, /patients, /queue", "Tiếp đón 7 bước, kiểm tra trùng CCCD/SĐT, tra cứu che số CCCD, tạo Encounter và phát hành phiếu STT."],
            ["STAFF", "3", "/staff/dashboard, /reception/patients, /queue", "Nhân viên Hướng dẫn / Điều phối sảnh (Chỉ đọc): xem sơ đồ Tầng/Khoa/Phòng, tra cứu BN che CCCD và xem hàng đợi chỉ đường người bệnh."],
            ["DOCTOR", "16", "/doctor/queue, /encounters/:id, /studies/:id", "Gọi khám, nhập sinh hiệu & tự tính BMI, chạy CDS gợi ý, chỉ định CLS, ký DoctorReview độc lập AIResult, kê đơn, chỉ định nhập viện."],
            ["LAB_STAFF", "6", "/lab/queue", "Thực hiện xét nghiệm 2 bước: Lọc danh mục/trạng thái -> Nhập bảng chỉ số 5 cột có Auto-Flag, đính kèm PDF/ảnh."],
            ["IMAGING_STAFF", "13", "/imaging/queue, /staff/studies/:id/setup", "Nhận y lệnh CĐHA, tạo Study, nhập lâm sàng trước chụp, tải tệp DICOM (.dcm), ingest metadata bất biến, kích hoạt AI Vision & Hermes Mock."],
            ["CASHIER", "4", "/cashier/queue", "Kiểm tra hóa đơn chi tiết (khám + CLS + thuốc), gọi số riêng quầy thu ngân (BILLING), thu tiền mặt / VietQR, mở khóa cấp phát thuốc."],
            ["PHARMACIST", "3", "/pharmacy/queue", "Tiếp nhận đơn thuốc đã thanh toán PAID, đối chiếu từng thuốc, chặn xuất nếu chưa PAID, xác nhận xuất kho DISPENSED."],
            ["INPATIENT_STAFF", "6", "/inpatient/admissions", "Tiếp nhận yêu cầu nhập viện, xếp giường trống (OCCUPIED), điều chuyển giường, hoàn tất xuất viện và giải phóng giường (AVAILABLE)."],
            ["ADMIN", "3", "/admin, /users, /roles, /hospital, /audit, /ai-jobs", "Quản trị tài khoản 10 Role, danh mục 35 quyền, cấu hình Tầng/Khoa/Phòng/Giường/Dịch vụ, giám sát AI Jobs & Audit Log bất biến (cô lập lâm sàng)."],
        ]
        self.add_table("Danh mục 10 Vai trò, số quyền thực tế và không gian làm việc", ["Role", "Quyền", "Workspace / Route", "Nhiệm vụ cốt lõi trong luồng bệnh viện"], roles_tbl, [1.1, 0.55, 1.85, 2.8], font_pt=9.5)

        self.add_h2("1.4. Các chức năng trọng tâm đã hoàn thiện")
        self.add_bullet("1. Nền tảng Web & Cơ sở dữ liệu đồng bộ: ", "Xây dựng hoàn chỉnh trên React 19.3.0 / Vite 8.1.0 / MUI 9.4.0, FastAPI 0.141.1 (Python 3.13.15) và PostgreSQL 18.6 (pgvector 0.8.6) với 65 bảng quan hệ và máy trạng thái 22 trạng thái lượt khám không cho phép bỏ bước.")
        self.add_bullet("2. Quy trình bệnh viện khép kín & Tối ưu thực tế: ", "Hoàn thiện 10 không gian vai trò cùng các cải tiến quan trọng: đăng nhập SĐT chuẩn hóa 0/+84, dung sai đồng hồ JWT leeway = 5s, tối ưu Bulk SQL giảm độ trễ /hospital/departments gấp 4.76 lần, quy trình xét nghiệm 2 bước khóa Unit/Ref và Auto-Flag, khắc phục tương phản Login và lỗi cắt chữ mã STT.")
        self.add_bullet("3. Chuỗi mô hình AI V1 đến V4 E2 kèm Grad-CAM: ", "Hoàn tất huấn luyện có kiểm soát trên VinDr-CXR (14.958 ảnh sạch) và CheXpert (181.274 ảnh frontal), nâng Macro PR-AUC lên 60.62% ở V4 E2 và tích hợp bản đồ nhiệt Grad-CAM trực quan hóa tổn thương theo thời gian thực.")

        # ================= 2. CƠ SỞ LÝ THUYẾT =================
        self.add_chapter_title("2. CƠ SỞ LÝ THUYẾT", page_break=True)
        self.add_h2("2.1. Ý tưởng")
        self.add_body(
            "Ý tưởng cốt lõi của đề tài là hợp nhất một hệ thống quản lý bệnh viện số khép kín hướng người bệnh với một động cơ học sâu phân tích X-quang lồng ngực có khả năng giải thích, nhưng luôn giữ vững hàng rào kiểm soát an toàn giữa hỗ trợ tự động và thẩm quyền chuyên môn:"
        )
        self.add_bullet("Một dòng dữ liệu xuyên suốt xoay quanh Encounter: ", "Mọi thao tác lâm sàng, cận lâm sàng, thu ngân, xuất thuốc và nội trú đều gắn với hồ sơ lượt khám trung tâm được giám sát bởi máy trạng thái đơn hướng và ghi vết Audit Log bất biến.")
        self.add_bullet("Chuyển giao tri thức miền X-quang và học mất cân bằng có kiểm soát: ", "Thay vì huấn luyện thuần từ trọng số ảnh tự nhiên ImageNet (V1) hoặc bổ sung attention CBAM (V2) vốn chưa giải quyết được độ lệch miền ảnh y khoa, nhóm chuyển sang pretrain trên 181.274 ảnh X-quang CheXpert (V3) rồi kết hợp Asymmetric Loss với trọng số Effective Number (V4 E2) để nâng độ nhạy cho các bệnh lý hiếm gặp.")
        self.add_bullet("AI giải thích minh bạch qua Grad-CAM: ", "Bên cạnh 14 điểm xác suất độc lập, mô hình chiếu ngược gradient về tầng đặc trưng cuối cùng (features.norm5) để tạo bản đồ nhiệt trực quan và khung bao tham chiếu, giúp bác sĩ kiểm chứng nhanh vùng tổn thương trước khi tự ghi nhận DoctorReview.")

        self.add_h2("2.2. Cơ sở lý thuyết")
        self.add_subhead("2.2.1. Kiến trúc Web 4 tầng và hàng đợi tác vụ bất đồng bộ")
        self.add_body(
            "Hệ thống Web áp dụng kiến trúc phân tầng mô-đun hóa: Presentation Tier sử dụng React 19.3, TypeScript 7.0 và MUI 9.4 cùng thư viện Cornerstone3D hiển thị trực tiếp ảnh y khoa DICOM 16-bit trên trình duyệt mà không ép mất dải xám; Application/API Tier vận hành trên FastAPI 0.141.1 bất đồng bộ với SQLAlchemy 2.0 AsyncSession, Pydantic v2 và hệ thống Celery Worker qua Redis Broker để giải phóng luồng HTTP khỏi các tác vụ nặng; Data Tier sử dụng PostgreSQL 18.6 + pgvector 0.8.6 lưu trữ 65 bảng quan hệ với giao dịch nguyên tử cho thu ngân và cấp giường; cuối cùng là Boundary Tier kết nối dịch vụ AI Vision và giao thức HermesAdapter."
        )

        self.add_subhead("2.2.2. Bảo mật xác thực Argon2, JWT HS256, RBAC 35 quyền và Anti-IDOR")
        self.add_body(
            "Mật khẩu được băm bằng thuật toán Argon2 (argon2-cffi) nhằm kháng tấn công vét cạn trên phần cứng GPU/ASIC. Phiên làm việc dùng JWT ký bằng HS256 kèm refresh token xoay vòng theo session_id và dung sai lệch đồng hồ leeway = 5 giây để chống lỗi sai lệch xung nhịp container. Hệ thống phân quyền RBAC kiểm tra 35 quyền đơn lẻ qua dependency tầng API; riêng đối với người bệnh (PATIENT), truy vấn Cổng Bệnh nhân luôn lọc theo owner và trả HTTP 404 Not Found khi truy cập trái phép (Anti-IDOR), kết hợp bộ đếm Redis Rate-Limit chặn brute-force đăng nhập bằng mã HTTP 429 khi vượt 10 lần sai trong 15 phút."
        )

        self.add_subhead("2.2.3. Chuẩn ảnh y khoa DICOM và chuẩn hóa phân vị bền vững")
        self.add_body(
            "Ảnh X-quang chuẩn DICOM (.dcm) lưu ma trận cường độ xám độ sâu 10–16 bit (uint16) kèm các thẻ siêu dữ liệu như PhotometricInterpretation. Với ảnh mã hóa MONOCHROME1 (pixel lớn biểu diễn màu tối), thuật toán bắt buộc đảo chiều cường độ sáng tối trước khi xử lý. Nhằm loại bỏ nhiễu viền hoặc ký tự đánh dấu cực sáng (chữ chì L/R), cường độ pixel được cắt theo cặp phân vị bền vững 0.5% và 99.5%, co về kích thước chuẩn 384×384 bằng nội suy vùng INTER_AREA rồi chuẩn hóa theo trung bình và độ lệch chuẩn của ImageNet."
        )

        self.add_subhead("2.2.4. Mạng nơ-ron DenseNet121, mô-đun CBAM và bài toán đa nhãn")
        self.add_body(
            "Mạng DenseNet121 kết nối trực tiếp đầu ra của mọi tầng trước tới tầng sau trong cùng một Dense Block, giúp tái sử dụng cả đặc trưng biên chi tiết lẫn cấu trúc giải phẫu lớn với dung lượng trọng số nhỏ gọn (~80.68 MB). Ở tầng phân loại cuối, mạng xuất 14 giá trị logit độc lập và áp dụng hàm Sigmoid cho từng lớp c ∈ {0, ..., 13} phục vụ bài toán đa nhãn không loại trừ lẫn nhau:"
        )
        self.add_omml_formula(
            "<msub><mi>x</mi><mi>ℓ</mi></msub><mo>=</mo><msub><mi>H</mi><mi>ℓ</mi></msub>"
            "<mfenced><mrow><msub><mi>x</mi><mn>0</mn></msub><mo>,</mo><msub><mi>x</mi><mn>1</mn></msub><mo>,</mo><mo>…</mo><mo>,</mo><msub><mi>x</mi><mrow><mi>ℓ</mi><mo>-</mo><mn>1</mn></mrow></msub></mrow></mfenced>"
            "<mo>,</mo><mspace width=\"1.5em\"/>"
            "<msub><mi>p</mi><mi>c</mi></msub><mo>=</mo><mi>σ</mi><mfenced><msub><mi>z</mi><mi>c</mi></msub></mfenced><mo>=</mo>"
            "<mfrac><mn>1</mn><mrow><mn>1</mn><mo>+</mo><msup><mi>e</mi><mrow><mo>-</mo><msub><mi>z</mi><mi>c</mi></msub></mrow></msup></mrow></mfrac>",
            "2.1",
        )
        self.add_body(
            "Ở phiên bản V2, nhóm thử nghiệm chèn khối CBAM (Convolutional Block Attention Module) gồm nhánh Channel Attention (AvgPool + MaxPool qua MLP dùng chung) và Spatial Attention (tích chập 7×7) sau backbone. Kết quả đối chứng cho thấy CBAM chưa tạo cải thiện ổn định trên các lớp thiểu số so với chiến lược pretrain cùng miền X-quang kết hợp hàm mất mát chuyên biệt."
        )

        self.add_subhead("2.2.5. Học mất cân bằng: Asymmetric Loss và Effective Number Weighting")
        self.add_body(
            "Do tỷ lệ ảnh âm tính trong VinDr-CXR lên tới 70.71% và một số tổn thương hiếm chỉ có khoảng 12 ca dương tính trên tập kiểm chứng, V3 và V4 sử dụng Asymmetric Loss (ASL) với cơ chế dịch xác suất âm tính nhằm triệt tiêu gradient dư thừa từ hàng loạt vùng nền dễ phân loại (γ⁺ = 1, γ⁻ = 4, m = 0.05). Đến V4 E2, hàm mất mát được kết hợp thêm trọng số Effective Number (Cui et al., 2019) với hệ số làm mượt β = 0.99 theo số lượng mẫu dương từng lớp:"
        )
        self.add_omml_formula(
            "<msub><mi>E</mi><msub><mi>n</mi><mi>c</mi></msub></msub><mo>=</mo>"
            "<mfrac><mrow><mn>1</mn><mo>-</mo><msup><mi>β</mi><msub><mi>n</mi><mi>c</mi></msub></msup></mrow><mrow><mn>1</mn><mo>-</mo><mi>β</mi></mrow></mfrac>"
            "<mo>,</mo><mspace width=\"1.5em\"/>"
            "<msub><mi>w</mi><mi>c</mi></msub><mo>=</mo>"
            "<mfrac><mrow><mn>1</mn><mo>-</mo><mi>β</mi></mrow><mrow><mn>1</mn><mo>-</mo><msup><mi>β</mi><msub><mi>n</mi><mi>c</mi></msub></msup></mrow></mfrac>"
            "<mo>,</mo><mspace width=\"1em\"/>"
            "<mi>β</mi><mo>=</mo><mn>0.99</mn>",
            "2.2",
        )

        self.add_subhead("2.2.6. Giải thích mô hình bằng Grad-CAM và các chỉ số đánh giá đa nhãn")
        self.add_body(
            "Grad-CAM xác định tầm quan trọng của mỗi kênh đặc trưng tại tầng cuối features.norm5 bằng cách lấy trung bình toàn cục gradient của logit lớp mục tiêu trên kích thước không gian H × W, sau đó lấy phần dương qua ReLU để dựng bản đồ giải thích vùng tổn thương:"
        )
        self.add_omml_formula(
            "<msubsup><mi>α</mi><mi>k</mi><mi>c</mi></msubsup><mo>=</mo><mfrac><mn>1</mn><mi>Z</mi></mfrac>"
            "<munderover><mo>∑</mo><mrow><mi>i</mi><mo>=</mo><mn>1</mn></mrow><mi>H</mi></munderover>"
            "<munderover><mo>∑</mo><mrow><mi>j</mi><mo>=</mo><mn>1</mn></mrow><mi>W</mi></munderover>"
            "<mfrac><mrow><mo>∂</mo><msup><mi>y</mi><mi>c</mi></msup></mrow><mrow><mo>∂</mo><msubsup><mi>A</mi><mrow><mi>i</mi><mi>j</mi></mrow><mi>k</mi></msubsup></mrow></mfrac>"
            "<mo>,</mo><mspace width=\"1.5em\"/>"
            "<msubsup><mi>L</mi><mtext>Grad-CAM</mtext><mi>c</mi></msubsup><mo>=</mo><mtext>ReLU</mtext>"
            "<mfenced><mrow><munder><mo>∑</mo><mi>k</mi></munder><msubsup><mi>α</mi><mi>k</mi><mi>c</mi></msubsup><msup><mi>A</mi><mi>k</mi></msup></mrow></mfenced>",
            "2.3",
        )
        self.add_body(
            "Để đánh giá khách quan trong điều kiện mất cân bằng lớp, báo cáo ưu tiên Macro PR-AUC (trọng số 1/14 ngang bằng nhau cho mọi bệnh lý) và Macro F1; kết hợp Micro PR-AUC, Macro/Micro ROC-AUC, Brier Score và ECE (10 bins) đánh giá sai số hiệu chuẩn xác suất; cùng Pointing Accuracy và IoU Proxy đo mức độ trùng khớp của điểm nóng Grad-CAM với hộp bao tham chiếu của bác sĩ."
        )

        # ================= 3. THUẬT TOÁN TRIỂN KHAI =================
        self.add_chapter_title("3. THUẬT TOÁN TRIỂN KHAI", page_break=True)
        self.add_h2("3.1. Phát biểu bài toán")
        self.add_body("MedVision AI Platform giải quyết song song hai bài toán có ràng buộc chặt chẽ về an toàn y khoa:")
        self.add_subhead("3.1.1. Bài toán 1: Điều phối Lượt khám và Kiểm soát Quyền Bệnh viện số")
        self.add_bullet("Đầu vào (Input): ", "Thông tin xác thực người dùng (identity dạng email, username hoặc SĐT chuẩn hóa 0/+84 và mật khẩu), hồ sơ tiếp đón (Họ tên, ngày sinh, CCCD, SĐT, mã BHYT, mức độ ưu tiên ROUTINE/URGENT/EMERGENCY) và chuỗi yêu cầu thao tác HTTP từ 10 vai trò (sinh hiệu, chỉ định cận lâm sàng, kết quả XN, tệp DICOM, đơn thuốc, hóa đơn, xếp/chuyển/xuất giường).")
        self.add_bullet("Đầu ra (Output): ", "Chuyển đổi trạng thái hợp lệ trên tập 22 trạng thái Encounter (21 trạng thái chuyển tiếp + COMPLETED) và phiếu STT (WAITING → CALLED → IN_SERVICE → COMPLETED/SKIPPED/TRANSFERRED); phản hồi HTTP nhất quán (200/201 khi hợp lệ; 401/403/404 khi vi phạm RBAC/Anti-IDOR; 409 khi sai quy trình state machine hoặc trùng giường; 422 khi sai validator; 429 khi brute-force) kèm nhật ký AuditLog bất biến.")

        self.add_subhead("3.1.2. Bài toán 2: Phân loại 14 bất thường X-quang ngực và Sinh bản đồ Grad-CAM")
        self.add_bullet("Đầu vào (Input): ", "Một tệp ảnh X-quang ngực đơn khung grayscale ở định dạng DICOM (.dcm/.dicom, uint16, MONOCHROME1 hoặc MONOCHROME2) hoặc ảnh đã chuẩn hóa đầu vào.")
        self.add_bullet("Đầu ra (Output): ", "Tensor chuẩn hóa kích thước [1, 3, 384, 384]; vector 14 xác suất sigmoid thuộc [0, 1]^14; vector nhãn nhị phân thuộc {0, 1}^14 theo bộ ngưỡng class-specific; bản đồ nhiệt Grad-CAM [384, 384] phủ thang màu JET và danh sách khung bao tham chiếu (pseudo-bboxes).")

        self.add_h2("3.2. Thuật toán")
        self.add_subhead("3.2.1. Máy trạng thái Encounter và Hàng đợi phòng khám (state_machine.py)")
        self.add_body(
            "Nhằm triệt tiêu các lỗi nhảy cóc quy trình (chẳng hạn ký phát hành báo cáo trước khi có DoctorReview, xuất thuốc trước khi hóa đơn đạt PAID, hoặc xếp hai bệnh nhân vào cùng một giường), hàm transition_encounter sử dụng đồ thị chuyển trạng thái đơn hướng thông qua bảng băm tập kề TRANSITIONS. Mọi yêu cầu không thỏa mãn target ∈ TRANSITIONS[current] đều lập tức ném DomainError mã 409 Conflict; khi hợp lệ, hệ thống cập nhật đồng thời trạng thái Encounter, ghi bản ghi lịch sử EncounterEvent và chèn AuditLog trong cùng một transaction cơ sở dữ liệu."
        )

        self.add_subhead("3.2.2. Thuật toán chuẩn hóa định danh SĐT và dung sai đồng hồ JWT")
        self.add_body(
            "Tại repository xác thực (auth/repository.py), hàm by_identity thử khớp email/username trước; nếu không thấy sẽ chuẩn hóa số điện thoại bằng cách bỏ khoảng trắng/dấu gạch, đổi tiền tố +84/84 về 0 và truy vấn duy nhất các tài khoản PATIENT đang hoạt động (is_active = True). Hệ thống chỉ cho phép đăng nhập khi tồn tại đúng 1 bản ghi khớp duy nhất nhằm loại trừ rủi ro tranh chấp danh tính. Đồng thời, trong auth/security.py, hàm decode_access cấu hình leeway = timedelta(seconds=5) khi giải mã HS256 để dung hòa dao động xung nhịp giữa các container Docker (~0.5–1.3s), khắc phục hoàn toàn lỗi ImmatureSignatureError giả."
        )

        self.add_subhead("3.2.3. Thuật toán Bulk SQL loại bỏ truy vấn lồng N+1 (hospital/routes.py)")
        self.add_body(
            "Trước khi tối ưu, API GET /api/v1/hospital/departments thực hiện 1 câu truy vấn lấy K khoa rồi lặp qua từng khoa để truy vấn danh sách Room (1 + K truy vấn SQL tuần tự), làm độ trễ trung bình lên tới 331.5 ms và gây tắc nghẽn CPU dưới tải đồng thời. Thuật toán tối ưu thực hiện đúng 2 truy vấn SELECT song song lấy toàn bộ Department và Room đang hoạt động, sau đó ánh xạ trong bộ nhớ theo khóa department_id bằng cấu trúc defaultdict(list) với độ phức tạp O(|V| + |E|), rút ngắn độ trễ trung bình còn 69.6 ms (tăng tốc 4.76 lần)."
        )

        self.add_subhead("3.2.4. Pipeline tiền xử lý DICOM sang Tensor [1, 3, 384, 384]")
        self.add_body(
            "Quy trình đọc và chuẩn hóa ảnh trong AI_model/inference.py bảo đảm đồng nhất tuyệt đối giữa pha huấn luyện và suy luận: (1) Đọc DICOM bằng pydicom và kiểm tra ma trận 2D; (2) Đảo cực tính khi PhotometricInterpretation là MONOCHROME1; (3) Xác định cặp phân vị bền vững mức 0.5% và 99.5%; (4) Cắt biên đưa về [0, 1]; (5) Co ảnh về 384×384 bằng nội suy cv2.INTER_AREA và chuyển uint8; (6) Nhân bản 3 kênh rồi chuẩn hóa theo thông số ImageNet (μ = [0.485, 0.456, 0.406], σ = [0.229, 0.224, 0.225]):"
        )
        self.add_omml_formula(
            "<msub><mi>I</mi><mtext>norm</mtext></msub><mo>=</mo>"
            "<mfrac><mrow><mtext>clip</mtext><mfenced><mi>I</mi><msub><mi>p</mi><mtext>low</mtext></msub><msub><mi>p</mi><mtext>high</mtext></msub></mfenced><mo>-</mo><msub><mi>p</mi><mtext>low</mtext></msub></mrow>"
            "<mrow><msub><mi>p</mi><mtext>high</mtext></msub><mo>-</mo><msub><mi>p</mi><mtext>low</mtext></msub></mrow></mfrac>"
            "<mo>,</mo><mspace width=\"1.5em\"/>"
            "<msub><mi>X</mi><mi>k</mi></msub><mo>=</mo>"
            "<mfrac><mrow><msub><mi>I</mi><mtext>uint8</mtext></msub><mo>/</mo><mn>255</mn><mo>-</mo><msub><mi>μ</mi><mi>k</mi></msub></mrow>"
            "<msub><mi>σ</mi><mi>k</mi></msub></mfrac>",
            "3.1",
        )

        self.add_subhead("3.2.5. Thuật toán huấn luyện và suy luận V4 E2 (Effective-Number ASL)")
        self.add_body(
            "Mô hình V4 E2 kế thừa trọng số backbone DenseNet121 từ giai đoạn pretrain miền X-quang CheXpert (181.274 ảnh frontal, 12 đầu ra, thay head thành Linear 1024 → 14), sau đó tinh chỉnh trên VinDr-CXR bằng hàm Asymmetric Loss (γ⁺ = 1, γ⁻ = 4, m = 0.05) nhân trọng số Effective Number (β = 0.99). Khi suy luận, quyết định dương tính cho từng bất thường sử dụng vector ngưỡng tối ưu riêng lưu trong thresholds_v4.json:"
        )
        self.add_omml_formula(
            "<msub><mi>ℒ</mi><mtext>V4-E2</mtext></msub><mo>=</mo><mfrac><mn>1</mn><mn>14</mn></mfrac>"
            "<munderover><mo>∑</mo><mrow><mi>c</mi><mo>=</mo><mn>0</mn></mrow><mn>13</mn></munderover>"
            "<mfrac><mrow><mn>1</mn><mo>-</mo><mn>0.99</mn></mrow><mrow><mn>1</mn><mo>-</mo><msup><mn>0.99</mn><msub><mi>n</mi><mi>c</mi></msub></msup></mrow></mfrac>"
            "<mfenced open=\"[\" close=\"]\"><mrow>"
            "<mo>-</mo><msub><mi>y</mi><mi>c</mi></msub><msup><mfenced><mrow><mn>1</mn><mo>-</mo><msub><mi>p</mi><mi>c</mi></msub></mrow></mfenced><msub><mi>γ</mi><mo>+</mo></msub></msup><mtext>log</mtext><mfenced><msub><mi>p</mi><mi>c</mi></msub></mfenced>"
            "<mo>-</mo><mfenced><mrow><mn>1</mn><mo>-</mo><msub><mi>y</mi><mi>c</mi></msub></mrow></mfenced><msubsup><mi>p</mi><mrow><mi>m</mi><mo>,</mo><mi>c</mi></mrow><msub><mi>γ</mi><mo>-</mo></msub></msubsup><mtext>log</mtext><mfenced><mrow><mn>1</mn><mo>-</mo><msub><mi>p</mi><mrow><mi>m</mi><mo>,</mo><mi>c</mi></mrow></msub></mrow></mfenced>"
            "</mrow></mfenced>",
            "3.2",
        )

        self.add_subhead("3.2.6. Thuật toán Grad-CAM và tách thành phần liên thông Pseudo-BBox")
        self.add_body(
            "Hàm generate_gradcam_for_class gắn forward hook vào tầng model.features.norm5 (feature map 1024×12×12 ứng với đầu vào 384×384) và dùng tensor.register_hook bắt gradient ngược khi gọi logits[0, class_index].backward(). Bản đồ kích hoạt thô sau ReLU được nội suy song tuyến tính (bilinear) lên 384×384, chuẩn hóa Min-Max về [0, 1] và phủ thang màu COLORMAP_JET (0.6·ảnh gốc + 0.4·bản đồ nhiệt). Sau đó extract_pseudo_bboxes_from_cam cắt ngưỡng nhị phân cam ≥ 0.5 và chạy cv2.connectedComponentsWithStats (8-connectivity), giữ lại các thành phần liên thông có diện tích tối thiểu 1% ảnh."
        )

        self.add_subhead("3.2.7. Mô hình hóa và phân tích kiến trúc, hành vi và dữ liệu hệ thống (PTTK)")
        self.add_body(
            "Để chuyển tải thuật toán và luồng điều phối thành thiết kế kỹ thuật tường minh, Hình 1 minh họa kiến trúc tổng thể 4 tầng của MedVision AI Platform. Điểm nổi bật của kiến trúc này là ranh giới cô lập ở tầng thứ 4: dịch vụ AI Vision chạy trên container độc lập qua hàng đợi Celery, còn dịch vụ suy luận lâm sàng Hermes kết nối qua giao thức adapter mô phỏng, bảo đảm lỗi mạng hoặc độ trễ AI không làm gián đoạn tác vụ Web cốt lõi."
        )
        self.add_figure(CLEAN_DIAGRAMS / "02-system-architecture.png", "Kiến trúc tổng thể 4 tầng MedVision AI Platform và ranh giới Web / AI Vision / Hermes", 6.0)

        self.add_body(
            "Từ góc độ tương tác người dùng, Hình 2 mô hình hóa sơ đồ Use Case tổng quát gồm 10 tác nhân (Actors) và 20 ca sử dụng chính thức (UC-01 đến UC-20), trải dài từ nhóm tiếp đón, khám chữa bệnh, cận lâm sàng, viện phí – dược, nội trú đến Cổng Bệnh nhân và quản trị hệ thống."
        )
        self.add_figure(CLEAN_DIAGRAMS / "01-use-case-diagram.png", "Sơ đồ Use Case tổng quát toàn hệ thống (10 Actors và 20 Use Case UC-01 đến UC-20)", 6.0)

        self.add_body(
            "Nhằm thực thi kiểm soát truy cập trên 20 Use Case nêu trên, Hình 3 trình bày chi tiết cấu trúc phân quyền RBAC thực tế được ánh xạ từ seed.py: FastAPI Guard kiểm chứng JWT Bearer (HS256, leeway 5 giây) và giới hạn tốc độ brute-force trước khi đối chiếu danh sách 35 quyền đơn lẻ gán cho 10 vai trò."
        )
        self.add_figure(CLEAN_DIAGRAMS / "06-rbac-architecture.png", "Kiến trúc phân quyền RBAC thực tế (10 Vai trò và 35 Quyền truy cập)", 6.0)

        self.add_body(
            "Xét về luồng xử lý nghiệp vụ, Hình 4 mô tả biểu đồ hoạt động quy trình Khám ngoại trú khép kín qua 5 làn (Swimlanes): Tiếp đón tạo bệnh nhân & đẩy STT -> Bác sĩ gọi khám & chỉ định CLS -> Thu ngân xác nhận thanh toán -> Kỹ thuật viên trả kết quả -> Bác sĩ kết luận kê đơn -> Thu ngân thu tiền đơn thuốc -> Dược sĩ cấp phát thuốc và Cổng Bệnh nhân cập nhật tức thì."
        )
        self.add_figure(CLEAN_DIAGRAMS / "03a-activity-outpatient.png", "Biểu đồ hoạt động quy trình Khám Ngoại trú khép kín theo state_machine.py", 6.0)

        self.add_body(
            "Đối với luồng chuyên sâu Chẩn đoán hình ảnh và Nội trú (Hình 5), ngay khi kỹ thuật viên tải tệp DICOM và ingest metadata thành công, hệ thống kích hoạt AI Vision chạy ngầm và nhận gợi ý tham khảo từ Hermes Mock. Điểm quyết định quan trọng là bác sĩ mở trình xem ảnh để đối soát độc lập và ký DoctorReview riêng trước khi lập yêu cầu nhập viện hoặc chuyển/xuất giường cho điều dưỡng nội trú."
        )
        self.add_figure(CLEAN_DIAGRAMS / "03b-activity-ai-inpatient.png", "Biểu đồ hoạt động luồng CĐHA DICOM, AI Vision, Hermes Mock, Doctor Review và Nội trú", 6.0)

        self.add_body(
            "Ở mức trao đổi thông điệp API, Hình 6 thể hiện trình tự 9 bước tương tác giữa giao diện React của Tiếp đón/Bác sĩ với FastAPI, PostgreSQL và Hermes Mock: từ kiểm tra trùng CCCD/SĐT, cấp tài khoản tạm cho bệnh nhân, điều phối hàng đợi (WAITING -> IN_CONSULTATION), lưu sinh hiệu tự tính BMI cho đến khởi tạo chỉ định CLS."
        )
        self.add_figure(CLEAN_DIAGRAMS / "04a-sequence-reception-doctor.png", "Biểu đồ tuần tự luồng Tiếp nhận bệnh nhân đến Khám lâm sàng và Chỉ định CLS", 6.0)

        self.add_body(
            "Tiếp nối Hình 6, Hình 7 minh họa biểu đồ tuần tự cho quy trình xử lý ảnh DICOM bất đồng bộ qua Celery: từ thời điểm kỹ thuật viên upload tệp .dcm, Celery Worker ghi kết quả vào ai_results cho tới khi bác sĩ truy xuất riêng biệt AIInferenceRun và ký phát hành DoctorReview + AuditLog."
        )
        self.add_figure(FINAL_WEB_DIAGRAMS / "04b-sequence-imaging-ai-review.png", "Biểu đồ tuần tự luồng Upload DICOM, Celery AI Vision, Hermes Mock và Doctor Review", 6.0)

        self.add_body(
            "Cuối cùng, tầng lưu trữ bền vững được mô hình hóa ở Hình 8 với lược đồ ERD tổng quát trên PostgreSQL 18.6 gồm 65 bảng quan hệ chia thành 6 cụm nghiệp vụ (Bounded Contexts): Auth/RBAC (9 bảng), Hospital Catalog (7 bảng), Clinical Encounter Core (14 bảng), Imaging/AI/Hermes (19 bảng tích hợp pgvector), Billing/Pharmacy (9 bảng) và Inpatient/Portal Support (7 bảng)."
        )
        self.add_figure(CLEAN_DIAGRAMS / "05-database-erd.png", "Mô hình dữ liệu ERD tổng quát PostgreSQL 18.6 (65 bảng chia theo 6 cụm nghiệp vụ)", 6.0)

        # ================= 4. CHƯƠNG TRÌNH VÀ KẾT QUẢ =================
        self.add_chapter_title("4. CHƯƠNG TRÌNH VÀ KẾT QUẢ", page_break=True)
        self.add_h2("4.1. Tổ chức chương trình")
        self.add_body("Mã nguồn toàn dự án được tổ chức phân rẽ theo hai hợp phần độc lập nhưng giao tiếp đồng bộ qua REST API và hàng đợi Celery:")
        self.add_bullet("Phân hệ Web Platform (PBL6 Web): ", "Tổ chức Backend tại backend/app/modules/ với 10 mô-đun nghiệp vụ (auth, admin, patients, hospital, imaging, studies, ai, hermes, reports, audit), lớp workers/tasks.py, db/models.py (65 bảng) và bộ kiểm thử backend/tests/ (40 Pytest). Frontend React 19 đặt tại frontend/src/features/ tương ứng 10 không gian làm việc cùng bộ công cụ kiểm thử Selenium/Artillery trong thư mục verification/.")
        self.add_bullet("Phân hệ Mô hình AI & Dịch vụ (Medvision_AI): ", "Thư mục AI_model/ chứa inference.py (tiền xử lý DICOM, kiến trúc mạng, Grad-CAM, pseudo-bbox), model_registry.py (quản lý 6 cấu hình v1, v2, v3, e0, e1, e2), ứng dụng thử nghiệm Streamlit app.py và bộ trọng số models/. Thư mục ai_service/ đóng gói API FastAPI phục vụ suy luận trên Docker Compose, còn STEP15D_final_research/ lưu toàn bộ bằng chứng định lượng cho mô hình chủ lực V4 E2.")

        self.add_h2("4.2. Ứng dụng học máy ở trong chương trình")
        self.add_body(
            "Dữ liệu huấn luyện chính từ bộ VinBigData / VinDr-CXR gồm 15.000 ảnh train DICOM (uint16, 67.914 annotations do 17 bác sĩ X-quang gán nhãn với 3 bác sĩ đọc độc lập mỗi ảnh). Trong đó ảnh No finding chiếm 70,71% (10.606 ảnh) và Abnormal chiếm 29,29% (4.394 ảnh). Áp dụng quy tắc đồng thuận tối thiểu 2/3 bác sĩ và loại 42 ảnh uncertain-only thu được 14.958 ảnh sạch, phân chia bằng MultilabelStratifiedShuffleSplit không chồng lấp thành 11.966 ảnh Train (8.502 Normal, 3.464 Abnormal) và 2.992 ảnh Validation (2.104 Normal, 888 Abnormal; gồm 1.762 cặp image–finding dương tính có bounding box bác sĩ). Đối với V3 và V4, mô hình thực hiện thêm giai đoạn domain pretraining trên 181.274 ảnh CheXpert frontal (9.736 ảnh val, không trùng lặp bệnh nhân)."
        )
        self.add_body(
            "Về thiết lập huấn luyện thực tế, toàn bộ các mô hình dùng kích thước đầu vào 384×384 (nội suy INTER_AREA, cắt phân vị 0.5%–99.5%), bộ tối ưu AdamW và huấn luyện hỗn hợp chính xác (torch.amp). Cụ thể: V1 sử dụng lr = 1e-4, weight_decay = 1e-4, batch_size = 32 (best Epoch 8); V2 thêm mô-đun CBAM sau backbone (best Epoch 7); V3 chuyển giao trọng số CheXpert (Epoch 5) và fine-tune trên VinBigData với differential learning rate (backbone 3e-5, classifier 1e-4), Cosine Scheduler và Asymmetric Loss (γ⁺ = 1, γ⁻ = 4, clip = 0.05) đến Epoch 7. Thế hệ V4 tiếp tục đối chứng có kiểm soát giữa E0 (ASL chuẩn, Epoch 9), E1 (ASL + Sqrt Weight, Epoch 9) và E2 (ASL + Effective Number β = 0.99, best Epoch 11)."
        )
        self.add_table(
            "So sánh tiến hóa các thế hệ mô hình phân loại 14 bất thường X-quang ngực (V1 đến V4 E2)",
            ["Phiên bản", "Kiến trúc & Chiến lược", "Loss / Cân bằng", "Macro PR-AUC", "Micro PR-AUC", "Macro ROC-AUC", "Macro F1", "Vai trò"],
            [
                ["V1", "DenseNet121 (ImageNet -> VinBig, Ep 8)", "BCE + pos_weight (cap 50)", "53.68%", "64.73%", "95.98%", "55.34%", "Baseline chuẩn"],
                ["V2", "DenseNet121 + CBAM (Ep 7)", "BCEWithLogits + CBAM", "52.07%", "68.00%", "96.03%", "54.07%", "Ablation CBAM"],
                ["V3", "DenseNet121 (CheXpert Ep5 -> VinBig Ep7)", "Masked ASL -> ASL", "57.56%", "79.29%", "96.68%", "57.71%", "Nền tảng Transfer"],
                ["V4 E0", "DenseNet121 Control (Ep 9)", "Asymmetric Loss chuẩn", "58.91%", "79.34%", "96.87%", "59.28%", "Đối chứng V4"],
                ["V4 E1", "DenseNet121 Sqrt Weight (Ep 9)", "ASL + Sqrt Weight", "60.48%", "78.99%", "96.91%", "60.27%", "Cân bằng căn bậc 2"],
                ["V4 E2", "DenseNet121 EffNum (Ep 11)", "ASL + Effective Num (0.99)", "60.62%", "79.11%", "96.87%", "61.30%", "Model chính"],
            ],
            [0.6, 1.5, 1.15, 0.65, 0.65, 0.65, 0.55, 0.65],
            font_pt=8.5,
        )
        self.add_body(
            "Xét về khả năng định vị giải thích vùng chú ý trên toàn bộ 1.762 cặp ảnh–tổn thương dương tính của tập validation, V4 E2 đạt Macro Pointing Accuracy = 58.49% (vượt V1 54.09%, V2 53.53%, V3 55.44%), Micro Pointing = 56.07% và Macro IoU Top-10% = 24.23%. Kiểm thử đóng gói Export Parity trên 94 ảnh khẳng định trạng thái PASS với sai số tuyệt đối lớn nhất max_abs_diff = 0.000243 và 0 lần đảo nhãn quyết định nhị phân."
        )

        self.add_h2("4.3. Ứng dụng kiểm thử")
        self.add_body(
            "Nhóm thực hiện kiểm định phần Web bằng 4 tầng công cụ độc lập kết hợp bộ 94 Test Cases trong Ma trận truy vết RTM (Bảng 3 và Bảng 4), qua đó phát hiện và khắc phục triệt để 6 lỗi thực tế trong mã nguồn và giao diện:"
        )
        a_base = next(s["metrics"] for s in art_after["scenarios"] if s["scenario"] == "01-baseline")
        a_load = next(s["metrics"] for s in art_after["scenarios"] if s["scenario"] == "02-load")
        a_stress = next(s["metrics"] for s in art_after["scenarios"] if s["scenario"] == "03-stress")
        a_spike = next(s["metrics"] for s in art_after["scenarios"] if s["scenario"] == "04-spike")
        b_load = next(s["metrics"] for s in art_before["scenarios"] if s["scenario"] == "02-load")
        self.add_table(
            "Tổng hợp kết quả 4 tầng kiểm thử phần Web sau khi khắc phục lỗi",
            ["Tầng kiểm thử", "Công cụ & Quy mô", "Kết quả đạt được", "Ghi chú & Bằng chứng"],
            [
                ["1. Backend Unit/API", "Pytest 9.1.1 (40 test) + Ruff + Mypy", "40/40 PASS (77.95s), 0 lint, 0 type error (91 files)", "Đã xử lý triệt để lỗi JWT clock skew (leeway=5s) nâng từ 35/37 lên 40/40"],
                ["2. Frontend Build", "TypeScript 7.0.2 + Vite 8.1.0", "0 lỗi TypeScript, build 2.526 modules trong 4.47s", "Biên dịch sạch sau cập nhật Login SĐT, Badge STT & Form XN 2 bước"],
                ["3. E2E Trình duyệt", "Selenium WebDriver 4.52 + Chrome CDP", "21/21 PASS (10 Role + SĐT Login + Anti-IDOR + 360px..1440px)", "Xác minh thực tế trên Chrome không tràn chữ/overflow và đúng phân quyền"],
                ["4. Tải & Rate-Limit", "Artillery 2.0.34 (4 kịch bản + Probe)", f"Baseline {a_base['error_rate_pct']}% err; Load {a_load['error_rate_pct']}% err (giảm từ {b_load['error_rate_pct']}%); /departments {art_after['endpoint_departments_probe']['avg_ms']}ms; 429 OK", f"Stress {a_stress['rps_mean']} rps / Spike {a_spike['rps_mean']} rps, ghi nhận 0 lỗi HTTP 5xx"],
            ],
            [1.2, 1.5, 1.9, 1.7],
            font_pt=9.0,
        )

        rep_tcs = [
            ["TC-PAT-01", "PATIENT", "Tra cứu STT hàng đợi & Portal cá nhân", "Selenium (SEL-PAT-01)", "PASS"],
            ["TC-PAT-03", "PATIENT", "Xem ảnh DICOM & Chặn truy cập chéo Anti-IDOR 404", "Pytest + Selenium", "PASS"],
            ["TC-REC-01", "RECEPTIONIST", "Đăng ký hồ sơ bệnh nhân mới & cấp MK tạm", "Pytest + Selenium", "PASS"],
            ["TC-REC-03", "RECEPTIONIST", "Cấp STT và điều phối hàng đợi không tràn badge", "Pytest + Selenium", "PASS"],
            ["TC-DOC-01", "DOCTOR", "Tiếp nhận bệnh nhân từ hàng đợi & nhập sinh hiệu BMI", "Pytest + Selenium", "PASS"],
            ["TC-DOC-05", "DOCTOR", "Xem dự đoán AI, Grad-CAM & Ký DoctorReview riêng", "Pytest + Selenium", "PASS"],
            ["TC-LAB-01", "LAB_STAFF", "Lọc hàng đợi XN & Nhập kết quả 2 bước có Auto-Flag", "Selenium (SEL-LAB-UX-01)", "PASS"],
            ["TC-IMG-01", "IMAGING_STAFF", "Nhận hàng đợi chụp CĐHA & Tạo Study DICOM", "Selenium (SEL-IMG-01)", "PASS"],
            ["TC-IMG-03", "IMAGING_STAFF", "Kích hoạt AI Vision worker & nhận Hermes Mock", "Pytest + Selenium", "PASS"],
            ["TC-BIL-01", "CASHIER", "Lập hóa đơn khám/CLS/thuốc & Thu tiền Cash/VietQR", "Selenium (SEL-BIL-01)", "PASS"],
            ["TC-PHA-01", "PHARMACIST", "Chặn đơn chưa PAID & Xuất kho đơn thuốc đã PAID", "Selenium (SEL-PHA-01)", "PASS"],
            ["TC-INP-01", "INPATIENT_STAFF", "Nhận nội trú, gán giường trống & chuyển/xuất viện", "Pytest + Selenium", "PASS"],
            ["TC-ADM-01", "ADMIN", "Quản trị User/RBAC 35 quyền, Danh mục & Audit Log", "Selenium (SEL-ADM-01/02)", "PASS"],
            ["TC-INP-04", "INPATIENT_STAFF", "Biểu đồ theo dõi diễn tiến sinh hiệu điều dưỡng hàng ngày", "Chưa triển khai màn riêng", "NOT RUN"],
        ]
        self.add_table(
            "Bảng tóm tắt các Test Case tiêu biểu theo 10 vai trò (trích từ 94 Test Cases)",
            ["Mã TC", "Vai trò", "Mô tả kịch bản kiểm thử", "Phương thức thực thi", "Trạng thái"],
            rep_tcs,
            [0.95, 1.15, 2.35, 1.15, 0.7],
            font_pt=8.8,
        )

        self.add_h2("4.4. Ngôn ngữ cài đặt")
        self.add_body("Toàn bộ phiên bản ngôn ngữ, framework và thư viện được cố định tường minh trong cấu hình dự án:")
        self.add_table(
            "Ngôn ngữ, Framework và Thư viện cài đặt thực tế của hệ thống",
            ["Phân hệ", "Ngôn ngữ / Nền tảng", "Thư viện và phiên bản chính xác"],
            [
                ["Frontend Web", "TypeScript 7.0.2, Vite 8.1.0", "react 19.3.0, @mui/material 9.4.0, @cornerstonejs/core 5.8.2, @tanstack/react-query 5.102.8, react-router-dom 7.18.3, zustand 5.0.15, i18next ^26.4.2, qrcode.react 4.2.0"],
                ["Backend Web", "Python 3.13.15", "fastapi 0.141.1, SQLAlchemy 2.0.52, pydantic 2.13.5, alembic 1.19.2, uvicorn 0.52.4, psycopg[binary] 3.3.5, celery 5.6.3, redis 8.1.0, PyJWT 2.14.0, argon2-cffi 25.1.0, pydicom 3.0.2, httpx 0.28.1"],
                ["AI Service & Demo", "Python 3.13, PyTorch", "torch 2.8.0, torchvision 0.23.0, numpy 2.2.6, opencv-python-headless 4.12.0.88, Pillow 11.3.0, pydicom 3.0.2, streamlit >=1.35,<2"],
                ["CSDL & QA", "Docker Compose (7 containers)", "PostgreSQL 18.6 (pgvector 0.8.6), Redis 8.2.9, pytest 9.1.1, ruff, mypy, selenium 4.52.0, artillery 2.0.34"],
            ],
            [1.2, 1.4, 3.7],
            font_pt=9.5,
        )

        self.add_h2("4.5. Kết quả")
        self.add_h3("4.5.1. Giao diện chính của chương trình")
        self.add_body(
            "Toàn bộ các không gian làm việc cốt lõi trên giao diện React 19 đã được vận hành và chụp ảnh kiểm chứng đầu-cuối thông qua Selenium WebDriver. Mở đầu là Trang chủ công khai (Hình 9) cung cấp thông tin giới thiệu bệnh viện, chuyên khoa và lối truy cập Cổng đăng nhập tập trung."
        )
        self.add_figure(FINAL_WEB_EVIDENCE / "PUBLIC" / "SEL-PUB-01-homepage.png", "Trang chủ công khai MedVision AI Platform kiểm thử qua Selenium", 5.6)

        self.add_body(
            "Tại màn hình Đăng nhập (Hình 10), quá trình kiểm thử UI phát hiện hai vấn đề: chữ tiêu đề bị thiếu độ tương phản trên nền tối và trường nhập chỉ chấp nhận định dạng email (type='email'), chặn người bệnh đăng nhập bằng số điện thoại. Bản sửa lỗi đã tinh chỉnh tương phản cao, đổi sang type='text' và chuẩn hóa nhãn hỗ trợ đồng thời Email, SĐT (09xx) hoặc Tên đăng nhập."
        )
        self.add_before_after_pair("Khắc phục độ tương phản và hỗ trợ đăng nhập SĐT tại màn Login", FINAL_WEB_EVIDENCE / "BEFORE_AFTER" / "login-contrast-before.png", FINAL_WEB_EVIDENCE / "BEFORE_AFTER" / "login-contrast-after.png")

        self.add_body(
            "Ở phân hệ Tiếp đón (Hình 11), nhân viên thực hiện quy trình 7 bước để tạo mới hoặc tìm kiếm bệnh nhân trùng CCCD/SĐT, gán khoa/phòng khám, khởi tạo Encounter ở trạng thái REGISTERED -> WAITING_CONSULTATION và cấp tài khoản Cổng Bệnh nhân tạm thời."
        )
        self.add_figure(FINAL_WEB_EVIDENCE / "RECEPTION" / "SEL-REC-01-wizard-patient-info.png", "Giao diện Tiếp đón bệnh nhân mới 7 bước tại phân hệ Tiếp đón", 5.6)

        self.add_body(
            "Khi mã phiếu số thứ tự có định dạng dài như PKS-861675-001, bảng Hàng đợi từng gặp lỗi tràn và cắt chữ (ellipsis) tại cột STT (Hình 12). Việc mở rộng độ rộng cột tối thiểu và cấu hình nowrap trên badge đã hiển thị trọn vẹn mã phiếu trên một dòng."
        )
        self.add_before_after_pair("Khắc phục lỗi cắt chữ mã vé STT dài tại bảng Hàng đợi", FINAL_WEB_EVIDENCE / "BEFORE_AFTER" / "queue-ticket-badge-before.png", FINAL_WEB_EVIDENCE / "BEFORE_AFTER" / "queue-ticket-badge-after.png")

        self.add_body(
            "Trong Không gian Bác sĩ (Hình 13), khi tiếp nhận ca khám, hệ thống tự động tính chỉ số BMI (ví dụ 170 cm, 68 kg -> BMI 23.5 Bình thường), kết nối Hermes CDS Mock đưa gợi ý hỗ trợ và cho phép lập đồng thời chỉ định Xét nghiệm lẫn Chẩn đoán hình ảnh."
        )
        self.add_figure(FINAL_WEB_EVIDENCE / "DOCTOR" / "SEL-DOC-02-vitals-bmi-cds.png", "Không gian Bác sĩ nhập sinh hiệu tự tính BMI và gợi ý CDS", 5.6)

        self.add_body(
            "Ở phân hệ Xét nghiệm (Hình 14), giao diện cũ gộp toàn bộ bảng nhập gây rối mắt và cho phép sửa tự do Đơn vị/Khoảng tham chiếu cũng như nộp chuỗi rỗng khoảng trắng. Bản nâng cấp áp dụng quy trình 2 bước (Lọc hàng đợi -> Nhập bảng 5 cột chuẩn), khóa readOnly trường Đơn vị/Khoảng tham chiếu từ danh mục dịch vụ và tự động gắn cờ Cao (HIGH) cho giá trị vượt ngưỡng (ví dụ bạch cầu 14.8 G/L so với khoảng 4.0–10.0)."
        )
        self.add_before_after_pair("Nâng cấp giao diện Xét nghiệm 2 bước, khóa Unit/Ref và Auto-Flag", FINAL_WEB_EVIDENCE / "BEFORE_AFTER" / "lab-ui-before.png", FINAL_WEB_EVIDENCE / "BEFORE_AFTER" / "lab-ui-after.png")

        self.add_body(
            "Tại phòng Chẩn đoán hình ảnh (Hình 15), kỹ thuật viên tiếp nhận y lệnh, tải tệp ảnh X-quang chuẩn DICOM (.dcm), thực hiện ingest siêu dữ liệu bất biến và kích hoạt tác vụ Celery để AI Vision phân tích song song với gợi ý Hermes Mock."
        )
        self.add_figure(FINAL_WEB_EVIDENCE / "IMAGING" / "SEL-IMG-03-ai-and-hermes-ready.png", "KTV CĐHA hoàn tất tải DICOM, chạy AI Vision và Hermes Mock", 5.6)

        self.add_body(
            "Sau khi AI Vision hoàn tất (Hình 16), bác sĩ mở trình xem DICOM tích hợp để đối chiếu kết quả AI hiển thị riêng với bản thân phim chụp, điền phiếu đánh giá độc lập DoctorReview, ký xác nhận và phát hành báo cáo cho bệnh nhân."
        )
        self.add_figure(FINAL_WEB_EVIDENCE / "DOCTOR" / "SEL-DOC-05-study-signed-released.png", "Bác sĩ thẩm định kết quả AI độc lập (DoctorReview) và ký phát hành", 5.6)

        self.add_body(
            "Tại quầy Thu ngân (Hình 17), hóa đơn hiển thị rõ ràng chi tiết tiền khám, cận lâm sàng và đơn thuốc bằng định dạng tiền tệ VNĐ chính xác (loại bỏ hoàn toàn lỗi NaN ₫), hỗ trợ thanh toán tiền mặt hoặc chuyển khoản VietQR."
        )
        self.add_figure(FINAL_WEB_EVIDENCE / "BILLING" / "SEL-BIL-01-invoice-detail.png", "Không gian Thu ngân hiển thị chi tiết hóa đơn và thanh toán", 5.6)

        self.add_body(
            "Ngay khi hóa đơn đơn thuốc chuyển sang trạng thái PAID, Kho Dược (Hình 18) mới mở khóa nút soạn và xuất kho (DISPENSED), đảm bảo nguyên tắc tài chính trước cấp phát."
        )
        self.add_figure(FINAL_WEB_EVIDENCE / "PHARMACY" / "SEL-PHA-01-queue-paid-rx.png", "Không gian Kho Dược đối chiếu đơn thuốc PAID trước khi cấp phát", 5.6)

        self.add_body(
            "Đối với bệnh nhân có chỉ định điều trị nội trú (Hình 19), nhân viên nội trú tiếp nhận hồ sơ, gán vào giường trống (SB-01 -> OCCUPIED), thực hiện điều chuyển giường giải phóng giường cũ tự động (SB-01 -> AVAILABLE, SB-02 -> OCCUPIED) và hoàn tất thủ tục xuất viện."
        )
        self.add_figure(FINAL_WEB_EVIDENCE / "INPATIENT" / "SEL-INP-01-bed-assigned.png", "Không gian Nội trú thực hiện gán giường, chuyển giường và xuất viện", 5.6)

        self.add_body(
            "Trên Cổng Bệnh nhân (Hình 20), người bệnh đăng nhập thành công bằng số điện thoại chuẩn hóa 0988861675 để theo dõi số thứ tự hôm nay, xem kết quả khám, ảnh X-quang và đơn thuốc của riêng mình trong vùng cô lập dữ liệu Anti-IDOR 404."
        )
        self.add_before_after_pair("Hoàn thiện đăng nhập Cổng Bệnh nhân bằng Số điện thoại chuẩn hóa", FINAL_WEB_EVIDENCE / "BEFORE_AFTER" / "phone-login-before.png", FINAL_WEB_EVIDENCE / "BEFORE_AFTER" / "phone-login-after.png")

        self.add_body(
            "Bên cạnh kích thước Desktop (1440px) và Tablet (768px), Hình 21 trình bày kết quả kiểm tra khả năng co giãn giao diện (Responsive) trên Chrome DevTools Protocol ở hai kích thước di động hẹp phổ biến là 390×844px (iPhone) và 360×800px (Android): thanh điều hướng tự thu gọn và toàn bộ thẻ chức năng không xuất hiện thanh cuộn ngang."
        )
        self.add_side_by_side_pair(
            "Kiểm tra giao diện Responsive trên Chrome CDP tại kích thước 390px và 360px",
            "KHUNG HÌNH MOBILE 390×844PX (iPhone)", "E0F2FE", NAVY, FINAL_WEB_EVIDENCE / "SELENIUM" / "SEL-RESP-390px.png",
            "KHUNG HÌNH MOBILE 360×800PX (Android)", "E0F2FE", NAVY, FINAL_WEB_EVIDENCE / "SELENIUM" / "SEL-RESP-360px.png",
            img_width_in=2.1,
        )

        self.add_h3("4.5.2. Kết quả thực thi của chương trình")
        self.add_body(
            "Về quá trình huấn luyện mô hình học sâu, Hình 22 trình bày diễn biến hàm mất mát Train và Validation BCEWithLogitsLoss qua 8 epoch giữa DenseNet121 Baseline (V1) và biến thể gắn CBAM (V2). Đồ thị cho thấy V2 có dấu hiệu quá khớp ở Epoch 8 (Validation Loss vọt từ mức thấp nhất ở Epoch 7 lên 0.49781), qua đó khẳng định lựa chọn giữ checkpoint V1 tại Epoch 8 và V2 tại Epoch 7."
        )
        self.add_figure(FIG_DIR / "ai_image1.png", "Đường cong Train/Validation Loss giữa DenseNet121 Baseline (V1) và CBAM (V2)", 5.6)

        self.add_body(
            "Quan sát đường cong Macro PR-AUC trên tập validation qua từng epoch ở Hình 23, chiến lược thêm CBAM đơn thuần (V2) chỉ đạt 52.07% so với 53.68% của V1. Kết quả đối chứng này định hướng nhóm chuyển sang miền pretraining CheXpert và tối ưu hàm mất mát cho dữ liệu mất cân bằng."
        )
        self.add_figure(FIG_DIR / "ai_image2.png", "Biểu đồ Macro PR-AUC trên tập Validation qua từng epoch giữa V1 và V2", 5.6)

        self.add_body(
            "Hình 24 tổng hợp bức tranh tiến hóa định lượng qua cả 6 phiên bản V1 -> V2 -> V3 -> V4 (E0, E1, E2). Bước nhảy vọt lớn nhất đến từ pretraining CheXpert (V3 tăng Macro PR-AUC thêm +3.88 điểm phần trăm lên 57.56%), tiếp tục được gia cố bằng trọng số Effective Number (β = 0.99) ở V4 E2 để đạt đỉnh 60.62% Macro PR-AUC và 61.30% Macro F1."
        )
        self.add_figure(FIG_DIR / "ai_v1_to_v4_comparison.png", "Đối chiếu hiệu năng qua 6 thế hệ mô hình AI từ V1 đến V4 E2", 5.9)

        self.add_body(
            "Bảng 6 thống kê hiệu năng chi tiết trên từng bệnh lý của mô hình V4 E2 BEST (Epoch 11). Các bất thường có đặc trưng hình thái rõ và số lượng mẫu khá như Pleural effusion (AP 92.88%, F1 87.59%), Aortic enlargement (AP 92.87%, F1 84.90%), Cardiomegaly (AP 90.86%, F1 82.57%) và Pneumothorax (AP 88.55%) đạt độ phân tách rất cao. Ngược lại, Calcification (AP 26.26%, ECE 0.2442) và Other lesion (AP 27.99%) còn thấp do tổn thương kích thước nhỏ hoặc biên nhãn không đồng nhất giữa các bác sĩ đọc phim."
        )
        v4_14_rows = [
            ["0", "Aortic enlargement", "469", "92.87%", "84.90%", "62.05%", "0.1303"],
            ["1", "Atelectasis", "12", "52.00%", "63.16%", "83.33%", "0.1824"],
            ["2", "Calcification", "35", "26.26%", "35.71%", "34.29%", "0.2442"],
            ["3", "Cardiomegaly", "363", "90.86%", "82.57%", "67.22%", "0.1211"],
            ["4", "Consolidation", "24", "38.33%", "42.42%", "79.17%", "0.1223"],
            ["5", "ILD", "30", "40.99%", "49.12%", "93.33%", "0.1484"],
            ["6", "Infiltration", "49", "49.07%", "52.98%", "79.59%", "0.1537"],
            ["7", "Lung Opacity", "109", "57.72%", "58.82%", "49.54%", "0.1941"],
            ["8", "Nodule/Mass", "81", "46.89%", "48.12%", "33.33%", "0.1912"],
            ["9", "Other lesion", "72", "27.99%", "28.97%", "12.50%", "0.2219"],
            ["10", "Pleural effusion", "127", "92.88%", "87.59%", "67.72%", "0.1559"],
            ["11", "Pleural thickening", "176", "67.30%", "65.29%", "22.73%", "0.1727"],
            ["12", "Pneumothorax", "12", "88.55%", "86.96%", "75.00%", "0.1230"],
            ["13", "Pulmonary fibrosis", "203", "76.91%", "71.53%", "59.11%", "0.1895"],
            ["Tổng", "Macro / Micro", "1,762 cặp", "60.62% / 79.11%", "61.30% / 72.30%", "58.49% / 56.07%", "0.1679 (Macro ECE)"],
        ]
        self.add_table(
            "Kết quả đánh giá chi tiết 14 bất thường của mô hình V4 E2 BEST (Epoch 11, 2.992 ảnh Val)",
            ["ID", "Finding", "Val Pos", "AP (PR-AUC)", "F1 (Tuned)", "Pointing Acc", "ECE (10 bins)"],
            v4_14_rows,
            [0.45, 1.45, 0.7, 0.9, 0.9, 0.95, 0.95],
            font_pt=8.8,
        )

        # REAL V4 E2 Inference + Grad-CAM samples on test DICOMs!
        c1, c2 = v4_samples[0], v4_samples[1]
        self.add_body(
            f"Để kiểm chứng trực tiếp khả năng suy luận của trọng số thực tế V4 E2 (Epoch 11) trên ảnh DICOM đầu vào, nhóm thực hiện chạy pipeline inference hoàn chỉnh cho hai ca bệnh dương tính mẫu. Ở Ca thứ nhất (Hình 25 — {c1['file']}), mô hình dự đoán {c1['target_finding']} đạt xác suất {c1['target_score']:.4f} (vượt ngưỡng τ = {c1['target_threshold']:.4f}, kết luận POSITIVE), đồng thời phát hiện tổn thương đi kèm hợp lý về mặt lâm sàng là Aortic enlargement ({c1['top5'][1]['score']:.4f}). Bản đồ nhiệt Grad-CAM tập trung chính xác vào vùng bóng tim giãn rộng và góc tâm hoành hai bên, tách được {len(c1['pseudo_bboxes'])} vùng Pseudo-BBox rõ nét."
        )
        self.add_figure(FIG_DIR / "v4_e2_gradcam_cardiomegaly.png", "Kết quả suy luận thực tế mô hình DenseNet121 V4 E2 & Grad-CAM trên ca Cardiomegaly", 6.0)

        self.add_body(
            f"Ở Ca thứ hai (Hình 26 — {c2['file']}), mô hình gán xác suất {c2['target_score']:.4f} cho nhãn {c2['target_finding']} (vượt ngưỡng τ = {c2['target_threshold']:.4f}, POSITIVE), đồng thời nhận diện kèm dấu hiệu Pneumothorax ({c2['top5'][0]['score']:.4f}) và Pleural thickening ({c2['top5'][2]['score']:.4f}). Bản đồ Grad-CAM làm nổi bật đúng vùng góc sườn hoành hai bên — vị trí giải phẫu đặc trưng của tràn dịch màng phổi — với {len(c2['pseudo_bboxes'])} khung bao Pseudo-BBox tương ứng."
        )
        self.add_figure(FIG_DIR / "v4_e2_gradcam_pleural_effusion.png", "Kết quả suy luận thực tế mô hình DenseNet121 V4 E2 & Grad-CAM trên ca Pleural effusion", 6.0)

        self.add_body(
            "Về hiệu năng hạ tầng Web đo bằng Artillery, Hình 27 đối chiếu tỷ lệ lỗi timeout và số lượng phản hồi HTTP 200 thành công trước và sau khi xử lý truy vấn N+1 SQL: ở kịch bản Load đồng thời, số phản hồi HTTP 200 tăng gấp 9.3 lần (từ 210 lên 1.956 yêu cầu) trong khi tỷ lệ lỗi giảm mạnh từ 70.297% xuống chỉ còn 3.976%."
        )
        self.add_figure(FINAL_WEB_EVIDENCE / "ARTILLERY" / "chart-artillery-errors-throughput.png", "So sánh tỷ lệ lỗi timeout và số phản hồi HTTP 200 trên Artillery trước và sau tối ưu", 5.9)

        self.add_body(
            "Đồng thời, Hình 28 ghi nhận mức tăng tốc trực tiếp 4.76 lần tại endpoint danh mục khoa/phòng (từ 331.5 ms giảm còn 69.6 ms) và hạ p95 của kịch bản Baseline xuống 1.107,9 ms với tỷ lệ lỗi bằng 0.0%. Ở mức Stress (89 rps) và Spike (60 rps), hệ thống vẫn ghi nhận 0 lỗi HTTP 5xx nhờ kiến trúc bất đồng bộ không sập tiến trình."
        )
        self.add_figure(FINAL_WEB_EVIDENCE / "ARTILLERY" / "chart-artillery-latency-speedup.png", "Cải thiện độ trễ Baseline và tăng tốc API danh mục khoa/phòng gấp 4.76 lần", 5.9)

        self.add_h3("4.5.3. Nhận xét đánh giá")
        self.add_bullet("Ưu điểm đạt được: ", "Hệ thống Web vận hành khép kín đủ 10 vai trò với độ tin cậy kiểm thử cao (40/40 Pytest, 21/21 Selenium, 0 lỗi overflow ở màn 360px); xử lý dứt điểm 6 lỗi thực tế về bảo mật JWT, đăng nhập SĐT, hiệu năng N+1 SQL và trải nghiệm người dùng; mô hình AI V4 E2 đạt bước tiến rõ rệt về Macro PR-AUC (60.62%) và Macro Pointing Accuracy (58.49%) cùng khả năng giải thích Grad-CAM trực quan.")
        self.add_bullet("Hạn chế khách quan & Phạm vi giai đoạn sau: ", "(1) Về AI: hiện chưa có tập kiểm thử ngoại vi độc lập tách khỏi tập validation, chỉ số Macro ECE = 0.1679 nên chưa đủ điều kiện hiệu chuẩn lâm sàng tự động, và các nhãn cực hiếm như Atelectasis/Pneumothorax (12 mẫu validation) còn biên độ dao động lớn; (2) Về Web: Docker môi trường phát triển chỉ chạy 1 worker uvicorn nên chạm ngưỡng bão hòa Socket Timeout khi Stress/Spike >50–80 VUs/s (0 lỗi 500), Hermes đang ở chế độ mô phỏng Mock, và các tích hợp phần cứng PACS cổng 104, cổng BHYT quốc gia, SMS OTP thật cùng biểu đồ sinh hiệu điều dưỡng nội trú hàng ngày (TC-INP-04) cần được hoàn thiện ở pha tiếp theo.")

        # ================= 5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN =================
        self.add_chapter_title("5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN", page_break=True)
        self.add_h2("5.1. Kết luận")
        self.add_body(
            "Đồ án PBL6 của Nhóm 2 đã hoàn thành đầy đủ các mục tiêu khoa học và kỹ thuật cốt lõi đã đề ra. Nhóm đã xây dựng và vận hành thành công Nền tảng Web Bệnh viện số MedVision AI Platform trên 65 bảng PostgreSQL 18.6, 10 vai trò / 35 quyền RBAC và máy trạng thái 22 trạng thái; đồng thời hoàn thiện chuỗi thực nghiệm học sâu V1 đến V4 E2 nâng Macro PR-AUC lên 60.62%, tích hợp bản đồ nhiệt Grad-CAM và bảo toàn ranh giới AIResult / DoctorReview."
        )
        self.add_body(
            "Mọi kết quả trình bày trong báo cáo đều đã được kiểm chứng định lượng trực tiếp từ mã nguồn thực tế, bộ kiểm thử 40/40 Pytest, 21/21 kịch bản trình duyệt Selenium, 4 kịch bản tải Artillery và suy luận trực tiếp trên ảnh DICOM test bằng trọng số mô hình V4 E2."
        )

        self.add_h2("5.2. Hướng phát triển")
        self.add_bullet("1. Mở rộng hạ tầng Production đa tiến trình: ", "Triển khai Backend sau Nginx và PgBouncer với cấu hình Gunicorn/Uvicorn đa worker (4+ tiến trình) nhằm nâng ngưỡng chịu tải Stress/Spike trong môi trường bệnh viện đông bệnh nhân.")
        self.add_bullet("2. Kích hoạt Hermes Live & Xác thực chứng cứ bất biến: ", "Triển khai dịch vụ Hermes độc lập (POST /v1/assess), cấu hình khóa qua Secret Manager, chuyển HERMES_PROVIDER=http và hoàn thiện kiểm chứng IMMUTABLE_EVIDENCE_REQUIRED.")
        self.add_bullet("3. Nâng cấp độ phân giải AI & Hiệu chuẩn độc lập: ", "Huấn luyện thử nghiệm mô hình ở độ phân giải 512×512 để bắt tốt hơn tổn thương nhỏ như Calcification và Nodule/Mass, áp dụng Temperature Scaling trên tập calibration tách biệt và đánh giá trên một tập kiểm thử ngoại vi đa bệnh viện.")
        self.add_bullet("4. Hoàn thiện nghiệp vụ bệnh viện mở rộng (Giai đoạn 2): ", "Bổ sung màn hình theo dõi sinh hiệu điều dưỡng hàng ngày (TC-INP-04), kết nối PACS Orthanc qua chuẩn DICOM C-STORE/C-MOVE (cổng 104), tích hợp cổng thanh toán Webhook sandbox và SMS OTP có bảo vệ giới hạn tốc độ kép.")

        # ================= TÀI LIỆU THAM KHẢO =================
        self.add_chapter_title("TÀI LIỆU THAM KHẢO", page_break=True)
        refs = [
            "[1] Nguyen, H. Q., et al. (2022). VinDr-CXR: An open dataset for chest X-ray image analysis. Scientific Data, 9(1), 429. DOI: 10.1038/s41597-022-01498-w.",
            "[2] Huang, G., Liu, Z., Van Der Maaten, L., & Weinberger, K. Q. (2017). Densely Connected Convolutional Networks (DenseNet). IEEE Conference on Computer Vision and Pattern Recognition (CVPR), pp. 4700–4708.",
            "[3] Irvin, J., et al. (2019). CheXpert: A Large Chest Radiograph Dataset with Uncertainty Labels and Expert Comparison. AAAI Conference on Artificial Intelligence, 33(01), pp. 590–597.",
            "[4] Woo, S., Park, J., Lee, J. Y., & Kweon, I. S. (2018). CBAM: Convolutional Block Attention Module. European Conference on Computer Vision (ECCV), pp. 3–19.",
            "[5] Ridnik, T., et al. (2021). Asymmetric Loss For Multi-Label Classification. IEEE/CVF International Conference on Computer Vision (ICCV), pp. 82–91.",
            "[6] Cui, Y., Jia, M., Lin, T. Y., Song, Y., & Belongie, S. (2019). Class-Balanced Loss Based on Effective Number of Samples. IEEE/CVF CVPR, pp. 9268–9277.",
            "[7] Selvaraju, R. R., et al. (2017). Grad-CAM: Visual Explanations from Deep Networks via Gradient-Based Localization. IEEE International Conference on Computer Vision (ICCV), pp. 618–626.",
            "[8] Ramírez, S. (2025). FastAPI Framework Official Documentation (v0.141). Available: https://fastapi.tiangolo.com/.",
            "[9] Bayer, M. (2025). SQLAlchemy 2.0 Documentation — Asynchronous I/O (asyncio). Available: https://docs.sqlalchemy.org/.",
            "[10] Meta Platforms & Open Health Imaging Foundation. React 19 Documentation & Cornerstone3D Medical Imaging Toolkit. Available: https://react.dev/ and https://www.cornerstonejs.org/.",
            "[11] NEMA PS3 / ISO 12052. Digital Imaging and Communications in Medicine (DICOM) Standard. National Electrical Manufacturers Association.",
        ]
        for rf in refs:
            self.add_body(rf)

        # ================= PHỤ LỤC (exact heading 'PHỤ LỤC', code left-aligned 12pt spacing 1.3) =================
        self.add_chapter_title("PHỤ LỤC", page_break=True)
        sm_code = "\n".join((PBL6_ROOT / "backend/app/modules/hospital/state_machine.py").read_text(encoding="utf-8").splitlines()[9:59])
        sec_code = "\n".join((PBL6_ROOT / "backend/app/modules/auth/security.py").read_text(encoding="utf-8").splitlines()[33:54])
        dept_code = "\n".join((PBL6_ROOT / "backend/app/modules/hospital/routes.py").read_text(encoding="utf-8").splitlines()[156:167])
        sch_code = "\n".join((PBL6_ROOT / "backend/app/modules/hospital/schemas.py").read_text(encoding="utf-8").splitlines()[51:67])
        ai_lines = (AI_ROOT / "AI_model/inference.py").read_text(encoding="utf-8").splitlines()
        ai_norm_code = "\n".join(ai_lines[212:266])
        ai_cam_code = "\n".join(ai_lines[435:488])

        self.add_code_block("Phụ lục A. Máy trạng thái điều phối Encounter & Queue (backend/app/modules/hospital/state_machine.py)", sm_code)
        self.add_code_block("Phụ lục B. Giải mã JWT HS256 chịu lệch đồng hồ Leeway 5s (backend/app/modules/auth/security.py)", sec_code)
        self.add_code_block("Phụ lục C. Tối ưu Bulk SQL /hospital/departments & Validator ResultInput (hospital/routes.py & schemas.py)", dept_code + "\n\n" + sch_code)
        self.add_code_block("Phụ lục D. Chuẩn hóa DICOM MONOCHROME1 & Phân vị 0.5–99.5% (AI_model/inference.py)", ai_norm_code)
        self.add_code_block("Phụ lục E. Trích xuất bản đồ nhiệt Grad-CAM trên features.norm5 (AI_model/inference.py)", ai_cam_code)


def main():
    builder = ReportBuilder()
    builder.build_all()
    try:
        builder.doc.save(OUT_DOCX)
        saved_path = OUT_DOCX
    except PermissionError:
        saved_path = REPORT_DIR / "BaoCao_PBL6_HoanChinh_ChuanForm.docx"
        builder.doc.save(saved_path)
    print(f"Saved Word report: {saved_path} (Figures={builder.fig_count}, Tables={builder.tbl_count})")

    md_parts = [
        f"<!-- TỰ ĐỘNG TỔNG HỢP HỒ SƠ BÁO CÁO PBL6 (Hình: {builder.fig_count}, Bảng: {builder.tbl_count}) -->",
    ]
    for name in [
        "00_TrangBia_MoDau.md",
        "01_Chuong1_TongQuan.md",
        "02_Chuong2_CoSoLyThuyet.md",
        "03_Chuong3_ThuatToanTrienKhai.md",
        "04_Chuong4_ChuongTrinhVaKetQua.md",
        "05_Chuong5_TLTK_PhuLuc.md",
    ]:
        md_parts.append((REPORT_DIR / name).read_text(encoding="utf-8"))
    OUT_MD.write_text("\n\n---\n\n".join(md_parts), encoding="utf-8")
    print(f"Saved unified Markdown: {OUT_MD}")

    # Verification audit on saved .docx XML
    check = docx.Document(saved_path)
    bad_fonts = set()
    h1_issues = []
    omath_count = len(check._element.body.xpath(".//*[local-name()='oMathPara']"))
    for p in check.paragraphs:
        if p.style.name == "Heading 1" and p.text.strip():
            sizes = {r.font.size.pt for r in p.runs if r.font.size}
            if p.alignment != WD_ALIGN_PARAGRAPH.CENTER or sizes != {14.0}:
                h1_issues.append((p.text, p.alignment, sizes))
        for r in p.runs:
            if r.font.name and r.font.name != FONT_NAME:
                bad_fonts.add(r.font.name)
    print(
        f"AUDIT RESULT: sections={len(check.sections)}, paragraphs={len(check.paragraphs)}, "
        f"tables={len(check.tables)}, inline_shapes={len(check.inline_shapes)}, "
        f"omath_equations={omath_count}, bad_fonts={bad_fonts}, h1_issues={h1_issues}"
    )


if __name__ == "__main__":
    main()
