"""Download input links before converting and combining the ordered source list.

A page captured in the browser is already on disk; it is read like a downloaded page.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from threading import Event
from typing import TYPE_CHECKING

from . import convert, links, web_pages
from .convert import ConversionCancelled, ConversionError, Progress
from .fast_options import FastOptions
from .settings import Language
from .source_info import CapturedPage, Source, link_name
from .texts import t

if TYPE_CHECKING:
    from docling_core.types.doc import DoclingDocument


def _source_name(source: Source, language: Language) -> str:
    if isinstance(source, Path):
        return source.name
    if isinstance(source, str):
        return link_name(source)
    if isinstance(source, CapturedPage):
        return source.title or link_name(source.url)
    return t("file.pasted_name", language)


@contextmanager
def _input_context(
    source: Source, index: int, total: int, language: Language, cancel: Event | None
) -> Iterator[None]:
    if cancel is not None and cancel.is_set():
        raise ConversionCancelled
    try:
        yield
    except ConversionCancelled:
        raise
    except Exception as exc:
        if cancel is not None and cancel.is_set():
            raise ConversionCancelled from exc
        if isinstance(exc, ConversionError):
            key, details = exc.text_key, exc.details
        else:
            key, details = "error.generic", str(exc)
        if total == 1 and isinstance(exc, ConversionError):
            raise
        name = _source_name(source, language) if total > 1 else ""
        raise ConversionError(
            key, details, source=index if total > 1 else None, source_name=name
        ) from exc


def _download(source: str, folder: Path, cancel: Event | None) -> links.Fetched:
    result = links.fetch(source, folder, cancel)
    for _ in range(3):
        if result.kind != "HTML" or not (address := web_pages.refresh_address(result)):
            break
        if not result.allow_private and links.is_non_public(address):
            break
        result.path.unlink(missing_ok=True)
        result = links.fetch(
            address, folder, cancel, allow_private=result.allow_private, original_url=source
        )
    return result


def _captured(page: CapturedPage, folder: Path, index: int) -> links.Fetched:
    """Copy a captured page, because reading it rewrites the file."""
    path = folder / f"captured-{index}.html"
    copyfile(page.path, path)
    allow_private = links.is_non_public(page.url)
    return links.Fetched(path, "HTML", page.url, "text/html", "utf-8", allow_private, True)


def _download_inputs(
    sources: Sequence[Source],
    language: Language,
    report: Callable[[Progress], None],
    cancel: Event | None,
    folder: Path,
) -> dict[int, links.Fetched]:
    fetched = {}
    for index, source in enumerate(sources, start=1):
        if isinstance(source, str):
            with _input_context(source, index, len(sources), language, cancel):
                report(Progress("downloading", source=index, total_sources=len(sources)))
                fetched[index] = _download(source, folder, cancel)
    return fetched


def convert_sources(
    sources: Sequence[Source],
    model: str,
    language: Language,
    on_progress: Callable[[Progress], None] | None = None,
    cancel: Event | None = None,
    fast: FastOptions | None = None,
) -> DoclingDocument:
    """Convert all inputs in order and return their combined document.

    All links are fetched first. A failed input stops the job before an export
    and identifies its position if there are multiple inputs.
    """
    if not sources:
        raise ConversionError("error.unreadable")

    def report(update: Progress) -> None:
        if on_progress is not None:
            on_progress(update)

    def report_input(update: Progress) -> None:
        report(replace(update, source=index, total_sources=len(sources)))

    documents = []
    with TemporaryDirectory(prefix="unscan-") as directory:
        fetched = _download_inputs(sources, language, report, cancel, Path(directory))
        for index, source in enumerate(sources, start=1):
            with _input_context(source, index, len(sources), language, cancel):
                download = fetched.get(index)
                if isinstance(source, CapturedPage):
                    download = _captured(source, Path(directory), index)
                if download and download.kind == "HTML":
                    document = convert.convert_html(download, report_input, cancel)
                else:
                    local = download.path if download else source
                    assert not isinstance(local, str)
                    document = convert.convert(local, model, language, report_input, cancel, fast)
                documents.append(document)
        if cancel is not None and cancel.is_set():
            raise ConversionCancelled
        return convert.concatenate(documents)
