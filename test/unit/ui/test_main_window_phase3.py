"""Phase 3 UI tests: ffmpeg gate, resource warnings, language menu."""

# pylint: disable=missing-function-docstring,protected-access
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from PySide6.QtWidgets import QMessageBox

from app.ui.main_window import MainWindow


@pytest.fixture(name="window")
def window_fixture(qtbot, mocker) -> MainWindow:
    catalog = MagicMock()
    catalog.get_models.return_value = []
    mocker.patch("app.ui.main_window.ModelCatalog", return_value=catalog)
    mocker.patch("app.ui.main_window.QProcessRunner")
    win = MainWindow()
    qtbot.addWidget(win)
    return win


def test_mp3_blocked_without_ffmpeg(window, mocker):
    audio = MagicMock()
    audio.path = Path("song.mp3")
    window._audio_files.append(audio)
    window.model_combo.addItem("M [VR]", "model.pth")
    window.model_combo.setCurrentIndex(0)
    window.options_panel.format_combo.setCurrentIndex(1)  # MP3
    mocker.patch("app.ui.main_window.is_ffmpeg_available", return_value=False)
    warning = mocker.patch.object(QMessageBox, "warning")

    window.separate_button.click()

    warning.assert_called_once()
    window.runner.run.assert_not_called()


def test_mp3_allowed_with_ffmpeg(window, mocker):
    audio = MagicMock()
    audio.path = Path("song.mp3")
    window._audio_files.append(audio)
    window.model_combo.addItem("M [VR]", "model.pth")
    window.model_combo.setCurrentIndex(0)
    window.options_panel.format_combo.setCurrentIndex(1)  # MP3
    mocker.patch("app.ui.main_window.is_ffmpeg_available", return_value=True)

    window.separate_button.click()

    window.runner.run.assert_called_once()
    options = window.runner.run.call_args[0][0]
    assert options.output_format == "MP3"


def test_flac_does_not_require_ffmpeg(window, mocker):
    audio = MagicMock()
    audio.path = Path("song.mp3")
    window._audio_files.append(audio)
    window.model_combo.addItem("M [VR]", "model.pth")
    window.model_combo.setCurrentIndex(0)
    mocker.patch("app.ui.main_window.is_ffmpeg_available", return_value=False)

    window.separate_button.click()

    window.runner.run.assert_called_once()


def test_model_change_shows_resource_warnings(window, mocker):
    mocker.patch(
        "app.ui.main_window.check_disk_space", return_value="Low disk!"
    )
    mocker.patch(
        "app.ui.main_window.check_vram", return_value="No NVIDIA GPU"
    )
    window._on_model_changed()
    text = window.model_warning_label.text()
    assert "Low disk!" in text and "No NVIDIA GPU" in text


def test_model_change_no_warnings(window, mocker):
    mocker.patch("app.ui.main_window.check_disk_space", return_value=None)
    mocker.patch("app.ui.main_window.check_vram", return_value=None)
    window._on_model_changed()
    assert window.model_warning_label.text() == ""


def test_language_menu_exists(window):
    actions = window.menuBar().actions()
    assert len(actions) == 1
    language_menu = actions[0].menu()
    assert language_menu.actions()[0].data() == "en"
    assert language_menu.actions()[1].data() == "ru"


def test_language_selection_saves(window, mocker):
    save = mocker.patch("app.ui.main_window.save_language")
    mocker.patch.object(QMessageBox, "information")
    window._on_language_selected("ru")
    save.assert_called_once_with("ru")
