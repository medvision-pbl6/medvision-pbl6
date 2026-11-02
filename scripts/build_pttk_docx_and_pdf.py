# -*- coding: utf-8 -*-
"""
MedVision AI - Build PTTK DOCX and PDF from Markdown
"""

import os
import sys
import subprocess
from pathlib import Path
import markdown
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

OUTPUT_DIR = Path("docs/PROJECT-PRESENTATION")
md_path = OUTPUT_DIR / "MedVision_PTTK.md"
html_path = OUTPUT_DIR / "MedVision_PTTK.html"
pdf_path = OUTPUT_DIR / "MedVision_PTTK.pdf"
docx_path = OUTPUT_DIR / "MedVision_PTTK.docx"

with open(md_path, "r", encoding="utf-8") as f:
    md_text = f.read()

# 1. Convert to HTML
html_body = markdown.markdown(md_text, extensions=['tables', 'fenced_code', 'toc'])

html_template = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<title>Báo Cáo Phân Tích & Thiết Kế Hệ Thống MedVision AI</title>
<style>
  @page {{
    size: A4;
    margin: 20mm 15mm 20mm 15mm;
    @bottom-right {{
      content: counter(page);
    }}
  }}
  body {{
    font-family: 'Segoe UI', Arial, sans-serif;
    color: #1F2937;
    line-height: 1.6;
    font-size: 11pt;
    background: #FFFFFF;
  }}
  h1 {{
    color: #0F2942;
    border-bottom: 3px solid #123B5D;
    padding-bottom: 8px;
    font-size: 20pt;
    margin-top: 24px;
    page-break-after: avoid;
  }}
  h2 {{
    color: #123B5D;
    border-left: 5px solid #123B5D;
    padding-left: 10px;
    font-size: 15pt;
    margin-top: 28px;
    margin-bottom: 12px;
    page-break-after: avoid;
  }}
  h3 {{
    color: #1E3A8A;
    font-size: 12pt;
    margin-top: 18px;
    page-break-after: avoid;
  }}
  h4 {{
    color: #0284C7;
    font-size: 11pt;
    margin-top: 14px;
    page-break-after: avoid;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 16px 0;
    font-size: 10pt;
    page-break-inside: avoid;
  }}
  th, td {{
    border: 1px solid #CBD5E1;
    padding: 8px 10px;
    text-align: left;
    vertical-align: top;
  }}
  th {{
    background-color: #123B5D;
    color: #FFFFFF;
    font-weight: 600;
  }}
  tr:nth-child(even) {{
    background-color: #F8FAFC;
  }}
  pre, code {{
    font-family: 'Consolas', 'Courier New', monospace;
    background-color: #F1F5F9;
    font-size: 9.5pt;
  }}
  pre {{
    padding: 12px;
    border-radius: 6px;
    border: 1px solid #E2E8F0;
    overflow-x: auto;
    page-break-inside: avoid;
    line-height: 1.4;
  }}
  blockquote {{
    border-left: 4px solid #0284C7;
    background: #DEF0FA;
    padding: 8px 16px;
    margin: 12px 0;
    color: #0F2942;
  }}
  hr {{
    border: none;
    border-top: 1px solid #E2E8F0;
    margin: 20px 0;
  }}
