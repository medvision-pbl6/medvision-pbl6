import io
import struct
from pathlib import Path

from fastapi.testclient import TestClient
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import (
    ExplicitVRLittleEndian,
    SecondaryCaptureImageStorage,
    generate_uid,
)

from app.modules.imaging import routes
from app.services.storage import LocalStorage
from tests.conftest import login


def synthetic_dicom() -> bytes:
    meta = FileMetaDataset()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    meta.MediaStorageSOPInstanceUID = generate_uid()
    ds = FileDataset("", {}, file_meta=meta, preamble=b"\0" * 128)
    ds.SOPClassUID = meta.MediaStorageSOPClassUID
    ds.SOPInstanceUID = meta.MediaStorageSOPInstanceUID
    ds.StudyInstanceUID = generate_uid()
    ds.SeriesInstanceUID = generate_uid()
    ds.Modality = "OT"
    ds.Rows = 2
    ds.Columns = 2
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.BitsAllocated = 16
    ds.BitsStored = 12
    ds.HighBit = 11
    ds.PixelRepresentation = 1
    ds.RescaleSlope = 2
    ds.RescaleIntercept = -10
    ds.PixelData = struct.pack("<4H", 4095, 0, 1, 2047)
    output = io.BytesIO()
    ds.save_as(output, enforce_file_format=True)
    return output.getvalue()


def test_dicom_original_pixels_permissions_and_lock(client: TestClient, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(routes, "storage", LocalStorage(str(tmp_path)))
    staff = login(client, "imaging_staff")
    patient = client.get("/api/v1/patients", headers=staff).json()["items"][0]
    study = client.post("/api/v1/studies", headers=staff, json={
        "patient_id": patient["id"], "description": "Synthetic imaging test",
    }).json()["id"]
    url = f"/api/v1/studies/{study}/dicom"
    headers = {**staff, "Content-Type": "application/dicom"}
    assert client.post(url, headers=headers, content=b"invalid").status_code == 422
    assert not list(tmp_path.rglob("*.bin"))
    original = synthetic_dicom()
    response = client.post(url, headers=headers, content=original)
    assert response.status_code == 201, response.text
    instance = response.json()
    assert "storage_key" not in instance
    root = f"/api/v1/imaging/instances/{instance['id']}"
    assert client.get(root + "/file", headers=staff).content == original
    pixels = client.get(root + "/frames/0", headers=staff)
    assert pixels.status_code == 200
    assert struct.unpack("<4f", pixels.content) == (-12, -10, -8, 4084)
    assert client.get(root + "/frames/1", headers=staff).status_code == 404
    assert client.post(url, headers=headers, content=original).status_code == 409
    assert len(list(tmp_path.rglob("*.bin"))) == 1
    assert client.post(f"/api/v1/studies/{study}/ingest", headers=staff).status_code == 200
    assert client.post(url, headers=headers, content=original).status_code == 409
    patient_headers = login(client, "patient1")
    assert client.get(root + "/file", headers=patient_headers).status_code == 403
    assert client.get(root + "/frames/0", headers=patient_headers).status_code == 403

def test_upload_limits_and_document_access(client: TestClient, tmp_path: Path, monkeypatch) -> None:
    from app.core.config import settings
    from app.modules.laboratory import documents

    local = LocalStorage(str(tmp_path))
    monkeypatch.setattr(documents, "storage", local)
    monkeypatch.setattr(settings, "MAX_UPLOAD_BYTES", 32)
    staff = login(client, "imaging_staff")
    patient = client.get("/api/v1/patients", headers=staff).json()["items"][0]
    study = client.post("/api/v1/studies", headers=staff, json={
        "patient_id": patient["id"], "description": "Synthetic document test",
    }).json()["id"]
    url = f"/api/v1/studies/{study}/documents?title=Test"
    headers = {**staff, "Content-Type": "application/pdf"}
    assert client.post(url, headers=headers, content=b"x" * 33).status_code == 413
    assert client.post(url, headers=headers, content=b"not pdf").status_code == 422
    assert not list(tmp_path.rglob("*.bin"))
    pdf = b"%PDF-1.4\nsynthetic\n%%EOF"
    response = client.post(url, headers=headers, content=pdf)
    assert response.status_code == 201, response.text
    row = response.json()
    assert "storage_key" not in row
    download = client.get(f"/api/v1/documents/{row['id']}/file", headers=staff)
    assert download.content == pdf
    assert "attachment" in download.headers["content-disposition"]
    patient_headers = login(client, "patient1")
    assert client.get(f"/api/v1/documents/{row['id']}/file", headers=patient_headers).status_code == 403
