"""Exercise both OCR speeds with persistent checkpoints and repository samples."""

from contextlib import closing
from ctypes import c_ushort
from pathlib import Path
from socket import socket
from threading import Event, Timer
from time import monotonic, sleep

import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c
import pytest
from docling_core.types.doc import DocItemLabel
from PIL import Image

from unscan.convert import ConversionCancelled, Progress, convert
from unscan.models import models_ready, run_download, start_download
from unscan.settings import app_dirs

# Docling 2.151.1 reads its deprecated aliases internally when hashing options
# and initializing RapidOCR, even when callers use current options. Transformers
# calls np.array(PIL image) with copy=False in the GLM-OCR processor.
pytestmark = [
    pytest.mark.slow,
    pytest.mark.filterwarnings("ignore:`force_full_page_ocr` is deprecated:DeprecationWarning"),
    pytest.mark.filterwarnings(
        r"ignore:^deprecated$:DeprecationWarning:docling.models.stages.ocr.rapid_ocr_model"
    ),
    pytest.mark.filterwarnings(
        r"ignore:__array__ implementation doesn't accept a copy keyword:DeprecationWarning"
        r":transformers.models.glm46v.processing_glm46v"
    ),
]

SCREENSHOT = "Screenshot_22-11-2026_1843.jpeg"
INVOICE = "a8dc21259e1bf6294c90c2a0dab73bce9feabafa-954x772.png"


def test_download_hare(models_home: Path) -> None:
    root = app_dirs().models
    updates: list[float | None] = []

    run_download("hare", root, updates.append)

    assert (models_home / "models" / "hare.ready").is_file()
    assert updates[-1] == 1.0


def test_hare_czech_screenshot(models_home: Path, data_dir: Path) -> None:
    updates: list[Progress] = []
    document = convert(data_dir / SCREENSHOT, "hare", "cs", updates.append)
    markdown = document.export_to_markdown()

    assert "Co charakterizuje živou soustavu" in markdown
    assert "dědičnost" in markdown
    assert any(item.label == DocItemLabel.LIST_ITEM for item in document.texts)
    assert updates[0] == Progress("loading_models")
    assert updates[-1] == Progress("converting", page=1, total_pages=1)


def test_hare_czech_table(models_home: Path, data_dir: Path) -> None:
    source = next(data_dir.glob("Tab.-1.5-*.png"))
    document = convert(source, "hare", "cs")

    assert document.tables
    assert any("2011" in cell.text for table in document.tables for cell in table.data.table_cells)


