"""Separation runner invoking the ``audio-separator`` CLI via ``QProcess``.

Emits progress parsed from the CLI's output (tqdm percent lines on
stderr, stage log lines), collects produced stem files on success and
supports cancellation.
"""

from __future__ import annotations

import os
import re
import time
from pathlib import Path

from PySide6.QtCore import QObject, QProcess, QProcessEnvironment, Signal

from app.core.cli_args import build_cli_args
from app.core.cli_resolver import resolve_cli_program
from app.models.common import ProgressUpdate, SeparationOptions, Stem

#: Regex fragments for parsing CLI output.
TQDM_PERCENT_MARKERS = ("%", "|")

#: Log fragments mapped to (stage, percent).
STAGE_MARKERS: tuple[tuple[str, str, int | None], ...] = (
    ("Separator version", "starting", 0),
    ("Loading model", "loading_model", 5),
    ("Separation duration:", "done", 100),
)


class QProcessRunner(QObject):
    """Runs one ``audio-separator`` CLI process per separation request."""

    progressChanged = Signal(object)  # ProgressUpdate
    finishedWithStems = Signal(list)  # list[Stem]
    failed = Signal(str)

    #: Number of last output lines kept for error reporting.
    OUTPUT_TAIL_LINES = 40

    def __init__(self, parent: QObject | None = None,
                 program: str | None = None) -> None:
        """Create a runner; *program* may point to a custom CLI executable."""
        super().__init__(parent)
        self._program = program
        self._process: QProcess | None = None
        self._output_dir: Path | None = None
        self._input_stem = ""
        self._started_at = 0.0
        self._last_percent: int | None = None
        self._last_stage = "starting"
        self._cancelled = False
        self._output_tail: list[str] = []

    # -- public API ----------------------------------------------------------

    @property
    def is_running(self) -> bool:
        """True while a separation process is active."""
        return self._process is not None and self._process.state() != QProcess.NotRunning

    def run(self, options: SeparationOptions, audio_file: Path) -> None:
        """Start a separation run; results arrive via signals."""
        if self.is_running:
            self.failed.emit("A separation is already running")
            return

        options.validate()
        self._cancelled = False
        self._last_percent = None
        self._last_stage = "starting"
        self._output_tail = []
        self._output_dir = Path(options.output_dir)
        self._input_stem = audio_file.stem
        self._started_at = time.time()

        process = QProcess(self)
        self._program = resolve_cli_program(self._program)
        process.setProgram(self._program)
        process.setArguments(build_cli_args(options, audio_file))
        environment = QProcessEnvironment.systemEnvironment()
        environment.insert("PATH", self._clean_path_string(self._program))
        process.setProcessEnvironment(environment)
        process.setProcessChannelMode(QProcess.MergedChannels)
        process.readyReadStandardOutput.connect(self._on_output)
        process.finished.connect(self._on_finished)
        process.errorOccurred.connect(self._on_error)

        self._process = process
        self._emit_progress("starting", 0, "Starting audio-separator")
        process.start()

    def cancel(self) -> None:
        """Cancel the running separation (hard-kill; safe on Windows)."""
        self._cancelled = True
        if self.is_running and self._process is not None:
            self._process.kill()

    # -- internals ------------------------------------------------------------

    @classmethod
    def _clean_path_string(cls, cli_program: str) -> str:
        """PATH for the child CLI, free of foreign conda/venv DLL dirs.

        Conda's ``Library\\bin`` (and similar vendored DLL directories of
        *other* environments) can shadow DLLs the CLI's torch needs
        ("procedure not found").  The CLI's own directory is prepended;
        foreign DLL directories are dropped.
        """
        parts = [
            p for p in os.environ.get("PATH", "").split(os.pathsep) if p
        ]
        kept = [p for p in parts if not cls._is_foreign_dll_dir(Path(p))]
        cli_dir = str(Path(cli_program).parent)
        if cli_dir not in kept:
            kept.insert(0, cli_dir)
        return os.pathsep.join(kept)

    @staticmethod
    def _is_foreign_dll_dir(path: Path) -> bool:
        """True for conda-style ``Library\\bin`` dirs of other environments."""
        return path.name.lower() == "bin" and path.parent.name.lower() == "library"

    def _on_output(self) -> None:
        """Parse newly available CLI output for stage/percent updates."""
        if self._process is None:
            return
        text = bytes(self._process.readAllStandardOutput()).decode(
            "utf-8", errors="replace"
        )
        for line in text.splitlines():
            self._parse_line(line.strip())
            if line.strip():
                self._output_tail.append(line.strip())
        if len(self._output_tail) > self.OUTPUT_TAIL_LINES:
            del self._output_tail[:-self.OUTPUT_TAIL_LINES]

    def _parse_line(self, line: str) -> None:
        """Update stage/percent from one output line."""
        for marker, stage, percent in STAGE_MARKERS:
            if marker in line:
                self._last_stage = stage
                self._emit_progress(stage, percent, line)
                return

        if "|" in line and self._tqdm_percent(line) is not None:
            percent = self._tqdm_percent(line)
            self._last_stage = "separating"
            self._last_percent = percent
            self._emit_progress("separating", percent, line)

    @staticmethod
    def _tqdm_percent(line: str) -> int | None:
        """Extract the integer percent of a tqdm-style line, if any."""
        if "%" not in line:
            return None
        token = line.split("%", 1)[0].split()[-1] if line.split("%", 1)[0] else ""
        if not token.isdigit():
            return None
        value = int(token)
        return value if 0 <= value <= 100 else None

    def _on_error(self, error) -> None:  # noqa: ANN001 - QProcess::ProcessError
        """Handle process-level errors (e.g. CLI not found)."""
        if error == QProcess.FailedToStart:
            self.failed.emit(
                f"Could not start audio-separator ({self._program}). "
                "Check that the CLI is installed."
            )
            self._process = None

    def _on_finished(self, exit_code: int, _status) -> None:  # noqa: ANN001
        """Finalize the run: collect stems or report failure."""
        process = self._process
        self._process = None
        if process is None:
            return

        if self._cancelled:
            self._emit_progress("failed", None, "Separation cancelled")
            self.failed.emit("Separation cancelled")
            return

        if exit_code != 0:
            tail = "\n".join(self._output_tail[-10:])
            message = f"audio-separator exited with code {exit_code}"
            if tail:
                message = f"{message}\nLast CLI output:\n{tail}"
            self._emit_progress("failed", None, message)
            self.failed.emit(message)
            return

        stems = self._collect_stems()
        self._emit_progress("done", 100, f"{len(stems)} stems written")
        self.finishedWithStems.emit(stems)

    def _collect_stems(self) -> list[Stem]:
        """Find stem files written to the output dir during this run."""
        if self._output_dir is None or not self._output_dir.is_dir():
            return []
        stems: list[Stem] = []
        for path in sorted(self._output_dir.iterdir()):
            if not path.is_file():
                continue
            if not path.name.startswith(f"{self._input_stem}_"):
                continue
            if path.stat().st_mtime < self._started_at:
                continue
            stems.append(Stem(name=self.stem_name_from(path.name), path=path))
        return stems

    @staticmethod
    def stem_name_from(file_name: str) -> str:
        """Extract the stem name from ``{input}_({stem})_{model}.{ext}``."""
        match = re.search(r"\(([^)]+)\)", file_name)
        if match:
            return match.group(1)
        base = file_name.rsplit(".", 1)[0]
        parts = base.split("_", 1)
        return parts[1] if len(parts) > 1 else base

    def _emit_progress(self, stage: str, percent: int | None, message: str) -> None:
        """Emit a :class:`ProgressUpdate` signal."""
        self.progressChanged.emit(
            ProgressUpdate(stage=stage, percent=percent, message=message)
        )
