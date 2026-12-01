"""Bounded synthetic Hermes turn over guarded SIWC-shaped Responses.

This module is inert without an explicit native scope. The live synthetic
profile permits only a request-local, guarded public Responses transport.
It is not a Case provider adapter or an OAuth implementation.
"""

from __future__ import annotations

import hashlib
import copy
import json
import sys
import time
from contextvars import ContextVar
from types import SimpleNamespace
from typing import Any

import httpx

from hermes.app.llm.observation import ObservationError, read_exact_frozen_file
from hermes.app.llm.live_ledger import LedgerError
from hermes.app.llm.response_output import (
    classify_first_completed_response, reconcile_synthetic_stream, stream_output_telemetry,
)
from hermes.app.llm.siwc import (
    AccessGrant, PUBLIC_BASE_URL, SYNTHETIC_FORMAT, _attr, _extract_completed,
)
from hermes.app.native_boundary import (
    DenyPrimaryClient, NativeBoundaryError, NativeResponsesReceipt, _state,
    _strict_json, payload_digest,
)


FAKE_BEARER = "DUMMY_SYNTHETIC_TOKEN_NEVER_VALID"
_LIVE_EGRESS = ContextVar("medvision_live_synthetic_egress", default=False)


def live_network_egress_allowed() -> bool:
    return _LIVE_EGRESS.get() is True


def _live_event(state: Any, kind: str, request: int, *, code: str | None = None,
                telemetry: dict[str, object] | None = None) -> None:
    if not state.plan.responses_policy.live_synthetic:
        return
    if state.live_ledger is None:
        raise NativeBoundaryError("LIVE_LEDGER_MISSING")
    try:
        state.live_ledger.append(kind, request, code=code, telemetry=telemetry)
    except LedgerError:
        raise NativeBoundaryError("LIVE_LEDGER_WRITE_FAILED") from None


class _BoundedResponseStream(httpx.SyncByteStream):
    """Bound streamed provider bytes before SDK event parsing."""

    def __init__(self, inner: Any, maximum: int = 2_000_000) -> None:
        self.inner, self.maximum = inner, maximum

    def __iter__(self):
        used = 0
        for chunk in self.inner:
            used += len(chunk)
            if used > self.maximum:
                raise NativeBoundaryError("SIWC_STREAM_BYTES_OVERRUN")
            yield chunk

    def close(self) -> None:
        self.inner.close()


def _accepted_output(state: Any) -> list[dict[str, Any]]:
    """Return the exact completed first-response items, never stream fragments."""
    items = state.accepted_output_items
    if (
        not isinstance(items, tuple) or not items
        or state.accepted_call_item is None
        or sum(item.get("type") == "function_call" for item in items) != 1
        or state.accepted_call_item not in items
        or payload_digest(list(items)) != state.accepted_output_digest
    ):
        raise NativeBoundaryError("SIWC_OUTPUT_HISTORY_MISMATCH")
    return copy.deepcopy(list(items))


