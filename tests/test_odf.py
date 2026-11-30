"""Exercise the shared OpenDocument pieces: text, escaping and the zip package."""

import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from unscan.odf import NAMESPACES, add_text, document_root, node, write_package, xml_safe

TEXT = "{" + NAMESPACES["text"] + "}"


def _paragraph(text: str) -> ET.Element:
    paragraph = node(None, "text:p")
    add_text(paragraph, text)
    return paragraph


def _shape(paragraph: ET.Element) -> list[str]:
    """Describe a paragraph as a list: its text pieces and the special elements between them."""
    pieces = [paragraph.text or ""]
    for child in paragraph:
        name = child.tag.removeprefix(TEXT)
        count = child.get(TEXT + "c")
        pieces.append(f"<{name} {count}>" if count else f"<{name}>")
        pieces.append(child.tail or "")
    return [piece for piece in pieces if piece]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("plain text", ["plain text"]),
        ("two  spaces", ["two ", "<s 1>", "spaces"]),
        ("four    spaces", ["four ", "<s 3>", "spaces"]),
        ("  leading", ["<s 2>", "leading"]),
        (" one", ["<s 1>", "one"]),
        ("line\nbreak", ["line", "<line-break>", "break"]),
        ("windows\r\nbreak", ["windows", "<line-break>", "break"]),
        ("tab\there", ["tab", "<tab>", "here"]),
        ("after break\n  indented", ["after break", "<line-break>", "<s 2>", "indented"]),
        ('a & b <c> "d"', ['a & b <c> "d"']),
        ("", []),
    ],
)
def test_add_text_keeps_every_space_and_line_break(text: str, expected: list[str]) -> None:
    """OpenDocument collapses white space, so runs of it become elements."""
    assert _shape(_paragraph(text)) == expected


def test_add_text_replaces_characters_xml_cannot_store() -> None:
    """A control character in OCR text must not make the whole file unreadable."""
    paragraph = _paragraph("a\x00b\x0bc" + chr(0xFFFE) + "d")
    assert paragraph.text == "a b c d"
    assert xml_safe("tab\tand\nnewline stay") == "tab\tand\nnewline stay"
    ET.fromstring(ET.tostring(paragraph))  # is well-formed


def test_write_package_puts_the_type_first_and_lists_every_file(tmp_path: Path) -> None:
    """Programs recognise the file by its first entry, and the manifest must name the pictures."""
    path = tmp_path / "file.odt"
    content = document_root("office:document-content")
    styles = document_root("office:document-styles")
    write_package(
        path, "application/vnd.oasis.opendocument.text", content, styles, {"Pictures/a.png": b"png"}
    )

    with zipfile.ZipFile(path) as package:
        first = package.infolist()[0]
        assert first.filename == "mimetype"
        assert first.compress_type == zipfile.ZIP_STORED
        assert package.read("mimetype") == b"application/vnd.oasis.opendocument.text"
        assert package.read("Pictures/a.png") == b"png"
        manifest = ET.fromstring(package.read("META-INF/manifest.xml"))
        entries = {entry.get("{" + NAMESPACES["manifest"] + "}full-path") for entry in manifest}
        assert entries == {"/", "content.xml", "styles.xml", "meta.xml", "Pictures/a.png"}
        for name in ("content.xml", "styles.xml", "meta.xml"):
            ET.fromstring(package.read(name))
