"""Exercise OpenDocument spreadsheet export without OCR models."""

import zipfile
from datetime import date
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
from docling_core.types.doc import DoclingDocument, TableCell, TableData

from unscan.export_ods import export_ods
from unscan.export_other import NoTablesError
from unscan.odf import NAMESPACES


def _q(name: str) -> str:
    prefix, local = name.split(":")
    return "{" + NAMESPACES[prefix] + "}" + local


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


def _table(*rows: list[str]) -> TableData:
    cells = [_cell(text, r, c) for r, row in enumerate(rows) for c, text in enumerate(row)]
    return TableData(num_rows=len(rows), num_cols=len(rows[0]), table_cells=cells)


def _sheets(document: DoclingDocument, path: Path) -> list[ET.Element]:
    export_ods(document, path)
    with zipfile.ZipFile(path) as package:
        content = ET.fromstring(package.read("content.xml"))
    return list(content.iter(_q("table:table")))


def _only_table(data: TableData, tmp_path: Path) -> ET.Element:
    document = DoclingDocument(name="Table")
    document.add_table(data)
    (sheet,) = _sheets(document, tmp_path / "out.ods")
    return sheet


def _cells(sheet: ET.Element, row: int) -> list[ET.Element]:
    return list(sheet.findall(_q("table:table-row"))[row])


def _value(cell: ET.Element) -> tuple[str | None, str | None]:
    kind = cell.get(_q("office:value-type"))
    if kind == "float":
        return kind, cell.get(_q("office:value"))
    if kind == "date":
        return kind, cell.get(_q("office:date-value"))
    return kind, "".join(cell.itertext())


def test_export_ods_one_sheet_per_table(sample_document: DoclingDocument, tmp_path: Path) -> None:
    """Sheets are named like the Excel ones and the package is a spreadsheet."""
    sample_document.add_table(_table(["Datum", "Kód"], ["22.11.2026", "00123"]))
    destination = tmp_path / "tables.ods"
    sheets = _sheets(sample_document, destination)

    assert [sheet.get(_q("table:name")) for sheet in sheets] == ["Table 1", "Table 2"]
    assert export_ods(sample_document, tmp_path / "again.ods") == 2
    with zipfile.ZipFile(destination) as package:
        assert package.infolist()[0].filename == "mimetype"
        assert package.read("mimetype") == b"application/vnd.oasis.opendocument.spreadsheet"


def test_export_ods_cells_are_typed(tmp_path: Path) -> None:
    """Numbers and dates are real values, the rest stays text; the first row is bold."""
    sheet = _only_table(
        _table(
            ["Položka", "Počet", "Cena", "Datum"],
            ["Sál", "24", "1 234,56", "22.11.2026"],
            ["Kód", "00123", "=1+1", "1,234"],
        ),
        tmp_path,
    )
    head, data, text = (_cells(sheet, row) for row in range(3))

    assert [cell.get(_q("table:style-name")) for cell in head] == ["ceHead"] * 4
    assert [_value(cell) for cell in data] == [
        ("string", "Sál"),
        ("float", "24"),
        ("float", "1234.56"),
        ("date", "2026-11-22"),
    ]
    assert data[3].get(_q("table:style-name")) == "ceDate"
    assert data[1].get(_q("table:style-name")) is None
    # Leading zeros, formulas and ambiguous numbers are never converted.
    assert [_value(cell) for cell in text] == [
        ("string", "Kód"),
        ("string", "00123"),
        ("string", "=1+1"),
        ("string", "1,234"),
    ]
    assert not list(sheet.iter(_q("table:table-cell")))[5].get(_q("table:formula"))


def test_export_ods_keeps_what_a_spreadsheet_would_round_or_misread(tmp_path: Path) -> None:
    """The same limits as Excel: long numbers and very early dates stay as written."""
    sheet = _only_table(
        _table(["a", "b", "c"], ["1234567890123456", "1900-01-01", "2026-03-04"]), tmp_path
    )
    values = [_value(cell) for cell in _cells(sheet, 1)]
    assert values == [
        ("string", "1234567890123456"),
        ("string", "1900-01-01"),
        ("date", date(2026, 3, 4).isoformat()),
    ]