def _native_to_responses(kwargs: dict[str, Any], policy: Any, state: Any = None) -> dict[str, Any]:
    """Map the one approved native function and its exact observed result."""
    if isinstance(kwargs, dict) and any(key in kwargs for key in ("tool_search", "mcp", "hosted_mcp")):
        raise NativeBoundaryError("TOOL_ROUND_TRIP_NOT_SUPPORTED")
    tool_mode = policy.tool_schema_digest is not None
    allowed = {"model", "messages", "timeout", "reasoning_effort"}
    if tool_mode:
        allowed |= {"tools", "tool_choice"}
    elif isinstance(kwargs, dict) and "tools" in kwargs:
        raise NativeBoundaryError("TOOL_ROUND_TRIP_NOT_SUPPORTED")
    if not isinstance(kwargs, dict) or not set(kwargs).issubset(allowed):
        raise NativeBoundaryError("SIWC_NATIVE_FIELD_UNSUPPORTED")
    if kwargs.get("reasoning_effort") != "medium":
        raise NativeBoundaryError("SIWC_NATIVE_FIELD_UNSUPPORTED")
    if kwargs.get("model") != policy.model or not isinstance(kwargs.get("messages"), list) or kwargs["messages"][:2] != [
        {"role": "system", "content": policy.system_text},
        {"role": "user", "content": policy.user_text},
    ]:
        raise NativeBoundaryError("SIWC_NATIVE_CONTEXT_MISMATCH")
    messages = kwargs["messages"]
    if not tool_mode and len(messages) != 2:
        raise NativeBoundaryError("SIWC_NATIVE_CONTEXT_MISMATCH")
    timeout = kwargs.get("timeout")
    if timeout is not None and (type(timeout) not in (int, float) or timeout <= 0 or timeout > 30):
        raise NativeBoundaryError("SIWC_NATIVE_FIELD_UNSUPPORTED")
    expected = {
        "model": policy.model,
        "instructions": policy.system_text,
        "input": [{"role": "user", "content": policy.user_text}],
        "text": {"format": SYNTHETIC_FORMAT},
        "reasoning": {"effort": "medium"},
        "store": False,
        "stream": True,
    }
    if tool_mode:
        tools = kwargs.get("tools")
        if (
            state is None or not isinstance(tools, list) or len(tools) != 1
            or payload_digest(tools) != policy.tool_schema_digest
            or kwargs.get("tool_choice", "auto") != "auto"
        ):
            raise NativeBoundaryError("SIWC_NATIVE_TOOL_SCHEMA_MISMATCH")
        native = tools[0]
        function = native.get("function") if isinstance(native, dict) else None
        params = function.get("parameters") if isinstance(function, dict) else None
        if (
            set(native) != {"type", "function"} or native["type"] != "function"
            or not isinstance(function, dict) or set(function) != {"name", "description", "parameters"}
            or function["name"] != "skill_view" or not isinstance(function["description"], str)
            or not isinstance(params, dict) or params.get("type") != "object"
            or set(params.get("properties", {})) != {"name", "file_path"}
            or params.get("required") != ["name"]
        ):
            raise NativeBoundaryError("SIWC_NATIVE_TOOL_SCHEMA_MISMATCH")
        # The native schema makes file_path optional. The stage guard requires
        # both arguments and pins the exact path before any handler invocation.
        expected["tools"] = [{
            "type": "namespace", "name": policy.tool_namespace,
            "description": ("Read the one synthetic local reference for this stage."
                            if policy.live_synthetic else
                            "Read the one frozen clinical skill reference for this synthetic stage."),
            "tools": [{"type": "function", "name": "skill_view",
                       "description": function["description"], "parameters": params}],
        }]
        expected["tool_choice"] = "auto" if len(messages) == 2 else "none"
        if state.plan.plan_version == "e2-live-synthetic-v1":
            expected["parallel_tool_calls"] = False
        if len(messages) == 2:
            if state.accepted_call_item is not None:
                raise NativeBoundaryError("SIWC_TOOL_CALL_REPLAY")
        elif len(messages) == 4:
            call = state.accepted_call_item
            native_calls = messages[2].get("tool_calls") if isinstance(messages[2], dict) else None
            native_call = native_calls[0] if isinstance(native_calls, list) and len(native_calls) == 1 else None
            native_function = native_call.get("function") if isinstance(native_call, dict) else None
            if (
                call is None or state.native_tool_result is None or state.tool_dispatches != 1
                or state.native_tool_call_id != call.get("call_id")
                or not isinstance(native_call, dict)
                or {k: v for k, v in native_call.items() if k != "function"} !=
                   {"id": call["call_id"], "type": "function"}
                or not isinstance(native_function, dict) or set(native_function) != {"name", "arguments"}
                or native_function.get("name") != "skill_view"
                or _strict_json(native_function.get("arguments", "")) != _strict_json(call["arguments"])
                or messages[2].get("content") not in (None, "")
                or messages[3] != {"role": "tool", "tool_call_id": call["call_id"],
                                   "content": state.native_tool_result}
            ):
                raise NativeBoundaryError("SIWC_NATIVE_TOOL_HISTORY_MISMATCH")
            expected["input"] = ([{"role": "user", "content": policy.user_text}]
                                 + _accepted_output(state)
                                 + [{"type": "function_call_output", "call_id": call["call_id"],
                                     "output": state.native_tool_result}])
        else:
            raise NativeBoundaryError("SIWC_NATIVE_TOOL_HISTORY_MISMATCH")
    return expected


