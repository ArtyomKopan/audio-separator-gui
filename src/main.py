"""Application entry point."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from app.ui.i18n import load_saved_language, make_translator
from app.ui.main_window import MainWindow


def _run_smoke(app: QApplication) -> int:
    """Create the window, verify it constructs, and exit (for packaging)."""
    window = MainWindow()
    window.show()
    print(  # noqa: T201
        f"SMOKE OK: models={window.model_combo.count()} "
        f"options={type(window.options_panel).__name__}"
    )
    window.close()
    app.quit()
    return 0


def main() -> int:
    """Create the Qt application and show the main window."""
    app = QApplication(sys.argv)
    translator = make_translator(load_saved_language())
    if translator is not None:
        app.installTranslator(translator)

    if "--smoke" in sys.argv:
        return _run_smoke(app)

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
