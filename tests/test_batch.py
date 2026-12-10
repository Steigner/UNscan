"""Verify the document assembled from several inputs across all export formats."""

from pathlib import Path
from threading import Event
from zipfile import ZipFile

import pytest
from docling_core.types.doc import DocItemLabel, DoclingDocument, RichTableCell
from openpyxl import load_workbook

from unscan import links
from unscan.batch import _download, convert_sources
from unscan.convert import concatenate, convert_html
from unscan.export_files import export_document, exporters
from unscan.export_other import document_html
from unscan.links import Fetched


def test_conversion_follows_a_refresh_page(monkeypatch: pytest.MonkeyPatch) -> None:
    source = "https://example.test/start"
    destination = "https://example.test/posts/story"
    addresses = []

    def fetch(
        url: str,
        folder: Path,
        cancel: Event | None,
        *,
        allow_private: bool | None = None,
        original_url: str | None = None,
    ) -> Fetched:
        addresses.append(url)
        stub = folder / "stub.html"
        if url == source:
            stub.write_text(
                '<title>Redirecting</title><meta http-equiv="refresh" content="0;url=story">',
                encoding="utf-8",
            )
            return Fetched(stub, "HTML", "https://example.test/posts/stub", "text/html")
        assert not stub.exists()
        assert allow_private is False
        assert original_url == source
        page = folder / "story.html"
        page.write_text(
            "<title>The story</title><main><p>Article text</p></main>", encoding="utf-8"
        )
        return Fetched(page, "HTML", url, "text/html")

    monkeypatch.setattr(links, "fetch", fetch)
    monkeypatch.setattr(links, "is_non_public", lambda url: False)
    document = convert_sources([source], "", "en")

    assert addresses == [source, destination]
    assert document.name == "The story"
    assert "Article text" in document.export_to_markdown()


@pytest.mark.parametrize("private_input", [False, True])
def test_meta_refresh_retains_original_link_permission(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, private_input: bool
) -> None:
    public = "https://8.8.8.8/start"
    private = "http://127.0.0.1/start"
    source = private if private_input else public
    intermediate = "https://8.8.8.8/next"
    destination = "http://127.0.0.1/end"
    addresses = []

    def fetch(
        url: str,
        folder: Path,
        cancel: Event | None,
        *,
        allow_private: bool | None = None,
        original_url: str | None = None,
    ) -> Fetched:
        assert allow_private is (None if url == source else private_input)
        assert original_url == (None if url == source else source)
        addresses.append(url)
        page = folder / f"page-{len(addresses)}.html"
        next_url = {source: intermediate, intermediate: destination}.get(url)
        html = f'<meta http-equiv="refresh" content="0;url={next_url}">' if next_url else ""
        page.write_text(html + "<p>Page text</p>", encoding="utf-8")
        return Fetched(page, "HTML", url, "text/html", allow_private=private_input)

    monkeypatch.setattr(links, "fetch", fetch)
    result = _download(source, tmp_path, None)

    assert addresses == [source, intermediate] + ([destination] if private_input else [])
    assert result.final_url == (destination if private_input else intermediate)
    assert list(tmp_path.iterdir()) == [result.path]


def test_concatenation_keeps_input_order_pages_tables_and_pictures(
    tmp_path: Path, sample_document: DoclingDocument
) -> None:
    assert concatenate([sample_document]) is sample_document
    second = sample_document.model_copy(deep=True)
    second.add_title("Second input")
    combined = concatenate([sample_document, second])
    assert list(combined.pages) == [1, 2]
    assert [text.prov[0].page_no for text in combined.texts if text.prov] == [1, 1, 2, 2]
    assert len(combined.tables) == len(combined.pictures) == 2
    assert all(picture.image.pil_image.size == (40, 30) for picture in combined.pictures)
    html = document_html(combined)
    assert html.count("<table") == html.count("data:image/") == 2
    for fmt in exporters():
        path = export_document(combined, tmp_path, "combined", fmt)
        assert path.stat().st_size > 0
        if fmt == "docx":
            with ZipFile(path) as output:
                body = output.read("word/document.xml")
                assert body.count(b"<w:tbl>") == body.count(b"<w:drawing>") == 2
                assert body.index("Příliš".encode()) < body.index(b"Second input")
        if fmt in {"txt", "md"}:
            body = path.read_text(encoding="utf-8")
            assert body.index("Příliš") < body.index("Second input")


def test_concatenation_remaps_formatted_cells_once(
    tmp_path: Path, sample_document: DoclingDocument
) -> None:
    first = DoclingDocument(name="First")
    first.add_text(DocItemLabel.PARAGRAPH, "First input", parent=first.add_group())
    path = tmp_path / "rich.html"
    path.write_text(
        "<main><ul><li>Group before table</li></ul>"
        "<table><tr><td><strong>Alpha</strong></td><td><em>Beta</em></td></tr></table></main>",
        encoding="utf-8",
    )
    rich = convert_html(Fetched(path, "HTML", "https://example.test/rich", "text/html"), None, None)
    original_refs = [cell.ref.cref for cell in rich.tables[0].data.table_cells]

    combined = concatenate([first, rich, sample_document])
    assert [cell.ref.cref for cell in rich.tables[0].data.table_cells] == original_refs
    cells = combined.tables[0].data.table_cells
    assert all(isinstance(cell, RichTableCell) for cell in cells)
    alpha, beta = [cell.ref.resolve(combined).children[0].resolve(combined) for cell in cells]
    assert alpha.text == "Alpha" and alpha.formatting.bold
    assert beta.text == "Beta" and beta.formatting.italic
    assert combined.tables[1].data.table_cells[0].text == "Rok"
    assert combined.pictures[0].image.pil_image.size == (40, 30)

    preview = document_html(combined)
    assert preview.index("Alpha") < preview.index("Beta")
    assert "<table" in preview and "data:image/" in preview
    for fmt in exporters():
        output = export_document(combined, tmp_path, "rich-and-plain", fmt)
        if fmt == "xlsx":
            with output.open("rb") as stream:
                sheet = load_workbook(stream).worksheets[0]
                assert (sheet["A1"].value, sheet["B1"].value) == ("**Alpha**", "*Beta*")
        else:
            if fmt in {"docx", "odt", "ods"}:
                with ZipFile(output) as package:
                    name = "word/document.xml" if fmt == "docx" else "content.xml"
                    body = package.read(name).decode()
            else:
                body = output.read_text(encoding="utf-8")
            assert body.index("Alpha") < body.index("Beta")
