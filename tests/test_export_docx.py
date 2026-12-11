"""Verify Word exports by reopening them with python-docx."""

from pathlib import Path
from zipfile import ZipFile

import pytest
from docling_core.types.doc import (
    ContentLayer,
    DocItemLabel,
    DoclingDocument,
    Formatting,
    ImageRef,
    RichTableCell,
    TableCell,
    TableData,
)
from docx import Document
from docx.document import Document as WordDocument
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from docx.text.paragraph import Paragraph
from PIL import Image

from unscan.equations import OMML as _M
from unscan.export_docx import TEMPLATE_PATH, export_docx


@pytest.fixture
def word_sample(sample_document: DoclingDocument, tmp_path: Path) -> WordDocument:
    """Export and reopen the shared Czech sample."""
    path = tmp_path / "sample.docx"
    export_docx(sample_document, path)
    return Document(path)


def test_template_has_required_styles() -> None:
    """Check the template's paragraph styles and formatting."""
    styles = Document(TEMPLATE_PATH).styles
    required = {
        "Normal",
        "Title",
        "Heading 1",
        "Heading 2",
        "Heading 3",
        "List Bullet",
        "List Number",
        "List Bullet 2",
        "List Number 2",
        "Caption",
        "Code",
    }
    assert required <= {style.name for style in styles}
    normal = styles["Normal"]
    assert normal.font.name == "Calibri"
    assert normal.font.size == Pt(11)
    assert normal.paragraph_format.line_spacing == 1.15
    assert normal.paragraph_format.space_after == Pt(6)
    assert styles["Title"].font.size == Pt(26)
    for level in range(1, 4):
        heading = styles[f"Heading {level}"]
        assert heading.font.bold is True
        assert heading.font.color.rgb == RGBColor.from_string("1F3B5B")
    assert styles["Caption"].font.italic is True
    assert styles["Caption"].font.size == Pt(9)
    assert styles["Code"].font.name == "Consolas"
    assert styles["Code"].font.size == Pt(10)
    assert styles["Code"].element.xpath("./w:pPr/w:shd")


def test_title_and_headings_use_word_styles(word_sample: WordDocument) -> None:
    """Use native Word title and heading styles in reading order."""
    assert [(p.text, p.style.name) for p in word_sample.paragraphs[:4]] == [
        ("Příliš žluťoučký kůň", "Title"),
        ("Úvod", "Heading 1"),
        ("Příliš žluťoučký kůň úpěl ďábelské ódy.", "Normal"),
        ("Detaily", "Heading 2"),
    ]


def test_deep_heading_uses_heading_3(word_sample: WordDocument) -> None:
    """Cap the Word heading depth at three."""
    heading = next(p for p in word_sample.paragraphs if p.text == "Hluboký nadpis")
    assert heading.style.name == "Heading 3"


def test_lists_use_list_styles(word_sample: WordDocument) -> None:
    """Map bullet, nested bullet, and numbered entries to native styles."""
    styles = {p.text: p.style.name for p in word_sample.paragraphs}
    assert styles["první"] == "List Bullet"
    assert styles["vnořený"] == "List Bullet 2"
    assert styles["jedna"] == "List Number"


def test_numbered_groups_have_independent_sequences(tmp_path: Path) -> None:
    """Separate ordered groups restart numbering and use nested styles."""
    document = DoclingDocument(name="Ordered lists")
    group = document.add_list_group()
    first = document.add_list_item("One", enumerated=True, parent=group)
    nested_group = document.add_list_group(parent=first)
    document.add_list_item("Nested", enumerated=True, parent=nested_group)
    document.add_list_item("Two", enumerated=True, parent=group)
    other_group = document.add_list_group()
    document.add_list_item("Another one", enumerated=True, parent=other_group)
    path = tmp_path / "lists.docx"
    export_docx(document, path)
    first, nested, second, other = Document(path).paragraphs
    assert nested.style.name == "List Number 2"
    assert first._p.pPr.numPr.numId.val == second._p.pPr.numPr.numId.val
    assert first._p.pPr.numPr.numId.val != other._p.pPr.numPr.numId.val


