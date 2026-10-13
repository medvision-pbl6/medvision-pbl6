import unittest

from pydantic import ValidationError
from fastapi.testclient import TestClient

from hermes.dev_stub.routes import assess, health_check
from hermes.dev_stub.main import app
from hermes.dev_stub.contracts import HermesRequestV1, HermesResponseV1


class MockProvenanceTests(unittest.TestCase):
    def test_stub_cannot_masquerade_as_live(self):
        request = HermesRequestV1(study_id="study", clinical={}, symptoms=[], laboratory=[], ai_result={})
        response = assess(request)
        self.assertTrue(response.is_mock)
        self.assertEqual(health_check()["status"], "degraded")
        client = TestClient(app)
        self.assertEqual(client.get("/api/v1/health/live").status_code, 200)
        ready = client.get("/api/v1/health/ready")
        self.assertEqual(ready.status_code, 503)
        self.assertEqual(ready.json()["status"], "degraded")
        self.assertFalse(ready.json()["provider_ready"])
        self.assertFalse(ready.json()["real_bridge_ready"])
        with self.assertRaises(ValidationError):
            HermesResponseV1(service_version="stub", assessment="synthetic", draft_report="synthetic",
                             is_mock=False)

    def test_worker_request_shape_is_accepted_but_plural_field_is_rejected(self):
        HermesRequestV1.model_validate({"study_id":"study","clinical":{},"symptoms":[],
                                        "laboratory":[],"ai_result":{}})
        with self.assertRaises(ValidationError):
            HermesRequestV1.model_validate({"study_id":"study","clinical":{},"symptoms":[],
                                            "laboratory":[],"ai_results":[]})


if __name__ == "__main__":
    unittest.main()
