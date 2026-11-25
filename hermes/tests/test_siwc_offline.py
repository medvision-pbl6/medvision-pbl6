"""Offline SIWC transport and observation primitives; no account or network access."""

from __future__ import annotations

import json
import socket
import tempfile
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from hermes.app.llm.observation import (
    ExpectedBlock,
    FrozenFile,
    MockReceipt,
    ObservationError,
    StageBinding,
    dispatch_readonly_skill_view,
    read_exact_frozen_file,
    sha256,
    validate_mock_receipts,
    verify_final_context,
)
from hermes.app.llm.siwc import (
    PUBLIC_BASE_URL,
    PINNED_MODEL,
    SYNTHETIC_FORMAT,
    SYNTHETIC_INPUT,
    AccessGrant,
    OpenAISDKClientFactory,
    ProviderError,
    SIWCResponsesAdapter,
    StageRequest,
)


def event(kind, response=None):
    return SimpleNamespace(type=kind, response=response)


def response(raw='{"status":"ok","message":"hello"}', *, status="completed", model=PINNED_MODEL, fmt=None):
    return SimpleNamespace(
        status=status,
        model=model,
        text=SimpleNamespace(format=SYNTHETIC_FORMAT if fmt is None else fmt),
        output=[SimpleNamespace(type="message", role="assistant", content=[SimpleNamespace(type="output_text", text=raw)])],
    )


class FakeResponses:
    def __init__(self, events=None, error=None):
        self.events = [event("response.completed", response())] if events is None else events
        self.error = error
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return iter(self.events)


class FakeClient:
    def __init__(self, events=None, error=None):
        self.responses = FakeResponses(events, error)
        self.closed = False

    def close(self):
        self.closed = True


def fixture_request():
    binding = StageBinding("SYN-RUN", "SYN-ATTEMPT", "SYN-STAGE", "a" * 64, "b" * 64, 1)
    messages = ({"role": "user", "content": SYNTHETIC_INPUT},)
    digest = sha256(json.dumps(list(messages), ensure_ascii=False, separators=(",", ":")).encode())
    block = ExpectedBlock("synthetic", SYNTHETIC_INPUT, sha256(SYNTHETIC_INPUT.encode()))
    return StageRequest(binding, messages, (block,), digest)


def fixture_grant():
    return AccessGrant(
        bearer="DUMMY_SYNTHETIC_TOKEN_NEVER_VALID",
        scopes=frozenset({"chatgpt.tokens.use.direct", "resource.invoke"}),
        approved_model=PINNED_MODEL,
        approved_base_url=PUBLIC_BASE_URL,
        personal_synthetic_consent=True,
        strict_format_capability=True,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
    )


