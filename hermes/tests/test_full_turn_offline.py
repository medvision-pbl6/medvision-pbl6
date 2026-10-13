"""Distinct P4 cases against a disposable copy of the exact pinned Agent."""

from __future__ import annotations

import json
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

from hermes.app.llm.observation import FrozenFile, ObservationError, read_exact_frozen_file, sha256
from hermes.native_overlay.apply import apply


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / ".runtime/hermes-agent-upstream"
FROZEN = ROOT / ".hermes/skills"
PROBE = ROOT / "hermes/tests/full_turn_probe.py"


class FullTurnOfflineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="medvision-p4-")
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
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        return json.loads(result.stdout.strip().splitlines()[-1])

    def test_P01_actual_agent_assembly_and_sdk_transport(self):
        finding = self.probe("text")
        self.assertEqual(finding["transport_calls"], 1)
        self.assertTrue(finding["model_visible_equal"])
        self.assertEqual(finding["transport_receipt"], "NATIVE_FINAL_TRANSPORT_OBSERVED_OFFLINE")
        self.assertTrue(finding["turn_completed"])
        self.assertEqual(len(finding["wire_sha256"]), 64)

    def test_P01_missing_reference_block_fails_before_transport(self):
        finding = self.probe("missingblock")
        self.assertEqual(finding["transport_calls"], 0)

    def test_P01_wrong_frozen_digest_fails_before_agent(self):
        finding = self.probe("badfile")
        self.assertEqual(finding["transport_calls"], 0)

    def test_P01_missing_native_scope_fails_before_transport(self):
        finding = self.probe("noscope")
        self.assertEqual(finding["transport_calls"], 0)

    def test_P01_reordered_skill_reference_fails_before_transport(self):
        finding = self.probe("reorder")
        self.assertEqual(finding["transport_calls"], 0)

    def test_P01_duplicate_required_block_fails_before_transport(self):
        finding = self.probe("duplicate")
        self.assertEqual(finding["transport_calls"], 0)

    def test_P01_binary_replacement_and_truncation_are_rejected(self):
        with tempfile.TemporaryDirectory(prefix="medvision-p4-frozen-") as directory:
            root = Path(directory)
            skill = root / "medvision-synthetic"
            skill.mkdir()
            target = skill / "SKILL.md"
            target.write_bytes(b"\xff\xfe")
            expected = FrozenFile("medvision-synthetic", "medvision-synthetic/SKILL.md", sha256(target.read_bytes()))
            with self.assertRaisesRegex(ObservationError, "FROZEN_UTF8_INVALID"):
                read_exact_frozen_file(root, expected)
            target.write_bytes(b"complete synthetic bytes")
            expected = FrozenFile("medvision-synthetic", "medvision-synthetic/SKILL.md", sha256(target.read_bytes()))
            target.write_bytes(b"complete synthetic")
            with self.assertRaisesRegex(ObservationError, "FROZEN_DIGEST_MISMATCH"):
                read_exact_frozen_file(root, expected)

    def test_P06_actual_tool_loop_denies_wrong_reference_in_worker(self):
        finding = self.probe("denied")
        self.assertTrue(finding["worker_denied"])
        self.assertEqual(finding["handler_calls"], 0)
        self.assertEqual(finding["transport_calls"], 2)
        self.assertTrue(finding["turn_completed"])

    def test_P06_actual_tool_loop_allows_exact_reference_once(self):
        finding = self.probe("allowed")
        self.assertEqual(finding["handler_calls"], 1)
        self.assertEqual(finding["transport_calls"], 2)
        self.assertTrue(finding["turn_completed"])

    def test_P06_context_propagation_lost_scope_and_epoch(self):
        finding = self.probe("threadscope")
        self.assertTrue(finding["thread_scope_checked"])
        self.assertEqual(finding["handler_calls"], 1)


if __name__ == "__main__":
    unittest.main()
