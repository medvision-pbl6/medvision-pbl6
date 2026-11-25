"""Offline workup contracts: no OAuth, provider call or patient record."""

import hashlib
import json
import unittest

from pydantic import ValidationError

from backend.app.integrations.canonical_v1 import CANONICAL_CLASSES
from hermes.app.e2_demo_input import E2DemoInput, E2_CHECKPOINT
from hermes.app.workup_demo import TEST_CODES, propose


def fixture(*, near: bool = False, opacity: bool = False) -> dict:
    findings = []
    for index, name in enumerate(CANONICAL_CLASSES):
        score = 0.51 if near and index == 6 else 0.9 if opacity and index == 7 else 0.1
        findings.append({"class_id": index, "name": name, "score": score,
                         "threshold": 0.5,
                         "decision": "POSITIVE" if score >= 0.5 else "NEGATIVE"})
    return {"kind": "SYNTHETIC_E2_DEMO", "marker": "SYNTHETIC_E2_DEMO_ONLY",
            "model_version": "v4-e2-beta099-best-epoch-11",
            "checkpoint_sha256": E2_CHECKPOINT, "findings": findings}


class WorkupDemoTests(unittest.TestCase):
    def test_near_threshold_and_nonspecific_positive_are_demo_triggers(self):
        value = E2DemoInput.model_validate(fixture(near=True, opacity=True))
        plan = propose(value)
        self.assertEqual(plan["uncertainty"], "REVIEW_REQUIRED")
        self.assertEqual(plan["near_threshold_class_ids"], [6])
        self.assertEqual(plan["nonspecific_positive_class_ids"], [6, 7])
        self.assertEqual({item["code"] for item in plan["candidates"]}, set(TEST_CODES))
        self.assertFalse(plan["clinical_use_allowed"])
        self.assertEqual(propose(E2DemoInput.model_validate(fixture()))["candidates"], [])

    def test_second_turn_requires_bound_synthetic_results_and_has_new_digest(self):
        first = E2DemoInput.model_validate(fixture(near=True))
        backend_wire = json.dumps(fixture(near=True), sort_keys=True, separators=(",", ":"),
                                  ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.assertEqual(first.digest(), hashlib.sha256(backend_wire).hexdigest())
        second = E2DemoInput.model_validate({**fixture(near=True), "round_number": 2,
                                             "prior_input_sha256": first.digest(),
                                             "workup_results": [{"code": "CBC", "result": "INCONCLUSIVE"}]})
        self.assertNotEqual(first.digest(), second.digest())
        self.assertIn(first.digest(), second.prompt())
        self.assertIn("INCONCLUSIVE", second.prompt())
        self.assertNotIn("patient_name", second.model_dump())
        for mutation in (
            {"workup_results": [{"code": "CBC", "result": "INCONCLUSIVE"}]},
            {"prior_input_sha256": first.digest(), "workup_results": []},
            {"prior_input_sha256": first.digest(), "workup_results": [
                {"code": "CBC", "result": "NORMAL"}, {"code": "CBC", "result": "ABNORMAL"}]},
            {"prior_input_sha256": first.digest(), "workup_results": [
                {"code": "CBC", "result": "patient identity"}]},
        ):
            with self.subTest(mutation=mutation), self.assertRaises(ValidationError):
                E2DemoInput.model_validate({**fixture(), "round_number": 2, **mutation})


if __name__ == "__main__":
    unittest.main()
