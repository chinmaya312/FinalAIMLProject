#!/usr/bin/env python3
"""Start the OFAC stack locally in separate terminal windows."""

import argparse
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ML_DIR = REPO_ROOT / "ml-service"
BACKEND_DIR = REPO_ROOT / "backend"
FRONTEND_DIR = REPO_ROOT / "frontend"


def wait_http_ok(url: str, max_attempts: int = 30, delay: int = 2) -> bool:
    for attempt in range(1, max_attempts + 1):
        try:
            with urllib.request.urlopen(url, timeout=5):
                pass
            print(f"\033[92m[OK] {url}\033[0m")
            return True
        except Exception:
            time.sleep(delay)
    print(f"\033[93m[WARN] Service did not become healthy in time: {url}\033[0m")
    return False


def assert_command(name: str) -> None:
    import shutil
    if not shutil.which(name):
        print(f"\033[91m[ERROR] Required command '{name}' was not found in PATH.\033[0m")
        sys.exit(1)


def open_terminal(command: str, title: str) -> None:
    """Open a new terminal window running the given command."""
    if sys.platform == "win32":
        subprocess.Popen(
            ["powershell", "-NoExit", "-Command", command],
            creationflags=subprocess.CREATE_NEW_CONSOLE,
        )
    else:
        # Linux/macOS: try common terminal emulators
        for terminal in ("gnome-terminal", "xterm", "osascript"):
            if terminal == "osascript":
                subprocess.Popen([
                    "osascript", "-e",
                    f'tell app "Terminal" to do script "{command}"',
                ])
                return
            import shutil
            if shutil.which(terminal):
                subprocess.Popen([terminal, "--", "bash", "-c", f"{command}; exec bash"])
                return
        print(f"\033[93m[WARN] Could not find a terminal emulator. Run manually: {command}\033[0m")


def main() -> None:
    parser = argparse.ArgumentParser(description="Start OFAC stack locally")
    parser.add_argument("--skip-install", action="store_true", help="Skip dependency installation")
    parser.add_argument("--skip-preflight", action="store_true", help="Skip preflight checks")
    args = parser.parse_args()

    assert_command("python")
    assert_command("mvn")
    assert_command("npm")

    if not args.skip_preflight:
        preflight = Path(__file__).parent / "preflight_check.py"
        result = subprocess.run([sys.executable, str(preflight), "--mode", "local"])
        if result.returncode != 0:
            sys.exit(result.returncode)

    venv_activate = ML_DIR / ".venv" / ("Scripts" if sys.platform == "win32" else "bin") / "activate"
    pip_install = "" if args.skip_install else "pip install -r requirements.txt && "
    npm_install = "" if args.skip_install else "npm install && "

    if sys.platform == "win32":
        venv_path = ML_DIR / ".venv" / "Scripts"
        ml_cmd = (
            f"Set-Location '{ML_DIR}'; "
            f"if (-not (Test-Path '.venv')) {{ python -m venv .venv }}; "
            f".\.venv\Scripts\Activate.ps1; "
            + ("" if args.skip_install else "pip install -r requirements.txt; ")
            + "uvicorn app.main:app --reload --port 8001 --app-dir ."
        )
        backend_cmd = f"Set-Location '{BACKEND_DIR}'; mvn spring-boot:run"
        frontend_cmd = (
            f"Set-Location '{FRONTEND_DIR}'; "
            + ("" if args.skip_install else "npm install; ")
            + "npm start"
        )
    else:
        ml_cmd = (
            f"cd '{ML_DIR}' && "
            f"[ -d .venv ] || python -m venv .venv && "
            f"source .venv/bin/activate && "
            + ("" if args.skip_install else "pip install -r requirements.txt && ")
            + "uvicorn app.main:app --reload --port 8001 --app-dir ."
        )
        backend_cmd = f"cd '{BACKEND_DIR}' && mvn spring-boot:run"
        frontend_cmd = (
            f"cd '{FRONTEND_DIR}' && "
            + ("" if args.skip_install else "npm install && ")
            + "npm start"
        )

    print("\033[96mStarting ML service, backend, and frontend in new terminals...\033[0m")
    open_terminal(ml_cmd, "ML Service")
    open_terminal(backend_cmd, "Backend")
    open_terminal(frontend_cmd, "Frontend")

    print("\033[96mWaiting for health checks...\033[0m")
    wait_http_ok("http://localhost:8001/health")
    wait_http_ok("http://localhost:8080/api/health")
    wait_http_ok("http://localhost:3000")

    print("\033[92mLocal stack startup flow completed.\033[0m")
    print("\033[93mTo stop services, close the spawned terminal windows.\033[0m")


if __name__ == "__main__":
    main()
