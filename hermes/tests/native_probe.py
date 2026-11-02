"""Subprocess-only P3 probe of overlay-patched pinned native functions."""

from __future__ import annotations

import json
import os
import socket
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from hermes.app.llm.observation import FrozenFile, StageBinding, sha256
from hermes.app.native_boundary import (
    NativeBoundaryError, NativePlan, NativeReceipt, native_scope, payload_digest,
)


def main() -> None:
    patched_root = Path(sys.argv[1]).resolve()
    import agent.turn_api_call as turn_api_call
    import agent.skill_commands as skill_commands
    import agent.relay_llm as relay_llm
    import hermes_cli.middleware as middleware
    import model_tools
    import tools.connectors.dispatch as connector_dispatch
    import tools.skills_tool as skills_tool
    from tools.registry import registry

    for module in (turn_api_call, model_tools, skills_tool, connector_dispatch):
        if not Path(module.__file__).resolve().is_relative_to(patched_root):
            raise AssertionError("WRONG_NATIVE_SOURCE")

    with patch.object(socket.socket, "connect", side_effect=AssertionError("NETWORK_FORBIDDEN")):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = root / "medvision-synthetic"
            refs = skill / "references"
            refs.mkdir(parents=True)
            skill_sentinel = "P3_SYNTHETIC_SKILL_FULL"
            ref_sentinel = "P3_SYNTHETIC_REFERENCE_FULL"
            (skill / "SKILL.md").write_text(
                "---\nname: medvision-synthetic\ndescription: offline fixture\n---\n" + skill_sentinel,
                encoding="utf-8",
            )
            ref_path = refs / "REF.md"
            ref_path.write_text(ref_sentinel, encoding="utf-8")
            with patch.object(skills_tool, "_skill_search_dirs", return_value=([root], [root], root)):
                loaded = skill_commands._load_skill_payload("medvision-synthetic", task_id="SYN-TASK")
                if loaded is None:
                    raise AssertionError("NATIVE_SKILL_LOAD_FAILED")
                ref = json.loads(skills_tool.skill_view("medvision-synthetic", "references/REF.md", task_id="SYN-TASK", preprocess=False))
                partial_prompt, names, missing = skill_commands.build_preloaded_skills_prompt(
                    ["medvision-synthetic", "medvision-missing"], task_id="SYN-TASK",
                )
                if not partial_prompt or not names or missing != ["medvision-missing"]:
                    raise AssertionError("NATIVE_PARTIAL_PRELOAD_NOT_OBSERVED")
            if not ref.get("success") or ref_sentinel not in str(ref.get("content")):
                raise AssertionError("NATIVE_REFERENCE_READ_FAILED")
            full_skill = str(loaded[0].get("raw_content") or loaded[0].get("content"))
            if skill_sentinel not in full_skill:
                raise AssertionError("NATIVE_SKILL_BYTES_MISSING")
            payload = {
                "model": "synthetic-offline",
                "messages": [
                    {"role": "system", "content": full_skill},
                    {"role": "tool", "content": str(ref["content"])},
                ],
                "tools": [],
            }
            binding = StageBinding("SYN-RUN", "SYN-ATTEMPT", "SYN-STAGE", "a" * 64, "b" * 64, 1)
            frozen = FrozenFile("medvision-synthetic", "medvision-synthetic/references/REF.md", sha256(ref_path.read_bytes()))
            frozen_skill = FrozenFile("medvision-synthetic", "medvision-synthetic/SKILL.md", sha256((skill / "SKILL.md").read_bytes()))
            plan = NativePlan(binding, "p3-synthetic-v1", "SYN-TURN", "SYN-API-1", payload_digest(payload), (skill_sentinel, ref_sentinel), root, frozen_skill, frozen)
            transport_calls = []
            def fake_transport(kwargs):
                transport_calls.append(payload_digest(kwargs))
                return "FAKE_RESPONSE"
            agent = SimpleNamespace(
                _disable_streaming=True, api_mode="chat_completions", provider="synthetic",
                base_url="inert://", thinking_callback=None, _model_request_active=None,
                _pending_redirect_lock=None, _has_pending_redirect=lambda: False,
                session_id="SYN-SESSION", platform="offline", model="synthetic-offline",
                _interruptible_api_call=fake_transport,
            )
            with patch.object(middleware, "run_llm_execution_middleware", side_effect=lambda request, fn, **kw: fn(request)), patch.object(relay_llm, "execute", side_effect=lambda request, fn, **kw: fn(request)):
                with native_scope(plan) as state:
                    truncated = {**payload, "messages": [payload["messages"][0]]}
                    try:
                        turn_api_call.perform_api_call(
                            agent, api_kwargs=truncated, _original_api_kwargs=truncated,
                            _llm_middleware_trace=[], _moa_prepared_request=None,
                            _retry=SimpleNamespace(), thinking_spinner=None, retry_count=0,
                            api_call_count=0, api_request_id="SYN-API-1", effective_task_id="SYN-TASK",
                            turn_id="SYN-TURN", interrupted=False,
                        )
                    except NativeBoundaryError:
                        pass
                    else:
                        raise AssertionError("TRUNCATED_CONTEXT_ACCEPTED")
                    if transport_calls or state.receipt is not None:
                        raise AssertionError("TRUNCATED_CONTEXT_REACHED_TRANSPORT")
                    verdict = turn_api_call.perform_api_call(
                        agent, api_kwargs=payload, _original_api_kwargs=payload,
                        _llm_middleware_trace=[], _moa_prepared_request=None,
                        _retry=SimpleNamespace(), thinking_spinner=None, retry_count=0,
                        api_call_count=0, api_request_id="SYN-API-1", effective_task_id="SYN-TASK",
                        turn_id="SYN-TURN", interrupted=False,
                    )
                    if verdict.response != "FAKE_RESPONSE" or state.receipt is None:
                        raise AssertionError("NATIVE_REQUEST_NOT_CAPTURED")
                    if transport_calls != [state.receipt.payload_sha256]:
                        raise AssertionError("TRANSPORT_BYTES_DRIFT")
                    handler_calls = []
                    def handler(args, **kwargs):
                        handler_calls.append(args)
                        return "allowed synthetic read"
                    entry = SimpleNamespace(handler=handler, is_async=False)
                    good = {"name": "medvision-synthetic", "file_path": "references/REF.md", "preprocess": False}
                    with patch.object(registry, "get_entry", return_value=entry):
                        for tool, args in (("skill_manage", good), ("terminal", good), ("skill_view", {**good, "preprocess": True})):
                            try:
                                registry.dispatch(tool, args)
                            except NativeBoundaryError:
                                pass
                            else:
                                raise AssertionError("DIRECT_DISPATCH_NOT_DENIED")
                            try:
                                model_tools.handle_function_call(tool, args, skip_pre_tool_call_hook=True, skip_tool_request_middleware=True)
                            except NativeBoundaryError:
                                pass
                            else:
                                raise AssertionError("HANDLE_CALL_NOT_DENIED")
                        ids = model_tools._CallIds(None, None, None, None, None)
                        try:
                            model_tools._execute_tool("connectors__fake__call", {}, {}, ids,
                                user_task=None, enabled_tools=None, skip_tool_execution_middleware=True)
                        except NativeBoundaryError:
                            pass
                        else:
                            raise AssertionError("CONNECTOR_BYPASS_NOT_DENIED")
                        try:
                            connector_dispatch.dispatch_connector_call("connectors__fake__call", {}, "SYN-CALL")
                        except NativeBoundaryError:
                            pass
                        else:
                            raise AssertionError("DIRECT_CONNECTOR_NOT_DENIED")
                        try:
                            connector_dispatch.dispatch_connector_batch([], ids, user_task=None,
                                enabled_tools=None, middleware_trace=[], enabled_toolsets=None, disabled_toolsets=None)
                        except NativeBoundaryError:
                            pass
                        else:
                            raise AssertionError("DIRECT_CONNECTOR_BATCH_NOT_DENIED")
                        if handler_calls:
                            raise AssertionError("DENIED_HANDLER_CALLED")
                        registry.dispatch("skill_view", good)
                        if len(handler_calls) != 1:
                            raise AssertionError("ALLOWED_HANDLER_COUNT")
                        from hermes_cli import plugins
                        with patch.object(plugins, "_dispatch_pre_tool_call_hooks", side_effect=RuntimeError("synthetic hook failure")):
                            model_tools.handle_function_call(
                                "skill_view", good, skip_tool_request_middleware=True,
                                skip_tool_execution_middleware=True,
                            )
                        if len(handler_calls) != 2:
                            raise AssertionError("FAIL_OPEN_HOOK_BYPASSED_HARD_GUARD")
                        original_receipt = state.receipt
                        state.receipt = NativeReceipt(
                            StageBinding("SYN-RUN", "SYN-ATTEMPT", "SYN-STAGE", "a" * 64, "b" * 64, 2),
                            "p3-synthetic-v1", "SYN-TURN", "SYN-API-1", plan.expected_payload_digest,
                        )
                        try:
                            registry.dispatch("skill_view", good)
                        except NativeBoundaryError:
                            pass
                        else:
                            raise AssertionError("FORGED_EPOCH_RECEIPT_ACCEPTED")
                        state.receipt = original_receipt
                        if len(handler_calls) != 2:
                            raise AssertionError("FORGED_RECEIPT_REACHED_HANDLER")
                        ref_path.write_bytes(b"\xff\x00")
                        try:
                            registry.dispatch("skill_view", good)
                        except NativeBoundaryError:
                            pass
                        else:
                            raise AssertionError("CHANGED_REFERENCE_ACCEPTED")
                        ref_path.write_text(ref_sentinel, encoding="utf-8")
                    try:
                        turn_api_call.perform_api_call(
                            agent, api_kwargs=payload, _original_api_kwargs=payload,
                            _llm_middleware_trace=[], _moa_prepared_request=None,
                            _retry=SimpleNamespace(), thinking_spinner=None, retry_count=0,
                            api_call_count=0, api_request_id="SYN-API-1", effective_task_id="SYN-TASK",
                            turn_id="SYN-TURN", interrupted=False,
                        )
                    except NativeBoundaryError:
                        pass
                    else:
                        raise AssertionError("DUPLICATE_NATIVE_RECEIPT")
                # A missing scope denies even direct native registry dispatch.
                try:
                    registry.dispatch("skill_view", good)
                except NativeBoundaryError:
                    pass
                else:
                    raise AssertionError("MISSING_SCOPE_ALLOWED")
            print(json.dumps({
                "native_source": True, "loader": True, "reference": True,
                "final_callback_and_fake_transport_equal": True,
                "direct_and_handle_denied": True, "allowed_handler_calls": len(handler_calls),
                "duplicate_and_missing_scope_denied": True,
                "partial_preload_observed": True,
                "truncation_and_ref_change_denied": True,
            }, sort_keys=True))


if __name__ == "__main__":
    main()