class SIWCOfflineTests(unittest.TestCase):
    def setUp(self):
        self.network = patch.object(socket.socket, "connect", side_effect=AssertionError("NETWORK_FORBIDDEN"))
        self.network.start()
        self.addCleanup(self.network.stop)
        self.client = FakeClient()
        self.grant_calls = 0
        self.factory_calls = 0

        def token_source():
            self.grant_calls += 1
            return fixture_grant()

        def client_factory(grant, timeout):
            self.factory_calls += 1
            self.assertEqual(grant.approved_model, PINNED_MODEL)
            self.assertLessEqual(timeout, 180)
            return self.client

        self.adapter = SIWCResponsesAdapter(token_source, client_factory)
        self.request = fixture_request()

    def code(self, expected, request=None):
        with self.assertRaises(ProviderError) as caught:
            self.adapter.complete(self.request if request is None else request)
        self.assertEqual(caught.exception.code, expected)
        self.assertEqual(str(caught.exception), expected)

    def test_T01_import_and_construction_are_inert(self):
        self.assertEqual(self.grant_calls, 0)
        self.assertEqual(self.factory_calls, 0)
        self.assertEqual(self.client.responses.calls, [])
        self.assertIsInstance(OpenAISDKClientFactory(), OpenAISDKClientFactory)

    def test_T01_factory_has_explicit_bearer_and_no_implicit_retry(self):
        with patch("httpx.Client") as http_client, patch("openai.OpenAI") as sdk:
            OpenAISDKClientFactory()(fixture_grant(), 20)
        self.assertEqual(http_client.call_count, 1)
        self.assertIs(http_client.call_args.kwargs["follow_redirects"], False)
        self.assertIs(http_client.call_args.kwargs["trust_env"], False)
        self.assertEqual(sdk.call_args.kwargs["max_retries"], 0)
        self.assertEqual(sdk.call_args.kwargs["base_url"], PUBLIC_BASE_URL)
        self.assertEqual(sdk.call_args.kwargs["api_key"], "DUMMY_SYNTHETIC_TOKEN_NEVER_VALID")
        self.assertEqual(sdk.call_args.kwargs["organization"], "")
        self.assertEqual(sdk.call_args.kwargs["project"], "")
        self.assertEqual(sdk.call_args.kwargs["webhook_secret"], "")

    def test_T02_explicit_grant_model_and_route(self):
        for change in ({"model": "other"}, {"base_url": "https://chatgpt.com/backend-api/codex"}, {"provider": "paid_api"}):
            self.code("SIWC_REQUEST_UNAPPROVED", replace(self.request, **change))
        self.assertEqual(self.grant_calls, 0)
        for change in ({"bearer": ""}, {"scopes": frozenset()}, {"approved_model": "other"}, {"approved_base_url": "https://other.invalid"}, {"strict_format_capability": False}, {"personal_synthetic_consent": False}, {"expires_at": datetime.now(timezone.utc) - timedelta(seconds=1)}):
            adapter = SIWCResponsesAdapter(lambda: replace(fixture_grant(), **change), lambda *_: self.client)
            with self.assertRaisesRegex(ProviderError, "^SIWC_GRANT_UNVERIFIED$"):
                adapter.complete(self.request)
        self.assertEqual(self.client.responses.calls, [])

    def test_T03_request_shape_context_and_forbidden_fields(self):
        for change in (
            {"store": True}, {"stream": False}, {"tools": ({"type": "web_search"},)},
            {"extra_parameters": {"temperature": 0}}, {"text_format": {"strict": False}},
            {"synthetic_only": False}, {"timeout_seconds": 181},
            {"messages": ({"role": "system", "content": SYNTHETIC_INPUT},)},
            {"messages": ({"role": "user", "content": "a clinical request"},)},
        ):
            self.code("SIWC_REQUEST_UNAPPROVED", replace(self.request, **change))
        self.code("SIWC_CONTEXT_UNOBSERVED", replace(self.request, final_messages_digest="0" * 64))
        self.code("SIWC_CONTEXT_UNOBSERVED", replace(self.request, expected_blocks=()))
        self.assertEqual(self.grant_calls, 0)

    def test_T04_T05_completed_event_and_missing_header_compatibility(self):
        result = self.adapter.complete(self.request)
        self.assertEqual((result.status, result.message), ("ok", "hello"))
        self.assertEqual((result.context_provenance, result.native_binding), ("MOCKED", "UNOBSERVED"))
        self.assertEqual(len(self.client.responses.calls), 1)
        call = self.client.responses.calls[0]
        self.assertEqual(set(call), {"model", "input", "text", "store", "stream", "timeout"})
        self.assertEqual(call["input"], [{"role": "user", "content": SYNTHETIC_INPUT}])
        self.assertEqual(call["text"], {"format": SYNTHETIC_FORMAT})
        self.assertIs(call["store"], False)
        self.assertIs(call["stream"], True)
        self.assertTrue(self.client.closed)
        # SDK event proof does not depend on an HTTP Content-Type header.
        self.client = FakeClient([])
        self.code("SIWC_TERMINAL_MISSING")

    def test_T05_real_sdk_parser_with_in_memory_sse(self):
        import httpx
        from openai import OpenAI

        completed = {
            "id": "resp_synthetic",
            "object": "response",
            "created_at": 0,
            "status": "completed",
            "model": PINNED_MODEL,
            "text": {"format": SYNTHETIC_FORMAT},
            "output": [{"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": '{"status":"ok","message":"hello"}'}]}],
        }
        body = "event: response.completed\ndata: " + json.dumps({"type": "response.completed", "response": completed}) + "\n\n"
        calls = []
        def handler(request):
            calls.append(request)
            return httpx.Response(200, content=body)  # missing Content-Type, as seen in P1C
        client = OpenAI(
            api_key="DUMMY_SYNTHETIC_TOKEN_NEVER_VALID",
            base_url=PUBLIC_BASE_URL,
            max_retries=0,
            http_client=httpx.Client(transport=httpx.MockTransport(handler), trust_env=False, follow_redirects=False),
        )
        adapter = SIWCResponsesAdapter(fixture_grant, lambda *_: client)
        result = adapter.complete(self.request)
        self.assertEqual(result.message, "hello")
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].url.path, "/v1/responses")

    def test_T06_terminal_model_refusal_and_remote_errors(self):
        cases = [
            ([event("response.failed")], "SIWC_REMOTE_FAILED"),
            ([event("response.incomplete")], "SIWC_REMOTE_FAILED"),
            ([event("response.refusal.delta")], "SIWC_REMOTE_FAILED"),
            ([], "SIWC_TERMINAL_MISSING"),
            (["response.completed"], "SIWC_EVENT_INVALID"),
            ([event("response.completed", response(model="other"))], "SIWC_COMPLETION_INVALID"),
            ([event("response.completed", response(status="failed"))], "SIWC_COMPLETION_INVALID"),
            ([event("response.completed", response()), event("response.completed", response())], "SIWC_TERMINAL_AMBIGUOUS"),
            ([event("response.completed", response(raw=""))], "SIWC_OUTPUT_INVALID"),
            ([event("response.created")] * 513, "SIWC_STREAM_BUDGET_EXCEEDED"),
        ]
        for events, code in cases:
            self.client = FakeClient(events)
            self.code(code)
            self.assertEqual(len(self.client.responses.calls), 1)
        self.client = FakeClient(error=RuntimeError("DUMMY_SYNTHETIC_TOKEN_NEVER_VALID secret output"))
        self.code("SIWC_TRANSPORT_FAILED")
        self.assertEqual(len(self.client.responses.calls), 1)

    def test_T07_strict_echo_and_independent_json(self):
        cases = [
            (response(fmt={"type": "json_schema", "strict": False}), "SIWC_STRICT_ECHO_MISSING"),
            (response(raw='{"status":"ok","status":"ok","message":"x"}'), "SIWC_OUTPUT_INVALID"),
            (response(raw='{"status":"ok","message":"x","extra":1}'), "SIWC_OUTPUT_INVALID"),
            (response(raw='{"status":"ok"}'), "SIWC_OUTPUT_INVALID"),
            (response(raw='{"status":"ok","message":1}'), "SIWC_OUTPUT_INVALID"),
            (response(raw='{"status":"ok","message":""}'), "SIWC_OUTPUT_INVALID"),
            (response(raw='{"status":"ok","message":NaN}'), "SIWC_OUTPUT_INVALID"),
            (response(raw='{"status":"ok","message":"' + 'x' * 17_000 + '"}'), "SIWC_OUTPUT_INVALID"),
        ]
        for completed, code in cases:
            self.client = FakeClient([event("response.completed", completed)])
            self.code(code)

    def test_T08_T09_no_retry_or_secret_in_errors(self):
        self.client = FakeClient(error=RuntimeError("DUMMY_SYNTHETIC_TOKEN_NEVER_VALID raw output"))
        self.code("SIWC_TRANSPORT_FAILED")
        self.assertEqual(len(self.client.responses.calls), 1)
        self.assertEqual(self.factory_calls, 1)


