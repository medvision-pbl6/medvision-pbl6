"""Synthetic pinned Hermes Agent runner for a local Mac.

Offline mode uses an in-memory Responses transport. Live mode is a separate
owner-controlled synthetic profile with an OAuth grant held only in memory.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

from hermes.native_overlay.apply import COMMIT, ORIGINAL, apply
from hermes.app.llm.live_ledger import AttemptLedger, LedgerError


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / ".runtime/hermes-agent-upstream"
FROZEN = ROOT / ".hermes/skills"
SKILL = "medvision-evidence-fusion"
REFERENCE = "references/NO_FINDING_POLICY.md"
SKILL_SHA = "74b10336892a3a1c21b032fa056ce72174758902e1ba49c1c8cf5787fb3b4ef9"
REFERENCE_SHA = "8f7ef38de42cb9328e93d610e91584413815b6a0be9430a4bd02dd145dae8fb4"
SYNTHETIC_SKILL = "medvision-synthetic-probe"
SYNTHETIC_REFERENCE = "references/SYNTHETIC_ONLY.txt"
SYNTHETIC_SKILL_TEXT = ("---\nname: medvision-synthetic-probe\n"
                        "description: Local synthetic function-call exercise.\n---\n\n"
                        "# Synthetic probe\nRead references/SYNTHETIC_ONLY.txt with skill_view.\n"
                        "This file contains no clinical or patient information.\n")
SYNTHETIC_REFERENCE_TEXT = "SYNTHETIC_REFERENCE=BLUE_WHALE\n"
TMP_PREFIX = "medvision-hermes-local-"
SCENARIOS = (
    "success", "message-no-tool", "message-terminal-empty", "wrong-tool", "malformed-tool", "reasoning-unreplayable",
    "empty-output", "done-terminal-empty", "both-terminal-empty", "done-terminal-missing", "reasoning-valid",
    "reasoning-terminal-empty",
    "done-terminal-none", "done-terminal-wrong-type", "done-missing",
    "done-id-conflict", "done-index-conflict", "done-sequence-conflict",
    "done-args-conflict", "done-args-truncated", "done-duplicate-terminal",
    "done-terminal-nonempty-conflict", "reasoning-done-order-conflict",
    "second-terminal-empty", "second-terminal-empty-with-text-events",
    "second-text-delta-conflict",
    "missing-terminal", "response-failed", "response-incomplete", "wrong-call-id",
    "stale-turn", "transport-failure", "timeout",
)
EXIT_READY = 2
EXIT_UNSUPPORTED = 3
EXIT_REJECTED = 4
EXIT_INTERNAL = 5
# The first live attempt lost its child summary. Keep the public CLI closed until
# an owner-approved task can re-establish the actual post/completion counts.
LIVE_SYNTHETIC_PAUSED = True
_LIVE_RESULT_CODES = {
    "LIVE_SYNTHETIC_HERMES_TOOL_ROUND_TRIP_VERIFIED", "LIVE_AGENT_REJECTED",
    "MODEL_CHOSE_MESSAGE_NO_TOOL", "FUNCTION_CALL_SHAPE_MISMATCH",
    "REASONING_REPLAY_UNSUPPORTED", "UNSUPPORTED_OUTPUT_ITEMS",
    "MULTIPLE_CALLS_UNSUPPORTED", "MODEL_OR_TERMINAL_MISMATCH",
    "PROVIDER_FAILED_OR_INCOMPLETE", "SIWC_TERMINAL_MISSING",
    "SIWC_RESPONSE_FAILED", "SIWC_TRANSPORT_FAILED",
    "SIWC_USAGE_LIMIT_EXCEEDED",
    "COMPLETED_EMPTY_OUTPUT", "STREAM_TERMINAL_OUTPUT_MISMATCH",
}
_LIVE_CLASSIFIER_CODES = _LIVE_RESULT_CODES | {"FUNCTION_CALL_ACCEPTED", "UNOBSERVED"}


class LocalError(Exception):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _summary(code: str, *, elapsed_ms: int = 0, completed: bool = False,
             fake_posts: int = 0, native_calls: int = 0, receipts: int = 0,
             guard: str = "UNOBSERVED", scenario: str = "", agent_completed: bool = False,
             fake_completed: int = 0) -> dict[str, object]:
    return {
        "mode": "offline", "scenario": scenario, "code": code,
        "completed": completed, "fake_responses_posts": fake_posts,
        "agent_completed": agent_completed, "fake_completed_events": fake_completed,
        "native_skill_view_calls": native_calls, "wire_guard_receipts": receipts,
        "guard_decision": guard, "elapsed_ms": elapsed_ms,
        "provenance": "OFFLINE_MOCK",
    }


def _private_temp_root() -> Path:
    preferred = Path("/private/tmp")
    root = preferred if preferred.is_dir() and not preferred.is_symlink() else Path(tempfile.gettempdir())
    if not root.is_dir() or root.is_symlink():
        raise LocalError("TEMP_ROOT_UNSAFE")
    return root


def _stale_temp_check(root: Path) -> None:
    for candidate in root.glob(TMP_PREFIX + "*"):
        if candidate.is_symlink():
            raise LocalError("STALE_TEMP_SYMLINK")
        if candidate.is_dir() and candidate.stat().st_uid == os.getuid():
            raise LocalError("STALE_TEMP_DIR")


def _readiness() -> None:
    if sys.version_info[:2] != (3, 11):
        raise LocalError("PYTHON_311_REQUIRED")
    try:
        import httpx
        import openai
    except ImportError:
        raise LocalError("SDK_DEPENDENCY_MISSING") from None
    if openai.__version__ != "2.24.0" or httpx.__version__ != "0.28.1":
        raise LocalError("SDK_PIN_MISMATCH")
    if SOURCE.is_symlink() or FROZEN.is_symlink() or not SOURCE.is_dir() or not FROZEN.is_dir():
        raise LocalError("PINNED_ROOT_INVALID")
    git = subprocess.run(["git", "-C", str(SOURCE), "rev-parse", "HEAD"],
                         capture_output=True, text=True, timeout=10, check=False)
    if git.returncode or git.stdout.strip() != COMMIT:
        raise LocalError("PINNED_COMMIT_MISMATCH")
    for name, digest in ORIGINAL.items():
        path = SOURCE / name
        if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise LocalError("PINNED_SOURCE_BYTES_MISMATCH")
    for name, digest in (("SKILL.md", SKILL_SHA), (REFERENCE, REFERENCE_SHA)):
        path = FROZEN / SKILL / name
        if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise LocalError("FROZEN_FIXTURE_BYTES_MISMATCH")
    _stale_temp_check(_private_temp_root())


def _prepare_copy(base: Path) -> Path:
    target = base / "pinned"
    target.mkdir(mode=0o700)
    archive = subprocess.Popen(["git", "-C", str(SOURCE), "archive", COMMIT],
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        assert archive.stdout is not None
        with tarfile.open(fileobj=archive.stdout, mode="r|") as tar:
            tar.extractall(target, filter="data")
        if archive.wait(timeout=20):
            raise LocalError("PINNED_ARCHIVE_FAILED")
        apply(SOURCE, target)
    except Exception:
        archive.kill()
        archive.wait()
        raise
    finally:
        if archive.stdout is not None:
            archive.stdout.close()
    return target


def _child_environment(base: Path, pinned: Path) -> dict[str, str]:
    home = base / "home"
    home.mkdir(mode=0o700)
    return {
        "PATH": "/usr/bin:/bin", "HOME": str(home), "HERMES_HOME": str(home),
        "PYTHONPATH": str(pinned) + os.pathsep + str(ROOT),
        "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1",
    }


def _create_synthetic_fixture(base: Path) -> Path:
    root = base / "synthetic-skills"
    reference = root / SYNTHETIC_SKILL / "references"
    reference.mkdir(parents=True, mode=0o700)
    (root / SYNTHETIC_SKILL / "SKILL.md").write_text(SYNTHETIC_SKILL_TEXT, encoding="utf-8")
    (reference / "SYNTHETIC_ONLY.txt").write_text(SYNTHETIC_REFERENCE_TEXT, encoding="utf-8")
    return root


def _run_parent(scenario: str, doctor: bool) -> tuple[int, dict[str, object]]:
    started = time.monotonic()
    try:
        _readiness()
        with tempfile.TemporaryDirectory(prefix=TMP_PREFIX, dir=_private_temp_root()) as name:
            base = Path(name)
            os.chmod(base, 0o700)
            pinned = _prepare_copy(base)
            if doctor:
                return 0, {"mode": "doctor", "code": "READY_OFFLINE", "python": "3.11",
                           "sdk": "2.24.0", "pin": COMMIT, "overlay": "VERIFIED_COPY",
                           "frozen_skill": SKILL, "live_synthetic": "PAUSED_UNOBSERVED_RESULT"}
            child = subprocess.run(
                [sys.executable, "-m", "hermes.app.local_runtime", "_worker", scenario,
                 str(pinned), str(FROZEN)],
                cwd=base, env=_child_environment(base, pinned), capture_output=True,
                text=True, timeout=50, check=False,
            )
            if child.returncode not in (0, EXIT_REJECTED) or not child.stdout:
                raise LocalError("AGENT_CHILD_FAILED")
            try:
                value = json.loads(child.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                raise LocalError("AGENT_SUMMARY_INVALID") from None
            if not isinstance(value, dict) or value.get("provenance") != "OFFLINE_MOCK":
                raise LocalError("AGENT_SUMMARY_INVALID")
            return child.returncode, value
    except subprocess.TimeoutExpired:
        code = "AGENT_WALL_TIMEOUT"
        exit_code = EXIT_REJECTED
    except LocalError as error:
        code = error.code
        exit_code = EXIT_INTERNAL if code in {"AGENT_CHILD_FAILED", "AGENT_SUMMARY_INVALID"} else EXIT_READY
    except (OSError, ValueError, RuntimeError):
        code = "LOCAL_RUNTIME_ERROR"
        exit_code = EXIT_INTERNAL
    return exit_code, (_summary(code, scenario=scenario, elapsed_ms=int((time.monotonic() - started) * 1000))
                        if not doctor else {"mode": "doctor", "code": code})


def _validated_live_child(child: subprocess.CompletedProcess[str],
                          ledger: AttemptLedger, expected_oauth: int = 1,
                          e2_demo: bool = False) -> dict[str, object] | None:
    """Accept only the controlled summary from the one synthetic child."""
    try:
        from hermes.app.llm.live_ledger import valid_telemetry
        value = json.loads(child.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError, AttributeError):
        return None
    allowed = {"mode", "code", "provenance", "oauth_authorize_attempts",
               "model_catalog_gets", "live_posts", "fake_responses_posts",
               "native_skill_view_calls", "wire_guard_receipts", "completed_events",
               "agent_completed", "classifier_code", "first_failing_check",
               "output_item_kinds", "output_telemetry", "second_output_telemetry",
               "run_id", "epoch", "ledger_revision", "ledger_digest"}
    if e2_demo:
        allowed.add("demo_message")
    if (not isinstance(value, dict) or not set(value).issubset(allowed)
            or set(value) != allowed
            or value.get("mode") != "live-synthetic"
            or value.get("provenance") not in {"LIVE_SYNTHETIC", "LIVE_REJECTED"}
            or child.returncode not in (0, EXIT_REJECTED)
            or value.get("run_id") != ledger.run_id
            or type(value.get("epoch")) is not int or value["epoch"] != ledger.epoch
            or type(value.get("ledger_revision")) is not int
            or not isinstance(value.get("ledger_digest"), str)
            or len(value["ledger_digest"]) != 64
            or type(value.get("live_posts")) is not int
            or not 0 <= value["live_posts"] <= 2
            or value.get("fake_responses_posts") != 0
            or value.get("oauth_authorize_attempts") != expected_oauth
            or value.get("model_catalog_gets") != 1
            or type(value.get("wire_guard_receipts")) is not int
            or not 0 <= value["wire_guard_receipts"] <= 2
            or type(value.get("native_skill_view_calls")) is not int
            or not 0 <= value["native_skill_view_calls"] <= 1
            or type(value.get("completed_events")) is not int
            or not 0 <= value["completed_events"] <= 2
            or type(value.get("agent_completed")) is not bool
            or not isinstance(value.get("code"), str)
            or value["code"] not in _LIVE_RESULT_CODES
            or not isinstance(value.get("classifier_code"), str)
            or value["classifier_code"] not in _LIVE_CLASSIFIER_CODES
            or value.get("first_failing_check") not in (_LIVE_CLASSIFIER_CODES | {"NONE"})
            or (value.get("output_telemetry") is not None and
                not valid_telemetry(value["output_telemetry"]))
            or (value.get("second_output_telemetry") is not None and
                not valid_telemetry(value["second_output_telemetry"]))
            or not isinstance(value.get("output_item_kinds"), list)
            or len(value["output_item_kinds"]) > 8
            or any(not isinstance(kind, str)
                   or kind not in {"message", "reasoning", "function_call", "other"}
                   for kind in value["output_item_kinds"])
            or (e2_demo and (not isinstance(value.get("demo_message"), str)
                             or len(value["demo_message"]) > 2400))):
        return None
    return value


def _unknown_live(ledger: AttemptLedger | None, reason: str,
                  child_code: str | None = None) -> tuple[int, dict[str, object]]:
    try:
        counts = ledger.counts() if ledger is not None else None
        snapshot = ledger.snapshot() if ledger is not None else None
    except (LedgerError, OSError, ValueError):
        counts = None
        snapshot = None
    if child_code == "SIWC_USAGE_LIMIT_EXCEEDED":
        return EXIT_UNSUPPORTED, {
            "mode": "live-synthetic", "code": "SIWC_USAGE_LIMIT_EXCEEDED",
            "reason": "OPENAI_SUBSCRIPTION_USAGE_LIMIT_EXCEEDED",
            "provenance": "UNOBSERVED", "run_id": ledger.run_id if ledger is not None else "UNKNOWN",
            "live_posts": counts["attempted"] if counts else 0,
            "live_attempted_posts": counts["attempted"] if counts else 0,
            "completed_events": counts["completed"] if counts else 0,
            "native_skill_view_calls": counts["tool_result_accepted"] if counts else 0,
            "wire_guard_receipts": counts["armed"] if counts else 0,
            "last_local_event": snapshot["events"][-1]["kind"] if snapshot else "UNKNOWN",
            "child_code": child_code,
            "provider_received_or_billed": "FALSE_RATE_LIMITED",
        }
    return EXIT_UNSUPPORTED, {
        "mode": "live-synthetic", "code": "LIVE_RESULT_UNKNOWN", "reason": reason,
        "provenance": "UNOBSERVED", "run_id": ledger.run_id if ledger is not None else "UNKNOWN",
        "live_attempted_posts": counts["attempted"] if counts else "UNKNOWN",
        "completed_events": counts["completed"] if counts else "UNKNOWN",
        "native_skill_view_calls": counts["tool_result_accepted"] if counts else "UNKNOWN",
        "wire_guard_receipts": counts["armed"] if counts else "UNKNOWN",
        "last_local_event": snapshot["events"][-1]["kind"] if snapshot else "UNKNOWN",
        "child_code": child_code if child_code in _LIVE_RESULT_CODES else "UNKNOWN",
        "provider_received_or_billed": "UNKNOWN",
    }


def _reconcile_live_child(child: subprocess.CompletedProcess[str],
                          ledger: AttemptLedger, expected_oauth: int = 1,
                          e2_demo: bool = False) -> tuple[int, dict[str, object]]:
    try:
        snapshot = ledger.snapshot()
        counts = ledger.counts()
    except (LedgerError, OSError, ValueError):
        return _unknown_live(ledger, "LEDGER_INVALID")
    value = _validated_live_child(child, ledger, expected_oauth, e2_demo)
    if value is None:
        return _unknown_live(ledger, "CHILD_SUMMARY_INVALID")
    kinds = [event["kind"] for event in snapshot["events"]]
    if (value["ledger_revision"] != snapshot["revision"]
            or value["ledger_digest"] != snapshot["digest"]
            or value["live_posts"] != counts["attempted"]
            or value["completed_events"] != counts["completed"]
            or value["wire_guard_receipts"] != counts["armed"]
            or value["native_skill_view_calls"] != counts["tool_result_accepted"]):
        return _unknown_live(ledger, "COUNTERS_MISMATCH")
    first_completed = next((event for event in snapshot["events"]
                            if event["kind"] == "POST_1_COMPLETED"), None)
    if value["output_telemetry"] != (first_completed.get("telemetry") if first_completed else None):
        return _unknown_live(ledger, "TELEMETRY_MISMATCH")
    second_completed = next((event for event in snapshot["events"]
                             if event["kind"] == "POST_2_COMPLETED"), None)
    if value["second_output_telemetry"] != (second_completed.get("telemetry") if second_completed else None):
        return _unknown_live(ledger, "TELEMETRY_MISMATCH")
    full = ["RUN_STARTED", "POST_1_ARMED", "POST_1_ATTEMPTED", "POST_1_COMPLETED",
            "FUNCTION_CALL_ACCEPTED", "TOOL_DISPATCH_ENTERED", "TOOL_RESULT_ACCEPTED",
            "POST_2_ARMED", "POST_2_ATTEMPTED", "POST_2_COMPLETED", "TURN_COMPLETED"]
    if (child.returncode == 0 and value["provenance"] == "LIVE_SYNTHETIC"
            and value["code"] == "LIVE_SYNTHETIC_HERMES_TOOL_ROUND_TRIP_VERIFIED"
            and value["classifier_code"] == "FUNCTION_CALL_ACCEPTED"
            and value["agent_completed"] is True and kinds == full):
        try:
            ledger.remove()
        except (LedgerError, OSError):
            return _unknown_live(ledger, "LEDGER_CLEANUP_FAILED")
        return 0, value
    classified_rejections = {
        "MODEL_CHOSE_MESSAGE_NO_TOOL", "FUNCTION_CALL_SHAPE_MISMATCH",
        "REASONING_REPLAY_UNSUPPORTED", "UNSUPPORTED_OUTPUT_ITEMS",
        "MULTIPLE_CALLS_UNSUPPORTED", "MODEL_OR_TERMINAL_MISMATCH",
        "PROVIDER_FAILED_OR_INCOMPLETE", "COMPLETED_EMPTY_OUTPUT",
        "STREAM_TERMINAL_OUTPUT_MISMATCH",
    }
    if (child.returncode == EXIT_REJECTED and value["provenance"] == "LIVE_REJECTED"
            and value["code"] in classified_rejections
            and value["classifier_code"] == value["code"]
            and value["agent_completed"] is False
            and kinds == full[:4] + ["CLASSIFIER_REJECTED"]
            and snapshot["events"][-1].get("code") == value["code"]):
        try:
            ledger.remove()
        except (LedgerError, OSError):
            return _unknown_live(ledger, "LEDGER_CLEANUP_FAILED")
        return EXIT_REJECTED, value
    if (child.returncode == EXIT_REJECTED and value["provenance"] == "LIVE_REJECTED"
            and value["code"] == "SIWC_RESPONSE_FAILED" and value["agent_completed"] is False
            and kinds in (full[:3] + ["POST_1_FAILED"],
                          full[:3] + ["POST_1_INCOMPLETE"])):
        try:
            ledger.remove()
        except (LedgerError, OSError):
            return _unknown_live(ledger, "LEDGER_CLEANUP_FAILED")
        return EXIT_REJECTED, value
    return _unknown_live(ledger, "INCOMPLETE_OR_INCONSISTENT_TURN", value["code"])


def _run_live_parent(e2_demo_input: object | None = None) -> tuple[int, dict[str, object]]:
    """Run one guarded turn; the web path requires a saved session and no OAuth UI."""
    import httpx
    from hermes.app.llm.siwc_local_oauth import (OAuthStop, authorize_once,
        authorize_persistent, load_registration, verify_model_catalog)
    from hermes.app.llm.siwc_session import SessionStore, acquire_grant
    from hermes.app.e2_demo_input import E2DemoInput
    progress: dict[str, int] = {}
    ledger: AttemptLedger | None = None
    demo = E2DemoInput.model_validate(e2_demo_input) if e2_demo_input is not None else None

    def stopped(code: str, *, oauth: int = 0, catalog: int = 0,
                posts: int | str = 0) -> tuple[int, dict[str, object]]:
        return EXIT_UNSUPPORTED, {"mode": "live-synthetic", "code": code,
                                  "provenance": "UNOBSERVED" if posts == "UNKNOWN" else "NOT_RUN",
                                  "oauth_authorize_attempts": oauth,
                                  "model_catalog_gets": catalog, "live_posts": posts,
                                  "native_skill_view_calls": 0, "wire_guard_receipts": 0}

    try:
        _readiness()
        registration = load_registration()
        store = SessionStore(registration)
        if demo is None and not sys.stdin.isatty():
            return stopped("LIVE_INTERACTIVE_TTY_REQUIRED")
        with tempfile.TemporaryDirectory(prefix=TMP_PREFIX, dir=_private_temp_root()) as name:
            base = Path(name)
            os.chmod(base, 0o700)
            pinned = _prepare_copy(base)
            frozen = FROZEN if demo is not None else _create_synthetic_fixture(base)
            saved = store.read_optional()
            grant = None
            if saved is not None and saved.state == "CONNECTED":
                try:
                    with httpx.Client(transport=httpx.HTTPTransport(retries=0, trust_env=False),
                                      trust_env=False, follow_redirects=False,
                                      timeout=httpx.Timeout(10, connect=3)) as client:
                        grant = acquire_grant(store, client)
                        verify_model_catalog(client, grant.bearer, progress)
                    session_code = "SAVED_SESSION_REUSED"
                except OAuthStop as error:
                    if error.code != "SIWC_REAUTH_REQUIRED":
                        raise
            if grant is None:
                if demo is not None:
                    return stopped("SIWC_REAUTH_REQUIRED")
                print(json.dumps({"mode": "live-synthetic", "code": "WAITING_FOR_OPEN",
                                  "model": "gpt-6.1-sol", "maximum_posts": 2,
                                  "input": "SYNTHETIC_ONLY", "registration": "REUSED"}), flush=True)
                if input("Type OPEN to open SIWC browser: ").strip() != "OPEN":
                    return stopped("LIVE_NOT_RUN_OWNER_OPEN_REQUIRED")
                grant = (authorize_persistent(registration, store, progress)
                         if saved is not None else authorize_once(registration, progress))
                session_code = "RETURNING_SIGN_IN"
            if demo is None:
                print(json.dumps({"mode": "live-synthetic", "code": "WAITING_FOR_RUN",
                              "model": "gpt-6.1-sol", "maximum_posts": 2,
                              "input": "SYNTHETIC_ONLY", "fixture": SYNTHETIC_SKILL,
                              "tool": "medvision_synthetic.skill_view", "tool_choice": "auto",
                              "store": False, "stream": True, "previous_run_posts": "UNKNOWN_0_TO_2",
                              "registration": "REUSED", "scope": "VERIFIED",
                              "model_catalog": "LISTED", "session": session_code}), flush=True)
            if demo is None and input("Type RUN to send at most two synthetic Responses POSTs: ").strip() != "RUN":
                del grant
                return stopped("LIVE_NOT_RUN_OWNER_RUN_REQUIRED",
                               oauth=progress.get("oauth_authorize_attempts", 0), catalog=1)
            ledger = AttemptLedger.create(turn_id="SYN-SESSION:SYN-TASK:12345678", epoch=1)
            payload = json.dumps({"bearer": grant.bearer, "scopes": sorted(grant.scopes),
                                  "expires_at": grant.expires_at.isoformat(),
                                  "oauth_authorize_attempts": progress.get("oauth_authorize_attempts", 0),
                                  "e2_demo_input": demo.model_dump(mode="json") if demo else None,
                                  "ledger": {"path": str(ledger.path), "run_id": ledger.run_id,
                                             "nonce": ledger.nonce, "turn_id": ledger.turn_id,
                                             "epoch": ledger.epoch, "profile": ledger.profile}},
                                 separators=(",", ":"))
            del grant
            try:
                child = subprocess.run(
                    [sys.executable, "-m", "hermes.app.local_runtime", "_live_worker",
                     str(pinned), str(frozen)],
                    cwd=base, env=_child_environment(base, pinned), input=payload,
                    capture_output=True, text=True, timeout=80, check=False,
                )
            except subprocess.TimeoutExpired:
                return _unknown_live(ledger, "CHILD_TIMEOUT")
            del payload
            return _reconcile_live_child(child, ledger,
                                         progress.get("oauth_authorize_attempts", 0),
                                         demo is not None)
    except OAuthStop as error:
        return stopped(error.code, oauth=progress.get("oauth_authorize_attempts", 0),
                       catalog=progress.get("model_catalog_gets", 0))
    except httpx.TransportError:
        return stopped("SIWC_NETWORK_UNAVAILABLE",
                       oauth=progress.get("oauth_authorize_attempts", 0),
                       catalog=progress.get("model_catalog_gets", 0))
    except subprocess.TimeoutExpired:
        return _unknown_live(ledger, "OAUTH_OR_CHILD_TIMEOUT") if ledger else stopped("SIWC_BROWSER_TIMEOUT",
                                                                                       oauth=progress.get("oauth_authorize_attempts", 0),
                                                                                       catalog=progress.get("model_catalog_gets", 0))
    except LedgerError:
        return _unknown_live(ledger, "LEDGER_INVALID") if ledger else stopped("LIVE_LEDGER_CREATE_FAILED",
                                                                                oauth=1, catalog=1)
    except (OSError, ValueError, RuntimeError, LocalError):
        return stopped("LIVE_PREFLIGHT_OR_AUTH_FAILED")


def _auth_command(action: str, storage_file: bool) -> tuple[int, dict[str, object]]:
    """Explicit local account management; never runs inference."""
    import httpx
    from hermes.app.llm.siwc_local_oauth import (OAuthStop, authorize_persistent,
                                                  load_registration)
    from hermes.app.llm.siwc_session import SessionStore, disconnect

    def result(code: str, exit_code: int = 0) -> tuple[int, dict[str, object]]:
        return exit_code, {"mode": "auth", "code": code}

    try:
        store = SessionStore(load_registration())
        if action == "status":
            return result(store.status())
        if action == "connect":
            if not storage_file:
                return result("STORAGE_FILE_OPT_IN_REQUIRED", EXIT_UNSUPPORTED)
            if not sys.stdin.isatty():
                return result("AUTH_INTERACTIVE_TTY_REQUIRED", EXIT_UNSUPPORTED)
            print(json.dumps({"mode": "auth", "code": "WAITING_FOR_OPEN",
                              "storage": "OWNER_ONLY_LOCAL_FILE"}), flush=True)
            if input("Type OPEN to connect this ChatGPT account: ").strip() != "OPEN":
                return result("AUTH_OPEN_REQUIRED", EXIT_UNSUPPORTED)
            grant = authorize_persistent(store.registration, store)
            del grant
            return result("CONNECTED")
        if action == "disconnect":
            with httpx.Client(transport=httpx.HTTPTransport(retries=0, trust_env=False),
                              trust_env=False, follow_redirects=False,
                              timeout=httpx.Timeout(10, connect=3)) as client:
                return result(disconnect(store, client))
        return result("AUTH_COMMAND_INVALID", EXIT_UNSUPPORTED)
    except OAuthStop as error:
        return result(error.code, EXIT_UNSUPPORTED)
    except httpx.TransportError:
        return result("SIWC_NETWORK_UNAVAILABLE", EXIT_UNSUPPORTED)
    except (OSError, ValueError):
        return result("AUTH_LOCAL_ERROR", EXIT_UNSUPPORTED)


def _worker(scenario: str, pinned: Path, frozen: Path,
            live_payload: dict[str, object] | None = None) -> tuple[int, dict[str, object]]:
    # Imports and native Agent construction happen only after parent pin/overlay checks.
    import socket
    import threading
    import uuid
    from datetime import datetime, timedelta, timezone
    from unittest.mock import patch

    import httpx
    from openai.resources.responses.responses import Responses

    from hermes.app.llm.observation import FrozenFile, StageBinding, sha256
    from hermes.app.llm.siwc import AccessGrant, SYNTHETIC_FORMAT
    from hermes.app.native_boundary import NativePlan, NativeResponsesPolicy, native_scope, payload_digest
    from hermes.app.e2_demo_input import E2DemoInput
    import hermes.app.llm.native_responses as bridge

    live = live_payload is not None
    test_live = bool(live and live_payload.get("mock_test") is True)
    demo_raw = live_payload.get("e2_demo_input") if live else None
    demo = E2DemoInput.model_validate(demo_raw) if demo_raw is not None else None
    if test_live and live_payload.get("bearer") != "DUMMY_LIVE_SYNTHETIC_ONLY":
        raise LocalError("LIVE_MOCK_GRANT_INVALID")
    ledger = None
    if live:
        metadata = live_payload.get("ledger")
        if not isinstance(metadata, dict) or set(metadata) != {
                "path", "run_id", "nonce", "turn_id", "epoch", "profile"}:
            raise LocalError("LIVE_LEDGER_INVALID")
        try:
            ledger = AttemptLedger.open_existing(
                Path(metadata["path"]), run_id=metadata["run_id"], nonce=metadata["nonce"],
                turn_id=metadata["turn_id"], epoch=metadata["epoch"], profile=metadata["profile"],
            )
            if (ledger.turn_id != "SYN-SESSION:SYN-TASK:12345678"
                    or ledger.profile != ("MOCKED" if test_live else "LIVE_SYNTHETIC")):
                raise LedgerError("LEDGER_BINDING_INVALID")
        except (LedgerError, OSError, TypeError, ValueError):
            raise LocalError("LIVE_LEDGER_INVALID") from None
    original_connect = socket.socket.connect
    original_connect_ex = socket.socket.connect_ex
    original_create_connection = socket.create_connection

    def guarded_connect(sock, address):
        if not live or not bridge.live_network_egress_allowed():
            raise LocalError("NETWORK_FORBIDDEN")
        return original_connect(sock, address)

    def guarded_connect_ex(sock, address):
        if not live or not bridge.live_network_egress_allowed():
            raise LocalError("NETWORK_FORBIDDEN")
        return original_connect_ex(sock, address)

    def guarded_create_connection(*args, **kwargs):
        if not live or not bridge.live_network_egress_allowed():
            raise LocalError("NETWORK_FORBIDDEN")
        return original_create_connection(*args, **kwargs)

    started = time.monotonic()
    calls: list[int] = []
    terminals: list[str] = []
    handler_calls: list[int] = []
    receipts = 0
    dispatches = 0
    receipts_valid = False
    completed = False
    classification = "UNOBSERVED"
    first_failing_check = "NONE"
    output_telemetry = None
    second_output_telemetry = None
    result_code = "OFFLINE_TURN_REJECTED"
    result = None
    agent = None
    with (
        patch.object(socket.socket, "connect", guarded_connect),
        patch.object(socket.socket, "connect_ex", guarded_connect_ex),
        patch("socket.create_connection", guarded_create_connection),
    ):
        import agent.skill_commands as commands
        import agent.turn_api_call as api_call
        from agent import process_bootstrap
        from run_agent import AIAgent
        import tools.skills_tool as skill_tool
        import hermes.app.native_boundary as boundary

        if not Path(api_call.__file__).resolve().is_relative_to(pinned):
            raise LocalError("WRONG_PINNED_SOURCE")
        skill_id = SYNTHETIC_SKILL if live and demo is None else SKILL
        reference_path = SYNTHETIC_REFERENCE if live and demo is None else REFERENCE
        skill_bytes = (frozen / skill_id / "SKILL.md").read_bytes()
        ref_bytes = (frozen / skill_id / reference_path).read_bytes()
        if demo is not None and (sha256(skill_bytes) != SKILL_SHA or sha256(ref_bytes) != REFERENCE_SHA):
            raise LocalError("E2_DEMO_FROZEN_SKILL_CHANGED")
        with patch.object(skill_tool, "_skill_search_dirs", return_value=([frozen], [frozen], frozen)):
            preload, loaded, missing = commands.build_preloaded_skills_prompt([skill_id], task_id="SYN-TASK")
        raw_skill = skill_bytes.decode("utf-8", "strict")
        if loaded != [skill_id] or missing or preload.count(raw_skill) != 1:
            raise LocalError("PRELOAD_NOT_EXACT")
        system = ("SYNTHETIC_E2_DEMO_ONLY\n" if demo is not None else "SYNTHETIC_TEST_ONLY\n") + preload
        user = (demo.prompt() if demo is not None else
                "SYNTHETIC_USER_ONLY: call skill_view for the synthetic reference, then return JSON with status ok and a short message."
                if live else "SYNTHETIC_USER_ONLY: read the approved reference, then return two-field JSON.")
        tool_definition = {"type": "function", "function": skill_tool.SKILL_VIEW_SCHEMA}
        binding = (StageBinding("SYN-E2-RUN", "SYN-E2-ATTEMPT", skill_id,
                                demo.digest(), demo.digest(), 1) if demo is not None else
                   StageBinding("SYN-RUN", "SYN-ATTEMPT", "SYN-STAGE", "a" * 64, "b" * 64, 1))
        turn = "SYN-SESSION:SYN-TASK:12345678"
        policy = NativeResponsesPolicy(system, user, time.monotonic() + (75 if live else 35),
                                       tool_schema_digest=payload_digest([tool_definition]),
                                       tool_namespace="medvision_synthetic" if live else "medvision_clinical",
                                       live_synthetic=live)
        plan = NativePlan(
            binding, ("e2-live-synthetic-v1" if demo is not None else
                      "p7-live-synthetic-v1" if live else "p7-offline-v1"),
            turn, turn + ":api:1", None, (raw_skill,), frozen,
            FrozenFile(skill_id, f"{skill_id}/SKILL.md", sha256(skill_bytes)),
            FrozenFile(skill_id, f"{skill_id}/{reference_path}", sha256(ref_bytes)),
            turn + ":api:2", None, (raw_skill,), responses_policy=policy,
        )
        if live:
            try:
                grant = AccessGrant(
                    bearer=live_payload["bearer"], scopes=frozenset(live_payload["scopes"]),
                    approved_model=policy.model, approved_base_url="https://api.openai.com/v1",
                    personal_synthetic_consent=True, strict_format_capability=True,
                    expires_at=datetime.fromisoformat(live_payload["expires_at"]),
                )
                grant.validate()
            except (KeyError, TypeError, ValueError):
                raise LocalError("LIVE_GRANT_INVALID") from None
        else:
            grant = AccessGrant(
                bearer=bridge.FAKE_BEARER,
                scopes=frozenset({"chatgpt.tokens.use.direct", "resource.invoke"}),
                approved_model=policy.model, approved_base_url="https://api.openai.com/v1",
                personal_synthetic_consent=True, strict_format_capability=True,
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=3),
            )

        def fake_http(request: httpx.Request) -> httpx.Response:
            if len(calls) >= 2:
                raise LocalError("THIRD_REQUEST_DENIED")
            calls.append(1)
            index = len(calls)
            if scenario == "transport-failure":
                raise LocalError("SYNTHETIC_TRANSPORT_FAILURE")
            if scenario == "timeout":
                time.sleep(1.2)
            response_id = f"resp_SYN_{index}"
            call_item = {
                "id": "fc_SYN_1", "call_id": "call_SYN_1", "type": "function_call",
                "name": "other" if scenario == "wrong-tool" else "skill_view",
                "namespace": policy.tool_namespace,
                "arguments": "{bad" if scenario == "malformed-tool" else
                json.dumps({"name": skill_id, "file_path": reference_path}, separators=(",", ":")),
                "status": "completed",
            }
            output: list[dict[str, object]] = [call_item] if index == 1 else [
                {"type": "message", "id": "msg_SYN_2", "status": "completed", "role": "assistant", "content": [
                    {"type": "output_text", "text": '{"status":"ok","message":"hello"}'},
                ]},
            ]
            if index == 1 and scenario in {"message-no-tool", "message-terminal-empty"}:
                output = [{"type": "message", "role": "assistant", "status": "completed",
                           "content": [{"type": "output_text", "text": "SYNTHETIC_NO_TOOL"}]}]
            if index == 1 and scenario == "reasoning-unreplayable":
                output.insert(0, {"type": "reasoning", "id": "r_SYN_1", "status": "completed", "summary": []})
            if index == 1 and scenario in {"reasoning-valid", "reasoning-terminal-empty",
                                          "reasoning-done-order-conflict"}:
                output.insert(0, {"type": "reasoning", "id": "r_SYN_1", "status": "completed",
                                  "summary": [], "encrypted_content": "SYNTHETIC_OPAQUE_NOT_PROVIDER"})
            completed_items = list(output)
            if index == 1 and scenario == "empty-output":
                output = []
                completed_items = []
            if index == 1 and scenario in {"done-terminal-empty", "both-terminal-empty", "done-terminal-missing",
                                          "reasoning-terminal-empty", "done-terminal-none",
                                          "done-terminal-wrong-type", "done-missing",
                                          "done-id-conflict", "done-index-conflict",
                                          "done-sequence-conflict", "done-args-conflict",
                                          "done-args-truncated", "done-duplicate-terminal",
                                          "reasoning-done-order-conflict", "message-terminal-empty"}:
                output = []
            if index == 1 and scenario == "done-terminal-nonempty-conflict":
                output = [dict(call_item, call_id="contradictory_SYN_call")]
            if index == 2 and scenario in {"both-terminal-empty", "second-terminal-empty",
                                           "second-terminal-empty-with-text-events",
                                           "second-text-delta-conflict"}:
                output = []
            response = {"id": response_id, "object": "response", "model": policy.model,
                        "status": "completed", "text": {"format": SYNTHETIC_FORMAT}, "output": output}
            if index == 1 and scenario == "done-terminal-missing":
                response.pop("output")
            if index == 1 and scenario == "done-terminal-none":
                response["output"] = None
            if index == 1 and scenario == "done-terminal-wrong-type":
                response["output"] = "invalid"
            terminal = "response.completed"
            if index == 1 and scenario in {"response-failed", "response-incomplete"}:
                response["status"] = "failed" if scenario == "response-failed" else "incomplete"
                terminal = "response." + response["status"]
            events = [("response.created", {"type": "response.created", "response": {
                "id": response_id, "status": "in_progress", "model": policy.model, "output": []}})]
            done_events = []
            if live and terminal == "response.completed":
                for position, item in enumerate(completed_items):
                    added_item = dict(item)
                    added_item["status"] = "in_progress"
                    if item.get("type") == "function_call":
                        added_item["arguments"] = ""
                    elif item.get("type") == "message":
                        added_item["content"] = []
                    elif item.get("type") == "reasoning":
                        added_item.pop("encrypted_content", None)
                    events.append(("response.output_item.added", {
                        "type": "response.output_item.added", "output_index": position,
                        "item": added_item, "sequence_number": len(events),
                    }))
                    done_events.append(("response.output_item.done", {
                        "type": "response.output_item.done", "output_index": position,
                        "item": item, "sequence_number": len(events) + len(done_events) + 2,
                    }))
            if live and index == 1 and completed_items and completed_items[-1].get("type") == "function_call":
                arguments = str(completed_items[-1].get("arguments", ""))
                call_position = len(completed_items) - 1
                events.extend([
                    ("response.function_call_arguments.delta", {
                        "type": "response.function_call_arguments.delta", "item_id": "fc_SYN_1",
                        "output_index": call_position, "delta": arguments,
                    }),
                    ("response.function_call_arguments.done", {
                        "type": "response.function_call_arguments.done", "item_id": "fc_SYN_1",
                        "output_index": call_position, "arguments": arguments,
                    }),
                ])
            if live and index == 2 and scenario in {"second-terminal-empty-with-text-events",
                                                  "second-text-delta-conflict"}:
                text_value = str(completed_items[0]["content"][0]["text"])
                events.extend([
                    ("response.content_part.added", {"type": "response.content_part.added",
                        "output_index": 0, "content_index": 0, "item_id": "msg_SYN_2",
                        "part": {"type": "output_text", "text": ""}}),
                    ("response.output_text.delta", {"type": "response.output_text.delta",
                        "output_index": 0, "content_index": 0, "item_id": "msg_SYN_2",
                        "delta": "wrong" if scenario == "second-text-delta-conflict" else text_value}),
                    ("response.output_text.done", {"type": "response.output_text.done",
                        "output_index": 0, "content_index": 0, "item_id": "msg_SYN_2",
                        "text": text_value}),
                    ("response.content_part.done", {"type": "response.content_part.done",
                        "output_index": 0, "content_index": 0, "item_id": "msg_SYN_2",
                        "part": {"type": "output_text", "text": text_value}}),
                ])
            events.extend(done_events)
            if index == 1 and scenario == "done-missing":
                events = [entry for entry in events if entry[0] != "response.output_item.done"]
            if index == 1 and scenario == "done-id-conflict":
                done_events[0][1]["item"] = dict(done_events[0][1]["item"], id="fc_CONFLICT")
            if index == 1 and scenario == "done-index-conflict":
                done_events[0][1]["output_index"] = 1
            if index == 1 and scenario == "reasoning-done-order-conflict":
                left = events.index(done_events[0])
                events[left], events[left + 1] = events[left + 1], events[left]
            if index == 1 and scenario == "done-args-conflict":
                for _, payload in events:
                    if payload["type"] == "response.function_call_arguments.done":
                        payload["arguments"] = "{}"
            if index == 1 and scenario == "done-args-truncated":
                events = [entry for entry in events if entry[0] != "response.function_call_arguments.done"]
            if scenario != "missing-terminal" or index != 1:
                events.append((terminal, {"type": terminal, "response": response}))
                terminals.append(terminal)
            if index == 1 and scenario == "done-duplicate-terminal":
                events.append((terminal, {"type": terminal, "response": response}))
            if live:
                for position, (_, payload) in enumerate(events, 1):
                    payload["sequence_number"] = position
                if index == 1 and scenario == "done-sequence-conflict":
                    events[-1][1]["sequence_number"] = events[-2][1]["sequence_number"]
            sse = "".join("event: " + name + "\ndata: " + json.dumps(payload) + "\n\n"
                          for name, payload in events)
            return httpx.Response(200, content=sse)

        original_read = skill_tool.skill_view

        def observed_read(*args, **kwargs):
            handler_calls.append(threading.get_ident())
            return original_read(*args, **kwargs)

        original_result = boundary.record_tool_result

        def observed_result(name, value):
            original_result(name, value)
            if scenario == "wrong-call-id":
                boundary._state().accepted_call_item["call_id"] = "wrong_SYN_call"
            if scenario == "stale-turn":
                from dataclasses import replace
                state = boundary._state()
                state.plan = replace(state.plan, binding=replace(state.plan.binding, context_epoch=2))

        with (
            patch("model_tools.get_tool_definitions", return_value=[tool_definition]),
            patch("model_tools.check_toolset_requirements", return_value={}),
            patch.object(process_bootstrap, "OpenAI"),
        ):
            agent = AIAgent(
                api_key="SYNTHETIC_NONSECRET", base_url="https://offline.invalid/v1",
                model=policy.model, provider="custom", api_mode="chat_completions",
                quiet_mode=True, skip_context_files=True, skip_memory=True,
                skip_background_review=True, enabled_toolsets=["skills"],
                max_iterations=2, session_id="SYN-SESSION",
            )
        agent._cached_system_prompt = system
        agent._use_prompt_caching = False
        agent.compression_enabled = False
        agent._disable_streaming = True
        agent._api_max_retries = 1
        agent._auto_recovery_cycles = 0
        agent._fallback_chain = []
        agent._fallback_model = None
        agent._relay_pending_turn_id = "SYN-TURN"
        with (
            patch.object(skill_tool, "_skill_search_dirs", return_value=([frozen], [frozen], frozen)),
            patch.object(skill_tool, "skill_view", side_effect=observed_read),
            patch.object(agent, "_try_refresh_env_client_credentials", return_value=None),
            patch.object(agent, "_resolved_api_call_timeout", return_value=30.0),
            patch.object(agent, "_persist_session"),
            patch.object(agent, "_save_trajectory"),
            patch.object(agent, "_cleanup_task_resources"),
            patch.object(agent, "_flush_messages_to_session_db", return_value=True),
            patch("agent.turn_context.uuid.uuid4", return_value=uuid.UUID("12345678-1234-1234-1234-123456789abc")),
            patch.object(boundary, "record_tool_result", side_effect=observed_result),
        ):
            transport = (httpx.HTTPTransport(retries=0, trust_env=False)
                         if live and not test_live else httpx.MockTransport(fake_http))
            try:
                with native_scope(plan) as state:
                    state.live_ledger = ledger
                    bridge.bind_synthetic_responses_agent(agent, transport, grant)
                    if scenario == "timeout":
                        # Arm the short synthetic deadline only after scope and
                        # client setup, whose cold-start time varies by machine.
                        object.__setattr__(policy, "expires_monotonic", time.monotonic() + 1)
                    try:
                        result = agent.run_conversation(user, task_id="SYN-TASK")
                    except Exception as error:
                        if isinstance(error, boundary.NativeBoundaryError):
                            state.last_error_code = error.code
                        elif state.last_error_code is None:
                            state.last_error_code = "LIVE_AGENT_REJECTED" if live else "OFFLINE_AGENT_REJECTED"
                    observed = state.responses_receipts or []
                    receipts = len(observed)
                    dispatches = state.tool_dispatches
                    receipts_valid = all(
                        receipt.binding == binding and receipt.model_turn_id == turn
                        and receipt.provenance == ("RESPONSES_WIRE_OBSERVED_LIVE_SYNTHETIC_PRE_EGRESS"
                                                   if live else "RESPONSES_WIRE_OBSERVED_P7_OFFLINE")
                        and receipt.api_request_id == turn + f":api:{index}"
                        for index, receipt in enumerate(observed, 1)
                    )
                    metadata = state.first_output_metadata or {}
                    classification = str(metadata.get("code", "UNOBSERVED"))
                    item_types = metadata.get("item_types", ())
                    first_failing_check = str(metadata.get("first_failing_check", "NONE"))
                    output_telemetry = state.output_stream_metadata
                    second_output_telemetry = state.second_output_stream_metadata
                    egress_posts = state.egress_posts
                    completed_events = state.completed_events
                    last_error = state.last_error_code
            finally:
                agent.client.close()
                transport.close()

    completed = bool(result and result.get("completed"))
    raw_final = result.get("final_response", "") if result else ""
    if demo is not None and isinstance(raw_final, str):
        demo_text = ""
        stripped = raw_final.strip()
        if stripped.startswith("```"):
            lines = stripped.splitlines()
            if len(lines) >= 2 and lines[-1].strip() == "```":
                stripped = "\n".join(lines[1:-1]).strip()
        try:
            parsed = json.loads(stripped)
        except (TypeError, ValueError):
            parsed = None
            start, end = stripped.find("{"), stripped.rfind("}")
            if 0 <= start < end:
                try:
                    parsed = json.loads(stripped[start:end + 1])
                except (TypeError, ValueError):
                    parsed = None
        if isinstance(parsed, dict) and "message" in parsed:
            msg = parsed["message"]
            if isinstance(msg, list):
                demo_text = "\n".join(str(item) for item in msg if str(item).strip()).strip()
            elif isinstance(msg, str):
                demo_text = msg.strip()
        elif stripped:
            demo_text = stripped
        final = {"status": "ok", "message": demo_text[:2400]} if demo_text else None
    else:
        try:
            final = json.loads(raw_final) if result else None
        except (TypeError, ValueError):
            final = None
    valid = (isinstance(final, dict) and set(final) == {"status", "message"}
             and final["status"] == "ok" and isinstance(final["message"], str)
             and bool(final["message"]) and (demo is None or len(final["message"]) <= 2400))
    post_count = egress_posts if live else len(calls)
    success = (scenario in {"success", "reasoning-valid", "done-terminal-empty",
                            "both-terminal-empty",
                            "reasoning-terminal-empty", "second-terminal-empty",
                            "second-terminal-empty-with-text-events"} and completed and valid and post_count == 2
               and len(handler_calls) == 1 and dispatches == 1 and receipts == 2 and receipts_valid)
    if success:
        result_code = ("LIVE_SYNTHETIC_WIRING_OFFLINE_PASS" if test_live else
                       "LIVE_SYNTHETIC_HERMES_TOOL_ROUND_TRIP_VERIFIED" if live else
                       "OFFLINE_NATIVE_ROUND_TRIP_COMPLETED")
    elif classification not in ("UNOBSERVED", "FUNCTION_CALL_ACCEPTED"):
        result_code = classification
    elif live and last_error:
        result_code = last_error
    elif scenario == "timeout" and time.monotonic() >= policy.expires_monotonic:
        result_code = "OFFLINE_DEADLINE_EXPIRED"
    elif scenario == "missing-terminal" and len(calls) == 1 and not terminals:
        result_code = "SIWC_TERMINAL_MISSING"
    elif "response.failed" in terminals and len(calls) == 1 and not handler_calls:
        result_code = "RESPONSES_FAILED"
    elif "response.incomplete" in terminals and len(calls) == 1 and not handler_calls:
        result_code = "RESPONSES_INCOMPLETE"
    elif scenario == "transport-failure":
        result_code = "SIWC_TRANSPORT_FAILED"
    elif scenario == "wrong-call-id":
        result_code = "SIWC_OUTPUT_HISTORY_MISMATCH"
    elif scenario == "stale-turn":
        result_code = "NATIVE_SCOPE_PLAN_CHANGED"
    if live:
        if success:
            ledger.append("TURN_COMPLETED", 2)
        snapshot = ledger.snapshot()
        counts = ledger.counts()
        if (counts["attempted"] != post_count or counts["completed"] != completed_events
                or counts["armed"] != receipts or counts["tool_result_accepted"] != len(handler_calls)):
            raise LocalError("LIVE_LEDGER_COUNTER_MISMATCH")
        if not test_live and result_code not in _LIVE_RESULT_CODES:
            result_code = "LIVE_AGENT_REJECTED"
        if not test_live and classification not in _LIVE_CLASSIFIER_CODES:
            classification = "UNOBSERVED"
        safe_kinds = [kind if kind in {"message", "reasoning", "function_call"} else "other"
                      for kind in item_types[:8]] if isinstance(item_types, (list, tuple)) else []
        summary = {
            "mode": "live-synthetic", "code": result_code,
            "provenance": ("OFFLINE_MOCK" if test_live else
                           "LIVE_SYNTHETIC" if success else "LIVE_REJECTED"),
            "oauth_authorize_attempts": 0 if test_live else live_payload.get("oauth_authorize_attempts", 1),
            "model_catalog_gets": 0 if test_live else 1,
            "live_posts": 0 if test_live else post_count,
            "fake_responses_posts": post_count if test_live else 0,
            "native_skill_view_calls": len(handler_calls),
            "wire_guard_receipts": receipts, "completed_events": completed_events,
            "agent_completed": completed, "classifier_code": classification,
            "first_failing_check": first_failing_check,
            "output_item_kinds": safe_kinds, "output_telemetry": output_telemetry,
            "second_output_telemetry": second_output_telemetry,
            "run_id": ledger.run_id,
            "epoch": ledger.epoch, "ledger_revision": snapshot["revision"],
            "ledger_digest": snapshot["digest"],
        }
        if demo is not None:
            summary["demo_message"] = final["message"] if success else ""
        return (0 if success else EXIT_REJECTED), summary
    return (0 if success else EXIT_REJECTED), _summary(
        result_code, scenario=scenario, elapsed_ms=int((time.monotonic() - started) * 1000),
        completed=success, fake_posts=len(calls), native_calls=len(handler_calls), receipts=receipts,
        guard="ACCEPTED" if success else "REJECTED", agent_completed=completed,
        fake_completed=terminals.count("response.completed"),
    )


def main() -> int:
    parser = argparse.ArgumentParser(prog="hermes-local", description="Pinned Hermes Agent local runtime")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("help", help="show local runner commands")
    sub.add_parser("doctor")
    case_v2 = sub.add_parser("case-v2", help="synthetic-only Case V2 offline planner and Agent rehearsal")
    case_v2.add_argument("case_args", nargs=argparse.REMAINDER)
    auth = sub.add_parser("auth", help="manage one local SIWC connection")
    auth.add_argument("action", choices=("status", "connect", "disconnect"))
    auth.add_argument("--storage-file", action="store_true",
                      help="explicitly opt in to owner-only local credential file")
    run = sub.add_parser("run")
    run.add_argument("--mode", choices=("offline", "live-synthetic"), default="offline")
    run.add_argument("--scenario", choices=SCENARIOS, default="success")
    run.add_argument("--one-shot", action="store_true", help="interactive one-run live gate; OPEN and RUN still required")
    worker = sub.add_parser("_worker", help=argparse.SUPPRESS)
    worker.add_argument("scenario", choices=SCENARIOS)
    worker.add_argument("pinned", type=Path)
    worker.add_argument("frozen", type=Path)
    live_worker = sub.add_parser("_live_worker", help=argparse.SUPPRESS)
    live_worker.add_argument("pinned", type=Path)
    live_worker.add_argument("frozen", type=Path)
    args = parser.parse_args()
    if args.command == "help":
        parser.print_help()
        return 0
    if args.command == "case-v2":
        from hermes.app.case_v2_offline import main as case_main
        return case_main(args.case_args)
    try:
        if args.command == "_worker":
            code, summary = _worker(args.scenario, args.pinned, args.frozen)
        elif args.command == "_live_worker":
            payload = json.loads(sys.stdin.read(16_384))
            scenario = payload.get("scenario", "success") if payload.get("mock_test") is True else "success"
            if scenario not in SCENARIOS:
                raise LocalError("LIVE_SCENARIO_INVALID")
            code, summary = _worker(scenario, args.pinned, args.frozen, payload)
        elif args.command == "doctor":
            code, summary = _run_parent("", True)
        elif args.command == "auth":
            code, summary = _auth_command(args.action, args.storage_file)
        elif args.mode == "live-synthetic":
            if LIVE_SYNTHETIC_PAUSED and not args.one_shot:
                code, summary = EXIT_UNSUPPORTED, {
                    "mode": "live-synthetic", "code": "LIVE_PAUSED_UNOBSERVED_RESULT",
                    "provenance": "NOT_RUN", "live_posts": 0,
                }
            elif args.scenario != "success":
                code, summary = EXIT_UNSUPPORTED, {
                    "mode": "live-synthetic", "code": "LIVE_SCENARIO_UNSUPPORTED",
                    "provenance": "NOT_RUN", "live_posts": 0,
                }
            else:
                code, summary = _run_live_parent()
        else:
            code, summary = _run_parent(args.scenario, False)
    except LocalError as error:
        code, summary = EXIT_INTERNAL, _summary(error.code, scenario=getattr(args, "scenario", ""))
    except KeyboardInterrupt:
        code, summary = 130, _summary("INTERRUPTED", scenario=getattr(args, "scenario", ""))
    except Exception:
        code = EXIT_INTERNAL
        summary = ({"mode": "live-synthetic", "code": "LOCAL_RUNTIME_ERROR",
                    "provenance": "UNOBSERVED", "live_posts": "UNKNOWN"}
                   if getattr(args, "mode", None) == "live-synthetic" else
                   _summary("LOCAL_RUNTIME_ERROR", scenario=getattr(args, "scenario", "")))
    print(json.dumps(summary, sort_keys=True, separators=(",", ":")))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
