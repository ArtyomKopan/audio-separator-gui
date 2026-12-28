"""Localization scaffolding: language list, QSettings persistence, translator."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QCoreApplication, QLocale, QSettings, QTranslator

#: Supported UI languages (BCP-47 codes used for QLocale).
LANGUAGES: tuple[str, ...] = ("en", "ru")

#: Directory containing compiled ``.qm`` translations.
_TRANSLATIONS_DIR = Path(__file__).resolve().parent.parent / "translations"

#: QSettings key storing the selected language.
LANGUAGE_SETTING_KEY = "ui/language"

_SETTINGS_ORG = "audio-separator-gui"
_SETTINGS_APP = "audio-separator-gui"


def load_saved_language(settings: QSettings | None = None) -> str:
    """Return the persisted language, defaulting to ``en``."""
    settings = settings or QSettings(_SETTINGS_ORG, _SETTINGS_APP)
    language = str(settings.value(LANGUAGE_SETTING_KEY, "en"))
    return language if language in LANGUAGES else "en"


def save_language(language: str, settings: QSettings | None = None) -> None:
    """Persist the selected language (must be in :data:`LANGUAGES`)."""
    if language not in LANGUAGES:
        raise ValueError(f"Unsupported language: {language}")
    settings = settings or QSettings(_SETTINGS_ORG, _SETTINGS_APP)
    settings.setValue(LANGUAGE_SETTING_KEY, language)


def make_translator(language: str, translations_dir: str | None = None) -> QTranslator | None:
    """Load a ``.qm`` translator for *language*, if a translation exists.

    Returns ``None`` for ``en`` (built-in) or when no ``.qm`` file exists
    yet (ru translations land in a later phase).
    """
    if language == "en":
        return None
    base = translations_dir or str(_TRANSLATIONS_DIR)
    translator = QTranslator()
    if translator.load(QLocale(), "app", "_", base):
        QCoreApplication.installTranslator(translator)
        return translator
    return None


__all__ = ["LANGUAGES", "LANGUAGE_SETTING_KEY", "load_saved_language",
           "make_translator", "save_language"]
