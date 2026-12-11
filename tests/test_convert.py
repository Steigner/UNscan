"""Test image preparation and model-free conversion behavior."""

import json
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from docling_core.types.doc import (
    BoundingBox,
    ContentLayer,
    DocItemLabel,
    DoclingDocument,
    ProvenanceItem,
    Size,
)
from PIL import Image

from unscan import convert as convert_module
from unscan import fast_options
from unscan.convert import (
    ConversionCancelled,
    ConversionError,
    convert,
    prepare_input,
    remove_repeated_headers,
)
from unscan.fast_options import FastOptions
from unscan.settings import app_dirs


def test_prepare_input_gif_first_frame(tmp_path: Path) -> None:
    source = tmp_path / "two.gif"
    first = Image.new("RGB", (4, 4), "red")
    second = Image.new("RGB", first.size, "blue")
    first.save(source, save_all=True, append_images=[second])

    with Image.open(prepare_input(source, tmp_path)) as result:
        assert result.format == "PNG"
        assert result.n_frames == 1
        assert result.getpixel((0, 0)) == (255, 0, 0)


def test_prepare_input_flattens_transparency_on_white(tmp_path: Path) -> None:
    source = tmp_path / "transparent.png"
    image = Image.new("RGBA", (2, 1), (255, 0, 0, 0))
    image.putpixel((1, 0), (255, 0, 0, 128))
    image.save(source)

    with Image.open(prepare_input(source, tmp_path)) as result:
        assert result.mode == "RGB"
        assert result.getpixel((0, 0)) == (255, 255, 255)
        assert result.getpixel((1, 0)) == (255, 127, 127)


def test_prepare_input_cmyk_to_rgb(tmp_path: Path) -> None:
    source = tmp_path / "cmyk.jpg"
    Image.new("CMYK", (4, 4), (0, 255, 255, 0)).save(source)

    with Image.open(prepare_input(source, tmp_path)) as result:
        assert result.mode == "RGB"
        assert result.getpixel((0, 0)) == (255, 0, 0)


def test_prepare_input_webp(tmp_path: Path) -> None:
    source = tmp_path / "test.webp"
    Image.new("RGB", (4, 4), "red").save(source, lossless=True)

    with Image.open(prepare_input(source, tmp_path)) as result:
        assert result.format == "PNG"
        assert result.getpixel((0, 0)) == (255, 0, 0)


def test_prepare_input_keeps_pdf(tmp_path: Path) -> None:
    source = tmp_path / "test.pdf"
    Image.new("RGB", (4, 4)).save(source)

    assert prepare_input(source, tmp_path) == source


def test_prepare_input_rejects_unsupported(tmp_path: Path) -> None:
    source = tmp_path / "test.txt"
    source.write_text("text", encoding="utf-8")

    with pytest.raises(ConversionError) as exc:
        prepare_input(source, tmp_path)
    assert exc.value.text_key == "error.unsupported"


def test_prepare_input_rejects_corrupt_image(tmp_path: Path) -> None:
    source = tmp_path / "bad.png"
    source.write_bytes(b"broken")

    with pytest.raises(ConversionError) as exc:
        prepare_input(source, tmp_path)
    assert exc.value.text_key == "error.unreadable"


def test_prepare_input_accepts_pil_image(tmp_path: Path) -> None:
    source = Image.new("RGB", (4, 4), "red")

    with Image.open(prepare_input(source, tmp_path)) as result:
        assert result.format == "PNG"
        assert result.getpixel((0, 0)) == (255, 0, 0)
    assert source.getpixel((0, 0)) == (255, 0, 0)


def test_prepare_input_non_ascii_path(tmp_path: Path) -> None:
    folder = tmp_path / "příliš žluťoučký"
    folder.mkdir()
    source = folder / "kůň.webp"
    Image.new("RGB", (4, 4), "blue").save(source, lossless=True)

    with Image.open(prepare_input(source, folder)) as result:
        assert result.getpixel((0, 0)) == (0, 0, 255)


def _add_text(document: DoclingDocument, label: DocItemLabel, text: str, page: int) -> None:
    provenance = ProvenanceItem(
        page_no=page,
        bbox=BoundingBox(l=0, t=16, r=100, b=30),
        charspan=(0, len(text)),
    )
    layer = (
        ContentLayer.FURNITURE
        if label in {DocItemLabel.PAGE_HEADER, DocItemLabel.PAGE_FOOTER}
        else ContentLayer.BODY
    )
    document.add_text(label, text, prov=provenance, content_layer=layer)


def test_remove_repeated_headers_drops_only_repeated() -> None:
    document = DoclingDocument(name="test")
    for page in range(1, 4):
        document.add_page(page_no=page, size=Size(width=600, height=800))
        _add_text(document, DocItemLabel.PAGE_HEADER, f"Firma s.r.o. – strana {page}", page)
        _add_text(document, DocItemLabel.PARAGRAPH, "Kept on every page", page)
    _add_text(document, DocItemLabel.PAGE_FOOTER, "Only on page 2", 2)

    cleaned = remove_repeated_headers(document)

    assert [item.text for item in cleaned.texts] == [
        "Kept on every page",
        "Kept on every page",
        "Kept on every page",
        "Only on page 2",
    ]
    assert "Only on page 2" in cleaned.export_to_markdown()


