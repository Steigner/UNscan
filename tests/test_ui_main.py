"""Test window sizing and that the shipped web files hang together."""

import re
from pathlib import Path

import pytest

from unscan import SUPPORT_EMBED_URL
from unscan.ui_main import MIN_SIZE, WEB_DIR, initial_window, system_is_dark, window_is_dark


@pytest.mark.parametrize(
    ("screen", "expected_size"),
    [
        ((1366, 768), (1000, 648)),  # small laptop: the minimum width, room kept for the taskbar
        ((1536, 864), (1075, 720)),  # Full HD at 125 %
        ((1920, 1080), (1344, 864)),  # Full HD at 100 %
        ((2560, 1440), (1792, 1152)),  # QHD or 4K at 150 %
        ((3840, 2160), (2000, 1300)),  # 4K at 100 %: capped, the page scales instead
    ],
)
def test_initial_window_fits_every_screen(
    screen: tuple[int, int], expected_size: tuple[int, int]
) -> None:
    """Pick a size that is never below the minimum and always on the screen."""
    width, height, x, y = initial_window(*screen)
    assert (width, height) == expected_size
    assert width >= MIN_SIZE[0] and height >= MIN_SIZE[1]
    assert x >= 0 and y >= 0 and x + width <= screen[0] and y + height + 32 <= screen[1]


def test_tiny_screens_still_get_a_usable_window() -> None:
    """Fall back to the minimum size instead of a smaller one."""
    width, height, _, _ = initial_window(800, 600)
    assert (width, height) == (800, 560)


def test_system_theme_probe_never_raises() -> None:
    """The check only decides the first background colour."""
    assert isinstance(system_is_dark(), bool)


def test_chosen_theme_decides_the_first_background() -> None:
    """The user's choice wins over the system; only "system" asks the system."""
    assert window_is_dark("dark") is True
    assert window_is_dark("light") is False
    assert window_is_dark("system") is system_is_dark()


def test_index_html_links_existing_files() -> None:
    """Every stylesheet and script the page names must ship."""
    html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    links = re.findall(r'(?:href|src)="([^"#]+)"', html)
    assert len(links) >= 12
    for link in links:
        assert (WEB_DIR / link).is_file(), link


def test_stylesheets_and_scripts_reference_existing_files() -> None:
    """Fonts in the CSS and pictures in the scripts must ship, and none may leave the web folder."""
    for css in (WEB_DIR / "css").glob("*.css"):
        for url in re.findall(r"url\('([^']+)'\)", css.read_text(encoding="utf-8")):
            assert (css.parent / url).resolve().is_file(), (css.name, url)
    for script in (WEB_DIR / "js").glob("*.js"):
        for image in re.findall(r"'(img/[\w.-]+)'", script.read_text(encoding="utf-8")):
            assert (WEB_DIR / image).is_file(), (script.name, image)


def test_page_has_no_inline_scripts_or_styles() -> None:
    """The content security policy forbids them; keep the page compatible."""
    html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    assert "script-src 'self'" in html and "style-src 'self'" in html
    assert not re.search(r"<script(?![^>]*\bsrc=)", html)
    assert " style=" not in html and "<style" not in html


def test_page_may_only_frame_ko_fi() -> None:
    """The Support pop-up is the one place the page reaches the web; keep it to ko-fi.com."""
    html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    assert "frame-src https://ko-fi.com;" in html
    assert "connect-src" not in html and "default-src 'none'" in html
    assert SUPPORT_EMBED_URL.startswith("https://ko-fi.com/")


def test_font_licence_ships_with_the_fonts() -> None:
    """The SIL Open Font License must travel with the bundled IBM Plex."""
    assert "SIL OPEN FONT LICENSE" in Path(WEB_DIR / "fonts" / "OFL.txt").read_text(
        encoding="utf-8"
    )
