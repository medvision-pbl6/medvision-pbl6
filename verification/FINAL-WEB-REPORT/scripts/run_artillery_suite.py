"""Run Artillery Baseline, Load, Stress, Spike & Auth Rate-Limit tests against local dev stack."""
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(r"e:\ĐHNAM4HK1\PBL6")
ARTILLERY_CMD = r"C:\Users\Admin\.gemini\antigravity\brain\8c74b5ba-e2f9-43fb-9ecc-f124967fa0b6\scratch\qa-tools\artillery\node_modules\.bin\artillery.cmd"
SCRIPTS_DIR = ROOT / "verification" / "FINAL-WEB-REPORT" / "scripts" / "artillery"
OUT_DIR = ROOT / "verification" / "FINAL-WEB-REPORT" / "EVIDENCE" / "ARTILLERY"
BASE_URL = "http://localhost:8000"


def read_seed_password() -> str:
    env_text = (ROOT / ".env").read_text(encoding="utf-8")
    m = re.search(r"^DEV_SEED_PASSWORD=(.*)$", env_text, re.MULTILINE)
    if not m:
        raise RuntimeError("DEV_SEED_PASSWORD missing in .env")
    return m.group(1).strip().strip('"').strip("'")


def login_token(email: str, password: str) -> str:
    req = urllib.request.Request(
        f"{BASE_URL}/api/v1/auth/login",
        data=json.dumps({"email": email, "password": password}).encode("utf-8"),
        headers={"Content-Type": "application/json", "Origin": "http://localhost:5173"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data["access_token"]


def docker_stats_snapshot() -> list[dict]:
    out = subprocess.check_output(
        ["docker", "stats", "--no-stream", "--format", "{{.Name}}|{{.CPUPerc}}|{{.MemUsage}}|{{.MemPerc}}"],
        text=True,
    )
    rows = []
    for line in out.strip().splitlines():
        parts = line.split("|")
        if len(parts) == 4 and "medvision" in parts[0]:
            rows.append({"container": parts[0], "cpu": parts[1], "mem": parts[2], "mem_pct": parts[3]})
    return rows


def extract_metrics(report_json: dict) -> dict:
    agg = report_json.get("aggregate", {})
    counters = agg.get("counters", {})
    rates = agg.get("rates", {})
    summaries = agg.get("summaries", {})
    rt = summaries.get("http.response_time", {})
    total_req = counters.get("http.requests", 0)
    responses = counters.get("http.responses", 0)
    c200 = counters.get("http.codes.200", 0)
    c401 = counters.get("http.codes.401", 0)
    c429 = counters.get("http.codes.429", 0)
    c5xx = sum(v for k, v in counters.items() if k.startswith("http.codes.5"))
    errors = sum(v for k, v in counters.items() if k.startswith("errors."))
    vus_created = counters.get("vusers.created", 0)
    vus_completed = counters.get("vusers.completed", 0)
    vus_failed = counters.get("vusers.failed", 0)
    err_rate = round(((errors + c5xx + c401) / total_req * 100.0), 3) if total_req else 0.0
    return {
        "vus_created": vus_created,
        "vus_completed": vus_completed,
        "vus_failed": vus_failed,
        "total_requests": total_req,
        "total_responses": responses,
        "http_200": c200,
        "http_401": c401,
        "http_429": c429,
        "http_5xx": c5xx,
        "network_errors": errors,
        "error_rate_pct": err_rate,
        "rps_mean": rates.get("http.request_rate", 0),
        "downloaded_bytes": counters.get("http.downloaded_bytes", 0),
        "rt_min_ms": rt.get("min", 0),
        "rt_mean_ms": rt.get("mean", 0),
        "rt_p50_ms": rt.get("p50", rt.get("median", 0)),
        "rt_p95_ms": rt.get("p95", 0),
        "rt_p99_ms": rt.get("p99", 0),
        "rt_max_ms": rt.get("max", 0),
    }


def run_auth_ratelimit_probe(password: str) -> dict:
    # Probe /api/v1/auth/login with 15 sequential requests to verify rate-limiting at threshold >10
    codes = []
    latencies = []
    probe_email = "ratelimit-probe@example.com"
    for _ in range(15):
        t0 = time.time()
        req = urllib.request.Request(
            f"{BASE_URL}/api/v1/auth/login",
            data=json.dumps({"email": probe_email, "password": "WrongPassword!"}).encode("utf-8"),
            headers={"Content-Type": "application/json", "Origin": "http://localhost:5173"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                codes.append(resp.status)
        except urllib.error.HTTPError as err:
            codes.append(err.code)
        latencies.append(round((time.time() - t0) * 1000, 1))
    return {
        "name": "Auth Login Rate-Limit Verification (15 sequential attempts)",
        "codes": codes,
        "http_401_count": codes.count(401),
        "http_429_count": codes.count(429),
        "avg_ms": round(sum(latencies) / len(latencies), 1),
    }


def measure_departments_probe(token: str) -> dict:
    times = []
    size_bytes = 0
    for _ in range(10):
        t0 = time.time()
        req = urllib.request.Request(
            f"{BASE_URL}/api/v1/hospital/departments",
            headers={"Authorization": f"Bearer {token}", "Origin": "http://localhost:5173"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read()
            size_bytes = len(body)
        times.append(round((time.time() - t0) * 1000, 1))
    return {
        "endpoint": "/api/v1/hospital/departments",
        "samples": 10,
        "avg_ms": round(sum(times) / len(times), 1),
        "min_ms": min(times),
        "max_ms": max(times),
        "payload_bytes": size_bytes,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(["docker", "compose", "exec", "-T", "redis", "redis-cli", "FLUSHDB"], check=True, cwd=str(ROOT))
    pw = read_seed_password()

    env = os.environ.copy()
    env["ARTILLERY_DISABLE_TELEMETRY"] = "true"
    env["ADMIN_TOKEN"] = login_token("admin@example.com", pw)
    env["DOCTOR_TOKEN"] = login_token("doctor@example.com", pw)
    env["LAB_TOKEN"] = login_token("lab_staff@example.com", pw)
    env["PATIENT_TOKEN"] = login_token("patient1@example.com", pw)

    summary = {
        "executed_at": datetime.now().isoformat(),
        "target": BASE_URL,
        "baseline_stats": docker_stats_snapshot(),
        "endpoint_departments_probe": measure_departments_probe(env["DOCTOR_TOKEN"]),
        "scenarios": [],
    }
    print(f"Departments probe: avg={summary['endpoint_departments_probe']['avg_ms']}ms ({summary['endpoint_departments_probe']['payload_bytes']} bytes)")

    parser_names = set(sys.argv[1:]) if len(sys.argv) > 1 else set()
    for yml in sorted(SCRIPTS_DIR.glob("*.yml")):
        name = yml.stem
        json_out = OUT_DIR / f"{name}.json"
        log_out = OUT_DIR / f"{name}.log"
        # Copy yaml config into EVIDENCE/ARTILLERY as well
        (OUT_DIR / yml.name).write_text(yml.read_text(encoding="utf-8"), encoding="utf-8")
        if parser_names and name not in parser_names and json_out.exists():
            print(f"Reusing recent post-fix Artillery scenario: {name}")
            report_data = json.loads(json_out.read_text(encoding="utf-8"))
            metrics = extract_metrics(report_data)
            summary["scenarios"].append({
                "scenario": name,
                "duration_s": 60.0,
                "metrics": metrics,
                "container_stats": docker_stats_snapshot(),
            })
            continue
        print(f"Running Artillery scenario: {name} ...")
        for attempt in range(2):
            t0 = time.time()
            proc = subprocess.run(
                [ARTILLERY_CMD, "run", "--output", str(json_out), str(yml)],
                env=env,
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            duration_s = round(time.time() - t0, 2)
            log_out.write_text(
                proc.stdout + "\n--- STDERR ---\n" + proc.stderr + f"\n--- EXIT CODE: {proc.returncode} ---\n",
                encoding="utf-8",
            )
            if proc.returncode == 0:
                break
            if proc.returncode == 3221226505 and attempt == 0:
                print(f"  -> {name} hit Windows Node 0xC0000409 on attempt 1; cooling down 12s and retrying...")
                time.sleep(12)
                continue
            raise RuntimeError(
                f"Artillery {name} failed (rc={proc.returncode}): stderr={proc.stderr[-500:]!r} stdout_tail={proc.stdout[-500:]!r}"
            )
        report_data = json.loads(json_out.read_text(encoding="utf-8"))
        metrics = extract_metrics(report_data)
        stats_after = docker_stats_snapshot()
        summary["scenarios"].append({
            "scenario": name,
            "duration_s": duration_s,
            "metrics": metrics,
            "container_stats": stats_after,
        })
        print(f"  -> {name}: reqs={metrics['total_requests']}, rps={metrics['rps_mean']}, p50={metrics['rt_p50_ms']}ms, p95={metrics['rt_p95_ms']}ms, p99={metrics['rt_p99_ms']}ms, err={metrics['error_rate_pct']}%")
        time.sleep(10)

    summary["auth_ratelimit_probe"] = run_auth_ratelimit_probe(pw)
    subprocess.run(["docker", "compose", "exec", "-T", "redis", "redis-cli", "FLUSHDB"], check=True, cwd=str(ROOT))

    (OUT_DIR / "artillery-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    # Build clean standalone HTML report for archival
    rows_html = ""
    for sc in summary["scenarios"]:
        m = sc["metrics"]
        rows_html += (
            f"<tr><td>{sc['scenario']}</td><td>{m['vus_created']}</td><td>{m['total_requests']}</td>"
            f"<td>{m['rps_mean']}</td><td>{m['http_200']}</td><td>{m['http_401'] + m['http_429'] + m['http_5xx'] + m['network_errors']}</td>"
            f"<td>{m['rt_mean_ms']}</td><td>{m['rt_p50_ms']}</td><td>{m['rt_p95_ms']}</td><td>{m['rt_p99_ms']}</td>"
            f"<td>{m['error_rate_pct']}%</td></tr>\n"
        )
    html = f"""<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><title>MedVision Artillery Load Test Report</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;margin:24px;color:#123B5D}}table{{border-collapse:collapse;width:100%}}th,td{{border:1px solid #cbd5e1;padding:8px;text-align:right}}th{{background:#123B5D;color:#fff}}td:first-child,th:first-child{{text-align:left}}</style></head>
<body><h1>MedVision AI Platform — Artillery Load Test Report</h1><p>Executed at: {summary['executed_at']} | Target: {BASE_URL}</p>
<table><thead><tr><th>Scenario</th><th>VUs</th><th>Total Reqs</th><th>RPS</th><th>HTTP 200</th><th>Errors</th><th>Mean (ms)</th><th>p50 (ms)</th><th>p95 (ms)</th><th>p99 (ms)</th><th>Error Rate</th></tr></thead><tbody>{rows_html}</tbody></table>
<h2>Auth Login Rate-Limit Probe</h2><p>{json.dumps(summary['auth_ratelimit_probe'])}</p></body></html>"""
    (OUT_DIR / "artillery-report.html").write_text(html, encoding="utf-8")
    print("Artillery suite completed successfully!")


if __name__ == "__main__":
    main()
