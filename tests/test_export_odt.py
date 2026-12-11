"""Exercise OpenDocument text export without OCR models."""

import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
from docling_core.types.doc import DocItemLabel, DoclingDocument, TableCell, TableData
from docling_core.types.doc.document import Formatting

from unscan.export_odt import export_odt
from unscan.odf import NAMESPACES

_CZECH_SENTENCE = "Příliš žluťoučký kůň úpěl ďábelské ódy."


def _q(name: str) -> str:
    prefix, local = name.split(":")
    return "{" + NAMESPACES[prefix] + "}" + local


def _content(path: Path) -> ET.Element:
    with zipfile.ZipFile(path) as package:
        return ET.fromstring(package.read("content.xml"))


def _body(path: Path) -> ET.Element:
    body = _content(path).find(_q("office:body"))
    assert body is not None
    text = body.find(_q("office:text"))
    assert text is not None
    return text


def _text(element: ET.Element) -> str:
    """All text of an element as a reader sees it: spaces and line breaks included."""
    parts = []
    for part in element.iter():
        parts.append(part.text or "")
        if part.tag == _q("text:line-break"):
            parts.append("\n")
        if part.tag == _q("text:s"):
            parts.append(" " * int(part.get(_q("text:c"), "1")))
        if part is not element:
            parts.append(part.tail or "")
    return "".join(parts)


def _export(document: DoclingDocument, tmp_path: Path) -> ET.Element:
    destination = tmp_path / "out.odt"
    export_odt(document, destination)
    return _body(destination)


def _cell(text: str, row: int, col: int, *, row_span: int = 1, col_span: int = 1) -> TableCell:
    return TableCell(
        text=text,
        row_span=row_span,
        col_span=col_span,
        start_row_offset_idx=row,
        end_row_offset_idx=row + row_span,
        start_col_offset_idx=col,
        end_col_offset_idx=col + col_span,
    )


def test_export_odt_writes_the_package(sample_document: DoclingDocument, tmp_path: Path) -> None:
    """Type first and stored, the picture inside, and a page like the Word template's."""
    destination = tmp_path / "sample.odt"
    export_odt(sample_document, destination)

    with zipfile.ZipFile(destination) as package:
        assert package.infolist()[0].filename == "mimetype"
        assert package.read("mimetype") == b"application/vnd.oasis.opendocument.text"
        assert [name for name in package.namelist() if name.startswith("Pictures/")] == [
            "Pictures/image1.png"
        ]
        assert package.read("Pictures/image1.png").startswith(b"\x89PNG")
        styles = package.read("styles.xml").decode("utf-8")
    assert 'fo:page-width="21.59cm"' in styles


def test_export_odt_headings_paragraphs_code_and_captions(
    sample_document: DoclingDocument, tmp_path: Path
) -> None:
    """Real headings (levels above 3 stay at 3), the title, code and the caption keep styles."""
    body = _export(sample_document, tmp_path)
    style = _q("text:style-name")

    headings = [
        (h.get(_q("text:outline-level")), h.get(style), _text(h)) for h in body.iter(_q("text:h"))
    ]
    assert headings == [
        ("1", "Heading_20_1", "Úvod"),
        ("2", "Heading_20_2", "Detaily"),
        ("3", "Heading_20_3", "Hluboký nadpis"),
    ]
    paragraphs = {_text(p): p.get(style) for p in body.iter(_q("text:p"))}
    assert paragraphs["Příliš žluťoučký kůň"] == "Title"
    assert paragraphs[_CZECH_SENTENCE] == "Standard"
    assert paragraphs["Obrázek 1: Graf"] == "Caption"
    assert paragraphs["print('ahoj')"] == "Preformatted_20_Text"
    # Page headers and footers are items too; the Word export keeps them as well.
    assert "Firma s.r.o." in paragraphs
    assert "Strana 1" in paragraphs


def test_export_odt_lists_nest_and_number(sample_document: DoclingDocument, tmp_path: Path) -> None:
    """Bullets nest inside the item they belong to; a numbered list uses the numbering style."""
    body = _export(sample_document, tmp_path)
    style = _q("text:style-name")
    lists = [child for child in body if child.tag == _q("text:list")]

    bullets, numbers = lists
    assert bullets.get(style) == "Bullet_20_List"
    assert numbers.get(style) == "Numbering_20_List"
    items = list(bullets)
    assert [_text(item.find(_q("text:p"))) for item in items] == ["první", "druhý"]
    nested = items[1].find(_q("text:list"))
    assert nested is not None
    assert _text(nested) == "vnořený"
    assert [_text(item) for item in numbers] == ["jedna", "dvě"]
    # The numbers come from the list style, not from typed text.
    assert numbers[0].get(_q("text:start-value")) is None


