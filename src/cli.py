"""Command-line interface for atcaflow."""

from __future__ import annotations

import argparse
import json
from importlib import resources
from pathlib import Path

from . import __version__
from .config import load_config
from .workflows import calibrate, split_observation


def _write_template(path: Path) -> None:
    if path.exists():
        raise SystemExit(f"Refusing to overwrite existing file: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(resources.files("atcaflow").joinpath("templates/observation.json").read_text(), encoding="utf-8")
    print(f"Created configuration template: {path}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="atcaflow", description="ATCA MIRIAD reduction workflows.")
    parser.add_argument("--version", action="version", version=f"atcaflow {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="Create an observation JSON template.")
    init.add_argument("--config", type=Path, required=True)
    split = sub.add_parser("split", help="Split a uvindex log into epoch/source visibility data.")
    split.add_argument("--config", required=True)
    split.add_argument("--index-log", required=True, type=Path)
    split.add_argument("--interval-hours", type=float, default=12)
    cal = sub.add_parser("calibrate", help="Run bandpass and gain calibration.")
    cal.add_argument("--config", required=True)
    cal.add_argument("--stage", choices=("bandpass", "gain", "all"), default="all")
    args = parser.parse_args()
    if args.command == "init":
        _write_template(args.config.expanduser().resolve())
    else:
        config, _ = load_config(args.config)
        if args.command == "split":
            split_observation(config, args.index_log.expanduser().resolve(), args.interval_hours)
        else:
            calibrate(config, args.stage)


if __name__ == "__main__":
    main()