def test_export_ods_merged_cells(tmp_path: Path) -> None:
    """Spans are written once and the covered slots are marked."""
    data = TableData(
        num_rows=3,
        num_cols=2,
        table_cells=[
            _cell("Nadpis", 0, 0, col_span=2),
            _cell("Kategorie", 1, 0, row_span=2),
            _cell("12,5", 1, 1),
            _cell("-7", 2, 1),
        ],
    )
    sheet = _only_table(data, tmp_path)
    rows = [[c.tag.split("}")[1] for c in _cells(sheet, row)] for row in range(3)]
    assert rows == [
        ["table-cell", "covered-table-cell"],
        ["table-cell", "table-cell"],
        ["covered-table-cell", "table-cell"],
    ]
    assert _cells(sheet, 0)[0].get(_q("table:number-columns-spanned")) == "2"
    assert _cells(sheet, 1)[0].get(_q("table:number-rows-spanned")) == "2"
    assert _value(_cells(sheet, 1)[1]) == ("float", "12.5")


def test_export_ods_overlapping_spans_keep_the_last_cell(tmp_path: Path) -> None:
    """Where spans overlap, Docling's last write wins, as in the Excel export."""
    data = TableData(
        num_rows=2,
        num_cols=2,
        table_cells=[
            _cell("Heading", 0, 0, col_span=2),
            _cell("Detail", 0, 1),
            _cell("Other detail", 1, 0, col_span=2),
            _cell("Replacement", 1, 0),
        ],
    )
    sheet = _only_table(data, tmp_path)
    assert [_value(c)[1] for c in _cells(sheet, 0)] == ["Heading", "Detail"]
    assert [_value(c)[1] for c in _cells(sheet, 1)] == ["Replacement", "Other detail"]
    assert not list(sheet.iter(_q("table:covered-table-cell")))


def test_export_ods_columns_are_wide_enough_for_their_content(tmp_path: Path) -> None:
    """A date must not show as ####, and a long text must not stretch past a screen."""
    sheet = _only_table(
        _table(["Datum", "Popis", "Číslo"], ["22.11.2026", "x" * 200, "5"]), tmp_path
    )
    document = DoclingDocument(name="Widths")
    document.add_table(_table(["Datum", "Popis", "Číslo"], ["22.11.2026", "x" * 200, "5"]))
    destination = tmp_path / "widths.ods"
    export_ods(document, destination)
    with zipfile.ZipFile(destination) as package:
        content = ET.fromstring(package.read("content.xml"))
    widths = {
        style.get(_q("style:name")): style.find(_q("style:table-column-properties")).get(
            _q("style:column-width")
        )
        for style in content.iter(_q("style:style"))
        if style.get(_q("style:family")) == "table-column"
    }
    used = [
        column.get(_q("table:style-name")) for column in sheet.findall(_q("table:table-column"))
    ]
    assert [widths[name] for name in used] == ["2.6cm", "9.0cm", "2.3cm"]
    assert all(
        column.get(_q("table:default-cell-style-name")) == "Default"
        for column in sheet.findall(_q("table:table-column"))
    )


def test_export_ods_replaces_characters_xml_cannot_store(tmp_path: Path) -> None:
    """A stray control character from the OCR engine must not corrupt the file."""
    sheet = _only_table(_table(["a\x00b", "c"]), tmp_path)
    assert _value(_cells(sheet, 0)[0]) == ("string", "a b")


def test_export_ods_without_tables_raises(tmp_path: Path) -> None:
    """Like Excel: a document without tables has nothing to put in a spreadsheet."""
    destination = tmp_path / "empty.ods"
    with pytest.raises(NoTablesError):
        export_ods(DoclingDocument(name="No tables"), destination)
    assert not destination.exists()
