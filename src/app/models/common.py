"""Dataclasses shared across the app: stems and progress updates."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Stem:
    """One separated track produced by a separator run."""

    name: str
    path: Path


@dataclass(frozen=True)
class ProgressUpdate:
    """A progress report from a separation run.

    Attributes:
        stage: Machine-readable stage name (``starting``, ``loading_model``,
            ``separating``, ``done``, ``failed``).
        percent: 0-100 when known, ``None`` for indeterminate stages.
        message: Human-readable detail for the status/log area.
    """

    stage: str
    percent: int | None = None
    message: str = ""


@dataclass
class SeparationOptions:
    """User-selectable options for a separation run.

    Mirrors the minimum UI parameter set from AGENTS.md plus I/O params.
    """

    model_filename: str = ""
    output_dir: Path | None = None
    output_format: str = "FLAC"
    output_bitrate: str | None = None
    use_autocast: bool = False
    use_native_fp16: bool = False
    chunk_duration: float | None = None
    ensemble_algorithm: str | None = None
    ensemble_preset: str | None = None
    vr_batch_size: int | None = None
    extra_params: dict[str, str] = field(default_factory=dict)

    def validate(self) -> None:
        """Raise ``ValueError`` on mutually exclusive / missing settings."""
        if not self.model_filename:
            raise ValueError("model_filename is required")
        if self.use_autocast and self.use_native_fp16:
            raise ValueError(
                "use_autocast and use_native_fp16 are mutually exclusive"
            )
        if self.ensemble_algorithm and self.ensemble_preset:
            raise ValueError(
                "ensemble_algorithm and ensemble_preset are mutually exclusive"
            )
        if not self.output_dir:
            raise ValueError("output_dir is required")
