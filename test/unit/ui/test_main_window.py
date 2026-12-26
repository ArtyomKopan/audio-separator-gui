"""Widget tests for the main window (pytest-qt, all backends mocked)."""

# pylint: disable=missing-function-docstring,protected-access
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from PySide6.QtCore import Qt

from app.models.model_catalog import ModelInfo
from app.audio.loader import AudioFile
from app.ui.main_window import MainWindow

MODELS = [
    ModelInfo(filename="m1.ckpt", name="Model One", arch="VR", stems=("vocals",)),
    ModelInfo(filename="m2.model", name="Model Two", arch="MDX", stems=()),
]


@pytest.fixture(name="catalog")
def catalog_fixture(mocker) -> MagicMock:
    catalog = MagicMock()
    catalog.get_models.return_value = MODELS
    mocker.patch("app.ui.main_window.ModelCatalog", return_value=catalog)
    return catalog


@pytest.fixture(name="runner")
def runner_fixture(mocker) -> MagicMock:
    runner = MagicMock()
    mocker.patch("app.ui.main_window.QProcessRunner", return_value=runner)
    return runner


@pytest.fixture(name="window")
def window_fixture(qtbot, catalog, runner) -> MainWindow:
    win = MainWindow()
    qtbot.addWidget(win)
    return win


def test_model_combo_populated_from_catalog(window, catalog):
    assert window.model_combo.count() == 2
    assert window._current_model_filename() == "m1.ckpt"


def test_model_warning_shown_when_catalog_fails(qtbot, catalog, runner, mocker):
    catalog.get_models.side_effect = OSError("offline")
    window = MainWindow()
    qtbot.addWidget(window)
    assert "offline" in window.model_warning_label.text()
    assert window.model_combo.count() == 0


def test_add_and_remove_files(window, mocker, tmp_path):
    audio = tmp_path / "a.wav"
    audio.write_bytes(b"x")
    real_audio = AudioFile(
        path=audio, format="wav", size_bytes=1,
        duration_seconds=1.0, sample_rate=44100, channels=1,
    )
    mocker.patch(
        "app.ui.main_window.QFileDialog.getOpenFileNames",
        return_value=([str(audio)], ""),
    )
    mocker.patch.object(window.loader, "load", return_value=real_audio)

    window.add_files_button.click()
    assert window.file_list.count() == 1

    window.file_list.item(0).setSelected(True)
    window.remove_file_button.click()
    assert window.file_list.count() == 0


def test_separate_requires_selection(window, runner):
    window.separate_button.click()
    runner.run.assert_not_called()


def test_separate_starts_runner(window, runner):
    audio_file = Path("song.mp3")
    window._audio_files.append(mocker_class_audio(audio_file))
    window.model_combo.setCurrentIndex(0)

    window.separate_button.click()

    runner.run.assert_called_once()
    options, passed_path = runner.run.call_args[0]
    assert options.model_filename == "m1.ckpt"
    assert passed_path == audio_file
    assert not window.separate_button.isEnabled()
    assert window.cancel_button.isEnabled()


def test_cancel_click_invokes_runner_cancel(window, runner):
    window.cancel_button.setEnabled(True)
    window.cancel_button.click()
    runner.cancel.assert_called_once()


def test_progress_updates_bar_and_stage(window):
    window._on_progress(
        MagicMock(percent=55, stage="separating", message="working")
    )
    assert window.progress_bar.value() == 55
    assert window.stage_label.text() == "Separating"


def test_finished_resets_running_state(window, runner):
    window._running = True
    window._set_running_state(True)
    window._on_finished([])
    assert not window._running
    assert window.separate_button.isEnabled()


def test_failed_resets_running_state(window):
    window._running = True
    window._set_running_state(True)
    window._on_failed("boom")
    assert not window._running


def mocker_class_audio(path: Path):
    """Return a minimal stand-in for an AudioFile."""
    audio = MagicMock()
    audio.path = path
    audio.name = path.name
    return audio
