"""Offline P7 native skill_view ↔ Responses round-trip regression."""

from __future__ import annotations

import json
import copy
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import httpx

from hermes.app.llm.native_responses import FAKE_BEARER, _GuardedResponsesTransport, _native_to_responses
from hermes.app.llm.observation import FrozenFile, StageBinding, sha256
from hermes.app.native_boundary import (NativeBoundaryError, NativePlan, NativeReceipt,
                                        NativeResponsesPolicy, NativeResponsesReceipt,
                                        native_scope, payload_digest, require_dispatch)
from hermes.native_overlay.apply import apply


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / ".runtime/hermes-agent-upstream"
FROZEN = ROOT / ".hermes/skills"
PROBE = ROOT / "hermes/tests/p7_turn_probe.py"


class P7NativeResponsesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="medvision-p7-")
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.temp = Path(cls.tmp.name)
        cls.target = cls.temp / "pinned-copy"
        cls.target.mkdir()
        proc = subprocess.Popen(["git", "-C", str(SOURCE), "archive", "HEAD"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert proc.stdout is not None
        with tarfile.open(fileobj=proc.stdout, mode="r|") as archive:
            archive.extractall(cls.target, filter="data")
        code = proc.wait(timeout=30)
        proc.stdout.close()
        if proc.stderr is not None: proc.stderr.close()
        if code: raise AssertionError("PINNED_ARCHIVE_FAILED")
        apply(SOURCE, cls.target)
        (cls.temp / "home").mkdir()

    def probe(self, mode: str) -> dict:
        env = {
            "PATH": "/usr/bin:/bin", "HOME": str(self.temp / "home"),
            "HERMES_HOME": str(self.temp / "home"),
            "PYTHONPATH": f"{self.target}:{ROOT}",
            "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1",
        }
        result = subprocess.run(
            [sys.executable, str(PROBE), str(self.target), str(FROZEN), mode],
            cwd=self.temp, env=env, capture_output=True, text=True, timeout=55,
        )
        self.assertEqual(result.returncode, 0, result.stderr[-1800:])
        return json.loads(result.stdout.strip().splitlines()[-1])

    def test_P7_full_native_skill_view_round_trip(self):
        finding = self.probe("success")
        self.assertTrue(finding["completed"], finding)
        self.assertTrue(finding["final_response_valid"], finding)
        self.assertEqual(finding["sdk_calls"], 2)
        self.assertEqual([x["input_count"] for x in finding["calls"]], [1, 3])
        self.assertEqual([x["input_types"] for x in finding["calls"]],
                         [["user"], ["user", "function_call", "function_call_output"]])
        self.assertTrue(all(x["method"] == "POST" and x["path"] == "/v1/responses"
                            and x["tool_count"] == 1 and not x["has_previous_response_id"]
                            for x in finding["calls"]))
        self.assertEqual(finding["handler_calls"], 1)
        self.assertEqual(finding["dispatches"], 1)
        self.assertEqual(finding["captured"], 2)
        self.assertEqual(finding["receipts"], 2)
        self.assertTrue(finding["binding_ok"] and finding["call_bound"] and finding["worker_thread"])

    def test_P7_bad_first_function_calls_fail_closed(self):
        for mode in (
            "bad_name", "bad_namespace", "tool_search", "bad_path", "extra_args",
            "duplicate_calls", "missing_call_id", "duplicate_id", "bad_arguments",
            "unknown_item", "reasoning_missing_opaque", "reasoning_bad_status", "reasoning_duplicate_id",
            "reasoning_unknown_field", "reasoning_after_call", "reasoning_call_id_collision",
        ):
            with self.subTest(mode=mode):
                finding = self.probe(mode)
                self.assertFalse(finding["completed"], finding)
                self.assertEqual(finding["handler_calls"], 0, finding)
                self.assertEqual(len(finding["calls"]), 1, finding)

    def test_P8_completed_reasoning_item_replayed_in_order(self):
        finding = self.probe("reasoning_item")
        self.assertTrue(finding["completed"], finding)
        self.assertEqual(finding["handler_calls"], 1)
        self.assertEqual([x["input_count"] for x in finding["calls"]], [1, 4])
        self.assertEqual(finding["calls"][1]["input_types"],
                         ["user", "reasoning", "function_call", "function_call_output"])
        self.assertFalse(any(x["has_previous_response_id"] for x in finding["calls"]))
        self.assertEqual(finding["receipts"], 2)

    def test_P8_message_without_tool_has_no_dispatch_or_continuation(self):
        finding = self.probe("message_no_tool")
        self.assertFalse(finding["completed"], finding)
        self.assertEqual(finding["first_output_metadata"]["code"], "MODEL_CHOSE_MESSAGE_NO_TOOL")
        self.assertEqual(finding["handler_calls"], 0)
        self.assertEqual(len(finding["calls"]), 1)

    def test_P8_optional_function_call_fields_in_native_round_trip(self):
        for mode in ("optional_id", "optional_namespace", "optional_status"):
            with self.subTest(mode=mode):
                finding = self.probe(mode)
                self.assertTrue(finding["completed"], finding)
                self.assertEqual(finding["first_output_metadata"]["code"], "FUNCTION_CALL_ACCEPTED")
                self.assertEqual(finding["handler_calls"], 1)
                self.assertEqual(len(finding["calls"]), 2)

    def test_P8_changed_reasoning_history_denied_before_second_wire(self):
        finding = self.probe("reasoning_changed_history")
        self.assertFalse(finding["completed"], finding)
        self.assertEqual(len(finding["calls"]), 1, finding)
        self.assertEqual(finding["handler_calls"], 1)

    def test_P7_bad_stream_and_final_output_fail_closed(self):
        for mode in ("failed", "incomplete", "refusal", "missing_terminal", "wrong_model",
                     "wrong_response_id", "second_bad_json", "wrong_second_id", "third_call"):
            with self.subTest(mode=mode):
                finding = self.probe(mode)
                self.assertFalse(finding["completed"], finding)
                self.assertLessEqual(len(finding["calls"]), 2, finding)
                self.assertLessEqual(finding["handler_calls"], 1, finding)

    def test_P7_native_identity_and_reference_mutation_fail_closed(self):
        for mode in ("changed_reference", "wrong_native_id", "fabricated_result",
                     "missing_history_call", "wrong_history_call_id", "stale_epoch"):
            with self.subTest(mode=mode):
                finding = self.probe(mode)
                self.assertFalse(finding["completed"], finding)
                self.assertEqual(len(finding["calls"]), 1, finding)
                self.assertLessEqual(finding["handler_calls"], 1, finding)

    def test_P7_third_responses_request_denied_after_completed_turn(self):
        finding = self.probe("third_request")
        self.assertTrue(finding["completed"], finding)
        self.assertTrue(finding["third_denied"], finding)
        self.assertEqual(len(finding["calls"]), 2, finding)

    def test_P7_lost_thread_scope_denies_dispatch(self):
        skill_id = "medvision-evidence-fusion"
        skill = (FROZEN / skill_id / "SKILL.md").read_bytes()
        reference = (FROZEN / skill_id / "references/NO_FINDING_POLICY.md").read_bytes()
        plan = NativePlan(
            StageBinding("SYN-RUN", "SYN-ATTEMPT", "SYN-STAGE", "a" * 64, "b" * 64, 1),
            "p7-offline-v1", "SYN-TURN", "SYN-REQUEST-1", None,
            (skill.decode("utf-8"),), FROZEN,
            FrozenFile(skill_id, f"{skill_id}/SKILL.md", sha256(skill)),
            FrozenFile(skill_id, f"{skill_id}/references/NO_FINDING_POLICY.md", sha256(reference)),
            "SYN-REQUEST-2", None, (skill.decode("utf-8"),),
            responses_policy=NativeResponsesPolicy("SYN\n" + skill.decode("utf-8"), "SYN-USER",
                                                  time.monotonic() + 15, tool_schema_digest="a" * 64),
        )
        with native_scope(plan), ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(require_dispatch, "skill_view", {
                "name": skill_id, "file_path": "references/NO_FINDING_POLICY.md"})
            with self.assertRaisesRegex(NativeBoundaryError, "NATIVE_SCOPE_MISSING"):
                future.result(timeout=5)

    def test_P7_second_serialized_wire_rejects_changed_call_and_output(self):
        skill_id = "medvision-evidence-fusion"
        skill = (FROZEN / skill_id / "SKILL.md").read_bytes()
        reference = (FROZEN / skill_id / "references/NO_FINDING_POLICY.md").read_bytes()
        native_tool = {"type": "function", "function": {
            "name": "skill_view", "description": "synthetic read",
            "parameters": {"type": "object", "properties": {"name": {"type": "string"},
                                                    "file_path": {"type": "string"}},
                           "required": ["name"]},
        }}
        system = "SYN\n" + skill.decode("utf-8")
        policy = NativeResponsesPolicy(system, "SYN-USER", time.monotonic() + 15,
                                       tool_schema_digest=payload_digest([native_tool]))
        binding = StageBinding("SYN-RUN", "SYN-ATTEMPT", "SYN-STAGE", "a" * 64, "b" * 64, 1)
        plan = NativePlan(
            binding, "p7-offline-v1", "SYN-TURN", "SYN-REQUEST-1", None,
            (skill.decode("utf-8"),), FROZEN,
            FrozenFile(skill_id, f"{skill_id}/SKILL.md", sha256(skill)),
            FrozenFile(skill_id, f"{skill_id}/references/NO_FINDING_POLICY.md", sha256(reference)),
            "SYN-REQUEST-2", None, (skill.decode("utf-8"),), responses_policy=policy,
        )
        arguments = json.dumps({"name": skill_id, "file_path": "references/NO_FINDING_POLICY.md"})
        call = {"id": "fc1", "call_id": "call1", "type": "function_call", "name": "skill_view",
                "namespace": "medvision_clinical", "arguments": arguments, "status": "completed"}
        result = json.dumps({"success": True, "content": reference.decode("utf-8")})
        native = {"model": policy.model, "messages": [
            {"role": "system", "content": system}, {"role": "user", "content": "SYN-USER"},
            {"role": "assistant", "content": "", "tool_calls": [{"id": "call1", "type": "function",
                "function": {"name": "skill_view", "arguments": arguments}}]},
            {"role": "tool", "tool_call_id": "call1", "content": result},
        ], "tools": [native_tool], "reasoning_effort": "medium", "timeout": 30.0}
        calls: list[httpx.Request] = []
        inner = httpx.MockTransport(lambda request: calls.append(request) or httpx.Response(200))
        agent = SimpleNamespace(_medvision_last_pre_sdk=native)
        with native_scope(plan) as state:
            state.accepted_call_item = call
            state.accepted_output_items = (call.copy(),)
            state.accepted_output_digest = payload_digest([call])
            state.accepted_response_id = "resp1"
            state.native_tool_call_id = "call1"
            state.native_tool_result = result
            state.tool_dispatches = 1
            state.captured_requests = 2
            state.receipt = NativeReceipt(binding, plan.plan_version, plan.model_turn_id,
                                          plan.followup_api_request_id, payload_digest(native),
                                          "NATIVE_PRE_SDK_P6_OFFLINE")
            state.responses_receipts = [NativeResponsesReceipt(
                binding, plan.model_turn_id, plan.api_request_id, "a" * 64,
                "b" * 64, "c" * 64, "RESPONSES_WIRE_OBSERVED_P7_OFFLINE")]
            expected = _native_to_responses(native, policy, state)
            guard = _GuardedResponsesTransport(agent, inner, state, expected)
            for key, value in (("call_id", "other"), ("output", "FABRICATED")):
                changed = copy.deepcopy(expected)
                changed["input"][2][key] = value
                with self.subTest(key=key), self.assertRaises(NativeBoundaryError):
                    guard.handle_request(httpx.Request(
                        "POST", "https://api.openai.com/v1/responses", json=changed,
                        headers={"Authorization": "Bearer " + FAKE_BEARER}))
            duplicate = copy.deepcopy(expected)
            duplicate["input"].append(copy.deepcopy(duplicate["input"][-1]))
            with self.assertRaises(NativeBoundaryError):
                guard.handle_request(httpx.Request(
                    "POST", "https://api.openai.com/v1/responses", json=duplicate,
                    headers={"Authorization": "Bearer " + FAKE_BEARER}))
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