class _GuardedResponsesTransport:
    """Validate SDK-serialized bytes before the only approved transport."""

    def __init__(self, agent: Any, inner: Any, state: Any, expected: dict[str, Any],
                 grant: AccessGrant | None = None) -> None:
        import httpx

        live = state.plan.responses_policy.live_synthetic
        if live and grant is None:
            raise NativeBoundaryError("SIWC_LIVE_GRANT_MISSING")
        if not isinstance(inner, (httpx.HTTPTransport, httpx.MockTransport) if live else httpx.MockTransport):
            raise NativeBoundaryError("SIWC_MOCK_TRANSPORT_REQUIRED")
        self.agent, self.inner, self.state, self.expected, self.grant = agent, inner, state, expected, grant

    def handle_request(self, request: Any) -> Any:
        active = _state()
        if active is not self.state:
            raise NativeBoundaryError("SIWC_CROSS_TURN_TRANSPORT")
        policy = active.plan.responses_policy
        if policy is None:
            raise NativeBoundaryError("SIWC_PLAN_MISSING")
        try:
            read_exact_frozen_file(active.plan.frozen_root, active.plan.frozen_skill)
            read_exact_frozen_file(active.plan.frozen_root, active.plan.allowed_file)
        except ObservationError:
            raise NativeBoundaryError("SIWC_FROZEN_BYTES_CHANGED") from None
        if (
            request.method != "POST" or str(request.url) != policy.origin + policy.path
            or request.url.query or len(request.content) > 2_000_000
            or request.headers.get("content-type", "").split(";", 1)[0].lower() != "application/json"
            or request.headers.get("authorization") != "Bearer " + (
                self.grant.bearer if self.grant is not None else FAKE_BEARER)
        ):
            raise NativeBoundaryError("SIWC_WIRE_DESTINATION_OR_SIZE")
        receipts = active.responses_receipts
        native = active.receipt
        index = len(receipts) if receipts is not None else -1
        max_requests = 2 if policy.tool_schema_digest is not None else 1
        expected_id = active.plan.api_request_id if index == 0 else active.plan.followup_api_request_id
        if (
            receipts is None or index >= max_requests or active.captured_requests != index + 1
            or native is None or native.api_request_id != expected_id
            or native.model_turn_id != active.plan.model_turn_id
            or native.binding != active.plan.binding
            or native.provenance != ("NATIVE_PRE_SDK_LIVE_SYNTHETIC"
                                     if policy.live_synthetic else "NATIVE_PRE_SDK_P6_OFFLINE")
            or (index == 1 and (active.accepted_call_item is None
                                or active.native_tool_result is None or active.tool_dispatches != 1
                                or not active.accepted_response_id or receipts[0].binding != active.plan.binding
                                or receipts[0].model_turn_id != active.plan.model_turn_id
                                or receipts[0].api_request_id != active.plan.api_request_id
                                or receipts[0].provenance != ("RESPONSES_WIRE_OBSERVED_LIVE_SYNTHETIC_PRE_EGRESS"
                                                              if policy.live_synthetic else "RESPONSES_WIRE_OBSERVED_P7_OFFLINE")))
        ):
            raise NativeBoundaryError("SIWC_WIRE_RECEIPT_OR_REPLAY")
        body = _strict_json(request.content)
        keys = {"model", "instructions", "input", "text", "reasoning", "store", "stream"}
        if policy.tool_schema_digest is not None:
            keys |= {"tools", "tool_choice"}
            if active.plan.plan_version == "e2-live-synthetic-v1":
                keys.add("parallel_tool_calls")
        if not isinstance(body, dict) or body != self.expected or set(body) != keys:
            raise NativeBoundaryError("SIWC_WIRE_CONTEXT_MISMATCH")
        expected_input = (
            [{"role": "user", "content": policy.user_text}]
            if index == 0 else ([{"role": "user", "content": policy.user_text}]
                                + _accepted_output(active)
                                + [{"type": "function_call_output", "call_id": active.native_tool_call_id,
                                    "output": active.native_tool_result}])
        )
        if (
            body["instructions"] != policy.system_text
            or body["input"] != expected_input
            or body["model"] != policy.model or body["store"] is not False
            or body["stream"] is not True or body["text"] != {"format": SYNTHETIC_FORMAT}
            or body["reasoning"] != {"effort": "medium"}
            or getattr(self.agent, "_medvision_last_pre_sdk", None) is None
            or payload_digest(getattr(self.agent, "_medvision_last_pre_sdk")) != native.payload_sha256
        ):
            raise NativeBoundaryError("SIWC_WIRE_CONTEXT_MISMATCH")
        receipts.append(NativeResponsesReceipt(
            active.plan.binding, active.plan.model_turn_id, expected_id,
            hashlib.sha256(request.content).hexdigest(), payload_digest(body), native.payload_sha256,
            ("RESPONSES_WIRE_OBSERVED_LIVE_SYNTHETIC_PRE_EGRESS" if policy.live_synthetic else
             "RESPONSES_WIRE_OBSERVED_P7_OFFLINE" if policy.tool_schema_digest else "RESPONSES_WIRE_OBSERVED_P6_OFFLINE"),
            active.accepted_response_id if index == 1 else None,
            active.native_tool_call_id if index == 1 else None,
            hashlib.sha256(active.native_tool_result.encode("utf-8")).hexdigest() if index == 1 else None,
        ))
        if policy.live_synthetic:
            # Both records are durable before a TLS call can begin. ATTEMPTED
            # means local guarded invocation, not provider receipt or billing.
            if active.egress_posts >= 2:
                raise NativeBoundaryError("SIWC_POST_BUDGET")
            request_number = active.egress_posts + 1
            _live_event(active, f"POST_{request_number}_ARMED", request_number)
            _live_event(active, f"POST_{request_number}_ATTEMPTED", request_number)
            active.egress_posts = request_number
            token = _LIVE_EGRESS.set(True)
            try:
                response = self.inner.handle_request(request)
            finally:
                _LIVE_EGRESS.reset(token)
        else:
            response = self.inner.handle_request(request)
        response.stream = _BoundedResponseStream(response.stream)
        return response

    def close(self) -> None:
        self.inner.close()


