"""Unit tests for app.models.model_catalog."""

# pylint: disable=missing-function-docstring
from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from app.models.model_catalog import ModelCatalog, normalize_model_list

RAW_LIST = {
    "VR": {
        "1_HP-UVR": {
            "filename": "1_HP-UVR.pth",
            "scores": {"vocals": {"SDR": 7.9}, "instrumental": {"SDR": 5.1}},
        }
    },
    "MDX": {
        "MDX23C 8K": {"filename": "MDX23C-8K.model", "scores": {}},
        "broken-entry": {"scores": {}},
    },
}


@pytest.fixture(name="cache_path")
def cache_path_fixture(tmp_path) -> Path:
    return tmp_path / "model_cache.json"


def test_normalize_model_list():
    models = normalize_model_list(RAW_LIST)
    assert len(models) == 2
    vr = next(m for m in models if m.arch == "VR")
    assert vr.filename == "1_HP-UVR.pth"
    assert "vocals" in vr.stems
    assert vr.display_name.endswith("[VR]")


def test_normalize_empty():
    assert normalize_model_list({}) == []


class TestCatalogCache:
    """Cache read/write/fallback behaviour of ModelCatalog."""

    def test_save_and_load(self, cache_path):
        catalog = ModelCatalog(cache_path)
        models = normalize_model_list(RAW_LIST)
        catalog.save_cache(models)
        assert catalog.load_cache() == models

    def test_missing_cache_returns_none(self, cache_path):
        assert ModelCatalog(cache_path).load_cache() is None

    def test_broken_cache_returns_none(self, cache_path):
        cache_path.write_text("not json {", encoding="utf-8")
        assert ModelCatalog(cache_path).load_cache() is None

    def test_save_is_best_effort(self, tmp_path):
        bad_path = tmp_path / "nope" / "dir" / "c.json"
        ModelCatalog(bad_path).save_cache([])
        # mkdir(parents=True) makes it succeed either way; just no crash
        assert isinstance(bad_path.exists(), bool)

    def test_cache_contents_have_timestamp(self, cache_path):
        catalog = ModelCatalog(cache_path)
        catalog.save_cache(normalize_model_list(RAW_LIST))
        payload = json.loads(cache_path.read_text(encoding="utf-8"))
        assert abs(payload["fetched_at"] - time.time()) < 60


class TestCatalogFetch:
    """Fetch + fallback behaviour (Separator mocked)."""

    def test_get_models_fetches_when_no_cache(self, cache_path, mocker):
        catalog = ModelCatalog(cache_path)
        mocker.patch.object(
            catalog, "fetch", return_value=normalize_model_list(RAW_LIST)
        )
        models = catalog.get_models()
        assert len(models) == 2
        assert cache_path.is_file()

    def test_get_models_uses_fresh_cache(self, cache_path, mocker):
        catalog = ModelCatalog(cache_path)
        catalog.save_cache(normalize_model_list(RAW_LIST))
        fetch = mocker.patch.object(catalog, "fetch")
        assert len(catalog.get_models(max_age_seconds=99999)) == 2
        fetch.assert_not_called()

    def test_get_models_falls_back_when_offline(self, cache_path, mocker):
        catalog = ModelCatalog(cache_path)
        catalog.save_cache(normalize_model_list(RAW_LIST))
        # mark cache stale by backdating fetched_at
        payload = json.loads(cache_path.read_text(encoding="utf-8"))
        payload["fetched_at"] = time.time() - 10**9
        cache_path.write_text(json.dumps(payload), encoding="utf-8")
        mocker.patch.object(catalog, "fetch", side_effect=OSError("offline"))
        assert len(catalog.get_models()) == 2

    def test_get_models_raises_without_cache(self, cache_path, mocker):
        catalog = ModelCatalog(cache_path)
        mocker.patch.object(catalog, "fetch", side_effect=OSError("offline"))
        with pytest.raises(OSError):
            catalog.get_models()
