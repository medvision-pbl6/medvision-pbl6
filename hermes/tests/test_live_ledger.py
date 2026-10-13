"""Crash and parent/child accounting checks with no browser or network."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from hermes.app import local_runtime as runtime
from hermes.app.llm.live_ledger import AttemptLedger, LedgerError, valid_telemetry


TURN = "SYN-SESSION:SYN-TASK:12345678"


class LiveLedgerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.ledger = AttemptLedger.create(Path(self.temp.name) / "private", turn_id=TURN, epoch=1)

    def post_one(self) -> None:
        self.ledger.append("POST_1_ARMED", 1)
        self.ledger.append("POST_1_ATTEMPTED", 1)

    def test_no_post_and_attempted_post_are_distinct(self) -> None:
        self.assertEqual(self.ledger.counts()["attempted"], 0)
        self.assertEqual(runtime._unknown_live(self.ledger, "PRE_EGRESS_TRANSPORT_ERROR")[1]
                         ["live_attempted_posts"], 0)
        self.post_one()
        self.assertEqual(self.ledger.counts()["attempted"], 1)
        code, value = runtime._unknown_live(self.ledger, "CHILD_TIMEOUT")
        self.assertEqual(code, 3)
        self.assertEqual(value["live_attempted_posts"], 1)
        self.assertEqual(value["completed_events"], 0)
        self.assertEqual(value["provider_received_or_billed"], "UNKNOWN")

    def test_forced_child_exit_preserves_attempt(self) -> None:
        script = (
            "import os,sys; from pathlib import Path; "
            "from hermes.app.llm.live_ledger import AttemptLedger; "
            "x=AttemptLedger.open_existing(Path(sys.argv[1]),run_id=sys.argv[2],nonce=sys.argv[3],"
            "turn_id=sys.argv[4],epoch=1,profile='LIVE_SYNTHETIC'); "
            "x.append('POST_1_ARMED',1); x.append('POST_1_ATTEMPTED',1); os._exit(9)"
        )
        child = subprocess.run([sys.executable, "-c", script, str(self.ledger.path),
                                self.ledger.run_id, self.ledger.nonce, TURN],
                               cwd=Path(__file__).resolve().parents[2], capture_output=True, check=False)
        self.assertEqual(child.returncode, 9)
        self.assertEqual(self.ledger.counts()["attempted"], 1)
        self.assertEqual(runtime._reconcile_live_child(child, self.ledger)[1]["code"],
                         "LIVE_RESULT_UNKNOWN")
        self.assertTrue(self.ledger.path.exists())

    def test_missing_fake_count_and_cross_run_summary_rejected(self) -> None:
        self.post_one()
        summary = {"mode": "live-synthetic", "code": "LIVE_AGENT_REJECTED",
                   "provenance": "LIVE_REJECTED", "run_id": self.ledger.run_id,
                   "epoch": 1, "ledger_revision": self.ledger.revision,
                   "ledger_digest": self.ledger.digest, "live_posts": 1,
                   "oauth_authorize_attempts": 1, "model_catalog_gets": 1,
                   "native_skill_view_calls": 0, "wire_guard_receipts": 1,
                   "completed_events": 0, "agent_completed": False,
                   "classifier_code": "UNOBSERVED", "first_failing_check": "NONE",
                   "output_item_kinds": [], "output_telemetry": None,
                   "second_output_telemetry": None}
        child = subprocess.CompletedProcess([], 4, json.dumps(summary), "")
        self.assertIsNone(runtime._validated_live_child(child, self.ledger))
        self.assertEqual(runtime._reconcile_live_child(child, self.ledger)[1]["live_attempted_posts"], 1)
        for bad in ({**summary, "fake_responses_posts": 0, "run_id": "wrong"},
                    {**summary, "fake_responses_posts": 0, "epoch": 2},
                    {**summary, "fake_responses_posts": 0, "live_posts": 2}):
            value = runtime._reconcile_live_child(
                subprocess.CompletedProcess([], 4, json.dumps(bad), ""), self.ledger)[1]
            self.assertEqual(value["code"], "LIVE_RESULT_UNKNOWN")

    def test_stale_nonce_epoch_and_invalid_order_rejected(self) -> None:
        with self.assertRaises(LedgerError):
            AttemptLedger.open_existing(self.ledger.path, run_id=self.ledger.run_id,
                                        nonce="wrong", turn_id=TURN, epoch=1,
                                        profile="LIVE_SYNTHETIC")
        with self.assertRaises(LedgerError):
            AttemptLedger.open_existing(self.ledger.path, run_id=self.ledger.run_id,
                                        nonce=self.ledger.nonce, turn_id=TURN, epoch=2,
                                        profile="LIVE_SYNTHETIC")
        with self.assertRaises(LedgerError):
            self.ledger.append("POST_2_ATTEMPTED", 2)
        self.assertEqual(self.ledger.counts()["attempted"], 0)

    def test_duplicate_reordered_and_corrupted_records_rejected(self) -> None:
        self.post_one()
        original = self.ledger.snapshot()
        for events in (
            [original["events"][0], original["events"][1], original["events"][1]],
            [original["events"][0], original["events"][2], original["events"][1]],
        ):
            body = {**original, "events": events, "revision": len(events) - 1}
            content = {key: value for key, value in body.items() if key != "digest"}
            body["digest"] = hashlib.sha256(json.dumps(content, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()
            self.ledger.path.write_text(json.dumps(body))
            with self.assertRaises(LedgerError):
                self.ledger.snapshot()
        self.ledger.path.write_bytes(b"{" + b"x" * 9000)
        with self.assertRaises(LedgerError):
            self.ledger.snapshot()
        self.assertEqual(runtime._unknown_live(self.ledger, "LEDGER_INVALID")[1]["live_attempted_posts"],
                         "UNKNOWN")

    def test_observed_no_tool_completion_never_enters_handler_or_second_post(self) -> None:
        self.post_one()
        self.ledger.append("POST_1_COMPLETED", 1)
        self.ledger.append("CLASSIFIER_REJECTED", 1, code="MODEL_CHOSE_MESSAGE_NO_TOOL")
        snapshot = self.ledger.snapshot()
        summary = {
            "mode": "live-synthetic", "code": "MODEL_CHOSE_MESSAGE_NO_TOOL",
            "provenance": "LIVE_REJECTED", "oauth_authorize_attempts": 1,
            "model_catalog_gets": 1, "live_posts": 1, "fake_responses_posts": 0,
            "native_skill_view_calls": 0, "wire_guard_receipts": 1,
            "completed_events": 1, "agent_completed": False,
            "classifier_code": "MODEL_CHOSE_MESSAGE_NO_TOOL", "first_failing_check": "NONE",
            "output_item_kinds": ["message"], "output_telemetry": None,
            "second_output_telemetry": None,
            "run_id": self.ledger.run_id, "epoch": 1,
            "ledger_revision": snapshot["revision"], "ledger_digest": snapshot["digest"],
        }
        code, value = runtime._reconcile_live_child(
            subprocess.CompletedProcess([], 4, json.dumps(summary), ""), self.ledger)
        self.assertEqual((code, value["live_posts"], value["native_skill_view_calls"]), (4, 1, 0))
        self.assertFalse(self.ledger.path.exists())

    def test_parent_reconciles_only_whitelisted_stream_telemetry(self) -> None:
        from hermes.app.llm.response_output import stream_output_telemetry
        message = {"type": "message", "content": [{"type": "output_text", "text": "PRIVATE_FIXTURE"}]}
        telemetry = stream_output_telemetry({"status": "completed", "output": [message]},
                                            [(0, message)], [(0, message)])
        telemetry["request_shape"] = {
            "namespaced_tool": True, "pinned_tool_count": 1, "tool_choice": "auto",
            "store_false": True, "stream_true": True, "input_array": True,
            "model_match": True,
        }
        self.post_one()
        with self.assertRaises(LedgerError):
            self.ledger.append("POST_1_COMPLETED", 1,
                               telemetry={**telemetry, "raw_output": "PRIVATE_FIXTURE"})
        self.ledger.append("POST_1_COMPLETED", 1, telemetry=telemetry)
        self.ledger.append("CLASSIFIER_REJECTED", 1, code="MODEL_CHOSE_MESSAGE_NO_TOOL")
        snapshot = self.ledger.snapshot()
        summary = {
            "mode": "live-synthetic", "code": "MODEL_CHOSE_MESSAGE_NO_TOOL",
            "provenance": "LIVE_REJECTED", "oauth_authorize_attempts": 1,
            "model_catalog_gets": 1, "live_posts": 1, "fake_responses_posts": 0,
            "native_skill_view_calls": 0, "wire_guard_receipts": 1,
            "completed_events": 1, "agent_completed": False,
            "classifier_code": "MODEL_CHOSE_MESSAGE_NO_TOOL", "first_failing_check": "NONE",
            "output_item_kinds": ["message"], "output_telemetry": telemetry,
            "second_output_telemetry": None,
            "run_id": self.ledger.run_id, "epoch": 1,
            "ledger_revision": snapshot["revision"], "ledger_digest": snapshot["digest"],
        }
        bad = {**summary, "output_telemetry": {**telemetry, "done_count": 0}}
        code, value = runtime._reconcile_live_child(
            subprocess.CompletedProcess([], 4, json.dumps(bad), ""), self.ledger)
        self.assertEqual((code, value["reason"]), (3, "CHILD_SUMMARY_INVALID"))
        code, value = runtime._reconcile_live_child(
            subprocess.CompletedProcess([], 4, json.dumps(summary), ""), self.ledger)
        self.assertEqual((code, value["code"]), (4, "MODEL_CHOSE_MESSAGE_NO_TOOL"))
        self.assertFalse(self.ledger.path.exists())
        self.assertNotIn("PRIVATE_FIXTURE", json.dumps(snapshot))

    def test_reconciled_stream_telemetry_requires_empty_terminal_and_complete_counts(self) -> None:
        from hermes.app.llm.response_output import stream_output_telemetry
        item = {"type": "function_call", "name": "skill_view"}
        value = stream_output_telemetry({"status": "completed", "output": []},
                                        [(0, item)], [(0, item)])
        value["structural_match"] = "TERMINAL_EMPTY_WITH_COMPLETE_STREAM_ITEMS"
        value["reconciliation"] = "SYNTHETIC_STREAM_RECONCILED"
        value["request_shape"] = {
            "namespaced_tool": True, "pinned_tool_count": 1, "tool_choice": "auto",
            "store_false": True, "stream_true": True, "input_array": True,
            "model_match": True,
        }
        self.assertTrue(valid_telemetry(value))
        for changed in ({"done_count": 0}, {"output_length": 1},
                        {"output_present": False}, {"terminal_types": ["function_call"]},
                        {"reconciliation": "NONE"},
                        {"request_shape": {**value["request_shape"], "namespaced_tool": False}},
                        {"raw_output": "private"}):
            with self.subTest(changed=changed):
                self.assertFalse(valid_telemetry({**value, **changed}))

    def test_classified_bad_call_is_observed_failure(self) -> None:
        self.post_one()
        self.ledger.append("POST_1_COMPLETED", 1)
        self.ledger.append("CLASSIFIER_REJECTED", 1, code="FUNCTION_CALL_SHAPE_MISMATCH")
        snapshot = self.ledger.snapshot()
        summary = {
            "mode": "live-synthetic", "code": "FUNCTION_CALL_SHAPE_MISMATCH",
            "provenance": "LIVE_REJECTED", "oauth_authorize_attempts": 1,
            "model_catalog_gets": 1, "live_posts": 1, "fake_responses_posts": 0,
            "native_skill_view_calls": 0, "wire_guard_receipts": 1,
            "completed_events": 1, "agent_completed": False,
            "classifier_code": "FUNCTION_CALL_SHAPE_MISMATCH",
            "first_failing_check": "FUNCTION_CALL_SHAPE_MISMATCH",
            "output_item_kinds": ["function_call"], "output_telemetry": None,
            "second_output_telemetry": None,
            "run_id": self.ledger.run_id, "epoch": 1,
            "ledger_revision": snapshot["revision"], "ledger_digest": snapshot["digest"],
        }
        code, value = runtime._reconcile_live_child(
            subprocess.CompletedProcess([], 4, json.dumps(summary), ""), self.ledger)
        self.assertEqual((code, value["code"]), (4, "FUNCTION_CALL_SHAPE_MISMATCH"))
        self.assertFalse(self.ledger.path.exists())

    def test_typed_failed_terminal_is_observed_failure(self) -> None:
        self.post_one()
        self.ledger.append("POST_1_FAILED", 1)
        snapshot = self.ledger.snapshot()
        summary = {
            "mode": "live-synthetic", "code": "SIWC_RESPONSE_FAILED",
            "provenance": "LIVE_REJECTED", "oauth_authorize_attempts": 1,
            "model_catalog_gets": 1, "live_posts": 1, "fake_responses_posts": 0,
            "native_skill_view_calls": 0, "wire_guard_receipts": 1,
            "completed_events": 0, "agent_completed": False,
            "classifier_code": "UNOBSERVED", "first_failing_check": "NONE",
            "output_item_kinds": [], "output_telemetry": None,
            "second_output_telemetry": None,
            "run_id": self.ledger.run_id, "epoch": 1,
            "ledger_revision": snapshot["revision"], "ledger_digest": snapshot["digest"],
        }
        code, value = runtime._reconcile_live_child(
            subprocess.CompletedProcess([], 4, json.dumps(summary), ""), self.ledger)
        self.assertEqual((code, value["code"]), (4, "SIWC_RESPONSE_FAILED"))
        self.assertFalse(self.ledger.path.exists())

    def test_parent_timeout_reads_attempt_without_guessing_terminal(self) -> None:
        from hermes.app.llm.siwc_local_oauth import Registration

        real_create = AttemptLedger.create
        with tempfile.TemporaryDirectory() as folder:
            def create(**kwargs):
                return real_create(Path(folder) / "live", **kwargs)

            def child_timeout(*args, **kwargs):
                metadata = json.loads(kwargs["input"])["ledger"]
                child_ledger = AttemptLedger.open_existing(
                    Path(metadata["path"]), run_id=metadata["run_id"],
                    nonce=metadata["nonce"], turn_id=metadata["turn_id"],
                    epoch=metadata["epoch"], profile=metadata["profile"],
                )
                child_ledger.append("POST_1_ARMED", 1)
                child_ledger.append("POST_1_ATTEMPTED", 1)
                raise subprocess.TimeoutExpired(args[0], 80)

            grant = SimpleNamespace(
                bearer="DUMMY_ONLY", scopes=frozenset({"chatgpt.tokens.use.direct", "resource.invoke"}),
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=3),
            )
            with (patch.object(runtime, "_readiness"),
                  patch("hermes.app.llm.siwc_local_oauth.load_registration",
                        return_value=Registration("urn:uuid:synthetic", "oaiapp_synthetic")),
                  patch("hermes.app.llm.siwc_local_oauth.authorize_once", return_value=grant),
                  patch("hermes.app.llm.siwc_session.SessionStore") as session_store,
                  patch.object(runtime.sys.stdin, "isatty", return_value=True),
                  patch.object(runtime, "_prepare_copy", side_effect=lambda base: base / "pinned"),
                  patch.object(runtime, "_create_synthetic_fixture", side_effect=lambda base: base / "synthetic"),
                  patch.object(runtime.AttemptLedger, "create", side_effect=create),
                  patch("builtins.input", side_effect=["OPEN", "RUN"]),
                  patch.object(runtime.subprocess, "run", side_effect=child_timeout)):
                session_store.return_value.locked.return_value.__enter__.return_value = None
                session_store.return_value.read_locked.return_value = None
                session_store.return_value.read_optional.return_value = None
                code, value = runtime._run_live_parent()
            self.assertEqual(code, 3)
            self.assertEqual(value["code"], "LIVE_RESULT_UNKNOWN")
            self.assertEqual(value["live_attempted_posts"], 1)
            self.assertEqual(value["completed_events"], 0)
            self.assertEqual(value["provider_received_or_billed"], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
