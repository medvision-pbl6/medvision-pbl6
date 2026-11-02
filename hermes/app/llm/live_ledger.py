"""Private, non-secret crash ledger for one local synthetic Hermes turn.

This records local guarded attempts and typed terminals, not provider receipt or
billing. Each update replaces one fsynced JSON snapshot atomically. The file
contains only random local binding IDs, controlled events and a checksum.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import stat
from pathlib import Path


DEFAULT_ROOT = Path("/private/tmp/medvision-hermes-live-ledgers")
MAX_BYTES = 8192
_NEXT = {
    "RUN_STARTED": {"POST_1_ARMED"},
    "POST_1_ARMED": {"POST_1_ATTEMPTED"},
    "POST_1_ATTEMPTED": {"POST_1_COMPLETED", "POST_1_FAILED", "POST_1_INCOMPLETE"},
    "POST_1_COMPLETED": {"FUNCTION_CALL_ACCEPTED", "CLASSIFIER_REJECTED"},
    "FUNCTION_CALL_ACCEPTED": {"TOOL_DISPATCH_ENTERED"},
    "TOOL_DISPATCH_ENTERED": {"TOOL_RESULT_ACCEPTED"},
    "TOOL_RESULT_ACCEPTED": {"POST_2_ARMED"},
    "POST_2_ARMED": {"POST_2_ATTEMPTED"},
    "POST_2_ATTEMPTED": {"POST_2_COMPLETED", "POST_2_FAILED", "POST_2_INCOMPLETE"},
    "POST_2_COMPLETED": {"TURN_COMPLETED"},
}
_CLASSIFIER_CODES = {
    "MODEL_CHOSE_MESSAGE_NO_TOOL", "FUNCTION_CALL_SHAPE_MISMATCH",
    "REASONING_REPLAY_UNSUPPORTED", "UNSUPPORTED_OUTPUT_ITEMS",
    "MULTIPLE_CALLS_UNSUPPORTED", "MODEL_OR_TERMINAL_MISMATCH",
    "PROVIDER_FAILED_OR_INCOMPLETE",
    "COMPLETED_EMPTY_OUTPUT", "STREAM_TERMINAL_OUTPUT_MISMATCH",
}


def valid_telemetry(value: object) -> bool:
    """Only bounded counts, enums, and request-shape booleans may be durable."""
    if not isinstance(value, dict) or set(value) != {
        "added_count", "added_types", "done_count", "done_types", "terminal_status",
        "output_present", "output_is_none", "output_is_list", "output_length",
        "terminal_types", "structural_match", "reconciliation",
        "function_calls", "messages", "reasoning",
        "request_shape",
    }:
        return False
    kinds = {"message", "reasoning", "function_call", "other"}
    for count, types in (("added_count", "added_types"), ("done_count", "done_types")):
        if type(value[count]) is not int or not 0 <= value[count] <= 8:
            return False
        if not isinstance(value[types], list) or len(value[types]) != value[count] or any(
            type(kind) is not str or kind not in kinds for kind in value[types]
        ):
            return False
    if (not isinstance(value["terminal_types"], list) or len(value["terminal_types"]) > 8
            or any(type(kind) is not str or kind not in kinds for kind in value["terminal_types"])
            or value["terminal_status"] not in {"completed", "failed", "incomplete", "other"}
            or value["structural_match"] not in {"MATCH", "MISMATCH", "NO_DONE", "UNOBSERVED",
                                                  "TERMINAL_EMPTY_WITH_COMPLETE_STREAM_ITEMS"}
            or value["reconciliation"] not in {"NONE", "SYNTHETIC_STREAM_RECONCILED"}
            or (value["structural_match"] == "TERMINAL_EMPTY_WITH_COMPLETE_STREAM_ITEMS") != (
                value["reconciliation"] == "SYNTHETIC_STREAM_RECONCILED")
            or any(type(value[name]) is not bool for name in
                   ("output_present", "output_is_none", "output_is_list"))
            or (value["output_length"] is not None and
                (type(value["output_length"]) is not int or not 0 <= value["output_length"] <= 512))
            or (value["output_is_list"] != (value["output_length"] is not None))
            or any(type(value[name]) is not int or not 0 <= value[name] <= 8 for name in
                   ("function_calls", "messages", "reasoning"))
            or value["function_calls"] != value["terminal_types"].count("function_call")
            or value["messages"] != value["terminal_types"].count("message")
            or value["reasoning"] != value["terminal_types"].count("reasoning")):
        return False
    shape = value["request_shape"]
    if value["structural_match"] == "TERMINAL_EMPTY_WITH_COMPLETE_STREAM_ITEMS" and not (
        value["output_present"] is True and value["output_is_list"] is True
        and value["output_length"] == 0 and value["terminal_types"] == []
        and 1 <= value["done_count"] == value["added_count"] <= 8
        and value["done_types"] == value["added_types"]
        and value["terminal_status"] == "completed"
        and value["done_types"][-1] in {"function_call", "message"}
    ):
        return False
    return (isinstance(shape, dict) and set(shape) == {
        "namespaced_tool", "pinned_tool_count", "tool_choice", "store_false",
        "stream_true", "input_array", "model_match"
    } and all(type(shape[name]) is bool for name in (
        "namespaced_tool", "store_false", "stream_true", "input_array", "model_match"
    )) and type(shape["pinned_tool_count"]) is int and 0 <= shape["pinned_tool_count"] <= 1
        and shape["tool_choice"] in {"auto", "none"}
        and (value["structural_match"] != "TERMINAL_EMPTY_WITH_COMPLETE_STREAM_ITEMS" or
             (shape["namespaced_tool"] is True and shape["pinned_tool_count"] == 1
              and shape["store_false"] is True and shape["stream_true"] is True
              and shape["input_array"] is True and shape["model_match"] is True)))


class LedgerError(RuntimeError):
    pass


def _encoded(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def _strict_json(raw: bytes) -> object:
    def pairs(items: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in items:
            if key in result:
                raise LedgerError("LEDGER_DUPLICATE_KEY")
            result[key] = value
        return result

    try:
        return json.loads(raw, object_pairs_hook=pairs,
                          parse_constant=lambda _: (_ for _ in ()).throw(LedgerError("LEDGER_NONFINITE")))
    except (ValueError, UnicodeError, TypeError) as error:
        raise LedgerError("LEDGER_JSON_INVALID") from error


def _private_dir(root: Path) -> None:
    if not root.exists():
        root.mkdir(mode=0o700)
    info = os.lstat(root)
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
        raise LedgerError("LEDGER_DIRECTORY_UNSAFE")


def _file_bytes(path: Path) -> bytes:
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        info = os.fstat(descriptor)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > MAX_BYTES):
            raise LedgerError("LEDGER_FILE_UNSAFE")
        parts = []
        remaining = MAX_BYTES + 1
        while remaining:
            chunk = os.read(descriptor, remaining)
            if not chunk:
                break
            parts.append(chunk)
            remaining -= len(chunk)
        raw = b"".join(parts)
        if len(raw) > MAX_BYTES:
            raise LedgerError("LEDGER_FILE_OVERSIZED")
        return raw
    finally:
        os.close(descriptor)


def _write_all(descriptor: int, raw: bytes) -> None:
    view = memoryview(raw)
    while view:
        written = os.write(descriptor, view)
        if written <= 0:
            raise LedgerError("LEDGER_WRITE_FAILED")
        view = view[written:]


class AttemptLedger:
    def __init__(self, path: Path, run_id: str, nonce: str, turn_id: str,
                 epoch: int, profile: str) -> None:
        self.path, self.run_id, self.nonce = path, run_id, nonce
        self.turn_id, self.epoch, self.profile = turn_id, epoch, profile
        self.revision = 0
        self.digest = ""

    @classmethod
    def create(cls, root: Path = DEFAULT_ROOT, *, turn_id: str, epoch: int,
               profile: str = "LIVE_SYNTHETIC") -> "AttemptLedger":
        _private_dir(root)
        if profile not in {"LIVE_SYNTHETIC", "MOCKED"} or epoch != 1 or not turn_id.startswith("SYN-"):
            raise LedgerError("LEDGER_BINDING_INVALID")
        run_id, nonce = secrets.token_hex(16), secrets.token_hex(16)
        path = root / f"{run_id}.json"
        ledger = cls(path, run_id, nonce, turn_id, epoch, profile)
        body = ledger._body([ledger._event(0, "RUN_STARTED", 0)], 0)
        raw = _encoded(body)
        if len(raw) > MAX_BYTES:
            raise LedgerError("LEDGER_FILE_OVERSIZED")
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
        try:
            _write_all(fd, raw)
            os.fsync(fd)
        finally:
            os.close(fd)
        ledger.digest = body["digest"]
        return ledger

    @classmethod
    def open_existing(cls, path: Path, *, run_id: str, nonce: str, turn_id: str,
                      epoch: int, profile: str) -> "AttemptLedger":
        if path.name != f"{run_id}.json":
            raise LedgerError("LEDGER_PATH_MISMATCH")
        ledger = cls(path, run_id, nonce, turn_id, epoch, profile)
        data = ledger.snapshot()
        ledger.revision, ledger.digest = data["revision"], data["digest"]
        return ledger

    def _event(self, index: int, kind: str, request: int, code: str | None = None,
               telemetry: dict[str, object] | None = None) -> dict[str, object]:
        event: dict[str, object] = {"index": index, "kind": kind, "request": request,
                                    "request_id": self.turn_id + f":api:{request}" if request else None,
                                    "turn_id": self.turn_id, "epoch": self.epoch}
        if code is not None:
            event["code"] = code
        if telemetry is not None:
            if kind not in {"POST_1_COMPLETED", "POST_2_COMPLETED"} or not valid_telemetry(telemetry):
                raise LedgerError("LEDGER_TELEMETRY_INVALID")
            event["telemetry"] = telemetry
        return event

    def _body(self, events: list[dict[str, object]], revision: int) -> dict[str, object]:
        body: dict[str, object] = {"profile": "medvision-local-attempt-v1", "run_id": self.run_id,
                                  "nonce": self.nonce, "turn_id": self.turn_id,
                                  "epoch": self.epoch, "source": self.profile,
                                  "revision": revision, "events": events}
        body["digest"] = hashlib.sha256(_encoded(body)).hexdigest()
        return body

    def snapshot(self) -> dict[str, object]:
        _private_dir(self.path.parent)
        data = _strict_json(_file_bytes(self.path))
        if not isinstance(data, dict) or set(data) != {
            "profile", "run_id", "nonce", "turn_id", "epoch", "source", "revision", "events", "digest"
        }:
            raise LedgerError("LEDGER_SCHEMA_INVALID")
        digest = data["digest"]
        content = {key: value for key, value in data.items() if key != "digest"}
        if (data["profile"] != "medvision-local-attempt-v1" or data["run_id"] != self.run_id
                or data["nonce"] != self.nonce or data["turn_id"] != self.turn_id
                or type(data["epoch"]) is not int or data["epoch"] != self.epoch
                or data["source"] != self.profile or not isinstance(digest, str)
                or digest != hashlib.sha256(_encoded(content)).hexdigest()):
            raise LedgerError("LEDGER_BINDING_OR_DIGEST_INVALID")
        events = data["events"]
        if (not isinstance(events, list) or not 1 <= len(events) <= 12
                or type(data["revision"]) is not int or data["revision"] != len(events) - 1):
            raise LedgerError("LEDGER_SEQUENCE_INVALID")
        previous = None
        for index, event in enumerate(events):
            if not isinstance(event, dict) or not {"index", "kind", "request", "request_id", "turn_id", "epoch"}.issubset(event) or not set(event).issubset(
                    {"index", "kind", "request", "request_id", "turn_id", "epoch", "code", "telemetry"}):
                raise LedgerError("LEDGER_EVENT_INVALID")
            kind = event["kind"]
            if not isinstance(kind, str):
                raise LedgerError("LEDGER_EVENT_INVALID")
            request = 0 if kind == "RUN_STARTED" else 2 if kind.startswith("POST_2") or kind == "TURN_COMPLETED" else 1
            if (type(event["index"]) is not int or event["index"] != index
                    or type(event["request"]) is not int or event["request"] != request
                    or event["request_id"] != (self.turn_id + f":api:{request}" if request else None)
                    or event["turn_id"] != self.turn_id or type(event["epoch"]) is not int
                    or event["epoch"] != self.epoch
                    or (kind != "RUN_STARTED" if index == 0 else kind not in _NEXT.get(previous, set()))
                    or (kind == "CLASSIFIER_REJECTED") != ("code" in event)
                    or ("code" in event and (not isinstance(event["code"], str)
                                              or event["code"] not in _CLASSIFIER_CODES))
                    or ("telemetry" in event and (kind not in {"POST_1_COMPLETED", "POST_2_COMPLETED"}
                                                   or not valid_telemetry(event["telemetry"])))):
                raise LedgerError("LEDGER_EVENT_ORDER_INVALID")
            previous = kind
        return data

    def append(self, kind: str, request: int, *, code: str | None = None,
               telemetry: dict[str, object] | None = None) -> None:
        data = self.snapshot()
        if data["revision"] != self.revision or data["digest"] != self.digest:
            raise LedgerError("LEDGER_STALE_WRITER")
        events = list(data["events"])
        events.append(self._event(len(events), kind, request, code, telemetry))
        body = self._body(events, self.revision + 1)
        raw = _encoded(body)
        if len(raw) > MAX_BYTES:
            raise LedgerError("LEDGER_FILE_OVERSIZED")
        # Validate the full next prefix before replacing the current snapshot.
        candidate = self.path.with_name(self.path.name + "." + secrets.token_hex(8) + ".tmp")
        fd = os.open(candidate, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
        try:
            _write_all(fd, raw)
            os.fsync(fd)
        finally:
            os.close(fd)
        try:
            trial = AttemptLedger(candidate, self.run_id, self.nonce, self.turn_id, self.epoch, self.profile)
            trial.snapshot()
            os.replace(candidate, self.path)
            directory = os.open(self.path.parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            candidate.unlink(missing_ok=True)
        self.revision, self.digest = body["revision"], body["digest"]

    def counts(self) -> dict[str, int]:
        events = self.snapshot()["events"]
        kinds = [event["kind"] for event in events]
        return {"armed": sum(kind.endswith("_ARMED") for kind in kinds),
                "attempted": sum(kind.endswith("_ATTEMPTED") for kind in kinds),
                "completed": sum(kind.endswith("_COMPLETED") and kind.startswith("POST_") for kind in kinds),
                "tool_dispatch_entered": kinds.count("TOOL_DISPATCH_ENTERED"),
                "tool_result_accepted": kinds.count("TOOL_RESULT_ACCEPTED")}

    def remove(self) -> None:
        self.snapshot()
        self.path.unlink()
