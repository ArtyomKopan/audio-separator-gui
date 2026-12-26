"""Pure builder mapping :class:`SeparationOptions` to ``audio-separator`` CLI args.

No Qt imports here so it stays unit-testable without an event loop.
"""

from __future__ import annotations

import json
from pathlib import Path

from app.models.common import SeparationOptions


def build_cli_args(options: SeparationOptions, audio_file: Path) -> list[str]:
    """Return the argv list for one separation run.

    Args:
        options: Validated user options.
        audio_file: The source audio file to separate.

    Returns:
        Argument list suitable for ``QProcess`` (no shell quoting needed).
    """
    options.validate()

    args = ["--model_filename", options.model_filename]

    if options.output_format:
        args += ["--output_format", options.output_format.upper()]
    if options.output_bitrate:
        args += ["--output_bitrate", options.output_bitrate]

    args += ["--output_dir", str(options.output_dir)]

    if options.use_autocast:
        args.append("--use_autocast")
    if options.use_native_fp16:
        args.append("--use_native_fp16")
    if options.chunk_duration is not None:
        args += ["--chunk_duration", str(int(options.chunk_duration))]
    if options.ensemble_algorithm:
        args += ["--ensemble_algorithm", options.ensemble_algorithm]
    if options.ensemble_preset:
        args += ["--ensemble_preset", options.ensemble_preset]
    if options.vr_batch_size is not None:
        args += ["--vr_batch_size", str(options.vr_batch_size)]

    for key, value in options.extra_params.items():
        args += [f"--{key}", value]

    args.append(str(audio_file))
    return args


def custom_output_names_arg(names: dict[str, str]) -> str:
    """Serialize a custom output names mapping for ``--custom_output_names``."""
    return json.dumps(names)


__all__ = ["build_cli_args", "custom_output_names_arg"]
