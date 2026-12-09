"""Expose the app's actions to the web page.

Every public method is callable from JavaScript as ``pywebview.api.<name>``; the page receives
the returned dictionary. A failure comes back as ``{"error": <text key>, "details": <text>}``
so the page can show a translated message. Private members are not exposed.
"""

from __future__ import annotations

import json
import logging
import sys
import threading
import webbrowser
from collections.abc import Callable
from pathlib import Path
from typing import cast

import webview
from PIL import Image, ImageGrab
from webview.dom import DOMEventHandler

from . import APP_NAME, SUPPORT_EMBED_URL, SUPPORT_URL, __version__
from .catalog import CatalogModel, availability, listing, load_catalog, size_for
from .convert import SUPPORTED_SUFFIXES
from .export_files import documents_folder, open_file, safe_stem, show_in_folder, unique_path
from .extra_models import read_snapshot, uses_fast, write_snapshot
from .model_manager import ModelBusyError, ModelManager
from .models import models_ready
from .notice import load_notice
from .settings import (
    ICONS,
    LANGUAGE_CODES,
    LANGUAGES,
    OUTPUT_CHOICES,
    OUTPUT_FORMATS,
    PREVIEW_ONLY,
    SPEEDS,
    THEMES,
    Language,
    OutputChoice,
    OutputFormat,
    Settings,
    app_dirs,
    clean_label,
    is_model_id,
    save_settings,
)
from .source_info import SourceInfo, describe_source, is_supported
from .texts import t, texts_for
from .updates import RELEASES_PAGE, check_for_update
from .workflow import Job, Workflow, WorkflowBusyError

LOG = logging.getLogger("unscan")
_LINKS = {"support": SUPPORT_URL, "release": RELEASES_PAGE}


def _error(key: str, details: str = "") -> dict[str, object]:
    return {"error": key, "details": details}


def _usable_model(value: object) -> str | None:
    """Return a model id that is built in or downloaded, otherwise None."""
    if not is_model_id(value):
        return None
    model = cast(str, value)
    return model if model in SPEEDS or read_snapshot(model, app_dirs().models) else None


def _format(value: object) -> OutputFormat | None:
    """Return a file format; "preview" is not one, nothing can be saved in it."""
    return cast(OutputFormat, value) if value in OUTPUT_FORMATS else None


def _choice(value: object) -> OutputChoice | None:
    """Return what the user may ask for: a file format or the preview only."""
    return cast(OutputChoice, value) if value in OUTPUT_CHOICES else None