class ObservationOfflineTests(unittest.TestCase):
    def setUp(self):
        self.request = fixture_request()

    def test_T10_tool_deny_precedes_handler(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = root / "medvision-evidence-fusion"
            skill.mkdir()
            (skill / "SKILL.md").write_text("synthetic frozen text", encoding="utf-8")
            called = []
            def handler(name, args):
                called.append(name)
                return "full text"
            allowed = frozenset({("medvision-evidence-fusion", "SKILL.md")})
            good = {"name": "medvision-evidence-fusion", "file_path": "SKILL.md", "preprocess": False}
            self.assertEqual(dispatch_readonly_skill_view("skill_view", good, allowed, root, handler), "full text")
            for name, args in (
                ("skill_manage", good), ("terminal", good), ("network", good),
                ("skill_view", {**good, "preprocess": True}),
                ("skill_view", {**good, "file_path": "../other"}),
                ("skill_view", {**good, "file_path": "MISSING.md"}),
                ("skill_view", {**good, "extra": "write"}),
            ):
                with self.assertRaisesRegex(ObservationError, "^TOOL_DENIED$"):
                    dispatch_readonly_skill_view(name, args, allowed, root, handler)
            self.assertEqual(called, ["skill_view"])

    def test_T11_frozen_file_and_final_bytes_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = root / "medvision-evidence-fusion"
            skill.mkdir()
            file = skill / "SKILL.md"
            file.write_text("synthetic full content", encoding="utf-8")
            ref = FrozenFile(skill.name, f"{skill.name}/SKILL.md", sha256(file.read_bytes()))
            self.assertEqual(read_exact_frozen_file(root, ref), "synthetic full content")
            for changed in (replace(ref, digest="0" * 64), replace(ref, relative_path="../SKILL.md"), replace(ref, relative_path="medvision-evidence-fusion/./SKILL.md")):
                with self.assertRaises(ObservationError):
                    read_exact_frozen_file(root, changed)
            file.write_bytes(b"\xff\x00")
            with self.assertRaises(ObservationError):
                read_exact_frozen_file(root, replace(ref, digest=sha256(file.read_bytes())))
            file.unlink()
            file.symlink_to(root / "other")
            with self.assertRaises(ObservationError):
                read_exact_frozen_file(root, ref)
        with self.assertRaises(ObservationError):
            verify_final_context(self.request.binding, self.request.messages, (), (), self.request.final_messages_digest)
        with self.assertRaises(ObservationError):
            verify_final_context(self.request.binding, self.request.messages, (), (ExpectedBlock("stub", "stub", sha256(b"stub")),), self.request.final_messages_digest)

    def test_T12_receipt_identity_order_and_provenance(self):
        binding = self.request.binding
        good = MockReceipt(1, binding, "MOCK_STAGE_INPUT", "f" * 64)
        self.assertEqual(validate_mock_receipts(binding, (good,)), "MOCKED")
        variants = (
            replace(good, index=2),
            replace(good, binding=replace(binding, run_id="OTHER")),
            replace(good, binding=replace(binding, attempt_id="OTHER")),
            replace(good, binding=replace(binding, plan_digest="c" * 64)),
            replace(good, binding=replace(binding, evidence_digest="c" * 64)),
            replace(good, binding=replace(binding, context_epoch=2)),
            replace(good, provenance="NATIVE_OBSERVED"),
        )
        for bad in variants:
            with self.assertRaises(ObservationError):
                validate_mock_receipts(binding, (bad,))
        with self.assertRaises(ObservationError):
            validate_mock_receipts(binding, (good, good))

    def test_T14_existing_provider_gates_remain_closed_in_source(self):
        root = Path(__file__).resolve().parents[2]
        service = (root / "backend/app/modules/hermes/routes.py").read_text()
        worker = (root / "backend/app/workers/tasks.py").read_text()
        self.assertIn('if not result.is_mock:', service)
        self.assertIn('"HERMES_CLINICAL_PROVIDER_NOT_APPROVED"', service)
        self.assertIn('if ai is not None and not ai.is_mock:', worker)
        self.assertIn('run.error_code = "HERMES_CLINICAL_PROVIDER_NOT_APPROVED"', worker)
        self.assertNotIn("app.llm.siwc", service + worker)


if __name__ == "__main__":
    unittest.main()
