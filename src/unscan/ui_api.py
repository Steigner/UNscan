"""Expose the app's actions to the web page.

Every public method is callable from JavaScript as ``pywebview.api.<name>``; the page receives
the returned dictionary. A failure comes back as ``{"error": <text key>, "details": <text>}``
so the page can show a translated message. Private members are not exposed.
"""

from __future__ import annotations

import logging
import sys
import threading
import webbrowser
from collections.abc import Callable
from pathlib import Path
from typing import cast

from . import APP_NAME, SUPPORT_EMBED_URL, SUPPORT_URL, __version__
from .catalog import CatalogModel
from .export_files import documents_folder, open_file, show_in_folder
from .model_manager import ModelManager
from .models import models_ready
from .notice import load_notice
from .settings import (
    ICONS,
    LANGUAGE_CODES,
    LANGUAGES,
    OUTPUT_CHOICES,
    OUTPUT_FORMATS,
    THEMES,
    Language,
    OutputFormat,
    Settings,
    app_dirs,
    save_settings,
)
from .source_info import CapturedPage
from .texts import texts_for
from .ui_browser_api import BrowserApi
from .ui_models import ModelsApi
from .ui_models import error as _error
from .ui_models import usable_model as _usable_model
from .ui_sources import output_choice
from .updates import RELEASES_PAGE, check_for_update
from .workflow import Job, Workflow, WorkflowBusyError

LOG = logging.getLogger("unscan")
_LINKS = {"support": SUPPORT_URL, "release": RELEASES_PAGE}
_CLOSE_TIMEOUT = 3.0


def _format(value: object) -> OutputFormat | None:
    """Return a file format; "preview" is not one, nothing can be saved in it."""
    return cast(OutputFormat, value) if value in OUTPUT_FORMATS else None


