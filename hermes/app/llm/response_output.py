"""Offline-safe classification of one completed Responses output array.

Only the returned safe_metadata() mapping may be used for diagnostics. The
accepted items remain private, in memory, for an exact stateless continuation.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any


_CODES = frozenset({
    "FUNCTION_CALL_ACCEPTED", "MODEL_CHOSE_MESSAGE_NO_TOOL",
    "FUNCTION_CALL_SHAPE_MISMATCH", "REASONING_REPLAY_UNSUPPORTED",
    "UNSUPPORTED_OUTPUT_ITEMS", "MULTIPLE_CALLS_UNSUPPORTED",
    "MODEL_OR_TERMINAL_MISMATCH", "PROVIDER_FAILED_OR_INCOMPLETE",
    "COMPLETED_EMPTY_OUTPUT", "STREAM_TERMINAL_OUTPUT_MISMATCH",
})


def _get(value: Any, name: str) -> Any:
    return value.get(name) if isinstance(value, dict) else getattr(value, name, None)


def _item_dict(item: Any) -> dict[str, Any] | None:
    if isinstance(item, dict):
        return item.copy()
    dump = getattr(item, "model_dump", None)
    if callable(dump):
        try:
            value = dump(exclude_none=True)
        except (TypeError, ValueError):
            return None
        return value if isinstance(value, dict) else None
    return None


def _present(value: Any, name: str) -> bool:
    if isinstance(value, dict):
        return name in value
    fields = getattr(value, "model_fields_set", None)
    if isinstance(fields, set):
        return name in fields
    return hasattr(value, name)


def _safe_kind(item: Any) -> str:
    value = _item_dict(item)
    kind = value.get("type") if isinstance(value, dict) else None
    return kind if kind in {"reasoning", "function_call", "message"} else "other"


def stream_output_telemetry(response: Any, added: list[tuple[int, Any]],
                            done: list[tuple[int, Any]]) -> dict[str, object]:
    """Bounded, content-free comparison of typed item events and terminal output."""
    present = _present(response, "output")
    output = _get(response, "output")
    is_list = isinstance(output, list)
    terminal_types = [_safe_kind(item) for item in output[:8]] if is_list else []
    added_types = [_safe_kind(item) for _, item in added[:8]]
    done_types = [_safe_kind(item) for _, item in done[:8]]
    added_match = not added or (len(added) == len(done) and all(
        left[0] == right[0] and _safe_kind(left[1]) == _safe_kind(right[1])
        for left, right in zip(added, done)
    ))
    if not present or not is_list:
        match = "MISMATCH" if done or added else "UNOBSERVED"
    elif len(output) == 0:
        match = "MATCH" if not done and not added else "MISMATCH"
    elif not done:
        match = "NO_DONE" if not added else "MISMATCH"
    else:
        match = "MATCH" if (added_match and len(output) == len(done)
                            and all(index == position and _safe_kind(item) == terminal_types[position]
                                    and _item_dict(item) == _item_dict(output[position])
                                    for position, (index, item) in enumerate(done))) else "MISMATCH"
    return {
        "added_count": len(added), "added_types": added_types,
        "done_count": len(done), "done_types": done_types,
        "terminal_status": (_get(response, "status") if _get(response, "status") in
                            {"completed", "failed", "incomplete"} else "other"),
        "output_present": present, "output_is_none": output is None,
        "output_is_list": is_list, "output_length": len(output) if is_list else None,
        "terminal_types": terminal_types, "structural_match": match,
        "reconciliation": "NONE",
        "function_calls": terminal_types.count("function_call"),
        "messages": terminal_types.count("message"),
        "reasoning": terminal_types.count("reasoning"),
    }


def reconcile_synthetic_stream(response: Any, events: list[Any], *,
                               expected_model: str, expected_response_id: str,
                               first_tool_request: bool,
                               final_message_request: bool = False) -> tuple[str, dict[str, Any] | None]:
    """Validate one typed SDK stream before using completed item.done values.

    The terminal is never changed. Only the pinned synthetic tool/final stages
    may use completed item sequences when their terminal explicitly has output=[].
    """
    output = _get(response, "output")
    if not ((first_tool_request != final_message_request) and _present(response, "output") and output == []
            and isinstance(output, list) and _get(response, "id") == expected_response_id
            and _get(response, "model") == expected_model
            and _get(response, "status") == "completed"):
        return "NONE", None
    if not any(_get(event, "type") in {"response.output_item.added", "response.output_item.done"}
               for event in events):
        return "NONE", None
    if not 3 <= len(events) <= 2048:
        return "REJECTED", None
    added: dict[int, dict[str, Any]] = {}
    done: dict[int, dict[str, Any]] = {}
    argument_deltas: dict[int, list[str]] = {}
    argument_done: dict[int, str] = {}
    part_added: dict[int, str] = {}
    part_done: dict[int, str] = {}
    text_deltas: dict[int, list[str]] = {}
    text_done: dict[int, str] = {}
    seen_created = seen_terminal = seen_progress = False
    last_sequence: int | None = None
    sequence_presence: bool | None = None
    for number, event in enumerate(events):
        kind = _get(event, "type")
        sequence = _get(event, "sequence_number")
        has_sequence = sequence is not None
        if sequence_presence is None:
            sequence_presence = has_sequence
        if has_sequence != sequence_presence or (has_sequence and (
                type(sequence) is not int or sequence < 0
                or last_sequence is not None and sequence <= last_sequence)):
            return "REJECTED", None
        if has_sequence:
            last_sequence = sequence
        if kind == "response.created":
            created = _get(event, "response")
            if number != 0 or seen_created or _get(created, "id") != expected_response_id or (
                    _get(created, "model") != expected_model or _get(created, "status") != "in_progress"):
                return "REJECTED", None
            seen_created = True
        elif not seen_created:
            return "REJECTED", None
        elif kind == "response.in_progress":
            progress = _get(event, "response")
            if (seen_progress or added or done or _get(progress, "id") != expected_response_id
                    or _get(progress, "model") != expected_model
                    or _get(progress, "status") != "in_progress"):
                return "REJECTED", None
            seen_progress = True
        elif kind == "response.output_item.added":
            index, item = _get(event, "output_index"), _item_dict(_get(event, "item"))
            if (type(index) is not int or index != len(added) or index >= 8
                    or not isinstance(item, dict) or item.get("type") not in
                    {"function_call", "reasoning", "message"}
                    or item.get("status", "in_progress") != "in_progress"):
                return "REJECTED", None
            added[index] = item
        elif kind == "response.output_item.done":
            index, item = _get(event, "output_index"), _item_dict(_get(event, "item"))
            if (type(index) is not int or index != len(done) or index not in added
                    or not isinstance(item, dict) or item.get("type") != added[index].get("type")
                    or item.get("status", "completed") != "completed"):
                return "REJECTED", None
            partial = added[index]
            for key in ("id", "call_id", "name", "namespace", "role"):
                if key in partial or key in item:
                    if partial.get(key) != item.get(key):
                        return "REJECTED", None
            if item["type"] == "function_call":
                partial_args = partial.get("arguments", "")
                if (not isinstance(partial_args, str) or not isinstance(item.get("arguments"), str)
                        or not item["arguments"].startswith(partial_args)):
                    return "REJECTED", None
            done[index] = item
        elif kind in {"response.function_call_arguments.delta", "response.function_call_arguments.done"}:
            index, item_id = _get(event, "output_index"), _get(event, "item_id")
            if (type(index) is not int or index not in added or index in done
                    or added[index].get("type") != "function_call" or not item_id
                    or item_id != added[index].get("id")):
                return "REJECTED", None
            if kind.endswith(".delta"):
                delta = _get(event, "delta")
                if (not isinstance(delta, str) or index in argument_done
                        or sum(len(s.encode("utf-8")) for s in argument_deltas.get(index, []))
                        + len(delta.encode("utf-8")) > 16_384):
                    return "REJECTED", None
                argument_deltas.setdefault(index, []).append(delta)
            else:
                arguments = _get(event, "arguments")
                if not isinstance(arguments, str) or index in argument_done:
                    return "REJECTED", None
                argument_done[index] = arguments
        elif kind in {"response.content_part.added", "response.content_part.done",
                      "response.output_text.delta", "response.output_text.done"}:
            index, item_id = _get(event, "output_index"), _get(event, "item_id")
            if (type(index) is not int or index not in added or index in done
                    or added[index].get("type") != "message" or not item_id
                    or item_id != added[index].get("id")
                    or _get(event, "content_index") != 0):
                return "REJECTED", None
            if kind == "response.content_part.added":
                part = _item_dict(_get(event, "part"))
                if (index in part_added or not isinstance(part, dict)
                        or part.get("type") != "output_text" or not isinstance(part.get("text"), str)
                        or len(part["text"].encode("utf-8")) > 16_384):
                    return "REJECTED", None
                part_added[index] = part["text"]
            elif kind == "response.output_text.delta":
                delta = _get(event, "delta")
                if (index not in part_added or index in text_done or index in part_done
                        or not isinstance(delta, str)
                        or sum(len(s.encode("utf-8")) for s in text_deltas.get(index, []))
                        + len(delta.encode("utf-8")) > 16_384):
                    return "REJECTED", None
                text_deltas.setdefault(index, []).append(delta)
            elif kind == "response.output_text.done":
                full = _get(event, "text")
                if (index not in part_added or index in text_done or not isinstance(full, str)
                        or full != part_added[index] + "".join(text_deltas.get(index, []))):
                    return "REJECTED", None
                text_done[index] = full
            else:
                part = _item_dict(_get(event, "part"))
                if (index not in part_added or index in part_done or not isinstance(part, dict)
                        or part.get("type") != "output_text" or not isinstance(part.get("text"), str)
                        or part["text"] != (text_done.get(index) if index in text_done
                                            else part_added[index] + "".join(text_deltas.get(index, [])))):
                    return "REJECTED", None
                part_done[index] = part["text"]
        elif kind == "response.completed":
            if seen_terminal or number != len(events) - 1 or _get(event, "response") is not response:
                return "REJECTED", None
            seen_terminal = True
        elif kind in {
            "response.metadata", "response.reasoning_summary_part.added",
            "response.reasoning_summary_part.done", "response.reasoning_summary_text.delta",
            "response.reasoning_summary_text.done", "response.reasoning_text.delta",
            "response.reasoning_text.done",
        }:
            continue
        else:
            # Delta/content/reasoning extensions need their own exact validation.
            return "REJECTED", None
    if not seen_terminal or not done or len(added) != len(done):
        return "REJECTED", None
    for index, item in done.items():
        if item["type"] == "function_call":
            if index in argument_deltas and index not in argument_done:
                return "REJECTED", None
            if index in argument_done and (argument_done[index] != item["arguments"] or
                                           index in argument_deltas and "".join(argument_deltas[index]) != item["arguments"]):
                return "REJECTED", None
        elif index in argument_deltas or index in argument_done:
            return "REJECTED", None
        if item["type"] == "message":
            content = item.get("content")
            if (not isinstance(content, list) or len(content) != 1
                    or not isinstance(content[0], dict) or content[0].get("type") != "output_text"
                    or not isinstance(content[0].get("text"), str)):
                return "REJECTED", None
            final_text = content[0]["text"]
            if (index in part_added or index in part_done or index in text_deltas or index in text_done):
                if (index not in part_added or index not in part_done
                        or index in text_deltas and index not in text_done
                        or part_done[index] != final_text
                        or index in text_done and text_done[index] != final_text):
                    return "REJECTED", None
    items = [done[index] for index in range(len(done))]
    if final_message_request and (
        not items or items[-1].get("type") != "message"
        or any(entry.get("type") != "reasoning" for entry in items[:-1])
    ):
        return "REJECTED", None
    if first_tool_request and items[-1].get("type") != "function_call":
        # A complete message is a valid no-tool decision, still classified below.
        if not (len(items) == 1 and items[0].get("type") == "message"):
            return "REJECTED", None
    # This is a separate validation view, never a claim that terminal.output had items.
    return "SYNTHETIC_STREAM_RECONCILED", {
        "id": expected_response_id, "model": expected_model,
        "status": "completed", "output": items, "text": _get(response, "text"),
    }


def _arguments(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, str):
        return None
    try:
        if len(raw.encode("utf-8")) > 16_384:
            return None
    except UnicodeError:
        return None
    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate")
            result[key] = value
        return result
    try:
        value = json.loads(raw, object_pairs_hook=unique,
                           parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite")))
    except (ValueError, TypeError, UnicodeError):
        return None
    return value if isinstance(value, dict) else None


def _short_id(value: Any) -> bool:
    return isinstance(value, str) and 1 <= len(value) <= 128


def _reasoning_valid(item: dict[str, Any], *, require_encrypted: bool) -> bool:
    if (not set(item).issubset({"id", "type", "status", "summary", "content", "encrypted_content"})
            or item.get("type") != "reasoning" or not _short_id(item.get("id"))
            or item.get("status", "completed") != "completed"
            or not isinstance(item.get("summary"), list) or len(item["summary"]) > 16):
        return False
    opaque = item.get("encrypted_content")
    if require_encrypted and (not isinstance(opaque, str) or not 1 <= len(opaque) <= 524_288):
        return False
    if opaque is not None and (not isinstance(opaque, str) or not 1 <= len(opaque) <= 524_288):
        return False
    for field_name, part_type in (("summary", "summary_text"), ("content", "reasoning_text")):
        parts = item.get(field_name, [])
        if not isinstance(parts, list) or len(parts) > 16:
            return False
        for part in parts:
            if (not isinstance(part, dict) or set(part) != {"type", "text"}
                    or part.get("type") != part_type or not isinstance(part.get("text"), str)
                    or len(part["text"]) > 16_384):
                return False
    try:
        return len(json.dumps(item, ensure_ascii=False).encode("utf-8")) <= 600_000
    except (TypeError, ValueError, UnicodeError):
        return False


@dataclass(frozen=True)
class FirstOutputClassification:
    code: str
    response_status: str
    model_match: bool
    item_count: int
    item_types: tuple[str, ...]
    function_call_count: int
    namespace_present: bool
    id_present: bool
    call_id_present_valid: bool
    arguments_json_valid: bool
    allowed_tool_identity_match: bool
    reasoning_encrypted_present: bool
    first_failing_check: str
    accepted_items: tuple[dict[str, Any], ...] = field(default=(), repr=False)
    accepted_call: dict[str, Any] | None = field(default=None, repr=False)

    def safe_metadata(self) -> dict[str, object]:
        """Explicit whitelist; never serialize accepted_items or accepted_call."""
        return {name: getattr(self, name) for name in (
            "code", "response_status", "model_match", "item_count", "item_types",
            "function_call_count", "namespace_present", "id_present",
            "call_id_present_valid", "arguments_json_valid",
            "allowed_tool_identity_match", "reasoning_encrypted_present",
            "first_failing_check",
        )}


def classify_first_completed_response(
    response: Any, *, expected_model: str, expected_namespace: str,
    expected_name: str, expected_arguments: dict[str, str],
    sole_pinned_tool: bool, expected_response_id: str | None = None,
) -> FirstOutputClassification:
    """Classify a typed SDK completion without granting dispatch by itself.

    The caller must separately enforce scope, plan, epoch, wire receipt and
    handler identity. A missing namespace is safe only with one pinned tool.
    """
    status = _get(response, "status")
    status_label = status if isinstance(status, str) and status in {"completed", "failed", "incomplete"} else "other"
    model_match = _get(response, "model") == expected_model
    output = _get(response, "output")
    values = [_item_dict(item) for item in output] if isinstance(output, list) else []
    types = tuple((value.get("type") if isinstance(value.get("type"), str)
                   and value.get("type") in {"reasoning", "function_call", "message"}
                   else "other") if isinstance(value, dict) else "other" for value in values)
    calls = [value for value in values if isinstance(value, dict) and value.get("type") == "function_call"]
    call = calls[0] if calls else None
    namespace_present = bool(call is not None and "namespace" in call)
    id_present = bool(call is not None and "id" in call)
    call_id_valid = bool(call is not None and _short_id(call.get("call_id")))
    args = _arguments(call.get("arguments")) if call is not None else None
    args_valid = args is not None
    identity_match = bool(call is not None and call.get("name") == expected_name
                          and (call.get("namespace") == expected_namespace if namespace_present
                               else sole_pinned_tool))
    encrypted_present = any(isinstance(value, dict) and value.get("type") == "reasoning"
                            and isinstance(value.get("encrypted_content"), str)
                            and bool(value["encrypted_content"]) for value in values)

    def result(code: str, *, accepted: bool = False) -> FirstOutputClassification:
        assert code in _CODES
        return FirstOutputClassification(
            code, status_label, model_match, len(values), types, len(calls),
            namespace_present, id_present, call_id_valid, args_valid,
            identity_match, encrypted_present,
            "NONE" if accepted or code == "MODEL_CHOSE_MESSAGE_NO_TOOL" else code,
            tuple(values) if accepted else (), call.copy() if accepted and call else None,
        )

    if status_label in {"failed", "incomplete"}:
        return result("PROVIDER_FAILED_OR_INCOMPLETE")
    response_id = _get(response, "id")
    if (status_label != "completed" or not model_match or not _short_id(response_id)
            or expected_response_id is not None and response_id != expected_response_id):
        return result("MODEL_OR_TERMINAL_MISMATCH")
    if isinstance(output, list) and not output:
        return result("COMPLETED_EMPTY_OUTPUT")
    if not _present(response, "output") or output is None:
        return result("STREAM_TERMINAL_OUTPUT_MISMATCH")
    if not isinstance(output, list) or len(values) > 8:
        return result("UNSUPPORTED_OUTPUT_ITEMS")
    if len(calls) > 1:
        return result("MULTIPLE_CALLS_UNSUPPORTED")
    if types.count("message") > 1:
        return result("UNSUPPORTED_OUTPUT_ITEMS")
    if "other" in types or (call is not None and "message" in types):
        return result("UNSUPPORTED_OUTPUT_ITEMS")
    if call is None and types[-1] != "message":
        return result("UNSUPPORTED_OUTPUT_ITEMS")
    if call is not None and types[-1] != "function_call":
        return result("UNSUPPORTED_OUTPUT_ITEMS")
    seen = {response_id}
    for value in values:
        if not isinstance(value, dict):
            return result("UNSUPPORTED_OUTPUT_ITEMS")
        item_id = value.get("id")
        if item_id is not None:
            if not _short_id(item_id) or item_id in seen:
                return result("FUNCTION_CALL_SHAPE_MISMATCH" if value.get("type") == "function_call"
                              else "REASONING_REPLAY_UNSUPPORTED")
            seen.add(item_id)
        if value.get("type") == "reasoning":
            if not _reasoning_valid(value, require_encrypted=call is not None):
                return result("REASONING_REPLAY_UNSUPPORTED")
        elif value.get("type") == "message":
            if (value.get("role") != "assistant" or value.get("status", "completed") != "completed"
                    or not isinstance(value.get("content"), list)
                    or any(not isinstance(part, dict) or part.get("type") != "output_text"
                           or not isinstance(part.get("text"), str)
                           or len(part["text"]) > 16_384
                           for part in value["content"])):
                return result("UNSUPPORTED_OUTPUT_ITEMS")
    try:
        output_size = sum(len(json.dumps(value, ensure_ascii=False).encode("utf-8")) for value in values)
    except (TypeError, ValueError, UnicodeError):
        return result("UNSUPPORTED_OUTPUT_ITEMS")
    if output_size > 1_000_000:
        return result("UNSUPPORTED_OUTPUT_ITEMS")
    if call is None:
        return result("MODEL_CHOSE_MESSAGE_NO_TOOL")
    if (not set(call).issubset({"id", "call_id", "name", "namespace", "type", "arguments", "status"})
            or call.get("type") != "function_call" or call.get("status", "completed") != "completed"
            or not call_id_valid or call["call_id"] in seen
            or not args_valid or not identity_match or args != expected_arguments):
        return result("FUNCTION_CALL_SHAPE_MISMATCH")
    return result("FUNCTION_CALL_ACCEPTED", accepted=True)
