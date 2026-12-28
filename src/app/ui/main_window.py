"""Main window: file list, model selector, options, progress, log."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.audio.loader import AudioFile, AudioLoader, AudioLoadError
from app.models.common import ProgressUpdate, SeparationOptions
from app.models.model_catalog import ModelCatalog
from app.core.qprocess_runner import QProcessRunner
from app.ui.i18n import save_language
from app.ui.options_panel import OptionsPanel
from app.utils.resources import check_disk_space, check_vram, is_ffmpeg_available, model_file_dir

AUDIO_FILE_FILTER = (
    "Audio files (*.mp3 *.m4a *.flac *.alac *.aac *.wav *.ogg);;All files (*)"
)


class MainWindow(QMainWindow):
    """Top-level application window (Phase 2 scope)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Audio Separator")
        self.resize(900, 600)

        self.loader = AudioLoader()
        self.catalog = ModelCatalog()
        self.runner = QProcessRunner(self)

        self._audio_files: list[AudioFile] = []
        self._running = False

        self._build_widgets()
        self._connect_signals()
        self._populate_models()

    # -- UI construction ------------------------------------------------------

    def _build_widgets(self) -> None:
        """Create widgets and layouts."""
        self.file_list = QListWidget(self)
        self.add_files_button = QPushButton("Add files…", self)
        self.remove_file_button = QPushButton("Remove selected", self)

        self.model_combo = QComboBox(self)
        self.refresh_models_button = QPushButton("Refresh", self)
        self.model_warning_label = QLabel("", self)
        self.model_warning_label.setWordWrap(True)
        self.model_warning_label.setStyleSheet("color: darkorange;")

        self.options_panel = OptionsPanel(self)

        self.separate_button = QPushButton("Separate", self)
        self.cancel_button = QPushButton("Cancel", self)
        self.cancel_button.setEnabled(False)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setRange(0, 100)
        self.stage_label = QLabel("Ready", self)

        self.log_view = QTextEdit(self)
        self.log_view.setReadOnly(True)

        left = QWidget(self)
        left_layout = QVBoxLayout(left)
        left_layout.addWidget(self.file_list)
        buttons = QHBoxLayout()
        buttons.addWidget(self.add_files_button)
        buttons.addWidget(self.remove_file_button)
        left_layout.addLayout(buttons)
        left_layout.addWidget(QLabel("Model", self))
        model_row = QHBoxLayout()
        model_row.addWidget(self.model_combo)
        model_row.addWidget(self.refresh_models_button)
        left_layout.addLayout(model_row)
        left_layout.addWidget(self.model_warning_label)
        left_layout.addWidget(self.options_panel)
        left_layout.addStretch(1)
        self._build_menu()

        right = QWidget(self)
        right_layout = QVBoxLayout(right)
        action_row = QHBoxLayout()
        action_row.addWidget(self.separate_button)
        action_row.addWidget(self.cancel_button)
        right_layout.addLayout(action_row)
        right_layout.addWidget(self.progress_bar)
        right_layout.addWidget(self.stage_label)
        right_layout.addWidget(self.log_view)

        splitter = QSplitter(Qt.Horizontal, self)
        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setSizes([450, 450])
        self.setCentralWidget(splitter)

    def _connect_signals(self) -> None:
        """Wire widget and runner signals."""
        self.add_files_button.clicked.connect(self._on_add_files)
        self.remove_file_button.clicked.connect(self._on_remove_selected)
        self.refresh_models_button.clicked.connect(self._populate_models)
        self.separate_button.clicked.connect(self._on_separate)
        self.cancel_button.clicked.connect(self._on_cancel)
        self.runner.progressChanged.connect(self._on_progress)
        self.runner.finishedWithStems.connect(self._on_finished)
        self.runner.failed.connect(self._on_failed)

    def _build_menu(self) -> None:
        """Create the menu bar (language switcher)."""
        menu_bar = self.menuBar()
        language_menu = menu_bar.addMenu(self.tr("Language"))
        for code, label in (("en", "English"), ("ru", "Русский")):
            action = language_menu.addAction(label)
            action.setData(code)
            action.triggered.connect(
                lambda _checked, code=code: self._on_language_selected(code)
            )

    def _on_language_selected(self, code: str) -> None:
        """Persist the chosen language; a restart applies it."""
        save_language(code)
        QMessageBox.information(
            self,
            self.tr("Language"),
            self.tr("Language saved. Restart the application to apply it."),
        )

    # -- model list -------------------------------------------------------------

    def _populate_models(self) -> None:
        """Fill the model combo from the (cached) catalog."""
        try:
            models = self.catalog.get_models()
        except Exception as exc:  # pylint: disable=broad-exception-caught
            self.model_warning_label.setText(
                self.tr("Could not load model list: {error}").format(error=exc)
            )
            return

        self.model_combo.clear()
        for model in sorted(models, key=lambda m: m.display_name.lower()):
            self.model_combo.addItem(model.display_name, model.filename)
        self.model_combo.currentIndexChanged.connect(self._on_model_changed)
        self._on_model_changed()

    def _on_model_changed(self) -> None:
        """Check resources for the selected model and show warnings."""
        warnings = []
        disk_warning = check_disk_space(model_file_dir())
        if disk_warning:
            warnings.append(disk_warning)
        vram_warning = check_vram()
        if vram_warning:
            warnings.append(vram_warning)
        self.model_warning_label.setText("\n".join(warnings))

    # -- file management ----------------------------------------------------------

    def _on_add_files(self) -> None:
        """Open a file dialog and load the selected audio files."""
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Add audio files", "", AUDIO_FILE_FILTER
        )
        for path_str in paths:
            path = Path(path_str)
            try:
                audio_file = self.loader.load(path)
            except AudioLoadError as exc:
                QMessageBox.warning(self, "Load error", str(exc))
                continue
            self._audio_files.append(audio_file)
            self.file_list.addItem(QListWidgetItem(audio_file.name))

    def _on_remove_selected(self) -> None:
        """Remove the selected entries from the file list."""
        for item in self.file_list.selectedItems():
            row = self.file_list.row(item)
            self.file_list.takeItem(row)
            del self._audio_files[row]

    # -- separation ----------------------------------------------------------------

    def _current_model_filename(self) -> str:
        """Return the selected model filename (empty if none)."""
        data = self.model_combo.currentData()
        return str(data) if data else ""

    def _on_separate(self) -> None:
        """Start a separation run for the first file in the list."""
        if self._running or not self._audio_files:
            return
        model_filename = self._current_model_filename()
        if not model_filename:
            self._log("Select a model first")
            return

        audio_file = self._audio_files[0]
        output_dir = audio_file.path.parent / "separated"
        options = SeparationOptions(
            model_filename=model_filename,
            output_dir=output_dir,
        )
        self.options_panel.apply_to(options)
        if options.output_format.upper() == "MP3" and not is_ffmpeg_available():
            QMessageBox.warning(
                self,
                self.tr("ffmpeg required"),
                self.tr(
                    "MP3 export requires ffmpeg on PATH. Install ffmpeg or "
                    "choose another output format."
                ),
            )
            return
        try:
            options.validate()
        except ValueError as exc:
            QMessageBox.warning(self, self.tr("Invalid options"), str(exc))
            return

        self._running = True
        self._set_running_state(True)
        self._log(f"Separating {audio_file.name} with {model_filename}")
        self.runner.run(options, audio_file.path)

    def _on_cancel(self) -> None:
        """Cancel the running separation."""
        self.runner.cancel()

    def _on_progress(self, update: ProgressUpdate) -> None:
        """Reflect a progress update in the progress bar and log."""
        if update.percent is not None:
            self.progress_bar.setValue(int(update.percent))
        self.stage_label.setText(update.stage.replace("_", " ").title())
        if update.message:
            self._log(update.message)

    def _on_finished(self, stems: list) -> None:
        """Handle successful completion."""
        self._running = False
        self._set_running_state(False)
        self._log(f"Done: {', '.join(str(s.path) for s in stems)}")

    def _on_failed(self, message: str) -> None:
        """Handle failure or cancellation."""
        self._running = False
        self._set_running_state(False)
        self._log(f"Failed: {message}")

    # -- helpers ------------------------------------------------------------------

    def _set_running_state(self, running: bool) -> None:
        """Enable/disable controls depending on run state."""
        self.separate_button.setEnabled(not running)
        self.cancel_button.setEnabled(running)
        self.add_files_button.setEnabled(not running)
        self.remove_file_button.setEnabled(not running)
        self.progress_bar.setValue(0 if not running else self.progress_bar.value())

    def _log(self, message: str) -> None:
        """Append a message to the log view."""
        self.log_view.append(message)


__all__ = ["AUDIO_FILE_FILTER", "MainWindow"]
