"""Create a synthetic development study and leave it ready for doctor review.

Run inside the backend container. This script only accepts a development
environment and uses the seeded staff account plus the synthetic DICOM fixture.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pydicom
from pydicom.uid import generate_uid

BASE_URL = "http://localhost:8000/api/v1"
ORIGIN = "http://localhost:5173"


def request(path: str, method: str = "GET", payload: object | None = None, *, content_type: str = "application/json") -> object:
    data = None
    if payload is not None:
        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    headers = {"Origin": ORIGIN, "Content-Type": content_type}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = Request(BASE_URL + path, data=data, method=method, headers=headers)
    try:
        with urlopen(req, timeout=30) as response:
            return json.loads(response.read() or b"{}")
    except HTTPError as exc:
        raise RuntimeError(f"{method} {path}: {exc.code} {exc.read().decode()}") from exc


if os.environ.get("APP_ENV") != "development":
    raise RuntimeError("This helper is restricted to APP_ENV=development")

password = os.environ.get("DEV_SEED_PASSWORD")
if not password:
    raise RuntimeError("DEV_SEED_PASSWORD is required")

TOKEN = ""
login = request("/auth/login", "POST", {"email": "staff@example.com", "password": password})
TOKEN = login["access_token"]

patients = request("/patients?" + urlencode({"q": "DEMO-P001", "page_size": 10}))
patient = next((item for item in patients["items"] if item["code"] == "DEMO-P001"), None)
if patient is None:
    raise RuntimeError("Seed patient DEMO-P001 was not found")

stamp = int(time.time() * 1000)
study = request(
    "/studies",
    "POST",
    {
        "patient_id": patient["id"],
        "description": f"Synthetic READY FOR REVIEW demo {stamp}",
        "modality": "DX",
        "priority": "ROUTINE",
    },
)
study_id = study["id"]
request(
    f"/studies/{study_id}/clinical",
    "PUT",
    {
        "chief_complaint": "Synthetic complaint for review demonstration",
        "history": "No real patient data",
        "notes": "Engineering verification only",
        "symptoms": [{"name": "Synthetic symptom", "duration": "", "severity": ""}],
    },
)
request(
    f"/studies/{study_id}/laboratory",
    "POST",
    {"test_name": "Synthetic lab", "value": "1", "unit": "test", "reference_range": "0-2", "notes": ""},
)

source = Path("/tmp/medvision-synthetic.dcm")
if not source.is_file():
    raise RuntimeError("Synthetic DICOM fixture is missing; run the full browser E2E first")
dataset = pydicom.dcmread(source)
dataset.SOPInstanceUID = generate_uid()
dataset.file_meta.MediaStorageSOPInstanceUID = dataset.SOPInstanceUID
dataset.StudyInstanceUID = generate_uid()
dataset.SeriesInstanceUID = generate_uid()
dicom = Path("/tmp/medvision-ready-review.dcm")
dataset.save_as(dicom, enforce_file_format=True)
request(f"/studies/{study_id}/dicom", "POST", dicom.read_bytes(), content_type="application/dicom")
request(f"/studies/{study_id}/ingest", "POST")
request(f"/studies/{study_id}/ai-jobs", "POST", {"idempotency_key": f"ready-review-{stamp}"})

deadline = time.monotonic() + 120
while time.monotonic() < deadline:
    ai = request(f"/studies/{study_id}/ai")
    status = ai["jobs"][0]["status"]
    if status == "FAILED":
        raise RuntimeError(json.dumps(ai))
    if status == "COMPLETED":
        break
    time.sleep(1)
else:
    raise RuntimeError("AI processing timed out")

request(f"/studies/{study_id}/hermes-runs", "POST")
while time.monotonic() < deadline:
    hermes = request(f"/studies/{study_id}/hermes")
    status = hermes["runs"][0]["status"]
    if status == "FAILED":
        raise RuntimeError(json.dumps(hermes))
    if status == "COMPLETED":
        break
    time.sleep(1)
else:
    raise RuntimeError("Hermes processing timed out")

ready = request(f"/studies/{study_id}")
if ready["status"] != "READY_FOR_REVIEW":
    raise RuntimeError(f"Expected READY_FOR_REVIEW, got {ready['status']}")

print(json.dumps({"study_id": study_id, "study_code": ready["code"], "status": ready["status"]}))
