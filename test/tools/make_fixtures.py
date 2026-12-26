"""Generates tiny audio fixtures for integration tests into temp/fixtures."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf


def main() -> None:
    out = Path("temp/fixtures")
    out.mkdir(parents=True, exist_ok=True)

    sr = 44100
    t = np.linspace(0.0, 1.0, sr, endpoint=False)
    sine = (0.5 * np.sin(2 * np.pi * 440 * t)).astype("float32")
    sf.write(out / "sine_1s.wav", sine, sr)
    print(f"wrote {out / 'sine_1s.wav'}")


if __name__ == "__main__":
    main()
