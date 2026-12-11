"""Load the texts of a language and look them up by dotted key, such as ``hero.title``."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from unscan.texts import texts_for

from .config import CATALOG_URL, LANGUAGES, REPO_URL

LOCALES_DIR = Path(__file__).with_name("locales")
TRANSLATIONS = {
    language: json.loads((LOCALES_DIR / f"{language}.json").read_text(encoding="utf-8"))
    for language in LANGUAGES
}
ENGLISH_ONLY = {"notfound"}
_UI_LABEL = re.compile(r"\{ui:([\w.]+)\}")


def _fill(value: Any, ui: dict[str, str]) -> Any:
    """Replace address and exact app label placeholders in nested translations."""
    if isinstance(value, str):
        value = value.replace("{repo}", REPO_URL).replace("{catalog}", CATALOG_URL)
        return _UI_LABEL.sub(lambda match: ui[match[1]], value)
    if isinstance(value, list):
        return [_fill(item, ui) for item in value]
    if isinstance(value, dict):
        return {key: _fill(item, ui) for key, item in value.items()}
    return value


class Texts:
    """The texts of one language."""

    def __init__(self, language: str) -> None:
        """Load the texts for a supported website language."""
        self.language = language
        self.data: dict[str, Any] = _fill(TRANSLATIONS[language], texts_for(language))

    def raw(self, path: str) -> Any:
        """Return the value at a dotted key: a string, a list or a nested dict."""
        value: Any = self.data
        for part in path.split("."):
            value = value[part]
        return value

    def __call__(self, path: str) -> str:
        """Return the string at a dotted key."""
        value = self.raw(path)
        if not isinstance(value, str):
            raise TypeError(f"{path} is not a string")
        return value


def key_paths(value: Any, prefix: str = "") -> set[str]:
    """List every dotted key of a nested structure; lists count their length too."""
    paths: set[str] = set()
    if isinstance(value, dict):
        for key, item in value.items():
            paths |= key_paths(item, f"{prefix}{key}.")
    elif isinstance(value, list):
        paths.add(f"{prefix}[{len(value)}]")
        for index, item in enumerate(value):
            paths |= key_paths(item, f"{prefix}{index}.")
    else:
        paths.add(prefix.rstrip("."))
    return paths
