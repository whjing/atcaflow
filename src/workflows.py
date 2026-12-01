"""Implement the maintained ATCA MIRIAD processing stages."""

from __future__ import annotations

from datetime import datetime, timedelta
import re
import shutil
from pathlib import Path

from .config import output_directory
from .miriad import require_commands, reset_directory, run


def observation_groups(index_log: Path, interval_hours: float = 12) -> list[dict]:
    """Parse a MIRIAD uvindex log into time-contiguous observation groups."""
    rows = []
    for raw in index_log.read_text(encoding="utf-8").splitlines():
        parts = raw.split()
        if len(parts) < 3 or not re.match(r"^\d{2}[A-Z]{3}", parts[0]):
            continue
        try:
            timestamp = datetime.strptime(parts[0], "%y%b%d:%H:%M:%S.%f")
        except ValueError:
            continue
        rows.append((timestamp, re.sub(r"_[0-9]+$", "", parts[1]).lower(), parts[2].lower()))
    rows.sort()
    groups: list[dict] = []
    for row in rows:
        if not groups or (row[0] - groups[-1]["start"]).total_seconds() > interval_hours * 3600:
            groups.append({"start": row[0], "rows": []})
        groups[-1]["rows"].append(row)
    return groups


def split_observation(config: dict, index_log: Path, interval_hours: float = 12) -> None:
    """Split a combined MIRIAD visibility by epoch and source."""
    require_commands("uvsplit")
    source_vis = Path(config.get("combined_uv") or Path(config["dir_uv"]) / f"{config['obsid']}.uv")
    destination_root = Path(config.get("uv_dir", config["dir_uv"]))
    info_dir = Path(config["dir_info"])
    info_dir.mkdir(parents=True, exist_ok=True)
    selection = config.get("select_src") or []
    selected = set(selection.split(",") if isinstance(selection, str) else selection)
    for group in observation_groups(index_log, interval_hours):
        tag = group["start"].strftime("%y%m%d")
        start = (group["start"] - timedelta(minutes=10)).strftime("%y%b%d:%H:%M:%S.0").upper()
        end = (group["rows"][-1][0] + timedelta(minutes=10)).strftime("%y%b%d:%H:%M:%S.0").upper()
        sources = sorted({row[1] for row in group["rows"]})
        if selected:
            sources = [source for source in sources if source in selected]
        if not sources:
            continue
        output = Path(f"{destination_root}_{tag}")
        reset_directory(output)
        for source in sources:
            run(["uvsplit", f"vis={source_vis}", f"select=time({start},{end}),source({source}*)", "options=mosaic,clobber"])
            generated = Path(f"{source}.{config['freq']}")
            if generated.exists():
                shutil.move(str(generated), output / f"{source}.{tag}.{config['freq']}")


def calibrate(config: dict, stage: str = "all") -> None:
    """Run the configured bandpass, gain and target calibration stages."""
    require_commands("uvaver", "mfcal", "gpcal", "gpcopy", "gpboot", "pgflag")
    epoch = config.get("obsdate")
    if not epoch:
        raise ValueError("calibrate requires obsdate in the configuration")
    uv_dir = output_directory(config, "uv_dir")
    info_dir = output_directory(config, "info_dir")
    info_dir.mkdir(parents=True, exist_ok=True)
    frequency = config["freq"]
    bandpass = config["bpcal"]
    gain = config["gpcal"]
    if stage in {"bandpass", "all"}:
        source = uv_dir / f"{bandpass}.{epoch}.{frequency}"
        work = Path(f"{source}.uv")
        shutil.rmtree(work, ignore_errors=True)
        run(["uvaver", f"vis={source}", f"out={work}"])
        run(["mfcal", f"vis={work}", "interval=0.1"])
        run(["gpcal", f"vis={work}", "interval=0.1", "nfbin=4", "options=xyvary"])
    if stage in {"gain", "all"}:
        bandpass_uv = uv_dir / f"{bandpass}.{epoch}.{frequency}.uv"
        source = uv_dir / f"{gain}.{epoch}.{frequency}"
        work = Path(f"{source}.uv")
        shutil.rmtree(work, ignore_errors=True)
        run(["uvaver", f"vis={source}", f"out={work}"])
        run(["gpcopy", f"vis={bandpass_uv}", f"out={work}"])
        run(["gpcal", f"vis={work}", "interval=0.1", "nfbin=4", "options=xyvary,qusolve"])
        run(["gpboot", f"vis={work}", f"cal={bandpass_uv}"])