def test_export_odt_numbering_follows_the_markers(tmp_path: Path) -> None:
    """A list that starts at 5 or skips a number says so; letters stay as typed text."""
    document = DoclingDocument(name="Lists")
    skipping = document.add_list_group()
    for text, marker in (("pět", "5."), ("šest", "6."), ("devět", "9.")):
        document.add_list_item(text, enumerated=True, marker=marker, parent=skipping)
    lettered = document.add_list_group()
    document.add_list_item("první", enumerated=True, marker="a)", parent=lettered)
    document.add_list_item("druhá", enumerated=True, marker="b)", parent=lettered)
    body = _export(document, tmp_path)

    numbered = body.find(_q("text:list"))
    assert numbered is not None
    starts = [item.get(_q("text:start-value")) for item in numbered]
    assert starts == ["5", None, "9"]
    paragraphs = [p for p in body if p.tag == _q("text:p")]
    assert [_text(p) for p in paragraphs] == ["a) první", "b) druhá"]
    assert body.findall(_q("text:list")) == [numbered]


def test_export_odt_table_has_header_row_and_no_text_boxes(
    sample_document: DoclingDocument, tmp_path: Path
) -> None:
    """A table is a table with a repeating header row, never a frame of text boxes."""
    body = _export(sample_document, tmp_path)
    (table,) = body.iter(_q("table:table"))
    header = table.find(_q("table:table-header-rows"))
    assert header is not None
    assert [_text(c) for c in header.iter(_q("table:table-cell"))] == ["Rok", "Počet", "Podíl"]
    rows = table.findall(_q("table:table-row"))
    assert [[_text(c) for c in row] for row in rows] == [
        ["2011", "1 234,56", "12,5"],
        ["2020", "7 890", "0,5"],
    ]
    assert not list(body.iter(_q("draw:text-box")))


def test_export_odt_merged_cells(tmp_path: Path) -> None:
    """Spans are written once; the slots they cover are marked as covered."""
    document = DoclingDocument(name="Merged")
    document.add_table(
        TableData(
            num_rows=3,
            num_cols=2,
            table_cells=[
                _cell("Nadpis", 0, 0, col_span=2),
                _cell("Kategorie", 1, 0, row_span=2),
                _cell("12,5", 1, 1),
                _cell("-7", 2, 1),
            ],
        )
    )
    body = _export(document, tmp_path)
    (table,) = body.iter(_q("table:table"))
    rows = [*table.find(_q("table:table-header-rows")), *table.findall(_q("table:table-row"))]
    assert [[c.tag.split("}")[1] for c in row] for row in rows] == [
        ["table-cell", "covered-table-cell"],
        ["table-cell", "table-cell"],
        ["covered-table-cell", "table-cell"],
    ]
    assert rows[0][0].get(_q("table:number-columns-spanned")) == "2"
    assert rows[0][0].get(_q("table:number-rows-spanned")) is None
    assert rows[1][0].get(_q("table:number-rows-spanned")) == "2"
    assert _text(rows[1][0]) == "Kategorie"


def test_export_odt_overlapping_cells_do_not_break_the_table(tmp_path: Path) -> None:
    """A cell that overlaps another is not lost: its text follows the table."""
    document = DoclingDocument(name="Overlap")
    document.add_table(
        TableData(
            num_rows=1,
            num_cols=2,
            table_cells=[_cell("Hlavička", 0, 0, col_span=2), _cell("Navíc", 0, 1)],
        )
    )
    body = _export(document, tmp_path)
    assert [_text(p) for p in body if p.tag == _q("text:p")] == ["Navíc"]
    (table,) = body.iter(_q("table:table"))
    assert _text(table) == "Hlavička"


def test_export_odt_keeps_spaces_line_breaks_and_formatting(tmp_path: Path) -> None:
    """Text arrives as typed, with bold and italic as character styles."""
    document = DoclingDocument(name="Text")
    document.add_text(DocItemLabel.PARAGRAPH, "dvě  mezery\na řádek")
    document.add_text(DocItemLabel.PARAGRAPH, "tučně", formatting=Formatting(bold=True))
    document.add_text(
        DocItemLabel.PARAGRAPH, "obojí", formatting=Formatting(bold=True, italic=True)
    )
    document.add_text(DocItemLabel.PARAGRAPH, "kurzíva", formatting=Formatting(italic=True))
    body = _export(document, tmp_path)

    first, bold, both, italic = list(body)
    assert _text(first) == "dvě  mezery\na řádek"
    spans = [p.find(_q("text:span")).get(_q("text:style-name")) for p in (bold, both, italic)]
    assert spans == ["Bold", "BoldItalic", "Italic"]