def _paged_document(pages: int) -> DoclingDocument:
    document = DoclingDocument(name="test")
    for page in range(1, pages + 1):
        document.add_page(page_no=page, size=Size(width=600, height=800))
        _add_text(document, DocItemLabel.PARAGRAPH, f"Body {page}", page)
    return document


def test_remove_repeated_headers_keeps_unique_footer_and_makes_it_visible() -> None:
    document = _paged_document(4)
    _add_text(document, DocItemLabel.PAGE_FOOTER, "Only on page 3", 3)
    footer = next(item for item in document.texts if item.label == DocItemLabel.PAGE_FOOTER)
    assert footer.content_layer == ContentLayer.FURNITURE

    cleaned = remove_repeated_headers(document)

    assert [item.text for item in cleaned.texts if item.text.startswith("Only")] == [
        "Only on page 3"
    ]
    assert footer.content_layer == ContentLayer.BODY
    assert "Only on page 3" in cleaned.export_to_markdown()


def test_remove_repeated_headers_needs_a_strict_majority() -> None:
    document = _paged_document(4)
    for page in (1, 2):
        _add_text(document, DocItemLabel.PAGE_FOOTER, f"Half {page}", page)
        _add_text(document, DocItemLabel.PAGE_FOOTER, f"Notice p. {page}", page)
    for page in (1, 2, 3):
        _add_text(document, DocItemLabel.PAGE_HEADER, f"Majority {page}", page)

    cleaned = remove_repeated_headers(document)

    texts = [item.text for item in cleaned.texts]
    # "Half N" and "Notice p. N" differ by the number only: 2 of 4 pages is not a majority.
    assert {"Half 1", "Half 2", "Notice p. 1", "Notice p. 2"} <= set(texts)
    assert not any(text.startswith("Majority") for text in texts)


def test_remove_repeated_headers_single_page_furniture_is_kept_and_visible() -> None:
    document = _paged_document(1)
    _add_text(document, DocItemLabel.PAGE_HEADER, "Firma s.r.o.", 1)
    _add_text(document, DocItemLabel.PAGE_FOOTER, "Strana 1", 1)

    markdown = remove_repeated_headers(document).export_to_markdown()

    assert "Firma s.r.o." in markdown
    assert "Strana 1" in markdown


def test_remove_repeated_headers_single_page_keeps_all(sample_document: DoclingDocument) -> None:
    expected = sample_document.model_dump()
    assert remove_repeated_headers(sample_document).model_dump() == expected


def test_convert_without_models_raises(app_home: Path) -> None:
    with pytest.raises(ConversionError) as exc:
        convert(Image.new("RGB", (4, 4)), "hare", "cs")

    assert exc.value.text_key == "error.models_missing"


def _ready_without_models(monkeypatch: pytest.MonkeyPatch, converter: object) -> None:
    monkeypatch.setattr(convert_module, "models_ready", lambda *_: True)
    monkeypatch.setattr(convert_module, "hare_converter", lambda *_: converter)


