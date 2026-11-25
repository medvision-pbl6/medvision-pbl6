"""Sanitized WSL2 + Vite + Headless Chrome 10-Role E2E Orchestrator.

Starts FastAPI (:8000) + durable PostgreSQL AI/Hermes job drain loop inside WSL2,
starts Vite Frontend (:5173) on the host, runs `run_rbac_e2e_audit.mjs`, and
guarantees process cleanup in `finally`.

All credentials are read from environment variables (no hardcoded secrets or
machine-specific user profile paths).
"""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parents[2]
FRONTEND_DIR = REPO_ROOT / "frontend"


def wait_http(url: str, label: str, timeout: float = 35.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2.5) as resp:
                if resp.status < 500:
                    print(f"[READY] {label}: {url} -> {resp.status}", flush=True)
                    return
        except Exception:
            pass
        time.sleep(0.4)
    raise RuntimeError(f"Timed out waiting for {label} at {url}")


def to_wsl_path(win_path: Path) -> str:
    drive = win_path.drive.rstrip(":").lower()
    rest = win_path.as_posix().split(":/", 1)[1]
    return f"/mnt/{drive}/{rest}"


def main() -> None:
    dev_seed_password = os.environ.get("DEV_SEED_PASSWORD", "")
    auth_secret_key = os.environ.get("AUTH_SECRET_KEY", "")
    db_url = os.environ.get("DATABASE_URL", "postgresql+psycopg://medvision:CHANGE_ME_DEV@127.0.0.1:5432/medvision_uat")
    redis_url = os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/2")
    if len(dev_seed_password) < 12 or len(auth_secret_key) < 32:
        raise RuntimeError("Set DEV_SEED_PASSWORD (>=12 chars) and AUTH_SECRET_KEY (>=32 chars) before running.")

    wsl_backend_dir = to_wsl_path(REPO_ROOT / "backend")

    wsl_info_script = f"""
set -e
IP=$(hostname -I | awk '{{print $1}}')
echo "WSL_IP=$IP"
export APP_ENV=development
export DATABASE_URL="{db_url}"
export REDIS_URL="{redis_url}"
cd "{wsl_backend_dir}"
PYTHONPATH=. "$HOME/.medvision-venv/bin/python" -c "import base64; from tests.test_imaging import synthetic_dicom; print('DICOM_B64=' + base64.b64encode(synthetic_dicom()).decode())"
"""
    info_proc = subprocess.run(
        ["wsl", "-d", "Ubuntu", "--", "bash", "-c", "tr -d '\\r' | bash"],
        input=wsl_info_script.encode("utf-8"),
        capture_output=True,
        check=True,
    )
    wsl_ip = ""
    dicom_b64 = ""
    for line in info_proc.stdout.decode("utf-8").splitlines():
        if line.startswith("WSL_IP="):
            wsl_ip = line.split("=", 1)[1].strip()
        elif line.startswith("DICOM_B64="):
            dicom_b64 = line.split("=", 1)[1].strip()
    assert wsl_ip and dicom_b64, "Failed to resolve WSL_IP or DICOM_B64"

    backend_script = f"""
set -e
export PATH="$HOME/.medvision-venv/bin:$HOME/.local/bin:$PATH"
export PYTHONPATH="{wsl_backend_dir}"
export PYTHONUNBUFFERED=1
export APP_ENV=development
export DATABASE_URL="{db_url}"
export REDIS_URL="{redis_url}"
export CORS_ORIGINS="http://localhost:5173"
export AUTH_SECRET_KEY="{auth_secret_key}"
export DEV_SEED_PASSWORD="{dev_seed_password}"
export INTEGRATION_MODE="mock"
export STORAGE_ROOT="/tmp/medvision-storage-uat"
mkdir -p "$STORAGE_ROOT"
pkill -f "uvicorn app.main:app --host 0.0.0.0 --port 8000" || true
pkill -f "medvision_uat_drain_loop" || true
cd "{wsl_backend_dir}"

python -c "
import asyncio
# medvision_uat_drain_loop
from app.workers.tasks import drain
async def loop():
    while True:
        try:
            await drain()
        except Exception as e:
            print('DRAIN_ERR:', e, flush=True)
        await asyncio.sleep(0.8)
asyncio.run(loop())
" &

exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --log-level warning
"""
    backend_proc = subprocess.Popen(
        ["wsl", "-d", "Ubuntu", "--", "bash", "-c", "tr -d '\\r' | bash"],
        stdin=subprocess.PIPE,
    )
    assert backend_proc.stdin is not None
    backend_proc.stdin.write(backend_script.encode("utf-8"))
    backend_proc.stdin.close()

    vite_env = {**os.environ, "VITE_API_BASE_URL": "http://localhost:8000"}
    vite_proc = subprocess.Popen(
        ["npm.cmd", "run", "dev", "--", "--host", "localhost", "--port", "5173", "--strictPort"],
        cwd=str(FRONTEND_DIR),
        env=vite_env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.STDOUT,
    )

    try:
        wait_http(f"http://{wsl_ip}:8000/api/v1/health", "FastAPI Backend (WSL2)")
        wait_http("http://localhost:5173/login", "Vite Frontend (localhost:5173)")

        e2e_env = {
            **os.environ,
            "DEV_SEED_PASSWORD": dev_seed_password,
            "WSL_BACKEND_HOST": wsl_ip,
            "WSL_BACKEND_PORT": "8000",
            "FRONTEND_URL": "http://localhost:5173",
            "SYNTHETIC_DICOM_B64": dicom_b64,
            "OUT_DIR": str(SCRIPTS_DIR.parent),
        }
        e2e_res = subprocess.run(
            ["node", str(SCRIPTS_DIR / "run_rbac_e2e_audit.mjs")],
            cwd=str(FRONTEND_DIR),
            env=e2e_env,
        )
        if e2e_res.returncode != 0:
            sys.exit(e2e_res.returncode)
    finally:
        print("[CLEANUP] Stopping Vite & WSL2 FastAPI/worker processes...", flush=True)
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(vite_proc.pid)], capture_output=True)
        subprocess.run(
            [
                "wsl",
                "-d",
                "Ubuntu",
                "--",
                "bash",
                "-c",
                "pkill -f 'uvicorn app.main:app --host 0.0.0.0 --port 8000' || true; pkill -f 'medvision_uat_drain_loop' || true",
            ],
            capture_output=True,
        )
        backend_proc.terminate()


if __name__ == "__main__":
    main()
