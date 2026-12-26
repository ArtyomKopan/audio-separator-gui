"""Model catalog: fetch supported models and cache them to disk.

Models come from ``Separator().list_supported_model_files()``.  The list
is cached as JSON under the app's data directory
(``QStandardPaths.AppLocalDataLocation``) so the UI can show models when
offline.
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from PySide6.QtCore import QStandardPaths

#: Consider the cache stale after 7 days.
CACHE_TTL_SECONDS = 7 * 24 * 3600


@dataclass(frozen=True)
class ModelInfo:
    """One supported separation model, normalized."""

    filename: str
    name: str
    arch: str
    stems: tuple[str, ...]

    @property
    def display_name(self) -> str:
        """Name shown in the model selector."""
        return f"{self.name} [{self.arch}]"


def data_dir() -> Path:
    """App-local data directory (created if missing)."""
    base = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.AppLocalDataLocation
    )
    path = Path(base)
    path.mkdir(parents=True, exist_ok=True)
    return path


class ModelCatalog:
    """Fetches and caches the list of supported separation models."""

    def __init__(self, cache_path: Path | None = None) -> None:
        """Create a catalog; *cache_path* overrides the default location."""
        self.cache_path = cache_path or (data_dir() / "model_cache.json")

    # -- public API ---------------------------------------------------------

    def fetch(self) -> list[ModelInfo]:
        """Fetch models from the library (slow; heavy imports)."""
        from audio_separator.separator import Separator  # pylint: disable=import-outside-toplevel

        separator = Separator()
        raw = separator.list_supported_model_files()
        return normalize_model_list(raw)

    def get_models(self, max_age_seconds: float = CACHE_TTL_SECONDS) -> list[ModelInfo]:
        """Return models from cache; fetch and refresh only when stale.

        Raises no exception on fetch failure when a cache exists; returns
        the cached list instead (offline support).
        """
        cached = self.load_cache()
        if cached is not None and not self._is_stale(max_age_seconds):
            return cached

        try:
            models = self.fetch()
        except Exception:  # noqa: BLE001 - offline / import failure fallback
            if cached is not None:
                return cached
            raise
        self.save_cache(models)
        return models

    # -- cache ---------------------------------------------------------------

    def load_cache(self) -> list[ModelInfo] | None:
        """Return cached models, or ``None`` if the cache is missing/broken."""
        models, _ = self._read_cache()
        return models

    def _read_cache(self) -> tuple[list[ModelInfo] | None, float | None]:
        """Read the cache; return (models, fetched_at) or (None, None)."""
        if not self.cache_path.is_file():
            return None, None
        try:
            payload = json.loads(self.cache_path.read_text(encoding="utf-8"))
            models = [
                ModelInfo(
                    filename=item["filename"],
                    name=item["name"],
                    arch=item["arch"],
                    stems=tuple(item["stems"]),
                )
                for item in payload["models"]
            ]
            return models, float(payload["fetched_at"])
        except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError):
            return None, None

    def save_cache(self, models: list[ModelInfo]) -> None:
        """Write *models* to the JSON cache with a timestamp."""
        payload = {
            "fetched_at": time.time(),
            "models": [asdict(m) for m in models],
        }
        try:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except OSError:
            pass  # cache is best-effort

    def _is_stale(self, max_age: float) -> bool:
        """True when the cache file is older than *max_age* seconds."""
        _, fetched_at = self._read_cache()
        if fetched_at is None:
            return True
        return (time.time() - fetched_at) > max_age


def normalize_model_list(raw: dict) -> list[ModelInfo]:
    """Convert ``list_supported_model_files()`` output to ``ModelInfo`` rows.

    Expected shape: ``{arch: {display_name: {filename, scores...}}}``.
    """
    models: list[ModelInfo] = []
    for arch, entries in (raw or {}).items():
        if not isinstance(entries, dict):
            continue
        for name, meta in entries.items():
            if not isinstance(meta, dict) or "filename" not in meta:
                continue
            scores = meta.get("scores")
            if isinstance(scores, dict) and scores:
                stems = tuple(scores.keys())
            else:
                stems = tuple(
                    key for key in meta if key not in ("filename", "scores", "description")
                )
            models.append(
                ModelInfo(
                    filename=meta["filename"],
                    name=name,
                    arch=arch,
                    stems=stems,
                )
            )
    return models


__all__ = ["CACHE_TTL_SECONDS", "ModelCatalog", "ModelInfo", "data_dir", "normalize_model_list"]
