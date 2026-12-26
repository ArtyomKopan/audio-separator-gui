"""Stub separator used until the real ``python-audio-separator`` is wired in.

The stub mirrors the future interface shape so later phases can swap it
for the real implementation (or the ``audio-separator`` CLI invoked via
``QProcess``) without touching callers.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from app.audio.loader import AudioFile


@dataclass(frozen=True)
class Stem:
    """A fake separated track produced by :class:`SeparatorStub`."""

    name: str
    path: Path


class SeparatorStub:
    """Pretends to separate an audio file into stems.

    Returns plausible stem names depending on a trivial heuristic so UI
    code has something to display during early development.
    """

    #: Stems returned when nothing else is known about the model.
    DEFAULT_STEMS: Sequence[str] = ("Vocals", "Instrumental")

    #: Stems returned for files whose name suggests an instrumental model.
    FOUR_STEM_HINTS: Sequence[str] = ("drum", "bass", "instrumental")

    def separate(self, audio_file: AudioFile) -> list[Stem]:
        """Return fake stems derived from *audio_file*.

        Args:
            audio_file: The loaded audio metadata (not actually read).

        Returns:
            One :class:`Stem` per expected track, "written" next to the
            source file under a ``stub_output`` directory.  No file I/O
            is performed.
        """
        stem_names = self._stem_names(audio_file)
        output_dir = audio_file.path.parent / "stub_output"
        return [
            Stem(name=name, path=output_dir / f"{audio_file.stem}_{name}.wav")
            for name in stem_names
        ]

    def _stem_names(self, audio_file: AudioFile) -> Sequence[str]:
        """Pick a stem layout; four stems when the name hints at drums."""
        lowered = audio_file.stem.lower()
        if any(hint in lowered for hint in self.FOUR_STEM_HINTS):
            return ("Vocals", "Drums", "Bass", "Other")
        return self.DEFAULT_STEMS


__all__ = ["SeparatorStub", "Stem"]
