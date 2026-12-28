"""Unit tests for QProcessRunner with a mocked QProcess."""

# pylint: disable=missing-function-docstring,protected-access
from __future__ import annotations

import os
import time
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from PySide6.QtCore import QProcess

from app.core.qprocess_runner import QProcessRunner
from app.models.common import SeparationOptions


def make_options(output_dir: Path) -> SeparationOptions:
    return SeparationOptions(
        model_filename="model.ckpt", output_dir=output_dir
    )


@pytest.fixture(name="runner")
def runner_fixture(qtbot) -> QProcessRunner:
    return QProcessRunner()


def test_run_starts_process_with_cli_args(qtbot, runner, tmp_path, mocker):
    process = mocker.MagicMock()
    process.state.return_value = QProcess.NotRunning
    mocker.patch("app.core.qprocess_runner.QProcess", return_value=process)
    mocker.patch(
        "app.core.qprocess_runner.resolve_cli_program",
        return_value="C:/cli/audio-separator.exe",
    )

    audio = tmp_path / "song.mp3"
    audio.write_bytes(b"x")
    options = make_options(tmp_path / "out")

    runner.run(options, audio)

    process.start.assert_called_once()
    assert "--model_filename" in process.setArguments.call_args[0][0]
    assert process.setProgram.call_args[0][0] == "C:/cli/audio-separator.exe"


def test_progress_parsed_from_tqdm_lines(qtbot, runner, mocker):
    process = mocker.MagicMock()
    process.readAllStandardOutput.return_value = (
        b"  45%|####4     | 9/20 [00:12<00:15]\r\n"
    )
    process.state.return_value = QProcess.Running
    mocker.patch("app.core.qprocess_runner.QProcess", return_value=process)
    runner._process = process

    with qtbot.waitSignal(runner.progressChanged) as blocker:
        runner._on_output()

    update = blocker.args[0]
    assert update.stage == "separating"
    assert update.percent == 45


def test_stage_parsed_from_log_lines(qtbot, runner, mocker):
    process = mocker.MagicMock()
    process.readAllStandardOutput.return_value = b"Loading model model.ckpt...\n"
    process.state.return_value = QProcess.Running
    mocker.patch("app.core.qprocess_runner.QProcess", return_value=process)
    runner._process = process

    with qtbot.waitSignal(runner.progressChanged) as blocker:
        runner._on_output()

    update = blocker.args[0]
    assert update.stage == "loading_model"
    assert update.percent == 5


def test_tqdm_percent_ignores_garbage(runner):
    assert runner._tqdm_percent("no percent here") is None
    assert runner._tqdm_percent("abc%|foo") is None
    assert runner._tqdm_percent("150%|foo") is None
    assert runner._tqdm_percent("42%|ok") == 42


def test_stems_collected_on_success(qtbot, runner, tmp_path, mocker):
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    started = time.time() - 5
    runner._output_dir = out_dir
    runner._input_stem = "song"
    runner._started_at = started
    runner._process = mocker.MagicMock()

    old_file = out_dir / "song_Vocals.flac"
    old_file.write_bytes(b"old")
    os.utime(old_file, (started - 100, started - 100))  # before run start
    new_file = out_dir / "song_Instrumental.flac"
    new_file.write_bytes(b"new")

    with qtbot.waitSignal(runner.finishedWithStems) as blocker:
        runner._on_finished(0, None)
    stems = blocker.args[0]

    assert [s.name for s in stems] == ["Instrumental"]
    assert stems[0].path == new_file


def test_failure_emits_failed_signal(qtbot, runner, tmp_path):
    runner._output_dir = tmp_path
    runner._input_stem = "song"
    runner._process = MagicMock()
    with qtbot.waitSignal(runner.failed) as blocker:
        runner._on_finished(3, None)
    assert "3" in blocker.args[0]


def test_cancel_kills_process(qtbot, runner, mocker):
    process = mocker.MagicMock()
    process.state.return_value = QProcess.Running
    process.finished = mocker.MagicMock()
    mocker.patch("app.core.qprocess_runner.QProcess", return_value=process)

    audio_file = Path("a.mp3")
    options = make_options(Path("out"))
    runner._process = process  # pretend run() started it
    runner.cancel()
    process.kill.assert_called_once()
    del options, audio_file


def test_cancel_reports_as_failed(qtbot, runner):
    runner._cancelled = True
    runner._process = MagicMock()
    with qtbot.waitSignal(runner.failed) as blocker:
        runner._on_finished(0, None)
    assert "cancel" in blocker.args[0].lower()


def test_is_running_false_initially(runner):
    assert not runner.is_running


def test_failure_message_includes_output_tail(qtbot, runner):
    runner._process = MagicMock()
    runner._cancelled = False
    runner._output_tail = ["2026 ERROR boom happened", "traceback line"]
    with qtbot.waitSignal(runner.failed) as blocker:
        runner._on_finished(1, None)
    message = blocker.args[0]
    assert "code 1" in message
    assert "ERROR boom happened" in message


def test_stem_name_from_real_cli_pattern(runner):
    assert runner.stem_name_from("sine_1s_(Vocals)_1_HP-UVR.flac") == "Vocals"
    assert runner.stem_name_from("sine_1s_(Instrumental)_1_HP-UVR.flac") == "Instrumental"
    assert runner.stem_name_from("song_Other.wav") == "Other"
    assert runner.stem_name_from("song.wav") == "song"


def test_output_tail_is_trimmed(runner, mocker):
    process = mocker.MagicMock()
    process.readAllStandardOutput.return_value = b"l1\nl2\nl3\n"
    runner._process = process
    runner.OUTPUT_TAIL_LINES = 2
    runner._on_output()
    assert runner._output_tail == ["l2", "l3"]


def test_clean_path_drops_foreign_conda_dll_dirs(runner, mocker):
    mocker.patch.dict(
        os.environ,
        {
            "PATH": os.pathsep.join(
                [
                    r"C:\anaconda3\envs\other\Library\bin",
                    r"C:\Windows\System32",
                    r"C:\Users\me\.venv\Scripts",
                ]
            )
        },
        clear=False,
    )
    cleaned = runner._clean_path_string(r"C:\Users\me\.venv\Scripts\audio-separator.exe")
    parts = cleaned.split(os.pathsep)
    assert r"C:\anaconda3\envs\other\Library\bin" not in parts
    assert r"C:\Windows\System32" in parts
    assert r"C:\Users\me\.venv\Scripts" in parts  # already present, kept


def test_clean_path_prepends_cli_dir(runner):
    cleaned = runner._clean_path_string(r"C:\some\dir\cli.exe")
    assert cleaned.split(os.pathsep)[0] == r"C:\some\dir"
