from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import FileResponse
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from app.core.errors import DomainError
from app.modules.audit.service import record
from app.modules.auth.dependencies import Actor, Db, require
from app.modules.imaging.dicom import (
    display_metadata,
    frame_bytes,
    metadata,
    read_dicom,
)
from app.modules.imaging.models import ImagingInstance, ImagingSeries, ImagingStudy
from app.modules.studies.service import accessible_study
from app.modules.studies.state_machine import transition
from app.repositories.common import get_row, serialize
from app.services.storage import storage

router = APIRouter(tags=["imaging"])
Reader = Annotated[Actor, Depends(require("images.read"))]
Writer = Annotated[Actor, Depends(require("images.write"))]


@router.get("/studies/{study_id}/imaging")
async def images(study_id: UUID, db: Db, actor: Reader) -> dict[str, Any]:
    await accessible_study(db, study_id, actor)
    rows = await db.scalars(select(ImagingInstance).where(ImagingInstance.study_id == study_id)
                            .order_by(ImagingInstance.created_at))
    return {"items": [{**serialize(row), **await run_in_threadpool(display_metadata, storage.path(row.storage_key))} for row in rows]}


@router.post("/studies/{study_id}/dicom", status_code=201)
async def upload(study_id: UUID, request: Request, db: Db, actor: Writer) -> dict[str, Any]:
    precheck = await accessible_study(db, study_id, actor, lock=False)
    if precheck.status not in {"DRAFT", "UPLOADING"}:
        raise DomainError("STUDY_LOCKED", "Images are locked after ingestion")
    if request.headers.get("content-type", "").split(";")[0] != "application/dicom":
        raise DomainError("UNSUPPORTED_MEDIA_TYPE", "Send the original file as application/dicom", 415)
    await db.commit()  # End read-only precheck transaction so no locks sit open during stream upload.
    saved = await storage.save(study_id, request.stream())
    committed = False
    try:
        ds = await run_in_threadpool(read_dicom, storage.path(saved.key))
        study = await accessible_study(db, study_id, actor, lock=True)
        if study.status not in {"DRAFT", "UPLOADING"}:
            raise DomainError("STUDY_LOCKED", "Images are locked after ingestion")
        study_uid = str(ds.StudyInstanceUID)
        sop_uid = str(ds.SOPInstanceUID)
        duplicate_study = await db.scalar(
            select(ImagingStudy).where(
                ImagingStudy.study_instance_uid == study_uid,
                ImagingStudy.study_id != study_id,
            )
        )
        if duplicate_study is not None:
            raise DomainError(
                "DUPLICATE_DICOM_IMAGE",
                "Tệp DICOM này đã được tải lên ở một ca khám khác (trùng StudyInstanceUID). Vui lòng chọn tệp DICOM khác.",
                409,
            )
        duplicate_instance = await db.scalar(
            select(ImagingInstance.id).where(ImagingInstance.sop_instance_uid == sop_uid)
        )
        if duplicate_instance is not None:
            raise DomainError(
                "DUPLICATE_DICOM_IMAGE",
                "Tệp ảnh DICOM này đã tồn tại trên hệ thống (trùng SOPInstanceUID). Vui lòng chọn tệp DICOM khác.",
                409,
            )
        imaging = await db.scalar(select(ImagingStudy).where(ImagingStudy.study_id == study_id))
        if imaging is None:
            imaging = ImagingStudy(study_id=study_id, study_instance_uid=study_uid)
            db.add(imaging)
            await db.flush()
        if imaging.study_instance_uid != study_uid:
            raise DomainError("DICOM_STUDY_MISMATCH", "DICOM belongs to a different imaging study", 422)
        series = await db.scalar(select(ImagingSeries).where(ImagingSeries.series_instance_uid == str(ds.SeriesInstanceUID)))
        if series is None:
            series = ImagingSeries(imaging_study_id=imaging.id, series_instance_uid=str(ds.SeriesInstanceUID),
                                   modality=str(ds.get("Modality", "OT"))[:20],
                                   description=str(ds.get("SeriesDescription", ""))[:500])
            db.add(series)
            await db.flush()
        if series.imaging_study_id != imaging.id:
            raise DomainError("DICOM_SERIES_MISMATCH", "Series belongs to another study", 422)
        instance = ImagingInstance(study_id=study_id, series_id=series.id, storage_key=saved.key,
                                   checksum=saved.checksum, size_bytes=saved.size, uploaded_by=actor.id, **metadata(ds))
        db.add(instance)
        await db.flush()
        if study.status == "DRAFT":
            transition(db, study, "UPLOADING", actor.id, request=request)
        record(db, actor.id, "imaging.upload", "imaging_instance", instance.id, study_id, request)
        await db.commit()
        committed = True
        return serialize(instance)
    finally:
        if not committed:
            storage.delete(saved.key)


@router.post("/studies/{study_id}/ingest")
async def ingest(study_id: UUID, request: Request, db: Db, actor: Writer) -> dict[str, str]:
    study = await accessible_study(db, study_id, actor, lock=True)
    instance = await db.scalar(select(ImagingInstance.id).where(ImagingInstance.study_id == study_id).limit(1))
    if instance is None:
        raise DomainError("IMAGES_REQUIRED", "Upload at least one valid DICOM image", 422)
    transition(db, study, "INGESTED", actor.id, request=request)
    await db.commit()
    return {"status": study.status}


@router.get("/imaging/instances/{instance_id}/file")
async def original(instance_id: UUID, request: Request, db: Db, actor: Reader) -> FileResponse:
    instance = await get_row(db, ImagingInstance, instance_id)
    await accessible_study(db, instance.study_id, actor)
    record(db, actor.id, "imaging.download", "imaging_instance", instance.id, instance.study_id, request)
    await db.commit()
    return FileResponse(storage.path(instance.storage_key), media_type="application/dicom",
                        filename=f"{instance.id}.dcm", headers={"X-Content-Type-Options": "nosniff"})


@router.get("/imaging/instances/{instance_id}/frames/{frame}")
async def pixels(instance_id: UUID, frame: int, db: Db, actor: Reader) -> Response:
    instance = await get_row(db, ImagingInstance, instance_id)
    await accessible_study(db, instance.study_id, actor)
    data = await run_in_threadpool(frame_bytes, storage.path(instance.storage_key), frame)
    return Response(data, media_type="application/octet-stream", headers={"X-Content-Type-Options": "nosniff"})