class _CompletionFacade:
    def __init__(self, agent: Any, inner: Any, grant: AccessGrant) -> None:
        self.agent, self.inner, self.grant = agent, inner, grant

    def create(self, **kwargs: Any) -> Any:
        import httpx
        from openai import OpenAI
        from openai.types.chat import ChatCompletion, ChatCompletionMessage
        from openai.types.chat import ChatCompletionMessageToolCall
        from openai.types.chat.chat_completion import Choice

        state = _state()
        policy = state.plan.responses_policy
        if policy is None or state.receipt is None or state.responses_receipts is None:
            raise NativeBoundaryError("SIWC_NATIVE_RECEIPT_MISSING")
        if not isinstance(self.agent.client, DenyPrimaryClient):
            raise NativeBoundaryError("SIWC_PRIMARY_CLIENT_NOT_DENIED")
        self.grant.validate()
        if policy.live_synthetic == (self.grant.bearer == FAKE_BEARER):
            raise NativeBoundaryError("SIWC_CREDENTIAL_PROFILE_MISMATCH")
        expected = _native_to_responses(kwargs, policy, state)
        guard = _GuardedResponsesTransport(self.agent, self.inner, state, expected, self.grant)
        req_timeout = 45 if policy.live_synthetic else 30
        http_client = httpx.Client(
            transport=guard, trust_env=False, follow_redirects=False,
            timeout=httpx.Timeout(req_timeout, connect=3 if policy.live_synthetic else 2),
        )
        client = OpenAI(
            api_key=self.grant.bearer, base_url=PUBLIC_BASE_URL,
            max_retries=0, timeout=req_timeout, http_client=http_client,
            organization="", project="", webhook_secret="",
        )
        try:
            events = client.responses.create(**expected)
            completed = None
            created = False
            response_id = None
            added_items: list[tuple[int, Any]] = []
            done_items: list[tuple[int, Any]] = []
            stream_events: list[Any] = []
            classification_response = None
            reconciliation = "NONE"
            count = 0
            output_bytes = 0
            max_events = 2048 if policy.live_synthetic else 512
            deadline = min(policy.expires_monotonic, time.monotonic() + req_timeout)
            for event in events:
                count += 1
                if count > max_events or time.monotonic() >= deadline:
                    raise NativeBoundaryError("SIWC_STREAM_BUDGET")
                stream_events.append(event)
                kind = _attr(event, "type")
                if not isinstance(kind, str) or not kind.startswith("response."):
                    raise NativeBoundaryError("SIWC_EVENT_INVALID")
                if kind in {"response.failed", "response.incomplete"}:
                    _live_event(state, f"POST_{state.egress_posts}_{'FAILED' if kind == 'response.failed' else 'INCOMPLETE'}",
                                state.egress_posts)
                if kind in {"response.failed", "response.incomplete", "response.error"} or "refusal" in kind:
                    raise NativeBoundaryError("SIWC_RESPONSE_FAILED")
                if kind not in {
                    "response.created", "response.in_progress", "response.output_item.added",
                    "response.output_item.done", "response.content_part.added",
                    "response.content_part.done", "response.output_text.delta",
                    "response.output_text.done", "response.reasoning_summary_part.added",
                    "response.reasoning_summary_part.done", "response.reasoning_summary_text.delta",
                    "response.reasoning_summary_text.done", "response.reasoning_text.delta",
                    "response.reasoning_text.done", "response.function_call_arguments.delta",
                    "response.function_call_arguments.done", "response.completed",
                    "response.metadata",
                }:
                    raise NativeBoundaryError("SIWC_EVENT_INVALID")
                if completed is not None:
                    raise NativeBoundaryError("SIWC_TERMINAL_AMBIGUOUS")
                if kind == "response.created":
                    if created or count != 1:
                        raise NativeBoundaryError("SIWC_EVENT_ORDER_INVALID")
                    created_response = _attr(event, "response")
                    response_id = _attr(created_response, "id")
                    if (
                        not isinstance(response_id, str) or not response_id
                        or _attr(created_response, "model") != policy.model
                        or _attr(created_response, "status") != "in_progress"
                    ):
                        raise NativeBoundaryError("SIWC_EVENT_INVALID")
                    created = True
                elif not created:
                    raise NativeBoundaryError("SIWC_EARLY_COMPLETION")
                if kind in {"response.output_text.delta", "response.function_call_arguments.delta"}:
                    delta = _attr(event, "delta")
                    if not isinstance(delta, str):
                        raise NativeBoundaryError("SIWC_EVENT_INVALID")
                    output_bytes += len(delta.encode("utf-8"))
                    if output_bytes > 16_384:
                        raise NativeBoundaryError("SIWC_OUTPUT_OVERRUN")
                if kind == "response.function_call_arguments.done":
                    arguments = _attr(event, "arguments")
                    if not isinstance(arguments, str) or len(arguments.encode("utf-8")) > 16_384:
                        raise NativeBoundaryError("SIWC_OUTPUT_OVERRUN")
                if kind in {"response.output_item.added", "response.output_item.done"}:
                    position = _attr(event, "output_index")
                    item = _attr(event, "item")
                    if type(position) is not int or not 0 <= position < 8 or item is None:
                        raise NativeBoundaryError("SIWC_EVENT_INVALID")
                    target = added_items if kind.endswith(".added") else done_items
                    if len(target) >= 8 or any(index == position for index, _ in target):
                        raise NativeBoundaryError("SIWC_EVENT_INVALID")
                    target.append((position, item))
                if kind == "response.completed":
                    completed = _attr(event, "response")
                    telemetry = stream_output_telemetry(completed, added_items, done_items)
                    if policy.live_synthetic and state.egress_posts in (1, 2) and policy.tool_schema_digest is not None:
                        reconciliation, classification_response = reconcile_synthetic_stream(
                            completed, stream_events, expected_model=policy.model,
                            expected_response_id=response_id,
                            first_tool_request=state.egress_posts == 1,
                            final_message_request=state.egress_posts == 2,
                        )
                        if reconciliation == "SYNTHETIC_STREAM_RECONCILED":
                            telemetry["structural_match"] = "TERMINAL_EMPTY_WITH_COMPLETE_STREAM_ITEMS"
                            telemetry["reconciliation"] = "SYNTHETIC_STREAM_RECONCILED"
                    telemetry["request_shape"] = {
                        "namespaced_tool": (len(expected.get("tools", [])) == 1 and
                                            expected["tools"][0].get("type") == "namespace"),
                        "pinned_tool_count": len(expected.get("tools", [{}])[0].get("tools", [])) if expected.get("tools") else 0,
                        "tool_choice": expected.get("tool_choice", "none"),
                        "store_false": expected.get("store") is False,
                        "stream_true": expected.get("stream") is True,
                        "input_array": isinstance(expected.get("input"), list),
                        "model_match": expected.get("model") == policy.model,
                    }
                    if state.egress_posts == 1:
                        state.output_stream_metadata = telemetry
                    elif state.egress_posts == 2:
                        state.second_output_stream_metadata = telemetry
                    state.completed_events += 1
                    _live_event(state, f"POST_{state.egress_posts}_COMPLETED", state.egress_posts,
                                telemetry=telemetry)
            if completed is None:
                raise NativeBoundaryError("SIWC_TERMINAL_MISSING")
            if _attr(completed, "id") != response_id:
                raise NativeBoundaryError("SIWC_COMPLETION_ID_MISMATCH")
            if policy.tool_schema_digest is not None and len(state.responses_receipts or []) == 1:
                classification = classify_first_completed_response(
                    classification_response if classification_response is not None else completed,
                    expected_model=policy.model,
                    expected_namespace=policy.tool_namespace, expected_name="skill_view",
                    expected_arguments={"name": state.plan.allowed_file.skill_id,
                                        "file_path": state.plan.allowed_file.relative_path.split("/", 1)[1]},
                    sole_pinned_tool=True, expected_response_id=response_id,
                )
                state.first_output_metadata = classification.safe_metadata()
                if state.output_stream_metadata is not None:
                    observed = state.output_stream_metadata
                    if reconciliation == "REJECTED" or observed["structural_match"] == "MISMATCH" or (
                        policy.live_synthetic and observed["structural_match"] == "NO_DONE"
                    ):
                        classification_code = "STREAM_TERMINAL_OUTPUT_MISMATCH"
                        state.first_output_metadata["code"] = classification_code
                        state.first_output_metadata["first_failing_check"] = classification_code
                        _live_event(state, "CLASSIFIER_REJECTED", 1, code=classification_code)
                        raise NativeBoundaryError(classification_code)
                if classification.code != "FUNCTION_CALL_ACCEPTED":
                    _live_event(state, "CLASSIFIER_REJECTED", 1, code=classification.code)
                    raise NativeBoundaryError(classification.code)
                items, call = classification.accepted_items, classification.accepted_call
                assert call is not None
                call_id = call["call_id"]
                if state.accepted_call_item is not None or state.tool_dispatches:
                    raise NativeBoundaryError("SIWC_FUNCTION_CALL_REPLAY")
                state.accepted_output_items = tuple(copy.deepcopy(items))
                state.accepted_output_digest = payload_digest(items)
                state.accepted_call_item = copy.deepcopy(call)
                state.accepted_response_id = response_id
                state.native_tool_call_id = call_id
                _live_event(state, "FUNCTION_CALL_ACCEPTED", 1)
                tool_call = ChatCompletionMessageToolCall.model_validate({
                    "id": call_id, "type": "function",
                    "function": {"name": "skill_view", "arguments": call["arguments"]},
                })
                return ChatCompletion(
                    id="SYNTHETIC_RESPONSES_BRIDGE_TOOL", object="chat.completion", created=0,
                    model=policy.model, choices=[Choice(
                        index=0, finish_reason="tool_calls",
                        message=ChatCompletionMessage(role="assistant", content=None,
                                                      tool_calls=[tool_call]),
                    )],
                )
            try:
                if policy.live_synthetic and state.second_output_stream_metadata is not None and (
                    reconciliation == "REJECTED" or
                    state.second_output_stream_metadata["structural_match"] in {"MISMATCH", "NO_DONE"}
                ):
                    raise NativeBoundaryError("STREAM_TERMINAL_OUTPUT_MISMATCH")
                status, message = _extract_completed(
                    classification_response if classification_response is not None else completed,
                    policy.model,
                    allow_reasoning=True,
                )
            except NativeBoundaryError:
                raise
            except Exception:
                raise NativeBoundaryError("SIWC_COMPLETION_INVALID") from None
            if policy.tool_schema_digest is not None:
                if (
                    len(state.responses_receipts or []) != 2 or state.native_tool_result is None
                    or state.tool_dispatches != 1 or state.accepted_response_id == response_id
                ):
                    raise NativeBoundaryError("SIWC_COMPLETION_SEQUENCE_INVALID")
            raw = json.dumps({"status": status, "message": message}, ensure_ascii=False, separators=(",", ":"))
            return ChatCompletion(
                id="SYNTHETIC_RESPONSES_BRIDGE", object="chat.completion", created=0,
                model=policy.model, choices=[Choice(
                    index=0, finish_reason="stop",
                    message=ChatCompletionMessage(role="assistant", content=raw),
                )],
            )
        except NativeBoundaryError as error:
            state.last_error_code = error.code
            raise
        except Exception as exc:
            err_code = getattr(exc, "code", None)
            status_code = getattr(exc, "status_code", None)
            if err_code == "subscription_sharing_usage_limit_exceeded" or status_code == 429:
                state.last_error_code = "SIWC_USAGE_LIMIT_EXCEEDED"
                raise NativeBoundaryError("SIWC_USAGE_LIMIT_EXCEEDED") from None
            state.last_error_code = "SIWC_TRANSPORT_FAILED"
            raise NativeBoundaryError("SIWC_TRANSPORT_FAILED") from None
        finally:
            client.close()


