#!/usr/bin/env python3
"""Preflight check script for the OFAC Payment Screening stack."""

import argparse
import shutil
import subprocess
import sys
import urllib.request


def _pass(msg: str) -> None:
    print(f"\033[92m[PASS] {msg}\033[0m")


def _fail(msg: str) -> None:
    print(f"\033[91m[FAIL] {msg}\033[0m")


def _warn(msg: str) -> None:
    print(f"\033[93m[WARN] {msg}\033[0m")


def check_command(command: str, display_name: str) -> bool:
    if shutil.which(command):
        _pass(f"{display_name} is available")
        return True
    _fail(f"{display_name} is not available in PATH")
    return False


def check_http(url: str, display_name: str) -> None:
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=8):
            pass
        _pass(f"{display_name} is reachable")
    except Exception:
        _warn(f"{display_name} is not reachable right now ({url})")


def main() -> None:
    parser = argparse.ArgumentParser(description="OFAC stack preflight checks")
    parser.add_argument(
        "--mode",
        choices=["local", "docker", "all"],
        default="all",
        help="Which checks to run (default: all)",
    )
    args = parser.parse_args()

    print(f"\033[96mRunning preflight checks in mode: {args.mode}\033[0m")
    failed = False

    if args.mode in ("local", "all"):
        if not check_command("python", "Python"):
            failed = True
        if not check_command("mvn", "Maven"):
            failed = True
        if not check_command("npm", "npm"):
            failed = True
        check_http("https://registry.npmjs.org", "npm registry")
        check_http("https://pypi.org", "PyPI")

    if args.mode in ("docker", "all"):
        if not check_command("docker", "Docker CLI"):
            failed = True
        else:
            try:
                subprocess.run(
                    ["docker", "info"],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                _pass("Docker daemon is running")
            except subprocess.CalledProcessError:
                _fail("Docker daemon is not reachable")
                failed = True

    if failed:
        print(
            "\033[91mPreflight completed with failures. Resolve failed checks before startup.\033[0m"
        )
        sys.exit(1)

    print("\033[92mPreflight completed successfully.\033[0m")


if __name__ == "__main__":
    main()
