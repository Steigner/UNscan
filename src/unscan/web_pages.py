"""Extract main content and inline verified pictures from a downloaded HTML page."""

from __future__ import annotations

import re
from base64 import b64decode, b64encode
from html import escape
from io import BytesIO
from threading import Event
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup, Tag
from docling.backend.utils.table_spans import MAX_COLSPAN, MAX_ROWSPAN, table_width
from PIL import Image

from . import links
from .convert import ConversionCancelled, ConversionError
from .links import PICTURE_LIMIT, Fetched, PictureBudget

_CHROME = (
    "script, style, noscript, template, iframe, form, button, input, select, textarea, nav, "
    'aside:not([role="doc-footnote"], [role="doc-endnotes"], [role="doc-note"], '
    ':has(> [role="doc-footnote"])), '
    "head, title, [hidden], "
    '[role="navigation"], [role="banner"]:not(header), [role="contentinfo"], '
    '[role="complementary"], [role="search"]'
)
_PAGE_PARTS = "header, footer"
_HEADER_CONTENT = ["h1", "h2", "h3", "h4", "h5", "h6", "p", "figure", "time", "address"]
_HEADER_CHROME = '[role="menu"], [role="menubar"], [class*="share"], [class*="social"]'
_MAX_IMAGES = 40
_PICTURE_PIXEL_LIMIT = 40_000_000
_TABLE_CELL_LIMIT = 250_000
_IMAGE_FORMATS = ("PNG", "JPEG", "GIF", "WEBP")
_PLACEHOLDER_NAME = re.compile(r"(?:placeholder|spacer|transparent|blank|1x1)\.(?:gif|png|svg)")
_REFRESH_CONTENT = re.compile(
    r"\s*([0-9]+(?:\.[0-9]+)?)\s*[;,]\s*url\s*=\s*(.+)", re.IGNORECASE | re.DOTALL
)


def refresh_address(fetched: Fetched) -> str:
    """Find the destination of a quick HTML refresh.

    Args:
        fetched: The downloaded HTML and its response metadata.

    Returns:
        The absolute HTTP(S) destination of a refresh within five seconds,
        or an empty string if no such refresh changes the address.
    """
    with fetched.path.open("rb") as page:
        head = page.read(64 * 1024)
    soup = BeautifulSoup(head, "html.parser", from_encoding=fetched.charset)
    base = fetched.final_url
    for meta in soup.select('meta[http-equiv="refresh" i]'):
        content = str(meta.get("content", "")).strip()
        match = _REFRESH_CONTENT.fullmatch(content)
        if match is None or float(match[1]) > 5:
            continue
        target = match[2]
        if target.startswith(("'", '"')):
            target, closing_quote, _ = target[1:].partition(target[0])
            if not closing_quote:
                continue
        try:
            address = urljoin(base, target.strip())
        except ValueError:
            continue
        if links.is_web_url(address) and address.split("#", 1)[0] != base.split("#", 1)[0]:
            return address
    return ""


def _is_content(tag: Tag) -> bool:
    """Whether a tag is the main content or an article."""
    return tag.name in ("main", "article") or tag.get("role") == "main"


def _text_length(tag: Tag) -> int:
    return len(tag.get_text(" ", strip=True))


def _unwrap_page_forms(soup: BeautifulSoup) -> None:
    body_length = _text_length(soup.body or soup)
    for form in soup.find_all("form"):
        if form.find(_is_content) or (body_length and 3 * _text_length(form) >= 2 * body_length):
            form.unwrap()


def _link_share(tag: Tag) -> float:
    text = _text_length(tag)
    return sum(_text_length(link) for link in tag.find_all("a")) / text if text else 1.0


def _reveal_tab_panels(soup: BeautifulSoup) -> None:
    for panel in soup.select('[role="tabpanel"]'):
        # Tabs of links ("most read", "latest") are site chrome; instructions are mostly text.
        if panel.find_parent(_is_content) is None or _link_share(panel) >= 0.5:
            continue
        panel.attrs.pop("hidden", None)
        panel.attrs.pop("aria-hidden", None)
        # The tab controls can be removed as chrome after their labels have been read.
        label = (
            " ".join(
                tab.get_text(" ", strip=True)
                for label_id in str(panel.get("aria-labelledby", "")).split()
                if (tab := soup.find(id=label_id)) is not None
            ).strip()
            or str(panel.get("aria-label", "")).strip()
        )
        if label:
            paragraph = soup.new_tag("p")
            bold = soup.new_tag("strong", string=label)
            paragraph.append(bold)
            panel.insert(0, paragraph)