class Api:
    """The bridge between the web page and the Python code."""

    def __init__(self, settings: Settings) -> None:
        """Keep the settings and start with no file chosen."""
        self._settings = settings
        self._workflow = Workflow()
        self._models = ModelManager()
        self._source: Path | Image.Image | None = None
        self._info: SourceInfo | None = None
        self._folder: Path | None = None  # set when the user picks a folder
        self._bound = False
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

    # ----- choosing the input ----------------------------------------------------------------

    def choose_file(self) -> dict[str, object]:
        """Show the system file dialog and accept the chosen file."""
        label = t("step.file", self._settings.language)
        pattern = ";".join(f"*{suffix}" for suffix in sorted(SUPPORTED_SUFFIXES))
        chosen = self._window().create_file_dialog(
            webview.FileDialog.OPEN, file_types=(f"{label} ({pattern})",)
        )
        return self._accept(Path(chosen[0])) if chosen else {"cancelled": True}

    def paste_image(self) -> dict[str, object]:
        """Accept an image or a file copied to the clipboard."""
        try:
            clipboard = ImageGrab.grabclipboard()
        except (OSError, NotImplementedError):  # Linux needs wl-paste or xclip installed
            clipboard = None
        if isinstance(clipboard, Image.Image):
            return self._accept(clipboard)
        if isinstance(clipboard, list) and clipboard:
            files = [Path(item) for item in clipboard]
            usable = next((path for path in files if is_supported(path)), None)
            return self._accept(usable) if usable else _error("error.unsupported")
        return _error("error.clipboard_empty")

    def clear(self) -> dict[str, object]:
        """Forget the chosen file and any result."""
        self._workflow.reset()
        self._source = self._info = None
        return {}

    def choose_folder(self, name: str = "") -> dict[str, object]:
        """Let the user pick where the result is saved; ``name`` is the file name typed so far."""
        chosen = self._window().create_file_dialog(
            webview.FileDialog.FOLDER, directory=str(self._output_folder())
        )
        if not chosen:
            return {"cancelled": True}
        self._folder = Path(chosen[0])
        return self.plan(self._settings.output_format, name)

    def plan(self, output_format: str, name: str = "") -> dict[str, object]:
        """Return the folder and the file name the result would get.

        Args:
            output_format: A file format, or "preview" (then no file is planned).
            name: The file name the user typed, without the extension; empty for the default.

        Returns:
            ``folder``, ``stem`` (the name after removing characters a file name cannot hold),
            ``name`` (the free file name with its extension, empty for the preview) and
            ``renamed`` (that file exists already, so ``name`` has a number added).
        """
        choice = _choice(output_format)
        if choice is None:
            return _error("error.generic", output_format)
        folder = self._output_folder()
        stem = self._stem(name, choice)
        if choice == PREVIEW_ONLY:
            return {"folder": str(folder), "stem": stem, "name": "", "renamed": False}
        file_name = unique_path(folder, stem, choice).name
        return {
            "folder": str(folder),
            "stem": stem,
            "name": file_name,
            "renamed": file_name != f"{stem}.{choice}",
        }

    # ----- converting and saving -------------------------------------------------------------

    def start_convert(self, model: str, output_format: str, name: str = "") -> dict[str, object]:
        """Start converting the chosen file with the given model and output.

        Args:
            model: A built-in or installed model.
            output_format: A file format, or "preview" to save nothing.
            name: The file name the user typed, without the extension; empty for the default.
        """
        if self._source is None:
            return _error("error.unreadable")
        usable, choice = _usable_model(model), _choice(output_format)
        if usable is None or choice is None:
            return _error("error.generic", f"{model}/{output_format}")
        model = usable
        if not models_ready(model):
            return _error("error.models_missing")
        if uses_fast(model, app_dirs().models) and not models_ready("hare"):
            return _error("error.needs_fast")
        job = Job(
            source=self._source,
            model=model,
            language=self._settings.language,
            output_format=choice,
            folder=self._output_folder(),
            stem=self._stem(name, choice),
        )
        try:
            self._workflow.start(job)
        except WorkflowBusyError:
            return _error("busy.refused")
        return {}

    def poll(self) -> dict[str, object]:
        """Return the progress or the result of the conversion."""
        return self._workflow.status()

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

    # ----- models ----------------------------------------------------------------------------

    def catalog(self) -> dict[str, object]:
        """List the models the user can add from the project website.

        With the switch off, the list is empty and the app stays offline.
        """
        try:
            models = load_catalog(self._settings.online_catalog)
        except (OSError, ValueError):
            LOG.exception("Could not read the model catalogue")
            return _error("catalog.failed")
        self._catalog = {model.id: model for model in models}
        installed = {
            name for name, info in self._models.overview().items() if info.get("installed")
        }
        rows = listing(models, installed, language=self._settings.language)
        return {"models": rows}

    def set_model_label(self, model: str, name: str, icon: str) -> dict[str, object]:
        """Give a model a name and a picture; empty values restore the defaults."""
        if _usable_model(model) is None:
            return _error("error.generic", f"unknown model {model!r}")
        label = clean_label(name, icon)
        with self._settings_lock:  # see _save: never write an older copy over a newer choice
            if label:
                self._settings.model_labels[model] = label
            else:
                self._settings.model_labels.pop(model, None)
            save_settings(self._settings)
        return {"labels": self._settings.model_labels}

    def download_model(self, model: str) -> dict[str, object]:
        """Start downloading a built-in model, or an extra one the catalogue list showed."""
        if not is_model_id(model):
            return _error("error.generic", model)
        if model not in SPEEDS:
            error = self._prepare_extra(model)
            if error:
                return error
        try:
            self._models.start(model)
        except ModelBusyError:
            return _error("models.busy")
        except OSError as exc:
            LOG.exception("Could not start the model download")
            return _error("models.failed", str(exc))
        return {}

    def download_status(self) -> dict[str, object]:
        """Return the download progress and the model list."""
        return {**self._models.poll(), "models": self._models.overview()}

    def cancel_download(self) -> dict[str, object]:
        """Stop the running download."""
        self._models.cancel()
        return {"models": self._models.overview()}

    def delete_model(self, model: str) -> dict[str, object]:
        """Remove a model from the disk."""
        if _usable_model(model) is None:
            return _error("error.generic", model)
        if self._workflow.busy:
            return _error("models.busy")
        try:
            self._models.delete(model)
        except ModelBusyError:
            return _error("models.busy")
        except OSError as exc:
            return _error("error.save_failed", str(exc))
        with self._settings_lock:
            if self._settings.model_labels.pop(model, None) is not None:
                save_settings(self._settings)
        return {"models": self._models.overview(), "labels": self._settings.model_labels}

    def shutdown(self) -> None:
        """Stop background work; the window calls this when it closes."""
        self._workflow.cancel()
        self._models.stop()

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

    def _prepare_extra(self, model: str) -> dict[str, object] | None:
        """Store the description of an extra model before its download; return an error or None."""
        entry = self._catalog.get(model)
        if entry is None:
            return _error("error.generic", f"{model} is not in the list that was shown")
        engine, reason = availability(entry, fast_ready=models_ready("hare"))
        if engine is None:
            if reason == "needs_fast":
                return _error("error.needs_fast")
            return _error("error.generic", f"{model} cannot run here: {reason}")
        try:
            write_snapshot(entry, engine, size_for(entry, engine), app_dirs().models)
        except OSError as exc:
            LOG.exception("Could not store the model description")
            return _error("models.failed", str(exc))
        return None

    @staticmethod
    def _window() -> webview.Window:
        return webview.windows[0]

    def _output_folder(self) -> Path:
        if self._folder is not None:
            return self._folder
        if isinstance(self._source, Path):
            return self._source.parent
        return documents_folder()

    def _default_stem(self) -> str:
        """The name of the chosen file, or the name given to a pasted image."""
        fallback = t("file.pasted_name", self._settings.language)
        if isinstance(self._source, Path):
            return safe_stem(self._source.name, fallback)
        return safe_stem(fallback, "document")

    def _stem(self, typed: str, choice: OutputChoice) -> str:
        """Return the file name for the result: what the user typed, or the default.

        A trailing extension the user typed is dropped when it is the one the file will get.
        """
        text = typed.strip()
        if choice != PREVIEW_ONLY and text.lower().endswith(f".{choice}"):
            text = text[: -len(choice) - 1]
        return safe_stem(text, self._default_stem(), drop_extension=False)

    def _accept(self, source: Path | Image.Image) -> dict[str, object]:
        if self._workflow.status().get("phase") == "converting":
            return _error("busy.refused")
        if isinstance(source, Path) and not is_supported(source):
            return _error("error.unsupported")
        try:
            info = describe_source(source, t("file.pasted_name", self._settings.language))
        except (OSError, ValueError) as exc:
            return _error("error.unreadable", str(exc))
        self._workflow.reset()
        self._source, self._info = source, info
        return {"file": info.as_dict(), **self.plan(self._settings.output_format)}

    def _with_saved(self, action: Callable[[Path], None]) -> dict[str, object]:
        path = self._workflow.saved_path()
        if path is None:
            return _error("error.open_failed")
        try:
            action(path)
        except OSError as exc:
            return _error("error.open_failed", str(exc))
        return {}

    def _bind_drop(self) -> None:
        """Listen for files dropped on the window; the page itself only draws the highlight."""
        if self._bound:
            return
        self._bound = True
        try:
            document = self._window().dom.document
            document.events.drop += DOMEventHandler(self._on_drop, True, True)
        except Exception:  # noqa: BLE001 - without drops the file dialog and Ctrl+V still work
            LOG.exception("Could not listen for dropped files")

    def _on_drop(self, event: dict[str, object]) -> None:
        transfer = cast(dict[str, list[dict[str, str]]], event.get("dataTransfer") or {})
        files = transfer.get("files", [])
        paths = [Path(f["pywebviewFullPath"]) for f in files if f.get("pywebviewFullPath")]
        usable = next((path for path in paths if is_supported(path)), None)
        if usable is not None:
            result = self._accept(usable)
        elif paths:
            result = _error("error.unsupported")
        else:
            return
        self._window().evaluate_js(f"window.OTG && OTG.onFileChosen({json.dumps(result)})")
