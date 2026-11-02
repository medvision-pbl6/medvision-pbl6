"""Full pinned Agent turn through a guarded, in-memory Responses SDK stream."""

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
from hermes.app.native_boundary import NativePlan, NativeResponsesPolicy, native_scope


def main() -> None:
    pinned = Path(sys.argv[1]).resolve(strict=True)
    frozen = Path(sys.argv[2]).resolve(strict=True)
    mode = sys.argv[3]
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

        if not Path(api_call.__file__).resolve().is_relative_to(pinned):
            raise AssertionError("WRONG_PINNED_SOURCE")
        skill_id = "medvision-evidence-fusion"
        reference = "references/NO_FINDING_POLICY.md"
        temporary_root = tempfile.TemporaryDirectory(prefix="medvision-p6-frozen-") if mode == "changed_file" else None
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
        if loaded != [skill_id] or missing or preload.count(skill_bytes.decode("utf-8", "strict")) != 1:
            raise AssertionError("PRELOAD_NOT_EXACT")
        system = "SYNTHETIC_TEST_ONLY\n" + preload + "\n" + ref_bytes.decode("utf-8", "strict") + "\nEND_SYNTHETIC_REFERENCE"
        user = "SYNTHETIC_USER_ONLY: return the two-field JSON exercise."
        binding = StageBinding("SYN-RUN", "SYN-ATTEMPT", "SYN-STAGE", "a" * 64, "b" * 64, 1)
        turn = "SYN-SESSION:SYN-TASK:12345678"
        policy = NativeResponsesPolicy(system, user, time.monotonic() + 30)
        plan = NativePlan(
            binding, "p6-offline-v1", turn, turn + ":api:1", None,
            (skill_bytes.decode("utf-8", "strict"), ref_bytes.decode("utf-8", "strict")),
            frozen,
            FrozenFile(skill_id, f"{skill_id}/SKILL.md", sha256(skill_bytes)),
            FrozenFile(skill_id, f"{skill_id}/{reference}", sha256(ref_bytes)),
            responses_policy=policy,
        )
        grant = AccessGrant(
            bearer="DUMMY_SYNTHETIC_TOKEN_NEVER_VALID",
            scopes=frozenset({"chatgpt.tokens.use.direct", "resource.invoke"}),
            approved_model="gpt-6.1-sol", approved_base_url="https://api.openai.com/v1",
            personal_synthetic_consent=True, strict_format_capability=True,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
        )
        calls: list[tuple[str, str]] = []
        sdk_calls: list[str] = []
        worker_threads: list[int] = []
        main_thread = threading.get_ident()

        def fake_http(request: httpx.Request) -> httpx.Response:
            calls.append((request.method, request.url.path))
            worker_threads.append(threading.get_ident())
            output = '{"status":"ok","message":"hello"}'
            response = {
                "id": "resp_synthetic", "object": "response", "model": "gpt-6.1-sol",
                "status": "completed", "text": {"format": SYNTHETIC_FORMAT},
                "output": [{"type": "message", "role": "assistant", "content": [
                    {"type": "output_text", "text": output},
                ]}],
            }
            if mode == "failed":
                response["status"] = "failed"
                kind = "response.failed"
            elif mode == "incomplete":
                response["status"] = "incomplete"
                kind = "response.incomplete"
            else:
                kind = "response.completed"
            if mode == "wrong_completed_model":
                response["model"] = "wrong-model"
            if mode == "wrong_completed_id":
                response["id"] = "resp_wrong"
            if mode == "bad_json":
                response["output"][0]["content"][0]["text"] = '{"status":"ok","message":"x","extra":1}'
            if mode == "oversize":
                response["output"][0]["content"][0]["text"] = '{"status":"ok","message":"' + "x" * 17000 + '"}'
            event = "event: " + kind + "\ndata: " + json.dumps({"type": kind, "response": response}) + "\n\n"
            created = 'event: response.created\ndata: {"type":"response.created","response":{"id":"resp_synthetic","status":"in_progress","model":"gpt-6.1-sol","output":[]}}\n\n'
            event = created + event
            if mode == "missing_terminal":
                event = created
            if mode == "duplicate_terminal":
                event += event[len(created):]
            if mode == "early_terminal":
                event = event[len(created):]
            if mode == "transport_error":
                raise httpx.ConnectError("SYNTHETIC_SECRET_SHOULD_NOT_LEAK")
            if mode == "malformed_sse":
                event = "event: response.completed\ndata: {invalid}\n\n"
            if mode == "refusal":
                event = created + 'event: response.refusal.delta\ndata: {"type":"response.refusal.delta","delta":"no"}\n\n'
            return httpx.Response(200, content=event)

        with (
            patch("model_tools.get_tool_definitions", return_value=([{"type": "function", "function": skill_tool.SKILL_VIEW_SCHEMA}] if mode == "tools" else [])),
            patch("model_tools.check_toolset_requirements", return_value={}),
            patch.object(process_bootstrap, "OpenAI"),
        ):
            agent = AIAgent(
                api_key="SYNTHETIC_NONSECRET", base_url="https://offline.invalid/v1",
                model="gpt-6.1-sol", provider="custom", api_mode="chat_completions",
                quiet_mode=True, skip_context_files=True, skip_memory=True,
                skip_background_review=True, enabled_toolsets=["skills"],
                max_iterations=1, session_id="SYN-SESSION",
            )
        agent._cached_system_prompt = system
        if mode == "wrong_context":
            agent._cached_system_prompt += "\nUNAPPROVED"
        if mode == "wrong_model":
            agent.model = "wrong-model"
        agent._use_prompt_caching = False
        agent.compression_enabled = False
        agent._disable_streaming = True
        agent._api_max_retries = 1  # one outer attempt; SDK max_retries remains zero
        agent._relay_pending_turn_id = "SYN-TURN"
        inner = httpx.MockTransport(fake_http)
        from hermes.app.llm.native_responses import bind_synthetic_responses_agent
        import hermes.app.native_boundary as boundary
        import hermes.app.llm.native_responses as bridge
        diagnostics = []
        original_capture = boundary.capture_final_request
        original_create = bridge.maybe_create_bridge_client
        original_sdk_create = Responses.create

        def observed_sdk_create(resource, *args, **kwargs):
            sdk_calls.append("responses.create")
            return original_sdk_create(resource, *args, **kwargs)

        def observed_capture(payload, **kwargs):
            try:
                return original_capture(payload, **kwargs)
            except boundary.NativeBoundaryError as error:
                messages = payload.get("messages", []) if isinstance(payload, dict) else []
                diagnostics.append("capture:" + error.code + ":keys=" + str(sorted(payload) if isinstance(payload, dict) else type(payload).__name__)
                    + ":roles=" + str([item.get("role") for item in messages if isinstance(item, dict)])
                    + ":content_lengths=" + str([len(str(item.get("content"))) for item in messages if isinstance(item, dict)])
                    + ":expected_lengths=" + str([len(system), len(user)])
                    + ":system_rstrip_match=" + str(bool(messages and str(messages[0].get("content")).rstrip() == system.rstrip())))
                raise

        def observed_create(agent_obj, api_kwargs):
            try:
                return original_create(agent_obj, api_kwargs)
            except boundary.NativeBoundaryError as error:
                diagnostics.append("client:" + error.code + ":keys=" + str(sorted(api_kwargs) if isinstance(api_kwargs, dict) else type(api_kwargs).__name__)
                    + ":reasoning=" + str(api_kwargs.get("reasoning_effort") if isinstance(api_kwargs, dict) else None)
                    + ":timeout=" + str(api_kwargs.get("timeout") if isinstance(api_kwargs, dict) else None))
                raise
        with (
            patch("model_tools.get_tool_definitions", return_value=([{"type": "function", "function": skill_tool.SKILL_VIEW_SCHEMA}] if mode == "tools" else [])),
            patch("model_tools.check_toolset_requirements", return_value={}),
            patch.object(agent, "_try_refresh_env_client_credentials", return_value=None),
            patch.object(agent, "_resolved_api_call_timeout", return_value=30.0),
            patch.object(agent, "_persist_session"),
            patch.object(agent, "_save_trajectory"),
            patch.object(agent, "_cleanup_task_resources"),
            patch.object(agent, "_flush_messages_to_session_db", return_value=True),
            patch("agent.turn_context.uuid.uuid4", return_value=uuid.UUID("12345678-1234-1234-1234-123456789abc")),
            patch.object(boundary, "capture_final_request", side_effect=observed_capture),
            patch.object(bridge, "maybe_create_bridge_client", side_effect=observed_create),
            patch.object(Responses, "create", observed_sdk_create),
        ):
            with native_scope(plan) as state:
                bind_synthetic_responses_agent(agent, inner, grant)
                if mode == "missing_grant":
                    del agent._medvision_responses_grant
                if mode == "missing_collector":
                    del agent._medvision_responses_transport
                if mode == "changed_file":
                    (frozen / skill_id / reference).write_bytes(b"synthetic changed reference")
                result = agent.run_conversation(user, task_id="SYN-TASK")
                receipts = list(state.responses_receipts or [])
                diagnostics.append("captured:" + str(state.captured_requests))
        agent.client.close()
        if temporary_root is not None:
            temporary_root.cleanup()
        errors = str(result.get("error")) + " " + str(result.get("failure_reason"))
        print(json.dumps({
            "mode": mode, "completed": result.get("completed"),
            "calls": calls, "sdk_calls": len(sdk_calls), "receipt_count": len(receipts),
            "receipt_provenance": receipts[0].provenance if receipts else None,
            "raw_digest": receipts[0].raw_wire_sha256 if receipts else None,
            "semantic_digest": receipts[0].semantic_sha256 if receipts else None,
            "worker_thread": bool(worker_threads and worker_threads[0] != main_thread),
            "error": errors[:800], "result_keys": list(result),
            "final_response_valid": result.get("final_response") == '{"status":"ok","message":"hello"}',
            "diagnostics": diagnostics,
        }))


if __name__ == "__main__":
    main()
