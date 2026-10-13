"""Public CLI checks for the pinned, offline Hermes runner."""

from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "scripts/hermes-local.sh"


class LocalRuntimeTests(unittest.TestCase):
    def command(self, *args: str, expected: int) -> dict[str, object]:
        process = subprocess.run([str(CLI), *args], cwd=ROOT, capture_output=True,
                                 text=True, timeout=60, check=False)
        self.assertEqual(process.returncode, expected, process.stderr[-500:])
        summary = json.loads(process.stdout.strip().splitlines()[-1])
        self.assertNotIn("SKILL.md", process.stdout)
        self.assertNotIn("DUMMY_SYNTHETIC_TOKEN", process.stdout)
        return summary

    def test_doctor_and_live_mode_remain_local(self) -> None:
        ready = self.command("doctor", expected=0)
        self.assertEqual(ready["code"], "READY_OFFLINE")
        self.assertEqual(ready["live_synthetic"], "PAUSED_UNOBSERVED_RESULT")
        disabled = self.command("run", "--mode", "live-synthetic", expected=3)
        self.assertEqual(disabled["code"], "LIVE_PAUSED_UNOBSERVED_RESULT")
        self.assertEqual(disabled["live_posts"], 0)

    def test_three_consecutive_native_turns(self) -> None:
        for _ in range(2):
            done = self.command("run", "--mode", "offline", expected=0)
            self.assertEqual(done["code"], "OFFLINE_NATIVE_ROUND_TRIP_COMPLETED")
            self.assertEqual((done["fake_responses_posts"], done["native_skill_view_calls"],
                              done["wire_guard_receipts"]), (2, 1, 2))
            self.assertTrue(done["agent_completed"])
            self.assertEqual(done["fake_completed_events"], 2)
            self.assertEqual(done["provenance"], "OFFLINE_MOCK")
        rejected = self.command("run", "--mode", "offline", "--scenario", "message-no-tool", expected=4)
        self.assertEqual(rejected["code"], "MODEL_CHOSE_MESSAGE_NO_TOOL")
        self.assertEqual((rejected["fake_responses_posts"], rejected["native_skill_view_calls"]), (1, 0))
        self.assertFalse(rejected["agent_completed"])

    def test_controlled_failures_stop_before_a_third_post(self) -> None:
        expected = {
            "wrong-tool": "FUNCTION_CALL_SHAPE_MISMATCH",
            "malformed-tool": "FUNCTION_CALL_SHAPE_MISMATCH",
            "reasoning-unreplayable": "REASONING_REPLAY_UNSUPPORTED",
            "missing-terminal": "SIWC_TERMINAL_MISSING",
            "response-failed": "RESPONSES_FAILED",
            "response-incomplete": "RESPONSES_INCOMPLETE",
            "wrong-call-id": "SIWC_OUTPUT_HISTORY_MISMATCH",
            "stale-turn": "NATIVE_SCOPE_PLAN_CHANGED",
            "transport-failure": "SIWC_TRANSPORT_FAILED",
            "timeout": "OFFLINE_DEADLINE_EXPIRED",
        }
        for scenario, code in expected.items():
            with self.subTest(scenario=scenario):
                output = self.command("run", "--mode", "offline", "--scenario", scenario, expected=4)
                self.assertEqual(output["code"], code)
                self.assertLessEqual(output["fake_responses_posts"], 1)
                self.assertLessEqual(output["native_skill_view_calls"], 1)
                self.assertEqual(output["guard_decision"], "REJECTED")


if __name__ == "__main__":
    unittest.main()
