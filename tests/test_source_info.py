"""Test describing a chosen input and drawing its preview."""

import base64
import io
from pathlib import Path

import pytest
from PIL import Image

from unscan.source_info import describe_source, is_supported


def _decode(data_url: str) -> Image.Image:
    assert data_url.startswith("data:image/jpeg;base64,")
    return Image.open(io.BytesIO(base64.b64decode(data_url.split(",", 1)[1])))


def test_is_supported_by_suffix() -> None:
    """Accept the image and PDF types in any letter case."""
    assert is_supported(Path("a.PNG")) and is_supported(Path("b.pdf"))
    assert not is_supported(Path("c.docx")) and not is_supported(Path("noext"))


def test_describe_a_png(tmp_path: Path) -> None:
    """Report name, kind, size in bytes, pixel size and a thumbnail."""
    path = tmp_path / "Příliš.png"
    Image.new("RGB", (300, 200), "red").save(path)
    info = describe_source(path, "Pasted")
    assert (info.name, info.kind, info.width, info.height) == ("Příliš.png", "PNG", 300, 200)
    assert info.size == path.stat().st_size and not info.pasted
    assert _decode(info.thumbnail).size == (300, 200)


def test_large_images_get_a_bounded_thumbnail(tmp_path: Path) -> None:
    """Keep the preview small enough to hand to the page."""
    path = tmp_path / "big.png"
    Image.new("RGB", (4000, 2000), "white").save(path)
    info = describe_source(path, "Pasted")
    assert info.width == 4000
    assert max(_decode(info.thumbnail).size) == 1600


def test_transparent_images_get_a_white_background(tmp_path: Path) -> None:
    """A JPEG preview cannot be transparent, so flatten onto white."""
    path = tmp_path / "clear.png"
    Image.new("RGBA", (20, 20), (0, 0, 0, 0)).save(path)
    pixel = _decode(describe_source(path, "Pasted").thumbnail).getpixel((10, 10))
    assert min(pixel) > 240


def test_describe_a_pasted_image() -> None:
    """A clipboard image has the given name and no file size."""
    info = describe_source(Image.new("RGB", (50, 40)), "Pasted screenshot")
    assert (info.name, info.kind, info.size, info.pasted) == (
        "Pasted screenshot",
        "PNG",
        None,
        True,
    )
    assert (info.width, info.height) == (50, 40)


def test_describe_a_pdf_draws_its_first_page(tmp_path: Path) -> None:
    """Render page one; the pixel size of a PDF is unknown."""
    path = tmp_path / "doc.pdf"
    Image.new("RGB", (200, 300), "white").save(path)
    info = describe_source(path, "Pasted")
    assert (info.kind, info.width, info.height) == ("PDF", None, None)
    assert _decode(info.thumbnail).size[0] > 100


def test_a_broken_pdf_has_no_preview_but_is_not_an_error(tmp_path: Path) -> None:
    """The conversion reports unreadable PDFs later; the preview just stays empty."""
    path = tmp_path / "bad.pdf"
    path.write_bytes(b"not a pdf")
    assert describe_source(path, "Pasted").thumbnail == ""


def test_a_broken_image_raises(tmp_path: Path) -> None:
    """Tell the caller that the file cannot be read."""
    path = tmp_path / "bad.png"
    path.write_bytes(b"not an image")
    with pytest.raises(OSError):
        describe_source(path, "Pasted")
