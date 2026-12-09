"""Share stage cancellation and scan detection between Docling pipelines."""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from docling.datamodel.base_models import Page
    from docling.datamodel.document import ConversionResult
    from docling.pipeline.standard_pdf_pipeline import StandardPdfPipeline

_cancel: threading.Event | None = None


class _Cancelled(Exception):
    """Raised inside a pipeline stage once a cancel request is seen."""


@contextmanager
def cancel_scope(event: threading.Event | None) -> Iterator[None]:
    """Make the pipelines stop at their next safe point once the event is set.

    Docling swallows exceptions raised in its progress callback, so the stages check the
    request themselves: a stopped stage fails its page without work. One conversion runs
    at a time, so a module variable serves Docling's worker threads.

    Args:
        event: The cancel request; None disables stopping.

    Yields:
        Nothing.
    """
    global _cancel
    _cancel = event
    try:
        yield
    finally:
        _cancel = None


def stop_if_cancelled() -> None:
    """Raise when the current conversion has been cancelled."""
    if _cancel is not None and _cancel.is_set():
        raise _Cancelled


def guarded(model: Callable[..., Iterable[Page]]) -> Callable[..., Iterable[Page]]:
    """Wrap a stage model so that it refuses its next batch once a cancel was requested."""

    def run(result: ConversionResult, pages: Iterable[Page]) -> Iterable[Page]:
        stop_if_cancelled()
        return model(result, pages)

    return run


class _GuardedEnrichment:
    """An enrichment model (such as the formula reader) that refuses its next batch after a cancel.

    Docling asks an enrichment model for more than the call, so everything else is passed on.
    """

    def __init__(self, model: Callable[..., Iterable[object]]) -> None:
        self._model = model

    def __getattr__(self, name: str) -> object:
        return getattr(self._model, name)

    def __call__(self, *args: object, **kwargs: object) -> Iterable[object]:
        stop_if_cancelled()
        return self._model(*args, **kwargs)


def guard_stages(pipeline: StandardPdfPipeline) -> None:
    """Make every stage model of a built pipeline refuse its next batch after a cancel."""
    for stage in "preprocessing layout ocr table assemble".split():
        setattr(pipeline, f"{stage}_model", guarded(getattr(pipeline, f"{stage}_model")))
    pipeline.enrichment_pipe = [_GuardedEnrichment(model) for model in pipeline.enrichment_pipe]


def is_scanned_page(page: Page) -> bool:
    """Tell whether one bitmap covers at least 90% of the page, as in a scan.

    Args:
        page: A Docling page with an initialized backend.

    Returns:
        True for a scanned page; False when the page has no valid backend or size.
    """
    from docling_core.types.doc import BoundingBox

    backend, size = page._backend, page.size
    if backend is None or size is None or not backend.is_valid():
        return False
    bounds = BoundingBox(l=0, t=0, r=size.width, b=size.height)
    return any(
        bounds.intersection_area_with(bitmap) >= 0.9 * bounds.area()
        for bitmap in backend.get_bitmap_rects()
    )
