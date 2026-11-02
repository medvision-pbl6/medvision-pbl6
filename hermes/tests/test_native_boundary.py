"""Pinned native-overlay verification in a disposable, no-network source copy."""

from __future__ import annotations

import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

from hermes.native_overlay.apply import apply


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / ".runtime/hermes-agent-upstream"
PROBE = ROOT / "hermes/tests/native_probe.py"


class NativeBoundaryTests(unittest.TestCase):
    def test_pinned_overlay_and_actual_native_paths(self):
        with tempfile.TemporaryDirectory(prefix="medvision-p3-") as directory:
            temp = Path(directory)
            target = temp / "pinned-copy"
            target.mkdir()
            proc = subprocess.Popen(
                ["git", "-C", str(SOURCE), "archive", "HEAD"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            assert proc.stdout is not None
            with tarfile.open(fileobj=proc.stdout, mode="r|") as archive:
                archive.extractall(target, filter="data")
            code = proc.wait(timeout=30)
            proc.stdout.close()
            if proc.stderr is not None:
                proc.stderr.close()
            if code:
                self.fail("PINNED_ARCHIVE_FAILED")
            modified = apply(SOURCE, target)
            self.assertEqual(set(modified), {"agent/client_lifecycle.py", "agent/turn_api_call.py", "model_tools.py", "tools/registry.py", "tools/connectors/dispatch.py"})
            with self.assertRaisesRegex(RuntimeError, "^PINNED_SOURCE_BYTES_MISMATCH$"):
                apply(SOURCE, target)
            home = temp / "home"
            home.mkdir()
            environment = {
                "PATH": "/usr/bin:/bin",
                "HOME": str(home),
                "HERMES_HOME": str(home),
                "PYTHONPATH": str(target) + ":" + str(ROOT),
                "PYTHONNOUSERSITE": "1",
                "PYTHONDONTWRITEBYTECODE": "1",
            }
            result = subprocess.run(
                [sys.executable, str(PROBE), str(target)],
                cwd=temp, env=environment, capture_output=True, text=True,
                timeout=40,
            )
            self.assertEqual(result.returncode, 0, result.stderr[-1500:])
            self.assertIn('"final_callback_and_fake_transport_equal": true', result.stdout)
            self.assertIn('"direct_and_handle_denied": true', result.stdout)
            self.assertIn('"allowed_handler_calls": 2', result.stdout)


if __name__ == "__main__":
    unittest.main()
