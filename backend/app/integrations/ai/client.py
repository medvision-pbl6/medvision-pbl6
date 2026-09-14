from typing import Any

from app.core.config import settings
from app.integrations.contracts import AIAdapter, AIResponse, Finding, Localization
from app.integrations.http import post_json


class HTTPAIAdapter:
    async def analyze(self, payload: dict[str, Any], key: str) -> AIResponse:
        result = AIResponse.model_validate_json(await post_json(settings.AI_SERVICE_BASE_URL, "/v1/analyze", payload, key))
        if result.is_mock:
            raise ValueError("Live AI adapter returned mock output")
        return result


class DevelopmentAIAdapter:
    async def analyze(self, payload: dict[str, Any], key: str) -> AIResponse:
        if settings.APP_ENV != "development":
            raise ValueError("Mock AI is development-only")
        image = payload["images"][0]
        return AIResponse(model_name="DEVELOPMENT FIXTURE", model_version="mock-1",
                          preprocessing_version="mock-none", threshold_version="mock-1", is_mock=True,
                          summary="DEVELOPMENT MOCK — synthetic output; no inference performed.",
                          findings=[Finding(label="Synthetic demonstration finding", probability=0.5,
                                            description="Fixture only. Not a medical prediction.",
                                            localizations=[Localization(instance_id=image["id"], x=0, y=0,
                                                                        width=image["columns"] / 2,
                                                                        height=image["rows"] / 2)])])


def get_ai_adapter() -> AIAdapter:
    return DevelopmentAIAdapter() if settings.INTEGRATION_MODE == "mock" else HTTPAIAdapter()
