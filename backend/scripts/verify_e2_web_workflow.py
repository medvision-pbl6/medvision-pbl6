"""Run one complete development Web workflow with generated, nonclinical DICOM.

This creates a new study under the seeded DEMO-P001 account. It never reads
patient files, changes clinical provider gates, or invokes a live Hermes model.
"""

from __future__ import annotations

import io
import json
import sys
import time
from array import array
from pathlib import Path
from uuid import uuid4

import httpx
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import (
    ExplicitVRLittleEndian,
    SecondaryCaptureImageStorage,
    generate_uid,
)

from app.core.config import settings
from app.integrations.canonical_v1 import CANONICAL_CLASSES

E2_SHA256 = "cdbf31bec73904c334f39dd1bac3cd850cc1f3f43dc8a278b659109db12a804a"
E2_VERSION = "v4-e2-beta099-best-epoch-11"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def synthetic_dicom() -> bytes:
    """A deterministic gradient with fresh DICOM identifiers; no patient fields."""
    rows, columns = 512, 768
    meta = FileMetaDataset()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    meta.MediaStorageSOPInstanceUID = generate_uid()
    ds = FileDataset("synthetic-e2", {}, file_meta=meta, preamble=b"\0" * 128)
    ds.SOPClassUID = meta.MediaStorageSOPClassUID
    ds.SOPInstanceUID = meta.MediaStorageSOPInstanceUID
    ds.StudyInstanceUID = generate_uid()
    ds.SeriesInstanceUID = generate_uid()
    ds.Modality = "DX"
    ds.ViewPosition = "PA"
    ds.BodyPartExamined = "CHEST"
    ds.Rows, ds.Columns = rows, columns
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.BitsAllocated = ds.BitsStored = 16
    ds.HighBit = 15
    ds.PixelRepresentation = 0
    ds.WindowCenter = 2048
    ds.WindowWidth = 4096
    ds.PixelSpacing = [1, 1]
    pixels = array("H", ((row * 3 + column * 2) % 4096
                         for row in range(rows) for column in range(columns)))
    if sys.byteorder != "little":
        pixels.byteswap()
    ds.PixelData = pixels.tobytes()
    stream = io.BytesIO()
    ds.save_as(stream, enforce_file_format=True)
    return stream.getvalue()


def require(condition: bool, code: str) -> None:
    if not condition:
        raise RuntimeError(code)


