"""Reproducible loopback smoke for the local Streamlit gate (no operator token)."""
from __future__ import annotations

import http.client
import json
import os
import platform
import socket
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "opportunity-radar-001" / "evidence" / "streamlit-smoke.txt"


def _source_commit() -> str:
    value = os.environ.get("GITHUB_SHA")
    if value:
        return value
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True, timeout=5,
        )
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "UNAVAILABLE"


def _pull_request_head() -> str:
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if event_path:
        try:
            event = json.loads(Path(event_path).read_text(encoding="utf-8"))
            return event.get("pull_request", {}).get("head", {}).get("sha") or "NOT_A_PULL_REQUEST"
        except (OSError, ValueError, TypeError):
            return "UNAVAILABLE"
    return "NOT_AVAILABLE"


def _free_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _request(port: int, path: str) -> tuple[int, str]:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        body = response.read(256).decode("utf-8", errors="replace").strip()
        return response.status, body
    finally:
        connection.close()


def main() -> int:
    port = _free_loopback_port()
    with tempfile.TemporaryDirectory(prefix="ics-streamlit-smoke-") as folder:
        database = Path(folder) / "ICS-Studio" / "studio.sqlite3"
        env = os.environ.copy()
        for key in tuple(env):
            if key.startswith("ICS_"):
                env.pop(key, None)
        # The temporary LOCALAPPDATA makes the app's normal default path canonical
        # for this isolated run; no operational profile or database is touched.
        env["LOCALAPPDATA"] = folder
        env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
        command = [
            sys.executable, "-m", "streamlit", "run", str(ROOT / "streamlit_app.py"),
            "--server.address", "127.0.0.1",
            "--server.port", str(port),
            "--server.headless", "true",
            "--browser.gatherUsageStats", "false",
        ]
        started = datetime.now(timezone.utc).isoformat(timespec="seconds")
        health_status = None
        health_body = ""
        app_status = None
        app_body = ""
        server_error = None
        with tempfile.TemporaryFile(mode="w+t", encoding="utf-8") as server_log:
            process = subprocess.Popen(
                command, cwd=ROOT, env=env, stdout=server_log,
                stderr=subprocess.STDOUT, text=True,
            )
            try:
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline:
                    if process.poll() is not None:
                        server_error = f"server exited early with code {process.returncode}"
                        break
                    try:
                        health_status, health_body = _request(port, "/_stcore/health")
                        break
                    except (OSError, http.client.HTTPException):
                        time.sleep(0.25)
                if health_status is None and server_error is None:
                    server_error = "health endpoint did not become ready within 30 seconds"
                if health_status == 200 and health_body.lower() == "ok":
                    app_status, app_body = _request(port, "/")
            finally:
                if process.poll() is None:
                    process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
            server_log.seek(0)
            server_output = server_log.read()

        database_created = database.exists()
        passed = (
            server_error is None
            and health_status == 200
            and health_body.lower() == "ok"
            and app_status == 200
            and not database_created
        )
        lines = [
            "Opportunity Radar local Streamlit HTTP smoke",
            f"result={'PASS' if passed else 'FAIL'}",
            f"tested_merge_commit={_source_commit()}",
            f"pull_request_head_commit={_pull_request_head()}",
            f"started_utc={started}",
            f"python={platform.python_version()}",
            f"platform={platform.platform()}",
            "operator_token=ABSENT",
            "bind=127.0.0.1",
            "command=" + " ".join(command),
            "health_endpoint=GET /_stcore/health",
            f"health_http_status={health_status}",
            f"health_response={health_body!r}",
            "app_endpoint=GET /",
            f"app_http_status={app_status}",
            f"app_response_prefix={app_body[:80]!r}",
            f"database_created_without_token={'yes' if database_created else 'no'}",
            f"server_error={server_error or 'none'}",
            "external_provider_calls=NOT_ENABLED_BY_UNAUTHENTICATED_APP_GATE",
            "harness_exit_code=" + ("0" if passed else "1"),
        ]
        if not passed and server_output:
            safe_tail = "\n".join(server_output.splitlines()[-20:])
            lines.append("server_log_tail=" + safe_tail.replace("\r", ""))
        report = "\n".join(lines) + "\n"
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(report, encoding="utf-8", newline="\n")
        print(report, end="")
        return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
