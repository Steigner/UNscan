"""Load the texts of a language and look them up by dotted key, such as ``hero.title``."""

from __future__ import annotations

from typing import Any

from .config import CATALOG_URL, REPO_URL
from .texts_cs import TEXTS as CS_BASE
from .texts_cs_more import TEXTS as CS_MORE
from .texts_en import TEXTS as EN_BASE
from .texts_en_more import TEXTS as EN_MORE

EN = {**EN_BASE, **EN_MORE}
CS = {**CS_BASE, **CS_MORE}

_BY_LANGUAGE = {"en": EN, "cs": CS}
# Texts that exist only in English (the catalogue page has no Czech version).
ENGLISH_ONLY = {"catalog"}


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
        """Load the texts of ``language`` (``en`` or ``cs``)."""
        self.language = language
        self.data: dict[str, Any] = _fill(_BY_LANGUAGE[language])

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