def main() -> None:
    require(settings.APP_ENV == "development", "DEVELOPMENT_ONLY")
    require(settings.ai_provider == "http" and settings.hermes_provider == "mock",
            "E2_HTTP_AND_MOCK_HERMES_REQUIRED")
    require(settings.AI_EXPECTED_CHECKPOINT_SHA256 == E2_SHA256, "E2_CHECKPOINT_REQUIRED")
    require(len(settings.DEV_SEED_PASSWORD) >= 12, "DEMO_PASSWORD_REQUIRED")
    started = time.monotonic()
    client = httpx.Client(base_url="http://127.0.0.1:8000/api/v1", timeout=30,
                          trust_env=False, headers={"Origin": "http://localhost:5173"})

    def login(role: str) -> dict[str, str]:
        response = client.post("/auth/login", json={"email": f"{role}@example.com",
                                                   "password": settings.DEV_SEED_PASSWORD})
        require(response.status_code == 200, f"LOGIN_{role.upper()}_{response.status_code}")
        return {"Authorization": "Bearer " + response.json()["access_token"]}

    def request(method: str, path: str, headers: dict[str, str], **kwargs):
        response = client.request(method, path, headers=headers, **kwargs)
        if response.status_code >= 400:
            try:
                detail = response.json().get("detail", "")
                if not isinstance(detail, str):
                    detail = ""
            except ValueError:
                detail = ""
            raise RuntimeError(f"{method} {path} HTTP_{response.status_code} {detail[:100]}")
        if response.headers.get("content-type", "").startswith("application/json"):
            return response.json()
        return response.content

    staff = login("staff")
    patients = request("GET", "/patients?q=DEMO-P001", staff)["items"]
    demo = next((row for row in patients if row["code"] == "DEMO-P001"), None)
    require(demo is not None and demo["full_name"] == "Demo Patient 1", "DEMO_PATIENT_REQUIRED")
    study = request("POST", "/studies", staff,
                    json={"patient_id": demo["id"],
                          "description": f"SYNTHETIC E2 WEB TEST {uuid4().hex[:12]} — NOT FOR CLINICAL USE"})
    prefix = f"/studies/{study['id']}"
    request("PUT", prefix + "/clinical", staff,
            json={"chief_complaint": "Synthetic input only", "history": "No real patient data",
                  "notes": "Engineering verification; no diagnosis"})
    request("POST", prefix + "/laboratory", staff,
            json={"test_name": "Synthetic laboratory", "value": "1", "unit": "test"})
    image = request("POST", prefix + "/dicom",
                    {**staff, "Content-Type": "application/dicom"}, content=synthetic_dicom())
    require(request("POST", prefix + "/ingest", staff)["status"] == "INGESTED", "INGEST_FAILED")

    key = uuid4().hex
    job = request("POST", prefix + "/ai-jobs", staff, json={"idempotency_key": key})
    repeated = request("POST", prefix + "/ai-jobs", staff, json={"idempotency_key": key})
    require(job["id"] == repeated["id"], "IDEMPOTENCY_FAILED")
    states: list[str] = []
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        ai = request("GET", prefix + "/ai", staff)
        status = ai["jobs"][0]["status"]
        if status not in states:
            states.append(status)
        if status in {"COMPLETED", "FAILED"}:
            break
        time.sleep(1)
    else:
        raise RuntimeError(f"AI_JOB_TIMEOUT:{states}")
    require(status == "COMPLETED" and len(ai["results"]) == 1, f"AI_JOB_{status}")
    result = ai["results"][0]
    require(result["is_mock"] is False and result["provenance"]["provider"] == "real",
            "REAL_AI_PROVENANCE_MISSING")
    require(result["provenance"]["checkpoint_sha256"] == E2_SHA256
            and result["model"]["version"] == E2_VERSION, "E2_MODEL_MISMATCH")
    require(result["provenance"]["request_id"] == ai["jobs"][0]["id"], "AI_REQUEST_ID_MISMATCH")
    findings = result["findings"]
    labels = [row["label"] for row in findings]
    require(result["provenance"]["ordered_labels"] == list(CANONICAL_CLASSES)
            and len(labels) == len(CANONICAL_CLASSES)
            and set(labels) == set(CANONICAL_CLASSES), "FINDING_LABELS_MISMATCH")
    require(all(row["instance_id"] == image["id"] and row["threshold"] is not None
                and row["positive"] == (row["probability"] >= row["threshold"])
                and len(row["localizations"]) == 1 for row in findings), "FINDING_INTEGRITY_FAILED")
    for finding in findings:
        artifact = request("GET", finding["localizations"][0]["artifact_url"], staff)
        require(artifact.startswith(PNG_MAGIC), "HEATMAP_ARTIFACT_INVALID")
    frame = request("GET", f"/imaging/instances/{image['id']}/frames/0", staff)
    require(len(frame) == 512 * 768 * 4, "ORIGINAL_VIEWER_FRAME_INVALID")
    original_ai = json.dumps(result, sort_keys=True)

    blocked = client.post(prefix + "/hermes-runs", headers=staff)
    require(blocked.status_code == 409
            and blocked.json().get("error", {}).get("code") == "HERMES_CLINICAL_PROVIDER_NOT_APPROVED",
            "HERMES_CLINICAL_GATE_MISSING")
    hermes = request("GET", prefix + "/hermes", staff)
    require(not hermes["runs"] and not hermes["assessments"], "MOCK_HERMES_CREATED_FOR_REAL_AI")

    doctor = login("doctor")
    require(request("POST", prefix + "/review-without-hermes", doctor)["status"] == "READY_FOR_REVIEW",
            "INDEPENDENT_REVIEW_FALLBACK_FAILED")
    request("POST", prefix + "/review/start", doctor)
    for index, finding in enumerate(findings):
        action = "EDIT" if index == 0 else "REJECT" if index == 1 else "ACCEPT"
        request("POST", prefix + "/review/items", doctor,
                json={"original_finding_id": finding["id"], "action": action,
                      "correction": "Synthetic doctor correction" if action == "EDIT" else "",
                      "reason": "Engineering verification only" if action in {"EDIT", "REJECT"} else ""})
    request("POST", prefix + "/review/items", doctor,
            json={"action": "ADD", "correction": "Synthetic doctor finding"})
    require(request("POST", prefix + "/review/complete", doctor)["status"] == "REVIEWED",
            "REVIEW_INCOMPLETE")
    report = request("POST", prefix + "/reports", doctor,
                     json={"content": "SYNTHETIC E2 WEB TEST — NOT FOR CLINICAL USE. "
                                      "Doctor-authored development report."})
    patient = login("patient1")
    released = f"/reports/released/{report['id']}"
    require(client.get(released, headers=patient).status_code == 404, "DRAFT_VISIBLE_TO_PATIENT")
    confirmation = {"confirmed": True, "revision": report["revision"]}
    request("POST", f"/reports/{report['id']}/sign", doctor, json=confirmation)
    request("POST", f"/reports/{report['id']}/release", doctor, json=confirmation)
    require(request("GET", released, patient)["content"] == report["content"],
            "RELEASED_REPORT_NOT_VISIBLE")
    require(client.get(findings[0]["localizations"][0]["artifact_url"], headers=patient).status_code == 403,
            "PATIENT_AI_ARTIFACT_EXPOSED")
    require(client.get(released, headers=login("patient2")).status_code == 404,
            "OTHER_PATIENT_REPORT_EXPOSED")
    require(json.dumps(request("GET", prefix + "/ai", doctor)["results"][0], sort_keys=True) == original_ai,
            "AI_RESULT_MUTATED_AFTER_REVIEW")

    evidence = {"status": "E2_WEB_WORKFLOW_PASS", "study_id": study["id"],
                "study_code": study["code"], "model_version": E2_VERSION,
                "checkpoint_sha256": E2_SHA256, "ai_job_states": states,
                "findings": len(findings), "heatmaps": len(findings),
                "hermes_mode": "clinical_gate_blocked", "hermes_assessments": 0,
                "doctor_actions": ["ACCEPT", "EDIT", "REJECT", "ADD"],
                "report_released": True, "patient_isolation": True,
                "ai_immutable_after_review": True,
                "elapsed_seconds": round(time.monotonic() - started, 2)}
    Path("/tmp/medvision-e2-web-workflow.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence, sort_keys=True))


if __name__ == "__main__":
    main()
