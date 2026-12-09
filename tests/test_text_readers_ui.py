"""Test that the bridge offers and runs a classic text reader only together with the Fast model."""

import json
from pathlib import Path

import pytest
from PIL import Image

from unscan import ui_api
from unscan.catalog import parse_catalog
from unscan.settings import Settings, app_dirs
from unscan.ui_api import Api

_ENTRY = {
    "id": "ocr_easyocr",
    "kind": "ocr_engine",
    "name": "EasyOCR",
    "ocr": "easyocr",
    "fit": "quick",
    "in_docling": True,
    "size_mb": {"easyocr": 153},
}


def _install_fast() -> None:
    app_dirs().models.mkdir(parents=True, exist_ok=True)
    (app_dirs().models / "hare.ready").write_text("", encoding="utf-8")


def test_a_text_reader_does_not_start_without_the_fast_model(
    app_home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Say that Fast is missing before the conversion starts."""
    root = app_dirs().models
    root.mkdir(parents=True)
    description = {"id": "ocr_easyocr", "engine": "easyocr", "size_mb": 153, "name": "EasyOCR"}
    (root / "ocr_easyocr.json").write_text(json.dumps(description), encoding="utf-8")
    (root / "ocr_easyocr.ready").write_text("EasyOcr", encoding="utf-8")
    png = tmp_path / "scan.png"
    Image.new("RGB", (40, 30), "white").save(png)
    api = Api(Settings())
    assert "error" not in api._accept(png)
    started: list[object] = []
    monkeypatch.setattr(api._workflow, "start", started.append)
    assert api.start_convert("ocr_easyocr", "docx")["error"] == "error.needs_fast"
    _install_fast()
    assert api.start_convert("ocr_easyocr", "docx") == {}
    assert [job.model for job in started] == ["ocr_easyocr"]


def test_a_text_reader_can_be_added_only_with_the_fast_model(
    app_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """List it as waiting for Fast, and refuse its download until Fast is installed."""
    monkeypatch.setattr(
        ui_api, "load_catalog", lambda online: parse_catalog({"schema": 1, "models": [_ENTRY]})
    )
    started: list[str] = []
    monkeypatch.setattr(ui_api.ModelManager, "start", lambda self, model: started.append(model))
    api = Api(Settings(online_catalog=True))
    (row,) = api.catalog()["models"]
    assert (row["available"], row["reason"]) == (False, "needs_fast")
    assert api.download_model("ocr_easyocr")["error"] == "error.needs_fast"
    _install_fast()
    (row,) = api.catalog()["models"]
    assert row["available"] is True
    assert api.download_model("ocr_easyocr") == {}
    assert started == ["ocr_easyocr"]
