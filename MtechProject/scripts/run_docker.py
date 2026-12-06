#!/usr/bin/env python3
"""Start the OFAC stack using Docker Compose."""

import argparse
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
COMPOSE_FILE = REPO_ROOT / "infra" / "docker-compose.yml"


def wait_http_ok(url: str, max_attempts: int = 40, delay: int = 3) -> bool:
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Start OFAC stack with Docker Compose")
    parser.add_argument("--foreground", action="store_true", help="Run in foreground (not detached)")
    parser.add_argument("--skip-preflight", action="store_true", help="Skip preflight checks")
    args = parser.parse_args()

    assert_command("docker")

    if not args.skip_preflight:
        preflight = Path(__file__).parent / "preflight_check.py"
        result = subprocess.run([sys.executable, str(preflight), "--mode", "docker"])
        if result.returncode != 0:
            sys.exit(result.returncode)

    subprocess.run(["docker", "info"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    compose_cmd = ["docker", "compose", "-f", str(COMPOSE_FILE), "up", "--build"]

    if args.foreground:
        print("\033[96mStarting Docker stack in foreground...\033[0m")
        result = subprocess.run(compose_cmd)
        sys.exit(result.returncode)

    print("\033[96mStarting Docker stack in detached mode...\033[0m")
    subprocess.run(compose_cmd + ["-d"], check=True)

    print("\033[96mCompose status:\033[0m")
    subprocess.run(["docker", "compose", "-f", str(COMPOSE_FILE), "ps"])

    print("\033[96mWaiting for health checks...\033[0m")
    wait_http_ok("http://localhost:8001/health")
    wait_http_ok("http://localhost:8080/api/health")
    wait_http_ok("http://localhost:3000")

    print("\033[92mDocker stack startup flow completed.\033[0m")
    print("\033[93mUse scripts/stop_docker.py to stop the stack.\033[0m")


if __name__ == "__main__":
    main()
