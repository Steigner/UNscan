"""Define preferences and compute platform-specific application paths."""

import json
import logging
import os
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Final, Literal, cast

from . import APP_NAME
from .fast_options import FastOptions, clean_options

LOG = logging.getLogger(__name__)

Speed = Literal["hare", "turtle"]
Language = Literal["en", "cs", "de", "es", "fr", "it", "pl", "pt-BR", "zh-CN", "ja"]
OutputFormat = Literal["docx", "xlsx", "odt", "ods", "txt", "md"]
# What the user asks for: one of the file formats, or only a preview that saves nothing.
OutputChoice = Literal["docx", "xlsx", "odt", "ods", "txt", "md", "preview"]
Theme = Literal["system", "light", "dark"]
SPEEDS: tuple[Speed, ...] = ("hare", "turtle")
# The app and website show the same names in the same order.
LANGUAGES: dict[Language, str] = {
    "en": "English",
    "cs": "Čeština",
    "de": "Deutsch",
    "es": "Español",
    "fr": "Français",
    "it": "Italiano",
    "pl": "Polski",
    "pt-BR": "Português (Brasil)",
    "zh-CN": "简体中文",
    "ja": "日本語",
}
LANGUAGE_CODES = tuple(LANGUAGES)
OUTPUT_FORMATS: tuple[OutputFormat, ...] = ("docx", "xlsx", "odt", "ods", "txt", "md")
PREVIEW_ONLY: Final = "preview"
OUTPUT_CHOICES: tuple[OutputChoice, ...] = (*OUTPUT_FORMATS, PREVIEW_ONLY)
THEMES: tuple[Theme, ...] = ("system", "light", "dark")
# Any model: one of the two built-in speeds, or the id of a model added from the catalogue.
MODEL_ID = re.compile(r"[a-z][a-z0-9_]{0,39}")
# The pictures a user may give a model; plain emoji without variation selectors.
ICONS: tuple[str, ...] = tuple("🐇🐢🐘🦊🦉🐝🦆🐙🦋🐬🦁🐼🚀⚡🔥🌱⭐💎🧠🔍📄🎯🧩☕")
MAX_LABEL_LENGTH = 30


@dataclass(frozen=True)
class AppDirs:
    """Paths for configuration, downloaded models, and logs."""

    config: Path
    models: Path
    logs: Path


def app_dirs() -> AppDirs:
    """Compute directories without creating them.

    Returns:
        Paths for the current platform or the configured home override.
    """
    override = os.environ.get("UNSCAN_HOME")
    if override is not None:
        root = Path(override)
        return AppDirs(config=root / "config", models=root / "models", logs=root / "logs")

    if sys.platform == "win32":
        # Path.home() only as a fallback: it fails when no home variable is set.
        roaming = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / APP_NAME
        local = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / APP_NAME
        return AppDirs(config=roaming, models=local / "models", logs=local / "logs")

    if sys.platform == "darwin":
        library = Path(os.environ.get("HOME") or Path.home()) / "Library"
        config = library / "Application Support" / APP_NAME
        return AppDirs(config=config, models=config / "models", logs=library / "Logs" / APP_NAME)

    # Linux has used this lowercase directory since v0.1.0.
    root = Path.home() / ".local" / "share" / "unscan"
    return AppDirs(config=root / "config", models=root / "models", logs=root / "logs")


def migrate_app_dirs() -> None:
    """Keep the original settings, models and logs when the app name changes case."""
    if "UNSCAN_HOME" in os.environ:
        return
    try:
        dirs = app_dirs()
    except (OSError, RuntimeError) as exc:
        LOG.warning("Could not locate application folders for migration: %s", exc)
        return
    for path in dict.fromkeys((dirs.config, dirs.models.parent, dirs.logs)):
        if path.name != APP_NAME:
            continue
        old = path.with_name("Unscan")
        try:
            if not path.exists() and old.is_dir():
                old.rename(path)
        except OSError as exc:
            LOG.warning("Could not migrate %s to %s: %s", old, path, exc)


def ensure_dirs(dirs: AppDirs) -> None:
    """Create the application directories and any missing parents.

    Args:
        dirs: Application directories to create.
    """
    for path in (dirs.config, dirs.models, dirs.logs):
        path.mkdir(parents=True, exist_ok=True)


def is_model_id(value: object) -> bool:
    """Tell whether a value has the shape of a model id (it need not name an installed model)."""
    return isinstance(value, str) and MODEL_ID.fullmatch(value) is not None


