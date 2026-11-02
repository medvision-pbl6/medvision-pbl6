# -*- coding: utf-8 -*-
"""
MedVision AI - Build Test Case DOCX and PDF from Markdown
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
md_path = OUTPUT_DIR / "MedVision_Test_Case.md"
html_path = OUTPUT_DIR / "MedVision_Test_Case.html"
pdf_path = OUTPUT_DIR / "MedVision_Test_Case.pdf"
docx_path = OUTPUT_DIR / "MedVision_Test_Case.docx"

with open(md_path, "r", encoding="utf-8") as f:
    md_text = f.read()

# 1. Convert to HTML
html_body = markdown.markdown(md_text, extensions=['tables', 'fenced_code', 'toc'])

html_template = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<title>Bộ Test Case & Kết Quả Kiểm Thử Thực Tế MedVision AI</title>
<style>
  @page {{
    size: A4;
    margin: 18mm 14mm 18mm 14mm;
    @bottom-right {{
      content: counter(page);
    }}
  }}
  body {{
    font-family: 'Segoe UI', Arial, sans-serif;
    color: #1F2937;
    line-height: 1.55;
    font-size: 10.5pt;
    background: #FFFFFF;
  }}
  h1 {{
    color: #0F2942;
    border-bottom: 3px solid #123B5D;
    padding-bottom: 6px;
    font-size: 18pt;
    margin-top: 20px;
    page-break-after: avoid;
  }}
  h2 {{
    color: #123B5D;
    border-left: 5px solid #123B5D;
    padding-left: 10px;
    font-size: 14pt;
    margin-top: 24px;
    margin-bottom: 10px;
    page-break-after: avoid;
  }}
  h3 {{
    color: #1E3A8A;
    font-size: 12pt;
    margin-top: 16px;
    page-break-after: avoid;
  }}
  h4 {{
    color: #0284C7;
    font-size: 11pt;
    margin-top: 14px;
    page-break-after: avoid;
    background: #F0F9FF;
    padding: 4px 8px;
    border-radius: 4px;
    border-left: 3px solid #0284C7;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 14px 0;
    font-size: 9.5pt;
    page-break-inside: avoid;
  }}
  th, td {{
    border: 1px solid #CBD5E1;
    padding: 6px 8px;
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
    font-size: 9pt;
  }}
  pre {{
    padding: 10px;
    border-radius: 6px;
    border: 1px solid #E2E8F0;
    overflow-x: auto;
    page-break-inside: avoid;
    line-height: 1.35;
  }}
  ul, ol {{
    margin-top: 4px;
    margin-bottom: 8px;
    padding-left: 20px;
  }}
  li {{
    margin-bottom: 3px;
  }}
  hr {{
    border: none;
    border-top: 1px solid #E2E8F0;
    margin: 18px 0;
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
    return re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F]', '', str(text))

doc = docx.Document()

# Adjust margins
sections = doc.sections
for s in sections:
    s.top_margin = Inches(0.8)
    s.bottom_margin = Inches(0.8)
    s.left_margin = Inches(0.8)
    s.right_margin = Inches(0.8)

C_DARK = RGBColor(18, 59, 93)     # #123B5D
C_SEC = RGBColor(30, 58, 138)     # #1E3A8A
C_MUTED = RGBColor(31, 41, 55)    # #1F2937

lines = md_text.split("\n")
i = 0
in_table = False
table_lines = []
in_code = False
code_lines = []

while i < len(lines):
    line = lines[i]
    
    if line.startswith("```"):
        if in_code:
            in_code = False
            code_text = "\n".join(code_lines)
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.2)
            run = p.add_run(code_text)
            run.font.name = "Consolas"
            run.font.size = Pt(8.5)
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
        
    if line.strip().startswith("|") and line.strip().endswith("|"):
        table_lines.append(line)
        i += 1
        if i < len(lines) and lines[i].strip().startswith("|"):
            continue
        else:
            rows_data = []
            for tl in table_lines:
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
                            if r_idx == 0:
                                tcPr = cell._element.get_or_add_tcPr()
                                shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="123B5D"/>')
                                tcPr.append(shd)
                                for p in cell.paragraphs:
                                    for r in p.runs:
                                        r.font.bold = True
                                        r.font.color.rgb = RGBColor(255, 255, 255)
                                        r.font.size = Pt(9)
                            else:
                                for p in cell.paragraphs:
                                    for r in p.runs:
                                        r.font.size = Pt(8.5)
                doc.add_paragraph()
            table_lines = []
            continue

    if line.startswith("# "):
        p = doc.add_paragraph()
        run = p.add_run(clean_text(line[2:].strip()))
        run.font.name = "Calibri"
        run.font.size = Pt(18)
        run.font.bold = True
        run.font.color.rgb = C_DARK
        p.paragraph_format.space_after = Pt(10)
    elif line.startswith("## "):
        p = doc.add_paragraph()
        run = p.add_run(clean_text(line[3:].strip()))
        run.font.name = "Calibri"
        run.font.size = Pt(14)
        run.font.bold = True
        run.font.color.rgb = C_DARK
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
    elif line.startswith("### "):
        p = doc.add_paragraph()
        run = p.add_run(clean_text(line[4:].strip()))
        run.font.name = "Calibri"
        run.font.size = Pt(11.5)
        run.font.bold = True
        run.font.color.rgb = C_SEC
        p.paragraph_format.space_before = Pt(9)
        p.paragraph_format.space_after = Pt(3)
    elif line.startswith("#### "):
        p = doc.add_paragraph()
        run = p.add_run(clean_text(line[5:].strip()))
        run.font.name = "Calibri"
        run.font.size = Pt(10.5)
        run.font.bold = True
        run.font.color.rgb = C_SEC
        p.paragraph_format.space_before = Pt(7)
        p.paragraph_format.space_after = Pt(2)
    elif line.startswith("- ") or line.startswith("* "):
        p = doc.add_paragraph(style='List Bullet')
        run = p.add_run(clean_text(line[2:].strip()))
        run.font.name = "Calibri"
        run.font.size = Pt(9.5)
    elif line.strip().startswith("1. ") or line.strip().startswith("2. ") or line.strip().startswith("3. ") or line.strip().startswith("4. ") or line.strip().startswith("5. ") or line.strip().startswith("6. ") or line.strip().startswith("7. "):
        p = doc.add_paragraph(style='List Number')
        run = p.add_run(clean_text(line.strip().split(". ", 1)[1].strip()))
        run.font.name = "Calibri"
        run.font.size = Pt(9.5)
    elif line.strip() == "---":
        pass
    elif line.strip():
        p = doc.add_paragraph()
        run = p.add_run(clean_text(line.strip()))
        run.font.name = "Calibri"
        run.font.size = Pt(9.5)
        p.paragraph_format.space_after = Pt(3)
        
    i += 1

doc.save(docx_path)
print("Generated DOCX successfully.")

