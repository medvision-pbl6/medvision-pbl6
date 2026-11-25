import asyncio
import base64
import struct
import zlib
from datetime import timedelta
from uuid import UUID, uuid4

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.db.base import utcnow
from app.integrations.ai import client as ai_client
from app.integrations.contracts import AIProvenance
from app.modules.ai_results import routes as ai_routes
from app.modules.ai_results.models import AIJob
from app.modules.hermes.models import HermesRun
from app.modules.imaging import routes as imaging_routes
from app.modules.studies.models import Study
from app.services.storage import LocalStorage
from app.workers import tasks
from tests.conftest import login
from tests.test_imaging import synthetic_dicom
from tests.test_integrations import consume


@pytest.mark.parametrize("failure,retryable", [("timeout",True),("500",True),("422",False),("invalid",False)])
def test_real_http_failure_classification(monkeypatch, failure, retryable):
    async def fail(*args, **kwargs):
        if failure == "timeout": raise httpx.ReadTimeout("test")
        if failure == "invalid": return b'{"is_mock":false}'
        response=httpx.Response(int(failure),request=httpx.Request("POST","http://ai-service/v1/analyze"))
        response.raise_for_status()
    monkeypatch.setattr(ai_client,"post_json",fail)
    with pytest.raises(ai_client.AIIntegrationFailure) as caught:
        asyncio.run(ai_client.HTTPAIAdapter().analyze({"images":[]},str(uuid4())))
    assert caught.value.retryable == retryable


def setup_job(client, monkeypatch, tmp_path):
    local=LocalStorage(str(tmp_path))
    for module in [tasks, imaging_routes, ai_routes]: monkeypatch.setattr(module,"storage",local)
    monkeypatch.setattr(settings,"INTEGRATION_MODE","mock")
    staff=login(client, "imaging_staff")
    patient=client.get("/api/v1/patients",headers=staff).json()["items"][0]
    study=client.post("/api/v1/studies",headers=staff,json={"patient_id":patient["id"],"description":"Synthetic recovery test"}).json()["id"]
    prefix="/api/v1/studies/"+study
    assert client.post(prefix+"/dicom",headers={**staff,"Content-Type":"application/dicom"},content=synthetic_dicom()).status_code==201
    assert client.put(prefix+"/clinical",headers=staff,json={"chief_complaint":"Synthetic"}).status_code==200
    assert client.post(prefix+"/ingest",headers=staff).status_code==200
    job=client.post(prefix+"/ai-jobs",headers=staff,json={"idempotency_key":uuid4().hex}).json()
    return staff,prefix,job


def test_worker_interrupted_claim_recovers_once(client,test_database_url,tmp_path,monkeypatch):
    staff,prefix,job=setup_job(client,monkeypatch,tmp_path)
    class Interrupted:
        async def analyze(self,payload,key):
            raise SystemExit("simulate process exit after durable claim")
    monkeypatch.setattr(tasks,"get_ai_adapter",Interrupted)
    with pytest.raises(SystemExit): consume(test_database_url)
    ai=client.get(prefix+"/ai",headers=staff).json()
    assert ai["jobs"][0]["status"]=="PROCESSING" and not ai["results"]
    assert client.get(prefix+"/imaging",headers=staff).status_code==200
    async def expire():
        engine=create_async_engine(test_database_url,poolclass=NullPool)
        try:
            async with async_sessionmaker(engine,expire_on_commit=False)() as db:
                row=await db.scalar(select(AIJob).where(AIJob.id==job["id"]))
                row.updated_at=utcnow()-timedelta(seconds=settings.AI_JOB_LEASE_SECONDS+1)
                await db.commit()
        finally: await engine.dispose()
    asyncio.run(expire())
    monkeypatch.setattr(tasks,"get_ai_adapter",ai_client.DevelopmentAIAdapter)
    consume(test_database_url)
    ai=client.get(prefix+"/ai",headers=staff).json()
    assert ai["jobs"][0]["status"]=="COMPLETED" and len(ai["results"])==1
    assert sorted(r["status"] for r in ai["runs"])==["COMPLETED","FAILED"]


