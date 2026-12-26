# Setup Notes

## Environment

- Python: **3.12+** (dev machine uses conda env `SolutionSpacy`,
  Python 3.12.11).
- All dependencies are pinned in `requirements.txt`; install with
  `python -m pip install -r requirements.txt`.
- **PySide6 is pinned to 6.9.3**: versions ≥ 6.10 fail to load `QtCore`
  on this machine (WinError 127 — dynamic `icuuc.dll` dependency clashes
  with the system ICU). If you upgrade, verify `import PySide6.QtCore`
  first.
- `pytest-qt` is used for widget tests (offscreen-capable; set
  `QT_QPA_PLATFORM=offscreen` for headless runs).

## ffmpeg

MP3 export requires **ffmpeg as an external dependency** — it is *not*
bundled. Ensure `ffmpeg` is on `PATH` on Windows 10 (e.g. via
`winget install ffmpeg`). The `audio-separator` CLI detects it at
startup and logs `FFmpeg installed: ...`.

## Model catalog cache

The supported-models list is cached as JSON under
`QStandardPaths.AppLocalDataLocation` (Windows:
`%LOCALAPPDATA%\<org>\<app>\model_cache.json`). A stale cache is served
when the library cannot be imported / fetch fails (offline mode).

## CLI isolation

Separation runs in a separate process: the `audio-separator` console
script (installed with the `audio-separator` pip package) invoked via
`QProcess`. Ensure the script is on `PATH` (the pip `Scripts` dir) or
configure the executable path.

## Tests

- Unit tests (mocked): `pytest test/unit`
- Integration tests use real audio files generated into `temp/`
  (git-ignored). Create fixtures with:

      python test/tools/make_fixtures.py

  Tests skip automatically when the fixture is missing.

## Quality gates

    python -m pytest
    python -m pylint src test   # must be >= 8.0, 0 errors
