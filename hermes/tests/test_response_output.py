"""P8 offline classification fixtures; no account, network, or clinical input."""

from __future__ import annotations

import json
import socket
import unittest
from copy import deepcopy
from unittest.mock import patch

import httpx
from openai import OpenAI

from hermes.app.llm.response_output import (
    classify_first_completed_response, reconcile_synthetic_stream, stream_output_telemetry,
)


MODEL = "gpt-6.1-sol"
ARGUMENTS = {"name": "synthetic-probe", "file_path": "fixtures/SYNTHETIC_ONLY.txt"}
OPAQUE = "SYNTHETIC_OPAQUE_FIXTURE_NOT_PROVIDER"


def call(**changes):
    result = {"type": "function_call", "id": "fc-1", "call_id": "call-1",
              "name": "skill_view", "namespace": "medvision_clinical",
              "arguments": json.dumps(ARGUMENTS), "status": "completed"}
    result.update(changes)
    return result


def response(output, *, status="completed", model=MODEL):
    return {"id": "resp-1", "object": "response", "status": status,
            "model": model, "output": output}


def classify(value, **changes):
    options = {"expected_model": MODEL, "expected_namespace": "medvision_clinical",
               "expected_name": "skill_view", "expected_arguments": ARGUMENTS,
               "sole_pinned_tool": True, "expected_response_id": "resp-1"}
    options.update(changes)
    return classify_first_completed_response(value, **options)