def test_export_odt_replaces_characters_xml_cannot_store(tmp_path: Path) -> None:
    """A stray control character from the OCR engine must not corrupt the file."""
    document = DoclingDocument(name="Controls")
    document.add_text(DocItemLabel.PARAGRAPH, "a\x00b\x0bc")
    document.add_heading("Nadpis\x1f", level=1)
    body = _export(document, tmp_path)
    assert [_text(e) for e in body] == ["a b c", "Nadpis "]


def test_export_odt_empty_document_is_still_a_document(tmp_path: Path) -> None:
    """Nothing to write is not an error for a text document."""
    body = _export(DoclingDocument(name="Empty"), tmp_path)
    assert len(body) == 0


def test_export_odt_formulas_are_formula_objects(tmp_path: Path) -> None:
    """A formula becomes an embedded MathML object; LaTeX that cannot be read stays text."""
    document = DoclingDocument(name="Formulas")
    document.add_formula(r"\frac{a}{b}")
    group = document.add_inline_group()
    document.add_text(DocItemLabel.TEXT, "Platí ", parent=group)
    document.add_formula("x^2", parent=group)
    document.add_text(DocItemLabel.TEXT, " vždy.", parent=group)
    document.add_formula(r"\frac{1}{")
    destination = tmp_path / "formulas.odt"
    export_odt(document, destination)

    display, sentence, broken = _body(destination)
    assert display.get(_q("text:style-name")) == "Formula"
    (frame,) = display
    assert frame.get(_q("text:anchor-type")) == "as-char"
    assert float(frame.get(_q("svg:width")).removesuffix("cm")) > 0
    assert frame.find(_q("draw:object")).get(_q("xlink:href")) == "./Object 1"
    assert frame.find(_q("svg:desc")).text == r"\frac{a}{b}"
    assert sentence.get(_q("text:style-name")) == "Standard"
    assert sentence.text == "Platí "
    inline = sentence[0]
    assert inline.find(_q("draw:object")).get(_q("xlink:href")) == "./Object 2"
    assert sentence[-1].tail == "vždy."  # after the space, which follows the object
    assert broken.get(_q("text:style-name")) == "Standard"
    assert _text(broken) == r"\frac{1}{"

    with zipfile.ZipFile(destination) as package:
        manifest = ET.fromstring(package.read("META-INF/manifest.xml"))
        math = ET.fromstring(package.read("Object 1/content.xml"))
        assert "Object 3/content.xml" not in package.namelist()
    types = {
        entry.get(_q("manifest:full-path")): entry.get(_q("manifest:media-type"))
        for entry in manifest
    }
    assert types["Object 1/"] == "application/vnd.oasis.opendocument.formula"
    assert types["Object 2/content.xml"] == "text/xml"
    mathml = "{http://www.w3.org/1998/Math/MathML}"
    assert math.tag == f"{mathml}math"
    assert math.find(f".//{mathml}mfrac") is not None
    annotation = math.find(f".//{mathml}annotation")
    assert (annotation.get("encoding"), annotation.text) == ("application/x-tex", r"\frac{a}{b}")


@pytest.mark.parametrize(
    "name",
    ["content.xml", "styles.xml", "meta.xml", "META-INF/manifest.xml", "Object 1/content.xml"],
)
def test_export_odt_parts_are_well_formed(
    sample_document: DoclingDocument, tmp_path: Path, name: str
) -> None:
    """Every part of the package parses."""
    destination = tmp_path / "parts.odt"
    export_odt(sample_document, destination)
    with zipfile.ZipFile(destination) as package:
        ET.fromstring(package.read(name))


def test_a_list_item_made_of_pieces_keeps_its_marker(tmp_path: Path) -> None:
    """Docling leaves such an item empty and puts its words and formulas in a group below it."""
    document = DoclingDocument(name="Pieces")
    items = document.add_list_group()
    item = document.add_list_item("", parent=items)
    group = document.add_inline_group(parent=item)
    document.add_text(DocItemLabel.TEXT, "viz ", parent=group)
    document.add_text(DocItemLabel.TEXT, "odkaz", parent=group)
    document.add_list_item("Druhý", parent=items)

    body = _export(document, tmp_path)

    entries = body.findall(f".//{_q('text:list-item')}")
    assert [[_text(part) for part in entry] for entry in entries] == [["viz odkaz"], ["Druhý"]]
