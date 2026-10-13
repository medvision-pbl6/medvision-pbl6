"""M3 nonclinical handoff contract and mock exclusion regressions."""

from __future__ import annotations

import json
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from pydantic import ValidationError

from hermes.app.case_v2_handoff import (
    HandoffRequest, HandoffResponse, _canonical_mock_check, evaluate, read_request,
)
from hermes.app.case_v2_offline import (
    CaseOfflineError, FIXTURES, _digest, synthetic_fixture,
)


class CaseV2HandoffTests(unittest.TestCase):
    def test_four_synthetic_plans_have_image_provenance_and_no_clinical_artifact(self) -> None:
        expected = {"zero-positive": 3, "one-positive": 4,
                    "multi-positive": 7, "unknown-missing": 3}
        for name in FIXTURES:
            with self.subTest(name=name):
                fixture = synthetic_fixture(name)
                request = HandoffRequest(contract_version="1.0", case_v2_version="2.0",
                                         mode="SYNTHETIC_DEMO", fixture=fixture)
                response = evaluate(request)
                self.assertEqual(HandoffResponse.model_validate_json(response.model_dump_json()), response)
                self.assertEqual(len(response.stages), expected[name])
                self.assertEqual(response.selected_skills, [stage.skill_id for stage in response.stages])
                self.assertEqual(len(response.images), len(fixture.images))
                self.assertTrue(all(len(image.findings) == 14 for image in response.images))
                self.assertTrue(all(not item.verified for image in response.images for item in image.findings))
                self.assertEqual(response.fixture_sha256, fixture.fixture_sha256)
                self.assertEqual(response.evidence_trust_state, "MOCK_EXCLUDED")
                self.assertFalse(response.clinical_use_allowed)
                self.assertFalse(response.immutable_evidence_set_created)
                self.assertFalse(response.case_hermes_run_completed)
                self.assertFalse(response.signed_or_released_report_created)
                self.assertIn("SKILL_CONTRACT_VERSION_UNSUPPORTED", response.blockers)
                self.assertEqual(response.fake_responses_posts, 0)
                self.assertEqual(response.native_skill_view_calls, 0)
        multi = evaluate(HandoffRequest(contract_version="1.0", case_v2_version="2.0",
                                        mode="SYNTHETIC_DEMO", fixture=synthetic_fixture("multi-positive")))
        self.assertEqual([image.findings[3].decision for image in multi.images], ["POSITIVE", "NEGATIVE"])
        self.assertEqual([image.findings[4].decision for image in multi.images], ["NEGATIVE", "POSITIVE"])
        self.assertEqual(len(set(multi.selected_skills)), len(multi.selected_skills))
        unknown = evaluate(HandoffRequest(contract_version="1.0", case_v2_version="2.0",
                                          mode="SYNTHETIC_DEMO", fixture=synthetic_fixture("unknown-missing")))
        self.assertEqual(unknown.section_availability["symptoms"], "UNKNOWN")
        self.assertEqual(unknown.section_availability["laboratory"], "MISSING")

    def test_invalid_schema_missing_provenance_and_mock_promotion_fail_closed(self) -> None:
        request = HandoffRequest(contract_version="1.0", case_v2_version="2.0",
                                 mode="SYNTHETIC_DEMO", fixture=synthetic_fixture("one-positive"))
        raw = request.model_dump(mode="json")
        with tempfile.TemporaryDirectory(prefix="medvision-m3-invalid-") as temporary:
            path = Path(temporary) / "request.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            self.assertEqual(read_request(path), request)
            for mutate in (
                lambda data: data.update(contract_version="2.0"),
                lambda data: data.update(extra="unexpected"),
                lambda data: data["fixture"]["images"][0].update(is_mock=False),
                lambda data: data["fixture"]["images"][0]["findings"][0].pop("source"),
                lambda data: data["fixture"]["sections"]["symptoms"].pop("source"),
            ):
                candidate = json.loads(json.dumps(raw))
                mutate(candidate)
                path.write_text(json.dumps(candidate), encoding="utf-8")
                with self.assertRaises(ValidationError):
                    read_request(path)
            path.write_text('{"contract_version":"1.0","contract_version":"1.0"}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                read_request(path)
            path.write_text('{"contract_version":NaN}', encoding="utf-8")
            with self.assertRaises(ValueError):
                read_request(path)
        self.assertFalse(HandoffResponse.model_json_schema()["properties"]["clinical_use_allowed"].get("default", True))

    def test_production_claims_never_run_mock_or_create_case_objects(self) -> None:
        for claimed in (False, True):
            with self.subTest(claimed=claimed), patch("hermes.app.case_v2_handoff._run_one") as runner:
                request = HandoffRequest(
                    contract_version="1.0", case_v2_version="2.0", mode="PRODUCTION_TRUSTED",
                    claimed_evidence_set_id=uuid.uuid4() if claimed else None,
                    claimed_evidence_set_digest="a" * 64 if claimed else None,
                )
                response = evaluate(request)
                runner.assert_not_called()
                self.assertEqual(response.status, "BLOCKED")
                self.assertEqual(response.code, "TRUSTED_EVIDENCE_UNVERIFIED" if claimed
                                 else "IMMUTABLE_EVIDENCE_REQUIRED")
                self.assertIn("SKILL_CONTRACT_VERSION_UNSUPPORTED", response.blockers)
                self.assertEqual(response.stages, [])
                self.assertEqual(response.images, [])
                self.assertFalse(response.immutable_evidence_set_created)
                self.assertFalse(response.case_hermes_run_completed)
                self.assertFalse(response.signed_or_released_report_created)
        with self.assertRaises(ValidationError):
            HandoffRequest(contract_version="1.0", case_v2_version="2.0", mode="PRODUCTION_TRUSTED",
                           fixture=synthetic_fixture("zero-positive"))
        check = _canonical_mock_check(synthetic_fixture("zero-positive"))
        self.assertIn(check.status, {"CANONICAL_VALIDATION_UNAVAILABLE",
                                     "CANONICAL_MOCK_AI_RESULT_VALIDATED"})
        if check.status == "CANONICAL_VALIDATION_UNAVAILABLE":
            self.assertIn("rfc8785", check.blocker or "")

    def test_wrong_reference_and_nonbuiltin_execution_rejected(self) -> None:
        fixture = synthetic_fixture("one-positive")
        request = HandoffRequest(contract_version="1.0", case_v2_version="2.0",
                                 mode="SYNTHETIC_DEMO", fixture=fixture)
        from hermes.app.case_v2_offline import skill_catalog
        catalog = skill_catalog()
        catalog["files"]["medvision-cardiomegaly"]["references/references.md"] = "0" * 64
        with patch("hermes.app.case_v2_handoff.skill_catalog", return_value=catalog):
            with self.assertRaisesRegex(CaseOfflineError, "FROZEN_SKILL_REFERENCE_CHANGED"):
                evaluate(request)
        changed = fixture.model_dump(mode="json")
        changed["sections"]["symptoms"]["availability"] = "UNKNOWN"
        changed["sections"]["symptoms"]["provided"] = False
        changed["sections"]["symptoms"]["value"] = None
        changed["fixture_sha256"] = _digest({key: value for key, value in changed.items()
                                              if key != "fixture_sha256"})
        altered = HandoffRequest.model_validate_json(json.dumps({
            "contract_version": "1.0", "case_v2_version": "2.0", "mode": "SYNTHETIC_DEMO",
            "fixture": changed, "run_offline": True,
        }))
        with patch("hermes.app.case_v2_handoff._run_one") as runner:
            with self.assertRaisesRegex(CaseOfflineError, "OFFLINE_RUN_REQUIRES_EXACT_BUILTIN_FIXTURE"):
                evaluate(altered)
            runner.assert_not_called()

    def test_exact_builtin_request_executes_native_offline_and_stays_mock(self) -> None:
        request = HandoffRequest(contract_version="1.0", case_v2_version="2.0",
                                 mode="SYNTHETIC_DEMO", fixture=synthetic_fixture("zero-positive"),
                                 run_offline=True)
        with tempfile.TemporaryDirectory(prefix="medvision-m3-native-") as temporary:
            response = evaluate(request, output_dir=Path(temporary))
            self.assertEqual(response.status, "OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED")
            self.assertEqual(response.fake_responses_posts, 6)
            self.assertEqual(response.native_skill_view_calls, 3)
            self.assertEqual(response.wire_receipts, 6)
            self.assertTrue(all(stage.status == "OFFLINE_NATIVE_TOOL_ROUND_TRIP"
                                for stage in response.stages))
            self.assertEqual(json.loads((Path(temporary) / "zero-positive" / "run-summary.json")
                                        .read_text())["immutable_evidence_set"],
                             "NOT_CREATED_MOCK_EVIDENCE_EXCLUDED")
            self.assertFalse(response.immutable_evidence_set_created)
            self.assertFalse(response.case_hermes_run_completed)
            self.assertFalse(response.signed_or_released_report_created)


if __name__ == "__main__":
    unittest.main()
