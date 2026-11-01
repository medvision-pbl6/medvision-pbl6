# -*- coding: utf-8 -*-
"""
MedVision AI - Master Presentation Materials Generator
Generates:
1. MedVision_Project_Overview.md
2. MedVision_PTTK.md
3. MedVision_Test_Case.md
4. MedVision_Test_Cases.xlsx (21 sheets)
5. MedVision_PTTK.docx & MedVision_PTTK.pdf
6. MedVision_Test_Case.docx & MedVision_Test_Case.pdf
"""

import os
import sys
import json
import subprocess
from pathlib import Path

# Ensure output directory exists
OUTPUT_DIR = Path("docs/PROJECT-PRESENTATION")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print(f"Output directory initialized at: {OUTPUT_DIR.resolve()}")