@pytest.mark.parametrize(
    ("first_marker", "second_marker", "word_pattern"),
    [("7.", "8.", "%1."), ("7)", "8)", "%1)"), ("(7)", "(8)", "(%1)"), ("[7]", "[8]", "[%1]")],
)
def test_numbered_list_preserves_decimal_markers(
    tmp_path: Path, first_marker: str, second_marker: str, word_pattern: str
) -> None:
    """Verify the native numbering definition displays the original two markers."""
    document = DoclingDocument(name="Continued list")
    group = document.add_list_group()
    document.add_list_item("Seven", enumerated=True, marker=first_marker, parent=group)
    document.add_list_item("Eight", enumerated=True, marker=second_marker, parent=group)
    path = tmp_path / "continued.docx"
    export_docx(document, path)
    result = Document(path)
    first, second = result.paragraphs
    assert [p.text for p in result.paragraphs] == ["Seven", "Eight"]
    sequence_id = first._p.pPr.numPr.numId.val
    assert sequence_id > 0
    assert sequence_id == second._p.pPr.numPr.numId.val
    numbering = result.part.numbering_part.element
    sequence = numbering.num_having_numId(sequence_id)
    (override,) = sequence.lvlOverride_lst
    start = override.startOverride.val
    assert start == 7
    level = override.find(qn("w:lvl"))
    if level is None:
        abstract_id = sequence.abstractNumId.val
        (level,) = numbering.xpath(f"./w:abstractNum[@w:abstractNumId='{abstract_id}']/w:lvl")
    else:
        assert level.find(qn("w:start")).get(qn("w:val")) == str(start)
    pattern = level.find(qn("w:lvlText")).get(qn("w:val"))
    assert pattern == word_pattern
    assert [pattern.replace("%1", str(n)) for n in (start, start + 1)] == [
        first_marker,
        second_marker,
    ]


def test_numbered_list_keeps_literal_markers(tmp_path: Path) -> None:
    """Suppress inherited numbering for alphabetic, Roman, and custom markers."""
    document = DoclingDocument(name="Literal markers")
    group = document.add_list_group()
    markers = ["a)", "i.", "01.", "1.2", "custom"]
    for marker in markers:
        document.add_list_item("Item", enumerated=True, marker=marker, parent=group)
    path = tmp_path / "literal.docx"
    export_docx(document, path)
    result = Document(path)
    assert [p.text for p in result.paragraphs] == [f"{marker} Item" for marker in markers]
    assert all(p.style.name == "List Number" for p in result.paragraphs)
    assert all(p._p.pPr.numPr.numId.val == 0 for p in result.paragraphs)


def test_table_is_word_table(word_sample: WordDocument) -> None:
    """Keep dimensions, Czech numbers, and a bold header in a real Word table."""
    (table,) = word_sample.tables
    assert (len(table.rows), len(table.columns)) == (3, 3)
    assert table.cell(1, 1).text == "1 234,56"
    for cell in table.rows[0].cells:
        assert cell.paragraphs[0].runs[0].bold is True
    assert table.rows[0]._tr.xpath("./w:trPr/w:tblHeader")


def test_merged_cells_stay_merged(tmp_path: Path) -> None:
    """Keep one spanning cell rather than placing its text in each grid slot."""
    document = DoclingDocument(name="Spans")
    merged_cell = TableCell(
        text="Spanning cell",
        row_span=2,
        col_span=2,
        start_row_offset_idx=0,
        end_row_offset_idx=2,
        start_col_offset_idx=0,
        end_col_offset_idx=2,
    )
    document.add_table(TableData(num_rows=2, num_cols=2, table_cells=[merged_cell]))
    path = tmp_path / "spans.docx"
    export_docx(document, path)
    (table,) = Document(path).tables
    assert table.cell(0, 0).grid_span == 2
    assert table.cell(0, 0)._tc is table.cell(1, 1)._tc
    assert table.cell(0, 0).text == "Spanning cell"


