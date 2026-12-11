"""Addresses, names and the list of pages of the website.

Change SITE_URL here when the project gets its own domain, then run scripts/build_site.py.
"""

from __future__ import annotations

import posixpath
import tomllib
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from unscan.settings import LANGUAGE_CODES as LANGUAGES

ROOT = Path(__file__).resolve().parents[2]
SITE_DIR = ROOT / "site"

# Must equal unscan.APP_NAME (a test checks it).
APP_NAME = "UNscan"
# The address the site is published at, with a trailing slash. A custom domain replaces it.
SITE_URL = "https://steigner.github.io/UNscan/"
REPO = "Steigner/UNscan"
REPO_URL = f"https://github.com/{REPO}"
RELEASES_URL = f"{REPO_URL}/releases"
LATEST_URL = f"{RELEASES_URL}/latest"
WINDOWS_FILE = "UNscan-Setup.exe"
MACOS_FILE = "UNscan.dmg"
LINUX_FILE = "UNscan-x86_64.AppImage"
SUPPORT_URL = "https://ko-fi.com/A0N42B6J2P"
CATALOG_URL = "https://docling-project.github.io/docling/usage/model_catalog/"
LINK_MIT = f"{REPO_URL}/blob/main/LICENSE"
# Paste the content of the "google-site-verification" meta tag here to prove ownership.
SEARCH_CONSOLE_TOKEN = ""
BING_TOKEN = ""
# Downloads are shown on the page only above this number, so a low count does not put people off.
MIN_DOWNLOADS_SHOWN = 100


@dataclass(frozen=True)
class Page:
    """One generated page: what it is, in which language and where it lives."""

    key: str
    lang: str
    directory: str

    @property
    def file(self) -> Path:
        """The HTML file this page is written to."""
        return SITE_DIR / self.directory / "index.html"

    @property
    def url(self) -> str:
        """The full public address of the page."""
        return SITE_URL + (self.directory + "/" if self.directory else "")


_HOME_DIRS = {lang: "" if lang == "en" else lang.lower() for lang in LANGUAGES}
PAGES = (
    *(Page("home", lang, directory) for lang, directory in _HOME_DIRS.items()),
    Page("licences", "en", "licences"),
    Page("licences", "cs", "cs/licence"),
    *(
        Page("licences", lang, f"{directory}/licences")
        for lang, directory in _HOME_DIRS.items()
        if lang not in {"en", "cs"}
    ),
    Page("models", "en", "models"),
    Page("models", "cs", "cs/modely"),
    *(
        Page("models", lang, f"{directory}/models")
        for lang, directory in _HOME_DIRS.items()
        if lang not in {"en", "cs"}
    ),
    *(
        Page(key, lang, "/".join(filter(None, (directory, czech if lang == "cs" else key))))
        for key, czech in (("guide", "navod"), ("changes", "novinky"))
        for lang, directory in _HOME_DIRS.items()
    ),
)


def find_page(key: str, lang: str) -> Page | None:
    """Return the page with this key in this language, or None if there is no such page."""
    return next((p for p in PAGES if p.key == key and p.lang == lang), None)


def alternates(page: Page) -> list[Page]:
    """Return the same page in every language it exists in, including itself."""
    return [candidate for candidate in PAGES if candidate.key == page.key]


def relative_url(source: Page | str, target: Page | str) -> str:
    """Return the link from one page's folder to another page's folder.

    Args:
        source: The page the link is on (or its folder).
        target: The page the link points to (or its folder).

    Returns:
        A relative address ending in a slash, so it works at any site address.
    """
    source_dir = source.directory if isinstance(source, Page) else source
    target_dir = target.directory if isinstance(target, Page) else target
    path = posixpath.relpath(target_dir or ".", source_dir or ".")
    return "./" if path == "." else path + "/"


def asset_url(page: Page, path: str) -> str:
    """Return the relative address of a file in site/ (``css/base.css``) seen from a page."""
    return posixpath.relpath(path, page.directory or ".")


def base_path() -> str:
    """Return the folder the site is served from, such as ``/UNscan/``."""
    return urlparse(SITE_URL).path


def app_version() -> str:
    """Read the version from pyproject.toml, the only place that has it."""
    with (ROOT / "pyproject.toml").open("rb") as source:
        return str(tomllib.load(source)["project"]["version"])
