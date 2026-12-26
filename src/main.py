"""Application entry point.

Phase 1: skeleton only — no GUI yet.  Instantiating the loader and the
stub separator verifies that imports are wired correctly.
"""

from __future__ import annotations

from app.audio.loader import AudioLoader
from app.core.separator_stub import SeparatorStub


def main() -> int:
    """Minimal entry point; returns a process exit code."""
    loader = AudioLoader()
    separator = SeparatorStub()
    print(  # noqa: T201
        f"audio-separator-gui skeleton ready: "
        f"{len(loader.supported_formats)} formats, separator={type(separator).__name__}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