</style>
</head>
<body>
{html_body}
</body>
</html>
"""

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_template)

print("Saved HTML template.")

# 2. Chrome headless to PDF
chrome_cmd = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "--headless=new",
    "--disable-gpu",
    "--run-all-compositor-stages-before-draw",
    f"--print-to-pdf={pdf_path.resolve()}",
    f"{html_path.resolve()}"
]
subprocess.run(chrome_cmd, check=True)
print("Generated PDF successfully.")

# 3. Build DOCX
import re

def clean_text(text):
    if not text:
        return ""
    # remove control chars that break XML in python-docx
    return re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F]', '', str(text))

doc = docx.Document()

# Adjust margins
sections = doc.sections
for s in sections:
    s.top_margin = Inches(1.0)
    s.bottom_margin = Inches(1.0)
    s.left_margin = Inches(1.0)
    s.right_margin = Inches(1.0)

# Colors
C_DARK = RGBColor(18, 59, 93)     # #123B5D
C_SEC = RGBColor(30, 58, 138)     # #1E3A8A
C_MUTED = RGBColor(31, 41, 55)    # #1F2937

# Parse markdown line by line into docx elements
lines = md_text.split("\n")
i = 0
in_table = False
table_lines = []
in_code = False
code_lines = []

while i < len(lines):
    line = lines[i]
    
    # Code block
    if line.startswith("```"):
        if in_code:
            in_code = False
            code_text = "\n".join(code_lines)
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.2)
            run = p.add_run(code_text)
            run.font.name = "Consolas"
            run.font.size = Pt(9)
            code_lines = []
        else:
            in_code = True
            code_lines = []
        i += 1
        continue
    if in_code:
        code_lines.append(line)
        i += 1
        continue
        
    # Table block
    if line.strip().startswith("|") and line.strip().endswith("|"):
        table_lines.append(line)
        i += 1
        # Check if next line is still table
        if i < len(lines) and lines[i].strip().startswith("|"):
            continue
        else:
            # End of table, process it
            rows_data = []
            for tl in table_lines:
                # Ignore separator lines like |---|---|
                parts = [c.strip() for c in tl.strip().split("|")[1:-1]]
                if all(c.replace("-", "").strip() == "" for c in parts if c):
                    continue
                rows_data.append(parts)
            if rows_data:
                col_count = max(len(r) for r in rows_data)
                table = doc.add_table(rows=len(rows_data), cols=col_count)
                table.alignment = WD_TABLE_ALIGNMENT.CENTER
                for r_idx, r_data in enumerate(rows_data):
                    row = table.rows[r_idx]
                    for c_idx, cell_text in enumerate(r_data):
                        if c_idx < len(row.cells):
                            cell = row.cells[c_idx]
                            cell.text = cell_text
                            # Style header
                            if r_idx == 0:
                                tcPr = cell._element.get_or_add_tcPr()
                                shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="123B5D"/>')
                                tcPr.append(shd)
                                for p in cell.paragraphs:
                                    for r in p.runs:
                                        r.font.bold = True
                                        r.font.color.rgb = RGBColor(255, 255, 255)
                                        r.font.size = Pt(9.5)
                            else:
                                for p in cell.paragraphs:
                                    for r in p.runs:
                                        r.font.size = Pt(9)
                doc.add_paragraph() # space after table
            table_lines = []
            continue

    # Headings
    if line.startswith("# "):
        p = doc.add_paragraph()
        run = p.add_run(clean_text(line[2:].strip()))
        run.font.name = "Calibri"
        run.font.size = Pt(20)
        run.font.bold = True
        run.font.color.rgb = C_DARK
        p.paragraph_format.space_after = Pt(12)
    elif line.startswith("## "):
        p = doc.add_paragraph()
        run = p.add_run(clean_text(line[3:].strip()))
        run.font.name = "Calibri"
        run.font.size = Pt(15)
        run.font.bold = True
        run.font.color.rgb = C_DARK
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(8)
    elif line.startswith("### "):
        p = doc.add_paragraph()
        run = p.add_run(clean_text(line[4:].strip()))
        run.font.name = "Calibri"
        run.font.size = Pt(12)
        run.font.bold = True
        run.font.color.rgb = C_SEC
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
    elif line.startswith("#### "):
        p = doc.add_paragraph()
        run = p.add_run(clean_text(line[5:].strip()))
        run.font.name = "Calibri"
        run.font.size = Pt(11)
        run.font.bold = True
        run.font.color.rgb = C_SEC
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(2)
    elif line.startswith("- ") or line.startswith("* "):
        p = doc.add_paragraph(style='List Bullet')
        run = p.add_run(clean_text(line[2:].strip()))
        run.font.name = "Calibri"
        run.font.size = Pt(10)
    elif line.strip().startswith("1. ") or line.strip().startswith("2. ") or line.strip().startswith("3. ") or line.strip().startswith("4. ") or line.strip().startswith("5. ") or line.strip().startswith("6. ") or line.strip().startswith("7. ") or line.strip().startswith("8. ") or line.strip().startswith("9. ") or line.strip().startswith("10. "):
        p = doc.add_paragraph(style='List Number')
        run = p.add_run(clean_text(line.strip().split(". ", 1)[1].strip()))
        run.font.name = "Calibri"
        run.font.size = Pt(10)
    elif line.strip() == "---":
        pass
    elif line.strip():
        p = doc.add_paragraph()
        run = p.add_run(clean_text(line.strip()))
        run.font.name = "Calibri"
        run.font.size = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        
    i += 1

doc.save(docx_path)
print("Generated DOCX successfully.")
