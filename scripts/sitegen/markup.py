"""Small helpers that turn plain texts into safe HTML.

Texts are written as plain text. ``inline`` escapes them and understands three marks:
``**bold**``, `` `Ctrl+V` `` (a key) and ``[words](target)``. A target is a web address,
``@page`` or ``@page#anchor`` (another page of this site) or ``#anchor`` (this page).
"""

from __future__ import annotations

import html
import re
from pathlib import Path

from .config import Page, find_page, relative_url

ICON_DIR = Path(__file__).parent / "icons"
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_KEY = re.compile(r"`(.+?)`")
_LINK = re.compile(r"\[(.+?)\]\((.+?)\)")
_ICON_USE = re.compile(r'href="#i-([a-z0-9-]+)"')


def page_link(page: Page, key: str, anchor: str = "") -> str:
    """Return the address of another page seen from ``page`` (its English page if needed)."""
    target = find_page(key, page.lang) or find_page(key, "en")
    if target is None:
        raise KeyError(f"no page called {key!r}")
    return relative_url(page, target) + anchor


def _link(match: re.Match[str], page: Page) -> str:
    label, target = match.group(1), match.group(2)
    if target.startswith("@"):
        key, _, anchor = target[1:].partition("#")
        return f'<a href="{page_link(page, key, "#" + anchor if anchor else "")}">{label}</a>'
    if target.startswith("#"):
        return f'<a href="{target}">{label}</a>'
    return f'<a href="{target}" rel="noopener">{label}</a>'


def inline(text: str, page: Page) -> str:
    """Escape a text and apply the inline marks.

    Args:
        text: Plain text with optional marks.
        page: The page the text is on, to resolve links to other pages.

    Returns:
        HTML that is safe to place inside an element.
    """
    safe = html.escape(text, quote=False)
    safe = _BOLD.sub(r"<strong>\1</strong>", safe)
    safe = _KEY.sub(r"<kbd>\1</kbd>", safe)
    return _LINK.sub(lambda match: _link(match, page), safe)


def strip_marks(text: str) -> str:
    """Remove the inline marks and keep the words (for data such as JSON-LD)."""
    text = _BOLD.sub(r"\1", text)
    text = _KEY.sub(r"\1", text)
    return _LINK.sub(r"\1", text)


def plain(text: str) -> str:
    """Escape a text for an attribute value or a ``<title>``, removing the inline marks."""
    return html.escape(strip_marks(text), quote=True)


def icon(name: str, size: int = 20, extra: str = "") -> str:
    """Return an inline icon that points into the page's SVG sprite."""
    classes = f"i{(' ' + extra) if extra else ''}"
    return (
        f'<svg class="{classes}" width="{size}" height="{size}" aria-hidden="true" '
        f'focusable="false"><use href="#i-{name}"/></svg>'
    )


def sprite(body: str) -> str:
    """Return the hidden SVG sprite holding every icon that ``body`` uses."""
    names = sorted(set(_ICON_USE.findall(body)))
    symbols = []
    for name in names:
        source = (ICON_DIR / f"{name}.svg").read_text(encoding="utf-8")
        inner = source[source.index(">") + 1 : source.rindex("</svg>")]
        symbols.append(f'<symbol id="i-{name}" viewBox="0 0 32 32">{inner}</symbol>')
    return f'<svg class="sprite" width="0" height="0" aria-hidden="true">{"".join(symbols)}</svg>'
