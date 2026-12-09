"""Shared pieces of the OpenDocument writers (``.odt`` text, ``.ods`` spreadsheet).

It builds XML elements, turns OCR text into valid OpenDocument text and packs the zip file.
It must not import any user-interface library.
"""

from __future__ import annotations

import re
import zipfile
from typing import TYPE_CHECKING
from xml.etree import ElementTree as ET

if TYPE_CHECKING:
    from pathlib import Path

NAMESPACES = {
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "style": "urn:oasis:names:tc:opendocument:xmlns:style:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "draw": "urn:oasis:names:tc:opendocument:xmlns:drawing:1.0",
    "fo": "urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0",
    "svg": "urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0",
    "number": "urn:oasis:names:tc:opendocument:xmlns:datastyle:1.0",
    "meta": "urn:oasis:names:tc:opendocument:xmlns:meta:1.0",
    "manifest": "urn:oasis:names:tc:opendocument:xmlns:manifest:1.0",
    "xlink": "http://www.w3.org/1999/xlink",
}
VERSION = "1.2"
GENERATOR = "UNscan"
FORMULA_TYPE = "application/vnd.oasis.opendocument.formula"

_WHITESPACE = re.compile(r"\n|\t| +")
# Characters XML 1.0 cannot store.
_XML_ILLEGAL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")

for _prefix, _uri in NAMESPACES.items():
    ET.register_namespace(_prefix, _uri)


def xml_safe(text: str) -> str:
    """Replace the characters that XML cannot store with a space."""
    return _XML_ILLEGAL.sub(" ", text)


def node(
    parent: ET.Element | None, tag: str, attributes: dict[str, str] | None = None
) -> ET.Element:
    """Create an element, add it to ``parent`` and return it.

    Args:
        parent: Element to append to, or None for a free-standing element.
        tag: Name with its prefix, such as ``text:p``.
        attributes: Attribute names (with prefix) and values.
    """
    prefix, local = tag.split(":")
    element = ET.Element(f"{{{NAMESPACES[prefix]}}}{local}")
    for key, value in (attributes or {}).items():
        attribute_prefix, attribute = key.split(":")
        element.set(f"{{{NAMESPACES[attribute_prefix]}}}{attribute}", value)
    if parent is not None:
        parent.append(element)
    return element


def add_text(parent: ET.Element, text: str) -> None:
    """Add text to a paragraph or span the way OpenDocument wants it.

    OpenDocument collapses runs of spaces and ignores line breaks, so each of those becomes
    its own element.
    """
    text = xml_safe(text.replace("\r\n", "\n").replace("\r", "\n"))
    position = 0
    for match in _WHITESPACE.finditer(text):
        _append(parent, text[position : match.start()])
        token = match.group()
        if token == "\n":
            node(parent, "text:line-break")
        elif token == "\t":
            node(parent, "text:tab")
        else:
            count = len(token)
            if parent[-1].tail if len(parent) else parent.text:  # only a space after text stays
                _append(parent, " ")
                count -= 1
            if count:
                node(parent, "text:s", {"text:c": str(count)})
        position = match.end()
    _append(parent, text[position:])


def _append(parent: ET.Element, text: str) -> None:
    if not text:
        return
    if len(parent):
        parent[-1].tail = (parent[-1].tail or "") + text
    else:
        parent.text = (parent.text or "") + text


def document_root(kind: str) -> ET.Element:
    """Create the root of a content or styles file, such as ``office:document-content``."""
    return node(None, kind, {"office:version": VERSION})


def write_package(
    path: Path,
    mime_type: str,
    content: ET.Element,
    styles: ET.Element,
    pictures: dict[str, bytes] | None = None,
    formulas: dict[str, bytes] | None = None,
) -> None:
    """Write an OpenDocument file.

    Args:
        path: Destination file.
        mime_type: The document type, which also names it for the system.
        content: The ``office:document-content`` element.
        styles: The ``office:document-styles`` element.
        pictures: File name inside the package (``Pictures/image1.png``) and its PNG bytes.
        formulas: Folder of a formula object inside the package (``Object 1``) and its MathML.
    """
    pictures = pictures or {}
    formulas = {f"{name}/content.xml": data for name, data in (formulas or {}).items()}
    meta = document_root("office:document-meta")
    node(node(meta, "office:meta"), "meta:generator").text = GENERATOR
    manifest = node(None, "manifest:manifest", {"manifest:version": VERSION})
    node(
        manifest,
        "manifest:file-entry",
        {"manifest:full-path": "/", "manifest:version": VERSION, "manifest:media-type": mime_type},
    )
    files = {"content.xml": content, "styles.xml": styles, "meta.xml": meta}
    for name in files:
        entry = {"manifest:full-path": name, "manifest:media-type": "text/xml"}
        node(manifest, "manifest:file-entry", entry)
    for name in pictures:
        entry = {"manifest:full-path": name, "manifest:media-type": "image/png"}
        node(manifest, "manifest:file-entry", entry)
    for name in formulas:  # each object is a small formula document in its own folder
        folder = {
            "manifest:full-path": name.removesuffix("content.xml"),
            "manifest:version": VERSION,
            "manifest:media-type": FORMULA_TYPE,
        }
        node(manifest, "manifest:file-entry", folder)
        entry = {"manifest:full-path": name, "manifest:media-type": "text/xml"}
        node(manifest, "manifest:file-entry", entry)

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as package:
        # The format requires the type first and uncompressed, so file managers can sniff it.
        package.writestr(zipfile.ZipInfo("mimetype"), mime_type, compress_type=zipfile.ZIP_STORED)
        package.writestr("META-INF/manifest.xml", _xml_bytes(manifest))
        for name, element in files.items():
            package.writestr(name, _xml_bytes(element))
        for name, data in pictures.items():
            package.writestr(name, data, compress_type=zipfile.ZIP_STORED)  # PNG is compressed
        for name, data in formulas.items():
            package.writestr(name, data)


def _xml_bytes(element: ET.Element) -> bytes:
    return ET.tostring(element, encoding="utf-8", xml_declaration=True)
