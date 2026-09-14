"""Generated storage keys only; original upload bytes remain unchanged."""
import hashlib
from collections.abc import AsyncIterable
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID, uuid4

from app.core.config import settings
from app.core.errors import DomainError


@dataclass(frozen=True)
class StoredFile:
    key: str
    checksum: str
    size: int


class LocalStorage:
    def __init__(self, root: str) -> None:
        self.root = Path(root).resolve()

    def path(self, key: str) -> Path:
        target = (self.root / key).resolve()
        if not target.is_relative_to(self.root) or target == self.root:
            raise DomainError("INVALID_STORAGE_KEY", "Invalid storage key", 400)
        return target

    async def save(self, study_id: UUID, chunks: AsyncIterable[bytes]) -> StoredFile:
        key = f"studies/{study_id}/{uuid4().hex}.bin"
        target = self.path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256()
        size = 0
        try:
            with target.open("xb") as stream:
                async for chunk in chunks:
                    size += len(chunk)
                    if size > settings.MAX_UPLOAD_BYTES:
                        raise DomainError("UPLOAD_TOO_LARGE", "Upload exceeds the configured size limit", 413)
                    stream.write(chunk)
                    digest.update(chunk)
            if size == 0:
                raise DomainError("EMPTY_UPLOAD", "Upload is empty", 422)
        except BaseException:
            target.unlink(missing_ok=True)
            raise
        return StoredFile(key, digest.hexdigest(), size)

    def delete(self, key: str) -> None:
        self.path(key).unlink(missing_ok=True)


storage = LocalStorage(settings.STORAGE_ROOT)
