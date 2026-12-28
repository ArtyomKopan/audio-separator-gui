"""Unit tests for app.utils.resources."""

# pylint: disable=missing-function-docstring
from app.utils.resources import (
    check_disk_space,
    check_vram,
    free_disk_bytes,
    is_ffmpeg_available,
    total_vram_bytes,
)


def test_free_disk_bytes_on_real_path(tmp_path):
    free = free_disk_bytes(tmp_path)
    assert free is None or free > 0


def test_check_disk_space_ok(tmp_path, mocker):
    mocker.patch(
        "app.utils.resources.free_disk_bytes", return_value=100 * 1024**3
    )
    assert check_disk_space(tmp_path) is None


def test_check_disk_space_low(tmp_path, mocker):
    mocker.patch(
        "app.utils.resources.free_disk_bytes", return_value=5 * 1024**3
    )
    warning = check_disk_space(tmp_path)
    assert warning is not None
    assert "Low disk space" in warning


def test_total_vram_bytes_without_nvidia_smi(mocker):
    mocker.patch("app.utils.resources.shutil.which", return_value=None)
    assert total_vram_bytes() is None


def test_total_vram_bytes_from_nvidia_smi(mocker):
    mocker.patch(
        "app.utils.resources.shutil.which", return_value="nvidia-smi.exe"
    )
    mocker.patch(
        "app.utils.resources.subprocess.run",
        return_value=mocker.Mock(stdout="8192\n", stderr=""),
    )
    assert total_vram_bytes() == 8 * 1024**3


def test_check_vram_no_gpu_warns(mocker):
    mocker.patch("app.utils.resources.total_vram_bytes", return_value=None)
    warning = check_vram()
    assert warning is not None
    assert "CPU" in warning


def test_check_vram_low_warns(mocker):
    mocker.patch("app.utils.resources.total_vram_bytes", return_value=2 * 1024**3)
    assert "Low VRAM" in check_vram()


def test_check_vram_ok(mocker):
    mocker.patch("app.utils.resources.total_vram_bytes", return_value=8 * 1024**3)
    assert check_vram() is None


def test_is_ffmpeg_available(mocker):
    mocker.patch("app.utils.resources.shutil.which", return_value=None)
    assert is_ffmpeg_available() is False
    mocker.patch("app.utils.resources.shutil.which", return_value="ffmpeg.exe")
    assert is_ffmpeg_available() is True
