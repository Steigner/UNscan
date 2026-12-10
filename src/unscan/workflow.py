"""Run one conversion at a time in the background and keep its result.

The window polls ``Workflow.status``; this module never talks to the window itself and must
not import any user-interface library.
"""

from __future__ import annotations

import logging
import threading
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from .export_files import export_document
from .fast_options import FastOptions
from .settings import PREVIEW_ONLY, Language, OutputChoice, OutputFormat
from .source_info import Source

if TYPE_CHECKING:
    from docling_core.types.doc import DoclingDocument

    from .convert import Progress

LOG = logging.getLogger(__name__)
Phase = Literal["converting", "done", "error", "cancelled"]


class WorkflowBusyError(Exception):
    """A conversion is already running."""


@dataclass
class Job:
    """One conversion request and everything it produced."""

    sources: tuple[Source, ...]
    model: str
    language: Language
    output_format: OutputChoice  # "preview" shows the result and saves no file
    folder: Path
    stem: str
    fast: FastOptions = field(default_factory=FastOptions)  # used when ``model`` is Fast
    cancel: threading.Event = field(default_factory=threading.Event)
    started: float = field(default_factory=time.monotonic)
    phase: Phase = "converting"
    progress: Progress | None = None
    document: DoclingDocument | None = None
    seconds: float = 0.0
    saved: Path | None = None
    problem: tuple[str, str] | None = None  # (text key, details) of the conversion or save error
    failed_source: int | None = None
    failed_name: str = ""
    html: str = ""
    text: str = ""

    def fail(
        self, key: str, details: str, source: int | None = None, source_name: str = ""
    ) -> None:
        """Mark the job as failed unless the user already cancelled it."""
        if not self.cancel.is_set():
            self.problem = (key, details)
            self.failed_source, self.failed_name = source, source_name
            self.phase = "error"

    def snapshot(self) -> dict[str, object]:
        """Describe the job for the window as a JSON-friendly dictionary."""
        phase = self.phase
        data: dict[str, object] = {"phase": phase}
        if phase == "converting":
            progress = self.progress
            data.update(
                elapsed=time.monotonic() - self.started,
                stage=progress.stage if progress else "loading_models",
                page=progress.page if progress else None,
                total_pages=progress.total_pages if progress else None,
                source=progress.source if progress else 1,
                total_sources=len(self.sources),
            )
        elif phase == "error" and self.problem is not None:
            error: dict[str, object] = {"key": self.problem[0], "details": self.problem[1]}
            if self.failed_source is not None:
                error.update(source=self.failed_source, source_name=self.failed_name)
            data["error"] = error
        elif phase == "done":
            data.update(self._result())
        return data

    def _result(self) -> dict[str, object]:
        saved = self.saved
        problem = {"key": self.problem[0], "details": self.problem[1]} if self.problem else None
        return {
            "seconds": self.seconds,
            "saved": str(saved) if saved else None,  # the full path, as one text
            "save_error": problem,
            "html": self.html,
            "text": self.text,
            "has_tables": bool(self.document and self.document.tables),
            "total_sources": len(self.sources),
        }


class Workflow:
    """Own the current conversion and its result."""

    def __init__(self) -> None:
        """Start without a job."""
        self._lock = threading.Lock()
        self._job: Job | None = None
        self._worker: threading.Thread | None = None

    @property
    def busy(self) -> bool:
        """Whether a conversion thread is still running, even a cancelled one."""
        return self._worker is not None and self._worker.is_alive()

    def start(self, job: Job) -> None:
        """Convert in the background; a cancelled predecessor is awaited first.

        Args:
            job: The request.

        Raises:
            WorkflowBusyError: The previous conversion is still wanted by the user.
        """
        with self._lock:
            if self._job is not None and self._job.phase == "converting":
                raise WorkflowBusyError
            previous = self._worker
            self._job = job
            self._worker = threading.Thread(target=self._run, args=(job, previous), daemon=True)
            self._worker.start()

    def status(self) -> dict[str, object]:
        """Return the current phase and its details."""
        job = self._job
        return {"phase": "idle"} if job is None else job.snapshot()

    def cancel(self) -> None:
        """Stop the running conversion at the next safe point and forget its result."""
        with self._lock:
            job = self._job
            if job is not None and job.phase == "converting":
                job.cancel.set()
                job.phase = "cancelled"

    def wait(self, timeout: float) -> None:
        """Give the conversion thread up to timeout seconds to finish."""
        with self._lock:
            worker = self._worker
        if worker is not None:
            worker.join(timeout)

    def reset(self) -> None:
        """Cancel any conversion and discard the finished document."""
        self.cancel()
        self._job = None

    def save_as(self, output_format: OutputFormat) -> Path:
        """Save the finished document in another format next to the first save.

        Args:
            output_format: Target format.

        Returns:
            The path of the new file.

        Raises:
            LookupError: There is no finished document.
            NoTablesError: Excel or ODS was requested for a document without tables.
            ValueError: A table cell is too long for Excel.
            OSError: The file cannot be written.
        """
        job = self._job
        if job is None or job.document is None or job.phase != "done":
            raise LookupError("no finished document")
        path = export_document(job.document, job.folder, job.stem, output_format)
        job.saved = path
        job.problem = None
        return path

    def saved_path(self) -> Path | None:
        """Return the file saved last, if any."""
        return self._job.saved if self._job is not None else None

    def _run(self, job: Job, previous: threading.Thread | None) -> None:
        from .batch import convert_sources
        from .convert import ConversionCancelled, ConversionError

        try:
            if previous is not None:
                previous.join()  # the old pipeline may still be finishing its page
            if job.cancel.is_set():
                return
            try:

                def progress(update: Progress) -> None:
                    job.progress = update

                document = convert_sources(
                    job.sources, job.model, job.language, progress, job.cancel, job.fast
                )
            except ConversionCancelled:
                return
            except ConversionError as exc:
                LOG.exception("Conversion failed")
                job.fail(exc.text_key, exc.details, exc.source, exc.source_name)
                return
            self._finish(job, document)
        except Exception:
            LOG.exception("Conversion failed")
            job.fail("error.generic", traceback.format_exc())

    def _finish(self, job: Job, document: DoclingDocument) -> None:
        """Store the result, auto-save it (not for the preview) and finish the job."""
        from .export_other import NoTablesError, document_html, document_text

        job.document = document
        job.html = document_html(document)
        job.text = document_text(document)
        job.seconds = time.monotonic() - job.started
        if job.cancel.is_set():
            return
        try:
            if job.output_format != PREVIEW_ONLY:
                job.saved = export_document(document, job.folder, job.stem, job.output_format)
        except NoTablesError:
            job.problem = ("result.no_tables", "")
        except ValueError as exc:  # a table cell exceeds Excel's limit
            job.problem = ("error.cell_too_long", str(exc))
        except OSError as exc:
            job.problem = ("error.save_failed", str(exc))
        with self._lock:
            if job.cancel.is_set():
                if job.saved is not None:
                    job.saved.unlink(missing_ok=True)
            else:
                job.phase = "done"
