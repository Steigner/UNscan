"""Test the model store and download command without real downloads."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep

import pytest

from unscan import models
from unscan.models import (
    DownloadStatus,
    delete_models,
    download_command,
    enable_offline_mode,
    models_ready,
    start_download,
)
from unscan.settings import Speed, app_dirs

OFFLINE = ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE")


def _write_artifacts(speed: Speed, root: Path) -> None:
    for path in models._expected_artifacts(speed, root):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"weights")


def test_models_ready_needs_marker(app_home: Path) -> None:
    assert not models_ready("hare")
    root = app_dirs().models
    root.mkdir(parents=True)
    (root / "hare.ready").touch()
    assert models_ready("hare")
    assert not models_ready("turtle", root)


def test_partial_download_is_not_ready(tmp_path: Path) -> None:
    partial = tmp_path / "docling-project--docling-layout-heron"
    partial.mkdir()
    (partial / "model.safetensors.incomplete").write_bytes(b"partial")

    assert not models_ready("hare", tmp_path)


def test_models_ready_turtle_needs_marker(tmp_path: Path) -> None:
    partial = tmp_path / models._turtle_repo().replace("/", "--")
    partial.mkdir()
    (partial / "model.safetensors.incomplete").touch()
    assert not models_ready("turtle", tmp_path)

    (tmp_path / "turtle.ready").touch()
    assert models_ready("turtle", tmp_path)


def test_turtle_download_size_is_plausible(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    assert 2500 <= models.download_size_mb("turtle") <= 3500


def test_turtle_download_size_on_apple_silicon_is_the_mlx_checkpoint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(models.platform, "machine", lambda: "arm64")
    # 2,214,872,319 bytes of safetensors plus metadata
    assert 2215 <= models.download_size_mb("turtle") <= 2300


def test_hare_download_size_is_the_measured_footprint() -> None:
    # Heron 171.8 MB + TableFormer 358.2 MB + RapidOCR 31.7 MB, measured after a real download.
    assert models.download_size_mb("hare") == 562


def test_failed_download_can_retry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    artifact = tmp_path / "weights"

    def unfinished(root: Path) -> None:
        assert root == tmp_path
        artifact.write_bytes(b"partial")
        raise OSError("Connection ended")

    def complete(root: Path) -> None:
        assert root == tmp_path
        _write_artifacts("hare", root)
        artifact.write_bytes(b"complete")

    monkeypatch.setenv("HF_HUB_DISABLE_TELEMETRY", "1")
    monkeypatch.setattr(models, "_download_hare", unfinished)
    updates: list[float | None] = []
    with pytest.raises(OSError, match="Connection ended"):
        models.run_download("hare", tmp_path, updates.append)
    assert not models_ready("hare", tmp_path)
    assert updates == [None]

    monkeypatch.setattr(models, "_download_hare", complete)
    models.run_download("hare", tmp_path, updates.append)
    assert models_ready("hare", tmp_path)
    assert artifact.read_bytes() == b"complete"
    assert updates[-2:] == [None, 1.0]


def test_download_is_not_ready_when_deleted_before_marker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def transferred_then_deleted(root: Path) -> None:
        _write_artifacts("hare", root)
        delete_models("hare", root)

    monkeypatch.setattr(models, "_download_hare", transferred_then_deleted)
    updates: list[float | None] = []

    with pytest.raises(RuntimeError, match="Download incomplete.*model.safetensors"):
        models.run_download("hare", tmp_path, updates.append)

    assert not models_ready("hare", tmp_path)
    assert updates == [None]


def test_turtle_download_needs_shared_layout_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def glm_only(root: Path) -> None:
        folder = root / models._turtle_repo().replace("/", "--")
        folder.mkdir()
        (folder / "model.safetensors").touch()
        (folder / "config.json").touch()

    monkeypatch.setattr(models, "_download_turtle", glm_only)

    with pytest.raises(RuntimeError, match="docling-layout-heron"):
        models.run_download("turtle", tmp_path, lambda progress: None)
    assert not models_ready("turtle", tmp_path)


def test_hare_download_skips_the_unused_onnx_layout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from docling.utils import model_downloader

    calls: list[dict[str, object]] = []
    fetched: list[Path] = []
    monkeypatch.setattr(model_downloader, "download_models", lambda *a, **k: calls.append(k))
    monkeypatch.setattr(models, "_download_layout", fetched.append)
    monkeypatch.setattr(
        "docling.models.stages.ocr.rapid_ocr_model.RapidOcrModel.download_models",
        lambda **kwargs: None,
    )

    models._download_hare(tmp_path)

    assert calls[0]["with_layout"] is False
    assert fetched == [tmp_path]


def test_delete_models_removes_marker_and_files(tmp_path: Path) -> None:
    hare_dirs = (
        "docling-project--docling-layout-heron",
        "docling-project--docling-models",
        "RapidOcr",
    )
    for name in hare_dirs:
        folder = tmp_path / name
        folder.mkdir()
        (folder / "weights").touch()
    (tmp_path / "hare.ready").touch()
    (tmp_path / "turtle.ready").touch()
    unrelated = tmp_path / "unrelated"
    unrelated.mkdir()

    delete_models("hare", tmp_path)

    assert not models_ready("hare", tmp_path)
    assert models_ready("turtle", tmp_path)
    assert unrelated.is_dir()
    assert (tmp_path / hare_dirs[0]).is_dir()
    assert all(not (tmp_path / name).exists() for name in hare_dirs[1:])


def test_delete_turtle_retains_layout_until_both_speeds_are_deleted(tmp_path: Path) -> None:
    layout = tmp_path / "docling-project--docling-layout-heron"
    checkpoint = tmp_path / models._turtle_repo().replace("/", "--")
    layout.mkdir()
    checkpoint.mkdir()
    (tmp_path / "hare.ready").touch()
    (tmp_path / "turtle.ready").touch()

    delete_models("turtle", tmp_path)

    assert not models_ready("turtle", tmp_path)
    assert models_ready("hare", tmp_path)
    assert not checkpoint.exists()
    assert layout.is_dir()

    delete_models("hare", tmp_path)
    assert not layout.exists()


def test_an_option_of_the_fast_model_downloads_sizes_and_deletes_on_its_own(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fetched: list[str] = []

    def download(addon: str, root: Path) -> None:
        fetched.append(addon)
        folder = root / "docling-project--CodeFormulaV2"
        folder.mkdir(exist_ok=True)
        for name in ("config.json", "model.safetensors", "tokenizer.json"):
            (folder / name).touch()

    monkeypatch.setattr(models, "download_addon", download)
    assert models.download_size_mb("fast_codeformula") == 640
    models.run_download("fast_codeformula", tmp_path, lambda progress: None)
    assert fetched == ["codeformula"] and models_ready("fast_codeformula", tmp_path)
    weights = tmp_path / "docling-project--CodeFormulaV2" / "model.safetensors"
    weights.unlink()
    assert not models_ready("fast_codeformula", tmp_path)
    models.run_download("fast_codeformula", tmp_path, lambda progress: None)
    assert fetched == ["codeformula", "codeformula"] and weights.is_file()
    assert models_ready("fast_codeformula", tmp_path)
    (tmp_path / "hare.ready").touch()
    delete_models("fast_codeformula", tmp_path)
    assert not models_ready("fast_codeformula", tmp_path) and models_ready("hare", tmp_path)


def test_deleting_fast_deletes_its_options(tmp_path: Path) -> None:
    """They run only inside Fast's pipeline, so they would only take up space."""
    (tmp_path / "hare.ready").touch()
    for addon, folder in (
        ("easyocr", "EasyOcr"),
        ("codeformula", "docling-project--CodeFormulaV2"),
    ):
        (tmp_path / folder).mkdir()
        (tmp_path / f"fast_{addon}.ready").touch()
    delete_models("hare", tmp_path)
    assert not (tmp_path / "EasyOcr").exists()
    assert not (tmp_path / "docling-project--CodeFormulaV2").exists()
    assert not list(tmp_path.glob("fast_*.ready"))


