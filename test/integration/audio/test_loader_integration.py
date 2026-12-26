"""Integration test for AudioLoader with a real audio file.

Skipped unless a fixture exists.  Fixtures are small generated audio
files in ``temp/fixtures`` (git-ignored); create them with
``python test/tools/make_fixtures.py``.
"""

# pylint: disable=missing-function-docstring
from __future__ import annotations

from pathlib import Path

import pytest

from app.audio.loader import AudioLoader

FIXTURE = Path("temp") / "fixtures" / "sine_1s.wav"


@pytest.fixture(name="fixture_file")
def fixture_file_fixture() -> Path:
    if not FIXTURE.is_file():
        pytest.skip("fixture not found: run fixture generation script")
    return FIXTURE


def test_load_real_wav(fixture_file: Path) -> None:
    audio_file = AudioLoader().load(fixture_file)
    assert audio_file.format == "wav"
    assert audio_file.sample_rate == 44100
    assert audio_file.channels == 1
    assert 0.9 <= (audio_file.duration_seconds or 0) <= 1.1
