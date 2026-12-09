"""Software watchdog & RAM-based heartbeat helpers for Datalogger services."""

from __future__ import annotations

import logging
import os
import tempfile
import time
from pathlib import Path
from typing import Iterable, Optional, Tuple

logger = logging.getLogger(__name__)


def get_heartbeat_dir() -> Path:
    """Return `/dev/shm` on Linux/Docker or system temp dir on Windows."""
    shm_dir = Path("/dev/shm")
    if shm_dir.is_dir():
        return shm_dir
    return Path(tempfile.gettempdir())


def get_heartbeat_path(name: str, base_dir: Optional[Path] = None) -> Path:
    """Return the heartbeat file path for a given service or worker name."""
    target_dir = base_dir or get_heartbeat_dir()
    return target_dir / f"datalogger_{name}_heartbeat"


def touch_heartbeat(name: str, base_dir: Optional[Path] = None) -> None:
    """Update the RAM heartbeat file timestamp without touching the SD card."""
    try:
        hb_path = get_heartbeat_path(name, base_dir=base_dir)
        hb_path.write_text(f"{time.time():.3f}\n", encoding="utf-8")
    except Exception as exc:
        logger.debug("Failed to update heartbeat '%s': %s", name, exc)


def is_heartbeat_fresh(
    name: str,
    max_age_sec: float,
    base_dir: Optional[Path] = None,
    now: Optional[float] = None,
) -> bool:
    """Return True if the heartbeat file exists and its mtime is within `max_age_sec`."""
    try:
        hb_path = get_heartbeat_path(name, base_dir=base_dir)
        if not hb_path.exists():
            return False
        current = time.time() if now is None else now
        age = current - hb_path.stat().st_mtime
        return age <= max_age_sec
    except Exception as exc:
        logger.debug("Failed to check heartbeat '%s': %s", name, exc)
        return False


def check_workers_health(
    workers: Iterable[Tuple[str, object, Optional[float]]],
    now: Optional[float] = None,
) -> Tuple[bool, str]:
    """Check thread liveness and optional monotonic heartbeat age for workers."""
    current = time.monotonic() if now is None else now

    for name, worker, max_age_sec in workers:
        if worker is None:
            continue

        is_alive_fn = getattr(worker, "is_alive", None)
        if callable(is_alive_fn) and not is_alive_fn():
            return False, f"Worker '{name}' stopped unexpectedly (is_alive=False)"

        if max_age_sec is not None:
            last_hb = getattr(worker, "last_heartbeat", None)
            if last_hb is not None:
                elapsed = current - last_hb
                if elapsed > max_age_sec:
                    return (
                        False,
                        f"Worker '{name}' stalled ({elapsed:.1f}s > {max_age_sec:.1f}s)",
                    )

    return True, "OK"
