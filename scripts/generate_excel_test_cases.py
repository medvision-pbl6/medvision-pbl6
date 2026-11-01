# -*- coding: utf-8 -*-
"""
MedVision AI - Excel Test Cases Generator (21 Sheets)
Creates: docs/PROJECT-PRESENTATION/MedVision_Test_Cases.xlsx
"""

import os
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

OUTPUT_PATH = Path("docs/PROJECT-PRESENTATION/MedVision_Test_Cases.xlsx")
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

wb = openpyxl.Workbook()
# remove default sheet later or rename it
wb.remove(wb.active)

# Color Palette (Medical Dark Blue & Clean Accents)
HEADER_FILL = PatternFill(start_color="123B5D", end_color="123B5D", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")

SECTION_FILL = PatternFill(start_color="DEF0FA", end_color="DEF0FA", fill_type="solid")
SECTION_FONT = Font(name="Calibri", size=11, bold=True, color="123B5D")

PASS_FILL = PatternFill(start_color="D1FAE5", end_color="D1FAE5", fill_type="solid")
PASS_FONT = Font(name="Calibri", size=10, bold=True, color="065F46")

FAIL_FILL = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
FAIL_FONT = Font(name="Calibri", size=10, bold=True, color="991B1B")

WARN_FILL = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
WARN_FONT = Font(name="Calibri", size=10, bold=True, color="92400E")

DATA_FONT = Font(name="Calibri", size=10, color="1F2937")
BOLD_DATA_FONT = Font(name="Calibri", size=10, bold=True, color="1F2937")

THIN_BORDER = Border(
    left=Side(style='thin', color='E2E8F0'),
    right=Side(style='thin', color='E2E8F0'),
    top=Side(style='thin', color='E2E8F0'),
    bottom=Side(style='thin', color='E2E8F0')
)

def format_sheet(ws, title, headers, data, status_col_idx=None):
    ws.title = title
    ws.views.sheetView[0].showGridLines = True
    
    # Title banner
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    title_cell = ws.cell(row=1, column=1, value=f"MEDVISION AI PLATFORM — {title.upper()}")
    title_cell.font = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
    title_cell.fill = PatternFill(start_color="0F2942", end_color="0F2942", fill_type="solid")
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 35
    
    # Header row
    ws.row_dimensions[2].height = 28
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=2, column=col_idx, value=header)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER

    # Data rows
    for row_idx, row_data in enumerate(data, start=3):
        ws.row_dimensions[row_idx].height = 22
        for col_idx, val in enumerate(row_data, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.font = DATA_FONT
            cell.border = THIN_BORDER
            
            # Text alignment logic
            str_val = str(val) if val is not None else ""
            if str_val in ["PASS", "PASSED"]:
                cell.fill = PASS_FILL
                cell.font = PASS_FONT
                cell.alignment = Alignment(horizontal="center", vertical="center")
            elif str_val in ["FAIL", "FAILED"]:
                cell.fill = FAIL_FILL
                cell.font = FAIL_FONT
                cell.alignment = Alignment(horizontal="center", vertical="center")
            elif str_val in ["PLANNED", "NOT TESTED", "DEFERRED"]:
                cell.fill = WARN_FILL
                cell.font = WARN_FONT
                cell.alignment = Alignment(horizontal="center", vertical="center")
            elif col_idx == 1 and ("ID" in headers[0] or "Code" in headers[0]):
                cell.font = BOLD_DATA_FONT
                cell.alignment = Alignment(horizontal="center", vertical="center")
            elif len(str_val) < 15 and not (" " in str_val and len(str_val) > 8):
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                
    # Freeze panes below header
    ws.freeze_panes = "A3"
    
    # Auto-adjust column widths
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
        for cell in col:
            if cell.row == 1:
                continue
            v = str(cell.value or "")
            lines = v.split("\n")
            line_len = max(len(l) for l in lines) if lines else 0
            if line_len > max_len:
                max_len = line_len
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 48)

print("Formatting helper ready.")

