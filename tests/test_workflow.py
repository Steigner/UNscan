"""Test the background conversion job without any models."""

import threading
import time
from collections.abc import Callable
from pathlib import Path

import pytest
from docling_core.types.doc import DoclingDocument

from unscan import convert as convert_module
from unscan import links
from unscan.convert import ConversionCancelled, ConversionError, Progress
from unscan.workflow import Job, Workflow, WorkflowBusyError


def _job(tmp_path: Path, fmt: str = "docx") -> Job:
    return Job(
        sources=(tmp_path / "in.png",),
        model="hare",
        language="cs",
        output_format=fmt,  # type: ignore[arg-type]
        folder=tmp_path / "out",
        stem="in",
    )


def _wait_for(workflow: Workflow, phases: tuple[str, ...], timeout: float = 20) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        status = workflow.status()
        if status["phase"] in phases:
            return status
        time.sleep(0.02)
    raise AssertionError(f"still {workflow.status()['phase']}")


def _patch_convert(monkeypatch: pytest.MonkeyPatch, fake: Callable[..., DoclingDocument]) -> None:
    monkeypatch.setattr(convert_module, "convert", fake)


def test_idle_before_any_job() -> None:
    """Report nothing to show."""
    assert Workflow().status() == {"phase": "idle"}


def test_snapshot_uses_the_phase_from_its_first_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    job = _job(tmp_path)
    phases = iter(("converting", "done"))
    monkeypatch.setattr(Job, "phase", property(lambda self: next(phases)))
    status = job.snapshot()
    assert status["phase"] == "converting"
    assert status["stage"] == "loading_models"
    assert next(phases) == "done"


def test_a_conversion_finishes_saves_and_previews(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sample_document: DoclingDocument
) -> None:
    """Report progress, then save next to the chosen folder and offer every preview."""

    def fake(source, speed, language, on_progress, cancel, fast):
        on_progress(Progress("converting", 1, 3))
        return sample_document

    _patch_convert(monkeypatch, fake)
    workflow = Workflow()
    workflow.start(_job(tmp_path))
    status = _wait_for(workflow, ("done",))
    assert status["saved"] == str(tmp_path / "out" / "in.docx")  # one text: folder and name
    assert status["save_error"] is None and status["has_tables"] is True
    assert "<table" in status["html"] and "markdown" not in status
    assert "Příliš" in status["text"] and status["seconds"] >= 0
    assert (tmp_path / "out" / "in.docx").is_file()
    assert workflow.saved_path() == tmp_path / "out" / "in.docx"


def test_the_preview_only_saves_no_file_but_can_be_saved_later(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sample_document: DoclingDocument
) -> None:
    """Show the result without writing anything, and keep the document for "Also save as"."""
    _patch_convert(monkeypatch, lambda *a, **k: sample_document)
    workflow = Workflow()
    workflow.start(_job(tmp_path, "preview"))
    status = _wait_for(workflow, ("done",))
    assert status["saved"] is None and status["save_error"] is None
    assert "Příliš" in status["text"] and "<table" in status["html"]
    assert not (tmp_path / "out").exists() and workflow.saved_path() is None
    path = workflow.save_as("docx")
    assert path == tmp_path / "out" / "in.docx" and path.is_file()


def test_progress_is_reported_while_converting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sample_document: DoclingDocument
) -> None:
    """Show the stage and the page numbers while the pipeline works."""
    release = threading.Event()

    def fake(source, speed, language, on_progress, cancel, fast):
        on_progress(Progress("converting", 2, 5))
        release.wait(10)
        return sample_document

    _patch_convert(monkeypatch, fake)
    workflow = Workflow()
    workflow.start(_job(tmp_path))
    deadline = time.monotonic() + 10
    while workflow.status().get("page") != 2 and time.monotonic() < deadline:
        time.sleep(0.02)
    status = workflow.status()
    assert (status["phase"], status["stage"], status["page"], status["total_pages"]) == (
        "converting",
        "converting",
        2,
        5,
    )
    with pytest.raises(WorkflowBusyError):
        workflow.start(_job(tmp_path))
    release.set()
    _wait_for(workflow, ("done",))


def test_a_conversion_error_is_reported_with_its_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Hand the text key and the details to the page."""

    def fake(*args, **kwargs):
        raise ConversionError("error.unreadable", "bad bytes")

    _patch_convert(monkeypatch, fake)
    workflow = Workflow()
    workflow.start(_job(tmp_path))
    status = _wait_for(workflow, ("error",))
    assert status["error"] == {"key": "error.unreadable", "details": "bad bytes"}


def test_an_unexpected_exception_becomes_a_generic_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Never let the thread die silently."""

    def fake(*args, **kwargs):
        raise RuntimeError("boom")

    _patch_convert(monkeypatch, fake)
    workflow = Workflow()
    workflow.start(_job(tmp_path))
    status = _wait_for(workflow, ("error",))
    assert status["error"]["key"] == "error.generic" and "boom" in status["error"]["details"]


