"""Prepare local inputs and convert them to structured Docling documents."""

from __future__ import annotations

import re
import threading
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from typing import TYPE_CHECKING, Literal

from PIL import Image, ImageOps

from .extra_models import read_snapshot
from .models import enable_offline_mode, models_ready
from .ocr_engines import is_ocr_engine
from .pipelines import (
    cancel_scope,
    hare_converter,
    ocr_engine_converter,
    page_vlm_converter,
    turtle_converter,
)
from .settings import SPEEDS, Language, app_dirs

if TYPE_CHECKING:
    from docling.datamodel.progress import ConversionProgressEvent
    from docling.document_converter import DocumentConverter
    from docling_core.types.doc import DoclingDocument

SUPPORTED_SUFFIXES: frozenset[str] = frozenset({".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf"})


class ConversionError(Exception):
    """A conversion failure with a user-facing text key and diagnostic details."""

    def __init__(self, text_key: str, details: str = "") -> None:
        """Store the localized message key and the diagnostic details."""
        self.text_key = text_key
        self.details = details
        super().__init__(details or text_key)


class ConversionCancelled(Exception):
    """The caller's cancel request stopped the conversion; the partial work is discarded."""


@dataclass(frozen=True)
class Progress:
    """A conversion stage and the page position when available."""

    stage: Literal["loading_models", "converting"]
    page: int | None = None
    total_pages: int | None = None


def _write_png(image: Image.Image, temp_dir: Path) -> Path:
    oriented = ImageOps.exif_transpose(image)
    if oriented.has_transparency_data:
        transparent = oriented.convert("RGBA")
        rgb = Image.new("RGB", transparent.size, "white")
        rgb.paste(transparent, mask=transparent.getchannel("A"))
    else:
        rgb = oriented.convert("RGB")
    with NamedTemporaryFile(suffix=".png", dir=temp_dir, delete=False) as output:
        rgb.save(output, format="PNG")
        return Path(output.name)


def prepare_input(source: Path | Image.Image, temp_dir: Path) -> Path:
    """Validate a local input and normalize images that need a temporary RGB PNG.

    Args:
        source: Supported file path or clipboard image.
        temp_dir: Directory that will hold any normalized PNG.

    Returns:
        The original path for PDFs and compatible images, or the temporary PNG.

    Raises:
        ConversionError: The suffix is unsupported or the input cannot be read.
    """
    try:
        if isinstance(source, Image.Image):
            return _write_png(source, temp_dir)

        suffix = source.suffix.lower()
        if suffix not in SUPPORTED_SUFFIXES:
            raise ConversionError("error.unsupported", str(source))
        if suffix == ".pdf":
            with source.open("rb") as pdf:
                if b"%PDF-" not in pdf.read(1024):
                    raise ConversionError("error.unreadable", str(source))
            return source

        with Image.open(source) as image:
            image.load()
            if (
                image.mode == "RGB"
                and not image.has_transparency_data
                and suffix in {".png", ".jpg", ".jpeg"}
                and image.getexif().get(274, 1) == 1
            ):
                return source
            return _write_png(image, temp_dir)
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise ConversionError("error.unreadable", str(exc)) from exc


def remove_repeated_headers(document: DoclingDocument) -> DoclingDocument:
    """Remove headers and footers recurring on a strict majority of document pages.

    Page numbers do not affect the match. Retained headers and footers stay in
    reading order and remain visible to the default Docling serializers.

    Args:
        document: The converted document; it is modified in place.

    Returns:
        The same document without the repeated headers and footers.
    """
    from docling_core.types.doc import ContentLayer, DocItemLabel, TextItem

    pages_by_text: dict[tuple[DocItemLabel, str], set[int]] = defaultdict(set)
    matches: list[tuple[TextItem, tuple[DocItemLabel, str]]] = []
    for item in document.texts:
        if item.label not in {DocItemLabel.PAGE_HEADER, DocItemLabel.PAGE_FOOTER}:
            continue
        if item.content_layer == ContentLayer.FURNITURE:
            item.content_layer = ContentLayer.BODY
        pages = {prov.page_no for prov in item.prov} & document.pages.keys()
        if pages:
            key = (item.label, " ".join(re.sub(r"\d+", "", item.text).split()))
            pages_by_text[key].update(pages)
            if not item.children:
                matches.append((item, key))

    if len(document.pages) > 1:
        document.delete_items(
            node_items=[
                item for item, key in matches if 2 * len(pages_by_text[key]) > len(document.pages)
            ]
        )
    return document


