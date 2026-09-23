"""Input checks shared by the Web adapter and external chest X-ray AI contract."""

from pathlib import Path

import pydicom


def dicom_compatibility_code(path: Path) -> str:
    """Return an empty string when a DICOM can be submitted to the current model."""
    try:
        dataset = pydicom.dcmread(path, stop_before_pixels=True)
        if str(dataset.get("Modality", "")).upper() not in {"DX", "CR"}:
            return "AI_UNSUPPORTED_MODALITY"
        if str(dataset.get("ViewPosition", "")).upper() not in {"PA", "AP"}:
            return "AI_UNSUPPORTED_VIEW"
        if str(dataset.get("PhotometricInterpretation", "")) not in {"MONOCHROME1", "MONOCHROME2"}:
            return "AI_UNSUPPORTED_PHOTOMETRIC"
        if int(dataset.get("NumberOfFrames", 1)) != 1:
            return "AI_IMAGE_METADATA_MISMATCH"
    except (AttributeError, TypeError, ValueError, OSError):
        return "AI_INVALID_DICOM"
    return ""
