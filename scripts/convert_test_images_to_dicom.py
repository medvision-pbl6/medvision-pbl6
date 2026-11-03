#!/usr/bin/env python3
"""Convert 100 MedVision test PNG images into AI-compatible DICOM (DX/PA) files."""

import csv
import os
from pathlib import Path
from PIL import Image
import numpy as np
import pydicom
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid

BASE_DIR = Path(__file__).resolve().parent.parent
SOURCE_DIR = Path("/Users/ngovanhuy/.gemini/antigravity/brain/19e651d2-ff1b-49b6-b818-32b837445f0d/scratch/medvision_test_100")
DEST_DIR = BASE_DIR / "test_data" / "dicom"

def convert_png_to_dcm(png_path: Path, dcm_path: Path, image_id: str, label_hint: str) -> None:
    dcm_path.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(png_path) as im:
        gray = im.convert("L")
        arr = np.array(gray, dtype=np.uint8)

    meta = FileMetaDataset()
    meta.MediaStorageSOPClassUID = "1.2.840.10008.5.1.4.1.1.1.1"  # Digital X-Ray Image Storage - Presentation
    meta.MediaStorageSOPInstanceUID = generate_uid()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    meta.ImplementationClassUID = generate_uid()

    ds = FileDataset(str(dcm_path), {}, file_meta=meta, preamble=b"\x00" * 128)
    ds.PatientID = image_id
    sanitized_hint = "".join(c if c.isalnum() else "_" for c in label_hint)[:64]
    ds.PatientName = f"TEST^{sanitized_hint}"
    ds.StudyInstanceUID = generate_uid()
    ds.SeriesInstanceUID = generate_uid()
    ds.SOPInstanceUID = meta.MediaStorageSOPInstanceUID
    ds.SOPClassUID = meta.MediaStorageSOPClassUID
    ds.Modality = "DX"
    ds.ViewPosition = "PA"
    ds.StudyDate = "20261103"
    ds.SeriesDescription = f"Chest X-ray PA ({label_hint})"
    ds.StudyDescription = f"MedVision Evaluation - {label_hint}"
    ds.Rows, ds.Columns = arr.shape
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.SamplesPerPixel = 1
    ds.BitsAllocated = 8
    ds.BitsStored = 8
    ds.HighBit = 7
    ds.PixelRepresentation = 0
    ds.WindowCenter = 128
    ds.WindowWidth = 256
    ds.RescaleIntercept = "0"
    ds.RescaleSlope = "1"
    ds.PixelData = arr.tobytes()

    ds.save_as(str(dcm_path))

def main():
    print(f"Source directory: {SOURCE_DIR}")
    print(f"Target directory: {DEST_DIR}")

    gt_file = SOURCE_DIR / "ground_truth_14_labels.csv"
    if not gt_file.exists():
        raise FileNotFoundError(f"Missing {gt_file}")

    with open(gt_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    print(f"Converting {len(rows)} test images...")
    count = 0
    for r in rows:
        rel_png = r["file"]
        png_path = SOURCE_DIR / rel_png
        image_id = r["image_id"]
        target_finding = r.get("target_finding", "NONE")
        grp = r.get("group", "UNKNOWN")

        # Destination path mirroring structure
        dcm_name = Path(rel_png).stem + ".dcm"
        if grp == "ALL_ZERO":
            dcm_path = DEST_DIR / "all_zero" / dcm_name
            hint = "ALL_ZERO"
        else:
            dcm_path = DEST_DIR / "positive" / dcm_name
            hint = target_finding

        convert_png_to_dcm(png_path, dcm_path, image_id, hint)
        count += 1

    print(f"Successfully converted {count} images to DICOM!")

if __name__ == "__main__":
    main()