def test_out_of_grid_cells_follow_table_in_reading_order(tmp_path: Path) -> None:
    """Keep every populated cell even when its offsets cannot fit the declared grid."""
    document = DoclingDocument(name="Grid mismatch")
    cells = [
        TableCell(
            text=text,
            start_row_offset_idx=row,
            end_row_offset_idx=row + 1,
            start_col_offset_idx=column,
            end_col_offset_idx=column + 1,
        )
        for text, row, column in [
            ("Last", 1, 0),
            ("Inside", 0, 0),
            ("Overlap", 0, 0),
            ("Outside", 0, 1),
        ]
    ]
    document.add_table(TableData(num_rows=1, num_cols=1, table_cells=cells))
    document.add_text(DocItemLabel.TEXT, "After")
    path = tmp_path / "grid.docx"
    export_docx(document, path)
    result = Document(path)
    table, *paragraphs = list(result.iter_inner_content())
    assert table.cell(0, 0).text == "Inside"
    assert [(p.text, p.style.name) for p in paragraphs] == [
        ("Overlap", "Normal"),
        ("Outside", "Normal"),
        ("Last", "Normal"),
        ("After", "Normal"),
    ]


def test_rich_table_cell_keeps_text_and_picture(tmp_path: Path) -> None:
    """Keep a PDF reading-order fallback cell's child items inside the Word table."""
    document = DoclingDocument(name="Rich cell")
    table = document.add_table(TableData())
    group = document.add_group(parent=table)
    document.add_text(DocItemLabel.TEXT, "Text v buňce", parent=group)
    document.add_picture(
        image=ImageRef.from_pil(Image.new("RGB", (1200, 40)), dpi=72), parent=group
    )
    document.add_table_cell(
        table,
        RichTableCell(
            ref=group.get_ref(),
            text="",
            start_row_offset_idx=0,
            end_row_offset_idx=1,
            start_col_offset_idx=0,
            end_col_offset_idx=1,
        ),
    )
    path = tmp_path / "rich.docx"
    export_docx(document, path)
    result = Document(path)
    (table,) = result.tables
    cell = table.cell(0, 0)
    assert "Text v buňce" in cell.text
    (extent,) = cell._tc.xpath(".//wp:inline/wp:extent")
    assert 0 < extent.cx < cell.width
    assert not result.paragraphs


def test_picture_is_inline_and_fits_page(sample_document: DoclingDocument, tmp_path: Path) -> None:
    """Scale a picture wider than the usable page width without changing its aspect ratio."""
    wide_image = Image.new("RGB", (2400, 1200))
    sample_document.pictures[0].image = ImageRef.from_pil(wide_image, dpi=72)
    path = tmp_path / "picture.docx"
    export_docx(sample_document, path)
    result = Document(path)
    (picture,) = result.inline_shapes
    section = result.sections[0]
    usable_width = section.page_width - section.left_margin - section.right_margin
    assert 0 < picture.width <= usable_width
    assert picture.width / picture.height == pytest.approx(2)


def test_caption_uses_caption_style(word_sample: WordDocument) -> None:
    """Keep the nested figure caption exactly once with its Word style."""
    (caption,) = [p for p in word_sample.paragraphs if p.text == "Obrázek 1: Graf"]
    assert caption.style.name == "Caption"


def test_missing_picture_keeps_caption(tmp_path: Path) -> None:
    """Write only the caption when the figure has no image data."""
    document = DoclingDocument(name="Caption only")
    picture = document.add_picture()
    caption = document.add_text(DocItemLabel.CAPTION, "Popisek", parent=picture)
    picture.captions.append(caption.get_ref())
    path = tmp_path / "caption.docx"
    export_docx(document, path)
    result = Document(path)
    assert len(result.inline_shapes) == 0
    assert [(p.text, p.style.name) for p in result.paragraphs] == [("Popisek", "Caption")]


