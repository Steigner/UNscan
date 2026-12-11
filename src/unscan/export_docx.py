"""Export Docling documents as editable Word documents."""

import re
from copy import deepcopy
from io import BytesIO
from pathlib import Path

from docling_core.types.doc import (
    ContentLayer,
    DocItemLabel,
    DoclingDocument,
    InlineGroup,
    ListGroup,
    ListItem,
    NodeItem,
    PictureItem,
    RichTableCell,
    SectionHeaderItem,
    TableCell,
    TableItem,
    TextItem,
)
from docx import Document
from docx.document import Document as WordDocument
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Emu, Inches, Pt, Twips
from docx.table import _Cell
from docx.text.paragraph import Paragraph

from .equations import omml
from .export_other import item_pieces

TEMPLATE_PATH = Path(__file__).with_name("assets") / "template.docx"
_TEXT_STYLES = {
    DocItemLabel.TITLE: "Title",
    DocItemLabel.CAPTION: "Caption",
    DocItemLabel.CODE: "Code",
}
_DECIMAL_MARKER = re.compile(r"[0-9]+")
_DECIMAL_PATTERNS = {"%1.", "%1)", "(%1)", "[%1]"}


def export_docx(document: DoclingDocument, path: Path) -> None:
    """Save the document in reading order using native Word elements.

    Args:
        document: Converted document with the OCR and layout results.
        path: Destination Word file.
    """
    output = Document(TEMPLATE_PATH)
    section = output.sections[-1]
    width = section.page_width - section.left_margin - section.right_margin
    _write_items(output, document, width)
    output.save(path)


def _write_items(
    output: WordDocument | _Cell,
    document: DoclingDocument,
    width: int,
    root: NodeItem | None = None,
) -> None:
    inline_paragraphs: dict[str, Paragraph] = {}
    number_sequences: dict[tuple[str, str], tuple[int, int, str]] = {}
    floating_depth = None
    for item, depth in document.iterate_items(
        root=root, with_groups=True, included_content_layers=set(ContentLayer)
    ):
        if floating_depth is not None and depth > floating_depth:
            continue
        floating_depth = None
        if isinstance(item, ListItem):
            paragraph = _write_list_item(output, document, item, number_sequences)
            if group := item_pieces(document, item):
                inline_paragraphs[group] = paragraph
        elif isinstance(item, TextItem):
            _write_text(output, document, item, inline_paragraphs)
        elif isinstance(item, TableItem | PictureItem):
            _write_floating(output, document, item, width)
            # Cells and attachments were already emitted by the floating item.
            floating_depth = depth


def _write_text(
    output: WordDocument | _Cell,
    document: DoclingDocument,
    item: TextItem,
    inline_paragraphs: dict[str, Paragraph],
    *,
    style: str | None = None,
) -> None:
    if style is None:
        style = _TEXT_STYLES.get(item.label, "Normal")
        if isinstance(item, SectionHeaderItem):
            style = f"Heading {min(item.level, 3)}"

    parent = item.parent.resolve(document) if item.parent else None
    inline = isinstance(parent, InlineGroup)
    if inline:
        paragraph = inline_paragraphs.get(parent.self_ref)
        if paragraph is None:
            paragraph = output.add_paragraph(style=style)
            inline_paragraphs[parent.self_ref] = paragraph
    else:
        paragraph = output.add_paragraph(style=style)
    if isinstance(item, ListItem) and (marker := item.marker.strip()):
        paragraph.add_run(f"{marker} ")
    if item.label == DocItemLabel.FORMULA and _add_equation(paragraph, item.text, not inline):
        return
    _add_text_run(paragraph, item)


def _add_equation(paragraph: Paragraph, latex: str, display: bool) -> bool:
    """Add a formula's LaTeX as a Word equation; False when it cannot be read as LaTeX."""
    equation = omml(latex, display) if latex.strip() else None
    if equation is None:
        return False
    paragraph._p.append(equation)
    return True


def _add_text_run(paragraph: Paragraph, item: TextItem) -> None:
    run = paragraph.add_run(item.text)
    if item.formatting is not None:
        if item.formatting.bold:
            run.bold = True
        if item.formatting.italic:
            run.italic = True


