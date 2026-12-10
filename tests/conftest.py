"""Provide isolated app paths and model-free document fixtures."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from docling_core.types.doc import (
    BoundingBox,
    DocItemLabel,
    DoclingDocument,
    ImageRef,
    ProvenanceItem,
    Size,
    TableCell,
    TableData,
)
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _restore_easyocr_home() -> Iterator[None]:
    """Undo the EasyOCR home that building EasyOCR options sets for the rest of the process."""
    before = os.environ.get("EASYOCR_MODULE_PATH")
    yield
    if before is None:
        os.environ.pop("EASYOCR_MODULE_PATH", None)
    else:
        os.environ["EASYOCR_MODULE_PATH"] = before


@pytest.fixture
def app_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point the app at a temporary home for this test."""
    path = tmp_path / "home"
    monkeypatch.setenv("UNSCAN_HOME", str(path))
    return path


@pytest.fixture
def models_home(monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point the app at a persistent home that can reuse downloaded models."""
    path = REPO_ROOT / ".test-home"
    monkeypatch.setenv("UNSCAN_HOME", str(path))
    return path


@pytest.fixture
def data_dir() -> Path:
    """Return the directory containing the read-only sample inputs."""
    return REPO_ROOT / "data"


def _sample_table() -> TableData:
    rows = [
        ["Rok", "Počet", "Podíl"],
        ["2011", "1 234,56", "12,5"],
        ["2020", "7 890", "0,5"],
    ]
    cells = [
        TableCell(
            text=text,
            start_row_offset_idx=row,
            end_row_offset_idx=row + 1,
            start_col_offset_idx=column,
            end_col_offset_idx=column + 1,
            column_header=row == 0,
        )
        for row, values in enumerate(rows)
        for column, text in enumerate(values)
    ]
    return TableData(num_rows=3, num_cols=3, table_cells=cells)


@pytest.fixture
def sample_document() -> DoclingDocument:
    """Build a small Czech document covering the exporter item types."""
    document = DoclingDocument(name="Sample document")
    document.add_page(page_no=1, size=Size(width=600, height=800))
    document.add_title("Příliš žluťoučký kůň")
    document.add_heading("Úvod", level=1)
    document.add_text(DocItemLabel.PARAGRAPH, "Příliš žluťoučký kůň úpěl ďábelské ódy.")
    document.add_heading("Detaily", level=2)

    bullets = document.add_list_group()
    document.add_list_item("první", marker="•", parent=bullets)
    second_item = document.add_list_item("druhý", marker="•", parent=bullets)
    nested_bullets = document.add_list_group(parent=second_item)
    document.add_list_item("vnořený", marker="•", parent=nested_bullets)

    numbered = document.add_list_group()
    document.add_list_item("jedna", enumerated=True, marker="1.", parent=numbered)
    document.add_list_item("dvě", enumerated=True, marker="2.", parent=numbered)

    document.add_heading("Hluboký nadpis", level=4)
    document.add_table(_sample_table())
    image = ImageRef.from_pil(Image.new("RGB", (40, 30), color="red"), dpi=72)
    picture = document.add_picture(image=image)
    caption = document.add_text(DocItemLabel.CAPTION, "Obrázek 1: Graf", parent=picture)
    picture.captions.append(caption.get_ref())
    document.add_code("print('ahoj')")
    document.add_formula("E = mc^2")

    for label, text, top in (
        (DocItemLabel.PAGE_HEADER, "Firma s.r.o.", 10),
        (DocItemLabel.PAGE_FOOTER, "Strana 1", 770),
    ):
        provenance = ProvenanceItem(
            page_no=1,
            bbox=BoundingBox(l=10, t=top, r=100, b=top + 20),
            charspan=(0, len(text)),
        )
        document.add_text(label, text, prov=provenance)

    return document


class FakeWindow:
    """Records what the API asks the window to do."""

    def __init__(self) -> None:
        self.dialog_answer: list[str] | None = None
        self.dialogs: list[tuple[object, dict]] = []
        self.scripts: list[str] = []

    def create_file_dialog(self, kind: object, **options: object) -> list[str] | None:
        self.dialogs.append((kind, options))
        return self.dialog_answer

    def evaluate_js(self, script: str) -> None:
        self.scripts.append(script)


@pytest.fixture
def window(monkeypatch: pytest.MonkeyPatch) -> FakeWindow:
    """Give every Api the same fake window."""
    from unscan.ui_api import Api

    fake = FakeWindow()
    monkeypatch.setattr(Api, "_window", staticmethod(lambda: fake))
    monkeypatch.setattr(Api, "_bind_drop", lambda self: None)
    return fake


@pytest.fixture
def png(tmp_path: Path) -> Path:
    """A small supported input."""
    path = tmp_path / "in" / "Scan 1.png"
    path.parent.mkdir()
    Image.new("RGB", (40, 30), "white").save(path)
    return path