@pytest.mark.parametrize("kind", ["picture", "table"])
def test_floating_item_children_appear_once_in_reading_order(kind: str, tmp_path: Path) -> None:
    """Read back captions, notes, and other text in their original child order."""
    document = DoclingDocument(name="Attached notes")
    if kind == "picture":
        parent = document.add_picture(image=ImageRef.from_pil(Image.new("RGB", (40, 30)), dpi=72))
    else:
        parent = document.add_table(TableData(num_rows=1, num_cols=1))
    caption = document.add_text(DocItemLabel.CAPTION, "Caption text", parent=parent)
    parent.captions.append(caption.get_ref())
    for text in ("First footnote", "Second footnote"):
        note = document.add_text(DocItemLabel.FOOTNOTE, text, parent=parent)
        parent.footnotes.append(note.get_ref())
    group = document.add_group(parent=parent)
    document.add_heading("Other child", level=2, parent=group)
    document.add_text(DocItemLabel.TEXT, "After")
    path = tmp_path / f"{kind}-notes.docx"
    export_docx(document, path)
    result = Document(path)
    floating, *paragraphs = list(result.iter_inner_content())
    if kind == "picture":
        assert floating._p.xpath(".//wp:inline")
    else:
        assert len(floating.rows) == 1
    assert [(p.text, p.style.name) for p in paragraphs] == [
        ("Caption text", "Caption"),
        ("First footnote", "Normal"),
        ("Second footnote", "Normal"),
        ("Other child", "Normal"),
        ("After", "Normal"),
    ]


def test_code_uses_code_style(word_sample: WordDocument) -> None:
    """Use the template's Code style for code."""
    styles = {p.text: p.style.name for p in word_sample.paragraphs}
    assert styles["print('ahoj')"] == "Code"


def _math(paragraph: Paragraph) -> list[str]:
    """Return the Office Math elements of a paragraph, as tag names, in order."""
    return [child.tag.split("}")[1] for child in paragraph._p if child.tag.startswith(f"{{{_M}}}")]


def test_formula_becomes_word_equation(word_sample: WordDocument) -> None:
    """A formula's LaTeX becomes a Word equation in a paragraph of its own."""
    (paragraph,) = [p for p in word_sample.paragraphs if _math(p)]
    assert _math(paragraph) == ["oMathPara"]
    assert paragraph.style.name == "Normal"
    assert "".join(t.text for t in paragraph._p.iter(f"{{{_M}}}t")) == "E=mc2"


def test_formula_in_a_line_stays_in_it(tmp_path: Path) -> None:
    """A formula inside a sentence becomes an equation between the sentence's words."""
    document = DoclingDocument(name="Inline")
    group = document.add_inline_group()
    document.add_text(DocItemLabel.TEXT, "Platí ", parent=group)
    document.add_formula("x^2", parent=group)
    document.add_text(DocItemLabel.TEXT, " vždy.", parent=group)
    path = tmp_path / "inline.docx"
    export_docx(document, path)
    (paragraph,) = Document(path).paragraphs
    assert [child.tag.split("}")[1] for child in paragraph._p if child.tag != qn("w:pPr")] == [
        "r",
        "oMath",
        "r",
    ]
    assert paragraph.text == "Platí  vždy."


def test_unreadable_formula_stays_text(tmp_path: Path) -> None:
    """LaTeX that cannot be read stays as its text."""
    document = DoclingDocument(name="Broken")
    document.add_formula(r"\frac{1}{")
    path = tmp_path / "broken.docx"
    export_docx(document, path)
    (paragraph,) = Document(path).paragraphs
    assert paragraph.text == r"\frac{1}{"
    assert not _math(paragraph)


