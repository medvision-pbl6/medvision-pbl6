from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import FileResponse
from sqlalchemy import select

from app.core.errors import DomainError
from app.modules.audit.service import record
from app.modules.auth.dependencies import Actor, Db, require
from app.modules.laboratory.models import ClinicalDocument
from app.modules.studies.service import accessible_study, editable
from app.repositories.common import get_row, serialize
from app.services.storage import storage

router = APIRouter(tags=["clinical-documents"])
Reader = Annotated[Actor, Depends(require("clinical.read"))]
Writer = Annotated[Actor, Depends(require("clinical.write"))]


@router.get("/studies/{study_id}/documents")
async def documents(study_id: UUID, db: Db, actor: Reader) -> list[dict[str, Any]]:
    await accessible_study(db, study_id, actor)
    rows = await db.scalars(select(ClinicalDocument).where(ClinicalDocument.study_id == study_id)
                            .order_by(ClinicalDocument.created_at))
    return [serialize(row) for row in rows]


@router.post("/studies/{study_id}/documents", status_code=201)
async def upload_document(study_id: UUID, request: Request, db: Db, actor: Writer,
                          title: Annotated[str, Query(min_length=1, max_length=255)]) -> dict[str, Any]:
    precheck = await accessible_study(db, study_id, actor, lock=False)
    editable(precheck)
    if request.headers.get("content-type", "").split(";")[0] != "application/pdf":
        raise DomainError("UNSUPPORTED_MEDIA_TYPE", "Only PDF clinical documents are accepted", 415)
    await db.commit()  # End read-only precheck transaction while streaming PDF upload to disk.
    saved = await storage.save(study_id, request.stream())
    committed = False
    try:
        with storage.path(saved.key).open("rb") as stream:
            if stream.read(5) != b"%PDF-":
                raise DomainError("INVALID_DOCUMENT", "Missing PDF signature", 422)
        study = await accessible_study(db, study_id, actor, lock=True)
        editable(study)
        row = ClinicalDocument(study_id=study_id, title=title, storage_key=saved.key,
                               checksum=saved.checksum, size_bytes=saved.size,
                               mime_type="application/pdf", uploaded_by=actor.id)
        db.add(row)
        await db.flush()
        record(db, actor.id, "document.upload", "clinical_document", row.id, study_id, request)
        await db.commit()
        committed = True
        return serialize(row)
    finally:
        if not committed:
            storage.delete(saved.key)


@router.get("/documents/{document_id}/file")
async def download_document(document_id: UUID, request: Request, db: Db, actor: Reader) -> FileResponse:
    row = await get_row(db, ClinicalDocument, document_id)
    if row.study_id is None:
        raise DomainError("NOT_FOUND", "Document not found", 404)
    await accessible_study(db, row.study_id, actor)
    record(db, actor.id, "document.download", "clinical_document", row.id, row.study_id, request)
    await db.commit()
    return FileResponse(storage.path(row.storage_key), media_type="application/octet-stream",
                        filename=f"{row.id}.pdf", headers={"X-Content-Type-Options": "nosniff"})
