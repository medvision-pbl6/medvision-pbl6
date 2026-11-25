"""Offline-testable SIWC stage transport. No Hermes or Case runtime wiring exists.

The only accepted profile is a synthetic, two-field JSON exercise. Caller-owned
OAuth acquisition and native Hermes observation are deliberately outside this port.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Mapping, Protocol

from .observation import ExpectedBlock, MockContextCheck, StageBinding, verify_final_context


PUBLIC_BASE_URL = "https://api.openai.com/v1"
PINNED_MODEL = "gpt-6.1-sol"
PROVIDER = "openai_siwc"
SYNTHETIC_SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["ok"]},
        "message": {"type": "string", "minLength": 1},
    },
    "required": ["status", "message"],
    "additionalProperties": False,
}
SYNTHETIC_FORMAT: dict[str, object] = {
    "type": "json_schema",
    "name": "medvision_p2_synthetic",
    "strict": True,
    "schema": SYNTHETIC_SCHEMA,
}
SYNTHETIC_INPUT = "Synthetic transport test only. Return JSON: status ok and message hello."


class ProviderError(ValueError):
    """A controlled code only; never includes provider text, token or prompt."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class AccessGrant:
    bearer: str = field(repr=False)
    scopes: frozenset[str] = frozenset()
    approved_model: str = ""
    approved_base_url: str = ""
    personal_synthetic_consent: bool = False
    strict_format_capability: bool = False
    expires_at: datetime | None = None

    def validate(self) -> None:
        if (
            not self.bearer
            or any(ch.isspace() or ord(ch) < 33 or ord(ch) > 126 for ch in self.bearer)
            or not {"chatgpt.tokens.use.direct", "resource.invoke"}.issubset(self.scopes)
            or self.approved_model != PINNED_MODEL
            or self.approved_base_url != PUBLIC_BASE_URL
            or not self.personal_synthetic_consent
            or not self.strict_format_capability
            or self.expires_at is None
            or self.expires_at.tzinfo is None
            or self.expires_at <= datetime.now(timezone.utc)
        ):
            raise ProviderError("SIWC_GRANT_UNVERIFIED")


@dataclass(frozen=True)
class StageRequest:
    binding: StageBinding
    messages: tuple[Mapping[str, str], ...]
    expected_blocks: tuple[ExpectedBlock, ...]
    final_messages_digest: str
    provider: str = PROVIDER
    model: str = PINNED_MODEL
    base_url: str = PUBLIC_BASE_URL
    timeout_seconds: int = 30
    synthetic_only: bool = True
    store: bool = False
    stream: bool = True
    tools: tuple[object, ...] = ()
    extra_parameters: Mapping[str, object] = field(default_factory=dict)
    text_format: Mapping[str, object] = field(default_factory=lambda: SYNTHETIC_FORMAT)

    def validate(self) -> MockContextCheck:
        if (
            self.provider != PROVIDER
            or self.model != PINNED_MODEL
            or self.base_url != PUBLIC_BASE_URL
            or not self.synthetic_only
            or not 0 < self.timeout_seconds <= 180
            or self.store is not False
            or self.stream is not True
            or self.tools
            or self.extra_parameters
            or self.text_format != SYNTHETIC_FORMAT
            or len(self.messages) != 1
            or self.messages[0] != {"role": "user", "content": SYNTHETIC_INPUT}
        ):
            raise ProviderError("SIWC_REQUEST_UNAPPROVED")
        try:
            return verify_final_context(
                self.binding,
                self.messages,
                (),
                self.expected_blocks,
                self.final_messages_digest,
            )
        except ValueError:
            raise ProviderError("SIWC_CONTEXT_UNOBSERVED") from None


@dataclass(frozen=True)
class StageResult:
    binding: StageBinding
    model: str
    status: str
    message: str
    context_provenance: str = "MOCKED"
    native_binding: str = "UNOBSERVED"


class ProviderNeutralLLMPort(Protocol):
    def complete(self, request: StageRequest) -> StageResult: ...


class ClientFactory(Protocol):
    def __call__(self, grant: AccessGrant, timeout_seconds: int) -> Any: ...


class OpenAISDKClientFactory:
    """Explicit SDK factory; import and construction never discover credentials."""

    def __call__(self, grant: AccessGrant, timeout_seconds: int) -> Any:
        grant.validate()
        try:
            import httpx
            from openai import OpenAI
        except ImportError:
            raise ProviderError("SIWC_SDK_UNAVAILABLE") from None
        # Disable proxy/environment discovery, redirects and all SDK/HTTP retries.
        http_client = httpx.Client(
            transport=httpx.HTTPTransport(retries=0),
            follow_redirects=False,
            trust_env=False,
            timeout=httpx.Timeout(timeout_seconds, connect=min(3, timeout_seconds)),
        )
        return OpenAI(
            api_key=grant.bearer,
            base_url=PUBLIC_BASE_URL,
            max_retries=0,
            timeout=timeout_seconds,
            http_client=http_client,
            organization="",
            project="",
            webhook_secret="",
        )


def _attr(value: object, name: str) -> Any:
    if isinstance(value, Mapping):
        return value.get(name)
    return getattr(value, name, None)


