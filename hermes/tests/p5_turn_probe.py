"""One real pinned Agent turn with an independently planned offline wire contract."""

from __future__ import annotations

import json
import re
import shutil
import socket
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch

import httpx
import openai

from hermes.app.llm.observation import FrozenFile, StageBinding, sha256
from hermes.app.native_boundary import NativePlan, NativeWirePolicy, native_scope, payload_digest


def fake_response(tool: bool, allowed: bool, *, wrong_args: bool = False, bridge: bool = False) -> httpx.Response:
    message: dict[str, object] = {"role": "assistant", "content": "" if tool else "SYNTHETIC_DONE"}
    if tool:
        arguments = {"name": "medvision-evidence-fusion", "file_path": "references/NO_FINDING_POLICY.md"}
        if not allowed:
            arguments["file_path"] = "references/NOT_SELECTED.md"
        if wrong_args:
            arguments["unexpected"] = "synthetic"
        if bridge:
            arguments = {"query": "SYNTHETIC"}
        message["tool_calls"] = [{"id": "SYN-CALL-1", "type": "function", "function": {
            "name": "tool_search" if bridge else "skill_view", "arguments": json.dumps(arguments),
        }}]
    return httpx.Response(200, json={
        "id": "SYN-RESPONSE", "object": "chat.completion", "created": 1,
        "model": "synthetic-offline", "choices": [{
            "index": 0, "finish_reason": "tool_calls" if tool else "stop", "message": message,
        }],
    })


