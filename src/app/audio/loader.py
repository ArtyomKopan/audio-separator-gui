"""Audio loading for the audio separator GUI.

Provides :class:`AudioLoader`, which validates audio files against the
formats supported by ``python-audio-separator`` and reads their metadata
without decoding the full audio stream.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

import soundfile as sf
from mutagen import File as MutagenFile

#: File extensions supported for loading (without leading dot).
SUPPORTED_FORMATS: frozenset[str] = frozenset(
    {
        "mp3",
        "m4a",
        "flac",
        "alac",
        "aac",
        "wav",
        "ogg",
    }
)


class AudioLoadError(Exception):
    """Raised when an audio file cannot be loaded.

    Attributes:
        reason: A machine-readable reason (``unsupported_format``,
            ``not_found`` or ``unreadable``).
        path: Path of the offending file.
    """

    def __init__(self, reason: str, path: Path, message: str) -> None:
        super().__init__(message)
        self.reason = reason
        self.path = path


@dataclass(frozen=True)
class AudioFile:
    """Metadata of a loaded audio recording."""

    path: Path
    format: str
    size_bytes: int
    duration_seconds: float | None
    sample_rate: int | None
    channels: int | None

    @property
    def name(self) -> str:
        """File name including extension."""
        return self.path.name

    @property
    def stem(self) -> str:
        """File name without extension."""
        return self.path.stem


class AudioLoader:
    """Loads and validates audio files for separation.

    Metadata is read lazily and cheaply: ``soundfile`` is used where it
    supports the container, with ``mutagen`` as fallback for compressed
    formats such as MP3, M4A and AAC.
    """

    def __init__(self, supported_formats: Iterable[str] = SUPPORTED_FORMATS) -> None:
        """Create a loader accepting the given (lower-case) extensions."""
        self._supported = frozenset(fmt.lower() for fmt in supported_formats)

    @property
    def supported_formats(self) -> frozenset[str]:
        """Extensions (lower-case) accepted by this loader."""
        return self._supported

    def load(self, path: Path | str) -> AudioFile:
        """Validate *path* and return its :class:`AudioFile` metadata.

        Raises:
            AudioLoadError: if the file is missing, has an unsupported
                extension, or its metadata cannot be parsed.
        """
        file_path = Path(path)

        if not file_path.is_file():
            raise AudioLoadError(
                "not_found", file_path, f"File not found: {file_path}"
            )

        extension = file_path.suffix.lstrip(".").lower()
        if extension not in self._supported:
            raise AudioLoadError(
                "unsupported_format",
                file_path,
                f"Unsupported format '{extension}' for file: {file_path}",
            )

        metadata = self._read_metadata(file_path)
        return AudioFile(
            path=file_path,
            format=extension,
            size_bytes=file_path.stat().st_size,
            **metadata,
        )

    def load_many(self, paths: Sequence[Path | str]) -> list[AudioFile]:
        """Load a sequence of files; stops on the first failure."""
        return [self.load(path) for path in paths]

    def is_supported(self, path: Path | str) -> bool:
        """Return ``True`` if *path* has a supported extension."""
        extension = Path(path).suffix.lstrip(".").lower()
        return extension in self._supported

    def _read_metadata(self, file_path: Path) -> dict[str, object]:
        """Read duration / sample rate / channels for *file_path*.

        Values are ``None`` when the metadata source cannot decode the
        container; loading still succeeds.
        """
        duration: float | None = None
        sample_rate: int | None = None
        channels: int | None = None

        info = self._soundfile_info(file_path)
        if info is not None:
            duration = info.duration
            sample_rate = info.samplerate
            channels = info.channels
        else:
            duration = self._mutagen_duration(file_path)

        return {
            "duration_seconds": duration,
            "sample_rate": sample_rate,
            "channels": channels,
        }

    def _soundfile_info(self, file_path: Path) -> sf.Info | None:
        """Return ``soundfile`` info, or ``None`` if unsupported."""
        try:
            return sf.info(str(file_path))
        except (RuntimeError, OSError):
            return None

    @staticmethod
    def _mutagen_duration(file_path: Path) -> float | None:
        """Return duration in seconds via mutagen, or ``None``."""
        audio = MutagenFile(str(file_path), easy=False)
        if audio is not None and audio.info is not None:
            length = audio.info.length
            if length and length > 0:
                return length
        return None


def load_audio(path: Path | str) -> AudioFile:
    """Convenience function loading a single file with default settings."""
    return AudioLoader().load(path)


__all__ = [
    "AudioFile",
    "AudioLoadError",
    "AudioLoader",
    "SUPPORTED_FORMATS",
    "load_audio",
]