def _add_pdf_text(
    pdf: pdfium.PdfDocument, page: pdfium.PdfPage, text: str, hidden: bool = False
) -> None:
    raw_text = pdfium_c.FPDFPageObj_NewTextObj(pdf.raw, b"Helvetica", 24)
    obj = pdfium.PdfObject(raw_text, pdf=pdf)
    encoded = (text + "\0").encode("utf-16-le")
    wide_text = (c_ushort * (len(encoded) // 2)).from_buffer_copy(encoded)
    assert pdfium_c.FPDFText_SetText(raw_text, wide_text)
    if hidden:
        assert pdfium_c.FPDFTextObj_SetTextRenderMode(
            raw_text, pdfium_c.FPDF_TEXTRENDERMODE_INVISIBLE
        )
    obj.set_matrix(pdfium.PdfMatrix().translate(15, 40))
    page.insert_obj(obj)


def test_hare_mixed_pdf_replaces_only_scanned_text(
    models_home: Path, data_dir: Path, tmp_path: Path
) -> None:
    source = data_dir / SCREENSHOT
    path = tmp_path / "mixed.pdf"
    with Image.open(source) as image:
        width, height = image.size
    with pdfium.PdfDocument.new() as pdf:
        with closing(pdf.new_page(width, height)) as scanned:
            embedded = pdfium.PdfImage.new(pdf)
            embedded.load_jpeg(source, inline=True)
            embedded.set_matrix(pdfium.PdfMatrix().scale(width, height))
            scanned.insert_obj(embedded)
            _add_pdf_text(pdf, scanned, "WRONGHIDDEN", hidden=True)
            scanned.gen_content()
        with closing(pdf.new_page(width, height)) as digital:
            _add_pdf_text(pdf, digital, "Digital QqXx 012345")
            digital.gen_content()
        pdf.save(path)

    document = convert(path, "hare", "cs")
    markdown = document.export_to_markdown()
    assert len(document.pages) == 2
    assert "Co charakterizuje živou soustavu" in markdown
    assert "WRONGHIDDEN" not in markdown
    assert "Digital QqXx 012345" in markdown


@pytest.mark.parametrize("language", ["en"])
def test_hare_is_offline(
    models_home: Path, data_dir: Path, monkeypatch: pytest.MonkeyPatch, language: str
) -> None:
    def reject_connection(*args: object, **kwargs: object) -> None:
        raise AssertionError("Conversion attempted to connect to the network")

    monkeypatch.setattr(socket, "connect", reject_connection)
    document = convert(data_dir / "ouxqq.gif", "hare", language)

    assert "INVOICE" in document.export_to_text()


def test_hare_gif_invoice(models_home: Path, data_dir: Path) -> None:
    document = convert(data_dir / "ouxqq.gif", "hare", "en")

    assert "INVOICE" in document.export_to_text()


def test_download_job_reports_done(models_home: Path) -> None:
    assert models_ready("hare")
    job = start_download("hare")
    try:
        deadline = monotonic() + 30
        while monotonic() < deadline:
            status = job.poll()
            assert status.error is None
            if status.done:
                assert status.progress == 1.0
                return
            sleep(0.05)
        pytest.fail("The download job did not report completion.")
    finally:
        job.cancel()


def test_cli_convert_to_docx(models_home: Path, data_dir: Path, tmp_path: Path) -> None:
    from unscan.__main__ import main

    output = tmp_path / "out.docx"
    assert main(["--convert", str(data_dir / SCREENSHOT), str(output)]) == 0
    assert output.is_file()


def test_download_turtle(models_home: Path) -> None:
    job = start_download("turtle")
    try:
        deadline = monotonic() + 1800
        while monotonic() < deadline:
            status = job.poll()
            assert status.error is None, status.error
            if status.done:
                assert status.progress == 1.0
                assert (models_home / "models" / "turtle.ready").is_file()
                return
            sleep(0.25)
        pytest.fail("The turtle download did not finish within 30 minutes.")
    finally:
        job.cancel()


def test_turtle_is_offline(
    models_home: Path, data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    attempts = []

    def reject_connection(*args: object, **kwargs: object) -> None:
        attempts.append(args)
        raise AssertionError("Conversion attempted to connect to the network")

    monkeypatch.setattr(socket, "connect", reject_connection)
    monkeypatch.setattr(socket, "connect_ex", reject_connection)
    updates: list[Progress] = []
    with Image.open(data_dir / INVOICE) as invoice:
        title_crop = invoice.crop((730, 50, 900, 120))
    document = convert(title_crop, "turtle", "en", updates.append)

    assert "INVOICE" in document.export_to_text()
    assert updates[0] == Progress("loading_models")
    assert updates[-1] == Progress("converting", page=1, total_pages=1)
    assert not attempts


def test_turtle_czech_screenshot(models_home: Path, data_dir: Path) -> None:
    document = convert(data_dir / SCREENSHOT, "turtle", "cs")
    assert "Co charakterizuje živou soustavu" in document.export_to_markdown()


def test_turtle_scanned_invoice(models_home: Path, data_dir: Path) -> None:
    document = convert(data_dir / INVOICE, "turtle", "en")
    text = document.export_to_text()
    assert "ACME" in text
    assert "INVOICE" in text
    assert any(
        table.data.num_cols == 2 and any("74451405" in cell.text for cell in table.data.table_cells)
        for table in document.tables
    )


def _scanned_pdf(path: Path, source: Path, pages: int) -> None:
    with Image.open(source) as image:
        width, height = image.size
    with pdfium.PdfDocument.new() as pdf:
        for _ in range(pages):
            with closing(pdf.new_page(width, height)) as page:
                embedded = pdfium.PdfImage.new(pdf)
                embedded.load_jpeg(source, inline=True)
                embedded.set_matrix(pdfium.PdfMatrix().scale(width, height))
                page.insert_obj(embedded)
                page.gen_content()
        pdf.save(path)


def test_hare_cancel_stops_the_remaining_pages(
    models_home: Path, data_dir: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    path = tmp_path / "twelve.pdf"
    _scanned_pdf(path, data_dir / SCREENSHOT, 12)
    cancel = Event()
    requested: list[float] = []

    def on_progress(progress: Progress) -> None:
        if progress.page is not None and not requested:
            requested.append(monotonic())
            cancel.set()

    with pytest.raises(ConversionCancelled):
        convert(path, "hare", "cs", on_progress, cancel=cancel)

    # Without the request, the 11 pages after the first need about 20 s on this machine.
    assert monotonic() - requested[0] < 6
    assert "_Cancelled" in caplog.text
    # The next conversion is not affected by the earlier request.
    assert "INVOICE" in convert(data_dir / "ouxqq.gif", "hare", "en").export_to_text()


def test_turtle_cancel_stops_within_a_region(models_home: Path, data_dir: Path) -> None:
    cancel = Event()
    timer = Timer(20, cancel.set)
    timer.start()
    started = monotonic()
    try:
        with pytest.raises(ConversionCancelled):
            convert(data_dir / INVOICE, "turtle", "en", cancel=cancel)
    finally:
        timer.cancel()
    # The uncancelled conversion of this scan takes minutes on a CPU.
    assert monotonic() - started < 20 + 90
