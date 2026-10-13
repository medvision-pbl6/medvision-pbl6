"""P4 subprocess probe: a pinned Agent turn with an in-memory SDK transport.

This is test code. It never supplies a real credential or opens a socket.
"""

from __future__ import annotations

import json
import socket
import sys
import threading
import uuid
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import httpx
import openai

from hermes.app.llm.observation import FrozenFile, StageBinding, sha256
from hermes.app.native_boundary import NativeBoundaryError, NativePlan, native_scope, payload_digest


def _reply(*, tool: bool = False, allowed: bool = False) -> httpx.Response:
    message: dict[str, object] = {"role": "assistant", "content": "" if tool else "SYNTHETIC_DONE"}
    if tool:
        args = {"name": "medvision-evidence-fusion", "file_path": "references/NO_FINDING_POLICY.md"}
        if not allowed:
            args["file_path"] = "references/NOT_SELECTED.md"
        message["tool_calls"] = [{
            "id": "SYN-CALL-1", "type": "function",
            "function": {"name": "skill_view", "arguments": json.dumps(args)},
        }]
    return httpx.Response(200, json={
        "id": "SYN-RESPONSE", "object": "chat.completion", "created": 1,
        "model": "synthetic-offline",
        "choices": [{"index": 0, "finish_reason": "tool_calls" if tool else "stop", "message": message}],
    })


