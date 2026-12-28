"""Integration test: real audio-separator CLI run on the tiny fixture.

Runs automatically when the fixture exists; the 1_HP-UVR model is cached
after the first run.  Skipped when the fixture is missing.
"""

# pylint: disable=missing-function-docstring,unused-argument
from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import QEventLoop, QTimer

from app.core.cli_resolver import resolve_cli_program
from app.core.qprocess_runner import QProcessRunner
from app.models.common import SeparationOptions

FIXTURE = Path("temp/fixtures/sine_1s.wav")
MODEL = "1_HP-UVR.pth"


def _fixture() -> Path | None:
    if not FIXTURE.is_file():
        return None
    return FIXTURE


def test_real_cli_separation(qtbot):
    """Run the actual CLI via QProcess and collect two stems."""
    if _fixture() is None:
        pytest.skip("fixture not found: run test/tools/make_fixtures.py")

    runner = QProcessRunner()
    out_dir = Path("temp/sepout_integration")
    options = SeparationOptions(model_filename=MODEL, output_dir=out_dir)
    audio = _fixture()

    finished = []
    failures = []
    runner.finishedWithStems.connect(finished.append)
    runner.failed.connect(failures.append)

    runner.run(options, audio)

    loop = QEventLoop()

    def _check() -> None:
        if finished or failures:
            loop.quit()

    timer = QTimer()
    timer.timeout.connect(_check)
    timer.start(200)
    watchdog = QTimer()
    watchdog.setSingleShot(True)
    watchdog.timeout.connect(loop.quit)
    watchdog.start(300_000)  # 5 min: enough for first model download
    loop.exec()

    assert not failures, failures
    names = {s.name for s in finished[0]}
    assert "Vocals" in names
    assert "Instrumental" in names


def test_cli_resolvable() -> None:
    assert "audio-separator" in resolve_cli_program().lower()