def test_cancel_requested_before_start_never_builds_a_converter(
    app_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    built: list[str] = []
    monkeypatch.setattr(convert_module, "models_ready", lambda *_: True)
    monkeypatch.setattr(convert_module, "hare_converter", lambda *_: built.append("hare"))
    cancel = threading.Event()
    cancel.set()

    with pytest.raises(ConversionCancelled):
        convert(Image.new("RGB", (4, 4)), "hare", "en", cancel=cancel)

    assert not built


def test_cancelled_conversion_is_not_reported_as_a_failure(
    app_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cancel = threading.Event()

    def stop_midway(*_: object, **__: object) -> SimpleNamespace:
        cancel.set()  # The pipeline failed its remaining pages after the request.
        return SimpleNamespace(status=SimpleNamespace(value="failure"), errors=[], input=None)

    _ready_without_models(monkeypatch, SimpleNamespace(convert=stop_midway))

    with pytest.raises(ConversionCancelled):
        convert(Image.new("RGB", (4, 4)), "hare", "en", cancel=cancel)


def test_conversion_cancelled_is_not_wrapped(
    app_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def cancelled(*_: object) -> None:
        raise ConversionCancelled

    _ready_without_models(monkeypatch, object())
    monkeypatch.setattr(convert_module, "_convert_document", cancelled)

    with pytest.raises(ConversionCancelled) as exc:
        convert(Image.new("RGB", (4, 4)), "hare", "en")

    assert not isinstance(exc.value, ConversionError)
    assert exc.value.__cause__ is None


def test_failure_without_a_cancel_request_stays_an_error(
    app_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*_: object, **__: object) -> None:
        raise RuntimeError("boom")

    _ready_without_models(monkeypatch, SimpleNamespace(convert=broken))

    with pytest.raises(ConversionError) as exc:
        convert(Image.new("RGB", (4, 4)), "hare", "en", cancel=threading.Event())

    assert exc.value.text_key == "error.generic"


def _extra_model(root: Path, model_id: str = "tiny_ocr", engine: str = "mlx") -> None:
    root.mkdir(parents=True, exist_ok=True)
    description = {"id": model_id, "engine": engine, "size_mb": 5, "name": "Tiny"}
    (root / f"{model_id}.json").write_text(json.dumps(description), encoding="utf-8")
    (root / f"{model_id}.ready").write_text("acme--tiny", encoding="utf-8")


def test_an_extra_model_is_converted_with_the_page_reader_and_its_engine(
    app_home: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Hand the model id and the downloaded engine to the full-page converter."""
    _extra_model(app_dirs().models)
    png_file = tmp_path / "in.png"
    Image.new("RGB", (20, 10), "white").save(png_file)
    seen: list[tuple[str, str]] = []

    def build(root: Path, preset: str, engine: str) -> object:
        seen.append((preset, engine))
        return "converter"

    monkeypatch.setattr(convert_module, "page_vlm_converter", build)
    monkeypatch.setattr(
        convert_module, "_convert_document", lambda *args: DoclingDocument(name="x")
    )
    convert_module.convert(png_file, "tiny_ocr", "cs")
    assert seen == [("tiny_ocr", "mlx")]


def test_an_extra_model_without_its_description_counts_as_missing(app_home: Path) -> None:
    """A ready marker alone is not enough to run a model."""
    root = app_dirs().models
    root.mkdir(parents=True)
    (root / "tiny_ocr.ready").write_text("acme--tiny", encoding="utf-8")
    with pytest.raises(convert_module.ConversionError) as caught:
        convert_module.convert(Path("x.png"), "tiny_ocr", "cs")
    assert caught.value.text_key == "error.models_missing"


def test_the_fast_model_reads_with_the_chosen_options(
    app_home: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Hand the language and the options to the hare's pipeline."""
    root = app_dirs().models
    root.mkdir(parents=True)
    for marker in ("hare", "fast_easyocr"):
        (root / f"{marker}.ready").write_text("", encoding="utf-8")
    easyocr = root / "EasyOcr"
    easyocr.mkdir()
    for name in fast_options._EXPECTED["easyocr"]:
        (easyocr / name).touch()
    png_file = tmp_path / "in.png"
    Image.new("RGB", (20, 10), "white").save(png_file)
    seen: list[tuple[str, FastOptions]] = []

    def build(root: Path, language: str, options: FastOptions) -> object:
        seen.append((language, options))
        return "converter"

    monkeypatch.setattr(convert_module, "hare_converter", build)
    monkeypatch.setattr(
        convert_module, "_convert_document", lambda *args: DoclingDocument(name="x")
    )
    options = FastOptions(reader="easyocr", tables="fast")
    convert_module.convert(png_file, "hare", "cs", fast=options)
    convert_module.convert(png_file, "hare", "de")
    assert seen == [("cs", options), ("de", FastOptions())]


def test_a_missing_option_of_the_fast_model_is_named(
    app_home: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Say which option is gone instead of failing inside Docling without its files."""
    root = app_dirs().models
    root.mkdir(parents=True)
    (root / "hare.ready").write_text("", encoding="utf-8")
    monkeypatch.setattr(convert_module, "hare_converter", lambda *args: pytest.fail("no load"))
    with pytest.raises(convert_module.ConversionError) as caught:
        options = FastOptions(reader="rapidocr_medium", formulas=True)
        convert_module.convert(tmp_path / "in.png", "hare", "cs", fast=options)
    assert caught.value.text_key == "error.option_missing"
    assert caught.value.details == "rapidocr_medium, codeformula"


def test_a_formula_no_reader_read_keeps_the_text_readers_text() -> None:
    """Docling leaves its text empty; every export would drop the formula."""
    document = DoclingDocument(name="x")
    document.add_text(label=DocItemLabel.TEXT, text="Before", orig="Before")
    document.add_text(label=DocItemLabel.FORMULA, text="", orig="a2 + 8 = 12")
    document.add_text(label=DocItemLabel.FORMULA, text="a^{2}", orig="a2")
    document.add_text(label=DocItemLabel.FORMULA, text="", orig=" ")
    document.add_text(label=DocItemLabel.TEXT, text="After", orig="After")

    convert_module.keep_unread_formulas(document)

    shown = [(item.label, item.text) for item, _ in document.iterate_items()]
    assert shown == [
        (DocItemLabel.TEXT, "Before"),
        (DocItemLabel.TEXT, "a2 + 8 = 12"),
        (DocItemLabel.FORMULA, "a^{2}"),
        (DocItemLabel.FORMULA, ""),
        (DocItemLabel.TEXT, "After"),
    ]
