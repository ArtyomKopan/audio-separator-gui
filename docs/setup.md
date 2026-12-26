# Setup Notes (Phase 1)

## Environment

- Python: **3.12+** (dev machine uses conda env `SolutionSpacy`,
  Python 3.12.11).
- All dependencies are pinned in `requirements.txt`; install with
  `python -m pip install -r requirements.txt`.

## ffmpeg

MP3 export requires **ffmpeg as an external dependency** — it is *not*
bundled. Ensure `ffmpeg` is on `PATH` on Windows 10 (e.g. via
`winget install ffmpeg` or a manual download). The GUI will surface a
warning when MP3 export is requested without ffmpeg available
(implemented in a later phase).

## Tests

- Unit tests (mocked): `pytest test/unit`
- Integration tests use real audio files generated into `temp/`
  (git-ignored). Create fixtures with:

      python test/tools/make_fixtures.py

  Tests skip automatically when the fixture is missing.

## Quality gates

    python -m pytest
    python -m pylint src test   # must be >= 8.0, 0 errors
