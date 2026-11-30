"""Load the texts of a language and look them up by dotted key, such as ``hero.title``."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import CATALOG_URL, LANGUAGES, REPO_URL

LOCALES_DIR = Path(__file__).with_name("locales")
TRANSLATIONS = {
    language: json.loads((LOCALES_DIR / f"{language}.json").read_text(encoding="utf-8"))
    for language in LANGUAGES
}
ENGLISH_ONLY = {"catalog", "notfound"}


def _fill(value: Any) -> Any:
    """Replace the address placeholders in every string of a nested structure."""
    if isinstance(value, str):
        return value.replace("{repo}", REPO_URL).replace("{catalog}", CATALOG_URL)
    if isinstance(value, list):
        return [_fill(item) for item in value]
    if isinstance(value, dict):
        return {key: _fill(item) for key, item in value.items()}
    return value


class Texts:
    """The texts of one language."""

    def __init__(self, language: str) -> None:
        """Load the texts for a supported website language."""
        self.language = language
        self.data: dict[str, Any] = _fill(TRANSLATIONS[language])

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
