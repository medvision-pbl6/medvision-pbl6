#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
python="$root/.runtime/hermes-venv/bin/python"
if [ ! -x "$python" ]; then
  printf '%s\n' '{"mode":"doctor","code":"PYTHON_311_ENV_MISSING"}'
  exit 2
fi
cd "$root"
exec "$python" -m hermes.app.local_runtime "$@"