def test_heatmap_provenance_hermes_and_access(client,test_database_url,tmp_path,monkeypatch):
    from app.integrations.hermes.client import DevelopmentHermesAdapter
    staff,prefix,_job=setup_job(client,monkeypatch,tmp_path)
    def chunk(kind,data):
        return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data))
    png=bytes.fromhex("89504e470d0a1a0a")+chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(bytes([0,255,0,0,128])))+chunk(b"IEND",b"")
    class ContractFixture(ai_client.DevelopmentAIAdapter):
        async def analyze(self,payload,key):
            out=await super().analyze(payload,key)
            out.model_name="UNIT TEST CONTRACT FIXTURE";out.model_version="fixture-real-contract";out.is_mock=False
            out.provenance=AIProvenance(provider="real",checkpoint_sha256="a"*64,ai_repository_commit="b"*40,
                service_version="test",ordered_labels=[out.findings[0].label],request_id=key,device="cpu",timing_ms={})
            f=out.findings[0];f.instance_id=out.findings[0].localizations[0].instance_id
            f.threshold=.8;f.positive=False
            loc=f.localizations[0];loc.kind="HEATMAP";loc.width=payload["images"][0]["columns"];loc.height=payload["images"][0]["rows"]
            loc.map_width=1;loc.map_height=1;loc.heatmap_png_base64=base64.b64encode(png).decode()
            return out
    monkeypatch.setattr(tasks,"get_ai_adapter",ContractFixture)
    consume(test_database_url)
    ai=client.get(prefix+"/ai",headers=staff).json()
    assert ai["jobs"][0]["status"]=="COMPLETED",ai
    result=ai["results"][0]
    assert result["provenance"]["checkpoint_sha256"]=="a"*64
    finding=result["findings"][0]
    assert finding["threshold"]==.8 and finding["positive"] is False
    loc=finding["localizations"][0]
    assert "artifact_key" not in loc
    assert client.get("/api/v1"+loc["artifact_url"],headers=staff).content==png
    assert client.get("/api/v1"+loc["artifact_url"],headers=login(client,"patient1")).status_code==403
    captured=[]
    class Capture(DevelopmentHermesAdapter):
        async def assess(self,payload,key):
            captured.append(payload)
            return await super().assess(payload,key)
    monkeypatch.setattr(tasks,"get_hermes_adapter",Capture)
    rejected = client.post(prefix+"/hermes-runs",headers=staff)
    assert rejected.status_code==409
    assert rejected.json()["error"]["code"]=="HERMES_CLINICAL_PROVIDER_NOT_APPROVED"
    assert client.get(prefix+"/hermes",headers=staff).json()["assessments"]==[]

    async def queue_legacy_run():
        engine=create_async_engine(test_database_url,poolclass=NullPool)
        try:
            async with async_sessionmaker(engine,expire_on_commit=False)() as db:
                study=await db.get(Study,UUID(prefix.rsplit("/",1)[1]))
                study.status="HERMES_PROCESSING"
                db.add(HermesRun(study_id=study.id,ai_result_id=UUID(result["id"]),
                                 adapter="mock",status="QUEUED"))
                await db.commit()
        finally: await engine.dispose()
    asyncio.run(queue_legacy_run())
    consume(test_database_url,hermes=True)
    assert captured==[]
    assert client.get(prefix+"/hermes",headers=staff).json()["runs"][0]["error_code"]=="HERMES_CLINICAL_PROVIDER_NOT_APPROVED"
    assert client.get(prefix+"/hermes",headers=staff).json()["assessments"]==[]
    assert client.get(prefix,headers=staff).json()["status"]=="AI_COMPLETED"
    assert client.get(prefix+"/ai",headers=staff).json()["results"][0]==result
    doctor=login(client,"doctor")
    assert client.post(prefix+"/review-without-hermes",headers=doctor).status_code==200
    assert client.get(prefix,headers=doctor).json()["status"]=="READY_FOR_REVIEW"


def test_admin_reports_independent_providers(client, monkeypatch):
    monkeypatch.setattr(settings, "AI_PROVIDER", "http")
    monkeypatch.setattr(settings, "HERMES_PROVIDER", "mock")
    response = client.get("/api/v1/admin/dashboard", headers=login(client, "admin"))
    assert response.status_code == 200
    assert response.json()["ai_provider"] == "http"
    assert response.json()["hermes_provider"] == "mock"
