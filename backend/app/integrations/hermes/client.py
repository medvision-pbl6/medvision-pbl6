from typing import Any

from app.core.config import settings
from app.integrations.contracts import (
    Evidence,
    HermesAdapter,
    HermesResponse,
    MissingData,
)
from app.integrations.http import post_json


class HTTPHermesAdapter:
    async def assess(self, payload: dict[str, Any], key: str) -> HermesResponse:
        result = HermesResponse.model_validate_json(await post_json(settings.HERMES_SERVICE_BASE_URL, "/v1/assess", payload, key))
        if result.is_mock:
            raise ValueError("Live Hermes adapter returned mock output")
        return result


class DevelopmentHermesAdapter:
    async def assess(self, payload: dict[str, Any], key: str) -> HermesResponse:
        if settings.APP_ENV != "development":
            raise ValueError("Mock Hermes is development-only")
        missing = [] if payload["clinical"].get("chief_complaint") else [
            MissingData(field_name="chief_complaint", reason="Demonstration workflow requires a chief complaint.")]
        return HermesResponse(service_version="mock-1", is_mock=True,
                              assessment="DEVELOPMENT MOCK — no medical reasoning performed.",
                              draft_report="DEVELOPMENT MOCK DRAFT. Doctor must independently author and verify the report.",
                              evidence=[Evidence(description="Synthetic fixture; no external evidence or fabricated citations.")],
                              missing_data=missing)


def get_hermes_adapter() -> HermesAdapter:
    return DevelopmentHermesAdapter() if settings.INTEGRATION_MODE == "mock" else HTTPHermesAdapter()
