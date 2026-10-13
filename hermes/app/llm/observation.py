"""Fail-closed, synthetic-only context and tool checks; no native receipts minted."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Callable, Mapping, TypeVar


class ObservationError(ValueError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class StageBinding:
    run_id: str
    attempt_id: str
    stage_id: str
    plan_digest: str
    evidence_digest: str
    context_epoch: int

    def validate(self) -> None:
        if not all((self.run_id, self.attempt_id, self.stage_id)):
            raise ObservationError("STAGE_IDENTITY_INVALID")
        if self.context_epoch < 1 or any(
            len(value) != 64 or any(ch not in "0123456789abcdef" for ch in value)
            for value in (self.plan_digest, self.evidence_digest)
        ):
            raise ObservationError("STAGE_BINDING_INVALID")


@dataclass(frozen=True)
class FrozenFile:
    skill_id: str
    relative_path: str
    digest: str


def read_exact_frozen_file(root: Path, expected: FrozenFile) -> str:
    """Verify raw bytes from one exact root; never use discovery or replacement decode."""
    raw_parts = expected.relative_path.split("/")
    relative = PurePosixPath(expected.relative_path)
    if (
        not expected.skill_id.startswith("medvision-")
        or relative.is_absolute()
        or not relative.parts
        or any(part in {"", ".", ".."} for part in raw_parts)
        or relative.parts[0] != expected.skill_id
        or len(expected.digest) != 64
    ):
        raise ObservationError("FROZEN_PATH_INVALID")
    if not root.is_dir() or root.is_symlink():
        raise ObservationError("FROZEN_ROOT_INVALID")
    target = root
    for part in relative.parts:
        target = target / part
        if target.is_symlink():
            raise ObservationError("FROZEN_SYMLINK_REJECTED")
    if not target.is_file() or not target.resolve().is_relative_to(root.resolve()):
        raise ObservationError("FROZEN_FILE_MISSING")
    raw = target.read_bytes()
    if sha256(raw) != expected.digest:
        raise ObservationError("FROZEN_DIGEST_MISMATCH")
    if b"\0" in raw:
        raise ObservationError("FROZEN_BINARY_REJECTED")
    try:
        return raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise ObservationError("FROZEN_UTF8_INVALID") from None


@dataclass(frozen=True)
class ExpectedBlock:
    name: str
    content: str
    digest: str


@dataclass(frozen=True)
class MockContextCheck:
    binding: StageBinding
    final_messages_digest: str
    tool_names: tuple[str, ...]
    provenance: str = "MOCKED"


def verify_final_context(
    binding: StageBinding,
    final_messages: tuple[Mapping[str, str], ...],
    tool_names: tuple[str, ...],
    blocks: tuple[ExpectedBlock, ...],
    expected_messages_digest: str,
) -> MockContextCheck:
    """Compare supplied final bytes; this does not observe Hermes' native assembler."""
    binding.validate()
    if tool_names or not blocks or len({block.name for block in blocks}) != len(blocks):
        raise ObservationError("CONTEXT_MANIFEST_INVALID")
    if not final_messages or any(
        set(message) != {"role", "content"}
        or message["role"] not in {"user", "developer"}
        or not isinstance(message["content"], str)
        for message in final_messages
    ):
        raise ObservationError("CONTEXT_MESSAGES_INVALID")
    joined = "\n".join(message["content"] for message in final_messages)
    positions: list[int] = []
    for block in blocks:
        if not block.content or sha256(block.content.encode("utf-8")) != block.digest:
            raise ObservationError("CONTEXT_BLOCK_DIGEST_INVALID")
        if joined.count(block.content) != 1:
            raise ObservationError("CONTEXT_BLOCK_MISSING_OR_DUPLICATED")
        positions.append(joined.index(block.content))
    if positions != sorted(positions) or len(set(positions)) != len(positions):
        raise ObservationError("CONTEXT_BLOCK_ORDER_INVALID")
    encoded = json.dumps([dict(item) for item in final_messages], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    digest = sha256(encoded)
    if digest != expected_messages_digest:
        raise ObservationError("CONTEXT_FINAL_DIGEST_MISMATCH")
    return MockContextCheck(binding, digest, tool_names)


@dataclass(frozen=True)
class MockReceipt:
    index: int
    binding: StageBinding
    event: str
    content_digest: str
    provenance: str = "MOCKED"


def validate_mock_receipts(
    expected: StageBinding, receipts: tuple[MockReceipt, ...]
) -> str:
    """Validate fixture ordering/binding only. No trusted native collector exists."""
    expected.validate()
    if not receipts:
        raise ObservationError("RECEIPTS_UNOBSERVED")
    for index, receipt in enumerate(receipts, start=1):
        if (
            receipt.index != index
            or receipt.binding != expected
            or receipt.provenance != "MOCKED"
            or receipt.event not in {"MOCK_STAGE_INPUT", "MOCK_STAGE_OUTPUT"}
            or len(receipt.content_digest) != 64
        ):
            raise ObservationError("RECEIPT_UNTRUSTED_OR_STALE")
    return "MOCKED"


_T = TypeVar("_T")


def dispatch_readonly_skill_view(
    name: str,
    args: Mapping[str, object],
    allowed: frozenset[tuple[str, str]],
    frozen_root: Path,
    handler: Callable[[str, Mapping[str, object]], _T],
) -> _T:
    """A pre-dispatch primitive for tests; not installed in pinned registry.dispatch."""
    if name != "skill_view" or set(args) != {"name", "file_path", "preprocess"}:
        raise ObservationError("TOOL_DENIED")
    skill, file_path = args["name"], args["file_path"]
    if (
        not isinstance(skill, str)
        or not isinstance(file_path, str)
        or args["preprocess"] is not False
        or (skill, file_path) not in allowed
    ):
        raise ObservationError("TOOL_DENIED")
    # The pair is planned. Resolve exact frozen root/path before any handler runs.
    if any(part in {"", ".", ".."} for part in (skill + "/" + file_path).split("/")):
        raise ObservationError("TOOL_DENIED")
    relative = PurePosixPath(skill) / file_path
    if relative.is_absolute() or ".." in relative.parts:
        raise ObservationError("TOOL_DENIED")
    target = frozen_root / relative
    if not frozen_root.is_dir() or frozen_root.is_symlink():
        raise ObservationError("TOOL_DENIED")
    cursor = frozen_root
    for part in relative.parts:
        cursor = cursor / part
        if cursor.is_symlink():
            raise ObservationError("TOOL_DENIED")
    if not target.is_file() or not target.resolve().is_relative_to(frozen_root.resolve()):
        raise ObservationError("TOOL_DENIED")
    return handler(name, args)
