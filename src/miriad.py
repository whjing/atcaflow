"""Small, auditable wrapper around external MIRIAD commands."""

from __future__ import annotations

import logging
import shutil
import subprocess
from pathlib import Path


def require_commands(*commands: str) -> None:
    missing = [command for command in commands if shutil.which(command) is None]
    if missing:
        raise RuntimeError("Required MIRIAD commands are unavailable: " + ", ".join(missing))


def run(command: list[str], *, cwd: Path | None = None) -> None:
    logging.info("$ %s", " ".join(command))
    subprocess.run(command, cwd=cwd, check=True)


def reset_directory(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)
