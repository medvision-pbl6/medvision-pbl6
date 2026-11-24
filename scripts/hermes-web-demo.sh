#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$root"
python="$root/.runtime/hermes-venv/bin/python"
token="$root/.runtime/hermes-demo-channel-token"

if [ ! -x "$python" ]; then
  printf '%s\n' 'Hermes Python environment missing; run ./scripts/bootstrap-hermes-local.sh'
  exit 2
fi

case "${1:-}" in
  start)
    ./scripts/hermes-local.sh doctor >/dev/null
    study_id=$($python - <<'PY'
import json
from pathlib import Path
from uuid import UUID
path = Path('.runtime/e2-web-workflow/api.json')
value = json.loads(path.read_text(encoding='utf-8'))
if (value.get('status') != 'E2_WEB_WORKFLOW_PASS'
        or value.get('hermes_mode') != 'clinical_gate_blocked'
        or value.get('hermes_assessments') != 0
        or value.get('findings') != 14 or value.get('heatmaps') != 14):
    raise SystemExit('SYNTHETIC_E2_STUDY_PROOF_REQUIRED')
print(UUID(value['study_id']))
PY
    )
    if [ ! -f "$token" ]; then
      TOKEN_PATH="$token" "$python" - <<'PY'
import os
import secrets
from pathlib import Path
path = Path(os.environ['TOKEN_PATH'])
descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_NOFOLLOW', 0), 0o600)
with os.fdopen(descriptor, 'w', encoding='ascii') as output:
    output.write(secrets.token_hex(32) + '\n')
PY
    fi
    service_running=0
    if ./scripts/hermes-web-demo.sh status >/dev/null 2>&1; then service_running=1; fi
    HERMES_DEMO_STUDY_ID="$study_id" docker compose -f compose.yml -f compose.hermes-demo.yml up -d backend
    printf 'Hermes synthetic E2 demo configured for study %s\n' "$study_id"
    printf 'Doctor URL: http://localhost:5173/doctor/studies/%s\n' "$study_id"
    if [ "$service_running" -eq 1 ]; then
      printf '%s\n' 'Hermes demo service already running; reusing it.'
    else
      printf '%s\n' 'Hermes demo service starting in this Terminal; keep it open during the presentation.'
      exec "$python" -m hermes.app.web_demo --token-file "$token"
    fi
    ;;
  status)
    TOKEN_PATH="$token" "$python" - <<'PY'
import httpx
import os
from pathlib import Path
from hermes.app.web_demo import read_channel_token
token = read_channel_token(Path(os.environ['TOKEN_PATH']))
with httpx.Client(timeout=3, trust_env=False) as client:
    response = client.get('http://127.0.0.1:18762/health', headers={'Authorization': 'Bearer ' + token})
    response.raise_for_status()
    print(response.text)
PY
    ;;
  *)
    printf '%s\n' 'Usage: ./scripts/hermes-web-demo.sh {start|status}'
    exit 2
    ;;
esac
