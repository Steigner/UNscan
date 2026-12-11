"""Manage the bridge's ordered input list and its output plan."""

from __future__ import annotations

import logging
import re
import threading
from itertools import count
from pathlib import Path
from typing import cast

import webview
from PIL import Image, ImageGrab
from webview.dom import DOMEventHandler

from .convert import SUPPORTED_SUFFIXES
from .export_files import documents_folder, safe_stem, unique_path
from .links import parse_links
from .settings import OUTPUT_CHOICES, PREVIEW_ONLY, OutputChoice, Settings
from .source_info import (
    MAX_SOURCES,
    CapturedPage,
    Source,
    SourceInfo,
    describe_source,
    is_supported,
    link_stem,
)
from .texts import t
from .ui_models import error
from .workflow import Workflow

LOG = logging.getLogger("unscan")
# The answer of ``_append_one`` for an item that is listed already (compared by identity).
_DUPLICATE: dict[str, object] = {"error": "duplicate"}


def output_choice(value: str) -> OutputChoice | None:
    """Return a file format or the preview choice if supported."""
    return cast(OutputChoice, value) if value in OUTPUT_CHOICES else None


def _natural_name(path: Path) -> list[str | int]:
    return [
        int(part) if part.isdecimal() else part for part in re.split(r"(\d+)", path.name.lower())
    ]