def test_enable_offline_mode_sets_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in OFFLINE:
        monkeypatch.delenv(key, raising=False)
    enable_offline_mode()
    assert all(os.environ[key] == "1" for key in OFFLINE)


@pytest.mark.parametrize("frozen", [False, True])
def test_download_command_env_is_online(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, frozen: bool
) -> None:
    for key in OFFLINE:
        monkeypatch.setenv(key, "1")
    monkeypatch.setattr(sys, "frozen", frozen, raising=False)
    monkeypatch.setenv("UNSCAN_HOME", str(tmp_path))
    status = tmp_path / "progress.txt"

    command, env = download_command("hare", status)

    launcher = [] if frozen else ["-m", "unscan"]
    assert command == [
        sys.executable,
        *launcher,
        "--download",
        "hare",
        "--status-file",
        str(status),
    ]
    assert all(key not in env and os.environ[key] == "1" for key in OFFLINE)
    assert env["UNSCAN_HOME"] == str(tmp_path)


_TRANSFER = """
import sys
import time
from pathlib import Path

from unscan import __main__, models

control = Path(sys.argv[1])


def transfer(root):
    (root / "partial.incomplete").write_bytes(b"partial")
    (control / "started").touch()
    while not (control / "release").exists():
        time.sleep(0.02)
    for path in models._expected_artifacts("hare", root):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"weights")


models._download_hare = transfer
sys.exit(__main__.main(sys.argv[2:]))
"""


