"""Loopback-only, authenticated Hermes live demo for one generated E2 study.

This service accepts only identifier-free E2 decisions. It never starts OAuth,
accepts a patient record, or writes a clinical Hermes assessment.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import stat
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from pydantic import ValidationError

from hermes.app.e2_demo_input import E2DemoInput
from hermes.app.local_runtime import _run_live_parent
from hermes.app.workup_demo import propose


MAX_BODY = 16_384
DISPLAY_MARKER = "SYNTHETIC — DEMO ONLY — NOT FOR CLINICAL USE"


def read_channel_token(path: Path) -> str:
    info = os.lstat(path)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o600 or not 32 <= info.st_size <= 128):
        raise ValueError("DEMO_CHANNEL_FILE_UNSAFE")
    token = path.read_text(encoding="ascii").strip()
    if len(token) != 64 or any(char not in "0123456789abcdef" for char in token):
        raise ValueError("DEMO_CHANNEL_FILE_INVALID")
    return token


class DemoServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port: int, token: str) -> None:
        super().__init__(("127.0.0.1", port), DemoHandler)
        self.channel_token = token
        self.run_lock = threading.Lock()
        self.completed: dict[str, tuple[str, dict[str, object]]] = {}


class DemoHandler(BaseHTTPRequestHandler):
    server: DemoServer

    def log_message(self, _format: str, *_args: object) -> None:
        # Never log headers, identifiers, model output or request bodies.
        return

    def send_json(self, status: int, value: dict[str, object]) -> None:
        raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def authorized(self) -> bool:
        supplied = self.headers.get("Authorization", "")
        expected = "Bearer " + self.server.channel_token
        return (self.headers.get("Origin") is None
                and hmac.compare_digest(supplied, expected))

    def do_GET(self) -> None:
        if self.path != "/health" or not self.authorized():
            self.send_json(404, {"code": "NOT_FOUND"})
            return
        self.send_json(200, {"code": "HERMES_DEMO_SERVICE_READY", "mode": "SYNTHETIC_ONLY"})

    def do_POST(self) -> None:
        if self.path != "/v1/demo/e2" or not self.authorized():
            self.send_json(404, {"code": "NOT_FOUND"})
            return
        if self.headers.get("Content-Type", "").split(";", 1)[0].lower() != "application/json":
            self.send_json(415, {"code": "JSON_REQUIRED"})
            return
        try:
            length = int(self.headers.get("Content-Length", ""))
            if not 0 < length <= MAX_BODY:
                raise ValueError
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError
            demo = E2DemoInput.model_validate_json(raw)
            key = self.headers.get("Idempotency-Key", "")
            if len(key) != 36 or any(char not in "0123456789abcdef-" for char in key):
                raise ValueError
        except (ValueError, ValidationError):
            self.send_json(422, {"code": "SYNTHETIC_E2_INPUT_INVALID"})
            return
        digest = hashlib.sha256(raw).hexdigest()
        if not self.server.run_lock.acquire(blocking=False):
            self.send_json(409, {"code": "HERMES_DEMO_BUSY"})
            return
        try:
            previous = self.server.completed.get(key)
            if previous is not None:
                if previous[0] != digest:
                    self.send_json(409, {"code": "IDEMPOTENCY_CONFLICT"})
                else:
                    self.send_json(200, previous[1])
                return
            try:
                exit_code, summary = _run_live_parent(demo.model_dump(mode="json"))
                verified = (exit_code == 0 and summary.get("code") ==
                            "LIVE_SYNTHETIC_HERMES_TOOL_ROUND_TRIP_VERIFIED"
                            and summary.get("provenance") == "LIVE_SYNTHETIC"
                            and summary.get("live_posts") == 2
                            and summary.get("completed_events") == 2
                            and summary.get("native_skill_view_calls") == 1
                            and summary.get("wire_guard_receipts") == 2
                            and isinstance(summary.get("demo_message"), str)
                            and bool(summary["demo_message"]))
                value: dict[str, object] = {
                    "status": "VERIFIED" if verified else "BLOCKED",
                    "code": summary.get("code", "HERMES_DEMO_UNAVAILABLE"),
                    "display_marker": DISPLAY_MARKER,
                    "model": "gpt-6.1-sol",
                    "message": summary["demo_message"] if verified else "",
                    "input_sha256": demo.digest(),
                    "responses_posts": summary.get("live_posts") if type(summary.get("live_posts")) is int else None,
                    "completed_events": summary.get("completed_events") if type(summary.get("completed_events")) is int else None,
                    "native_skill_view_calls": summary.get("native_skill_view_calls", 0),
                    "wire_guard_receipts": summary.get("wire_guard_receipts", 0),
                    "clinical_use_allowed": False,
                }
                if verified:
                    value["round_number"] = demo.round_number
                    if demo.round_number == 1:
                        value["workup_proposal"] = propose(demo)
            except Exception:
                value = {"status": "BLOCKED", "code": "HERMES_DEMO_LOCAL_ERROR",
                         "display_marker": DISPLAY_MARKER, "clinical_use_allowed": False,
                         "input_sha256": demo.digest(), "message": "",
                         "responses_posts": None, "completed_events": None,
                         "native_skill_view_calls": 0, "wire_guard_receipts": 0}
            if len(self.server.completed) >= 16:
                self.server.completed.pop(next(iter(self.server.completed)))
            self.server.completed[key] = (digest, value)
            self.send_json(200, value)
        finally:
            self.server.run_lock.release()


def main() -> None:
    parser = argparse.ArgumentParser(description="Hermes loopback synthetic E2 demo service")
    parser.add_argument("--port", type=int, default=18762)
    parser.add_argument("--token-file", type=Path, required=True)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        raise SystemExit("DEMO_PORT_INVALID")
    token = read_channel_token(args.token_file)
    with DemoServer(args.port, token) as server:
        print(json.dumps({"code": "HERMES_DEMO_LOOPBACK_READY", "port": args.port}), flush=True)
        server.serve_forever(poll_interval=0.2)


if __name__ == "__main__":
    main()
