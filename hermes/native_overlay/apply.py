"""Apply the narrow P3 guard overlay to a copy of exactly pinned Hermes source.

Source checkout is verified before target bytes are changed. This file lives only
in medvision-pbl6; the legacy Medvision_AI vendor checkout is never the target.
"""

from __future__ import annotations

import argparse
import hashlib
import subprocess
from pathlib import Path


COMMIT = "2552fb543bd12a326d23449f41a9c13c48eb4e9a"
ORIGINAL = {
    "agent/client_lifecycle.py": "c40dd525b2efc4601e22d53acc4ba72b2f4e79587642db421e61d6923a879917",
    "agent/turn_api_call.py": "a2b2c0232b1d37d5ebfefff2d06ce1bd3b69cfe93ab3a8c9f382d62f2a6deb8b",
    "model_tools.py": "432ab8bcf79bbac321e76385aaa15ad6056999cbf372917f0dbf0ab13e2679dc",
    "tools/registry.py": "40ed0e9b363d24e74fd6f9dcac19b3412e9302330e0fa81ecc7943d902a2e7cd",
    "tools/connectors/dispatch.py": "736c8c0a1ea6d6d3e74cdcbb6045a11abf9b69528a1adafa7dd91ea38cbbb7b7",
}
PATCHES = {
    "agent/client_lifecycle.py": (
        "        primary_client = self._ensure_primary_openai_client(reason=reason)\n",
        "        from hermes.app.native_boundary import _state\n"
        "        _state()  # fail closed before any request-local client can be selected\n"
        "        primary_client = self._ensure_primary_openai_client(reason=reason)\n",
    ),
    "agent/turn_api_call.py": (
        "        if _use_streaming:\n            return agent._interruptible_streaming_api_call(",
        "        from hermes.app.native_boundary import capture_final_request\n"
        "        capture_final_request(next_api_kwargs, api_request_id=api_request_id, turn_id=turn_id)\n"
        "        agent._medvision_last_pre_sdk = next_api_kwargs\n"
        "        if _use_streaming:\n            return agent._interruptible_streaming_api_call(",
    ),
    "model_tools.py": (
        (
            "    function_args = coerce_tool_args(function_name, function_args)\n",
            "    from hermes.app.native_boundary import require_dispatch, require_tool_call_identity\n"
            "    require_tool_call_identity(tool_call_id, turn_id, api_request_id)\n"
            "    require_dispatch(function_name, function_args)\n"
            "    function_args = coerce_tool_args(function_name, function_args)\n",
        ),
        (
            "    dispatch_kwargs: Dict[str, Any] = {\"task_id\": ids.task_id, \"session_id\": ids.session_id}\n",
            "    from hermes.app.native_boundary import require_dispatch\n"
            "    require_dispatch(function_name, function_args)\n"
            "    dispatch_kwargs: Dict[str, Any] = {\"task_id\": ids.task_id, \"session_id\": ids.session_id}\n",
        ),
    ),
    "tools/registry.py": (
        (
            "        entry = self.get_entry(name, scope=scope)\n",
            "        from hermes.app.native_boundary import require_dispatch\n"
            "        require_dispatch(name, args)\n"
            "        entry = self.get_entry(name, scope=scope)\n",
        ),
        (
            "            kwargs = _kwargs_accepted_by(entry.handler, kwargs)\n",
            "            from hermes.app.native_boundary import record_tool_dispatch\n"
            "            record_tool_dispatch(name, args)\n"
            "            kwargs = _kwargs_accepted_by(entry.handler, kwargs)\n",
        ),
        (
            "            return self._normalize_handler_result(name, result)\n",
            "            normalized = self._normalize_handler_result(name, result)\n"
            "            from hermes.app.native_boundary import record_tool_result\n"
            "            record_tool_result(name, normalized)\n"
            "            return normalized\n",
        ),
    ),
    "tools/connectors/dispatch.py": (
        (
            "def dispatch_connector_call(name, arguments, tool_call_id):\n    from tools.connectors.gateway.bridge import run_remote\n",
            "def dispatch_connector_call(name, arguments, tool_call_id):\n"
            "    from hermes.app.native_boundary import require_dispatch\n"
            "    require_dispatch(name, arguments)\n"
            "    from tools.connectors.gateway.bridge import run_remote\n",
        ),
        (
            "    from model_tools import handle_function_call\n    from tools.interrupt import is_interrupted\n",
            "    from hermes.app.native_boundary import require_dispatch\n"
            "    require_dispatch(\"connector_batch\", {\"calls\": calls})\n"
            "    from model_tools import handle_function_call\n    from tools.interrupt import is_interrupted\n",
        ),
    ),
}

CLIENT_INSTALL = (
    "        request_kwargs[\"max_retries\"] = 0\n",
    "        request_kwargs[\"max_retries\"] = 0\n"
    "        from hermes.app.native_boundary import install_synthetic_http_client\n"
    "        install_synthetic_http_client(self, request_kwargs)\n",
)

RESPONSES_CLIENT = (
    "        if self.provider == \"moa\" or isinstance(primary_client, Mock):\n"
    "            return primary_client\n",
    "        if self.provider == \"moa\" or isinstance(primary_client, Mock):\n"
    "            return primary_client\n"
    "        from hermes.app.llm.native_responses import maybe_create_bridge_client\n"
    "        bridge_client = maybe_create_bridge_client(self, api_kwargs)\n"
    "        if bridge_client is not None:\n"
    "            return bridge_client\n",
)


def apply(source: Path, target: Path) -> dict[str, str]:
    source = source.resolve(strict=True)
    target = target.resolve(strict=True)
    commit = subprocess.run(
        ["git", "-C", str(source), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    if commit != COMMIT:
        raise RuntimeError("PINNED_COMMIT_MISMATCH")
    prepared: dict[str, bytes] = {}
    for name, expected in ORIGINAL.items():
        source_bytes = (source / name).read_bytes()
        target_bytes = (target / name).read_bytes()
        if hashlib.sha256(source_bytes).hexdigest() != expected or target_bytes != source_bytes:
            raise RuntimeError("PINNED_SOURCE_BYTES_MISMATCH")
        old = target_bytes.decode("utf-8")
        patches = PATCHES[name] if name in {"model_tools.py", "tools/connectors/dispatch.py", "tools/registry.py"} else (PATCHES[name],)
        if name == "agent/client_lifecycle.py":
            patches = (*patches, CLIENT_INSTALL, RESPONSES_CLIENT)
        for before, after in patches:
            if old.count(before) != 1:
                raise RuntimeError("PINNED_ANCHOR_MISMATCH")
            old = old.replace(before, after)
        prepared[name] = old.encode("utf-8")
    for name, content in prepared.items():
        (target / name).write_bytes(content)
    return {name: hashlib.sha256(content).hexdigest() for name, content in prepared.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--target", type=Path, required=True)
    args = parser.parse_args()
    apply(args.source, args.target)
