"""P5 full Agent acceptance without learning expected payload from a first run."""

from __future__ import annotations

import json
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

from hermes.app.native_boundary import NativeBoundaryError, _strict_json
from hermes.native_overlay.apply import apply


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / ".runtime/hermes-agent-upstream"
FROZEN = ROOT / ".hermes/skills"
PROBE = ROOT / "hermes/tests/p5_turn_probe.py"


class P5NativeWireTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="medvision-p5-")
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.temp = Path(cls.tmp.name)
        cls.target = cls.temp / "pinned-copy"
        cls.target.mkdir()
        proc = subprocess.Popen(
            ["git", "-C", str(SOURCE), "archive", "HEAD"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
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
            "PATH": "/usr/bin:/bin",
            "HOME": str(self.temp / "home"),
            "HERMES_HOME": str(self.temp / "home"),
            "PYTHONPATH": f"{self.target}:{ROOT}",
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        result = subprocess.run(
            [sys.executable, str(PROBE), str(self.target), str(FROZEN), mode],
            cwd=self.temp, env=env, capture_output=True, text=True, timeout=45,
        )
        self.assertEqual(result.returncode, 0, result.stderr[-1800:])
        return json.loads(result.stdout.strip().splitlines()[-1])

    def test_P5_allowed_reference_full_agent_wire(self):
        finding = self.probe("allowed")
        self.assertEqual((finding["transport_calls"], finding["wire_receipts"], finding["handler_calls"]), (2, 2, 1))
        self.assertEqual(finding["wire_provenance"], "NATIVE_WIRE_OBSERVED_P5_OFFLINE")
        self.assertTrue(finding["binding_match"])
        self.assertTrue(all(len(value) == 64 for value in finding["wire_digests"] + finding["semantic_digests"]))
        self.assertTrue(all(a != b for a, b in zip(finding["wire_digests"], finding["semantic_digests"])))

    def test_P5_denied_reference_full_agent_wire(self):
        finding = self.probe("denied")
        self.assertEqual((finding["transport_calls"], finding["wire_receipts"], finding["handler_calls"]), (2, 2, 0))

    def test_P5_unapproved_tool_arguments_denied_in_agent_worker(self):
        finding = self.probe("wrong_args")
        self.assertEqual((finding["transport_calls"], finding["handler_calls"]), (2, 0))

    def test_P5_unadvertised_tool_search_fails_closed_before_followup_wire(self):
        finding = self.probe("bridge")
        self.assertEqual((finding["transport_calls"], finding["handler_calls"], finding["wire_receipts"]), (1, 0, 1))
        self.assertFalse(finding["completed"])

    def test_P5_worker_scope_propagation_stale_epoch_and_cleanup(self):
        finding = self.probe("thread_epoch")
        self.assertTrue(finding["thread_epoch_checked"])
        self.assertEqual(finding["handler_calls"], 2)

    def test_P5_replay_and_cross_turn_transport_denied(self):
        finding = self.probe("cross_replay")
        self.assertTrue(finding["cross_replay_checked"])
        self.assertEqual(finding["transport_calls"], 2)

    def test_P5_wrong_model_rejected_before_transport(self):
        self.assertEqual(self.probe("wrong_model")["transport_calls"], 0)

    def test_P5_wrong_context_rejected_before_transport(self):
        self.assertEqual(self.probe("wrong_context")["transport_calls"], 0)

    def test_P5_wrong_tools_rejected_before_transport(self):
        self.assertEqual(self.probe("wrong_tools")["transport_calls"], 0)

    def test_P5_missing_scope_rejected_before_transport(self):
        self.assertEqual(self.probe("no_scope")["transport_calls"], 0)

    def test_P5_missing_collector_rejected_before_transport(self):
        self.assertEqual(self.probe("no_collector")["transport_calls"], 0)

    def test_P5_changed_frozen_reference_rejected_before_transport(self):
        self.assertEqual(self.probe("changed_file")["transport_calls"], 0)

    def test_P5_reference_change_after_native_capture_rejected_at_wire(self):
        finding = self.probe("race_file")
        self.assertEqual(finding["transport_calls"], 0)
        self.assertIn("NATIVE_FROZEN_BYTES_CHANGED", finding["failure_codes"])

    def test_P5_expired_scope_rejected_before_transport(self):
        self.assertEqual(self.probe("expired")["transport_calls"], 0)


class P5StrictWireTests(unittest.TestCase):
    def test_P5_duplicate_key_and_nonfinite_wire_rejected(self):
        for raw in (b'{"model":"one","model":"two"}', b'{"value":NaN}'):
            with self.subTest(raw=raw), self.assertRaises(NativeBoundaryError):
                _strict_json(raw)


if __name__ == "__main__":
    unittest.main()