def main() -> None:
    pinned = Path(sys.argv[1]).resolve(strict=True)
    root = Path(sys.argv[2]).resolve(strict=True)
    mode = sys.argv[3]
    if mode not in {"allowed", "denied", "wrong_args", "bridge", "thread_epoch", "cross_replay", "changed_file", "race_file", "expired", "wrong_model", "wrong_context", "wrong_tools", "no_scope", "no_collector"}:
        raise AssertionError("UNKNOWN_MODE")
    with patch.object(socket.socket, "connect", side_effect=AssertionError("NETWORK_FORBIDDEN")):
        import agent.skill_commands as commands
        import agent.turn_api_call as api_call
        import hermes.app.native_boundary as boundary
        import model_tools
        import tools.skills_tool as skill_tool
        from agent import process_bootstrap
        from run_agent import AIAgent
        from tools.registry import registry

        if not Path(api_call.__file__).resolve().is_relative_to(pinned):
            raise AssertionError("WRONG_PINNED_SOURCE")
        skill_id = "medvision-evidence-fusion"
        ref_path = "references/NO_FINDING_POLICY.md"
        temporary_root = tempfile.TemporaryDirectory(prefix="medvision-p5-frozen-") if mode in {"changed_file", "race_file"} else None
        if temporary_root is not None:
            copied_root = Path(temporary_root.name)
            shutil.copytree(root / skill_id, copied_root / skill_id)
            root = copied_root
        with patch.object(skill_tool, "_skill_search_dirs", return_value=([root], [root], root)):
            preload, loaded, missing = commands.build_preloaded_skills_prompt([skill_id], task_id="SYN-TASK")
        raw_skill_bytes = (root / skill_id / "SKILL.md").read_bytes()
        raw_ref_bytes = (root / skill_id / ref_path).read_bytes()
        raw_skill = raw_skill_bytes.decode("utf-8", "strict")
        raw_ref = raw_ref_bytes.decode("utf-8", "strict")
        if loaded != [skill_id] or missing or preload.count(raw_skill) != 1:
            raise AssertionError("PRELOAD_NOT_EXACT")
        system_text = "SYNTHETIC_TEST_ONLY\n" + preload
        tool_definition = {"type": "function", "function": skill_tool.SKILL_VIEW_SCHEMA}
        tool_digest = payload_digest([tool_definition])
        # Scope entry must succeed even on a busy Mac; expire it only after
        # native_scope has validated the initially live policy.
        deadline = time.monotonic() + 30
        policy = NativeWirePolicy(
            "synthetic-offline",
            "https://offline.invalid", "/v1/chat/completions",
            system_text if mode != "wrong_context" else system_text + "INVALID",
            "SYNTHETIC_USER", tool_digest if mode != "wrong_tools" else "0" * 64,
            raw_ref, deadline, mode in {"denied", "wrong_args", "bridge"},
            tool_name="tool_search" if mode == "bridge" else "skill_view",
        )
        binding = StageBinding("SYN-RUN", "SYN-ATTEMPT", "SYN-STAGE", "a" * 64, "b" * 64, 1)
        expected_turn = "SYN-SESSION:SYN-TASK:12345678"
        plan = NativePlan(
            binding, "p5-offline-v1", expected_turn, expected_turn + ":api:1",
            None, (raw_skill,), root,
            FrozenFile(skill_id, f"{skill_id}/SKILL.md", sha256(raw_skill_bytes)),
            FrozenFile(skill_id, f"{skill_id}/{ref_path}", sha256(raw_ref_bytes)),
            expected_turn + ":api:2", None, (raw_skill,), policy,
        )
        calls: list[dict[str, object]] = []
        handler_calls: list[dict[str, object]] = []
        errors: list[str] = []
        main_thread = threading.get_ident()
        wire_threads: list[int] = []
        thread_checked = False
        cross_replay_checked = False
        late_client = None

        def transport(request: httpx.Request) -> httpx.Response:
            calls.append({"method": request.method, "path": request.url.path})
            wire_threads.append(threading.get_ident())
            return fake_response(len(calls) == 1, mode != "denied", wrong_args=mode == "wrong_args", bridge=mode == "bridge")

        inner = httpx.MockTransport(transport)

        def agent() -> AIAgent:
            with (
                patch("model_tools.get_tool_definitions", return_value=[tool_definition]),
                patch("model_tools.check_toolset_requirements", return_value={}),
                patch.object(process_bootstrap, "OpenAI"),
            ):
                result = AIAgent(
                    api_key="SYNTHETIC_NONSECRET", base_url="https://offline.invalid/v1",
                    model="synthetic-offline", provider="custom", api_mode="chat_completions",
                    quiet_mode=True, skip_context_files=True, skip_memory=True,
                    skip_background_review=True, enabled_toolsets=["skills"],
                    max_iterations=2, session_id="SYN-SESSION",
                )
            result.client = openai.OpenAI(
                api_key="SYNTHETIC_NONSECRET", base_url="https://offline.invalid/v1",
                http_client=httpx.Client(transport=httpx.MockTransport(lambda _r: AssertionError("PRIMARY_CLIENT_USED")), trust_env=False),
                max_retries=0,
            )
            result._cached_system_prompt = system_text
            result._use_prompt_caching = False
            result.compression_enabled = False
            result._disable_streaming = True
            result._api_max_retries = 1
            result._relay_pending_turn_id = "SYN-TURN"
            return result

        def real_read(args, **_kwargs):
            handler_calls.append(args)
            return skill_tool.skill_view(args["name"], args["file_path"], task_id="SYN-TASK", preprocess=False)

        entry = SimpleNamespace(handler=real_read, is_async=False)
        the_agent = agent()
        if mode == "wrong_model":
            the_agent.model = "synthetic-other"
        original_capture = boundary.capture_final_request
        original_install = boundary.install_synthetic_http_client
        original_wire_check = boundary._verify_wire_context

        def observed_capture(*args, **kwargs):
            try:
                receipt = original_capture(*args, **kwargs)
                if mode == "race_file":
                    (root / skill_id / ref_path).write_bytes(b"synthetic changed after pre-SDK capture")
                return receipt
            except boundary.NativeBoundaryError as error:
                active = boundary._ACTIVE.get()
                errors.append("capture:" + error.code + ":" + str(kwargs.get("api_request_id")) + ":" + str(kwargs.get("turn_id")) + ":count=" + str(active.captured_requests if active else None) + ":expected=" + str(plan.followup_api_request_id))
                raise

        def observed_install(*args, **kwargs):
            try:
                return original_install(*args, **kwargs)
            except boundary.NativeBoundaryError as error:
                errors.append("install:" + error.code)
                raise

        def observed_wire_check(*args, **kwargs):
            try:
                return original_wire_check(*args, **kwargs)
            except boundary.NativeBoundaryError as error:
                body = args[0]
                messages = body.get("messages", []) if isinstance(body, dict) else []
                last = messages[-1] if messages and isinstance(messages[-1], dict) else {}
                try:
                    parsed = json.loads(last.get("content", ""))
                    keys = sorted(parsed) if isinstance(parsed, dict) else []
                except (TypeError, ValueError):
                    keys = []
                errors.append("wire:" + error.code + ":roles=" + str([m.get("role") for m in messages if isinstance(m, dict)]) + ":tool_keys=" + str(keys) + ":body_keys=" + str(sorted(body) if isinstance(body, dict) else []) + ":reasoning=" + str(body.get("reasoning_effort") if isinstance(body, dict) else None))
                raise

        with (
            patch.object(skill_tool, "_skill_search_dirs", return_value=([root], [root], root)),
            patch.object(the_agent, "_try_refresh_env_client_credentials", return_value=None),
            patch.object(the_agent, "_persist_session"),
            patch.object(the_agent, "_save_trajectory"),
            patch.object(the_agent, "_cleanup_task_resources"),
            patch.object(the_agent, "_flush_messages_to_session_db", return_value=True),
            patch.object(registry, "get_entry", return_value=entry),
            patch("agent.turn_context.uuid.uuid4", return_value=uuid.UUID("12345678-1234-1234-1234-123456789abc")),
            patch.object(boundary, "capture_final_request", side_effect=observed_capture),
            patch.object(boundary, "install_synthetic_http_client", side_effect=observed_install),
            patch.object(boundary, "_verify_wire_context", side_effect=observed_wire_check),
        ):
            if mode == "no_scope":
                result = the_agent.run_conversation("SYNTHETIC_USER", task_id="SYN-TASK")
                receipts = []
            else:
                with native_scope(plan) as state:
                    boundary.bind_synthetic_agent(the_agent, inner)
                    if mode == "no_collector":
                        del the_agent._medvision_synthetic_transport
                    try:
                        the_agent.client.chat
                    except boundary.NativeBoundaryError as error:
                        if not error.code.startswith("NATIVE_PRIMARY_CLIENT_DENIED"):
                            raise
                    else:
                        raise AssertionError("PRIMARY_CLIENT_BYPASS")
                    if mode == "changed_file":
                        (root / skill_id / ref_path).write_bytes(b"synthetic changed reference")
                    if mode == "expired":
                        object.__setattr__(policy, "expires_monotonic", time.monotonic() - 1)
                    result = the_agent.run_conversation("SYNTHETIC_USER", task_id="SYN-TASK")
                    receipts = state.wire_receipts or []
                    if mode == "thread_epoch" and result.get("completed"):
                        from concurrent.futures import ThreadPoolExecutor
                        from tools.thread_context import propagate_context_to_thread

                        good = {"name": skill_id, "file_path": ref_path}
                        with ThreadPoolExecutor(max_workers=1) as pool:
                            try:
                                pool.submit(registry.dispatch, "skill_view", good).result(timeout=5)
                            except boundary.NativeBoundaryError as error:
                                if error.code != "NATIVE_SCOPE_MISSING":
                                    raise
                            else:
                                raise AssertionError("BARE_THREAD_ALLOWED")
                            pool.submit(propagate_context_to_thread(registry.dispatch), "skill_view", good).result(timeout=5)
                        old = state.receipt
                        assert old is not None
                        state.receipt = replace(old, binding=replace(binding, context_epoch=2))
                        try:
                            registry.dispatch("skill_view", good)
                        except boundary.NativeBoundaryError as error:
                            if error.code != "NATIVE_RECEIPT_INVALID":
                                raise
                        else:
                            raise AssertionError("STALE_EPOCH_ALLOWED")
                        state.receipt = old
                        thread_checked = True
                    if mode == "cross_replay" and result.get("completed"):
                        kwargs = {
                            "api_key": "SYNTHETIC_NONSECRET", "base_url": "https://offline.invalid/v1",
                            "max_retries": 0,
                        }
                        boundary.install_synthetic_http_client(the_agent, kwargs)
                        late_client = kwargs["http_client"]
                        try:
                            late_client.post("https://offline.invalid/v1/chat/completions", json={})
                        except boundary.NativeBoundaryError as error:
                            if error.code != "NATIVE_WIRE_REPLAY_OR_EXTRA":
                                raise
                        else:
                            raise AssertionError("REPLAY_ALLOWED")
        the_agent.client.close()
        if temporary_root is not None:
            temporary_root.cleanup()
        if mode in {"allowed", "denied", "wrong_args", "thread_epoch", "cross_replay"}:
            if not result.get("completed") or len(calls) != 2 or len(receipts) != 2:
                failure = result.get("error")
                codes = re.findall(r"NATIVE_[A-Z_]+", str(failure) + " " + str(result.get("failure_reason")))
                raise AssertionError(f"FULL_TURN_FAILED completed={result.get('completed')} calls={len(calls)} receipts={len(receipts)} failed={result.get('failed')} errors={errors} error_type={type(failure).__name__} controlled_codes={codes} result_keys={list(result)}")
            if len(handler_calls) != (2 if mode == "thread_epoch" else 0 if mode in {"denied", "wrong_args", "bridge"} else 1):
                raise AssertionError("HANDLER_COUNT_INVALID")
            if any(thread == main_thread for thread in wire_threads):
                raise AssertionError("WORKER_NOT_USED")
        elif calls or receipts:
            if mode != "bridge" or len(calls) != 1 or len(receipts) != 1 or handler_calls or not any("NATIVE_WIRE_DENIED_TOOL_MISMATCH" in item for item in errors):
                raise AssertionError(f"DENIED_MODE_REACHED_TRANSPORT calls={len(calls)} receipts={len(receipts)} errors={errors}")
        if mode == "thread_epoch":
            good = {"name": skill_id, "file_path": ref_path}
            try:
                registry.dispatch("skill_view", good)
            except boundary.NativeBoundaryError as error:
                if error.code != "NATIVE_SCOPE_MISSING":
                    raise
            else:
                raise AssertionError("SCOPE_LEAK_AFTER_TURN")
        if mode == "cross_replay":
            assert late_client is not None
            other_plan = replace(plan, binding=replace(binding, context_epoch=2))
            with native_scope(other_plan):
                try:
                    late_client.post("https://offline.invalid/v1/chat/completions", json={})
                except boundary.NativeBoundaryError as error:
                    if error.code != "NATIVE_CROSS_TURN_TRANSPORT":
                        raise
                else:
                    raise AssertionError("CROSS_TURN_ALLOWED")
            late_client.close()
            cross_replay_checked = True
        print(json.dumps({
            "mode": mode, "transport_calls": len(calls), "wire_receipts": len(receipts),
            "handler_calls": len(handler_calls), "completed": result.get("completed"),
            "thread_epoch_checked": thread_checked,
            "cross_replay_checked": cross_replay_checked,
            "failure_codes": sorted(set(re.findall(r"NATIVE_[A-Z_]+", str(result.get("error")) + " " + str(result.get("failure_reason")) + " " + " ".join(errors)))),
            "wire_provenance": receipts[0].provenance if receipts else None,
            "wire_digests": [item.raw_wire_sha256 for item in receipts],
            "semantic_digests": [item.semantic_sha256 for item in receipts],
            "binding_match": all(item.binding == binding and item.model_turn_id == expected_turn for item in receipts),
        }, sort_keys=True))


if __name__ == "__main__":
    main()