def main() -> None:
    patched_root = Path(sys.argv[1]).resolve(strict=True)
    frozen_root = Path(sys.argv[2]).resolve(strict=True)
    mode = sys.argv[3]
    if mode not in {"text", "denied", "allowed", "missingblock", "badfile", "reorder", "duplicate", "threadscope", "noscope"}:
        raise AssertionError("UNKNOWN_PROBE")

    # Socket denial is defense in depth: the SDK itself only receives MockTransport.
    with patch.object(socket.socket, "connect", side_effect=AssertionError("NETWORK_FORBIDDEN")):
        import agent.conversation_loop as loop
        import agent.skill_commands as skill_commands
        import agent.turn_api_call as turn_api_call
        import hermes.app.native_boundary as boundary
        import model_tools
        import tools.skills_tool as skills_tool
        from agent import process_bootstrap
        from run_agent import AIAgent
        from tools.registry import registry

        for module in (loop, turn_api_call, model_tools, skills_tool):
            if not Path(module.__file__).resolve().is_relative_to(patched_root):
                raise AssertionError("WRONG_PINNED_SOURCE")

        skill_id = "medvision-evidence-fusion"
        reference = "references/NO_FINDING_POLICY.md"
        with patch.object(skills_tool, "_skill_search_dirs", return_value=([frozen_root], [frozen_root], frozen_root)):
            preload, names, missing = skill_commands.build_preloaded_skills_prompt([skill_id], task_id="SYN-TASK")
            viewed = json.loads(skills_tool.skill_view(skill_id, reference, task_id="SYN-TASK", preprocess=False))
        if names != [skill_id] or missing or not viewed.get("success"):
            raise AssertionError("NATIVE_FROZEN_LOAD_FAILED")
        ref_text = viewed.get("content")
        if not isinstance(ref_text, str) or not ref_text:
            raise AssertionError("NATIVE_REFERENCE_EMPTY")
        raw_skill = (frozen_root / skill_id / "SKILL.md").read_bytes().decode("utf-8", errors="strict")
        raw_ref = (frozen_root / skill_id / reference).read_bytes().decode("utf-8", errors="strict")
        if raw_skill not in preload or ref_text != raw_ref:
            raise AssertionError("NATIVE_LOAD_DIFFERS_FROM_FROZEN_BYTES")
        frozen_skill = FrozenFile(skill_id, f"{skill_id}/SKILL.md", sha256((frozen_root / skill_id / "SKILL.md").read_bytes()))
        frozen_ref = FrozenFile(skill_id, f"{skill_id}/{reference}", sha256((frozen_root / skill_id / reference).read_bytes()))
        system_prompt = "SYNTHETIC_TEST_ONLY\n" + preload
        if mode not in {"denied", "allowed"}:
            system_prompt += "\n" + ref_text
        wire: list[dict[str, object]] = []
        wire_threads: list[int] = []
        transport_receipts: list[dict[str, str]] = []
        transport_errors: list[str] = []
        pre_sdk: list[dict[str, object]] = []
        capture_ids: list[tuple[str, str]] = []
        calibrating = True
        tool_threads: list[tuple[int, str]] = []
        handler_calls: list[dict[str, object]] = []
        main_thread = threading.get_ident()

        def transport(request: httpx.Request) -> httpx.Response:
            nonlocal calibrating
            if request.url.host != "offline.invalid" or request.url.path != "/v1/chat/completions":
                raise AssertionError("UNEXPECTED_TRANSPORT_DESTINATION")
            body = json.loads(request.content)
            call_index = len(pre_sdk) - 1 if calibrating else len(wire)
            if calibrating:
                return _reply(tool=mode in {"denied", "allowed"} and call_index == 0, allowed=mode == "allowed")
            active = boundary._ACTIVE.get()
            if active is None or active.receipt is None or call_index >= len(pre_sdk):
                transport_errors.append(f"scope={active is not None} receipt={active.receipt is not None if active else False} index={call_index} pre={len(pre_sdk)}")
                raise AssertionError("TRANSPORT_SCOPE_OR_NATIVE_RECEIPT_MISSING")
            keys = ("model", "messages", "tools")
            before = {key: pre_sdk[call_index].get(key) for key in keys}
            after = {key: body.get(key) for key in keys}
            if before != after or active.receipt.payload_sha256 != payload_digest(pre_sdk[call_index]):
                transport_errors.append(f"projection={before == after} receipt={active.receipt.payload_sha256 == payload_digest(pre_sdk[call_index])}")
                raise AssertionError("TRANSPORT_MODEL_CONTEXT_MISMATCH")
            transport_receipts.append({
                "provenance": "NATIVE_FINAL_TRANSPORT_OBSERVED_OFFLINE",
                "wire_sha256": sha256(request.content),
                "model_facing_sha256": payload_digest(after),
            })
            wire.append(body)
            wire_threads.append(threading.get_ident())
            return _reply(tool=mode in {"denied", "allowed"} and call_index == 0, allowed=mode == "allowed")

        clients: list[openai.OpenAI] = []

        def sdk_client() -> openai.OpenAI:
            client = openai.OpenAI(
                api_key="SYNTHETIC_NONSECRET", base_url="https://offline.invalid/v1",
                http_client=httpx.Client(transport=httpx.MockTransport(transport), trust_env=False, follow_redirects=False),
                max_retries=0,
            )
            clients.append(client)
            return client

        def agent() -> AIAgent:
            with (
                patch("model_tools.get_tool_definitions", return_value=[{"type": "function", "function": skills_tool.SKILL_VIEW_SCHEMA}]),
                patch("model_tools.check_toolset_requirements", return_value={}),
                patch.object(process_bootstrap, "OpenAI"),
            ):
                result = AIAgent(
                    api_key="SYNTHETIC_NONSECRET", base_url="https://offline.invalid/v1",
                    model="synthetic-offline", provider="custom", api_mode="chat_completions",
                    quiet_mode=True, skip_context_files=True, skip_memory=True,
                    skip_background_review=True, enabled_toolsets=["skills"],
                    max_iterations=2,
                    session_id="SYN-SESSION",
                )
            result.client = sdk_client()
            result._cached_system_prompt = system_prompt
            result._use_prompt_caching = False
            result.compression_enabled = False
            result._disable_streaming = True
            result._api_max_retries = 1
            result._relay_pending_turn_id = "SYN-TURN"
            return result

        def run(the_agent: AIAgent) -> dict[str, object]:
            with (
                patch.object(skills_tool, "_skill_search_dirs", return_value=([frozen_root], [frozen_root], frozen_root)),
                patch.object(the_agent, "_try_refresh_env_client_credentials", return_value=None),
                patch.object(the_agent, "_create_request_openai_client", side_effect=lambda **kwargs: sdk_client()),
                patch.object(the_agent, "_persist_session"),
                patch.object(the_agent, "_save_trajectory"),
                patch.object(the_agent, "_cleanup_task_resources"),
                patch.object(the_agent, "_flush_messages_to_session_db", return_value=True),
                patch("agent.turn_context.uuid.uuid4", return_value=uuid.UUID("12345678-1234-1234-1234-123456789abc")),
            ):
                return the_agent.run_conversation("SYNTHETIC_USER", task_id="SYN-TASK")

        def record_calibration(payload, *, api_request_id, turn_id):
            pre_sdk.append(payload)
            capture_ids.append((api_request_id, turn_id))
            return None

        # A real Agent turn supplies the exact synthetic request sequence. During
        # calibration only, the guard is inert; the measured pass below restores it.
        def real_read(args, **kwargs):
            return skills_tool.skill_view(args["name"], args["file_path"], task_id="SYN-TASK", preprocess=False)

        entry = SimpleNamespace(handler=real_read, is_async=False)
        def calibration_guard(name, args):
            if mode == "denied":
                raise NativeBoundaryError("NATIVE_TOOL_DENIED")
            return None

        with patch.object(boundary, "capture_final_request", side_effect=record_calibration), patch.object(boundary, "require_dispatch", side_effect=calibration_guard), patch.object(registry, "get_entry", return_value=entry):
            run(agent())
        expected_calls = 2 if mode in {"denied", "allowed"} else 1
        if len(pre_sdk) != expected_calls or wire:
            raise AssertionError("CALIBRATION_NOT_ISOLATED")
        calibrating = False
        escaped_ref = json.dumps(ref_text, ensure_ascii=False)[1:-1]
        if mode == "allowed":
            tool_contents = [item.get("content") for item in pre_sdk[1].get("messages", []) if item.get("role") == "tool"]
            if len(tool_contents) != 1 or not isinstance(tool_contents[0], str):
                raise AssertionError("NATIVE_REFERENCE_TOOL_RESULT_MISSING")
            parsed_tool = json.loads(tool_contents[0])
            if parsed_tool.get("content") != raw_ref:
                raise AssertionError("NATIVE_REFERENCE_RESULT_DIFFERS_FROM_FROZEN")

        binding = StageBinding("SYN-RUN", "SYN-ATTEMPT", "SYN-STAGE", "a" * 64, "b" * 64, 1)
        plan = NativePlan(
            binding, "p4-synthetic-v1", capture_ids[0][1], capture_ids[0][0],
            payload_digest(pre_sdk[0]), (preload,) if mode in {"denied", "allowed"} else (preload, ref_text), frozen_root, frozen_skill, frozen_ref,
            capture_ids[1][0] if expected_calls == 2 else None,
            payload_digest(pre_sdk[1]) if expected_calls == 2 else None,
            (preload, escaped_ref) if mode == "allowed" else (preload,) if mode == "denied" else (),
        )
        if mode == "missingblock":
            plan = replace(plan, required_blocks=(preload, "SYNTHETIC_REQUIRED_REF_NOT_PRESENT"))
        if mode == "reorder":
            plan = replace(plan, required_blocks=(ref_text, preload))
        if mode == "duplicate":
            plan = replace(plan, required_blocks=(preload, preload))
        if mode == "badfile":
            plan = replace(plan, allowed_file=replace(frozen_ref, digest="0" * 64))

        def spy(args, **kwargs):
            handler_calls.append(args)
            return real_read(args, **kwargs)

        original_guard = boundary.require_dispatch
        original_capture = boundary.capture_final_request
        capture_outcomes: list[str] = []

        def observed_capture(payload, *, api_request_id, turn_id):
            try:
                receipt = original_capture(payload, api_request_id=api_request_id, turn_id=turn_id)
                capture_outcomes.append("PASS")
                return receipt
            except NativeBoundaryError as error:
                joined = "\n".join(str(item.get("content", "")) for item in payload.get("messages", []))
                tool_values = [item.get("content") for item in payload.get("messages", []) if item.get("role") == "tool"]
                tool_match = False
                if tool_values and isinstance(tool_values[0], str):
                    try:
                        tool_match = json.loads(tool_values[0]).get("content") == raw_ref
                    except (ValueError, AttributeError):
                        pass
                capture_outcomes.append(f"{error.code}:{api_request_id}:{turn_id}:expected={plan.api_request_id}:{plan.model_turn_id}:counts={[joined.count(block) for block in plan.followup_required_blocks]}:tool_match={tool_match}:tool_count={len(tool_values)}")
                raise

        def observed_guard(name, args):
            try:
                return original_guard(name, args)
            except NativeBoundaryError as error:
                tool_threads.append((threading.get_ident(), error.code))
                raise

        entry = SimpleNamespace(handler=spy, is_async=False)
        if mode == "badfile":
            try:
                with native_scope(plan):
                    raise AssertionError("BAD_FILE_ACCEPTED")
            except NativeBoundaryError as error:
                if error.code != "NATIVE_PLAN_INVALID":
                    raise
            if wire:
                raise AssertionError("BAD_FILE_REACHED_TRANSPORT")
        elif mode == "noscope":
            result = run(agent())
            if wire or result.get("completed"):
                raise AssertionError("UNSCOPED_AGENT_REACHED_TRANSPORT")
        else:
            with native_scope(plan) as state, patch.object(boundary, "require_dispatch", side_effect=observed_guard), patch.object(boundary, "capture_final_request", side_effect=observed_capture), patch.object(registry, "get_entry", return_value=entry):
                result = run(agent())
                if mode in {"missingblock", "reorder", "duplicate"}:
                    if wire or state.receipt is not None:
                        raise AssertionError("MISSING_BLOCK_REACHED_TRANSPORT")
                else:
                    if len(wire) != expected_calls or state.receipt is None:
                        raise AssertionError(f"FULL_AGENT_TRANSPORT_MISSING wire={len(wire)} receipt={state.receipt is not None} failed={result.get('failed')} capture={capture_outcomes} transport_errors={transport_errors} keys={sorted(result)}")
                    # Compare the decoded model-facing projection, not the distinct
                    # pre-SDK-kwargs and JSON-wire hash domains.
                    keys = ("model", "messages", "tools")
                    before = {key: pre_sdk[0].get(key) for key in keys}
                    after = {key: wire[0].get(key) for key in keys}
                    if before != after:
                        raise AssertionError("SDK_MODEL_CONTEXT_CHANGED")
                    if len(transport_receipts) != expected_calls:
                        raise AssertionError("FINAL_TRANSPORT_RECEIPT_MISSING")
                    if state.receipt.payload_sha256 != payload_digest(pre_sdk[-1]):
                        raise AssertionError("NATIVE_RECEIPT_DRIFT")
                    if not result.get("completed"):
                        raise AssertionError("AGENT_TURN_INCOMPLETE")
                if mode == "denied":
                    if handler_calls or not any(code == "NATIVE_TOOL_DENIED" and thread != main_thread for thread, code in tool_threads):
                        raise AssertionError("TOOL_WORKER_DENIAL_UNPROVEN")
                if mode == "allowed" and len(handler_calls) != 1:
                    raise AssertionError("ALLOWED_NATIVE_TOOL_NOT_DISPATCHED")
                if mode == "threadscope":
                    from concurrent.futures import ThreadPoolExecutor
                    from tools.thread_context import propagate_context_to_thread

                    good = {"name": skill_id, "file_path": reference}
                    with ThreadPoolExecutor(max_workers=1) as pool:
                        bare = pool.submit(registry.dispatch, "skill_view", good)
                        try:
                            bare.result(timeout=5)
                        except NativeBoundaryError as error:
                            if error.code != "NATIVE_SCOPE_MISSING":
                                raise
                        else:
                            raise AssertionError("UNSCOPED_WORKER_ALLOWED")
                        propagated = pool.submit(propagate_context_to_thread(registry.dispatch), "skill_view", good)
                        propagated.result(timeout=5)
                    if len(handler_calls) != 1:
                        raise AssertionError("PROPAGATED_WORKER_NOT_ALLOWED")
                    old_receipt = state.receipt
                    state.receipt = replace(old_receipt, binding=replace(binding, context_epoch=2))
                    try:
                        registry.dispatch("skill_view", good)
                    except NativeBoundaryError as error:
                        if error.code != "NATIVE_RECEIPT_INVALID":
                            raise
                    else:
                        raise AssertionError("STALE_EPOCH_ALLOWED")
                    state.receipt = old_receipt

        if wire and not all(thread != main_thread for thread in wire_threads):
            raise AssertionError("SDK_WORKER_THREAD_NOT_USED")
        if mode == "threadscope":
            try:
                registry.dispatch("skill_view", {"name": skill_id, "file_path": reference})
            except NativeBoundaryError as error:
                if error.code != "NATIVE_SCOPE_MISSING":
                    raise
            else:
                raise AssertionError("SCOPE_LEAK_AFTER_TURN")
        for client in clients:
            client.close()
        print(json.dumps({
            "mode": mode, "native_agent_turn": True, "native_frozen_load": True,
            "transport_calls": len(wire), "wire_sha256": sha256(json.dumps(wire, sort_keys=True, ensure_ascii=False).encode()),
            "model_visible_equal": mode in {"text", "denied", "allowed"},
            "transport_receipt": transport_receipts[0]["provenance"] if transport_receipts else None,
            "wire_digests": [item["wire_sha256"] for item in transport_receipts],
            "model_facing_digests": [item["model_facing_sha256"] for item in transport_receipts],
            "worker_denied": mode == "denied" and bool(tool_threads),
            "handler_calls": len(handler_calls),
            "turn_completed": result.get("completed") if mode != "badfile" else None,
            "turn_failed": result.get("failed") if mode != "badfile" else None,
            "thread_scope_checked": mode == "threadscope",
        }, sort_keys=True))


if __name__ == "__main__":
    main()
