"""Exercise Excel, plain-text and Markdown export without OCR models."""

from datetime import date, datetime
from pathlib import Path

import pytest
from docling_core.types.doc import DoclingDocument, TableCell, TableData
from openpyxl import load_workbook
from openpyxl.styles.numbers import FORMAT_DATE_XLSX14
from openpyxl.worksheet.worksheet import Worksheet

from unscan.export_other import (
    NoTablesError,
    document_markdown,
    document_text,
    export_markdown,
    export_text,
    export_xlsx,
    parse_cell,
)

_CZECH_SENTENCE = "Příliš žluťoučký kůň úpěl ďábelské ódy."


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1 234,56", 1234.56),
        ("1\u00a0234,56", 1234.56),
        ("1\u202f234,56", 1234.56),
        ("1,234.56", 1234.56),
        ("1.234,56", 1234.56),
        ("12,5", 12.5),
        ("12.5", 12.5),
        ("-7", -7),
        ("1234", 1234),
        ("0", 0),
    ],
)
def test_parse_cell_numbers(text: str, expected: int | float) -> None:
    """Parse Czech and English numbers and keep integers integral."""
    parsed = parse_cell(text)
    assert parsed == expected
    assert type(parsed) is type(expected)


@pytest.mark.parametrize(
    "text",
    [
        "00123",
        "+420 777 123 456",
        "1,234",
        "1.234",
        "12 %",
        "$19320.00",
        "₹ 14,382.2",
        "abc",
        "",
        "11/22/2026",
        "INV-000125",
    ],
)
def test_parse_cell_keeps_text(text: str) -> None:
    """Preserve strings with ambiguous notation, IDs or units."""
    assert parse_cell(text) == text


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("22.11.2026", date(2026, 11, 22)),
        ("5.8.2024", date(2024, 8, 5)),
        ("2026-11-22", date(2026, 11, 22)),
        ("31.02.2026", "31.02.2026"),
    ],
)
def test_parse_cell_dates(text: str, expected: date | str) -> None:
    """Parse valid dotted and ISO dates and preserve invalid dates."""
    assert parse_cell(text) == expected


def _table_cell(
    text: str, row: int, col: int, *, row_span: int = 1, col_span: int = 1
) -> TableCell:
    return TableCell(
        text=text,
        row_span=row_span,
        col_span=col_span,
        start_row_offset_idx=row,
        end_row_offset_idx=row + row_span,
        start_col_offset_idx=col,
        end_col_offset_idx=col + col_span,
    )


def test_export_xlsx_sheet_per_table(sample_document: DoclingDocument, tmp_path: Path) -> None:
    """Write ordered sheets, bold headings, typed cells and literal strings."""
    sample_document.add_table(
        TableData(
            num_rows=2,
            num_cols=3,
            table_cells=[
                _table_cell("Datum", 0, 0),
                _table_cell("Kód", 0, 1),
                _table_cell("Vzorec", 0, 2),
                _table_cell("22.11.2026", 1, 0),
                _table_cell("00123", 1, 1),
                _table_cell("=1+1", 1, 2),
            ],
        )
    )
    destination = tmp_path / "tables.xlsx"
    assert export_xlsx(sample_document, destination) == 2

    with destination.open("rb") as source:
        workbook = load_workbook(source)
    assert workbook.sheetnames == ["Table 1", "Table 2"]
    first, second = workbook.worksheets
    assert first["B2"].value == 1234.56
    assert first["B3"].value == 7890
    assert all(cell.font.bold for sheet in workbook for cell in sheet[1])
    assert not first["B2"].font.bold
    assert second["A2"].value == datetime(2026, 11, 22)
    assert second["A2"].number_format == FORMAT_DATE_XLSX14
    assert second["B2"].value == "00123"
    assert second["C2"].value == "=1+1"
    assert second["C2"].data_type == "s"


def test_export_xlsx_merged_cells(tmp_path: Path) -> None:
    """Keep both horizontal and vertical spans and neighboring values."""
    document = DoclingDocument(name="Merged cells")
    document.add_table(
        TableData(
            num_rows=3,
            num_cols=2,
            table_cells=[
                _table_cell("Nadpis", 0, 0, col_span=2),
                _table_cell("Kategorie", 1, 0, row_span=2),
                _table_cell("12,5", 1, 1),
                _table_cell("-7", 2, 1),
            ],
        )
    )
    destination = tmp_path / "merged.xlsx"
    assert export_xlsx(document, destination) == 1

    with destination.open("rb") as source:
        sheet = load_workbook(source).worksheets[0]
    assert {str(cell_range) for cell_range in sheet.merged_cells.ranges} == {"A1:B1", "A2:A3"}
    assert sheet["A1"].value == "Nadpis"
    assert sheet["A1"].font.bold
    assert sheet["A2"].value == "Kategorie"
    assert sheet["B2"].value == 12.5
    assert sheet["B3"].value == -7


def _export_cells(path: Path, data: TableData) -> Worksheet:
    document = DoclingDocument(name="Excel regression")
    document.add_table(data)
    assert export_xlsx(document, path) == 1
    with path.open("rb") as source:
        return load_workbook(source).worksheets[0]


