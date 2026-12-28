"""Resource checks: disk space, VRAM, ffmpeg availability."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

#: Minimum free disk space for model download, in bytes.
DISK_MIN_FREE_BYTES = 10 * 1024**3

#: Minimum VRAM for comfortable inference, in bytes.
VRAM_MIN_BYTES = 4 * 1024**3


def free_disk_bytes(path: Path | str) -> int | None:
    """Free space in bytes on the drive holding *path*, or ``None``."""
    try:
        return shutil.disk_usage(str(path)).free
    except OSError:
        return None


def check_disk_space(model_dir: Path | str,
                     min_free: int = DISK_MIN_FREE_BYTES) -> str | None:
    """Return a warning string when free disk space is below *min_free*."""
    free = free_disk_bytes(model_dir)
    if free is None:
        return None
    if free < min_free:
        return (
            f"Low disk space: {free / 1024**3:.1f} GB free, "
            f"need at least {min_free / 1024**3:.0f} GB to download models."
        )
    return None


def total_vram_bytes() -> int | None:
    """Total VRAM of the first NVIDIA GPU, or ``None`` when unavailable."""
    nvidia_smi = shutil.which("nvidia-smi")
    if nvidia_smi is None:
        return None
    try:
        result = subprocess.run(
            [nvidia_smi, "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, check=False, timeout=10,
        )
        first_line = result.stdout.strip().splitlines()[0]
        return int(float(first_line.split(",")[0].strip())) * 1024**2
    except (IndexError, OSError, ValueError):
        return None


def check_vram(min_vram: int = VRAM_MIN_BYTES) -> str | None:
    """Return a warning string when VRAM is insufficient or absent."""
    vram = total_vram_bytes()
    if vram is None:
        return (
            "No NVIDIA GPU detected - separation will run in CPU mode "
            "and will be much slower."
        )
    if vram < min_vram:
        return (
            f"Low VRAM: {vram / 1024**3:.1f} GB detected, "
            f"{min_vram / 1024**3:.0f} GB recommended for large models."
        )
    return None


def model_file_dir() -> Path:
    """Model directory the audio-separator CLI will use."""
    env = os.environ.get("AUDIO_SEPARATOR_MODEL_DIR")
    if env:
        return Path(env)
    return Path(tempfile.gettempdir()) / "audio-separator-models"


def is_ffmpeg_available() -> bool:
    """True when an ``ffmpeg`` executable is on ``PATH``."""
    return shutil.which("ffmpeg") is not None


__all__ = [
    "DISK_MIN_FREE_BYTES",
    "VRAM_MIN_BYTES",
    "check_disk_space",
    "check_vram",
    "free_disk_bytes",
    "is_ffmpeg_available",
    "model_file_dir",
    "total_vram_bytes",
]