def _write_list_item(
    output: WordDocument | _Cell,
    document: DoclingDocument,
    item: ListItem,
    number_sequences: dict[tuple[str, str], tuple[int, int, str]],
) -> Paragraph:
    depth = 0
    parent_ref = item.parent
    while parent_ref is not None:
        parent = parent_ref.resolve(document)
        if isinstance(parent, ListGroup):
            depth += 1
        parent_ref = parent.parent

    style = "List Number" if item.enumerated else "List Bullet"
    if depth >= 2:
        style += " 2"

    paragraph = output.add_paragraph(style=style)
    if item.enumerated:
        _set_ordered_number(paragraph, item, number_sequences)
    _add_text_run(paragraph, item)
    return paragraph


def _set_ordered_number(
    paragraph: Paragraph,
    item: ListItem,
    sequences: dict[tuple[str, str], tuple[int, int, str]],
) -> None:
    group = item.parent.cref if item.parent else item.self_ref
    key = (group, paragraph.style.name)
    number_id, expected, pattern = sequences.get(key, (0, 1, "%1."))
    num_pr = paragraph._p.get_or_add_pPr().get_or_add_numPr()
    if marker := item.marker.strip():
        parsed = _parse_decimal_marker(marker)
        if parsed is None:
            num_pr.get_or_add_numId().val = 0
            paragraph.add_run(f"{marker} ")
            return
        number, marker_pattern = parsed
    else:
        number, marker_pattern = expected, pattern

    if number_id == 0 or (number, marker_pattern) != (expected, pattern):
        number_id = _start_number_sequence(paragraph, number, marker_pattern)
    sequences[key] = (number_id, number + 1, marker_pattern)
    num_pr.get_or_add_ilvl().val = 0
    num_pr.get_or_add_numId().val = number_id


def _parse_decimal_marker(marker: str) -> tuple[int, str] | None:
    match = _DECIMAL_MARKER.search(marker)
    if match is None or len(match[0]) > 10:
        return None
    number = int(match[0])
    pattern = f"{marker[: match.start()]}%1{marker[match.end() :]}"
    if match[0] != str(number) or number > 2_147_483_647 or pattern not in _DECIMAL_PATTERNS:
        return None
    return number, pattern


def _start_number_sequence(paragraph: Paragraph, number: int, pattern: str) -> int:
    numbering = paragraph.part.numbering_part.element
    style_id = paragraph.style.element.pPr.numPr.numId.val
    definition = numbering.num_having_numId(style_id).abstractNumId.val
    sequence = numbering.add_num(definition)
    override = sequence.add_lvlOverride(0)
    override.add_startOverride(number)
    if pattern != "%1.":
        (default_level,) = numbering.xpath(
            f"./w:abstractNum[@w:abstractNumId='{definition}']/w:lvl[@w:ilvl='0']"
        )
        level = deepcopy(default_level)
        # Word uses the copied level's start when a full level override is present.
        level.find(qn("w:start")).set(qn("w:val"), str(number))
        level.find(qn("w:lvlText")).set(qn("w:val"), pattern)
        override.append(level)
    return sequence.numId


def _write_floating(
    output: WordDocument | _Cell,
    document: DoclingDocument,
    item: TableItem | PictureItem,
    width: int,
) -> None:
    written_cells: set[str] = set()
    if isinstance(item, TableItem):
        written_cells = _write_table(output, document, item, width)
    else:
        _write_picture(output, document, item, width)

    for ref in item.children:
        if ref.cref not in written_cells:
            _write_attachment(output, document, ref.resolve(document), width)


def _write_attachment(
    output: WordDocument | _Cell,
    document: DoclingDocument,
    root: NodeItem,
    width: int,
    *,
    keep_caption_style: bool = True,
) -> None:
    inline_paragraphs: dict[str, Paragraph] = {}
    for item, _ in document.iterate_items(
        root=root, traverse_pictures=True, included_content_layers=set(ContentLayer)
    ):
        if isinstance(item, TextItem):
            style = (
                "Caption" if keep_caption_style and item.label == DocItemLabel.CAPTION else "Normal"
            )
            _write_text(output, document, item, inline_paragraphs, style=style)
        elif isinstance(item, PictureItem):
            _write_picture(output, document, item, width)
        elif isinstance(item, TableItem):
            for cell in _cells_in_reading_order(item):
                if not isinstance(cell, RichTableCell) and cell.text:
                    output.add_paragraph(cell.text, style="Normal")