class ResponseOutputTests(unittest.TestCase):
    def test_completed_message_is_no_tool(self):
        item = {"type": "message", "id": "msg-1", "role": "assistant",
                "status": "completed", "content": [{"type": "output_text", "text": "synthetic text"}]}
        result = classify(response([item]))
        self.assertEqual(result.code, "MODEL_CHOSE_MESSAGE_NO_TOOL")
        self.assertEqual(result.item_types, ("message",))
        self.assertEqual(result.accepted_items, ())
        self.assertIsNone(result.accepted_call)

    def test_optional_function_fields_and_ambiguity(self):
        self.assertEqual(classify(response([call()])).code, "FUNCTION_CALL_ACCEPTED")
        for field in ("id", "namespace", "status"):
            with self.subTest(field=field):
                item = call()
                item.pop(field)
                result = classify(response([item]))
                self.assertEqual(result.code, "FUNCTION_CALL_ACCEPTED")
                if field != "status":
                    self.assertFalse(result.safe_metadata()[field + "_present"])
                if field == "namespace":
                    self.assertEqual(classify(response([item]), sole_pinned_tool=False).code,
                                     "FUNCTION_CALL_SHAPE_MISMATCH")

    def test_reasoning_replay_requires_actual_opaque_content(self):
        reasoning = {"type": "reasoning", "id": "reason-1", "status": "completed",
                     "summary": [], "encrypted_content": OPAQUE}
        result = classify(response([reasoning, call()]))
        self.assertEqual(result.code, "FUNCTION_CALL_ACCEPTED")
        self.assertEqual(result.item_types, ("reasoning", "function_call"))
        self.assertEqual(result.accepted_items[0]["encrypted_content"], OPAQUE)
        missing = deepcopy(reasoning)
        missing.pop("encrypted_content")
        self.assertEqual(classify(response([missing, call()])).code,
                         "REASONING_REPLAY_UNSUPPORTED")

    def test_invalid_call_classes(self):
        fixtures = (
            (call(namespace="other"), "FUNCTION_CALL_SHAPE_MISMATCH"),
            (call(name="other"), "FUNCTION_CALL_SHAPE_MISMATCH"),
            (call(id=""), "FUNCTION_CALL_SHAPE_MISMATCH"),
            (call(call_id=""), "FUNCTION_CALL_SHAPE_MISMATCH"),
            (call(call_id="fc-1"), "FUNCTION_CALL_SHAPE_MISMATCH"),
            (call(arguments="{bad"), "FUNCTION_CALL_SHAPE_MISMATCH"),
            (call(arguments='{"name":"synthetic-probe","name":"synthetic-probe"}'),
             "FUNCTION_CALL_SHAPE_MISMATCH"),
            (call(arguments=json.dumps({**ARGUMENTS, "extra": "x"})),
             "FUNCTION_CALL_SHAPE_MISMATCH"),
            (call(arguments=json.dumps({**ARGUMENTS, "file_path": "other"})),
             "FUNCTION_CALL_SHAPE_MISMATCH"),
            (call(status="incomplete"), "FUNCTION_CALL_SHAPE_MISMATCH"),
        )
        for item, expected in fixtures:
            with self.subTest(item=item):
                self.assertEqual(classify(response([item])).code, expected)
        missing = call()
        missing.pop("call_id")
        self.assertEqual(classify(response([missing])).code, "FUNCTION_CALL_SHAPE_MISMATCH")

    def test_invalid_output_and_terminal_classes(self):
        message = {"type": "message", "id": "msg-1", "role": "assistant",
                   "status": "completed", "content": [{"type": "output_text", "text": "x"}]}
        cases = (
            (response([call(), deepcopy(call())]), "MULTIPLE_CALLS_UNSUPPORTED"),
            (response([message, call()]), "UNSUPPORTED_OUTPUT_ITEMS"),
            (response([{"type": "tool_search_call"}]), "UNSUPPORTED_OUTPUT_ITEMS"),
            (response([], status="incomplete"), "PROVIDER_FAILED_OR_INCOMPLETE"),
            (response([], status="failed"), "PROVIDER_FAILED_OR_INCOMPLETE"),
            (response([call()], status="in_progress"), "MODEL_OR_TERMINAL_MISMATCH"),
            (response([call()], model="other"), "MODEL_OR_TERMINAL_MISMATCH"),
        )
        for value, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(classify(value).code, expected)
        self.assertEqual(classify(response([call()]), expected_response_id="other").code,
                         "MODEL_OR_TERMINAL_MISMATCH")

    def test_empty_missing_none_and_typed_item_mismatch_are_distinct(self):
        self.assertEqual(classify(response([])).code, "COMPLETED_EMPTY_OUTPUT")
        missing = response([call()])
        missing.pop("output")
        self.assertEqual(classify(missing).code, "STREAM_TERMINAL_OUTPUT_MISMATCH")
        self.assertEqual(classify({**missing, "output": None}).code,
                         "STREAM_TERMINAL_OUTPUT_MISMATCH")
        self.assertEqual(classify({**missing, "output": "bad"}).code,
                         "UNSUPPORTED_OUTPUT_ITEMS")
        positive = [(0, call())]
        self.assertEqual(stream_output_telemetry(response([]), [], positive)["structural_match"],
                         "MISMATCH")
        self.assertEqual(stream_output_telemetry(missing, [], positive)["structural_match"],
                         "MISMATCH")
        self.assertEqual(stream_output_telemetry(response([call()]), [], positive)["structural_match"],
                         "MATCH")
        changed = call(call_id="different")
        self.assertEqual(stream_output_telemetry(response([call()]), [], [(0, changed)])["structural_match"],
                         "MISMATCH")

    def test_diagnostics_only_expose_whitelisted_fields(self):
        secret = "SYNTHETIC_SECRET_SHOULD_NOT_APPEAR"
        item = call(arguments=json.dumps({**ARGUMENTS, "secret": secret}))
        result = classify(response([item]))
        metadata = result.safe_metadata()
        self.assertEqual(metadata["code"], "FUNCTION_CALL_SHAPE_MISMATCH")
        self.assertEqual(metadata["first_failing_check"], "FUNCTION_CALL_SHAPE_MISMATCH")
        rendered = json.dumps(metadata) + repr(result)
        self.assertNotIn(secret, rendered)
        self.assertNotIn("call-1", rendered)
        self.assertNotIn(OPAQUE, rendered)
        self.assertEqual(set(metadata), {
            "code", "response_status", "model_match", "item_count", "item_types",
            "function_call_count", "namespace_present", "id_present",
            "call_id_present_valid", "arguments_json_valid", "allowed_tool_identity_match",
            "reasoning_encrypted_present", "first_failing_check",
        })

    def test_sdk_typed_sse_over_mocktransport_without_content_type(self):
        payload = response([call()])
        sse = "".join((
            "event: response.created\ndata: " + json.dumps({"type": "response.created", "response": {
                "id": "resp-1", "status": "in_progress", "model": MODEL, "output": []}}) + "\n\n",
            "event: response.output_item.added\ndata: " + json.dumps({
                "type": "response.output_item.added", "output_index": 0,
                "item": call(status="in_progress", arguments=""),
                "sequence_number": 1}) + "\n\n",
            "event: response.output_item.done\ndata: " + json.dumps({
                "type": "response.output_item.done", "output_index": 0, "item": call(),
                "sequence_number": 2}) + "\n\n",
            "event: response.completed\ndata: " + json.dumps({"type": "response.completed",
                                                           "response": payload}) + "\n\n",
        ))
        requests = []
        def handler(request):
            requests.append(request)
            return httpx.Response(200, content=sse)
        with (patch.object(socket.socket, "connect", side_effect=AssertionError("NETWORK_FORBIDDEN")),
              patch.object(socket.socket, "connect_ex", side_effect=AssertionError("NETWORK_FORBIDDEN")),
              patch("socket.create_connection", side_effect=AssertionError("NETWORK_FORBIDDEN"))):
            http_client = httpx.Client(transport=httpx.MockTransport(handler), trust_env=False,
                                       follow_redirects=False)
            client = OpenAI(api_key="SYNTHETIC_INVALID_BEARER", base_url="https://offline.invalid/v1",
                            max_retries=0, http_client=http_client)
            try:
                events = client.responses.create(model=MODEL, input=[{"role": "user", "content": "synthetic"}],
                                                 store=False, stream=True)
                parsed = list(events)
            finally:
                client.close()
        self.assertEqual(len(requests), 1)
        completed = [event.response for event in parsed if event.type == "response.completed"]
        done = [(event.output_index, event.item) for event in parsed
                if event.type == "response.output_item.done"]
        added = [(event.output_index, event.item) for event in parsed
                 if event.type == "response.output_item.added"]
        self.assertEqual(len(completed), 1)
        self.assertEqual(classify(completed[0]).code, "FUNCTION_CALL_ACCEPTED")
        telemetry = stream_output_telemetry(completed[0], added, done)
        self.assertEqual((telemetry["added_count"], telemetry["done_count"],
                          telemetry["terminal_types"], telemetry["structural_match"]),
                         (1, 1, ["function_call"], "MATCH"))

    def test_sdk_accumulator_does_not_fill_empty_terminal_from_done_item(self):
        def frame(kind, payload):
            return "event: " + kind + "\ndata: " + json.dumps(payload) + "\n\n"
        created = {"type": "response.created", "sequence_number": 1, "response": {
            "id": "resp-1", "status": "in_progress", "model": MODEL, "output": []}}
        added = {"type": "response.output_item.added", "sequence_number": 2,
                 "output_index": 0, "item": call(status="in_progress", arguments="")}
        done = {"type": "response.output_item.done", "sequence_number": 3,
                "output_index": 0, "item": call()}
        terminal = {"type": "response.completed", "sequence_number": 4,
                    "response": response([])}
        sse = "".join(frame(value["type"], value) for value in (created, added, done, terminal))
        requests = []
        def handler(request):
            requests.append(request)
            return httpx.Response(200, content=sse)
        with (patch.object(socket.socket, "connect", side_effect=AssertionError("NETWORK_FORBIDDEN")),
              patch.object(socket.socket, "connect_ex", side_effect=AssertionError("NETWORK_FORBIDDEN")),
              patch("socket.create_connection", side_effect=AssertionError("NETWORK_FORBIDDEN"))):
            http_client = httpx.Client(transport=httpx.MockTransport(handler), trust_env=False,
                                       follow_redirects=False)
            client = OpenAI(api_key="SYNTHETIC_INVALID_BEARER", base_url="https://offline.invalid/v1",
                            max_retries=0, http_client=http_client)
            try:
                raw_events = list(client.responses.create(
                    model=MODEL, input=[{"role": "user", "content": "synthetic"}],
                    store=False, stream=True))
                with client.responses.stream(
                    model=MODEL, input=[{"role": "user", "content": "synthetic"}],
                    store=False) as official_stream:
                    accumulated = official_stream.get_final_response()
            finally:
                client.close()
        self.assertEqual(len(requests), 2)
        typed_terminal = next(event.response for event in raw_events if event.type == "response.completed")
        self.assertEqual(typed_terminal.output, [])
        self.assertEqual(accumulated.output, [])
        mode, view = reconcile_synthetic_stream(
            typed_terminal, raw_events, expected_model=MODEL,
            expected_response_id="resp-1", first_tool_request=True)
        self.assertEqual(mode, "SYNTHETIC_STREAM_RECONCILED")
        self.assertEqual(classify(view).code, "FUNCTION_CALL_ACCEPTED")
        self.assertEqual(typed_terminal.output, [])
        self.assertEqual(reconcile_synthetic_stream(
            typed_terminal, raw_events, expected_model=MODEL,
            expected_response_id="resp-1", first_tool_request=False), ("NONE", None))


if __name__ == "__main__":
    unittest.main()
