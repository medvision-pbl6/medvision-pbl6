"""P3 offline native-boundary guard. No provider or Case route enables this scope.

The pinned-source overlay calls these functions at native execution sites. A scope
must be bound explicitly; absent/invalid scope denies request and tool execution.
Receipts contain hashes/opaque IDs only and are never Case V2 evidence.
"""

from __future__ import annotations

import hashlib
import json
import time
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Mapping

from hermes.app.llm.observation import FrozenFile, ObservationError, StageBinding, read_exact_frozen_file
from hermes.app.llm.live_ledger import LedgerError


class NativeBoundaryError(RuntimeError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class DenyPrimaryClient:
    """Synthetic stage shared-client placeholder; request-local SDK owns the wire."""

    is_closed = False
    _client = None

    def __getattr__(self, _name: str) -> object:
        raise NativeBoundaryError("NATIVE_PRIMARY_CLIENT_DENIED")

    def close(self) -> None:
        return None


def payload_digest(payload: object) -> str:
    """P3 test profile, not Case JCS; never persist raw payload in a receipt."""
    try:
        encoded = json.dumps(
            payload, sort_keys=True, ensure_ascii=False, allow_nan=False,
            separators=(",", ":"),
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeError):
        raise NativeBoundaryError("NATIVE_PAYLOAD_INVALID") from None
    return hashlib.sha256(encoded).hexdigest()


def _strict_json(raw: bytes | str) -> object:
    def pairs(items: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in items:
            if key in result:
                raise NativeBoundaryError("NATIVE_WIRE_JSON_AMBIGUOUS")
            result[key] = value
        return result

    def nonfinite(_value: str) -> object:
        raise NativeBoundaryError("NATIVE_WIRE_JSON_AMBIGUOUS")

    try:
        return json.loads(raw, object_pairs_hook=pairs, parse_constant=nonfinite)
    except (TypeError, ValueError, UnicodeError):
        raise NativeBoundaryError("NATIVE_WIRE_JSON_INVALID") from None


@dataclass(frozen=True)
class NativeWirePolicy:
    """Independent, synthetic-only expectation prepared before an Agent turn."""

    model: str
    origin: str
    path: str
    system_text: str
    user_text: str
    tool_schema_digest: str
    reference_text: str
    expires_monotonic: float
    allow_denied_tool_error: bool = False
    skill_id: str = "medvision-evidence-fusion"
    reference_path: str = "references/NO_FINDING_POLICY.md"
    reasoning_effort: str = "medium"
    tool_call_id: str = "SYN-CALL-1"
    tool_name: str = "skill_view"

    def validate(self, plan: NativePlan) -> None:
        skill = read_exact_frozen_file(plan.frozen_root, plan.frozen_skill)
        reference = read_exact_frozen_file(plan.frozen_root, plan.allowed_file)
        if (
            self.model != "synthetic-offline" or self.origin != "https://offline.invalid"
            or self.path != "/v1/chat/completions"
            or plan.frozen_skill.skill_id != plan.allowed_file.skill_id
            or self.system_text.count(skill) != 1
            or self.reference_text != reference
            or self.skill_id != plan.allowed_file.skill_id
            or plan.allowed_file.relative_path != f"{self.skill_id}/{self.reference_path}"
            or not self.user_text or len(self.tool_schema_digest) != 64
            or self.reasoning_effort != "medium"
            or not time.monotonic() < self.expires_monotonic
        ):
            raise NativeBoundaryError("NATIVE_WIRE_POLICY_INVALID")


@dataclass(frozen=True)
class NativeResponsesPolicy:
    """Bounded synthetic Responses text turn or one frozen skill_view round trip."""

    system_text: str
    user_text: str
    expires_monotonic: float
    model: str = "gpt-6.1-sol"
    origin: str = "https://api.openai.com"
    path: str = "/v1/responses"
    tool_schema_digest: str | None = None
    tool_namespace: str = "medvision_clinical"
    live_synthetic: bool = False

    def validate(self, plan: NativePlan) -> None:
        skill = read_exact_frozen_file(plan.frozen_root, plan.frozen_skill)
        reference = read_exact_frozen_file(plan.frozen_root, plan.allowed_file)
        case_offline = plan.plan_version == "m2-case-v2-offline-v1"
        same_skill_file = plan.frozen_skill.relative_path == plan.allowed_file.relative_path
        if (
            self.model != "gpt-6.1-sol" or self.origin != "https://api.openai.com"
            or self.path != "/v1/responses" or not self.user_text
            or self.system_text.count(skill) != 1
            or (self.system_text.count(reference) != (1 if same_skill_file and case_offline else 0)
                if self.tool_schema_digest else self.system_text.count(reference) != 1)
            or (not self.tool_schema_digest and self.system_text.index(skill) >= self.system_text.index(reference))
            or (self.tool_schema_digest is not None and
                (len(self.tool_schema_digest) != 64 or self.tool_namespace !=
                 ("medvision_synthetic" if self.live_synthetic else "medvision_clinical")))
            or (self.live_synthetic and plan.plan_version not in
                {"p7-live-synthetic-v1", "e2-live-synthetic-v1"})
            or (self.live_synthetic and plan.plan_version == "p7-live-synthetic-v1" and
                (plan.frozen_skill.skill_id != "medvision-synthetic-probe"
                 or plan.allowed_file.relative_path !=
                    "medvision-synthetic-probe/references/SYNTHETIC_ONLY.txt"))
            or (self.live_synthetic and plan.plan_version == "e2-live-synthetic-v1" and
                (plan.frozen_skill.skill_id != "medvision-evidence-fusion"
                 or plan.allowed_file.relative_path !=
                    "medvision-evidence-fusion/references/NO_FINDING_POLICY.md"
                 or not self.system_text.startswith("SYNTHETIC_E2_DEMO_ONLY\n")
                 or not self.user_text.startswith("SYNTHETIC_E2_DEMO_ONLY.")))
            or (case_offline and (self.live_synthetic or
                "SYNTHETIC_DEMO_ONLY" not in self.user_text))
            or not time.monotonic() < self.expires_monotonic
        ):
            raise NativeBoundaryError("NATIVE_RESPONSES_POLICY_INVALID")


@dataclass(frozen=True)
class NativePlan:
    binding: StageBinding
    plan_version: str
    model_turn_id: str
    api_request_id: str
    expected_payload_digest: str | None
    required_blocks: tuple[str, ...]
    frozen_root: Path
    frozen_skill: FrozenFile
    allowed_file: FrozenFile
    followup_api_request_id: str | None = None
    followup_payload_digest: str | None = None
    followup_required_blocks: tuple[str, ...] = ()
    wire_policy: NativeWirePolicy | None = None
    responses_policy: NativeResponsesPolicy | None = None

    def validate(self) -> None:
        try:
            self.binding.validate()
            read_exact_frozen_file(self.frozen_root, self.frozen_skill)
            read_exact_frozen_file(self.frozen_root, self.allowed_file)
        except ObservationError:
            raise NativeBoundaryError("NATIVE_PLAN_INVALID") from None
        if (
            not self.plan_version or not self.model_turn_id or not self.api_request_id
            or (self.wire_policy is None and self.responses_policy is None and (self.expected_payload_digest is None or len(self.expected_payload_digest) != 64))
            or (self.wire_policy is not None and self.responses_policy is not None)
            or ((self.wire_policy is not None or self.responses_policy is not None) and self.expected_payload_digest is not None)
            or not self.required_blocks
            or any(not block for block in self.required_blocks)
        ):
            raise NativeBoundaryError("NATIVE_PLAN_INVALID")
        if self.followup_api_request_id is not None:
            if (
                not self.followup_api_request_id
                or self.followup_api_request_id == self.api_request_id
                or (self.wire_policy is None and self.responses_policy is None and
                    (self.followup_payload_digest is None or len(self.followup_payload_digest) != 64))
                or ((self.wire_policy is not None or self.responses_policy is not None) and
                    self.followup_payload_digest is not None)
                or not self.followup_required_blocks
                or any(not block for block in self.followup_required_blocks)
            ):
                raise NativeBoundaryError("NATIVE_PLAN_INVALID")
        elif self.followup_payload_digest is not None or self.followup_required_blocks:
            raise NativeBoundaryError("NATIVE_PLAN_INVALID")
        if self.wire_policy is not None:
            self.wire_policy.validate(self)
        if self.responses_policy is not None:
            if (self.followup_api_request_id is None) == (self.responses_policy.tool_schema_digest is not None):
                raise NativeBoundaryError("NATIVE_RESPONSES_PLAN_INVALID")
            if self.responses_policy.tool_schema_digest is not None and self.plan_version not in (
                "p7-offline-v1", "p7-live-synthetic-v1", "e2-live-synthetic-v1",
                "m2-case-v2-offline-v1"
            ):
                raise NativeBoundaryError("NATIVE_RESPONSES_PLAN_INVALID")
            if self.responses_policy.tool_schema_digest is not None and self.responses_policy.live_synthetic != (self.plan_version in {"p7-live-synthetic-v1", "e2-live-synthetic-v1"}):
                raise NativeBoundaryError("NATIVE_RESPONSES_PLAN_INVALID")
            self.responses_policy.validate(self)


@dataclass(frozen=True)
class NativeReceipt:
    binding: StageBinding
    plan_version: str
    model_turn_id: str
    api_request_id: str
    payload_sha256: str
    provenance: str = "NATIVE_OBSERVED_P3_OFFLINE"


@dataclass(frozen=True)
class NativeWireReceipt:
    binding: StageBinding
    model_turn_id: str
    api_request_id: str
    raw_wire_sha256: str
    semantic_sha256: str
    pre_sdk_sha256: str
    provenance: str = "NATIVE_WIRE_OBSERVED_P5_OFFLINE"


@dataclass(frozen=True)
class NativeResponsesReceipt:
    binding: StageBinding
    model_turn_id: str
    api_request_id: str
    raw_wire_sha256: str
    semantic_sha256: str
    pre_sdk_sha256: str
    provenance: str = "RESPONSES_WIRE_OBSERVED_P6_OFFLINE"
    response_id: str | None = None
    call_id: str | None = None
    tool_result_sha256: str | None = None


@dataclass
class _State:
    plan: NativePlan
    scope_plan: NativePlan | None = None
    receipt: NativeReceipt | None = None
    captured_requests: int = 0
    wire_receipts: list[NativeWireReceipt] | None = None
    responses_receipts: list[NativeResponsesReceipt] | None = None
    accepted_call_item: dict[str, object] | None = None
    first_output_metadata: dict[str, object] | None = None
    output_stream_metadata: dict[str, object] | None = None
    second_output_stream_metadata: dict[str, object] | None = None
    accepted_output_items: tuple[dict[str, object], ...] | None = None
    accepted_output_digest: str | None = None
    accepted_response_id: str | None = None
    native_tool_call_id: str | None = None
    tool_dispatches: int = 0
    native_tool_result: str | None = None
    egress_posts: int = 0
    completed_events: int = 0
    last_error_code: str | None = None
    live_ledger: object | None = None


_ACTIVE: ContextVar[_State | None] = ContextVar("medvision_p3_native_scope", default=None)


@contextmanager
def native_scope(plan: NativePlan) -> Iterator[_State]:
    plan.validate()
    state = _State(plan, scope_plan=plan, wire_receipts=[], responses_receipts=[])
    token = _ACTIVE.set(state)
    try:
        yield state
    finally:
        _ACTIVE.reset(token)


def _state() -> _State:
    state = _ACTIVE.get()
    if state is None:
        raise NativeBoundaryError("NATIVE_SCOPE_MISSING")
    if state.plan is not state.scope_plan:
        raise NativeBoundaryError("NATIVE_SCOPE_PLAN_CHANGED")
    policy = state.plan.wire_policy or state.plan.responses_policy
    if policy is not None and not time.monotonic() < policy.expires_monotonic:
        raise NativeBoundaryError("NATIVE_SCOPE_EXPIRED")
    return state


def capture_final_request(payload: object, *, api_request_id: str, turn_id: str) -> NativeReceipt:
    """Called by the exact pinned native callback just before fake transport."""
    state = _state()
    plan = state.plan
    try:
        read_exact_frozen_file(plan.frozen_root, plan.frozen_skill)
        read_exact_frozen_file(plan.frozen_root, plan.allowed_file)
    except ObservationError:
        raise NativeBoundaryError("NATIVE_FROZEN_BYTES_CHANGED") from None
    if turn_id != plan.model_turn_id:
        raise NativeBoundaryError("NATIVE_REQUEST_REPLAY_OR_IDENTITY")
    if state.captured_requests == 0:
        expected_id = plan.api_request_id
        expected_digest = plan.expected_payload_digest
        required_blocks = plan.required_blocks
    elif state.captured_requests == 1 and plan.followup_api_request_id is not None:
        expected_id = plan.followup_api_request_id
        expected_digest = plan.followup_payload_digest
        required_blocks = plan.followup_required_blocks
    else:
        raise NativeBoundaryError("NATIVE_REQUEST_REPLAY_OR_IDENTITY")
    if api_request_id != expected_id:
        raise NativeBoundaryError("NATIVE_REQUEST_REPLAY_OR_IDENTITY")
    digest = payload_digest(payload)
    if plan.wire_policy is None and plan.responses_policy is None and digest != expected_digest:
        raise NativeBoundaryError("NATIVE_FINAL_CONTEXT_MISMATCH")
    if not isinstance(payload, Mapping):
        raise NativeBoundaryError("NATIVE_FINAL_CONTEXT_MISMATCH")
    messages = payload.get("messages")
    if not isinstance(messages, list):
        raise NativeBoundaryError("NATIVE_FINAL_CONTEXT_MISMATCH")
    joined = "\n".join(
        item.get("content", "") for item in messages
        if isinstance(item, dict) and isinstance(item.get("content"), str)
    )
    offsets = [joined.find(block) for block in required_blocks]
    if any(offset < 0 or joined.count(block) != 1 for offset, block in zip(offsets, required_blocks)):
        raise NativeBoundaryError("NATIVE_REQUIRED_BLOCK_MISSING")
    if offsets != sorted(offsets) or len(set(offsets)) != len(offsets):
        raise NativeBoundaryError("NATIVE_REQUIRED_BLOCK_ORDER")
    if plan.responses_policy is not None:
        policy = plan.responses_policy
        tool_mode = policy.tool_schema_digest is not None
        if (
            not isinstance(payload, dict)
            or payload.get("model") != policy.model
            or messages[:2] != [
                {"role": "system", "content": policy.system_text},
                {"role": "user", "content": policy.user_text},
            ]
            or any(key in payload for key in ("tool_search", "mcp", "hosted_mcp"))
        ):
            raise NativeBoundaryError("NATIVE_RESPONSES_CONTEXT_INVALID")
        if not tool_mode:
            if len(messages) != 2 or payload.get("tools") not in (None, []):
                raise NativeBoundaryError("NATIVE_RESPONSES_CONTEXT_INVALID")
        elif (
            not isinstance(payload.get("tools"), list)
            or payload_digest(payload["tools"]) != policy.tool_schema_digest
            or len(messages) != (2 if state.captured_requests == 0 else 4)
        ):
            raise NativeBoundaryError("NATIVE_RESPONSES_CONTEXT_INVALID")
        elif state.captured_requests == 1:
            call = state.accepted_call_item
            assistant, tool = messages[2:]
            expected_call = {
                "id": state.native_tool_call_id, "type": "function",
                "function": {"name": "skill_view"},
            }
            native_calls = assistant.get("tool_calls") if isinstance(assistant, dict) else None
            native_call = native_calls[0] if isinstance(native_calls, list) and len(native_calls) == 1 else None
            native_function = native_call.get("function") if isinstance(native_call, dict) else None
            if (
                call is None or state.native_tool_call_id != call.get("call_id")
                or state.tool_dispatches != 1 or state.native_tool_result is None
                or not isinstance(assistant, dict)
                or assistant.get("role") != "assistant"
                or not isinstance(native_call, dict)
                or {k: v for k, v in native_call.items() if k != "function"} !=
                   {"id": expected_call["id"], "type": "function"}
                or not isinstance(native_function, dict) or set(native_function) != {"name", "arguments"}
                or native_function.get("name") != "skill_view"
                or _strict_json(native_function.get("arguments", "")) != _strict_json(call.get("arguments", ""))
                or assistant.get("content") not in ("", None)
                or not isinstance(tool, dict) or tool.get("role") != "tool"
                or tool.get("tool_call_id") != state.native_tool_call_id
                or tool.get("content") != state.native_tool_result
                or set(tool) != {"role", "content", "tool_call_id"}
            ):
                raise NativeBoundaryError("NATIVE_RESPONSES_TOOL_RESULT_MISMATCH")
    receipt = NativeReceipt(
        plan.binding, plan.plan_version, plan.model_turn_id,
        api_request_id, digest,
        ("NATIVE_PRE_SDK_LIVE_SYNTHETIC" if plan.responses_policy.live_synthetic
         else "NATIVE_PRE_SDK_P6_OFFLINE") if plan.responses_policy else
        "NATIVE_PRE_SDK_P5_OFFLINE" if plan.wire_policy else "NATIVE_OBSERVED_P3_OFFLINE",
    )
    state.receipt = receipt
    state.captured_requests += 1
    return receipt


def require_dispatch(name: str, args: object) -> None:
    """Called before native handle_function_call and direct registry dispatch."""
    state = _state()
    plan = state.plan
    if plan.responses_policy is not None:
        if plan.responses_policy.tool_schema_digest is None:
            raise NativeBoundaryError("TOOL_ROUND_TRIP_NOT_SUPPORTED")
        receipt = state.receipt
        call = state.accepted_call_item
        wires = state.responses_receipts or []
        if (
            receipt is None or call is None or len(wires) != 1
            or state.captured_requests != 1 or state.tool_dispatches != 0
            or receipt.binding != plan.binding or receipt.model_turn_id != plan.model_turn_id
            or receipt.api_request_id != plan.api_request_id
            or receipt.provenance != ("NATIVE_PRE_SDK_LIVE_SYNTHETIC"
                                      if plan.responses_policy.live_synthetic else "NATIVE_PRE_SDK_P6_OFFLINE")
            or wires[0].pre_sdk_sha256 != receipt.payload_sha256
            or wires[0].binding != plan.binding
        ):
            raise NativeBoundaryError("NATIVE_RESPONSES_DISPATCH_NOT_AUTHORIZED")
        if (
            name != "skill_view" or not isinstance(args, dict)
            or set(args) != {"name", "file_path"}
            or args != _strict_json(call["arguments"])
            or args["name"] != plan.allowed_file.skill_id
            or plan.allowed_file.relative_path != f"{args['name']}/{args['file_path']}"
        ):
            raise NativeBoundaryError("NATIVE_TOOL_DENIED")
        try:
            read_exact_frozen_file(plan.frozen_root, plan.allowed_file)
        except ObservationError:
            raise NativeBoundaryError("NATIVE_TOOL_DENIED") from None
        return
    receipt = state.receipt
    if receipt is None:
        raise NativeBoundaryError("NATIVE_CONTEXT_RECEIPT_MISSING")
    expected_pair = (
        (plan.api_request_id, plan.expected_payload_digest)
        if state.captured_requests == 1
        else (plan.followup_api_request_id, plan.followup_payload_digest)
        if state.captured_requests == 2
        else (None, None)
    )
    wire_policy = plan.wire_policy
    if wire_policy is not None:
        wires = state.wire_receipts or []
        if len(wires) != state.captured_requests or not wires or wires[-1].pre_sdk_sha256 != receipt.payload_sha256:
            raise NativeBoundaryError("NATIVE_WIRE_RECEIPT_MISSING")
        expected_pair = (receipt.api_request_id, receipt.payload_sha256)
    if (
        type(receipt) is not NativeReceipt
        or receipt.binding != plan.binding
        or receipt.plan_version != plan.plan_version
        or receipt.model_turn_id != plan.model_turn_id
        or (receipt.api_request_id, receipt.payload_sha256) != expected_pair
        or receipt.provenance != ("NATIVE_PRE_SDK_P5_OFFLINE" if wire_policy else "NATIVE_OBSERVED_P3_OFFLINE")
    ):
        raise NativeBoundaryError("NATIVE_RECEIPT_INVALID")
    expected = plan.allowed_file
    expected_relative = f"{expected.skill_id}/" + str(args.get("file_path", "")) if isinstance(args, dict) else ""
    # The pinned skill_view schema advertises only name and file_path. The
    # optional preprocess flag is accepted only when explicitly false for
    # direct callers; reference-file reads do not preprocess in this pin.
    native_args = {"name", "file_path"}
    explicit_raw_args = native_args | {"preprocess"}
    if (
        name != "skill_view"
        or not isinstance(args, dict)
        or set(args) not in (native_args, explicit_raw_args)
        or args["name"] != expected.skill_id
        or ("preprocess" in args and args["preprocess"] is not False)
        or expected_relative != expected.relative_path
    ):
        raise NativeBoundaryError("NATIVE_TOOL_DENIED")
    try:
        read_exact_frozen_file(plan.frozen_root, expected)
    except ObservationError:
        raise NativeBoundaryError("NATIVE_TOOL_DENIED") from None


def require_tool_call_identity(tool_call_id: str | None, turn_id: str | None, api_request_id: str | None) -> None:
    """Bind the facade call ID to the real native worker before dispatch."""
    # The existing require_dispatch hook enforces the missing-scope denial.
    # Keep this additional P7 identity check inert for P4's offline calibration.
    if _ACTIVE.get() is None:
        return
    state = _state()
    if state.plan.responses_policy is None or state.plan.responses_policy.tool_schema_digest is None:
        return
    if (
        not tool_call_id or tool_call_id != state.native_tool_call_id
        or turn_id != state.plan.model_turn_id
        or api_request_id != state.plan.api_request_id
    ):
        raise NativeBoundaryError("NATIVE_RESPONSES_TOOL_ID_MISMATCH")


def record_tool_dispatch(name: str, args: object) -> None:
    """Called at the native registry immediately before the handler."""
    if _ACTIVE.get() is None:
        return
    state = _state()
    if state.plan.responses_policy is None or state.plan.responses_policy.tool_schema_digest is None:
        return
    require_dispatch(name, args)
    if state.plan.responses_policy.live_synthetic:
        if state.live_ledger is None:
            raise NativeBoundaryError("LIVE_LEDGER_MISSING")
        try:
            state.live_ledger.append("TOOL_DISPATCH_ENTERED", 1)
        except LedgerError:
            raise NativeBoundaryError("LIVE_LEDGER_WRITE_FAILED") from None
    state.tool_dispatches += 1


def record_tool_result(name: str, result: object) -> None:
    """Bind the normalized native handler return to the continuation."""
    if _ACTIVE.get() is None:
        return
    state = _state()
    if state.plan.responses_policy is None or state.plan.responses_policy.tool_schema_digest is None:
        return
    if name != "skill_view" or state.tool_dispatches != 1 or not isinstance(result, str):
        raise NativeBoundaryError("NATIVE_RESPONSES_TOOL_RESULT_INVALID")
    parsed = _strict_json(result)
    reference = read_exact_frozen_file(state.plan.frozen_root, state.plan.allowed_file)
    if not isinstance(parsed, dict) or parsed.get("success") is not True or parsed.get("content") != reference:
        raise NativeBoundaryError("NATIVE_RESPONSES_TOOL_RESULT_INVALID")
    state.native_tool_result = result
    if state.plan.responses_policy.live_synthetic:
        if state.live_ledger is None:
            raise NativeBoundaryError("LIVE_LEDGER_MISSING")
        try:
            state.live_ledger.append("TOOL_RESULT_ACCEPTED", 1)
        except LedgerError:
            raise NativeBoundaryError("LIVE_LEDGER_WRITE_FAILED") from None


def _verify_wire_context(body: object, policy: NativeWirePolicy, index: int) -> str:
    if not isinstance(body, dict) or body.get("model") != policy.model or body.get("stream") is True:
        raise NativeBoundaryError("NATIVE_WIRE_MODEL_OR_MODE")
    allowed_keys = {
        "model", "messages", "tools", "tool_choice", "temperature", "top_p",
        "max_tokens", "max_completion_tokens", "stream", "parallel_tool_calls",
        "frequency_penalty", "presence_penalty", "stop", "seed", "user", "n",
        "reasoning_effort",
    }
    if (
        not set(body).issubset(allowed_keys)
        or body.get("tool_choice", "auto") != "auto"
        or body.get("reasoning_effort") != policy.reasoning_effort
    ):
        raise NativeBoundaryError("NATIVE_WIRE_EXTRA_PARAMETERS")
    tools = body.get("tools")
    if not isinstance(tools, list) or payload_digest(tools) != policy.tool_schema_digest:
        raise NativeBoundaryError("NATIVE_WIRE_TOOLS_MISMATCH")
    messages = body.get("messages")
    if not isinstance(messages, list) or len(messages) != (2 if index == 0 else 4):
        raise NativeBoundaryError("NATIVE_WIRE_MESSAGES_MISMATCH")
    if [item.get("role") if isinstance(item, dict) else None for item in messages] != (
        ["system", "user"] if index == 0 else ["system", "user", "assistant", "tool"]
    ):
        raise NativeBoundaryError("NATIVE_WIRE_MESSAGES_MISMATCH")
    if messages[0].get("content") != policy.system_text or messages[1].get("content") != policy.user_text:
        raise NativeBoundaryError("NATIVE_WIRE_CONTEXT_MISMATCH")
    if set(messages[0]) != {"role", "content"} or set(messages[1]) != {"role", "content"}:
        raise NativeBoundaryError("NATIVE_WIRE_CONTEXT_MISMATCH")
    if index == 1:
        assistant, tool = messages[2:]
        if not set(assistant).issubset({"role", "content", "tool_calls"}) or not set(tool).issubset({"role", "content", "tool_call_id"}):
            raise NativeBoundaryError("NATIVE_WIRE_MESSAGES_MISMATCH")
        calls = assistant.get("tool_calls")
        if not isinstance(calls, list) or len(calls) != 1:
            raise NativeBoundaryError("NATIVE_WIRE_TOOL_CALL_MISMATCH")
        call = calls[0]
        if (
            not isinstance(call, dict) or set(call) != {"id", "type", "function"}
            or call.get("id") != policy.tool_call_id or call.get("type") != "function"
            or not isinstance(call.get("function"), dict)
            or set(call["function"]) != {"name", "arguments"}
        ):
            raise NativeBoundaryError("NATIVE_WIRE_TOOL_CALL_MISMATCH")
        arguments = _strict_json(call["function"].get("arguments", ""))
        if call["function"].get("name") != policy.tool_name or not isinstance(arguments, dict):
            raise NativeBoundaryError("NATIVE_WIRE_TOOL_CALL_MISMATCH")
        expected_args = {"name": policy.skill_id, "file_path": policy.reference_path}
        if policy.allow_denied_tool_error:
            if arguments == expected_args:
                raise NativeBoundaryError("NATIVE_WIRE_TOOL_CALL_MISMATCH")
        elif arguments != expected_args:
            raise NativeBoundaryError("NATIVE_WIRE_TOOL_CALL_MISMATCH")
        if tool.get("tool_call_id") != call.get("id"):
            raise NativeBoundaryError("NATIVE_WIRE_TOOL_CALL_MISMATCH")
        if policy.allow_denied_tool_error:
            denied_content = tool.get("content")
            if not isinstance(denied_content, str) or "NATIVE_TOOL_DENIED" not in denied_content or policy.reference_text in denied_content:
                raise NativeBoundaryError("NATIVE_WIRE_DENIED_TOOL_MISMATCH")
        else:
            result = _strict_json(tool.get("content", ""))
            if not isinstance(result, dict) or result.get("content") != policy.reference_text or result.get("success") is not True:
                raise NativeBoundaryError("NATIVE_WIRE_REFERENCE_MISMATCH")
    return payload_digest({key: body.get(key) for key in ("model", "messages", "tools")})


def install_synthetic_http_client(agent: object, request_kwargs: dict[str, object]) -> None:
    """Production overlay composition seam; without an explicit fake transport, deny."""
    import httpx

    state = _state()
    policy = state.plan.wire_policy
    inner = getattr(agent, "_medvision_synthetic_transport", None)
    if (
        policy is None or not isinstance(inner, httpx.MockTransport)
        or "http_client" in request_kwargs
        or request_kwargs.get("api_key") != "SYNTHETIC_NONSECRET"
        or request_kwargs.get("max_retries") != 0
        or getattr(agent, "api_mode", None) != "chat_completions"
        or getattr(agent, "provider", None) != "custom"
        or not isinstance(getattr(agent, "client", None), DenyPrimaryClient)
    ):
        raise NativeBoundaryError("NATIVE_COLLECTOR_NOT_INSTALLED")
    if str(request_kwargs.get("base_url", "")).rstrip("/") != policy.origin + "/v1":
        raise NativeBoundaryError("NATIVE_COLLECTOR_ORIGIN_INVALID")

    class GuardedTransport(httpx.BaseTransport):
        def handle_request(self, request: httpx.Request) -> httpx.Response:
            active = _state()
            if active is not state:
                raise NativeBoundaryError("NATIVE_CROSS_TURN_TRANSPORT")
            try:
                read_exact_frozen_file(active.plan.frozen_root, active.plan.frozen_skill)
                read_exact_frozen_file(active.plan.frozen_root, active.plan.allowed_file)
            except ObservationError:
                raise NativeBoundaryError("NATIVE_FROZEN_BYTES_CHANGED") from None
            receipts = active.wire_receipts
            if receipts is None:
                raise NativeBoundaryError("NATIVE_WIRE_RECEIPT_MISSING")
            index = len(receipts)
            if index >= (2 if active.plan.followup_api_request_id else 1) or active.captured_requests != index + 1:
                raise NativeBoundaryError("NATIVE_WIRE_REPLAY_OR_EXTRA")
            if request.method != "POST" or request.url.query or str(request.url) != policy.origin + policy.path:
                raise NativeBoundaryError("NATIVE_WIRE_DESTINATION_INVALID")
            if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
                raise NativeBoundaryError("NATIVE_WIRE_CONTENT_TYPE_INVALID")
            if len(request.content) > 2_000_000:
                raise NativeBoundaryError("NATIVE_WIRE_TOO_LARGE")
            body = _strict_json(request.content)
            semantic = _verify_wire_context(body, policy, index)
            native = active.receipt
            expected_id = active.plan.api_request_id if index == 0 else active.plan.followup_api_request_id
            if native is None or native.api_request_id != expected_id or native.model_turn_id != active.plan.model_turn_id:
                raise NativeBoundaryError("NATIVE_WIRE_PRE_SDK_MISSING")
            if not isinstance(body, dict) or payload_digest({key: body.get(key) for key in ("model", "messages", "tools")}) != payload_digest(
                {key: getattr(agent, "_medvision_last_pre_sdk", {}).get(key) for key in ("model", "messages", "tools")}
            ):
                raise NativeBoundaryError("NATIVE_SDK_SEMANTIC_DRIFT")
            receipts.append(NativeWireReceipt(
                active.plan.binding, active.plan.model_turn_id, expected_id,
                hashlib.sha256(request.content).hexdigest(), semantic, native.payload_sha256,
            ))
            return inner.handle_request(request)

        def close(self) -> None:
            inner.close()

    request_kwargs["http_client"] = httpx.Client(
        transport=GuardedTransport(), trust_env=False, follow_redirects=False,
    )


def bind_synthetic_agent(agent: object, inner: object) -> None:
    """Explicit offline composition after Agent construction, before a turn."""
    import httpx

    state = _state()
    kwargs = getattr(agent, "_client_kwargs", None)
    if (
        state.plan.wire_policy is None
        or not isinstance(inner, httpx.MockTransport)
        or not isinstance(kwargs, dict)
        or kwargs.get("api_key") != "SYNTHETIC_NONSECRET"
        or str(kwargs.get("base_url", "")).rstrip("/") != "https://offline.invalid/v1"
    ):
        raise NativeBoundaryError("NATIVE_AGENT_BINDING_INVALID")
    previous = getattr(agent, "client", None)
    if previous is not None:
        close = getattr(previous, "close", None)
        if callable(close):
            close()
    setattr(agent, "client", DenyPrimaryClient())
    setattr(agent, "_medvision_synthetic_transport", inner)
