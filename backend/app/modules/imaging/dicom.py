"""Bounded monochrome, native little-endian DICOM ingestion for the MVP."""
import math
import struct
from pathlib import Path
from typing import Any

import pydicom
from pydicom.dataset import FileDataset
from pydicom.uid import UID

from app.core.errors import DomainError

SUPPORTED_SYNTAXES = {"1.2.840.10008.1.2", "1.2.840.10008.1.2.1"}


def read_dicom(path: Path) -> FileDataset:
    try:
        ds = pydicom.dcmread(path, force=False)
        for field in ("StudyInstanceUID", "SeriesInstanceUID", "SOPInstanceUID", "SOPClassUID"):
            if not UID(str(getattr(ds, field, ""))).is_valid:
                raise ValueError("Missing or invalid UID")
        if str(ds.file_meta.TransferSyntaxUID) not in SUPPORTED_SYNTAXES:
            raise DomainError("UNSUPPORTED_DICOM", "Only native little-endian DICOM is supported", 415)
        rows, columns, frames = int(ds.Rows), int(ds.Columns), int(ds.get("NumberOfFrames", 1))
        bits, stored = int(ds.BitsAllocated), int(ds.BitsStored)
        if (not 0 < rows <= 4096 or not 0 < columns <= 4096 or not 0 < frames <= 128
                or bits not in {8, 16} or not 0 < stored <= bits or int(ds.HighBit) != stored - 1
                or int(ds.PixelRepresentation) not in {0, 1}
                or int(ds.SamplesPerPixel) != 1 or str(ds.PhotometricInterpretation) not in {"MONOCHROME1", "MONOCHROME2"}):
            raise DomainError("UNSUPPORTED_DICOM", "Unsupported pixel format or dimensions", 415)
        expected = rows * columns * frames * bits // 8
        if len(ds.PixelData) != expected + expected % 2:
            raise ValueError("Pixel length mismatch")
        if not all(math.isfinite(float(ds.get(k, d))) for k, d in (("RescaleSlope", 1), ("RescaleIntercept", 0))):
            raise ValueError("Non-finite scaling")
        return ds
    except DomainError:
        raise
    except Exception as exc:
        raise DomainError("INVALID_DICOM", "Invalid DICOM file or missing required metadata", 422) from exc


def first_number(value: Any, default: float) -> float:
    try:
        number = float(value[0] if isinstance(value, (list, pydicom.multival.MultiValue)) else value)
        return number if math.isfinite(number) else default
    except (TypeError, ValueError):
        return default


def metadata(ds: FileDataset) -> dict[str, Any]:
    return {
        "sop_instance_uid": str(ds.SOPInstanceUID), "sop_class_uid": str(ds.SOPClassUID),
        "transfer_syntax_uid": str(ds.file_meta.TransferSyntaxUID),
        "rows": int(ds.Rows), "columns": int(ds.Columns), "frames": int(ds.get("NumberOfFrames", 1)),
        "bits_allocated": int(ds.BitsAllocated), "pixel_representation": int(ds.PixelRepresentation),
        "photometric": str(ds.PhotometricInterpretation),
        "window_center": first_number(ds.get("WindowCenter"), 128),
        "window_width": max(1, first_number(ds.get("WindowWidth"), 256)),
    }


def frame_bytes(path: Path, index: int) -> bytes:
    ds = read_dicom(path)
    if index < 0 or index >= int(ds.get("NumberOfFrames", 1)):
        raise DomainError("NOT_FOUND", "Frame not found", 404)
    count = int(ds.Rows) * int(ds.Columns)
    width = int(ds.BitsAllocated) // 8
    stored = int(ds.BitsStored)
    raw = ds.PixelData[index * count * width:(index + 1) * count * width]
    mask = (1 << stored) - 1
    sign = 1 << (stored - 1)
    slope, intercept = float(ds.get("RescaleSlope", 1)), float(ds.get("RescaleIntercept", 0))
    result = bytearray(count * 4)
    for offset, (value,) in enumerate(struct.iter_unpack("<B" if width == 1 else "<H", raw)):
        value &= mask
        if int(ds.PixelRepresentation) and value & sign:
            value -= 1 << stored
        scaled = value * slope + intercept
        if not math.isfinite(scaled) or abs(scaled) > 3.4e38:
            raise DomainError("INVALID_DICOM", "Pixel scaling is outside the supported range", 422)
        struct.pack_into("<f", result, offset * 4, scaled)
    return bytes(result)



def display_metadata(path: Path) -> dict[str, Any]:
    ds = pydicom.dcmread(path, stop_before_pixels=True)
    spacing = [float(v) for v in ds.get("PixelSpacing", [1, 1])]
    if len(spacing) != 2 or not all(math.isfinite(v) and v > 0 for v in spacing):
        spacing = [1, 1]
    from app.integrations.ai.compatibility import dicom_compatibility_code

    return {"row_pixel_spacing": spacing[0], "column_pixel_spacing": spacing[1],
            "modality": str(ds.get("Modality", "OT")), "view_position": str(ds.get("ViewPosition", "")),
            "body_part_examined": str(ds.get("BodyPartExamined", "")),
            "ai_compatibility_code": dicom_compatibility_code(path),
            "spacing_calibrated": "PixelSpacing" in ds}
