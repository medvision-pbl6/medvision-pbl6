from typing import Any

import httpx
from pydantic import ValidationError

from app.core.config import settings
from app.integrations.contracts import AIAdapter, AIResponse, Finding, Localization
from app.integrations.http import post_json


class AIIntegrationFailure(ValueError):
    def __init__(self, code: str, retryable: bool) -> None:
        super().__init__(code)
        self.code = code
        self.retryable = retryable


AI_SERVICE_ERRORS = {
    "INVALID_REQUEST", "INVALID_REQUEST_ID", "STUDY_TOO_LARGE", "DUPLICATE_IMAGE",
    "IMAGE_TOO_LARGE", "IMAGE_CHECKSUM_MISMATCH", "UNSUPPORTED_MODALITY", "UNSUPPORTED_VIEW",
    "UNSUPPORTED_PHOTOMETRIC", "IMAGE_METADATA_MISMATCH", "IMAGE_DIMENSIONS_UNSUPPORTED",
    "INVALID_DICOM", "MODEL_NOT_READY", "INFERENCE_FAILED",
}


def service_error_code(response: httpx.Response) -> str:
    try:
        body = response.json()
        detail = body.get("detail") or body.get("error")
        if isinstance(detail, str) and detail in AI_SERVICE_ERRORS:
            return "AI_" + detail
    except (ValueError, AttributeError):
        pass
    return f"AI_HTTP_{response.status_code}"


class HTTPAIAdapter:
    async def analyze(self, payload: dict[str, Any], key: str) -> AIResponse:
        try:
            raw = await post_json(settings.AI_SERVICE_BASE_URL, "/v1/analyze", payload, key,
                                  timeout=settings.AI_READ_TIMEOUT_SECONDS, token=settings.AI_SERVICE_TOKEN,
                                  max_bytes=16 * 1024 * 1024)
            result = AIResponse.model_validate_json(raw)
            if result.is_mock or result.provenance is None or result.provenance.provider != "real":
                raise ValueError("Missing real provenance")
            if settings.AI_EXPECTED_CHECKPOINT_SHA256 and result.provenance.checkpoint_sha256 != settings.AI_EXPECTED_CHECKPOINT_SHA256:
                raise ValueError("Unexpected checkpoint")
            if result.provenance.request_id != key:
                raise ValueError("Correlation mismatch")
            expected_images = {str(row["id"]) for row in payload["images"]}
            if {str(f.instance_id) for f in result.findings} != expected_images:
                raise ValueError("Image coverage mismatch")
            for image_id in expected_images:
                if [f.label for f in result.findings if str(f.instance_id) == image_id] != result.provenance.ordered_labels:
                    raise ValueError("Label count/order mismatch")
            return result
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            raise AIIntegrationFailure(service_error_code(exc.response), status >= 500 or status in {408, 429}) from None
        except httpx.TransportError:
            raise AIIntegrationFailure("AI_CONNECTION_OR_TIMEOUT", True) from None
        except (ValueError, ValidationError):
            raise AIIntegrationFailure("AI_INVALID_OUTPUT_OR_CONFIGURATION", False) from None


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
    return DevelopmentAIAdapter() if settings.ai_provider == "mock" else HTTPAIAdapter()
