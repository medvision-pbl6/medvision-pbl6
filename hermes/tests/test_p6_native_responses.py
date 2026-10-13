"""P6 full Agent and post-serialization Responses checks, offline only."""

from __future__ import annotations

import json
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import httpx

from hermes.app.llm.native_responses import (
    FAKE_BEARER, _GuardedResponsesTransport, _native_to_responses,
)
from hermes.app.llm.observation import FrozenFile, StageBinding, sha256
from hermes.app.native_boundary import (
    NativeBoundaryError, NativePlan, NativeReceipt, NativeResponsesPolicy,
    native_scope, payload_digest,
)
from hermes.native_overlay.apply import apply


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / ".runtime/hermes-agent-upstream"
FROZEN = ROOT / ".hermes/skills"
PROBE = ROOT / "hermes/tests/p6_turn_probe.py"


class P6NativeResponsesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="medvision-p6-")
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.temp = Path(cls.tmp.name)
        cls.target = cls.temp / "pinned-copy"
        cls.target.mkdir()
        proc = subprocess.Popen(["git", "-C", str(SOURCE), "archive", "HEAD"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert proc.stdout is not None
        with tarfile.open(fileobj=proc.stdout, mode="r|") as archive:
            archive.extractall(cls.target, filter="data")
        code = proc.wait(timeout=30)
        proc.stdout.close()
        if proc.stderr is not None:
            proc.stderr.close()
        if code:
            raise AssertionError("PINNED_ARCHIVE_FAILED")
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
            cwd=self.temp, env=env, capture_output=True, text=True, timeout=45,
        )
        self.assertEqual(result.returncode, 0, result.stderr[-1800:])
        return json.loads(result.stdout.strip().splitlines()[-1])

    def test_P6_full_agent_responses_completed(self):
        finding = self.probe("success")
        self.assertTrue(finding["completed"], finding)
        self.assertTrue(finding["final_response_valid"], finding)
        self.assertEqual(finding["calls"], [["POST", "/v1/responses"]])
        self.assertEqual(finding["sdk_calls"], 1)
        self.assertEqual(finding["receipt_count"], 1)
        self.assertEqual(finding["receipt_provenance"], "RESPONSES_WIRE_OBSERVED_P6_OFFLINE")
        self.assertTrue(finding["worker_thread"])
        self.assertEqual(len(finding["raw_digest"]), 64)
        self.assertNotEqual(finding["raw_digest"], finding["semantic_digest"])

    def test_P6_tool_bearing_native_turn_denied_before_http(self):
        finding = self.probe("tools")
        self.assertEqual(finding["calls"], [])
        self.assertEqual(finding["sdk_calls"], 0)
        self.assertFalse(finding["completed"])

    def test_P6_failed_incomplete_missing_duplicate_and_invalid_output(self):
        for mode in ("failed", "incomplete", "missing_terminal", "duplicate_terminal", "early_terminal", "wrong_completed_model", "wrong_completed_id", "bad_json", "oversize", "transport_error", "malformed_sse", "refusal"):
            with self.subTest(mode=mode):
                finding = self.probe(mode)
                self.assertFalse(finding["completed"], finding)
                self.assertEqual(len(finding["calls"]), 1, finding)
                self.assertEqual(finding["sdk_calls"], 1, finding)
                self.assertNotIn("SYNTHETIC_SECRET_SHOULD_NOT_LEAK", finding["error"])

    def test_P6_native_context_grant_and_collector_fail_before_http(self):
        for mode in ("wrong_model", "wrong_context", "missing_grant", "missing_collector", "changed_file"):
            with self.subTest(mode=mode):
                finding = self.probe(mode)
                self.assertFalse(finding["completed"], finding)
                self.assertEqual(finding["calls"], [], finding)
                self.assertEqual(finding["sdk_calls"], 0, finding)


def unit_plan():
    skill_id = "medvision-evidence-fusion"
    skill = (FROZEN / skill_id / "SKILL.md").read_bytes()
    reference = (FROZEN / skill_id / "references/NO_FINDING_POLICY.md").read_bytes()
    system = "SYNTHETIC\n" + skill.decode("utf-8", "strict") + reference.decode("utf-8", "strict") + "\nEND"
    binding = StageBinding("SYN-RUN", "SYN-ATTEMPT", "SYN-STAGE", "a" * 64, "b" * 64, 1)
    policy = NativeResponsesPolicy(system, "SYNTHETIC_USER", time.monotonic() + 30)
    plan = NativePlan(
        binding, "p6-offline-v1", "SYN-TURN", "SYN-REQUEST", None,
        (skill.decode("utf-8", "strict"), reference.decode("utf-8", "strict")),
        FROZEN,
        FrozenFile(skill_id, f"{skill_id}/SKILL.md", sha256(skill)),
        FrozenFile(skill_id, f"{skill_id}/references/NO_FINDING_POLICY.md", sha256(reference)),
        responses_policy=policy,
    )
    native = {"model": policy.model, "messages": [
        {"role": "system", "content": system}, {"role": "user", "content": policy.user_text},
    ], "reasoning_effort": "medium", "timeout": 30.0}
    return plan, native


class P6FailClosedUnitTests(unittest.TestCase):
    def test_P6_role_and_unsupported_fields_rejected(self):
        plan, native = unit_plan()
        expected = _native_to_responses(native, plan.responses_policy)
        self.assertEqual(expected["instructions"], plan.responses_policy.system_text)
        self.assertEqual(expected["input"], [{"role": "user", "content": "SYNTHETIC_USER"}])
        self.assertNotIn("system", str(expected["input"]))
        for changed in (
            {**native, "temperature": 0.2},
            {**native, "top_p": 1},
            {**native, "max_output_tokens": 100},
            {**native, "metadata": {}},
            {**native, "previous_response_id": "r"},
            {**native, "messages": [{"role": "user", "content": plan.responses_policy.system_text}, native["messages"][1]]},
            {**native, "model": "wrong-model"},
            {**native, "reasoning_effort": "high"},
        ):
            with self.subTest(changed=sorted(changed)), self.assertRaises(NativeBoundaryError):
                _native_to_responses(changed, plan.responses_policy)

    def test_P6_tool_search_mcp_and_local_function_rejected(self):
        plan, native = unit_plan()
        for extra in ({"tools": [{"type": "function", "name": "skill_view"}]}, {"tools": [{"type": "mcp"}]}, {"tool_search": {}}, {"mcp": {"server": "x"}}, {"hosted_mcp": {}}):
            with self.subTest(extra=extra), self.assertRaisesRegex(NativeBoundaryError, "TOOL_ROUND_TRIP_NOT_SUPPORTED"):
                _native_to_responses({**native, **extra}, plan.responses_policy)

    def test_P6_wrong_stage_epoch_turn_and_missing_collector_stop_at_wire(self):
        plan, native = unit_plan()
        expected = _native_to_responses(native, plan.responses_policy)
        calls = []
        inner = httpx.MockTransport(lambda request: calls.append(request) or httpx.Response(200))
        agent = SimpleNamespace(_medvision_last_pre_sdk=native)
        request = httpx.Request(
            "POST", "https://api.openai.com/v1/responses", json=expected,
            headers={"Authorization": "Bearer " + FAKE_BEARER},
        )
        with native_scope(plan) as state:
            state.captured_requests = 1
            good = NativeReceipt(plan.binding, plan.plan_version, plan.model_turn_id, plan.api_request_id,
                                 payload_digest(native), "NATIVE_PRE_SDK_P6_OFFLINE")
            guard = _GuardedResponsesTransport(agent, inner, state, expected)
            for receipt in (
                replace(good, binding=replace(plan.binding, stage_id="OTHER")),
                replace(good, binding=replace(plan.binding, context_epoch=2)),
                replace(good, model_turn_id="OTHER"),
                replace(good, api_request_id="OTHER"),
            ):
                state.receipt = receipt
                with self.subTest(receipt=receipt), self.assertRaises(NativeBoundaryError):
                    guard.handle_request(request)
            state.receipt = good
            state.responses_receipts = None
            with self.assertRaises(NativeBoundaryError):
                guard.handle_request(request)
            state.responses_receipts = []
            changed = dict(expected, instructions="UNAPPROVED")
            with self.assertRaises(NativeBoundaryError):
                guard.handle_request(httpx.Request("POST", request.url, json=changed,
                                                   headers={"Authorization": "Bearer " + FAKE_BEARER}))
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