def _convert_document(
    converter: DocumentConverter,
    path: Path,
    on_progress: Callable[[Progress], None] | None,
    cancel: threading.Event | None = None,
) -> DoclingDocument:
    from docling.datamodel.base_models import ConversionStatus
    from docling.datamodel.progress import (
        ConversionPhase,
        PageCompletedProgress,
        PhaseStartedProgress,
    )

    def report(event: ConversionProgressEvent) -> None:
        if on_progress is None:
            return
        if isinstance(event, PhaseStartedProgress) and event.phase == ConversionPhase.BUILD:
            on_progress(Progress("converting"))
        elif isinstance(event, PageCompletedProgress):
            on_progress(Progress("converting", event.completed_pages, event.total_pages))

    result = converter.convert(path, raises_on_error=False, progress_callback=report)
    if cancel is not None and cancel.is_set():
        # The pipelines fail their remaining pages after a request, so the result is partial.
        raise ConversionCancelled
    if result.status != ConversionStatus.SUCCESS:
        key = "error.generic" if result.input.valid else "error.unreadable"
        details = "\n".join(error.error_message for error in result.errors)
        raise ConversionError(key, details or f"{path}: {result.status.value}")
    return result.document


def _converter_for(model: str, engine: str, language: Language, root: Path) -> DocumentConverter:
    """Return the Docling converter for a model; ``engine`` is only used by extra models."""
    if model == "hare":
        return hare_converter(root, language)
    if model == "turtle":
        return turtle_converter(root)
    if is_ocr_engine(engine):
        return ocr_engine_converter(root, language, engine)
    return page_vlm_converter(root, model, engine)


def convert(
    source: Path | Image.Image,
    model: str,
    language: Language,
    on_progress: Callable[[Progress], None] | None = None,
    cancel: threading.Event | None = None,
) -> DoclingDocument:
    """Convert an image or PDF with the selected offline pipeline.

    Args:
        source: Path to a supported file or a clipboard image.
        model: ``hare``, ``turtle`` or the id of an extra model.
        language: Preferred language of the text reader (the Fast model and the classic OCR
            engines; the page-reading models ignore it).
        on_progress: Optional callback for stage and page updates. Docling logs and
            swallows exceptions raised in it, so it cannot cancel; use ``cancel``.
        cancel: Optional event. Once set, the conversion stops at the next page (hare) or
            the next page or region (turtle); the page being read at that moment finishes.

    Returns:
        The structured document with repeated page furniture removed.

    Raises:
        ConversionError: Models are missing (for a classic OCR engine also the Fast model), the
            input is invalid, or conversion fails.
        ConversionCancelled: ``cancel`` was set before the conversion finished.
    """
    if cancel is not None and cancel.is_set():
        raise ConversionCancelled
    root = app_dirs().models.resolve()
    if not models_ready(model, root):
        raise ConversionError("error.models_missing", str(root))
    extra = None if model in SPEEDS else read_snapshot(model, root)
    if model not in SPEEDS and extra is None:
        raise ConversionError("error.models_missing", str(root))
    engine = str(extra["engine"]) if extra else ""
    if is_ocr_engine(engine) and not models_ready("hare", root):
        # The engine reads text only; the layout and table models are Fast's.
        raise ConversionError("error.needs_fast", str(root))

    enable_offline_mode()
    with TemporaryDirectory() as directory:
        path = prepare_input(source, Path(directory))
        if on_progress is not None:
            on_progress(Progress("loading_models"))
        try:
            with cancel_scope(cancel):
                converter = _converter_for(model, engine, language, root)
                document = _convert_document(converter, path.resolve(), on_progress, cancel)
            return remove_repeated_headers(document)
        except (ConversionError, ConversionCancelled):
            raise
        except Exception as exc:
            if cancel is not None and cancel.is_set():
                raise ConversionCancelled from exc
            if isinstance(exc, StopIteration):
                raise ConversionError("error.unreadable", str(path)) from exc
            raise ConversionError("error.generic", str(exc)) from exc
