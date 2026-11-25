"""Exercise the loopback handler without opening a listening socket."""

import json
import os
import socket
import subprocess
import threading
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from backend.app.integrations.canonical_v1 import CANONICAL_CLASSES
from hermes.app import web_demo
from hermes.app import local_runtime
from hermes.app.e2_demo_input import E2_CHECKPOINT


def fixture() -> dict:
    return {
        "kind": "SYNTHETIC_E2_DEMO", "marker": "SYNTHETIC_E2_DEMO_ONLY",
        "model_version": "v4-e2-beta099-best-epoch-11",
        "checkpoint_sha256": E2_CHECKPOINT,
        "findings": [
            {"class_id": index, "name": name, "score": 0.9 if index == 3 else 0.1,
             "threshold": 0.5, "decision": "POSITIVE" if index == 3 else "NEGATIVE"}
            for index, name in enumerate(CANONICAL_CLASSES)
        ],
    }


class WebDemoTests(unittest.TestCase):
    def test_parent_accepts_message_only_for_e2_demo_profile(self):
        value = {
            "mode": "live-synthetic", "code": "LIVE_SYNTHETIC_HERMES_TOOL_ROUND_TRIP_VERIFIED",
            "provenance": "LIVE_SYNTHETIC", "oauth_authorize_attempts": 0,
            "model_catalog_gets": 1, "live_posts": 2, "fake_responses_posts": 0,
            "native_skill_view_calls": 1, "wire_guard_receipts": 2,
            "completed_events": 2, "agent_completed": True,
            "classifier_code": "FUNCTION_CALL_ACCEPTED", "first_failing_check": "NONE",
            "output_item_kinds": ["function_call"], "output_telemetry": None,
            "second_output_telemetry": None, "run_id": "run-test",
            "epoch": 1, "ledger_revision": 1, "ledger_digest": "a" * 64,
            "demo_message": "Synthetic E2 only",
        }
        child = subprocess.CompletedProcess([], 0, json.dumps(value), "")
        ledger = SimpleNamespace(run_id="run-test", epoch=1)
        self.assertEqual(local_runtime._validated_live_child(child, ledger, 0, True), value)
        self.assertIsNone(local_runtime._validated_live_child(child, ledger, 0, False))

    def request(self, server, method, path, body=b"", token="a" * 64, key="12345678-1234-1234-1234-123456789abc"):
        left, right = socket.socketpair()
        try:
            header = (f"{method} {path} HTTP/1.1\r\nHost: 127.0.0.1:18762\r\n"
                      f"Authorization: Bearer {token}\r\nContent-Type: application/json\r\n"
                      f"Idempotency-Key: {key}\r\nContent-Length: {len(body)}\r\n"
                      "Connection: close\r\n\r\n").encode()
            right.sendall(header + body)
            web_demo.DemoHandler(left, ("local", 0), server)
            left.close()
            response = b""
            while chunk := right.recv(4096):
                response += chunk
            code = int(response.split(b"\r\n", 1)[0].split()[1])
            return code, json.loads(response.split(b"\r\n\r\n", 1)[1])
        finally:
            left.close()
            right.close()

    def test_channel_file_modes_and_no_secret_echo(self):
        with TemporaryDirectory() as name:
            path = Path(name) / "token"
            path.write_text("a" * 64 + "\n")
            os.chmod(path, 0o600)
            self.assertEqual(web_demo.read_channel_token(path), "a" * 64)
            os.chmod(path, 0o644)
            with self.assertRaises(ValueError):
                web_demo.read_channel_token(path)

    def test_handler_requires_channel_and_executes_each_key_once(self):
        server = SimpleNamespace(channel_token="a" * 64, run_lock=threading.Lock(), completed={})
        calls = []
        original = web_demo._run_live_parent

        def fake_run(value):
            calls.append(value)
            return 0, {"code": "LIVE_SYNTHETIC_HERMES_TOOL_ROUND_TRIP_VERIFIED",
                       "provenance": "LIVE_SYNTHETIC", "live_posts": 2,
                       "completed_events": 2, "native_skill_view_calls": 1,
                       "wire_guard_receipts": 2, "demo_message": "Synthetic E2 only"}

        web_demo._run_live_parent = fake_run
        try:
            raw = json.dumps(fixture()).encode()
            code, _ = self.request(server, "POST", "/v1/demo/e2", raw, token="wrong")
            self.assertEqual(code, 404)
            code, value = self.request(server, "POST", "/v1/demo/e2", raw)
            self.assertEqual(code, 200)
            self.assertEqual(value["status"], "VERIFIED")
            self.assertEqual(value["message"], "Synthetic E2 only")
            self.assertEqual(value["round_number"], 1)
            self.assertEqual(value["workup_proposal"]["clinical_use_allowed"], False)
            self.assertEqual(value["workup_proposal"]["profile"], "EDUCATIONAL_RULE_BASED_V1")
            code, repeat = self.request(server, "POST", "/v1/demo/e2", raw)
            self.assertEqual((code, repeat), (200, value))
            self.assertEqual(len(calls), 1)
            forged = fixture()
            forged["patient_name"] = "PRIVATE"
            code, _ = self.request(server, "POST", "/v1/demo/e2", json.dumps(forged).encode(),
                                   key="22345678-1234-1234-1234-123456789abc")
            self.assertEqual(code, 422)
            self.assertEqual(len(calls), 1)
        finally:
            web_demo._run_live_parent = original