class SourcesApi:
    """Add and arrange sources and plan their output; mixed into the main bridge."""

    _settings: Settings
    _workflow: Workflow

    def __init__(self) -> None:
        """Start with an empty source list."""
        self._sources: list[tuple[Source, SourceInfo]] = []
        self._ids = count(1)
        self._folder: Path | None = None
        self._bound = False
        self._sources_lock = threading.RLock()
        self._drop_ids = count(1)
        self._drops: dict[int, list[Path]] = {}

    def choose_file(self) -> dict[str, object]:
        """Append the supported files from the system file dialog in natural order."""
        if self._converting():
            return error("busy.refused")
        label = t("step.file", self._settings.language)
        pattern = ";".join(f"*{suffix}" for suffix in sorted(SUPPORTED_SUFFIXES))
        chosen = self._window().create_file_dialog(
            webview.FileDialog.OPEN, allow_multiple=True, file_types=(f"{label} ({pattern})",)
        )
        if not chosen:
            return {"cancelled": True}
        return self._append(sorted(map(Path, chosen), key=_natural_name), "error.unsupported")

    def paste_image(self) -> dict[str, object]:
        """Append the image or the copied files from the clipboard."""
        if self._converting():
            return error("busy.refused")
        try:
            clipboard = ImageGrab.grabclipboard()
        except (OSError, NotImplementedError):  # Linux needs wl-paste or xclip installed
            clipboard = None
        if isinstance(clipboard, Image.Image):
            return self._append([clipboard], "error.clipboard_empty")
        if isinstance(clipboard, list) and clipboard:
            return self._append(list(map(Path, clipboard)), "error.unsupported")
        return error("error.clipboard_empty")

    def add_links(self, text: str) -> dict[str, object]:
        """Append the web addresses in the pasted text without fetching them."""
        urls = parse_links(text)
        return self._append(urls, "error.link_invalid", len(text.split()) - len(urls))

    def add_dropped(self, drop_id: int, refuse: bool = False) -> dict[str, object]:
        """Consume one native drop when the page reaches it in the source queue.

        Args:
            drop_id: The id sent with the native drop notification.
            refuse: Whether the page was still showing conversion progress.
        """
        with self._sources_lock:
            paths = self._drops.pop(drop_id, None)
            if paths is None:
                return {"cancelled": True}
            if refuse or not paths:
                return error("busy.refused")
            return self._append(list(paths), "error.unsupported")

    def remove_source(self, id: str) -> dict[str, object]:
        """Remove the item with this id and return the new list."""
        with self._sources_lock:
            if self._converting():
                return error("busy.refused")
            self._sources = [(source, info) for source, info in self._sources if info.id != id]
            return self._changed()

    def move_source(self, id: str, step: int) -> dict[str, object]:
        """Move the item up or down by one position."""
        with self._sources_lock:
            if self._converting():
                return error("busy.refused")
            if type(step) is not int or step not in (-1, 1):
                return error("error.generic", "A source moves one position at a time.")
            index = next((i for i, (_, info) in enumerate(self._sources) if info.id == id), -1)
            target = index + step
            if index != -1 and 0 <= target < len(self._sources):
                self._sources.insert(target, self._sources.pop(index))
            return self._changed()

    def clear(self) -> dict[str, object]:
        """Forget the sources and any result; a running conversion is cancelled, as before."""
        with self._sources_lock:
            self._sources.clear()
            self._folder = None
            return self._changed()

    def choose_folder(self, name: str = "") -> dict[str, object]:
        """Let the user pick where the result is saved."""
        with self._sources_lock:
            folder = self._output_folder()
        chosen = self._window().create_file_dialog(webview.FileDialog.FOLDER, directory=str(folder))
        if not chosen:
            return {"cancelled": True}
        with self._sources_lock:
            self._folder = Path(chosen[0])
            return self.plan(self._settings.output_format, name)

    def plan(self, output_format: str, name: str = "") -> dict[str, object]:
        """Return the folder, stem and available name the result would get."""
        with self._sources_lock:
            choice = output_choice(output_format)
            if choice is None:
                return error("error.generic", output_format)
            folder = self._output_folder()
            stem = self._stem(name, choice)
            if choice == PREVIEW_ONLY or not self._sources:
                return {"folder": str(folder), "stem": stem, "name": "", "renamed": False}
            file_name = unique_path(folder, stem, choice).name
            return {
                "folder": str(folder),
                "stem": stem,
                "name": file_name,
                "renamed": file_name != f"{stem}.{choice}",
            }

    @staticmethod
    def _window() -> webview.Window:
        return webview.windows[0]

    def _converting(self) -> bool:
        return self._workflow.status().get("phase") == "converting"

    def _output_folder(self) -> Path:
        if self._folder is not None:
            return self._folder
        for source, _ in self._sources:
            if isinstance(source, Path):
                return source.parent
        return documents_folder()

    def _default_stem(self) -> str:
        if not self._sources:
            return ""
        source, info = self._sources[0]
        if isinstance(source, str):
            return link_stem(source)
        # A dot in a page title is part of the title, not the start of an extension.
        page = isinstance(source, CapturedPage)
        return safe_stem(info.name, "document", drop_extension=not page)

    def _stem(self, typed: str, choice: OutputChoice) -> str:
        text = typed.strip()
        if choice != PREVIEW_ONLY and text.lower().endswith(f".{choice}"):
            text = text[: -len(choice) - 1]
        return safe_stem(text, self._default_stem(), drop_extension=False)

    def _changed(self, skipped: int = 0) -> dict[str, object]:
        self._workflow.reset()
        return self._source_answer(skipped)

    def _source_answer(self, skipped: int = 0) -> dict[str, object]:
        return {
            "sources": [info.as_dict() for _, info in self._sources],
            **self.plan(self._settings.output_format),
            "skipped": skipped,
        }

    def _append(
        self, candidates: list[Source], empty_key: str, skipped: int = 0
    ) -> dict[str, object]:
        with self._sources_lock:
            if self._converting():
                return error("busy.refused")
            start = len(self._sources)
            problem = error(empty_key)
            duplicates = 0
            for source in candidates:
                rejected = self._append_one(source)
                if rejected is _DUPLICATE:
                    duplicates += 1
                elif rejected is not None and problem["error"] != "sources.too_many":
                    problem = rejected
                skipped += rejected is not None
            if len(self._sources) > start:
                return self._changed(skipped)
            if duplicates and duplicates == len(candidates):
                return {**self._source_answer(skipped), "changed": False}
            return problem

    def _append_one(self, source: Source) -> dict[str, object] | None:
        """Add one source; return why it was not added (``_DUPLICATE`` if it is listed)."""
        if isinstance(source, Path) and not is_supported(source):
            return error("error.unsupported")
        if isinstance(source, (Path, str)) and any(source == old for old, _ in self._sources):
            return _DUPLICATE
        if len(self._sources) == MAX_SOURCES:
            return error("sources.too_many")
        try:
            pasted = t("file.pasted_name", self._settings.language)
            info = describe_source(source, pasted, f"s{next(self._ids)}")
        except (OSError, ValueError) as exc:
            return error("error.unreadable", str(exc))
        self._sources.append((source, info))
        return None

    def _bind_drop(self) -> None:
        if self._bound:
            return
        self._bound = True
        try:
            document = self._window().dom.document
            document.events.drop += DOMEventHandler(self._on_drop, True, True)
        except Exception:  # noqa: BLE001 - the file dialog and Ctrl+V still work
            LOG.exception("Could not listen for dropped files")

    def _on_drop(self, event: dict[str, object]) -> None:
        transfer = cast(dict[str, list[dict[str, str]]], event.get("dataTransfer") or {})
        paths = [
            Path(item["pywebviewFullPath"])
            for item in transfer.get("files", [])
            if item.get("pywebviewFullPath")
        ]
        if paths:
            with self._sources_lock:
                drop_id = next(self._drop_ids)
                # Remember a refusal even if the worker ends before the page gets this drop.
                self._drops[drop_id] = [] if self._converting() else paths
            try:
                self._window().evaluate_js(f"window.OTG && OTG.onFilesDropped({drop_id})")
            except Exception:  # noqa: BLE001 - the window may have closed before delivery
                with self._sources_lock:
                    self._drops.pop(drop_id, None)
                LOG.exception("Could not notify the page of dropped files")
