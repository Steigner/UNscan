"""The bridge methods about models: the built-in ones, the extra ones and the Fast model's options.

``ui_api.Api`` inherits them, so every public method here is callable from JavaScript as
``pywebview.api.<name>`` too. A failure comes back as ``{"error": <text key>, "details": <text>}``.
This module must not import pywebview, so that it can be tested without a window.
"""

from __future__ import annotations

import logging
import threading
from dataclasses import asdict
from typing import TYPE_CHECKING, cast

from .catalog import CatalogModel, availability, listing, load_catalog, size_for
from .extra_models import read_snapshot, write_snapshot
from .fast_options import (
    READERS,
    TABLE_MODES,
    FastOptions,
    addon_of,
    addon_ready,
    missing,
)
from .model_manager import ModelBusyError, ModelManager
from .models import models_ready
from .settings import SPEEDS, Settings, app_dirs, clean_label, is_model_id, save_settings

if TYPE_CHECKING:
    from .workflow import Workflow

LOG = logging.getLogger("unscan")
_FAST_NAMES = ("fast_reader", "fast_tables", "fast_formulas")


def error(key: str, details: str = "") -> dict[str, object]:
    """Return the answer the page turns into a translated message."""
    return {"error": key, "details": details}


def usable_model(value: object) -> str | None:
    """Return a model id that is built in or downloaded, otherwise None."""
    if not is_model_id(value):
        return None
    model = cast(str, value)
    return model if model in SPEEDS or read_snapshot(model, app_dirs().models) else None


def _usable_parts(options: FastOptions) -> FastOptions:
    """Replace each part of the options that cannot run here with its default."""
    lacking = set(missing(options, app_dirs().models))
    default = FastOptions()
    return FastOptions(
        reader=default.reader if options.reader in lacking else options.reader,
        tables=default.tables if options.tables in lacking else options.tables,
        formulas=options.formulas and "codeformula" not in lacking,
    )


def _fast_choice_ok(name: str, value: object) -> bool:
    """Tell whether one option of the Fast model may be chosen: it exists and can run here."""
    if name == "fast_formulas":
        return isinstance(value, bool) and (
            not value or addon_ready("codeformula", app_dirs().models)
        )
    if value not in (READERS if name == "fast_reader" else TABLE_MODES):
        return False
    probe = (
        FastOptions(reader=str(value)) if name == "fast_reader" else FastOptions(tables=str(value))
    )
    return not missing(probe, app_dirs().models)


