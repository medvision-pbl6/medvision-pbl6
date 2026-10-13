"""M2 synthetic Case V2 planning and pinned native offline rehearsal."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pydantic import ValidationError

from hermes.app import local_runtime
from hermes.app.llm.observation import FrozenFile, ObservationError, read_exact_frozen_file, sha256
from hermes.app.case_v2_offline import (
    CaseFixture, CaseOfflineError, FIXTURES, MARKER, _digest, _stage_turn,
    plan_fixture, skill_catalog,
    synthetic_fixture,
)


class CaseV2OfflineTests(unittest.TestCase):
    def test_catalog_and_deterministic_applicability(self) -> None:
        catalog = skill_catalog()
        self.assertEqual(len(catalog["files"]), 17)
        self.assertEqual(sum(map(len, catalog["files"].values())), 81)
        expectations = {
            "zero-positive": ["medvision-evidence-fusion", "medvision-safety-check",
                              "medvision-disease-analysis"],
            "one-positive": ["medvision-evidence-fusion", "medvision-cardiomegaly",
                             "medvision-safety-check", "medvision-disease-analysis"],
            "multi-positive": ["medvision-evidence-fusion", "medvision-cardiomegaly",
                               "medvision-consolidation", "medvision-lung-opacity",
                               "medvision-pleural-effusion", "medvision-safety-check",
                               "medvision-disease-analysis"],
            "unknown-missing": ["medvision-evidence-fusion", "medvision-safety-check",
                                "medvision-disease-analysis"],
        }
        for name in FIXTURES:
            with self.subTest(name=name):
                fixture = synthetic_fixture(name)
                plan = plan_fixture(fixture, catalog)
                self.assertEqual(plan["selected_skills"], expectations[name])
                self.assertEqual(plan, plan_fixture(synthetic_fixture(name), catalog))
                self.assertEqual(len(plan["selected_skills"]) + len(plan["excluded_skills"]), 17)
                self.assertEqual(plan["immutable_evidence_set"],
                                 "NOT_CREATED_MOCK_EVIDENCE_EXCLUDED")
                self.assertTrue(all(image.is_mock for image in fixture.images))
                self.assertTrue(all(len(image.findings) == 14 for image in fixture.images))
                self.assertTrue(all(image.no_finding_policy.state == "NO_FINDING_MISSING"
                                    for image in fixture.images))
        multi = plan_fixture(synthetic_fixture("multi-positive"), catalog)
        self.assertEqual([row["positive_class_ids"] for row in multi["image_to_findings"]],
                         [[3, 10], [4, 7]])
        self.assertEqual(next(stage["image_ids"] for stage in multi["stages"]
                              if stage["skill_id"] == "medvision-cardiomegaly"),
                         [multi["image_to_findings"][0]["image_id"]])
        repeated = synthetic_fixture("multi-positive").model_dump(mode="json")
        repeated_finding = repeated["images"][1]["findings"][3]
        repeated_finding.update(score=0.9, margin=0.4, decision="POSITIVE",
                                confidence_band="CLEAR_POSITIVE")
        repeated["images"][1]["result_sha256"] = _digest({
            k: v for k, v in repeated["images"][1].items() if k != "result_sha256"})
        repeated["fixture_sha256"] = _digest({k: v for k, v in repeated.items()
                                               if k != "fixture_sha256"})
        repeated_plan = plan_fixture(CaseFixture.model_validate_json(json.dumps(repeated)), catalog)
        self.assertEqual(repeated_plan["selected_skills"].count("medvision-cardiomegaly"), 1)
        self.assertEqual(next(stage["image_ids"] for stage in repeated_plan["stages"]
                              if stage["skill_id"] == "medvision-cardiomegaly"),
                         [image["image_id"] for image in repeated_plan["image_to_findings"]])
        all_positive = synthetic_fixture("zero-positive").model_dump(mode="json")
        for finding in all_positive["images"][0]["findings"]:
            finding.update(score=0.9, margin=0.4, decision="POSITIVE",
                           confidence_band="CLEAR_POSITIVE")
        all_positive["images"][0]["result_sha256"] = _digest({
            k: v for k, v in all_positive["images"][0].items() if k != "result_sha256"})
        all_positive["fixture_sha256"] = _digest({k: v for k, v in all_positive.items()
                                                   if k != "fixture_sha256"})
        all_plan = plan_fixture(CaseFixture.model_validate_json(json.dumps(all_positive)), catalog)
        self.assertEqual(len(all_plan["selected_skills"]), 17)
        unknown = plan_fixture(synthetic_fixture("unknown-missing"), catalog)
        self.assertEqual(unknown["section_availability"]["symptoms"], "UNKNOWN")
        self.assertEqual(unknown["section_availability"]["laboratory"], "MISSING")
        self.assertEqual(unknown["image_to_findings"][0]["positive_class_ids"], [])

    def test_strict_fixture_rejects_tampering_and_mock_promotion(self) -> None:
        initial = synthetic_fixture("multi-positive").model_dump(mode="json")

        def check(change) -> None:
            raw = json.loads(json.dumps(initial))
            change(raw)
            raw["fixture_sha256"] = _digest({k: v for k, v in raw.items()
                                             if k != "fixture_sha256"})
            with self.assertRaises(ValidationError):
                CaseFixture.model_validate_json(json.dumps(raw))

        check(lambda raw: raw.update(schema_version="1.0"))
        check(lambda raw: raw.update(unexpected="x"))
        check(lambda raw: raw["images"][1].update(image_id=raw["images"][0]["image_id"]))
        check(lambda raw: raw["images"][0]["findings"][3].update(name="Unknown finding"))
        check(lambda raw: raw["images"][0]["findings"][3].update(decision="NEGATIVE"))
        check(lambda raw: raw["images"][0].update(result_sha256="0" * 64))
        check(lambda raw: raw["images"][0].update(is_mock=False))
        check(lambda raw: raw["sections"]["symptoms"].update(availability="UNKNOWN"))
        raw = json.loads(json.dumps(initial))
        raw["fixture_sha256"] = "0" * 64
        with self.assertRaises(ValidationError):
            CaseFixture.model_validate_json(json.dumps(raw))

    def test_stale_plan_and_stage_scope_rejected_before_agent(self) -> None:
        fixture = synthetic_fixture("one-positive")
        plan = plan_fixture(fixture, skill_catalog())
        stage = plan["stages"][1]
        invalid = json.loads(json.dumps(plan))
        invalid["plan_sha256"] = "0" * 64
        with self.assertRaisesRegex(CaseOfflineError, "M2_STAGE_SCOPE_INVALID"):
            _stage_turn(Path("/nonexistent"), fixture, invalid, stage, 2)
        with self.assertRaisesRegex(CaseOfflineError, "M2_STAGE_SCOPE_INVALID"):
            _stage_turn(Path("/nonexistent"), fixture, plan, stage, 1)
        changed = json.loads(json.dumps(stage))
        changed["reference_sha256"] = "0" * 64
        with self.assertRaisesRegex(CaseOfflineError, "M2_STAGE_SCOPE_INVALID"):
            _stage_turn(Path("/nonexistent"), fixture, plan, changed, 2)
        source = local_runtime.FROZEN / "medvision-cardiomegaly" / "SKILL.md"
        with tempfile.TemporaryDirectory(prefix="medvision-m2-frozen-") as raw:
            copied = Path(raw) / "medvision-cardiomegaly" / "SKILL.md"
            copied.parent.mkdir()
            copied.write_bytes(source.read_bytes() + b"\nSYNTHETIC_TAMPER\n")
            with self.assertRaises(ObservationError):
                read_exact_frozen_file(Path(raw), FrozenFile(
                    "medvision-cardiomegaly", "medvision-cardiomegaly/SKILL.md",
                    sha256(source.read_bytes())))

    def test_public_cli_two_independent_offline_cases(self) -> None:
        with tempfile.TemporaryDirectory(prefix="medvision-m2-artifacts-") as raw:
            output = Path(raw)
            for name, expected_stages in (("zero-positive", 3), ("one-positive", 4)):
                result = subprocess.run(
                    [sys.executable, "-m", "hermes.app.local_runtime", "case-v2", "run-offline",
                     "--fixture", name, "--output-dir", str(output)],
                    cwd=local_runtime.ROOT, capture_output=True, text=True,
                    timeout=120, check=False,
                )
                self.assertEqual(result.returncode, 0, result.stdout[-300:] + result.stderr[-300:])
                summary = json.loads(result.stdout)
                self.assertEqual(summary["native_skill_view_calls"], expected_stages)
                self.assertEqual(summary["fake_posts"], expected_stages * 2)
                self.assertEqual(summary["wire_receipts"], expected_stages * 2)
                self.assertEqual(summary["immutable_evidence_set"],
                                 "NOT_CREATED_MOCK_EVIDENCE_EXCLUDED")
                self.assertEqual(json.loads((output / name / "plan.json").read_text())["marker"], MARKER)
                self.assertEqual(json.loads((output / name / "run-summary.json").read_text())["marker"], MARKER)

    def test_native_guard_denies_bad_tool_and_missing_terminal(self) -> None:
        probe = r'''
import json, socket, sys
from pathlib import Path
from unittest.mock import patch
from hermes.app.case_v2_offline import CaseOfflineError, _stage_turn, plan_fixture, skill_catalog, synthetic_fixture
fixture=synthetic_fixture("one-positive")
plan=plan_fixture(fixture,skill_catalog())
counts={}
with (patch.object(socket.socket,"connect",side_effect=CaseOfflineError("NETWORK_FORBIDDEN")),
      patch.object(socket.socket,"connect_ex",side_effect=CaseOfflineError("NETWORK_FORBIDDEN")),
      patch("socket.create_connection",side_effect=CaseOfflineError("NETWORK_FORBIDDEN"))):
    try:
        _stage_turn(Path(sys.argv[1]),fixture,plan,plan["stages"][1],2,
                    _test_fault=sys.argv[2],_test_counts=counts)
        code="UNEXPECTED_PASS"
    except CaseOfflineError as error:
        code=error.code
print(json.dumps({"code":code,"counts":counts}))
'''
        with tempfile.TemporaryDirectory(prefix="medvision-m2-guard-") as raw:
            base = Path(raw)
            os.chmod(base, 0o700)
            pinned = local_runtime._prepare_copy(base)
            env = local_runtime._child_environment(base, pinned)
            for fault in ("wrong_tool", "wrong_file", "missing_call_id", "wrong_model",
                          "failed_terminal", "missing_final", "forged_result"):
                with self.subTest(fault=fault):
                    result = subprocess.run([sys.executable, "-c", probe, str(pinned.resolve()), fault],
                                            cwd=base, env=env, capture_output=True, text=True,
                                            timeout=60, check=False)
                    self.assertEqual(result.returncode, 0, result.stderr[-500:])
                    value = json.loads(result.stdout.strip().splitlines()[-1])
                    self.assertEqual(value["code"], "M2_NATIVE_TURN_INCOMPLETE")
                    self.assertEqual(value["counts"]["fake_posts"],
                                     2 if fault == "missing_final" else 1)
                    self.assertEqual(value["counts"]["handler_calls"],
                                     1 if fault in {"missing_final", "forged_result"} else 0)


if __name__ == "__main__":
    unittest.main()