def _wait_for(condition: object, what: str) -> None:
    deadline = monotonic() + 60
    while not condition():  # type: ignore[operator]
        assert monotonic() < deadline, what
        sleep(0.02)


@pytest.mark.skipif(sys.platform != "win32", reason="covers Windows process termination")
def test_download_child_progress_cancel_and_retry(
    app_home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = tmp_path / "child.py"
    script.write_text(_TRANSFER, encoding="utf-8")
    control = tmp_path / "control"
    control.mkdir()
    real_command = models.download_command

    def controllable(speed: Speed, status_file: Path) -> tuple[list[str], dict[str, str]]:
        command, env = real_command(speed, status_file)
        child = [sys.executable, str(script), str(control), *command[command.index("--download") :]]
        return child, env

    monkeypatch.setattr(models, "download_command", controllable)
    root = app_dirs().models

    job = start_download("hare")
    retry = None
    try:
        _wait_for((control / "started").exists, "The child did not start its transfer.")
        assert job.poll() == DownloadStatus(None, False, None)
        assert job._status_file.read_text(encoding="utf-8") == "progress ?\n"

        job.cancel()
        assert job.poll() == DownloadStatus(None, False, "Download cancelled.")
        assert job._process.poll() is not None
        (control / "release").touch()
        sleep(0.5)
        assert not models_ready("hare", root)
        assert not (root / "hare.ready").exists()
        assert not any(path.is_file() for path in models._expected_artifacts("hare", root))

        retry = start_download("hare")
        _wait_for(lambda: retry.poll().done, "The retried download did not finish.")
        assert retry.poll() == DownloadStatus(1.0, True, None)
        assert models_ready("hare", root)
    finally:
        job.cancel()
        if retry is not None:
            retry.cancel()


def test_cancel_stops_the_child_even_when_poll_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    status_dir = TemporaryDirectory(prefix="unscan-download-")
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    job = models.DownloadJob(child, status_dir)

    def unreadable() -> DownloadStatus:
        raise PermissionError("status file is locked")

    monkeypatch.setattr(job, "poll", unreadable)
    try:
        job.cancel()

        assert child.poll() is not None
        assert not Path(status_dir.name).exists()
    finally:
        child.kill()
        child.wait()


@pytest.mark.parametrize(("locked_attempts", "removed"), [(2, True), (1000, False)])
def test_cancel_waits_for_the_status_file_to_be_released(
    monkeypatch: pytest.MonkeyPatch, locked_attempts: int, removed: bool
) -> None:
    """Retry the status folder while a launcher's interpreter still holds the file, then give up."""
    monkeypatch.setattr(models, "_RELEASE_SECONDS", 0.3)
    status_dir = TemporaryDirectory(prefix="unscan-download-")
    real_cleanup = status_dir.cleanup
    attempts: list[int] = []

    def cleanup() -> None:
        attempts.append(1)
        if len(attempts) <= locked_attempts:
            raise PermissionError("status.txt is used by another process")
        real_cleanup()

    monkeypatch.setattr(status_dir, "cleanup", cleanup)
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    job = models.DownloadJob(child, status_dir)
    try:
        job.cancel()

        assert job.poll() == DownloadStatus(None, False, "Download cancelled.")
        assert Path(status_dir.name).exists() is not removed
        if removed:
            assert len(attempts) == locked_attempts + 1
    finally:
        child.kill()
        child.wait()
        real_cleanup()


def test_download_reports_the_growing_folder_size(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "older.bin").write_bytes(b"x" * 5000)  # Earlier downloads do not count.
    monkeypatch.setattr(models, "_PROGRESS_INTERVAL", 0.01)
    monkeypatch.setattr(models, "download_size_mb", lambda _: 1)

    def fetch(root: Path) -> None:
        part = root / "weights.incomplete"
        for chunk in (250_000, 250_000, 1_500_000):  # The total is more than expected.
            with part.open("ab") as file:
                file.write(b"x" * chunk)
            sleep(0.15)
        _write_artifacts("hare", root)

    monkeypatch.setattr(models, "_download_hare", fetch)
    updates: list[float | None] = []

    models.run_download("hare", tmp_path, updates.append)

    assert updates[0] is None and updates[-1] == 1.0
    steps = [value for value in updates[1:-1] if value is not None]
    assert steps == sorted(steps)
    assert any(0.2 <= value < 0.3 for value in steps)
    assert any(0.45 <= value < 0.55 for value in steps)
    assert max(steps) == 0.99