class _BridgeClient:
    is_closed = False

    def __init__(self, agent: Any, inner: Any, grant: AccessGrant) -> None:
        self.chat = SimpleNamespace(completions=_CompletionFacade(agent, inner, grant))

    def close(self) -> None:
        self.is_closed = True


def maybe_create_bridge_client(agent: Any, api_kwargs: Any) -> _BridgeClient | None:
    import httpx

    state = _state()
    if state.plan.responses_policy is None:
        return None
    inner = getattr(agent, "_medvision_responses_transport", None)
    grant = getattr(agent, "_medvision_responses_grant", None)
    kwargs = getattr(agent, "_client_kwargs", None)
    if (
        not isinstance(inner, (httpx.MockTransport, httpx.HTTPTransport)) or not isinstance(grant, AccessGrant)
        or not isinstance(kwargs, dict) or not isinstance(api_kwargs, dict)
        or kwargs.get("api_key") != "SYNTHETIC_NONSECRET"
        or str(kwargs.get("base_url", "")).rstrip("/") != "https://offline.invalid/v1"
        or not isinstance(getattr(agent, "client", None), DenyPrimaryClient)
        or getattr(agent, "api_mode", None) != "chat_completions"
        or getattr(agent, "provider", None) != "custom"
    ):
        raise NativeBoundaryError("SIWC_BRIDGE_NOT_BOUND")
    grant.validate()
    if state.plan.responses_policy.live_synthetic == (grant.bearer == FAKE_BEARER):
        raise NativeBoundaryError("SIWC_CREDENTIAL_PROFILE_MISMATCH")
    _native_to_responses(api_kwargs, state.plan.responses_policy, state)
    return _BridgeClient(agent, inner, grant)


