"""Configuration loading and path resolution."""

from __future__ import annotations

import json
from pathlib import Path

REQUIRED = {"obsid", "freq"}


def load_config(path: str | Path) -> tuple[dict, Path]:
    """Read a JSON configuration and resolve its relative path values."""
    config_path = Path(path).expanduser().resolve()
    with config_path.open(encoding="utf-8") as handle:
        config = json.load(handle)
    missing = REQUIRED - config.keys()
    if missing:
        raise ValueError(f"Missing required configuration keys: {', '.join(sorted(missing))}")
    for key in ("input_dir", "uv_dir", "info_dir", "image_dir", "dir_uv", "dir_info", "combined_uv"):
        if key in config and config[key] is not None:
            value = Path(config[key]).expanduser()
            if not value.is_absolute():
                value = (config_path.parent / value).resolve()
            config[key] = str(value)
    return config, config_path


def output_directory(config: dict, key: str, suffix: str = "") -> Path:
    """Return a configured output directory with an optional epoch suffix."""
    if key not in config:
        raise ValueError(f"Configuration does not define {key!r}")
    epoch = config.get("obsdate")
    return Path(f"{config[key]}_{epoch}{suffix}" if epoch else config[key])
