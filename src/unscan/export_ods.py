"""Export the tables of a Docling document as an OpenDocument spreadsheet (``.ods``).

Same result as the Excel export: one sheet per table, typed cells and merged cells.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from .export_other import NoTablesError, cell_text, cell_value, merged_ranges
from .odf import add_text, document_root, node, write_package

if TYPE_CHECKING:
    from collections.abc import Callable, Collection
    from pathlib import Path
    from xml.etree.ElementTree import Element

    from docling_core.types.doc import DoclingDocument, TableData

MIME_TYPE = "application/vnd.oasis.opendocument.spreadsheet"
_DEFAULT = "Default"
_HEAD = "ceHead"
_DATE = "ceDate"
_HEAD_DATE = "ceHeadDate"
# Column widths follow the longest text: wide enough for an ISO date, never wider than a screen.
_MIN_COLUMN_CM = 2.3
_MAX_COLUMN_CM = 9.0
_CM_PER_CHARACTER = 0.2
_COLUMN_PADDING_CM = 0.6
_DATE_LENGTH = 10


def export_ods(document: DoclingDocument, path: Path) -> int:
    """Write one sheet per table with typed values and merged cells.

    Args:
        document: The converted document containing tables.
        path: The destination spreadsheet path.

    Returns:
        The number of sheets written.

    Raises:
        NoTablesError: The document contains no tables.
    """
    if not document.tables:
        raise NoTablesError

    content = document_root("office:document-content")
    styles = node(content, "office:automatic-styles")
    _add_styles(styles)
    spreadsheet = node(node(content, "office:body"), "office:spreadsheet")
    column_styles: dict[str, str] = {}
    for index, table in enumerate(document.tables, start=1):
        sheet = node(spreadsheet, "table:table", {"table:name": f"Table {index}"})
        _write_table(
            sheet, table.data, document, lambda width: _column_style(styles, column_styles, width)
        )
    write_package(path, MIME_TYPE, content, _styles_document())
    return len(document.tables)


def _styles_document() -> Element:
    """Build ``styles.xml``: the default cell style that the columns point to.

    Without it Excel treats every row as filled to the last column.
    """
    root = document_root("office:document-styles")
    styles = node(root, "office:styles")
    node(styles, "style:default-style", {"style:family": "table-cell"})
    node(styles, "style:style", {"style:name": _DEFAULT, "style:family": "table-cell"})
    return root


def _add_styles(styles: Element) -> None:
    """Add the date format and the three cell styles: header, date, header date."""
    date_format = node(styles, "number:date-style", {"style:name": "NDate"})
    for part, text in (("year", "-"), ("month", "-"), ("day", None)):
        node(date_format, f"number:{part}", {"number:style": "long"})
        if text:
            node(date_format, "number:text").text = text
    for name, bold, dated in ((_HEAD, True, False), (_DATE, False, True), (_HEAD_DATE, True, True)):
        attributes = {
            "style:name": name,
            "style:family": "table-cell",
            "style:parent-style-name": _DEFAULT,
        }
        if dated:
            attributes["style:data-style-name"] = "NDate"
        style = node(styles, "style:style", attributes)
        if bold:
            node(style, "style:text-properties", {"fo:font-weight": "bold"})


def _column_style(styles: Element, known: dict[str, str], width: float) -> str:
    """Return the name of the column style of this width, adding the style the first time."""
    text = f"{width:.1f}cm"
    if text not in known:
        known[text] = f"co{len(known) + 1}"
        attributes = {"style:name": known[text], "style:family": "table-column"}
        style = node(styles, "style:style", attributes)
        node(style, "style:table-column-properties", {"style:column-width": text})
    return known[text]


def _write_table(
    sheet: Element,
    data: TableData,
    document: DoclingDocument,
    column_style: Callable[[float], str],
) -> None:
    texts = [[cell_text(cell, document) for cell in cells] for cells in data.grid]
    spans = {
        (row, col): (end_row - row, end_col - col)
        for row, col, end_row, end_col in merged_ranges(data)
    }
    covered = {
        (row, col)
        for (first_row, first_col), (rows, cols) in spans.items()
        for row in range(first_row, first_row + rows)
        for col in range(first_col, first_col + cols)
    } - spans.keys()
    for width in _column_widths(texts, spans.keys() | covered) or [_MIN_COLUMN_CM]:
        columns = {
            "table:style-name": column_style(width),
            "table:default-cell-style-name": _DEFAULT,
        }
        node(sheet, "table:table-column", columns)
    for row, line_texts in enumerate(texts):
        line = node(sheet, "table:table-row")
        for col, text in enumerate(line_texts):
            if (row, col) in covered:
                node(line, "table:covered-table-cell")
            else:
                _write_cell(line, text, header=row == 0, span=spans.get((row, col)))


def _column_widths(texts: list[list[str]], merged: Collection[tuple[int, int]]) -> list[float]:
    """Estimate the width of each column in centimetres from its longest text."""
    longest = [0] * max((len(line) for line in texts), default=0)
    for row, line in enumerate(texts):
        for col, text in enumerate(line):
            if (row, col) in merged:
                continue  # a merged cell may spread over several columns
            if isinstance(cell_value(text), date):
                length = _DATE_LENGTH
            else:
                length = max((len(part) for part in text.splitlines()), default=0)
            longest[col] = max(longest[col], length)
    return [
        min(_MAX_COLUMN_CM, max(_MIN_COLUMN_CM, n * _CM_PER_CHARACTER + _COLUMN_PADDING_CM))
        for n in longest
    ]


def _write_cell(line: Element, text: str, *, header: bool, span: tuple[int, int] | None) -> None:
    value = cell_value(text)
    attributes: dict[str, str] = {}
    if span is not None:
        attributes["table:number-rows-spanned"] = str(span[0])
        attributes["table:number-columns-spanned"] = str(span[1])
    if isinstance(value, date):
        attributes.update({"office:value-type": "date", "office:date-value": value.isoformat()})
        attributes["table:style-name"] = _HEAD_DATE if header else _DATE
    elif isinstance(value, int | float):
        attributes.update({"office:value-type": "float", "office:value": repr(value)})
        if header:
            attributes["table:style-name"] = _HEAD
    else:
        attributes["office:value-type"] = "string"
        if header:
            attributes["table:style-name"] = _HEAD
    cell = node(line, "table:table-cell", attributes)
    if text:
        add_text(node(cell, "text:p"), text)
