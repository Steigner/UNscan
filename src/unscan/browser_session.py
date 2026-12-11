"""Run the built-in browser in its own process and collect the pages it hands over.

The browser is a separate process: it keeps website data (the app window keeps none), and no
web page shown in it can reach the app. Pages arrive as files in a temporary folder.
This module must not import any user-interface library.
"""

from __future__ import annotations

import json
import logging
import subprocess
import sys
import time
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

from .settings import Language
from .source_info import CapturedPage

LOG = logging.getLogger("unscan")
_STOP_SECONDS = 5


def browser_command(url: str, folder: Path, language: Language) -> list[str]:
    """Build the command that opens the browser and tells it where to put captured pages."""
    launcher = [] if getattr(sys, "frozen", False) else ["-m", "unscan"]
    return [
        sys.executable,
        *launcher,
        "--browser",
        url,
        "--capture-dir",
        str(folder),
        "--language",
        language,
    ]


def save_page(folder: Path, url: str, title: str, body: str) -> None:
    """Hand a captured page to the app, which sees it only once both files are complete.

    Args:
        folder: The folder the app watches.
        url: The address of the page.
        title: The title of the page.
        body: The HTML of what the page showed.

    Raises:
        OSError: The files cannot be written.
    """
    stem = folder / f"page-{time.time_ns():020d}"
    html = (
        '<!doctype html><html><head><meta charset="utf-8">'
        f"<title>{escape(title)}</title></head><body>{body}</body></html>"
    )
    stem.with_suffix(".html").write_text(html, encoding="utf-8", errors="replace")
    part = stem.with_suffix(".part")
    part.write_text(json.dumps({"url": url, "title": title}), encoding="utf-8")
    part.replace(stem.with_suffix(".json"))


class BrowserSession:
    """The one browser process and the pages it has handed over."""

    def __init__(self) -> None:
        """Start without a browser; the folder for pages is made when the first one opens."""
        self.url = ""
        self._process: subprocess.Popen[bytes] | None = None
        self._folder: TemporaryDirectory[str] | None = None
        self._taken: set[str] = set()

    @property
    def running(self) -> bool:
        """Whether the browser window is open."""
        return self._process is not None and self._process.poll() is None

    def failed(self) -> bool:
        """Whether the last browser ended with an error."""
        return self._process is not None and self._process.poll() not in (None, 0)

    def open(self, url: str, language: Language) -> None:
        """Open the browser window on an address.

        Raises:
            OSError: The process or its folder cannot be created.
        """
        if self._folder is None:
            self._folder = TemporaryDirectory(prefix="unscan-browser-")
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        self._process = subprocess.Popen(
            browser_command(url, Path(self._folder.name), language),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
        )
        self.url = url

    def new_pages(self) -> list[CapturedPage]:
        """Return the pages captured since the last call, oldest first."""
        if self._folder is None:
            return []
        pages = []
        for meta in sorted(Path(self._folder.name).glob("*.json")):
            if meta.name in self._taken:
                continue
            self._taken.add(meta.name)
            try:
                data = json.loads(meta.read_text(encoding="utf-8"))
                pages.append(CapturedPage(meta.with_suffix(".html"), data["url"], data["title"]))
            except (OSError, ValueError, KeyError, TypeError):
                LOG.exception("Could not read a captured page")
        return pages

    def close(self) -> None:
        """Close the browser window if it is open."""
        process = self._process
        if process is None or process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(_STOP_SECONDS)
        except subprocess.TimeoutExpired:
            process.kill()
        self._process = None

    def cleanup(self) -> None:
        """Close the browser and delete the captured pages."""
        self.close()
        if self._folder is not None:
            self._folder.cleanup()
            self._folder = None
