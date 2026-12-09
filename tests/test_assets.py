"""Verify the packaged application icon and the pictures of the web interface."""

from pathlib import Path
from xml.etree import ElementTree

import pytest
from PIL import IcoImagePlugin, Image

from scripts.icon_art import svg_text

PACKAGE = Path(__file__).resolve().parents[1] / "src" / "unscan"
ASSETS = PACKAGE / "assets"
WEB_IMAGES = PACKAGE / "web" / "img"
NOTO_IMAGES = (("hare.png", "1f407"), ("turtle.png", "1f422"), ("coffee.png", "2615"))


def test_icon_png_size() -> None:
    """Check the full-resolution icon and its transparency."""
    with Image.open(ASSETS / "icon.png", formats=["PNG"]) as icon:
        assert icon.size == (1024, 1024)
        assert icon.mode == "RGBA"
        assert icon.getpixel((0, 0))[3] == 0


def test_ico_has_all_sizes() -> None:
    """Check that the Windows icon contains each requested frame."""
    with Image.open(ASSETS / "icon.ico", formats=["ICO"]) as icon:
        assert isinstance(icon, IcoImagePlugin.IcoImageFile)
        sizes = {(size, size) for size in (16, 24, 32, 48, 64, 128, 256)}
        assert icon.ico.sizes() == sizes
        for size in sizes:
            assert icon.ico.getimage(size).size == size


def test_icns_exists() -> None:
    """Check that Pillow can decode the macOS icon."""
    with Image.open(ASSETS / "icon.icns", formats=["ICNS"]) as icon:
        icon.load()
        assert icon.size == (1024, 1024)


def test_svg_logo_is_a_well_formed_square_on_the_carbon_grid() -> None:
    """Check the SVG favicon."""
    root = ElementTree.parse(WEB_IMAGES / "icon.svg").getroot()
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    assert root.get("viewBox") == "0 0 32 32"
    assert len(list(root)) >= 5


def test_svg_logo_is_what_the_icon_script_draws() -> None:
    """Keep the committed SVG and the generator (which also draws the .ico) in step."""
    assert (WEB_IMAGES / "icon.svg").read_text(encoding="utf-8") == svg_text()


@pytest.mark.parametrize("filename", [name for name, _ in NOTO_IMAGES])
def test_noto_images_are_128_rgba(filename: str) -> None:
    """Check the dimensions and transparency of each Noto illustration."""
    with Image.open(WEB_IMAGES / filename, formats=["PNG"]) as illustration:
        assert illustration.size == (128, 128)
        assert illustration.mode == "RGBA"
        alpha = illustration.getchannel("A")
        assert alpha.getextrema() == (0, 255)
        assert all(alpha.getpixel(point) == 0 for point in ((0, 0), (127, 0), (0, 127), (127, 127)))


def test_notice_lists_third_party_art() -> None:
    """Check attribution, licensing, and a direct source for each image."""
    notice = (ASSETS / "NOTICE.md").read_text(encoding="utf-8")
    assert "Noto Emoji" in notice
    assert "Apache-2.0" in notice
    for filename, codepoint in NOTO_IMAGES:
        assert any(
            filename in line
            and "https://raw.githubusercontent.com/googlefonts/noto-emoji/" in line
            and f"/emoji_u{codepoint}.png" in line
            for line in notice.splitlines()
        )


def test_noto_images_carry_change_notice() -> None:
    """Each modified Noto Emoji PNG names its source, licence and our change."""
    for filename, codepoint in NOTO_IMAGES:
        with Image.open(WEB_IMAGES / filename, formats=["PNG"]) as illustration:
            text = illustration.text
        assert f"/emoji_u{codepoint}.png" in text["Source"]
        assert "Apache-2.0" in text["License"]
        assert "Modified by UNscan" in text["Comment"]
