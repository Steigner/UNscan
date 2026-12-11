"""Manage the local model store and the online download subprocess."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from .extra_models import delete_extra, download_extra, expected_bytes, read_snapshot
from .fast_options import (
    ADDON_SIZES_MB,
    ADDONS,
    addon_of,
    addon_ready,
    delete_addon,
    download_addon,
)
from .settings import SPEEDS, Speed, app_dirs, is_model_id

FAST_OCR_LANGUAGE = "cs"
_OFFLINE_ENV = ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE")
_SHARED_LAYOUT_DIR = "docling-project--docling-layout-heron"
_GLM_TRANSFORMERS_REPO = "zai-org/GLM-OCR"
_GLM_MLX_REPO = "mlx-community/GLM-OCR-bf16"
_HARE_MODEL_DIRS = (_SHARED_LAYOUT_DIR, "docling-project--docling-models", "RapidOcr")
_TABLEFORMER_DIR = "docling-project--docling-models/model_artifacts/tableformer"
_PROGRESS_INTERVAL = 1.0
_RELEASE_SECONDS = 5.0


@dataclass(frozen=True)
class DownloadStatus:
    """The last reported fraction, completion flag, and optional error message."""

    progress: float | None
    done: bool
    error: str | None


def models_ready(model: str, root: Path | None = None) -> bool:
    """Check for the marker written after all files of a model are stored.

    Args:
        model: A built-in speed (``hare``, ``turtle``), the id of an extra model, or the download
            name of an option of the Fast model (``fast_<add-on>``).
        root: Model directory, defaulting to the app's model folder.

    Returns:
        True when a complete download of this model has been published.
    """
    if not is_model_id(model):
        return False
    model_root = app_dirs().models if root is None else root
    if addon := addon_of(model):
        return addon_ready(addon, model_root)
    return (model_root / f"{model}.ready").is_file()


def download_size_mb(model: str, root: Path | None = None) -> int:
    """Return the model download size in decimal megabytes.

    Args:
        model: Pipeline whose first-time download is sized. The hare (the default, downloaded
            first) includes the shared layout model; the turtle size is what it adds on top,
            so a turtle downloaded alone needs about 172 MB more. An extra model announced its
            size when the user chose it. An option of the Fast model has a fixed size.
        root: Model directory, defaulting to the app's model folder.

    Returns:
        The size of the artifacts the pipeline reads, in decimal megabytes.
    """
    addon = addon_of(model)
    if addon:
        return ADDON_SIZES_MB[addon]
    if model not in SPEEDS:
        entry = read_snapshot(model, app_dirs().models if root is None else root)
        return int(entry["size_mb"]) if entry else 0  # type: ignore[call-overload]
    if model == "hare":
        return 562
    # Measured on Windows: 2,657,445,320 bytes. The MLX BF16 checkpoint on Apple Silicon is
    # 2,214,872,319 bytes of safetensors (Hugging Face API) plus the same ~6.9 MB of metadata.
    return 2222 if _turtle_repo() == _GLM_MLX_REPO else 2657


def enable_offline_mode() -> None:
    """Disable Hugging Face network access in this process before importing model libraries."""
    for key in _OFFLINE_ENV:
        os.environ[key] = "1"


def download_command(speed: str, status_file: Path) -> tuple[list[str], dict[str, str]]:
    """Build the child command and remove offline restrictions from its environment.

    Args:
        speed: Model whose files the child downloads.
        status_file: File the child writes progress, completion and errors to.

    Returns:
        The argument list to launch and the child's environment without offline flags.
    """
    launcher = [] if getattr(sys, "frozen", False) else ["-m", "unscan"]
    command = [sys.executable, *launcher, "--download", speed, "--status-file", str(status_file)]
    env = {key: value for key, value in os.environ.items() if key not in _OFFLINE_ENV}
    return command, env


def _download_layout(root: Path) -> None:
    """Fetch the Heron layout model, which both speeds read."""
    from docling.datamodel.pipeline_options import LayoutObjectDetectionOptions
    from docling.models.utils.hf_model_download import download_hf_model

    layout = LayoutObjectDetectionOptions().model_spec
    download_hf_model(
        repo_id=layout.repo_id, revision=layout.revision, local_dir=root / _SHARED_LAYOUT_DIR
    )


def _download_hare(root: Path) -> None:
    from docling.models.stages.ocr.rapid_ocr_model import RapidOcrModel
    from docling.utils.model_downloader import download_models

    # Docling would also fetch the unused ONNX Heron variant, so the layout is fetched alone.
    download_models(
        root,
        with_layout=False,
        with_code_formula=False,
        with_picture_classifier=False,
        with_rapidocr=False,
    )
    _download_layout(root)
    # Publish complete checkpoints from a staging directory on the same filesystem.
    # A stopped child can leave a partial download there without damaging active files.
    ocr_dir = root / "RapidOcr"
    ocr_dir.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix=".download-", dir=ocr_dir) as staging:
        RapidOcrModel.download_models(
            backend="onnxruntime", lang=f"iso:{FAST_OCR_LANGUAGE}", local_dir=Path(staging)
        )
        for path in Path(staging).iterdir():
            path.replace(ocr_dir / path.name)


def _download_turtle(root: Path) -> None:
    from docling.models.utils.hf_model_download import download_hf_model

    repo_id = _turtle_repo()
    download_hf_model(repo_id=repo_id, local_dir=root / repo_id.replace("/", "--"))
    _download_layout(root)


def _turtle_repo() -> str:
    if sys.platform == "darwin" and platform.machine() == "arm64":
        return _GLM_MLX_REPO
    return _GLM_TRANSFORMERS_REPO


def _expected_artifacts(speed: Speed, root: Path) -> list[Path]:
    """List the files a finished download of this speed must have published."""
    layout = f"{_SHARED_LAYOUT_DIR}/model.safetensors"
    if speed == "hare":
        names = [
            layout,
            f"{_TABLEFORMER_DIR}/accurate/tableformer_accurate.safetensors",
            f"{_TABLEFORMER_DIR}/fast/tableformer_fast.safetensors",
            "RapidOcr/PP-OCRv6_det_small.onnx",
            "RapidOcr/PP-OCRv6_rec_small.onnx",
            "RapidOcr/ch_ppocr_mobile_v2.0_cls_mobile.onnx",
        ]
    else:
        glm = _turtle_repo().replace("/", "--")
        names = [layout, f"{glm}/model.safetensors", f"{glm}/config.json"]
    return [root / name for name in names]


def _store_bytes(root: Path) -> int:
    """Total size of every file below the model folder, including partial downloads."""
    total = 0
    for path in root.rglob("*"):
        try:
            total += path.stat().st_size if path.is_file() else 0
        except OSError:  # Hugging Face renames files while it finishes them.
            continue
    return total


def _report_growth(
    root: Path,
    expected: int,
    baseline: int,
    report: Callable[[float | None], None],
    stop: threading.Event,
) -> None:
    """Report the share of the expected bytes that reached the disk, always below 100 %."""
    while not stop.wait(_PROGRESS_INTERVAL):
        report(min(0.99, max(0.0, (_store_bytes(root) - baseline) / expected)))


def _download(model: str, root: Path) -> str:
    """Fetch the files of a model or an option; return the text for its readiness marker."""
    addon = addon_of(model)
    if model == "hare":
        _download_hare(root)
    elif model == "turtle":
        _download_turtle(root)
    elif addon:
        download_addon(addon, root)
    else:
        return download_extra(model, root)
    return ""


def run_download(speed: str, root: Path, report: Callable[[float | None], None]) -> None:
    """Download models in the online child and mark the model ready on success.

    Args:
        speed: A built-in speed, the id of an extra model whose description is stored, or the
            download name of an option of the Fast model.
        root: Directory for all models and readiness markers.
        report: Callback receiving a fraction or None for an unknown total.

    Raises:
        RuntimeError: An expected model file is missing after the transfer, for example
            because the models were deleted meanwhile. No readiness marker is written.
    """
    if not is_model_id(speed):
        raise RuntimeError(f"Unknown model {speed!r}")
    if not models_ready(speed, root):
        report(None)
        os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
        root.mkdir(parents=True, exist_ok=True)
        marker = root / f"{speed}.ready"
        addon = addon_of(speed)
        if addon is not None:
            marker.unlink(missing_ok=True)
        builtin = speed in SPEEDS or addon is not None
        expected = download_size_mb(speed) * 1_000_000 if builtin else expected_bytes(speed, root)
        lock, stop = threading.Lock(), threading.Event()

        def locked_report(progress: float | None) -> None:
            with lock:
                report(progress)

        watcher = threading.Thread(
            target=_report_growth,
            args=(
                root,
                expected,
                _store_bytes(root),
                locked_report,
                stop,
            ),
            daemon=True,
        )
        watcher.start()
        try:
            marker_text = _download(speed, root)
        finally:
            stop.set()
            watcher.join()
        # Publish readiness only for a complete store: a delete that ran after the
        # transfer must not be turned into a ready marker without models.
        missing = (
            [path for path in _expected_artifacts(speed, root) if not path.is_file()]
            if speed in SPEEDS
            else []
        )
        if missing:
            names = ", ".join(str(path.relative_to(root)) for path in missing)
            raise RuntimeError(f"Download incomplete, missing: {names}")
        marker.write_text(marker_text, encoding="utf-8")
    report(1.0)


class DownloadJob:
    """Poll or stop an online model-download child process."""

    def __init__(
        self, process: subprocess.Popen[bytes], status_dir: TemporaryDirectory[str]
    ) -> None:
        """Track the child process and take ownership of its status directory."""
        self._process = process
        self._status_dir = status_dir
        self._status_file = Path(status_dir.name) / "status.txt"
        self._final: DownloadStatus | None = None

    def _read_status(self) -> DownloadStatus:
        try:
            contents = self._status_file.read_text(encoding="utf-8", errors="replace")
        except FileNotFoundError:
            return DownloadStatus(None, False, None)
        progress = None
        for line in contents.rpartition("\n")[0].splitlines():
            if line.startswith("progress "):
                value = line.removeprefix("progress ")
                progress = None if value == "?" else float(value)
            elif line == "done":
                return DownloadStatus(progress, True, None)
            elif line.startswith("error "):
                return DownloadStatus(progress, False, line.removeprefix("error "))
        return DownloadStatus(progress, False, None)

    def poll(self) -> DownloadStatus:
        """Read progress and finalize the job once the child exits.

        Returns:
            The last reported progress, completion flag and error, if any.
        """
        if self._final is not None:
            return self._final
        exit_code = self._process.poll()
        status = self._read_status()
        if exit_code is None:
            return DownloadStatus(status.progress, False, None)
        if exit_code != 0 or not status.done:
            error = status.error or f"Download exited with code {exit_code}."
            status = DownloadStatus(status.progress, False, error)
        self._remove_status_dir()
        self._final = status
        return status

    def _remove_status_dir(self) -> None:
        """Delete the status folder once no process holds its file any more.

        The child keeps status.txt open until it ends. On Windows the python.exe of a virtual
        environment is a launcher: the interpreter it started ends a moment after the launcher
        was stopped, so the first attempt can meet the still open file. The installed app has no
        launcher. Should the file stay locked, a few bytes stay in the temporary folder.
        """
        deadline = time.monotonic() + _RELEASE_SECONDS
        while True:
            try:
                self._status_dir.cleanup()
                return
            except PermissionError:
                if time.monotonic() >= deadline:
                    return
                time.sleep(0.05)

    def cancel(self) -> None:
        """Stop a running download, release its status files and report a cancellation error.

        A finished job keeps its final status. A cancelled child never writes the marker.
        The child is stopped even when its status file cannot be read.
        """
        progress = None
        try:
            status = self.poll()
        except Exception:  # noqa: BLE001 - an unreadable status must not keep the child alive
            pass
        else:
            if self._final is not None:
                return
            progress = status.progress
        self._process.terminate()
        try:
            self._process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self._process.kill()
            self._process.wait()
        self._remove_status_dir()
        self._final = DownloadStatus(progress, False, "Download cancelled.")


def start_download(speed: str) -> DownloadJob:
    """Start the online child process and return its polling handle.

    Args:
        speed: Model whose files the child downloads.

    Returns:
        The handle to poll or cancel the running download.

    Raises:
        OSError: The child process could not be started.
    """
    status_dir = TemporaryDirectory(prefix="unscan-download-")
    command, env = download_command(speed, Path(status_dir.name) / "status.txt")
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    try:
        process = subprocess.Popen(
            command,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
        )
    except OSError:
        status_dir.cleanup()
        raise
    return DownloadJob(process, status_dir)


def delete_models(speed: str, root: Path | None = None) -> None:
    """Clear a model's readiness marker and remove its model directories.

    The shared layout model stays while the other speed is ready. The options of the Fast model
    go with it, because they only run inside its pipeline. Missing files are ignored.

    Args:
        speed: Model to remove: a built-in speed, the id of an extra model, or the download name
            of an option of the Fast model.
        root: Model directory, defaulting to the app's model folder.
    """
    model_root = app_dirs().models if root is None else root
    addon = addon_of(speed)
    if addon:
        delete_addon(addon, model_root)
        return
    if speed == "hare":
        for name in ADDONS:
            delete_addon(name, model_root)
    if speed not in SPEEDS:
        if is_model_id(speed):
            delete_extra(speed, model_root)
        return
    (model_root / f"{speed}.ready").unlink(missing_ok=True)
    other = "turtle" if speed == "hare" else "hare"
    names = (
        _HARE_MODEL_DIRS
        if speed == "hare"
        else (_SHARED_LAYOUT_DIR, _turtle_repo().replace("/", "--"))
    )
    for name in names:
        if name == _SHARED_LAYOUT_DIR and models_ready(other, model_root):
            continue
        directory = model_root / name
        if directory.is_symlink():
            directory.unlink()
        elif directory.exists():
            shutil.rmtree(directory)
