"""Unit tests for app.core.cli_args."""

# pylint: disable=missing-function-docstring
from pathlib import Path

import pytest

from app.core.cli_args import build_cli_args, custom_output_names_arg
from app.models.common import SeparationOptions


def make_options(**overrides) -> SeparationOptions:
    defaults = dict(
        model_filename="model.ckpt",
        output_dir=Path("out"),
    )
    defaults.update(overrides)
    return SeparationOptions(**defaults)


def test_minimal_args():
    args = build_cli_args(make_options(), Path("song.mp3"))
    assert args == [
        "--model_filename",
        "model.ckpt",
        "--output_format",
        "FLAC",
        "--output_dir",
        "out",
        "song.mp3",
    ]


def test_all_documented_params_mapped():
    options = make_options(
        use_autocast=True,
        chunk_duration=600.5,
        ensemble_algorithm="avg_wave",
        vr_batch_size=16,
        output_bitrate="320k",
        output_format="mp3",
    )
    args = build_cli_args(options, Path("a.wav"))
    assert "--use_autocast" in args
    assert "--chunk_duration" in args
    assert args[args.index("--chunk_duration") + 1] == "600"
    assert args[args.index("--vr_batch_size") + 1] == "16"
    assert args[args.index("--output_bitrate") + 1] == "320k"
    assert args[args.index("--output_format") + 1] == "MP3"
    assert args[-1] == "a.wav"


def test_output_format_uppercased():
    options = make_options(output_format="flac")
    args = build_cli_args(options, Path("a.wav"))
    assert args[args.index("--output_format") + 1] == "FLAC"


def test_extra_params_passthrough():
    options = make_options(extra_params={"mdx_overlap": "0.5"})
    args = build_cli_args(options, Path("a.wav"))
    assert "--mdx_overlap" in args
    assert args[args.index("--mdx_overlap") + 1] == "0.5"


def test_autocast_and_fp16_mutually_exclusive():
    options = make_options(use_autocast=True, use_native_fp16=True)
    with pytest.raises(ValueError, match="mutually exclusive"):
        build_cli_args(options, Path("a.wav"))


def test_ensemble_algorithm_and_preset_exclusive():
    options = make_options(
        ensemble_algorithm="avg_wave", ensemble_preset="karaoke"
    )
    with pytest.raises(ValueError, match="mutually exclusive"):
        build_cli_args(options, Path("a.wav"))


def test_missing_model_raises():
    options = make_options(model_filename="")
    with pytest.raises(ValueError, match="model_filename"):
        build_cli_args(options, Path("a.wav"))


def test_missing_output_dir_raises():
    options = SeparationOptions(model_filename="m.ckpt", output_dir=None)
    with pytest.raises(ValueError, match="output_dir"):
        build_cli_args(options, Path("a.wav"))


def test_custom_output_names_serialization():
    assert custom_output_names_arg({"Vocals": "voc"}) == '{"Vocals": "voc"}'
