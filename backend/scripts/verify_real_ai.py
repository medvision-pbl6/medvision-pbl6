"""Development-only live HTTP/Celery verification with a nonclinical DICOM."""
import io
import json
import time
from pathlib import Path
from uuid import uuid4

import httpx
import pydicom
from pydicom.uid import generate_uid

from app.core.config import settings


def main():
    assert settings.APP_ENV == "development" and settings.ai_provider == "http"
    client = httpx.Client(base_url="http://localhost:8000/api/v1", timeout=30,
                          headers={"Origin": "http://localhost:5173"})
    def login(role):
        response = client.post("/auth/login", json={"email":role+"@example.com", "password":settings.DEV_SEED_PASSWORD})
        response.raise_for_status()
        return {"Authorization":"Bearer "+response.json()["access_token"]}
    def call(method, path, headers, **kwargs):
        response = client.request(method, path, headers=headers, **kwargs)
        response.raise_for_status()
        return response.json() if response.headers.get("content-type","").startswith("application/json") else response.content
    staff = login("staff")
    patient = next(p for p in call("GET", "/patients", staff)["items"] if p["code"] == "DEMO-P001")
    study = call("POST", "/studies", staff, json={"patient_id":patient["id"], "description":"Nonclinical real AI integration verification"})
    prefix = "/studies/"+study["id"]
    call("PUT", prefix+"/clinical", staff, json={"chief_complaint":"Synthetic symptom for integration test", "history":"No real patient", "notes":"Engineering verification"})
    call("POST", prefix+"/laboratory", staff, json={"test_name":"Synthetic test", "value":"1", "unit":"test"})
    ds = pydicom.dcmread("/tmp/medvision-synthetic.dcm")
    ds.SOPInstanceUID = generate_uid(); ds.file_meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID
    ds.StudyInstanceUID = generate_uid(); ds.SeriesInstanceUID = generate_uid()
    stream = io.BytesIO(); ds.save_as(stream, enforce_file_format=True); raw = stream.getvalue()
    image = call("POST", prefix+"/dicom", {**staff,"Content-Type":"application/dicom"}, content=raw)
    call("POST", prefix+"/ingest", staff)
    key = uuid4().hex
    job = call("POST", prefix+"/ai-jobs", staff, json={"idempotency_key":key})
    assert call("POST", prefix+"/ai-jobs", staff, json={"idempotency_key":key})["id"] == job["id"]
    states = ["QUEUED"]; started=time.monotonic()
    for _ in range(120):
        ai = call("GET", prefix+"/ai", staff)
        status = ai["jobs"][0]["status"]
        if status not in states: states.append(status)
        if status in {"COMPLETED","FAILED"}: break
        time.sleep(1)
    assert status == "COMPLETED", ai
    result = ai["results"][0]
    assert len(ai["results"]) == 1 and not result["is_mock"]
    assert result["provenance"]["provider"] == "real" and len(result["findings"]) == 14
    expected=json.loads(Path("/tmp/model-audit.json").read_text())
    by_label={f["label"]:f for f in result["findings"]}
    differences=[abs(by_label[label]["probability"]-score) for label,score in zip(expected["labels"],expected["scores"])]
    assert max(differences) <= 1e-6
    artifact = result["findings"][0]["localizations"][0]["artifact_url"]
    png=call("GET", artifact, staff)
    assert png[:8] == bytes.fromhex("89504e470d0a1a0a")
    call("POST", prefix+"/hermes-runs", staff)
    for _ in range(60):
        hermes=call("GET", prefix+"/hermes",staff)
        if hermes["runs"][0]["status"] in {"COMPLETED","FAILED"}: break
        time.sleep(1)
    assert hermes["runs"][0]["status"] == "COMPLETED"
    assert hermes["runs"][0]["ai_result_id"] == result["id"]
    assert hermes["assessments"][0]["is_mock"]
    doctor=login("doctor")
    assert call("GET", "/studies?status=READY_FOR_REVIEW", doctor)["items"]
    call("POST", prefix+"/review/start",doctor)
    for index,finding in enumerate(result["findings"]):
        action=["EDIT","REJECT","ACCEPT"][min(index,2)]
        call("POST",prefix+"/review/items",doctor,json={"original_finding_id":finding["id"],"action":action,
              "correction":"Independent doctor test correction" if action=="EDIT" else "",
              "reason":"Synthetic engineering review; not a diagnosis"})
    call("POST",prefix+"/review/items",doctor,json={"action":"ADD","correction":"Independent synthetic doctor finding"})
    call("POST",prefix+"/review/complete",doctor)
    report=call("POST",prefix+"/reports",doctor,json={"content":"Nonclinical real-AI end-to-end verification. Doctor-authored test report."})
    patient_headers=login("patient1")
    released="/reports/released/"+report["id"]
    assert client.get(released,headers=patient_headers).status_code==404
    for action in ["sign","release"]:
        call("POST","/reports/"+report["id"]+"/"+action,doctor,json={"confirmed":True,"revision":1})
    assert call("GET",released,patient_headers)["content"]==report["content"]
    assert client.get(artifact,headers=patient_headers).status_code==403
    assert client.get(released,headers=login("patient2")).status_code==404
    assert call("GET",prefix+"/ai",doctor)["results"][0]==result
    info={"study_id":study["id"],"study_code":study["code"],"image_id":image["id"],"ai_job_id":job["id"],
          "ai_run_id":ai["runs"][0]["id"],"ai_result_id":result["id"],"report_id":report["id"],
          "model_version":result["model"]["version"],"checkpoint_sha256":result["provenance"]["checkpoint_sha256"],
          "job_states_observed":states,"max_absolute_score_difference":max(differences),
          "heatmaps":sum(len(f["localizations"]) for f in result["findings"]),
          "hermes_mode":"mock","hermes_ai_result_id":hermes["runs"][0]["ai_result_id"],
          "ai_unchanged_after_doctor_review":True,"patient_release_and_isolation":"PASS",
          "pipeline_elapsed_seconds":round(time.monotonic()-started,3),"timing_ms":result["provenance"]["timing_ms"]}
    Path("/tmp/real-ai-e2e.json").write_text(json.dumps(info,indent=2))
    print(json.dumps(info,indent=2))


if __name__=="__main__": main()
