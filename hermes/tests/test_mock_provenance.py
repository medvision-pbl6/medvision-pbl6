"""Current backend mock provenance checks after the legacy dev stub was removed."""

import unittest
from pathlib import Path

from pydantic import ValidationError

from backend.app.integrations.contracts import HermesResponse


class MockProvenanceTests(unittest.TestCase):
    def test_mock_marker_is_explicit_and_extra_response_fields_are_rejected(self):
        response = HermesResponse(
            service_version="mock-1", is_mock=True,
            assessment="DEVELOPMENT MOCK", draft_report="DEVELOPMENT MOCK DRAFT",
        )
        self.assertTrue(response.is_mock)
        with self.assertRaises(ValidationError):
            HermesResponse.model_validate({**response.model_dump(), "clinical_approval": True})

    def test_current_backend_keeps_mock_local_and_real_ai_clinical_gate_closed(self):
        root = Path(__file__).resolve().parents[2]
        adapter = (root / "backend/app/integrations/hermes/client.py").read_text()
        service = (root / "backend/app/modules/hermes/routes.py").read_text()
        worker = (root / "backend/app/workers/tasks.py").read_text()
        self.assertIn('settings.APP_ENV != "development"', adapter)
        self.assertIn('is_mock=True', adapter)
        self.assertIn('if not result.is_mock:', service)
        self.assertIn('"HERMES_CLINICAL_PROVIDER_NOT_APPROVED"', service)
        self.assertIn('if ai is not None and not ai.is_mock:', worker)
        self.assertIn('run.error_code = "HERMES_CLINICAL_PROVIDER_NOT_APPROVED"', worker)


if __name__ == "__main__":
    unittest.main()
