"""Synthetic live-profile proof; every Responses POST stays in MockTransport."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from hermes.app import local_runtime as runtime
from hermes.app.llm.live_ledger import AttemptLedger
from hermes.app.llm.siwc_local_oauth import OAuthStop, load_registration
from hermes.app.e2_demo_input import E2DemoInput
from backend.app.integrations.canonical_v1 import CANONICAL_CLASSES


class LiveSyntheticRuntimeTests(unittest.TestCase):
    def test_clinical_service_and_worker_gates_remain_closed(self) -> None:
        root = Path(__file__).resolve().parents[2]
        service = (root / "backend/app/modules/hermes/routes.py").read_text()
        worker = (root / "backend/app/workers/tasks.py").read_text()
        self.assertIn('if not result.is_mock:', service)
        self.assertIn('"HERMES_CLINICAL_PROVIDER_NOT_APPROVED"', service)
        self.assertIn('if ai is not None and not ai.is_mock:', worker)
        self.assertIn('run.error_code = "HERMES_CLINICAL_PROVIDER_NOT_APPROVED"', worker)
        self.assertNotIn("app.llm.siwc", service + worker)

    @classmethod
    def setUpClass(cls) -> None:
        runtime._readiness()
        cls._temporary = tempfile.TemporaryDirectory(prefix=runtime.TMP_PREFIX,
                                                      dir=runtime._private_temp_root())
        cls.base = Path(cls._temporary.name)
        os.chmod(cls.base, 0o700)
        cls.pinned = runtime._prepare_copy(cls.base)
        cls.frozen = runtime._create_synthetic_fixture(cls.base)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._temporary.cleanup()

    def probe(self, scenario: str, *, e2_demo: bool = False,
              e2_round2: bool = False) -> tuple[int, dict[str, object]]:
        child_base = self.base / (("probe-e2-r2-" if e2_round2 else "probe-e2-" if e2_demo else "probe-") + scenario)
        child_base.mkdir(mode=0o700)
        ledger_root = child_base / "ledger"
        ledger = AttemptLedger.create(ledger_root, turn_id="SYN-SESSION:SYN-TASK:12345678",
                                      epoch=1, profile="MOCKED")
        payload = {
            "bearer": "DUMMY_LIVE_SYNTHETIC_ONLY",
            "scopes": ["chatgpt.tokens.use.direct", "resource.invoke"],
            "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=3)).isoformat(),
            "mock_test": True, "scenario": scenario,
            "ledger": {"path": str(ledger.path), "run_id": ledger.run_id,
                       "nonce": ledger.nonce, "turn_id": ledger.turn_id,
                       "epoch": ledger.epoch, "profile": ledger.profile},
        }
        if e2_demo:
            payload["e2_demo_input"] = {
                "kind": "SYNTHETIC_E2_DEMO", "marker": "SYNTHETIC_E2_DEMO_ONLY",
                "model_version": "v4-e2-beta099-best-epoch-11",
                "checkpoint_sha256": "cdbf31bec73904c334f39dd1bac3cd850cc1f3f43dc8a278b659109db12a804a",
                "findings": [
                    {"class_id": index, "name": name, "score": 0.9 if index == 3 else 0.1,
                     "threshold": 0.5, "decision": "POSITIVE" if index == 3 else "NEGATIVE"}
                    for index, name in enumerate(CANONICAL_CLASSES)
                ],
            }
            if e2_round2:
                first_digest = E2DemoInput.model_validate(payload["e2_demo_input"]).digest()
                payload["e2_demo_input"].update({
                    "round_number": 2, "prior_input_sha256": first_digest,
                    "workup_results": [{"code": "CBC", "result": "INCONCLUSIVE"}],
                })
            E2DemoInput.model_validate(payload["e2_demo_input"])
        process = subprocess.run(
            [sys.executable, "-m", "hermes.app.local_runtime", "_live_worker",
             str(self.pinned), str(runtime.FROZEN if e2_demo else self.frozen)], cwd=self.base,
            env=runtime._child_environment(child_base, self.pinned),
            input=json.dumps(payload), text=True, capture_output=True,
            timeout=80, check=False,
        )
        self.assertTrue(process.stdout.strip(), process.stderr[-300:])
        result = json.loads(process.stdout.strip().splitlines()[-1])
        self.assertEqual(result["provenance"], "OFFLINE_MOCK")
        self.assertEqual(result["live_posts"], 0)
        self.assertLessEqual(result["fake_responses_posts"], 2)
        self.assertNotIn("DUMMY_LIVE_SYNTHETIC_ONLY", process.stdout + process.stderr)
        snapshot = ledger.snapshot()
        self.assertEqual(result["ledger_digest"], snapshot["digest"])
        self.assertEqual(result["ledger_revision"], snapshot["revision"])
        self.assertEqual(ledger.counts()["attempted"], result["fake_responses_posts"])
        return process.returncode, result

    def test_e2_demo_uses_frozen_evidence_skill_and_actual_native_handler(self) -> None:
        code, result = self.probe("success", e2_demo=True)
        self.assertEqual(code, 0)
        self.assertEqual(result["code"], "LIVE_SYNTHETIC_WIRING_OFFLINE_PASS")
        self.assertEqual(result["demo_message"], "hello")
        self.assertEqual((result["fake_responses_posts"], result["completed_events"],
                          result["native_skill_view_calls"], result["wire_guard_receipts"]),
                         (2, 2, 1, 2))
        code, rejected = self.probe("wrong-tool", e2_demo=True)
        self.assertEqual(code, 4)
        self.assertEqual(rejected["native_skill_view_calls"], 0)
        self.assertEqual(rejected["fake_responses_posts"], 1)

    def test_e2_second_turn_replays_bound_synthetic_workup_through_native_agent(self) -> None:
        code, result = self.probe("success", e2_demo=True, e2_round2=True)
        self.assertEqual(code, 0)
        self.assertEqual((result["fake_responses_posts"], result["completed_events"],
                          result["native_skill_view_calls"], result["wire_guard_receipts"]),
                         (2, 2, 1, 2))

    def test_full_native_agent_live_profile_with_fake_transport(self) -> None:
        code, result = self.probe("success")
        self.assertEqual(code, 0)
        self.assertEqual(result["code"], "LIVE_SYNTHETIC_WIRING_OFFLINE_PASS")
        self.assertEqual((result["fake_responses_posts"], result["completed_events"],
                          result["native_skill_view_calls"], result["wire_guard_receipts"]),
                         (2, 2, 1, 2))
        telemetry = result["output_telemetry"]
        self.assertEqual((telemetry["added_types"], telemetry["done_types"],
                          telemetry["terminal_types"], telemetry["structural_match"]),
                         (["function_call"], ["function_call"], ["function_call"], "MATCH"))
        self.assertEqual(telemetry["request_shape"], {
            "namespaced_tool": True, "pinned_tool_count": 1, "tool_choice": "auto",
            "store_false": True, "stream_true": True, "input_array": True,
            "model_match": True,
        })
        self.assertEqual(result["second_output_telemetry"]["terminal_types"], ["message"])

    def test_reasoning_done_and_function_call_replay_through_native_agent(self) -> None:
        code, result = self.probe("reasoning-valid")
        self.assertEqual(code, 0)
        self.assertEqual((result["fake_responses_posts"], result["completed_events"],
                          result["native_skill_view_calls"], result["wire_guard_receipts"]),
                         (2, 2, 1, 2))
        telemetry = result["output_telemetry"]
        self.assertEqual((telemetry["added_types"], telemetry["done_types"],
                          telemetry["terminal_types"], telemetry["structural_match"]),
                         (["reasoning", "function_call"],
                          ["reasoning", "function_call"],
                          ["reasoning", "function_call"], "MATCH"))
        self.assertNotIn("SYNTHETIC_OPAQUE_NOT_PROVIDER", json.dumps(result))

    def test_no_tool_stops_before_native_dispatch(self) -> None:
        for scenario in ("message-no-tool", "message-terminal-empty"):
            with self.subTest(scenario=scenario):
                code, result = self.probe(scenario)
                self.assertEqual(code, 4)
                self.assertEqual(result["code"], "MODEL_CHOSE_MESSAGE_NO_TOOL")
                self.assertEqual((result["fake_responses_posts"], result["native_skill_view_calls"]), (1, 0))

    def test_empty_and_stream_terminal_mismatch_stop_before_dispatch(self) -> None:
        for scenario, expected, done in (
            ("empty-output", "COMPLETED_EMPTY_OUTPUT", 0),
            ("done-terminal-missing", "STREAM_TERMINAL_OUTPUT_MISMATCH", 1),
        ):
            with self.subTest(scenario=scenario):
                code, result = self.probe(scenario)
                self.assertEqual(code, 4)
                self.assertEqual(result["code"], expected)
                self.assertEqual((result["fake_responses_posts"], result["native_skill_view_calls"]),
                                 (1, 0))
                telemetry = result["output_telemetry"]
                self.assertEqual(telemetry["done_count"], done)
                self.assertEqual(telemetry["structural_match"],
                                 "MATCH" if done == 0 else "MISMATCH")
                self.assertEqual(result["first_failing_check"], expected)
                rendered = json.dumps(result)
                self.assertNotIn("call_SYN_1", rendered)
                self.assertNotIn("SYNTHETIC_REFERENCE=BLUE_WHALE", rendered)

    def test_terminal_empty_with_complete_tool_items_reconciles_only_synthetic(self) -> None:
        for scenario, kinds in (("done-terminal-empty", ["function_call"]),
                                ("reasoning-terminal-empty", ["reasoning", "function_call"])):
            with self.subTest(scenario=scenario):
                code, result = self.probe(scenario)
                self.assertEqual(code, 0)
                self.assertEqual(result["code"], "LIVE_SYNTHETIC_WIRING_OFFLINE_PASS")
                self.assertEqual((result["fake_responses_posts"], result["completed_events"],
                                  result["native_skill_view_calls"], result["wire_guard_receipts"]),
                                 (2, 2, 1, 2))
                telemetry = result["output_telemetry"]
                self.assertEqual(telemetry["done_types"], kinds)
                self.assertEqual(telemetry["terminal_types"], [])
                self.assertEqual(telemetry["output_length"], 0)
                self.assertEqual(telemetry["structural_match"],
                                 "TERMINAL_EMPTY_WITH_COMPLETE_STREAM_ITEMS")
                self.assertEqual(telemetry["reconciliation"], "SYNTHETIC_STREAM_RECONCILED")
                self.assertNotIn("SYNTHETIC_OPAQUE_NOT_PROVIDER", json.dumps(result))

    def test_final_message_terminal_empty_uses_complete_done_item_only(self) -> None:
        for scenario in ("second-terminal-empty", "second-terminal-empty-with-text-events"):
            with self.subTest(scenario=scenario):
                code, result = self.probe(scenario)
                self.assertEqual(code, 0)
                self.assertEqual(result["code"], "LIVE_SYNTHETIC_WIRING_OFFLINE_PASS")
                self.assertTrue(result["agent_completed"])
                self.assertEqual((result["fake_responses_posts"], result["completed_events"],
                                  result["native_skill_view_calls"], result["wire_guard_receipts"]),
                                 (2, 2, 1, 2))
                final_telemetry = result["second_output_telemetry"]
                self.assertEqual(final_telemetry["terminal_types"], [])
                self.assertEqual(final_telemetry["done_types"], ["message"])
                self.assertEqual(final_telemetry["structural_match"],
                                 "TERMINAL_EMPTY_WITH_COMPLETE_STREAM_ITEMS")
                self.assertEqual(final_telemetry["reconciliation"], "SYNTHETIC_STREAM_RECONCILED")

    def test_both_empty_terminals_reconcile_only_completed_stream_items(self) -> None:
        code, result = self.probe("both-terminal-empty")
        self.assertEqual(code, 0)
        self.assertEqual(result["code"], "LIVE_SYNTHETIC_WIRING_OFFLINE_PASS")
        self.assertTrue(result["agent_completed"])
        self.assertEqual((result["fake_responses_posts"], result["completed_events"],
                          result["native_skill_view_calls"], result["wire_guard_receipts"]),
                         (2, 2, 1, 2))
        self.assertEqual(result["output_telemetry"]["done_types"], ["function_call"])
        self.assertEqual(result["second_output_telemetry"]["done_types"], ["message"])
        for telemetry in (result["output_telemetry"], result["second_output_telemetry"]):
            self.assertEqual(telemetry["terminal_types"], [])
            self.assertEqual(telemetry["reconciliation"], "SYNTHETIC_STREAM_RECONCILED")

    def test_final_message_text_delta_conflict_rejected_after_tool_without_extra_post(self) -> None:
        code, result = self.probe("second-text-delta-conflict")
        self.assertEqual(code, 4)
        self.assertEqual((result["fake_responses_posts"], result["completed_events"],
                          result["native_skill_view_calls"], result["wire_guard_receipts"]),
                         (2, 2, 1, 2))
        self.assertFalse(result["agent_completed"])
        self.assertEqual(result["second_output_telemetry"]["structural_match"], "MISMATCH")

    def test_inconsistent_completed_stream_never_reaches_native_handler(self) -> None:
        scenarios = (
            "done-terminal-none", "done-terminal-wrong-type", "done-missing",
            "done-id-conflict", "done-index-conflict", "done-sequence-conflict",
            "done-args-conflict", "done-args-truncated", "done-duplicate-terminal",
            "done-terminal-nonempty-conflict", "reasoning-done-order-conflict",
        )
        for scenario in scenarios:
            with self.subTest(scenario=scenario):
                code, result = self.probe(scenario)
                self.assertEqual(code, 4)
                self.assertEqual(result["fake_responses_posts"], 1)
                self.assertEqual(result["native_skill_view_calls"], 0)
                self.assertNotEqual(result["code"], "LIVE_SYNTHETIC_WIRING_OFFLINE_PASS")
                rendered = json.dumps(result)
                self.assertNotIn("call_SYN_1", rendered)
                self.assertNotIn("SYNTHETIC_REFERENCE=BLUE_WHALE", rendered)

    def test_malformed_call_stops_before_second_post(self) -> None:
        code, result = self.probe("malformed-tool")
        self.assertEqual(code, 4)
        self.assertEqual(result["code"], "FUNCTION_CALL_SHAPE_MISMATCH")
        self.assertEqual((result["fake_responses_posts"], result["native_skill_view_calls"]), (1, 0))

    def test_transport_failure_has_one_attempt_and_no_retry(self) -> None:
        code, result = self.probe("transport-failure")
        self.assertEqual(code, 4)
        self.assertEqual(result["code"], "SIWC_TRANSPORT_FAILED")
        self.assertEqual((result["fake_responses_posts"], result["completed_events"],
                          result["native_skill_view_calls"]), (1, 0, 0))

    def test_failed_and_missing_terminals_do_not_continue(self) -> None:
        for scenario, expected in (("response-failed", "SIWC_RESPONSE_FAILED"),
                                   ("missing-terminal", "SIWC_TERMINAL_MISSING")):
            with self.subTest(scenario=scenario):
                code, result = self.probe(scenario)
                self.assertEqual(code, 4)
                self.assertEqual(result["code"], expected)
                self.assertEqual((result["fake_responses_posts"], result["completed_events"],
                                  result["native_skill_view_calls"]), (1, 0, 0))

    def test_registration_modes_and_symlink_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            parent = Path(folder) / "identity"
            parent.mkdir(mode=0o700)
            path = parent / "identity.json"
            path.write_text(json.dumps({"version": 1, "ext_agent_host_id": "urn:uuid:synthetic",
                                        "registration": {"client_id": "oaiapp_synthetic",
                                                         "state": "VERIFIED_THIS_SESSION"}}))
            os.chmod(path, 0o600)
            self.assertEqual(load_registration(path).client_id, "oaiapp_synthetic")
            os.chmod(path, 0o644)
            with self.assertRaises(OAuthStop):
                load_registration(path)
            os.chmod(path, 0o600)
            alias = parent / "alias.json"
            alias.symlink_to(path)
            with self.assertRaises(OSError):
                load_registration(alias)

    def test_sdk_serializes_required_tool_choice_offline(self) -> None:
        """Serialization proof only; SIWC route support is deliberately unclaimed."""
        import httpx
        from openai import OpenAI

        bodies = []

        def respond(request):
            bodies.append(json.loads(request.content))
            return httpx.Response(400, json={"error": {"message": "synthetic stop", "type": "invalid_request_error"}})

        http_client = httpx.Client(transport=httpx.MockTransport(respond), trust_env=False,
                                   follow_redirects=False)
        client = OpenAI(api_key="DUMMY_TEST_ONLY", base_url="https://api.openai.com/v1",
                        max_retries=0, http_client=http_client)
        try:
            with self.assertRaises(Exception):
                client.responses.create(model="gpt-6.1-sol", input=[{"role": "user", "content": "synthetic"}],
                                        store=False, stream=True, tool_choice="required",
                                        tools=[{"type": "namespace", "name": "medvision_synthetic",
                                                "tools": [{"type": "function", "name": "skill_view",
                                                           "parameters": {"type": "object", "properties": {},
                                                                          "additionalProperties": False}}]}])
        finally:
            client.close()
        self.assertEqual(len(bodies), 1)
        self.assertEqual(bodies[0]["tool_choice"], "required")

    def test_stream_byte_budget_rejects_oversize(self) -> None:
        import httpx
        from hermes.app.llm.native_responses import _BoundedResponseStream
        from hermes.app.native_boundary import NativeBoundaryError

        stream = _BoundedResponseStream(httpx.ByteStream(b"synthetic-oversize"), maximum=4)
        with self.assertRaises(NativeBoundaryError) as caught:
            list(stream)
        self.assertEqual(caught.exception.code, "SIWC_STREAM_BYTES_OVERRUN")

    def test_live_parent_accepts_controlled_child_summary(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "ledger"
            ledger = AttemptLedger.create(root, turn_id="SYN-SESSION:SYN-TASK:12345678", epoch=1)
            for kind, request in [
                ("POST_1_ARMED", 1), ("POST_1_ATTEMPTED", 1), ("POST_1_COMPLETED", 1),
                ("FUNCTION_CALL_ACCEPTED", 1), ("TOOL_DISPATCH_ENTERED", 1),
                ("TOOL_RESULT_ACCEPTED", 1), ("POST_2_ARMED", 2),
                ("POST_2_ATTEMPTED", 2), ("POST_2_COMPLETED", 2), ("TURN_COMPLETED", 2),
            ]:
                ledger.append(kind, request)
            snapshot = ledger.snapshot()
            self._assert_parent_summary(ledger, snapshot)

    def _assert_parent_summary(self, ledger, snapshot) -> None:
        summary = {
            "mode": "live-synthetic", "code": "LIVE_SYNTHETIC_HERMES_TOOL_ROUND_TRIP_VERIFIED",
            "provenance": "LIVE_SYNTHETIC", "oauth_authorize_attempts": 1,
            "model_catalog_gets": 1, "live_posts": 2, "fake_responses_posts": 0,
            "native_skill_view_calls": 1, "wire_guard_receipts": 2,
            "completed_events": 2, "agent_completed": True,
            "classifier_code": "FUNCTION_CALL_ACCEPTED", "first_failing_check": "NONE",
            "output_item_kinds": ["function_call"], "output_telemetry": None,
            "second_output_telemetry": None,
            "run_id": ledger.run_id, "epoch": ledger.epoch,
            "ledger_revision": snapshot["revision"], "ledger_digest": snapshot["digest"],
        }
        child = subprocess.CompletedProcess([], 0, json.dumps(summary), "")
        self.assertEqual(runtime._validated_live_child(child, ledger), summary)
        self.assertIsNone(runtime._validated_live_child(
            subprocess.CompletedProcess([], 0, json.dumps({**summary, "fake_responses_posts": 1}), ""), ledger))
        self.assertIsNone(runtime._validated_live_child(
            subprocess.CompletedProcess([], 0, json.dumps({**summary, "bearer": "forbidden"}), ""), ledger))
        code, accepted = runtime._reconcile_live_child(child, ledger)
        self.assertEqual(code, 0)
        self.assertEqual(accepted["live_posts"], 2)
        self.assertFalse(ledger.path.exists())


if __name__ == "__main__":
    unittest.main()
