"""Export Docling documents to Excel, plain text and Markdown, and preview them as HTML."""

from __future__ import annotations

import re
from datetime import date
from math import isfinite
from typing import TYPE_CHECKING

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.styles.numbers import FORMAT_DATE_XLSX14

from .odf import xml_safe

if TYPE_CHECKING:
    from pathlib import Path

    from docling_core.types.doc import DoclingDocument, ListItem, TableCell, TableData
    from openpyxl.worksheet.worksheet import Worksheet

_DOTTED_DATE = re.compile(r"([0-9]{1,2})\.([0-9]{1,2})\.([0-9]{4})")
_ISO_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_AMBIGUOUS_NUMBER = re.compile(r"-?[0-9]+[,.][0-9]{3}")
_INTEGER = r"(?:0|[1-9][0-9]*)"
_FIRST_GROUP = r"[1-9][0-9]{0,2}"
_SPACES = " \u00a0\u202f"
_SPACE_GROUPED = rf"{_FIRST_GROUP}(?:[{_SPACES}][0-9]{{3}})+"
_CZECH_NUMBER = re.compile(
    rf"-?(?:{_INTEGER}|{_SPACE_GROUPED}|{_FIRST_GROUP}(?:\.[0-9]{{3}})+)(?:,[0-9]+)?"
)
_ENGLISH_NUMBER = re.compile(rf"-?(?:{_INTEGER}|{_FIRST_GROUP}(?:,[0-9]{{3}})+)(?:\.[0-9]+)?")
_CZECH_TRANSLATION = str.maketrans(",", ".", _SPACES + ".")
_HEADER_FONT = Font(bold=True)
_EXCEL_SIGNIFICANT_DIGITS = 15
_EXCEL_FIRST_DATE = date(1900, 3, 1)
_EXCEL_TEXT_LIMIT = 32_767
_HTML_BODY = re.compile(r"<body[^>]*>(.*)</body>", re.DOTALL)


class NoTablesError(Exception):
    """Signal that a document has no tables to export to Excel."""


def parse_cell(text: str) -> str | int | float | date:
    """Convert unambiguous Czech and English numbers and dates.

    Args:
        text: The original text from a table cell.

    Returns:
        A date or number when recognized, otherwise the original text.
    """
    return _parse_cell(text)


def _parse_cell(
    text: str, *, max_significant_digits: int | None = None
) -> str | int | float | date:
    dotted_date = _DOTTED_DATE.fullmatch(text)
    try:
        if dotted_date:
            day, month, year = map(int, dotted_date.groups())
            return date(year, month, day)
        if _ISO_DATE.fullmatch(text):
            return date.fromisoformat(text)
    except ValueError:
        return text

    if _AMBIGUOUS_NUMBER.fullmatch(text):
        return text
    if _CZECH_NUMBER.fullmatch(text):
        normalized = text.translate(_CZECH_TRANSLATION)
    elif _ENGLISH_NUMBER.fullmatch(text):
        normalized = text.replace(",", "")
    else:
        return text

    # Count from the source digits before converting to a potentially rounded float.
    if (
        max_significant_digits is not None
        and len(normalized.lstrip("-").replace(".", "").strip("0")) > max_significant_digits
    ):
        return text

    number = float(normalized)
    if not isfinite(number):
        return text
    if "." in normalized:
        return number
    return int(normalized)


def cell_value(text: str) -> str | int | float | date:
    """Return what a spreadsheet cell should hold for the text of a table cell.

    Excel and OpenDocument spreadsheets share these rules: unambiguous numbers and dates become
    real values; anything a spreadsheet would round, or cannot hold, stays text.

    Args:
        text: The original text from a table cell.

    Returns:
        A date or number when recognized, otherwise the original text.
    """
    value = _parse_cell(text, max_significant_digits=_EXCEL_SIGNIFICANT_DIGITS)
    if isinstance(value, date) and value < _EXCEL_FIRST_DATE:
        return text
    return value


def merged_ranges(data: TableData) -> list[tuple[int, int, int, int]]:
    """List the merged cells of a table.

    Args:
        data: The table.

    Returns:
        ``(first row, first column, end row, end column)`` of each cell spanning more than one
        grid slot; zero-based, the ends exclusive.
    """
    grid = data.grid
    ranges = []
    # Grid slots point to the original cell after Docling applies last-write precedence.
    for cell in data.table_cells:
        start_row = cell.start_row_offset_idx
        start_col = cell.start_col_offset_idx
        end_row = cell.end_row_offset_idx
        end_col = cell.end_col_offset_idx
        if not (
            0 <= start_row < end_row <= data.num_rows and 0 <= start_col < end_col <= data.num_cols
        ):
            continue
        if end_row - start_row == 1 and end_col - start_col == 1:
            continue
        if all(
            grid[row][col] is cell
            for row in range(start_row, end_row)
            for col in range(start_col, end_col)
        ):
            ranges.append((start_row, start_col, end_row, end_col))
    return ranges