def bind_synthetic_responses_agent(agent: Any, inner: Any, grant: AccessGrant) -> None:
    import httpx

    state = _state()
    kwargs = getattr(agent, "_client_kwargs", None)
    if (
        state.plan.responses_policy is None or not isinstance(inner, (httpx.MockTransport, httpx.HTTPTransport))
        or not isinstance(kwargs, dict) or kwargs.get("api_key") != "SYNTHETIC_NONSECRET"
        or str(kwargs.get("base_url", "")).rstrip("/") != "https://offline.invalid/v1"
        or not isinstance(grant, AccessGrant)
    ):
        raise NativeBoundaryError("SIWC_AGENT_BINDING_INVALID")
    grant.validate()
    if state.plan.responses_policy.live_synthetic == (grant.bearer == FAKE_BEARER):
        raise NativeBoundaryError("SIWC_CREDENTIAL_PROFILE_MISMATCH")
    if not state.plan.responses_policy.live_synthetic and not isinstance(inner, httpx.MockTransport):
        raise NativeBoundaryError("SIWC_MOCK_TRANSPORT_REQUIRED")
    previous = getattr(agent, "client", None)
    if previous is not None:
        close = getattr(previous, "close", None)
        if callable(close):
            close()
    agent.client = DenyPrimaryClient()
    agent._medvision_responses_transport = inner
    agent._medvision_responses_grant = grant
