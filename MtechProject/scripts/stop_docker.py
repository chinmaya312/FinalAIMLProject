#!/usr/bin/env python3
"""Stop the OFAC Docker Compose stack."""

import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
COMPOSE_FILE = REPO_ROOT / "infra" / "docker-compose.yml"


def main() -> None:
    if not shutil.which("docker"):
        print("\033[91m[ERROR] Required command 'docker' was not found in PATH.\033[0m")
        sys.exit(1)

    subprocess.run(
        ["docker", "compose", "-f", str(COMPOSE_FILE), "down"],
        check=True,
    )
    print("\033[92mDocker stack stopped.\033[0m")


if __name__ == "__main__":
    main()