def test_export_xlsx_overlapping_spans(tmp_path: Path) -> None:
    """Keep the last cell at each grid position where spans overlap."""
    sheet = _export_cells(
        tmp_path / "overlap.xlsx",
        TableData(
            num_rows=2,
            num_cols=2,
            table_cells=[
                _table_cell("Heading", 0, 0, col_span=2),
                _table_cell("Detail", 0, 1),
                _table_cell("Other detail", 1, 0, col_span=2),
                _table_cell("Replacement", 1, 0),
            ],
        ),
    )
    assert not sheet.merged_cells.ranges
    assert (sheet["A1"].value, sheet["B1"].value) == ("Heading", "Detail")
    assert (sheet["A2"].value, sheet["B2"].value) == ("Replacement", "Other detail")


def test_export_xlsx_preserves_numbers_beyond_excel_precision(tmp_path: Path) -> None:
    """Store values above Excel's precision as their original source text."""
    sheet = _export_cells(
        tmp_path / "precision.xlsx",
        TableData(
            num_rows=1,
            num_cols=3,
            table_cells=[
                _table_cell("12345678901234567", 0, 0),
                _table_cell("123456789012345", 0, 1),
                _table_cell("0,0001234567890123456", 0, 2),
            ],
        ),
    )
    assert sheet["A1"].value == "12345678901234567"
    assert sheet["B1"].value == 123456789012345
    assert sheet["C1"].value == "0,0001234567890123456"
    assert parse_cell("12345678901234567") == 12345678901234567


def test_export_xlsx_preserves_early_dates_as_text(tmp_path: Path) -> None:
    """Keep dates before March 1900 as text and write the cutoff as a date."""
    sheet = _export_cells(
        tmp_path / "early-dates.xlsx",
        TableData(
            num_rows=1,
            num_cols=3,
            table_cells=[
                _table_cell("1899-12-30", 0, 0),
                _table_cell("1900-02-28", 0, 1),
                _table_cell("1900-03-01", 0, 2),
            ],
        ),
    )
    assert sheet["A1"].value == "1899-12-30"
    assert sheet["B1"].value == "1900-02-28"
    assert sheet["C1"].value == datetime(1900, 3, 1)
    assert parse_cell("1899-12-30") == date(1899, 12, 30)


def test_export_xlsx_replaces_illegal_characters(tmp_path: Path) -> None:
    """Replace form feeds with spaces and preserve supported line breaks."""
    sheet = _export_cells(
        tmp_path / "control-characters.xlsx",
        TableData(num_rows=1, num_cols=1, table_cells=[_table_cell("a\fb\nc", 0, 0)]),
    )
    assert sheet["A1"].value == "a b\nc"


def test_export_xlsx_replaces_xml_forbidden_characters(tmp_path: Path) -> None:
    """Replace noncharacters and lone surrogates that XML cannot store."""
    text = "a" + chr(0xFFFE) + "b" + chr(0xFFFF) + "c" + chr(0xD800) + "d"
    sheet = _export_cells(
        tmp_path / "xml-forbidden.xlsx",
        TableData(num_rows=1, num_cols=1, table_cells=[_table_cell(text, 0, 0)]),
    )
    assert sheet["A1"].value == "a b c d"


def test_export_xlsx_rejects_oversized_cells(
    sample_document: DoclingDocument, tmp_path: Path
) -> None:
    """Report the oversized cell's sheet and address without saving a partial workbook."""
    sample_document.add_table(
        TableData(num_rows=5, num_cols=3, table_cells=[_table_cell("x" * 32_768, 4, 2)])
    )
    destination = tmp_path / "oversized.xlsx"
    with pytest.raises(ValueError, match=r"Table 2!C5"):
        export_xlsx(sample_document, destination)
    assert not destination.exists()


def test_export_xlsx_raises_without_tables(tmp_path: Path) -> None:
    """Signal that the document has no tables before creating a workbook."""
    destination = tmp_path / "empty.xlsx"
    with pytest.raises(NoTablesError):
        export_xlsx(DoclingDocument(name="No tables"), destination)
    assert not destination.exists()


def test_markdown_and_text_keep_czech(sample_document: DoclingDocument) -> None:
    """Preserve Czech diacritics in both document representations."""
    assert _CZECH_SENTENCE in document_markdown(sample_document)
    assert _CZECH_SENTENCE in document_text(sample_document)


def test_export_text_is_utf8(sample_document: DoclingDocument, tmp_path: Path) -> None:
    """Write the plain-text document as UTF-8."""
    destination = tmp_path / "document.txt"
    export_text(sample_document, destination)
    contents = destination.read_bytes().decode("utf-8")
    assert _CZECH_SENTENCE in contents
    assert contents.replace("\r\n", "\n") == document_text(sample_document)


def test_non_ascii_path(sample_document: DoclingDocument, tmp_path: Path) -> None:
    """Save all three formats in a Czech directory and file name."""
    directory = tmp_path / "Výsledky OCR"
    directory.mkdir()
    destination = directory / "Přehled–počty"

    xlsx = destination.with_suffix(".xlsx")
    assert export_xlsx(sample_document, xlsx) == 1
    with xlsx.open("rb") as source:
        assert load_workbook(source).worksheets[0]["B1"].value == "Počet"

    markdown = destination.with_suffix(".md")
    export_markdown(sample_document, markdown)
    contents = markdown.read_text(encoding="utf-8")
    assert contents == document_markdown(sample_document)
    assert _CZECH_SENTENCE in contents

    plain_text = destination.with_suffix(".txt")
    export_text(sample_document, plain_text)
    assert plain_text.read_text(encoding="utf-8") == document_text(sample_document)
