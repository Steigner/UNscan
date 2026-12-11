"""Test the download and delete guard with a fake download child."""

from pathlib import Path

import pytest

from unscan import fast_options, model_manager
from unscan.model_manager import ModelBusyError, ModelManager
from unscan.models import DownloadStatus
from unscan.settings import app_dirs


class FakeJob:
    """Stand in for the download child process."""

    def __init__(self) -> None:
        self.status = DownloadStatus(None, False, None)
        self.cancelled = False

    def poll(self) -> DownloadStatus:
        return self.status

    def cancel(self) -> None:
        self.cancelled = True


@pytest.fixture
def job(monkeypatch: pytest.MonkeyPatch) -> FakeJob:
    """Make every download start the same fake child."""
    fake = FakeJob()
    monkeypatch.setattr(model_manager, "start_download", lambda speed: fake)
    return fake


def test_overview_lists_both_models(app_home: object) -> None:
    """Say which models are installed and how big they are."""
    overview = ModelManager().overview()
    assert overview["hare"] == {"installed": False, "size_mb": 562, "builtin": True}
    assert overview["turtle"]["installed"] is False and overview["turtle"]["size_mb"] > 2000


def test_download_reports_progress_and_finishes(job: FakeJob) -> None:
    """Move from idle to running to done."""
    manager = ModelManager()
    assert manager.poll() == {"state": "idle"}
    manager.start("turtle")
    assert manager.poll() == {"state": "running", "model": "turtle", "progress": None}
    job.status = DownloadStatus(0.4, False, None)
    assert manager.poll()["progress"] == 0.4
    job.status = DownloadStatus(1.0, True, None)
    assert manager.poll() == {"state": "done", "model": "turtle"}
    assert manager.poll() == {"state": "done", "model": "turtle"}  # stays until the next start


def test_download_error_is_reported(job: FakeJob) -> None:
    """Surface a failed child so the page can offer a retry."""
    manager = ModelManager()
    manager.start("hare")
    job.status = DownloadStatus(0.2, False, "no network")
    assert manager.poll() == {"state": "error", "model": "hare"}
    job.status = DownloadStatus(None, False, None)  # a retry starts a fresh child
    manager.start("hare")  # a retry is allowed
    assert manager.poll()["state"] == "running"


def test_only_one_change_at_a_time(job: FakeJob) -> None:
    """Refuse a second download or a delete while one runs."""
    manager = ModelManager()
    manager.start("hare")
    with pytest.raises(ModelBusyError):
        manager.start("turtle")
    with pytest.raises(ModelBusyError):
        manager.delete("hare")


def test_cancel_stops_the_child(job: FakeJob) -> None:
    """Stop the process and go back to idle."""
    manager = ModelManager()
    manager.start("hare")
    manager.cancel()
    assert job.cancelled and manager.poll() == {"state": "idle"}


def test_delete_calls_the_model_store(monkeypatch: pytest.MonkeyPatch) -> None:
    """Delegate to the models module and free the guard afterwards."""
    deleted: list[str] = []
    monkeypatch.setattr(model_manager, "delete_models", deleted.append)
    manager = ModelManager()
    manager.delete("turtle")
    manager.delete("hare")
    assert deleted == ["turtle", "hare"]


def test_the_options_of_the_fast_model_say_what_is_downloaded(
    app_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = app_dirs().models
    easyocr = root / "EasyOcr"
    easyocr.mkdir(parents=True)
    for name in fast_options._EXPECTED["easyocr"]:
        (easyocr / name).touch()
    (root / "fast_easyocr.ready").touch()
    (root / "fast_codeformula.ready").touch()
    monkeypatch.setattr(model_manager, "reader_available", lambda reader: reader != "macos_vision")
    state = ModelManager.fast_addons()
    assert state["addons"]["easyocr"] == {"installed": True, "size_mb": 153}
    assert state["addons"]["codeformula"] == {"installed": False, "size_mb": 640}
    assert state["readers"] == ["rapidocr_small", "rapidocr_medium", "easyocr"]