def clean_label(name: object, icon: object) -> dict[str, str] | None:
    """Validate the name and picture a user gave a model.

    Args:
        name: The custom name; control characters are dropped and long names are cut.
        icon: One of ``ICONS``, or empty for the default picture.

    Returns:
        The label, or None when both parts are empty (the model keeps its defaults).
    """
    text = "".join(c for c in str(name) if c.isprintable()).strip()[:MAX_LABEL_LENGTH].strip()
    picture = str(icon) if icon in ICONS else ""
    return {"name": text, "icon": picture} if text or picture else None


@dataclass
class Settings:
    """Store model, language, output format, theme, update and online catalogue preferences.

    ``fast_*`` are the options of the Fast model (see ``fast_options``).
    """

    model: str = "hare"
    language: Language = "en"
    output_format: OutputChoice = "docx"
    auto_update: bool = False
    online_catalog: bool = False
    theme: Theme = "system"
    model_labels: dict[str, dict[str, str]] = field(default_factory=dict)
    fast_reader: str = "rapidocr_small"
    fast_tables: str = "accurate"
    fast_formulas: bool = False

    def fast_options(self) -> FastOptions:
        """Return the Fast model's options."""
        return FastOptions(self.fast_reader, self.fast_tables, self.fast_formulas)


def load_settings(path: Path | None = None) -> Settings:
    """Load preferences, defaulting each missing or invalid field.

    Args:
        path: Settings file, or ``settings.json`` in the app config directory.

    Returns:
        The stored preferences, or defaults if the file cannot be read as a JSON object.
    """
    if path is None:
        path = app_dirs().config / "settings.json"
    defaults = Settings()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    # ValueError covers bad UTF-8, invalid JSON and over-long integers; deep nesting recurses.
    except (OSError, ValueError, RecursionError):
        return defaults
    if not isinstance(data, dict):
        return defaults

    model = data.get("model")
    language = data.get("language")
    output_format = data.get("output_format")
    auto_update = data.get("auto_update")
    online_catalog = data.get("online_catalog")
    theme = data.get("theme")
    labels = data.get("model_labels")
    fast = clean_options(*(data.get(f"fast_{name}") for name in ("reader", "tables", "formulas")))
    return Settings(
        model=model if is_model_id(model) else defaults.model,
        language=cast(Language, language) if language in LANGUAGE_CODES else defaults.language,
        output_format=(
            cast(OutputChoice, output_format)
            if output_format in OUTPUT_CHOICES
            else defaults.output_format
        ),
        auto_update=auto_update if isinstance(auto_update, bool) else defaults.auto_update,
        online_catalog=online_catalog
        if isinstance(online_catalog, bool)
        else defaults.online_catalog,
        theme=cast(Theme, theme) if theme in THEMES else defaults.theme,
        model_labels=_load_labels(labels),
        fast_reader=fast.reader,
        fast_tables=fast.tables,
        fast_formulas=fast.formulas,
    )


def _load_labels(value: object) -> dict[str, dict[str, str]]:
    """Keep the valid labels of a stored ``model_labels`` value and drop the rest."""
    if not isinstance(value, dict):
        return {}
    labels: dict[str, dict[str, str]] = {}
    for key, entry in value.items():
        if is_model_id(key) and isinstance(entry, dict):
            label = clean_label(entry.get("name", ""), entry.get("icon", ""))
            if label:
                labels[key] = label
    return labels


def save_settings(settings: Settings, path: Path | None = None) -> None:
    """Save preferences as JSON, creating the parent directory as needed.

    Args:
        settings: Preferences to save.
        path: Settings file, or ``settings.json`` in the app config directory.
    """
    if path is None:
        path = app_dirs().config / "settings.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    data = asdict(settings)
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete_on_close=False
    ) as temporary:
        json.dump(data, temporary)
        temporary.close()
        Path(temporary.name).replace(path)


def system_language() -> Language:
    """Pick a supported interface language from the operating system's language.

    Returns:
        The matching language code, or English when the system language is not supported.
    """
    name = os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG")
    if not name and sys.platform == "win32":
        from ctypes import create_unicode_buffer, windll

        buffer = create_unicode_buffer(85)  # LOCALE_NAME_MAX_LENGTH
        if windll.kernel32.GetUserDefaultLocaleName(buffer, len(buffer)):
            name = buffer.value
    locale = (name or "").split(".", 1)[0].split("@", 1)[0].replace("_", "-").lower()
    code, *variants = locale.split("-")
    if code == "pt":
        return "pt-BR"
    if code == "zh":
        if "hans" in variants or not {"hant", "tw", "hk", "mo"}.intersection(variants):
            return "zh-CN"
        return "en"
    return cast(Language, code) if code in LANGUAGE_CODES else "en"