def _as_mapping(value: object) -> Mapping[str, object] | None:
    if isinstance(value, Mapping):
        return value
    dump = getattr(value, "model_dump", None)
    if callable(dump):
        data = dump(by_alias=True, exclude_none=True)
        if isinstance(data, Mapping):
            return data
    return None


def _strict_json(raw: str) -> tuple[str, str]:
    if len(raw.encode("utf-8")) > 16_384:
        raise ProviderError("SIWC_OUTPUT_INVALID")
    def pairs(items: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in items:
            if key in result:
                raise ProviderError("SIWC_OUTPUT_INVALID")
            result[key] = value
        return result

    try:
        data = json.loads(raw, object_pairs_hook=pairs, parse_constant=lambda _: (_ for _ in ()).throw(ProviderError("SIWC_OUTPUT_INVALID")))
    except (ValueError, TypeError):
        raise ProviderError("SIWC_OUTPUT_INVALID") from None
    if (
        not isinstance(data, dict)
        or set(data) != {"status", "message"}
        or data["status"] != "ok"
        or type(data["message"]) is not str
        or not data["message"]
    ):
        raise ProviderError("SIWC_OUTPUT_INVALID")
    return data["status"], data["message"]


def _extract_completed(response: object, expected_model: str, *,
                       allow_reasoning: bool = False) -> tuple[str, str]:
    if _attr(response, "status") != "completed" or _attr(response, "model") != expected_model:
        raise ProviderError("SIWC_COMPLETION_INVALID")
    fmt = _attr(_attr(response, "text"), "format")
    fmt_data = _as_mapping(fmt)
    if fmt_data is None or dict(fmt_data) != SYNTHETIC_FORMAT:
        raise ProviderError("SIWC_STRICT_ECHO_MISSING")
    output = _attr(response, "output")
    if not isinstance(output, (list, tuple)) or not output:
        raise ProviderError("SIWC_OUTPUT_INVALID")
    if allow_reasoning:
        if len(output) > 8 or any(_attr(entry, "type") != "reasoning" for entry in output[:-1]):
            raise ProviderError("SIWC_OUTPUT_INVALID")
        item = output[-1]
    else:
        if len(output) != 1:
            raise ProviderError("SIWC_OUTPUT_INVALID")
        item = output[0]
    if _attr(item, "type") != "message" or _attr(item, "role") != "assistant":
        raise ProviderError("SIWC_OUTPUT_INVALID")
    content = _attr(item, "content")
    if not isinstance(content, (list, tuple)) or len(content) != 1:
        raise ProviderError("SIWC_OUTPUT_INVALID")
    part = content[0]
    if _attr(part, "type") != "output_text" or not isinstance(_attr(part, "text"), str):
        raise ProviderError("SIWC_OUTPUT_INVALID")
    return _strict_json(_attr(part, "text"))


class SIWCResponsesAdapter:
    """Accept only prevalidated synthetic stages, never a clinical Case."""

    def __init__(
        self,
        token_source: Callable[[], AccessGrant],
        client_factory: ClientFactory,
    ) -> None:
        self._token_source = token_source
        self._client_factory = client_factory

    def complete(self, request: StageRequest) -> StageResult:
        context = request.validate()  # fail before obtaining a token or client
        try:
            grant = self._token_source()
        except Exception:
            raise ProviderError("SIWC_GRANT_UNAVAILABLE") from None
        if not isinstance(grant, AccessGrant):
            raise ProviderError("SIWC_GRANT_UNVERIFIED")
        grant.validate()
        try:
            client = self._client_factory(grant, request.timeout_seconds)
        except ProviderError:
            raise
        except Exception:
            raise ProviderError("SIWC_CLIENT_UNAVAILABLE") from None
        try:
            events = client.responses.create(
                model=request.model,
                input=[dict(message) for message in request.messages],
                text={"format": dict(request.text_format)},
                store=False,
                stream=True,
                timeout=request.timeout_seconds,
            )
            completed: object | None = None
            terminal_count = 0
            event_count = 0
            deadline = time.monotonic() + request.timeout_seconds
            for event in events:
                event_count += 1
                if event_count > 512 or time.monotonic() > deadline:
                    raise ProviderError("SIWC_STREAM_BUDGET_EXCEEDED")
                kind = _attr(event, "type")
                if not isinstance(kind, str) or not kind.startswith("response."):
                    raise ProviderError("SIWC_EVENT_INVALID")
                if kind in {"response.failed", "response.incomplete", "response.error"} or "refusal" in kind:
                    raise ProviderError("SIWC_REMOTE_FAILED")
                if kind == "response.completed":
                    terminal_count += 1
                    if terminal_count > 1:
                        raise ProviderError("SIWC_TERMINAL_AMBIGUOUS")
                    completed = _attr(event, "response")
                elif terminal_count:
                    raise ProviderError("SIWC_TERMINAL_AMBIGUOUS")
            if terminal_count != 1 or completed is None:
                raise ProviderError("SIWC_TERMINAL_MISSING")
            status, message = _extract_completed(completed, request.model)
            return StageResult(request.binding, request.model, status, message, context.provenance)
        except ProviderError:
            raise
        except Exception:
            # SDK HTTP/auth/usage exceptions may contain secrets or output text.
            raise ProviderError("SIWC_TRANSPORT_FAILED") from None
        finally:
            close = getattr(client, "close", None)
            if callable(close):
                try:
                    close()
                except Exception:
                    pass
