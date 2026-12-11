"""Describe a chosen input and draw its preview picture.

This module must not import any user-interface library.
"""

from __future__ import annotations

import base64
import io
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import unquote, urlsplit

from PIL import Image, ImageOps

from .convert import SUPPORTED_SUFFIXES

MAX_SOURCES = 50  # inputs combined into one document
_THUMBNAIL_SIDE = 1600
_JPEG_QUALITY = 85

_TITLE_LENGTH = 120


@dataclass(frozen=True)
class CapturedPage:
    """A page taken over from the built-in browser: its saved HTML, address and title."""

    path: Path
    url: str
    title: str


type Source = Path | Image.Image | str | CapturedPage


@dataclass(frozen=True)
class SourceInfo:
    """What the window shows about the chosen file."""

    name: str
    kind: str
    size: int | None
    width: int | None
    height: int | None
    thumbnail: str
    pasted: bool
    id: str
    url: str | None = None

    def as_dict(self) -> dict[str, object]:
        """Return the fields as a JSON-friendly dictionary."""
        return asdict(self)


def is_supported(path: Path) -> bool:
    """Check whether the file extension is one the app can read."""
    return path.suffix.lower() in SUPPORTED_SUFFIXES


def _data_url(image: Image.Image) -> str:
    """Encode a downscaled copy of an image as a JPEG data URL."""
    picture = ImageOps.exif_transpose(image)
    if picture.has_transparency_data:
        rgba = picture.convert("RGBA")
        picture = Image.new("RGB", rgba.size, "white")
        picture.paste(rgba, mask=rgba.getchannel("A"))
    else:
        picture = picture.convert("RGB")
    picture.thumbnail((_THUMBNAIL_SIDE, _THUMBNAIL_SIDE))
    buffer = io.BytesIO()
    picture.save(buffer, format="JPEG", quality=_JPEG_QUALITY)
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def _pdf_first_page(path: Path) -> str:
    """Render the first PDF page, or return an empty string when it cannot be drawn."""
    try:
        import pypdfium2

        pdf = pypdfium2.PdfDocument(str(path))
        try:
            return _data_url(pdf[0].render(scale=1.5).to_pil())
        finally:
            pdf.close()
    except Exception:  # noqa: BLE001 - an unreadable or protected PDF just has no preview
        return ""


def link_name(url: str) -> str:
    """Show a short, readable address without its query string or fragment."""
    try:
        parts = urlsplit(url)
        label = (parts.hostname or "") + unquote(parts.path).rstrip("/")
    except ValueError:
        label = ""
    label = label or url
    return label if len(label) <= 80 else f"{label[:79]}…"


def link_stem(url: str) -> str:
    """Use the last path segment without its extension, or the host for a home page."""
    from .export_files import safe_stem

    parts = urlsplit(url)
    segment = unquote(parts.path.rstrip("/").rsplit("/", 1)[-1])
    host = safe_stem(parts.hostname or "", "document", drop_extension=False)
    return safe_stem(segment, host)


def describe_source(source: Source, pasted_name: str, source_id: str = "") -> SourceInfo:
    """Read the facts about an input and build its preview.

    Args:
        source: A supported file, a clipboard image, a web address or a captured page.
        pasted_name: Display name for clipboard images.
        source_id: Stable id assigned by the bridge.

    Returns:
        The file name, type, size, pixel size and a preview picture.

    Raises:
        OSError: The file cannot be read.
        ValueError: The image is damaged or too large to open safely.
    """
    if isinstance(source, str):
        return SourceInfo(link_name(source), "LINK", None, None, None, "", False, source_id, source)
    if isinstance(source, CapturedPage):
        name = source.title[:_TITLE_LENGTH] or link_name(source.url)
        return SourceInfo(name, "PAGE", None, None, None, "", False, source_id, source.url)
    if isinstance(source, Image.Image):
        width, height = source.size
        return SourceInfo(
            pasted_name, "PNG", None, width, height, _data_url(source), True, source_id
        )

    size = source.stat().st_size
    if source.suffix.lower() == ".pdf":
        return SourceInfo(
            source.name, "PDF", size, None, None, _pdf_first_page(source), False, source_id
        )
    try:
        with Image.open(source) as image:
            image.load()
            width, height = image.size
            kind = (image.format or source.suffix.lstrip(".")).upper()
            thumbnail = _data_url(image)
    except Image.DecompressionBombError as exc:
        raise ValueError(str(exc)) from exc
    return SourceInfo(source.name, kind, size, width, height, thumbnail, False, source_id)