def item_pieces(document: DoclingDocument, item: ListItem) -> str | None:
    """Return the group holding the text of a list item that Docling left empty.

    An item with a formula, a link or other formatting comes as pieces in a group below it.
    """
    from docling_core.types.doc import InlineGroup

    if item.text.strip() or not item.children:
        return None
    first = item.children[0].resolve(document)
    return first.self_ref if isinstance(first, InlineGroup) else None


def cell_text(cell: TableCell, document: DoclingDocument) -> str:
    """Return the text of a table cell for a spreadsheet.

    A cell with structure is written as Markdown, which puts a formula between dollar signs;
    a spreadsheet gets the formula's LaTeX alone.
    """
    from docling_core.types.doc import FormulaItem, RichTableCell

    text = cell._get_text(doc=document)
    if isinstance(cell, RichTableCell):
        root = cell.ref.resolve(document)
        for item, _ in document.iterate_items(root=root, with_groups=True):
            if isinstance(item, FormulaItem):
                for mark in ("$$", "$"):
                    text = text.replace(f"{mark}{item.text}{mark}", item.text)
    return text


def _write_table(sheet: Worksheet, data: TableData, document: DoclingDocument) -> None:
    for row, cells in enumerate(data.grid, start=1):
        for col, cell in enumerate(cells, start=1):
            _write_cell(sheet, row, col, cell_text(cell, document))

    for start_row, start_col, end_row, end_col in merged_ranges(data):
        # Docling's exclusive zero-based ends are Excel's inclusive one-based ends.
        sheet.merge_cells(
            start_row=start_row + 1, start_column=start_col + 1, end_row=end_row, end_column=end_col
        )


def _write_cell(sheet: Worksheet, row: int, col: int, text: str) -> None:
    target = sheet.cell(row, col)
    if len(text) > _EXCEL_TEXT_LIMIT:
        raise ValueError(
            f"{sheet.title}!{target.coordinate} exceeds {_EXCEL_TEXT_LIMIT:,} characters"
        )

    value = cell_value(text)
    if isinstance(value, str):
        target.value = xml_safe(value)
        # Keep OCR text literal, including strings Excel recognizes as formulas or errors.
        target.data_type = "s"
    else:
        target.value = value
        if isinstance(value, date):
            target.number_format = FORMAT_DATE_XLSX14
    if row == 1:
        target.font = _HEADER_FONT


def export_xlsx(document: DoclingDocument, path: Path) -> int:
    """Write one worksheet per table with typed values and merged cells.

    Args:
        document: The converted document containing tables.
        path: The destination workbook path.

    Returns:
        The number of worksheets written.

    Raises:
        NoTablesError: The document contains no tables.
        ValueError: A cell exceeds Excel's text length limit.
    """
    if not document.tables:
        raise NoTablesError

    workbook = Workbook()
    workbook.remove(workbook.worksheets[0])
    for index, table in enumerate(document.tables, start=1):
        sheet = workbook.create_sheet(f"Table {index}")
        _write_table(sheet, table.data, document)
    workbook.save(path)
    return len(workbook.worksheets)


def document_markdown(document: DoclingDocument) -> str:
    """Return the document's Markdown for preview or export."""
    return document.export_to_markdown()


def document_html(document: DoclingDocument) -> str:
    """Return the document as HTML body content for the in-app preview.

    The caller must treat the result as untrusted: it comes from OCR text.

    Args:
        document: The converted document.

    Returns:
        The markup inside ``<body>``, with embedded pictures as data URLs.
    """
    from docling_core.types.doc import ImageRefMode

    page = document.export_to_html(image_mode=ImageRefMode.EMBEDDED)
    body = _HTML_BODY.search(page)
    return body.group(1).strip() if body else ""


def document_text(document: DoclingDocument) -> str:
    """Return the document's plain-text representation."""
    return document.export_to_text()


def export_text(document: DoclingDocument, path: Path) -> None:
    """Write the document's plain text to a UTF-8 file."""
    path.write_text(document_text(document), encoding="utf-8")


def export_markdown(document: DoclingDocument, path: Path) -> None:
    """Write the document's Markdown to a UTF-8 file."""
    path.write_text(document_markdown(document), encoding="utf-8")
