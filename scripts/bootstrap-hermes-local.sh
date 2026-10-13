#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
source_dir="$root/.runtime/hermes-agent-upstream"
venv="$root/.runtime/hermes-venv"
lock="$root/hermes/bootstrap.lock.json"

command -v git >/dev/null 2>&1 || { printf '%s\n' 'BOOTSTRAP_GIT_REQUIRED' >&2; exit 2; }
command -v uv >/dev/null 2>&1 || { printf '%s\n' 'BOOTSTRAP_UV_REQUIRED (install uv 0.9.30)' >&2; exit 2; }
command -v python3 >/dev/null 2>&1 || { printf '%s\n' 'BOOTSTRAP_PYTHON_REQUIRED' >&2; exit 2; }

uv_version=$(uv --version)
if [ "$uv_version" != 'uv 0.9.30 (ea4560831 2026-02-04)' ]; then
  printf '%s\n' "BOOTSTRAP_UV_PIN_MISMATCH: $uv_version" >&2
  exit 2
fi

# The source override is only for an offline verification mirror. A normal
# clone fetches the exact public upstream commit into its own ignored runtime.
upstream_url=${MEDVISION_HERMES_UPSTREAM_URL:-https://github.com/NousResearch/hermes-agent.git}
commit=2552fb543bd12a326d23449f41a9c13c48eb4e9a
mkdir -p "$root/.runtime"
export UV_CACHE_DIR="$root/.runtime/uv-cache"
export UV_PYTHON_INSTALL_DIR="$root/.runtime/uv-python"
if [ -L "$source_dir" ] || [ -L "$venv" ]; then
  printf '%s\n' 'BOOTSTRAP_RUNTIME_SYMLINK_DENIED' >&2
  exit 2
fi
if [ -L "$source_dir/.git" ]; then
  printf '%s\n' 'BOOTSTRAP_SOURCE_GIT_SYMLINK_DENIED' >&2
  exit 2
fi
if [ ! -d "$source_dir/.git" ]; then
  if [ -e "$source_dir" ]; then
    printf '%s\n' 'BOOTSTRAP_SOURCE_PATH_OCCUPIED' >&2
    exit 2
  fi
  git init -q "$source_dir"
  git -C "$source_dir" remote add origin "$upstream_url"
fi
if ! git -C "$source_dir" rev-parse --verify HEAD >/dev/null 2>&1; then
  # A failed first fetch may leave an empty repository. Resume only that exact
  # public origin; an existing checked-out source is verified below instead.
  if [ "$(git -C "$source_dir" remote get-url origin)" != "$upstream_url" ] ||
     [ -n "$(git -C "$source_dir" status --porcelain)" ]; then
    printf '%s\n' 'BOOTSTRAP_INCOMPLETE_SOURCE_INVALID' >&2
    exit 2
  fi
  GIT_TERMINAL_PROMPT=0 git -c credential.helper= -C "$source_dir" fetch --depth 1 origin "$commit"
  git -C "$source_dir" checkout --detach -q FETCH_HEAD
fi

python3 - "$lock" "$source_dir" <<'PY'
import hashlib
import json
import pathlib
import subprocess
import sys

lock = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
source = pathlib.Path(sys.argv[2])
commit = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
if commit != lock["upstream_commit"] or subprocess.check_output(
    ["git", "-C", str(source), "status", "--porcelain"], text=True
).strip():
    raise SystemExit("BOOTSTRAP_UPSTREAM_PIN_OR_TREE_MISMATCH")
for name, key in (("pyproject.toml", "upstream_pyproject_sha256"), ("uv.lock", "upstream_uv_lock_sha256")):
    path = source / name
    if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != lock[key]:
        raise SystemExit("BOOTSTRAP_UPSTREAM_LOCK_MISMATCH")
PY

# uv.lock is the upstream full transitive lock. The single backend JCS extra is
# exact-pinned in this repository and installed after sync, which may prune it.
UV_PROJECT_ENVIRONMENT="$venv" uv sync --directory "$source_dir" --locked --no-dev --python 3.11.15
uv pip install --python "$venv/bin/python" --require-hashes -r "$root/hermes/bootstrap-extra.lock"

"$venv/bin/python" - "$lock" <<'PY'
import importlib.metadata as metadata
import json
import pathlib
import sys

lock = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
if sys.version_info[:3] != (3, 11, 15):
    raise SystemExit("BOOTSTRAP_PYTHON_PIN_MISMATCH")
for name, expected in (("hermes-agent", "0.21.4"), ("openai", "2.24.0"),
                       ("httpx", "0.28.1"), ("pydantic", "2.13.4"),
                       ("rfc8785", "0.1.4")):
    if metadata.version(name) != expected:
        raise SystemExit("BOOTSTRAP_DEPENDENCY_PIN_MISMATCH: " + name)
print("BOOTSTRAP_DEPENDENCIES_VERIFIED")
PY

"$root/scripts/hermes-local.sh" doctor
