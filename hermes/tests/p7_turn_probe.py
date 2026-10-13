"""Pinned native Hermes tool round trip using only an in-memory Responses stream."""

from __future__ import annotations

import json
import shutil
import socket
import sys
import tempfile
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import httpx
from openai.resources.responses.responses import Responses

from hermes.app.llm.observation import FrozenFile, StageBinding, sha256
from hermes.app.llm.siwc import AccessGrant, SYNTHETIC_FORMAT
from hermes.app.native_boundary import NativePlan, NativeResponsesPolicy, native_scope, payload_digest


def main() -> None:
    pinned = Path(sys.argv[1]).resolve(strict=True)
    frozen = Path(sys.argv[2]).resolve(strict=True)
    mode = sys.argv[3]
    modes = {
        "success", "message_no_tool", "optional_id", "optional_namespace", "optional_status",
        "bad_name", "bad_namespace", "tool_search", "bad_path", "extra_args",
        "duplicate_calls", "missing_call_id", "duplicate_id", "bad_arguments", "unknown_item",
        "reasoning_item", "reasoning_missing_opaque", "reasoning_bad_status", "reasoning_duplicate_id",
        "reasoning_unknown_field", "reasoning_after_call", "reasoning_call_id_collision",
        "reasoning_changed_history", "failed", "incomplete", "refusal", "missing_terminal",
        "wrong_model", "wrong_response_id", "second_bad_json", "changed_reference",
        "wrong_native_id", "fabricated_result", "wrong_second_id", "third_call",
        "missing_history_call", "wrong_history_call_id", "stale_epoch", "third_request",
    }
    if mode not in modes:
        raise AssertionError("UNKNOWN_MODE")
    with (
        patch.object(socket.socket, "connect", side_effect=AssertionError("NETWORK_FORBIDDEN")),
        patch.object(socket.socket, "connect_ex", side_effect=AssertionError("NETWORK_FORBIDDEN")),
        patch("socket.create_connection", side_effect=AssertionError("NETWORK_FORBIDDEN")),
    ):
        import agent.skill_commands as commands
        import agent.turn_api_call as api_call
        from agent import process_bootstrap
        from run_agent import AIAgent
        import tools.skills_tool as skill_tool
        import hermes.app.native_boundary as boundary
        import hermes.app.llm.native_responses as bridge

        if not Path(api_call.__file__).resolve().is_relative_to(pinned):
            raise AssertionError("WRONG_PINNED_SOURCE")
        skill_id = "medvision-evidence-fusion"
        reference = "references/NO_FINDING_POLICY.md"
        temporary_root = tempfile.TemporaryDirectory(prefix="medvision-p7-frozen-") if mode == "changed_reference" else None
        if temporary_root is not None:
            copied = Path(temporary_root.name)
            shutil.copytree(frozen / skill_id, copied / skill_id)
            frozen = copied
        skill_bytes = (frozen / skill_id / "SKILL.md").read_bytes()
        ref_bytes = (frozen / skill_id / reference).read_bytes()
        if (
            sha256(skill_bytes) != "74b10336892a3a1c21b032fa056ce72174758902e1ba49c1c8cf5787fb3b4ef9"
            or sha256(ref_bytes) != "8f7ef38de42cb9328e93d610e91584413815b6a0be9430a4bd02dd145dae8fb4"
        ):
            raise AssertionError("FROZEN_FIXTURE_BYTES_MISMATCH")
        with patch.object(skill_tool, "_skill_search_dirs", return_value=([frozen], [frozen], frozen)):
            preload, loaded, missing = commands.build_preloaded_skills_prompt([skill_id], task_id="SYN-TASK")
        raw_skill = skill_bytes.decode("utf-8", "strict")
        if loaded != [skill_id] or missing or preload.count(raw_skill) != 1:
            raise AssertionError("PRELOAD_NOT_EXACT")
        system = "SYNTHETIC_TEST_ONLY\n" + preload
        user = "SYNTHETIC_USER_ONLY: read the approved reference, then return two-field JSON."
        tool_definition = {"type": "function", "function": skill_tool.SKILL_VIEW_SCHEMA}
        binding = StageBinding("SYN-RUN", "SYN-ATTEMPT", "SYN-STAGE", "a" * 64, "b" * 64, 1)
        turn = "SYN-SESSION:SYN-TASK:12345678"
        policy = NativeResponsesPolicy(system, user, time.monotonic() + 45,
                                       tool_schema_digest=payload_digest([tool_definition]))
        plan = NativePlan(
            binding, "p7-offline-v1", turn, turn + ":api:1", None, (raw_skill,), frozen,
            FrozenFile(skill_id, f"{skill_id}/SKILL.md", sha256(skill_bytes)),
            FrozenFile(skill_id, f"{skill_id}/{reference}", sha256(ref_bytes)),
            turn + ":api:2", None, (raw_skill,), responses_policy=policy,
        )
        grant = AccessGrant(
            bearer="DUMMY_SYNTHETIC_TOKEN_NEVER_VALID",
            scopes=frozenset({"chatgpt.tokens.use.direct", "resource.invoke"}),
            approved_model="gpt-6.1-sol", approved_base_url="https://api.openai.com/v1",
            personal_synthetic_consent=True, strict_format_capability=True,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
        )
        calls: list[dict[str, object]] = []
        sdk_calls: list[int] = []
        handler_calls: list[int] = []
        worker_threads: list[int] = []
        main_thread = threading.get_ident()
        diagnostics: list[dict[str, object]] = []

        def fake_http(request: httpx.Request) -> httpx.Response:
            body = json.loads(request.content)
            calls.append({"method": request.method, "path": request.url.path,
                          "input_count": len(body.get("input", [])),
                          "input_types": [item.get("type", item.get("role")) for item in body.get("input", [])],
                          "has_previous_response_id": "previous_response_id" in body,
                          "tool_count": len(body.get("tools", [])),
                          "has_call_output": any(isinstance(x, dict) and x.get("type") == "function_call_output"
                                                 for x in body.get("input", []))})
            worker_threads.append(threading.get_ident())
            index = len(calls)
            response_id = f"resp_SYN_{index}"
            arguments = {"name": skill_id, "file_path": reference}
            call_item = {
                "id": "fc_SYN_1", "call_id": "call_SYN_1", "type": "function_call",
                "name": "skill_view", "namespace": "medvision_clinical",
                "arguments": json.dumps(arguments, separators=(",", ":")), "status": "completed",
            }
            if index == 1:
                if mode == "bad_name": call_item["name"] = "other"
                if mode == "bad_namespace": call_item["namespace"] = "other"
                if mode == "tool_search": call_item["type"] = "tool_search_call"
                if mode == "bad_path": arguments["file_path"] = "references/OTHER.md"
                if mode == "extra_args": arguments["extra"] = "synthetic"
                if mode == "bad_arguments": call_item["arguments"] = "{bad"
                elif mode in {"bad_path", "extra_args"}:
                    call_item["arguments"] = json.dumps(arguments, separators=(",", ":"))
                if mode == "missing_call_id": call_item.pop("call_id")
                if mode == "optional_id": call_item.pop("id")
                if mode == "optional_namespace": call_item.pop("namespace")
                if mode == "optional_status": call_item.pop("status")
                if mode == "duplicate_id": call_item["call_id"] = call_item["id"]
                output: list[dict] = [call_item]
                if mode == "message_no_tool":
                    output = [{"type": "message", "id": "msg_SYN_1", "role": "assistant",
                               "status": "completed", "content": [
                                   {"type": "output_text", "text": "SYNTHETIC_NO_TOOL"}]}]
                if mode == "duplicate_calls": output.append(call_item.copy())
                if mode == "unknown_item": output = [{"type": "unknown", "id": "u1"}]
                if mode in {"reasoning_item", "reasoning_missing_opaque", "reasoning_changed_history", "reasoning_bad_status",
                            "reasoning_duplicate_id", "reasoning_unknown_field",
                            "reasoning_after_call", "reasoning_call_id_collision"}:
                    reasoning = {"type": "reasoning", "id": "r1", "status": "completed", "summary": [],
                                 "encrypted_content": "SYNTHETIC_OPAQUE_FIXTURE_NOT_PROVIDER"}
                    if mode == "reasoning_missing_opaque": reasoning.pop("encrypted_content")
                    if mode == "reasoning_bad_status": reasoning["status"] = "incomplete"
                    if mode == "reasoning_duplicate_id": reasoning["id"] = call_item["id"]
                    if mode == "reasoning_call_id_collision": reasoning["id"] = call_item["call_id"]
                    if mode == "reasoning_unknown_field": reasoning["unexpected"] = "synthetic"
                    output.insert(1 if mode == "reasoning_after_call" else 0, reasoning)
            else:
                output_text = '{"status":"ok","message":"hello"}'
                if mode == "second_bad_json": output_text = '{"status":"ok","message":"hello","extra":1}'
                output = [{"type": "message", "role": "assistant", "content": [
                    {"type": "output_text", "text": output_text},
                ]}]
                if mode == "third_call": output = [call_item]
            response = {"id": response_id, "object": "response", "model": policy.model,
                        "status": "completed", "text": {"format": SYNTHETIC_FORMAT}, "output": output}
            if mode == "wrong_model": response["model"] = "other"
            if mode == "wrong_second_id" and index == 2: response["id"] = "other"
            kind = "response.completed"
            if mode in {"failed", "incomplete"} and index == 1:
                response["status"] = mode
                kind = "response." + mode
            created = {"type": "response.created", "response": {
                "id": response_id, "status": "in_progress", "model": policy.model, "output": []}}
            if mode == "wrong_response_id": created["response"]["id"] = "other"
            events = [("response.created", created), (kind, {"type": kind, "response": response})]
            if mode == "missing_terminal" and index == 1: events = events[:1]
            if mode == "refusal" and index == 1:
                events = events[:1] + [("response.refusal.delta", {"type": "response.refusal.delta", "delta": "no"})]
            sse = "".join("event: " + name + "\ndata: " + json.dumps(payload) + "\n\n" for name, payload in events)
            return httpx.Response(200, content=sse)

        original_read = skill_tool.skill_view

        def observed_read(*args, **kwargs):
            handler_calls.append(threading.get_ident())
            return original_read(*args, **kwargs)

        original_sdk_create = Responses.create

        def observed_sdk_create(resource, *args, **kwargs):
            sdk_calls.append(1)
            return original_sdk_create(resource, *args, **kwargs)

        original_result = boundary.record_tool_result
        original_capture = boundary.capture_final_request

        def observed_capture(payload, **kwargs):
            try:
                return original_capture(payload, **kwargs)
            except boundary.NativeBoundaryError as error:
                messages = payload.get("messages", []) if isinstance(payload, dict) else []
                active = boundary._ACTIVE.get()
                diagnostics.append({
                    "code": error.code,
                    "roles": [m.get("role") for m in messages if isinstance(m, dict)],
                    "assistant_keys": sorted(messages[2]) if len(messages) > 2 and isinstance(messages[2], dict) else [],
                    "assistant_call_ids": [c.get("id") for c in messages[2].get("tool_calls", [])]
                    if len(messages) > 2 and isinstance(messages[2], dict) else [],
                    "assistant_call_keys": [sorted(c) for c in messages[2].get("tool_calls", [])]
                    if len(messages) > 2 and isinstance(messages[2], dict) else [],
                    "function_keys": [sorted(c.get("function", {})) for c in messages[2].get("tool_calls", [])]
                    if len(messages) > 2 and isinstance(messages[2], dict) else [],
                    "function_name": [c.get("function", {}).get("name") for c in messages[2].get("tool_calls", [])]
                    if len(messages) > 2 and isinstance(messages[2], dict) else [],
                    "argument_text_match": bool(active and active.accepted_call_item and len(messages) > 2
                                                and messages[2].get("tool_calls") and
                                                messages[2]["tool_calls"][0].get("function", {}).get("arguments")
                                                == active.accepted_call_item.get("arguments")),
                    "assistant_calls_match": bool(active and active.accepted_call_item and len(messages) > 2
                                                  and messages[2].get("tool_calls") == [{
                        "id": active.native_tool_call_id, "type": "function", "function": {
                            "name": "skill_view", "arguments": active.accepted_call_item.get("arguments")}}]),
                    "assistant_content_type": type(messages[2].get("content")).__name__
                    if len(messages) > 2 and isinstance(messages[2], dict) else None,
                    "assistant_content_length": len(messages[2].get("content") or "")
                    if len(messages) > 2 and isinstance(messages[2], dict) else None,
                    "tool_keys": sorted(messages[3]) if len(messages) > 3 and isinstance(messages[3], dict) else [],
                    "tool_id": messages[3].get("tool_call_id") if len(messages) > 3 and isinstance(messages[3], dict) else None,
                    "tool_result_match": bool(active and len(messages) > 3 and isinstance(messages[3], dict)
                                              and messages[3].get("content") == active.native_tool_result),
                })
                raise

        def observed_result(name, result):
            original_result(name, result)
            if mode == "reasoning_changed_history":
                boundary._state().accepted_output_items[0]["id"] = "changed"
            if mode == "changed_reference":
                (frozen / skill_id / reference).write_bytes(b"synthetic changed after native read")
            if mode == "fabricated_result":
                boundary._state().native_tool_result = "FABRICATED"
            if mode == "missing_history_call":
                boundary._state().accepted_call_item = None
            if mode == "wrong_history_call_id":
                boundary._state().accepted_call_item["call_id"] = "other_call"
            if mode == "stale_epoch":
                from dataclasses import replace
                state = boundary._state()
                state.plan = replace(state.plan, binding=replace(state.plan.binding, context_epoch=2))

        with (
            patch("model_tools.get_tool_definitions", return_value=[tool_definition]),
            patch("model_tools.check_toolset_requirements", return_value={}),
            patch.object(process_bootstrap, "OpenAI"),
        ):
            agent = AIAgent(
                api_key="SYNTHETIC_NONSECRET", base_url="https://offline.invalid/v1",
                model=policy.model, provider="custom", api_mode="chat_completions",
                quiet_mode=True, skip_context_files=True, skip_memory=True,
                skip_background_review=True, enabled_toolsets=["skills"],
                max_iterations=2, session_id="SYN-SESSION",
            )
        agent._cached_system_prompt = system
        agent._use_prompt_caching = False
        agent.compression_enabled = False
        agent._disable_streaming = True
        agent._api_max_retries = 1
        agent._relay_pending_turn_id = "SYN-TURN"
        inner = httpx.MockTransport(fake_http)
        original_facade_create = bridge._CompletionFacade.create

        def changed_facade_create(facade, **kwargs):
            completion = original_facade_create(facade, **kwargs)
            if mode == "wrong_native_id" and completion.choices[0].message.tool_calls:
                completion.choices[0].message.tool_calls[0].id = "wrong_native_id"
            return completion

        with (
            patch.object(skill_tool, "_skill_search_dirs", return_value=([frozen], [frozen], frozen)),
            patch.object(skill_tool, "skill_view", side_effect=observed_read),
            patch.object(agent, "_try_refresh_env_client_credentials", return_value=None),
            patch.object(agent, "_resolved_api_call_timeout", return_value=30.0),
            patch.object(agent, "_persist_session"),
            patch.object(agent, "_save_trajectory"),
            patch.object(agent, "_cleanup_task_resources"),
            patch.object(agent, "_flush_messages_to_session_db", return_value=True),
            patch("agent.turn_context.uuid.uuid4", return_value=uuid.UUID("12345678-1234-1234-1234-123456789abc")),
            patch.object(Responses, "create", observed_sdk_create),
            patch.object(boundary, "record_tool_result", side_effect=observed_result),
            patch.object(boundary, "capture_final_request", side_effect=observed_capture),
            patch.object(bridge._CompletionFacade, "create", changed_facade_create),
        ):
            with native_scope(plan) as state:
                bridge.bind_synthetic_responses_agent(agent, inner, grant)
                result = agent.run_conversation(user, task_id="SYN-TASK")
                receipts = list(state.responses_receipts or [])
                captured = state.captured_requests
                dispatches = state.tool_dispatches
                call_id = state.native_tool_call_id
                accepted_response_id = state.accepted_response_id
                third_denied = False
                if mode == "third_request" and result.get("completed"):
                    try:
                        bridge._CompletionFacade(agent, inner, grant).create(
                            model=policy.model,
                            messages=[{"role": "system", "content": system},
                                      {"role": "user", "content": user}],
                            tools=[tool_definition], reasoning_effort="medium", timeout=30.0,
                        )
                    except boundary.NativeBoundaryError:
                        third_denied = True
                    else:
                        raise AssertionError("THIRD_REQUEST_ALLOWED")
        agent.client.close()
        if temporary_root is not None: temporary_root.cleanup()
        print(json.dumps({
            "mode": mode, "completed": result.get("completed"),
            "final_response_valid": result.get("final_response") == '{"status":"ok","message":"hello"}',
            "calls": calls, "sdk_calls": len(sdk_calls), "handler_calls": len(handler_calls),
            "dispatches": dispatches, "captured": captured, "receipts": len(receipts),
            "receipt_ids": [item.api_request_id for item in receipts],
            "receipt_provenance": [item.provenance for item in receipts],
            "binding_ok": all(item.binding == binding and item.model_turn_id == turn for item in receipts),
            "call_bound": bool(call_id and accepted_response_id and len(receipts) == 2
                               and receipts[1].call_id == call_id
                               and receipts[1].response_id == accepted_response_id
                               and receipts[1].tool_result_sha256),
            "worker_thread": bool(worker_threads and all(x != main_thread for x in worker_threads)),
            "third_denied": third_denied,
            "first_output_metadata": state.first_output_metadata,
            "error": (str(result.get("error")) + " " + str(result.get("failure_reason")))[:500],
            "diagnostics": diagnostics,
        }))


if __name__ == "__main__":
    main()
