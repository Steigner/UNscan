"""Test saving documents under safe, non-clashing names."""

from pathlib import Path

import pytest
from docling_core.types.doc import DoclingDocument

from unscan import export_files
from unscan.export_files import (
    export_document,
    open_file,
    safe_stem,
    show_in_folder,
    unique_path,
)
from unscan.export_other import NoTablesError
from unscan.settings import OUTPUT_FORMATS


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Tab. 1.5 Počet osob.png", "Tab. 1.5 Počet osob"),
        ('a<b>c:d"e/f\\g|h?i*j.pdf', "a b c d e f g h i j"),
        ("  spaced   out  .png", "spaced out"),
        ("...", "fallback"),
        ("", "fallback"),
        ("x" * 300 + ".png", "x" * 120),
    ],
)
def test_safe_stem(name: str, expected: str) -> None:
    """Drop the extension, reserved characters and surplus spaces; cap the length."""
    assert safe_stem(name, "fallback") == expected


def test_unique_path_counts_up(tmp_path: Path) -> None:
    """Never reuse an existing name."""
    assert unique_path(tmp_path, "scan", "docx") == tmp_path / "scan.docx"
    (tmp_path / "scan.docx").touch()
    assert unique_path(tmp_path, "scan", "docx") == tmp_path / "scan (2).docx"
    (tmp_path / "scan (2).docx").touch()
    assert unique_path(tmp_path, "scan", "docx") == tmp_path / "scan (3).docx"
    assert unique_path(tmp_path, "scan", "txt") == tmp_path / "scan.txt"


@pytest.mark.parametrize("fmt", OUTPUT_FORMATS)
def test_export_document_writes_each_format(
    tmp_path: Path, sample_document: DoclingDocument, fmt: str
) -> None:
    """Create the folder when needed and write a non-empty file with the right extension."""
    folder = tmp_path / "new" / "folder"
    path = export_document(sample_document, folder, "Příliš", fmt)  # type: ignore[arg-type]
    assert path == folder / f"Příliš.{fmt}"
    assert path.stat().st_size > 0
    again = export_document(sample_document, folder, "Příliš", fmt)  # type: ignore[arg-type]
    assert again.name == f"Příliš (2).{fmt}"


@pytest.mark.parametrize("fmt", ["xlsx", "ods"])
def test_export_failure_leaves_no_file(tmp_path: Path, fmt: str) -> None:
    """A spreadsheet without tables fails cleanly and removes any partial file."""
    empty = DoclingDocument(name="Empty")
    with pytest.raises(NoTablesError):
        export_document(empty, tmp_path, "empty", fmt)  # type: ignore[arg-type]
    assert list(tmp_path.iterdir()) == []


def test_safe_stem_keeps_the_dots_of_a_typed_name() -> None:
    """A name typed as a stem is not a file name: "12.5" is not an extension."""
    assert safe_stem("Invoice 12.5", "x", drop_extension=False) == "Invoice 12.5"
    assert safe_stem("Invoice 12.5", "x") == "Invoice 12"


def test_show_in_folder_quotes_the_whole_path_on_windows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Explorer only opens the right folder when the path has its own quotes.

    As a list item, a name such as "scan (4).txt" produced one quoted "/select,C:\\..." argument,
    which Explorer ignored (it opened the Documents folder).
    """
    started: list[object] = []
    monkeypatch.setattr(export_files.sys, "platform", "win32")
    monkeypatch.setattr(export_files.subprocess, "Popen", lambda command: started.append(command))
    path = tmp_path / "data" / "a8dc-954x772 (4).txt"
    show_in_folder(path)
    assert started == [f'explorer /select,"{path}"']


@pytest.mark.parametrize("platform", ["win32", "darwin", "linux"])
def test_open_file_reports_a_missing_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, platform: str
) -> None:
    """Let the caller show a message on every system, without starting any program."""
    monkeypatch.setattr(export_files.sys, "platform", platform)
    monkeypatch.setattr(export_files.subprocess, "Popen", lambda command: pytest.fail("started"))
    with pytest.raises(OSError):
        open_file(tmp_path / "missing.docx")


@pytest.mark.parametrize(("platform", "program"), [("darwin", "open"), ("linux", "xdg-open")])
def test_open_file_starts_the_system_opener(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, platform: str, program: str
) -> None:
    """Hand an existing file to the system's own opener on macOS and Linux."""
    started: list[list[str]] = []
    monkeypatch.setattr(export_files.sys, "platform", platform)
    monkeypatch.setattr(export_files.subprocess, "Popen", lambda command: started.append(command))
    path = tmp_path / "result.docx"
    path.write_bytes(b"x")
    open_file(path)
    assert started == [[program, str(path)]]