def _write_table(
    output: WordDocument | _Cell, document: DoclingDocument, item: TableItem, width: int
) -> set[str]:
    data = item.data
    # The PDF reading-order stage can supply a fallback cell for an undetected grid.
    rows = data.num_rows or max((cell.end_row_offset_idx for cell in data.table_cells), default=0)
    cols = data.num_cols or max((cell.end_col_offset_idx for cell in data.table_cells), default=0)
    grid: list[tuple[_Cell, ...]] = []
    if rows > 0 and cols > 0:
        table = output.add_table(rows=rows, cols=cols)
        table.style = "Table Grid"
        table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        grid = [row.cells for row in table.rows]

    written_cells: set[str] = set()
    occupied: set[tuple[int, int]] = set()
    for source_cell in _cells_in_reading_order(item):
        row = source_cell.start_row_offset_idx
        cell = _place_cell(grid, source_cell, occupied)
        if cell is None:
            _write_cell_fallback(output, document, source_cell, width)
            if isinstance(source_cell, RichTableCell):
                written_cells.add(source_cell.ref.cref)
            continue

        if isinstance(source_cell, RichTableCell):
            # Table Grid inherits Word's 108-twip margins on both sides.
            cell_width = cell.width or width
            _write_rich_cell(cell, document, source_cell, max(1, cell_width - Twips(216)))
            written_cells.add(source_cell.ref.cref)
        else:
            cell.paragraphs[0].add_run(source_cell.text)
        if row == 0:
            _bold_cell_text(cell)
    return written_cells


def _cells_in_reading_order(item: TableItem) -> list[TableCell]:
    return sorted(
        item.data.table_cells,
        key=lambda cell: (cell.start_row_offset_idx, cell.start_col_offset_idx),
    )


def _place_cell(
    grid: list[tuple[_Cell, ...]], source_cell: TableCell, occupied: set[tuple[int, int]]
) -> _Cell | None:
    if not grid:
        return None
    row = source_cell.start_row_offset_idx
    column = source_cell.start_col_offset_idx
    end_row = min(source_cell.end_row_offset_idx, len(grid))
    end_column = min(source_cell.end_col_offset_idx, len(grid[0]))
    if not (0 <= row < end_row and 0 <= column < end_column):
        return None
    coordinates = {(r, c) for r in range(row, end_row) for c in range(column, end_column)}
    if not occupied.isdisjoint(coordinates):
        return None
    occupied.update(coordinates)
    cell = grid[row][column]
    if len(coordinates) > 1:
        cell = cell.merge(grid[end_row - 1][end_column - 1])
    return cell


def _write_cell_fallback(
    output: WordDocument | _Cell, document: DoclingDocument, source_cell: TableCell, width: int
) -> None:
    if isinstance(source_cell, RichTableCell):
        root = source_cell.ref.resolve(document)
        previous = len(output.paragraphs)
        _write_attachment(output, document, root, width, keep_caption_style=False)
        if len(output.paragraphs) > previous:
            return
    if source_cell.text:
        output.add_paragraph(source_cell.text, style="Normal")


def _bold_cell_text(cell: _Cell) -> None:
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.bold = True


def _write_rich_cell(
    cell: _Cell, document: DoclingDocument, source_cell: RichTableCell, width: int
) -> None:
    root = source_cell.ref.resolve(document)
    initial = cell.paragraphs[0]
    _write_items(cell, document, width, root=root)
    if initial._p.getnext() is not None:
        cell._tc.remove(initial._p)
    elif source_cell.text:
        initial.add_run(source_cell.text)


def _write_picture(
    output: WordDocument | _Cell, document: DoclingDocument, item: PictureItem, max_width: int
) -> None:
    image = item.get_image(document)
    if image is None or image.width == 0 or image.height == 0:
        return
    if image.mode not in ("RGB", "RGBA"):
        image = image.convert("RGBA" if image.has_transparency_data else "RGB")

    dpi = item.image.dpi if item.image is not None and item.image.dpi > 0 else 72
    width = Emu(min(max_width, Inches(image.width / dpi)))
    paragraph = output.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(6)
    with BytesIO() as stream:
        image.save(stream, format="PNG")
        stream.seek(0)
        paragraph.add_run().add_picture(
            stream, width=width, height=Emu(width * image.height / image.width)
        )