class Api(ModelsApi, BrowserApi):
    """The bridge between the web page and the Python code."""

    def __init__(self, settings: Settings) -> None:
        """Keep the settings and start with no sources."""
        super().__init__()
        self._settings = settings
        self._workflow = Workflow()
        self._models = ModelManager()
        self._catalog: dict[str, CatalogModel] = {}  # what the last "Add a model" list showed
        self._settings_lock = threading.Lock()  # held by every change and save of the settings

    # ----- start-up and settings -------------------------------------------------------------

    def bootstrap(self) -> dict[str, object]:
        """Return everything the page needs to draw its first screen."""
        self._bind_drop()
        settings = self._settings
        return {
            "app_name": APP_NAME,
            "version": __version__,
            "platform": sys.platform,
            "paste": "⌘V" if sys.platform == "darwin" else "Ctrl+V",
            "support_embed": SUPPORT_EMBED_URL,
            "language": settings.language,
            "languages": LANGUAGES,
            "texts": texts_for(settings.language),
            "settings": {
                "model": _usable_model(settings.model) or "hare",
                "output_format": settings.output_format,
                "auto_update": settings.auto_update,
                "online_catalog": settings.online_catalog,
                "theme": settings.theme,
            },
            "labels": settings.model_labels,
            "icons": list(ICONS),
            "models": self._models.overview(),
            **self.fast_state(),
            "models_path": str(app_dirs().models),
            "folder": str(documents_folder()),
        }

    def set_language(self, code: str) -> dict[str, object]:
        """Switch the interface language and remember it."""
        if code not in LANGUAGE_CODES:
            return _error("error.generic", f"unknown language {code!r}")
        failed = self._save("language", cast(Language, code))
        return failed or {"texts": texts_for(code)}

    def set_option(self, name: str, value: object) -> dict[str, object]:
        """Remember the model, output format, update choice, online catalogue choice or theme."""
        allowed: dict[str, tuple[object, ...]] = {
            "output_format": OUTPUT_CHOICES,
            "auto_update": (True, False),
            "online_catalog": (True, False),
            "theme": THEMES,
        }
        known = (
            _usable_model(value) is not None if name == "model" else value in allowed.get(name, ())
        )
        # 1 == True in Python, so the switches must be checked for real booleans.
        if not known or (name in ("auto_update", "online_catalog") and not isinstance(value, bool)):
            return _error("error.generic", f"bad option {name}={value!r}")
        return self._save(name, value) or {}

    def notice(self) -> dict[str, object]:
        """Return the third-party licence notice as chapters, one per licence."""
        try:
            return load_notice()
        except (OSError, ValueError):
            LOG.exception("Could not read the licence notice")
            return {"intro": "", "chapters": []}

    def open_link(self, name: str) -> None:
        """Open a known web page in the user's browser."""
        if name in _LINKS:
            webbrowser.open(_LINKS[name])

    def check_update(self) -> dict[str, object]:
        """Look for a newer release; the page calls this only when the user allowed it."""
        try:
            release = check_for_update(__version__)
        except (OSError, ValueError):
            LOG.exception("Update check failed")
            return {"state": "failed"}
        if release is None:
            return {"state": "latest"}
        return {"state": "available", "version": release.version}

    # ----- converting and saving -------------------------------------------------------------

    def start_convert(self, model: str, output_format: str, name: str = "") -> dict[str, object]:
        """Start converting the ordered source list with the given model and output.

        Args:
            model: A built-in or installed model.
            output_format: A file format, or "preview" to save nothing.
            name: The file name the user typed, without the extension; empty for the default.
        """
        with self._sources_lock:
            if self._converting():
                return _error("busy.refused")
            if not self._sources:
                return _error("error.unreadable")
            usable, choice = _usable_model(model), output_choice(output_format)
            if usable is None or choice is None:
                return _error("error.generic", f"{model}/{output_format}")
            sources = tuple(source for source, _ in self._sources)
            # Web pages are read without a model.
            page = isinstance(sources[0], (str, CapturedPage))
            if len(sources) == 1 and not page and not models_ready(usable):
                return _error("error.models_missing")
            job = Job(
                sources=sources,
                model=usable,
                language=self._settings.language,
                output_format=choice,
                folder=self._output_folder(),
                stem=self._stem(name, choice),
                fast=self._settings.fast_options(),
            )
            try:
                self._workflow.start(job)
            except WorkflowBusyError:
                return _error("busy.refused")
        return {}

    def poll(self) -> dict[str, object]:
        """Return conversion status and, when idle, the current list for the form."""
        with self._sources_lock:
            status = self._workflow.status()
            if status["phase"] == "idle":
                status.update(self._source_answer())
            return status

    def cancel(self) -> dict[str, object]:
        """Stop the running conversion."""
        self._workflow.cancel()
        return {}

    def save_as(self, output_format: str) -> dict[str, object]:
        """Save the converted document in one more format."""
        from .export_other import NoTablesError

        fmt = _format(output_format)
        if fmt is None:
            return _error("error.generic", output_format)
        try:
            path = self._workflow.save_as(fmt)
        except NoTablesError:
            return _error("result.no_tables")
        except ValueError as exc:
            return _error("error.cell_too_long", str(exc))
        except (OSError, LookupError) as exc:
            return _error("error.save_failed", str(exc))
        return {"name": path.name, "path": str(path)}

    def open_saved(self) -> dict[str, object]:
        """Open the saved file in its default program."""
        return self._with_saved(open_file)

    def show_saved(self) -> dict[str, object]:
        """Show the saved file in the file manager."""
        return self._with_saved(show_in_folder)

    def shutdown(self) -> None:
        """Stop background work; the window calls this when it closes."""
        self._workflow.cancel()
        self._models.stop()
        # A link download may need a socket timeout before it can clean up its temporary files.
        self._workflow.wait(_CLOSE_TIMEOUT)
        self._browser.cleanup()

    # ----- internals -------------------------------------------------------------------------

    def _save(self, name: str, value: object) -> dict[str, object] | None:
        """Change one setting and save all of them; on failure keep the old value.

        pywebview runs bridge calls on several threads, so one lock keeps a slower save from
        writing an older copy over a newer choice (such as switching the online list off).
        """
        with self._settings_lock:
            previous = getattr(self._settings, name)
            setattr(self._settings, name, value)
            try:
                save_settings(self._settings)
            except OSError as exc:
                setattr(self._settings, name, previous)
                return _error("settings.save_failed", str(exc))
        return None

    def _with_saved(self, action: Callable[[Path], None]) -> dict[str, object]:
        path = self._workflow.saved_path()
        if path is None:
            return _error("error.open_failed")
        try:
            action(path)
        except OSError as exc:
            return _error("error.open_failed", str(exc))
        return {}
