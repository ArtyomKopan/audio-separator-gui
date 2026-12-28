"""Helper to locate the ``audio-separator`` CLI executable."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path


def resolve_cli_program(explicit: str | None = None) -> str:
    """Return a runnable path/command for the audio-separator CLI.

    Order:
      1. *explicit* value passed by the caller;
      2. ``audio-separator`` found on ``PATH``;
      3. ``Scripts\\audio-separator.exe`` next to the current Python
         (covers pip installs into venvs/conda envs not on ``PATH``).

    Raises:
        FileNotFoundError: when the CLI cannot be located.
    """
    if explicit:
        return explicit

    found = shutil.which("audio-separator")
    if found:
        return found

    python_dir = Path(sys.executable).parent
    candidates = (
        python_dir / "audio-separator.exe",  # venv: python.exe lives in Scripts
        python_dir / "Scripts" / "audio-separator.exe",  # conda/venv root
    )
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)

    raise FileNotFoundError(
        "audio-separator CLI not found. Install it with "
        "'pip install audio-separator' or set the executable path explicitly."
    )


__all__ = ["resolve_cli_program"]
