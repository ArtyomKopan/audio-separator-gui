"""Unit tests for app.core.cli_resolver."""

# pylint: disable=missing-function-docstring
import sys
from pathlib import Path

import pytest

from app.core.cli_resolver import resolve_cli_program


def test_explicit_wins(mocker):
    mocker.patch("app.core.cli_resolver.shutil.which", return_value="on-path")
    assert resolve_cli_program("custom.exe") == "custom.exe"


def test_which_found(mocker):
    mocker.patch(
        "app.core.cli_resolver.shutil.which", return_value="C:/x/audio-separator.exe"
    )
    assert resolve_cli_program() == "C:/x/audio-separator.exe"


def test_scripts_dir_fallback(mocker, tmp_path):
    scripts = tmp_path / "Scripts" / "audio-separator.exe"
    scripts.parent.mkdir(parents=True)
    scripts.write_bytes(b"")
    mocker.patch("app.core.cli_resolver.shutil.which", return_value=None)
    real_executable = sys.executable
    sys.executable = str(tmp_path / "python.exe")
    try:
        result = resolve_cli_program()
    finally:
        sys.executable = real_executable
    assert result == str(scripts)


def test_not_found_raises(mocker, tmp_path):
    mocker.patch("app.core.cli_resolver.shutil.which", return_value=None)
    real_executable = sys.executable
    sys.executable = str(tmp_path / "python.exe")
    try:
        with pytest.raises(FileNotFoundError):
            resolve_cli_program()
    finally:
        sys.executable = real_executable
