"""Panel with the separation parameter controls."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QLineEdit,
    QRadioButton,
    QSpinBox,
    QWidget,
)

from app.models.common import SeparationOptions

ENSEMBLE_ALGORITHMS = (
    "avg_wave",
    "median_wave",
    "min_wave",
    "max_wave",
    "avg_fft",
    "median_fft",
    "min_fft",
    "max_fft",
    "uvr_max_spec",
    "uvr_min_spec",
    "ensemble_wav",
)


class OptionsPanel(QWidget):
    """Collects the minimum parameter set required by AGENTS.md."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._build()
        self.reset_to_defaults()

    def _build(self) -> None:
        """Create widgets and layout."""
        self.group = QGroupBox("Model parameters", self)
        self.autocast_radio = QRadioButton("Use autocast", self.group)
        self.fp16_radio = QRadioButton("Use native fp16", self.group)
        self.precision_group = QButtonGroup(self.group)
        self.precision_group.addButton(self.autocast_radio)
        self.precision_group.addButton(self.fp16_radio)

        self.chunk_spin = QDoubleSpinBox(self.group)
        self.chunk_spin.setRange(0.0, 360000.0)
        self.chunk_spin.setSpecialValueText("Off")
        self.chunk_spin.setSuffix(" s")

        self.algorithm_combo = QComboBox(self.group)
        self.algorithm_combo.addItem("None", None)
        for algorithm in ENSEMBLE_ALGORITHMS:
            self.algorithm_combo.addItem(algorithm, algorithm)

        self.preset_line = QLineEdit(self.group)
        self.preset_line.setPlaceholderText("e.g. karaoke")

        self.format_combo = QComboBox(self.group)
        self.format_combo.addItem("FLAC", "FLAC")
        self.format_combo.addItem("MP3", "MP3")
        self.format_combo.addItem("WAV", "WAV")

        self.bitrate_edit = QLineEdit(self.group)
        self.bitrate_edit.setPlaceholderText("320k")
        self.bitrate_edit.setText("320k")

        self.batch_spin = QSpinBox(self.group)
        self.batch_spin.setRange(1, 128)

        form = QFormLayout(self.group)
        form.addRow(self.autocast_radio)
        form.addRow(self.fp16_radio)
        form.addRow("Chunk duration", self.chunk_spin)
        form.addRow("Ensemble algorithm", self.algorithm_combo)
        form.addRow("Ensemble preset", self.preset_line)
        form.addRow("Output format", self.format_combo)
        form.addRow("Output bitrate (MP3)", self.bitrate_edit)
        form.addRow("VR batch size", self.batch_spin)

        layout = QFormLayout(self)
        layout.addRow(self.group)

    def reset_to_defaults(self) -> None:
        """Restore documented defaults."""
        self.autocast_radio.setChecked(True)
        self.chunk_spin.setValue(0.0)
        self.algorithm_combo.setCurrentIndex(0)
        self.preset_line.clear()
        self.bitrate_edit.setText("320k")
        self.batch_spin.setValue(1)

    def collect(self) -> dict:
        """Return the widget values as a plain dict."""
        chunk = self.chunk_spin.value()
        return {
            "use_autocast": self.autocast_radio.isChecked(),
            "use_native_fp16": self.fp16_radio.isChecked(),
            "chunk_duration": chunk if chunk > 0 else None,
            "ensemble_algorithm": self.algorithm_combo.currentData(),
            "ensemble_preset": self.preset_line.text().strip() or None,
            "output_format": self.format_combo.currentData() or "FLAC",
            "output_bitrate": self.bitrate_edit.text().strip() or None,
            "vr_batch_size": self.batch_spin.value(),
        }

    def apply_to(self, options: SeparationOptions) -> SeparationOptions:
        """Fill an existing :class:`SeparationOptions` from the widgets."""
        for key, value in self.collect().items():
            setattr(options, key, value)
        return options


__all__ = ["ENSEMBLE_ALGORITHMS", "OptionsPanel"]