class ModelsApi:
    """Download, delete, label and configure models; mixed into ``ui_api.Api``."""

    _settings: Settings
    _models: ModelManager
    _workflow: Workflow
    _catalog: dict[str, CatalogModel]  # what the last "Add a model" list showed
    _settings_lock: threading.Lock  # held by every change and save of the settings

    def fast_state(self) -> dict[str, object]:
        """Return the Fast model's options and what this computer can offer for them.

        Options whose files are gone (or macOS Vision elsewhere than on a Mac) go back to their
        defaults first, so the page never shows a choice that cannot run.
        """
        self._settle_fast_options()
        return {"fast": asdict(self._settings.fast_options()), **self._models.fast_addons()}

    def set_fast_option(self, name: str, value: object) -> dict[str, object]:
        """Choose the Fast model's text reader, table reader, or whether it reads formulas."""
        # 1 == True in Python, so the formula switch must be checked for a real boolean.
        if name not in _FAST_NAMES or not _fast_choice_ok(name, value):
            return error("error.generic", f"bad option {name}={value!r}")
        with self._settings_lock:
            previous = getattr(self._settings, name)
            setattr(self._settings, name, value)
            try:
                save_settings(self._settings)
            except OSError as exc:
                setattr(self._settings, name, previous)
                return error("settings.save_failed", str(exc))
        return self.fast_state()

    def catalog(self) -> dict[str, object]:
        """List the models the user can add from the project website.

        With the switch off, the list is empty and the app stays offline.
        """
        try:
            models = load_catalog(self._settings.online_catalog)
        except (OSError, ValueError):
            LOG.exception("Could not read the model catalogue")
            return error("catalog.failed")
        self._catalog = {model.id: model for model in models}
        installed = {
            name for name, info in self._models.overview().items() if info.get("installed")
        }
        rows = listing(models, installed, language=self._settings.language)
        return {"models": rows}

    def set_model_label(self, model: str, name: str, icon: str) -> dict[str, object]:
        """Give a model a name and a picture; empty values restore the defaults."""
        if usable_model(model) is None:
            return error("error.generic", f"unknown model {model!r}")
        label = clean_label(name, icon)
        with self._settings_lock:  # never write an older copy over a newer choice
            if label:
                self._settings.model_labels[model] = label
            else:
                self._settings.model_labels.pop(model, None)
            save_settings(self._settings)
        return {"labels": self._settings.model_labels}

    def download_model(self, model: str) -> dict[str, object]:
        """Start downloading a built-in model, an option of the Fast model, or an extra model.

        Args:
            model: ``hare``, ``turtle``, ``fast_<add-on>`` (needs Fast installed), or the id of a
                model the catalogue list showed.
        """
        if not is_model_id(model):
            return error("error.generic", model)
        if addon_of(model):
            if not models_ready("hare"):
                return error("error.generic", f"{model} needs the Fast model")
        elif model not in SPEEDS:
            problem = self._prepare_extra(model)
            if problem:
                return problem
        try:
            self._models.start(model)
        except ModelBusyError:
            return error("models.busy")
        except OSError as exc:
            LOG.exception("Could not start the model download")
            return error("models.failed", str(exc))
        return {}

    def download_status(self) -> dict[str, object]:
        """Return the download progress, the model list and the Fast model's options."""
        return {**self._models.poll(), "models": self._models.overview(), **self.fast_state()}

    def cancel_download(self) -> dict[str, object]:
        """Stop the running download."""
        self._models.cancel()
        return {"models": self._models.overview()}

    def delete_model(self, model: str) -> dict[str, object]:
        """Remove a model or an option of the Fast model from the disk.

        Deleting Fast deletes its options too, and every option that used deleted files goes
        back to its default.
        """
        if usable_model(model) is None and addon_of(model) is None:
            return error("error.generic", model)
        if self._workflow.busy:
            return error("models.busy")
        try:
            self._models.delete(model)
        except ModelBusyError:
            return error("models.busy")
        except OSError as exc:
            return error("error.save_failed", str(exc))
        with self._settings_lock:
            if self._settings.model_labels.pop(model, None) is not None:
                save_settings(self._settings)
        return {
            "models": self._models.overview(),
            "labels": self._settings.model_labels,
            **self.fast_state(),
        }

    def _settle_fast_options(self) -> None:
        """Put back the default for every option of the Fast model that cannot run any more."""
        with self._settings_lock:
            chosen = self._settings.fast_options()
            usable = _usable_parts(chosen)
            if usable == chosen:
                return
            self._settings.fast_reader = usable.reader
            self._settings.fast_tables = usable.tables
            self._settings.fast_formulas = usable.formulas
            try:
                save_settings(self._settings)
            except OSError:  # the choice still applies until the app closes
                LOG.exception("Could not save the options of the Fast model")

    def _prepare_extra(self, model: str) -> dict[str, object] | None:
        """Store the description of an extra model before its download; return an error or None."""
        entry = self._catalog.get(model)
        if entry is None:
            return error("error.generic", f"{model} is not in the list that was shown")
        engine, reason = availability(entry)
        if engine is None:
            return error("error.generic", f"{model} cannot run here: {reason}")
        try:
            write_snapshot(entry, engine, size_for(entry, engine), app_dirs().models)
        except OSError as exc:
            LOG.exception("Could not store the model description")
            return error("models.failed", str(exc))
        return None