def _keep_header_content(header: Tag) -> None:
    for widget in header.select(_HEADER_CHROME):
        if not widget.decomposed:
            widget.decompose()
    # Extracting an outer element keeps all of its descendants in place.
    kept = [
        part.extract()
        for part in header.find_all(_HEADER_CONTENT)
        if any(parent is header for parent in part.parents)
    ]
    header.replace_with(*kept)


def _clean_page_parts(soup: BeautifulSoup) -> Tag | None:
    """Strip page furniture, saving a lone heading from a page-level header."""
    heading = None
    for tag in soup.select(_PAGE_PARTS):
        if tag.decomposed:
            continue
        if tag.find_parent(_is_content) is None:
            if tag.name == "header" and heading is None:
                headings = tag.find_all("h1", limit=2)
                if len(headings) == 1:
                    heading = headings[0].extract()
            tag.decompose()
        elif tag.get("role") == "banner":
            tag.decompose()
        elif tag.name == "header":
            _keep_header_content(tag)
        else:
            # Docling excludes footer furniture from the default exports.
            tag.name = "div"
    return heading


def _article(soup: BeautifulSoup) -> Tag:
    content = soup.find("main") or soup.find(attrs={"role": "main"}) or soup.body or soup
    articles = content.find_all("article", limit=2)
    # A single article with two thirds of the text is the story itself: GitHub shows a README this
    # way inside a <main> full of commit details. A smaller one is a teaser or a reader's comment.
    if len(articles) == 1 and 3 * _text_length(articles[0]) >= 2 * _text_length(content):
        return articles[0]
    return content


def _table_rows(table: Tag) -> list[Tag]:
    # Docling puts footer rows last and excludes nested tables from the parent grid.
    parts = table.find_all(["tr", "thead", "tbody"], recursive=False)
    parts.extend(table.find_all("tfoot", recursive=False))
    rows = []
    for part in parts:
        if part.name == "tr":
            rows.append(part)
        else:
            rows.extend(part.find_all("tr", recursive=False))
    return rows


def _clamp_span(cell: Tag, name: str, limit: int) -> int:
    if not cell.has_attr(name):
        return 1
    match = re.match(r"[0-9]+", str(cell[name]).lstrip())
    digits = match[0].lstrip("0") if match else ""
    # Avoid converting an arbitrarily long number to an integer.
    span = limit if len(digits) > len(str(limit)) else min(limit, int(digits or "1"))
    cell[name] = str(span)
    return span


def _bound_tables(article: Tag) -> None:
    for table in article.find_all("table"):
        rows = _table_rows(table)
        spans = [
            [
                (
                    _clamp_span(cell, "colspan", MAX_COLSPAN),
                    _clamp_span(cell, "rowspan", min(MAX_ROWSPAN, len(rows) - index)),
                )
                for cell in row.find_all(["td", "th"], recursive=False)
            ]
            for index, row in enumerate(rows)
        ]
        column_limit = _TABLE_CELL_LIMIT // max(1, len(rows))
        # Bound the work of measuring the full width, including shifts caused by rowspans.
        widest_row = max((sum(cols for cols, _ in row) for row in spans), default=0)
        if widest_row > column_limit or table_width(spans) > column_limit:
            raise ConversionError(
                "error.link_too_big", f"An HTML table exceeds {_TABLE_CELL_LIMIT:,} expanded cells."
            )


def _tiny(value: object) -> bool:
    pixels = str(value).strip().lower().removesuffix("px").strip()
    try:
        return float(pixels) < 48
    except ValueError:
        return False


