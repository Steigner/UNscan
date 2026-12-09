"""Track the one running model download and guard changes to the model store.

This module must not import any user-interface library.
"""

from __future__ import annotations

import logging
import threading
from typing import TYPE_CHECKING

from .extra_models import installed_extras
from .fast_options import ADDON_SIZES_MB, READERS, addon_ready, reader_available
from .models import delete_models, download_size_mb, models_ready, start_download
from .settings import SPEEDS, app_dirs

if TYPE_CHECKING:
    from .models import DownloadJob

LOG = logging.getLogger(__name__)


class ModelBusyError(Exception):
    """Another download or delete is changing the model store."""


class ModelManager:
    """Start, poll, cancel and delete models; only one change runs at a time."""

    def __init__(self) -> None:
        """Start without a download."""
        self._lock = threading.Lock()
        self._job: DownloadJob | None = None
        self._model: str | None = None
        self._deleting = False
        self._finished: dict[str, object] | None = None

    def overview(self) -> dict[str, dict[str, object]]:
        """Describe every usable model: the built-in ones, then the downloaded extra ones.

        Built-in models are listed even when missing, with the size of their download. An extra
        model is listed only when it is installed, with what its description announced.
        """
        models: dict[str, dict[str, object]] = {
            speed: {
                "installed": models_ready(speed),
                "size_mb": download_size_mb(speed),
                "builtin": True,
            }
            for speed in SPEEDS
        }
        for entry in installed_extras(app_dirs().models):
            models[str(entry["id"])] = {**entry, "installed": True, "builtin": False}
        return models

    @staticmethod
    def fast_addons() -> dict[str, object]:
        """Describe the options of the Fast model this computer can use.

        Returns:
            ``addons``: each add-on with ``installed`` and its download ``size_mb``; ``readers``:
            the text readers that can run here (macOS Vision only on a Mac).
        """
        root = app_dirs().models
        addons = {
            addon: {"installed": addon_ready(addon, root), "size_mb": size}
            for addon, size in ADDON_SIZES_MB.items()
        }
        return {"addons": addons, "readers": [r for r in READERS if reader_available(r)]}

    def start(self, model: str) -> None:
        """Begin downloading a model in a child process.

        Raises:
            ModelBusyError: A download or delete is already running.
            OSError: The child process cannot be started.
        """
        with self._lock:
            if self._job is not None or self._deleting:
                raise ModelBusyError
            self._job = start_download(model)
            self._model = model
            self._finished = None

    def poll(self) -> dict[str, object]:
        """Report the download: ``idle``, ``running`` with progress, ``done`` or ``error``."""
        with self._lock:
            job = self._job
            if job is None:
                return self._finished or {"state": "idle"}
            try:
                status = job.poll()
            except Exception:
                LOG.exception("Could not poll the model download")
                return {"state": "running", "model": self._model, "progress": None}
            if status.done or status.error:
                if status.error:
                    LOG.error("Model download (%s): %s", self._model, status.error)
                state = "error" if status.error else "done"
                self._finished = {"state": state, "model": self._model}
                self._job = None
                return self._finished
            return {"state": "running", "model": self._model, "progress": status.progress}

    def cancel(self) -> None:
        """Stop the running download; a finished one is left alone."""
        with self._lock:
            job, self._job = self._job, None
            self._finished = None
        if job is not None:
            job.cancel()

    def delete(self, model: str) -> None:
        """Remove a model from the disk.

        Raises:
            ModelBusyError: A download or another delete is running.
            OSError: A file could not be removed.
        """
        with self._lock:
            if self._job is not None or self._deleting:
                raise ModelBusyError
            self._deleting = True
        try:
            delete_models(model)
        finally:
            self._deleting = False

    def stop(self) -> None:
        """Stop any download when the app closes."""
        self.cancel()