def test_cancel_discards_the_result_and_the_next_job_waits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sample_document: DoclingDocument
) -> None:
    """A cancelled pipeline may still be running; the next job starts only after it stopped."""
    order: list[str] = []
    started, release = threading.Event(), threading.Event()

    def fake(source, speed, language, on_progress, cancel, fast):
        order.append("start")
        started.set()
        release.wait(10)
        order.append("end")
        if cancel.is_set():
            raise ConversionCancelled
        return sample_document

    _patch_convert(monkeypatch, fake)
    workflow = Workflow()
    workflow.start(_job(tmp_path))
    assert started.wait(10)
    workflow.cancel()
    assert workflow.status()["phase"] == "cancelled" and workflow.busy
    workflow.start(_job(tmp_path))  # allowed: the user already gave up on the first one
    release.set()
    _wait_for(workflow, ("done",))
    assert order == ["start", "end", "start", "end"]
    assert not (tmp_path / "out" / "in (2).docx").exists()


def test_save_as_writes_another_format(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sample_document: DoclingDocument
) -> None:
    """Use the same folder and name, and remember the newest file."""
    _patch_convert(monkeypatch, lambda *a, **k: sample_document)
    workflow = Workflow()
    with pytest.raises(LookupError):
        workflow.save_as("md")
    workflow.start(_job(tmp_path))
    _wait_for(workflow, ("done",))
    path = workflow.save_as("md")
    assert path == tmp_path / "out" / "in.md" and workflow.saved_path() == path


def test_a_save_problem_keeps_the_document(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Excel without tables is not a failed conversion: report it and let the user pick again."""
    _patch_convert(monkeypatch, lambda *a, **k: DoclingDocument(name="empty"))
    workflow = Workflow()
    workflow.start(_job(tmp_path, "xlsx"))
    status = _wait_for(workflow, ("done",))
    assert status["saved"] is None
    assert status["save_error"] == {"key": "result.no_tables", "details": ""}
    assert workflow.save_as("txt").name == "in.txt"
    assert workflow.status()["save_error"] is None


def test_reset_forgets_everything(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sample_document: DoclingDocument
) -> None:
    """Start fresh for a new document."""
    _patch_convert(monkeypatch, lambda *a, **k: sample_document)
    workflow = Workflow()
    workflow.start(_job(tmp_path))
    _wait_for(workflow, ("done",))
    workflow.reset()
    assert workflow.status() == {"phase": "idle"} and workflow.saved_path() is None


def test_multiple_inputs_download_first_and_report_progress(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sample_document: DoclingDocument
) -> None:
    release = threading.Event()
    order = []

    def fetch(url: str, folder: Path, cancel: threading.Event) -> links.Fetched:
        order.append(url)
        assert release.wait(10)
        return links.Fetched(folder / "download.png", "PNG", url, "image/png")

    def convert(source, model, language, progress, cancel, fast):
        order.append(source.name)
        progress(Progress("converting", 1, 1))
        return sample_document

    monkeypatch.setattr(links, "fetch", fetch)
    _patch_convert(monkeypatch, convert)
    workflow = Workflow()
    job = _job(tmp_path, "preview")
    url = "https://example.test/input.png"
    job.sources = (*job.sources, url, tmp_path / "last.pdf")
    workflow.start(job)
    try:
        until = time.monotonic() + 10
        while workflow.status().get("stage") != "downloading" and time.monotonic() < until:
            time.sleep(0.01)
        progress = workflow.status()
        assert (progress["stage"], progress["source"], progress["total_sources"]) == (
            "downloading",
            2,
            3,
        )
    finally:
        release.set()
    assert _wait_for(workflow, ("done",))["total_sources"] == 3
    assert order == [url, "in.png", "download.png", "last.pdf"]
    assert (job.progress.source, job.progress.total_sources) == (3, 3)


def test_failed_download_names_the_input_without_starting_ocr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fetch(*args):
        raise ConversionError("error.link_failed", "HTTP 404")

    monkeypatch.setattr(links, "fetch", fetch)
    _patch_convert(monkeypatch, lambda *args: pytest.fail("No model should be loaded"))
    workflow = Workflow()
    job = _job(tmp_path)
    job.sources = (*job.sources, "https://example.test/missing")
    workflow.start(job)
    assert _wait_for(workflow, ("error",))["error"] == {
        "key": "error.link_failed",
        "details": "HTTP 404",
        "source": 2,
        "source_name": "example.test/missing",
    }
    assert not job.folder.exists()


def test_cancel_multi_input_job_before_the_next_input(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sample_document: DoclingDocument
) -> None:
    started, release = threading.Event(), threading.Event()
    visited = []

    def convert(source, model, language, progress, cancel, fast):
        visited.append(source)
        started.set()
        assert release.wait(10)
        return sample_document

    _patch_convert(monkeypatch, convert)
    workflow = Workflow()
    job = _job(tmp_path)
    job.sources = (*job.sources, tmp_path / "second.png")
    workflow.start(job)
    assert started.wait(10)
    workflow.cancel()
    release.set()
    workflow._worker.join(10)
    assert visited == [job.sources[0]]
    assert workflow.status()["phase"] == "cancelled" and not job.folder.exists()