def test_bold_and_italic_kept(tmp_path: Path) -> None:
    """Keep Docling's inline fragments together and retain their run formatting."""
    document = DoclingDocument(name="Formatting")
    group = document.add_inline_group()
    document.add_text(DocItemLabel.TEXT, "Tučně", parent=group, formatting=Formatting(bold=True))
    document.add_text(DocItemLabel.TEXT, " a ", parent=group)
    document.add_text(
        DocItemLabel.TEXT, "kurzívou", parent=group, formatting=Formatting(italic=True)
    )
    path = tmp_path / "formatting.docx"
    export_docx(document, path)
    (paragraph,) = Document(path).paragraphs
    assert paragraph.text == "Tučně a kurzívou"
    bold, plain, italic = paragraph.runs
    assert bold.bold and not bold.italic
    assert not plain.bold and not plain.italic
    assert italic.italic and not italic.bold


def test_no_text_boxes_or_anchors(sample_document: DoclingDocument, tmp_path: Path) -> None:
    """Reject text boxes and anchored drawings in the output XML."""
    path = tmp_path / "flow.docx"
    export_docx(sample_document, path)
    with ZipFile(path) as archive:
        xml = archive.read("word/document.xml")
    assert b"w:txbxContent" not in xml
    assert b"wp:anchor" not in xml


def test_czech_text_roundtrip(word_sample: WordDocument) -> None:
    """Keep Czech characters and unfiltered page headers and footers."""
    paragraphs = {p.text: p.style.name for p in word_sample.paragraphs}
    assert "Příliš žluťoučký kůň úpěl ďábelské ódy." in paragraphs
    assert paragraphs["Firma s.r.o."] == "Normal"
    assert paragraphs["Strana 1"] == "Normal"


def test_furniture_layer_kept(tmp_path: Path) -> None:
    """Export remaining headers assigned to Docling's furniture content layer."""
    document = DoclingDocument(name="Furniture")
    document.add_text(DocItemLabel.PAGE_HEADER, "Záhlaví", content_layer=ContentLayer.FURNITURE)
    path = tmp_path / "header.docx"
    export_docx(document, path)
    assert [(p.text, p.style.name) for p in Document(path).paragraphs] == [("Záhlaví", "Normal")]


def test_empty_document_is_valid(tmp_path: Path) -> None:
    """An empty Docling document still creates a readable Word file."""
    path = tmp_path / "empty.docx"
    export_docx(DoclingDocument(name="Empty"), path)
    result = Document(path)
    assert not result.paragraphs
    assert not result.tables


def test_non_ascii_path(sample_document: DoclingDocument, tmp_path: Path) -> None:
    """Save and reopen a path containing Czech characters and an en dash."""
    path = tmp_path / "Počet–osob.docx"
    export_docx(sample_document, path)
    assert Document(path).paragraphs[0].text == "Příliš žluťoučký kůň"


@pytest.mark.parametrize("enumerated", [False, True])
def test_a_list_item_made_of_pieces_keeps_its_marker(tmp_path: Path, enumerated: bool) -> None:
    """Docling leaves such an item empty and puts its words and formulas in a group below it."""
    document = DoclingDocument(name="Pieces")
    items = document.add_list_group()
    item = document.add_list_item("", parent=items, enumerated=enumerated)
    group = document.add_inline_group(parent=item)
    document.add_formula("g", parent=group)
    document.add_text(DocItemLabel.TEXT, " je zrychlení.", parent=group)
    document.add_list_item("Druhý", parent=items, enumerated=enumerated)
    path = tmp_path / "pieces.docx"

    export_docx(document, path)

    first, second = Document(path).paragraphs
    assert first.style.name == second.style.name == ("List Number" if enumerated else "List Bullet")
    assert first.text == " je zrychlení." and _math(first) == ["oMath"]
