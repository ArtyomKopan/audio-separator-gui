"""Unit tests for app.audio.loader and the separator stub."""

# pylint: disable=missing-function-docstring
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from app.audio.loader import AudioFile, AudioLoadError, AudioLoader, SUPPORTED_FORMATS
from app.core.separator_stub import SeparatorStub

# ---------------------------------------------------------------------------
# Constants / helpers
# ---------------------------------------------------------------------------

ENV_PY = "src/app"  # documentation only


def make_file(tmp_path: Path, name: str, content: bytes = b"data") -> Path:
    """Create an empty placeholder file in *tmp_path*."""
    file_path = tmp_path / name
    file_path.write_bytes(content)
    return file_path


def fake_info(duration=180.0, samplerate=44100, channels=2):
    """Return a minimal stand-in for ``soundfile.Info``."""
    return _FakeInfo(duration, samplerate, channels)


class _FakeInfo:
    """Minimal stand-in for ``soundfile.Info``."""

    def __init__(self, duration, samplerate, channels):
        self.duration = duration
        self.samplerate = samplerate
        self.channels = channels


# ---------------------------------------------------------------------------
# Format validation
# ---------------------------------------------------------------------------


class TestFormatValidation:
    """Extension checks of AudioLoader."""

    @pytest.mark.parametrize("ext", sorted(SUPPORTED_FORMATS))
    def test_all_supported_extensions_accepted(self, tmp_path, ext):
        loader = AudioLoader()
        file_path = make_file(tmp_path, f"song.{ext}")
        with patch.object(loader, "_soundfile_info", return_value=None), \
             patch("app.audio.loader.MutagenFile", return_value=None):
            audio_file = loader.load(file_path)
        assert audio_file.format == ext

    def test_unsupported_extension_rejected(self, tmp_path):
        loader = AudioLoader()
        file_path = make_file(tmp_path, "song.exe")
        with pytest.raises(AudioLoadError) as excinfo:
            loader.load(file_path)
        assert excinfo.value.reason == "unsupported_format"
        assert excinfo.value.path == file_path

    def test_missing_file_rejected(self, tmp_path):
        loader = AudioLoader()
        missing = tmp_path / "nope.mp3"
        with pytest.raises(AudioLoadError) as excinfo:
            loader.load(missing)
        assert excinfo.value.reason == "not_found"

    def test_is_supported(self):
        loader = AudioLoader()
        assert loader.is_supported("a.WAV")
        assert loader.is_supported("b.m4a")
        assert not loader.is_supported("c.txt")
        assert not loader.is_supported("d")

    def test_custom_format_set(self, tmp_path):
        loader = AudioLoader(supported_formats=["xyz"])
        file_path = make_file(tmp_path, "song.xyz")
        with patch.object(loader, "_soundfile_info", return_value=None), \
             patch("app.audio.loader.MutagenFile", return_value=None):
            assert loader.load(file_path).format == "xyz"

    def test_load_many(self, tmp_path):
        loader = AudioLoader()
        files = [
            make_file(tmp_path, f"t{i}.wav") for i in range(3)
        ]
        with patch.object(loader, "_soundfile_info", return_value=None), \
             patch("app.audio.loader.MutagenFile", return_value=None):
            result = loader.load_many(files)
        assert len(result) == 3


# ---------------------------------------------------------------------------
# Metadata reading
# ---------------------------------------------------------------------------


class TestMetadata:
    """Metadata extraction of AudioLoader."""

    def test_metadata_from_soundfile(self, tmp_path):
        loader = AudioLoader()
        file_path = make_file(tmp_path, "song.wav")
        with patch.object(loader, "_soundfile_info", return_value=fake_info(5.0, 48000, 2)):
            audio_file = loader.load(file_path)
        assert audio_file.duration_seconds == 5.0
        assert audio_file.sample_rate == 48000
        assert audio_file.channels == 2
        assert audio_file.size_bytes == 4
        assert audio_file.name == "song.wav"
        assert audio_file.stem == "song"

    def test_fallback_to_mutagen(self, tmp_path):
        loader = AudioLoader()
        file_path = make_file(tmp_path, "song.mp3")

        with patch.object(loader, "_soundfile_info", return_value=None), \
             patch(
                 "app.audio.loader.MutagenFile",
                 return_value=_FakeMutagen(210.5),
             ):
            audio_file = loader.load(file_path)

        assert audio_file.duration_seconds == 210.5
        assert audio_file.sample_rate is None
        assert audio_file.channels is None

    def test_mutagen_returns_zero_duration(self, tmp_path):
        loader = AudioLoader()
        file_path = make_file(tmp_path, "song.mp3")
        with patch.object(loader, "_soundfile_info", return_value=None), \
             patch(
                 "app.audio.loader.MutagenFile",
                 return_value=_FakeMutagen(0.0),
             ):
            audio_file = loader.load(file_path)
        assert audio_file.duration_seconds is None

    def test_metadata_unavailable_still_loads(self, tmp_path):
        loader = AudioLoader()
        file_path = make_file(tmp_path, "song.m4a")
        with patch.object(loader, "_soundfile_info", return_value=None), \
             patch("app.audio.loader.MutagenFile", return_value=None):
            audio_file = loader.load(file_path)
        assert audio_file.duration_seconds is None
        assert audio_file.format == "m4a"

    def test_soundfile_error_falls_back(self, tmp_path):
        loader = AudioLoader()
        file_path = make_file(tmp_path, "song.ogg")
        with patch(
            "app.audio.loader.sf.info",
            side_effect=RuntimeError("boom"),
        ), patch(
            "app.audio.loader.MutagenFile",
            return_value=_FakeMutagen(1.0),
        ):
            audio_file = loader.load(file_path)
        assert audio_file.duration_seconds == 1.0


class _FakeMutagen:
    """Minimal mutagen-like object exposing ``info.length``."""

    def __init__(self, length: float) -> None:
        self.info = self._Info(length)

    class _Info:
        def __init__(self, length: float) -> None:
            self.length = length


# ---------------------------------------------------------------------------
# Separator stub
# ---------------------------------------------------------------------------


class TestSeparatorStub:
    """Behaviour of SeparatorStub."""

    def _audio(self, tmp_path: Path, name: str = "track") -> AudioFile:
        return AudioFile(
            path=tmp_path / f"{name}.mp3",
            format="mp3",
            size_bytes=1024,
            duration_seconds=180.0,
            sample_rate=44100,
            channels=2,
        )

    def test_default_two_stems(self, tmp_path):
        stub = SeparatorStub()
        stems = stub.separate(self._audio(tmp_path, "mix"))
        assert [s.name for s in stems] == ["Vocals", "Instrumental"]
        assert all(s.path.suffix == ".wav" for s in stems)
        assert all("stub_output" in str(s.path) for s in stems)

    def test_four_stems_on_hinted_name(self, tmp_path):
        stub = SeparatorStub()
        stems = stub.separate(self._audio(tmp_path, "drum_heavy_mix"))
        assert [s.name for s in stems] == ["Vocals", "Drums", "Bass", "Other"]

    def test_no_file_io(self, tmp_path):
        stub = SeparatorStub()
        audio = self._audio(tmp_path, "mix")
        stub.separate(audio)
        assert not (tmp_path / "stub_output").exists()