def _picture_bytes(
    address: str, fetched: Fetched, cancel: Event | None, budget: PictureBudget
) -> bytes:
    if address.lower().startswith("data:"):
        header, _, payload = address.partition(",")
        limit = min(PICTURE_LIMIT, budget.remaining)
        if not header.lower().endswith(";base64") or len(payload) > 4 * ((limit + 2) // 3):
            return b""
        data = b64decode(payload, validate=True)
        budget.remaining = max(0, budget.remaining - len(data))
        return data if len(data) <= limit else b""
    image = links.fetch(
        address, fetched.path.parent, cancel, pictures=budget, allow_private=fetched.allow_private
    )
    try:
        return image.path.read_bytes()
    finally:
        image.path.unlink(missing_ok=True)


def _inline_picture(
    address: str, fetched: Fetched, cancel: Event | None, budget: PictureBudget
) -> str:
    try:
        data = _picture_bytes(address, fetched, cancel, budget)
        if not data:
            return ""
        with Image.open(BytesIO(data), formats=_IMAGE_FORMATS) as picture:
            image_format = picture.format
            assert image_format is not None
            pixels = picture.width * picture.height
            if pixels > min(_PICTURE_PIXEL_LIMIT, budget.remaining_pixels):
                return ""
            picture.load()
    except (ConversionError, OSError, ValueError, Image.DecompressionBombError):
        return ""
    encoded = b64encode(data).decode("ascii")
    budget.remaining_pixels -= pixels
    return f"data:image/{image_format.lower()};base64,{encoded}"


def _page_base(soup: BeautifulSoup, url: str) -> str:
    base = soup.find("base", href=True)
    if base is not None:
        try:
            address = urljoin(url, str(base["href"]).strip())
        except ValueError:
            return url
        if links.is_web_url(address):
            return address
    return url


def _absolute_links(article: Tag, base: str) -> None:
    # Docling resolves a relative link against the temporary file, which would leave a path on
    # the user's disk in the document (even for mailto:). Other links keep only their text.
    for link in article.find_all("a", href=True):
        href = str(link["href"]).strip()
        if href.startswith("#"):
            continue
        try:
            address = urljoin(base, href)
        except ValueError:
            address = ""
        if links.is_web_url(address):
            link["href"] = address
        else:
            del link["href"]


def _image_address(base: str, src: str) -> str:
    try:
        address = urljoin(base, src) if src else ""
    except ValueError:
        return ""
    return address if address.lower().startswith("data:") or links.is_web_url(address) else ""


def _placeholder(address: str) -> bool:
    if address.lower().startswith("data:"):
        return len(address) < 1024
    return bool(_PLACEHOLDER_NAME.fullmatch(urlsplit(address).path.rsplit("/", 1)[-1].lower()))


def _image_source(image: Tag, base: str) -> str:
    src = _image_address(base, str(image.get("src") or "").strip())
    if src and not _placeholder(src):
        return src
    for attr in ("data-src", "data-lazy-src", "data-original"):
        address = _image_address(base, str(image.get(attr) or "").strip())
        if address:
            return address
    for attr in ("srcset", "data-srcset"):
        candidates = str(image.get(attr) or "").split(maxsplit=1)
        if candidates:
            first = candidates[0]
            if not first.lower().startswith("data:"):
                first = first.partition(",")[0]
            address = _image_address(base, first.rstrip(","))
            if address:
                return address
    # Small inline images can be real pictures when there is no replacement.
    return src


def _prepare_images(article: Tag, base: str, fetched: Fetched, cancel: Event | None) -> None:
    budget = PictureBudget()
    attempts = 0
    for image in article.find_all("img"):
        if cancel is not None and cancel.is_set():
            raise ConversionCancelled
        if attempts == _MAX_IMAGES or not budget.remaining:
            image.decompose()
            continue
        if _tiny(image.get("width")) or _tiny(image.get("height")):
            image.decompose()
            continue
        address = _image_source(image, base)
        inlined = ""
        if address:
            attempts += 1
            inlined = _inline_picture(address, fetched, cancel, budget)
        if inlined:
            image.attrs = {"src": inlined, "alt": image.get("alt", "")}
        else:
            image.decompose()


def clean_page(fetched: Fetched, cancel: Event | None = None) -> str:
    """Replace the temporary HTML with main content, returning the page title."""
    raw = fetched.path.read_bytes()
    soup = BeautifulSoup(raw, "html.parser", from_encoding=fetched.charset)
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    base = _page_base(soup, fetched.final_url)
    _unwrap_page_forms(soup)
    _reveal_tab_panels(soup)
    for tag in soup.select(_CHROME):
        if not tag.decomposed:
            tag.decompose()
    heading = _clean_page_parts(soup)
    article = _article(soup)
    if heading is not None and article.find("h1") is None:
        article.insert(0, heading)
    _bound_tables(article)
    _absolute_links(article, base)
    _prepare_images(article, base, fetched, cancel)
    fetched.path.write_text(
        '<!doctype html><html><head><meta charset="utf-8">'
        f"<title>{escape(title)}</title></head><body>{article.decode_contents()}</body></html>",
        encoding="utf-8",
    )
    return title
