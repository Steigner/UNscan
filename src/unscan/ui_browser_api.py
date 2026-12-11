"""Bridge methods for the built-in browser: open it, take its pages, list and forget sign-ins."""

from __future__ import annotations

import logging
import sys

from .browser_profiles import forget, list_sites, site_of
from .browser_session import BrowserSession
from .links import parse_links
from .source_info import MAX_SOURCES, CapturedPage, describe_source
from .ui_models import error
from .ui_sources import SourcesApi

LOG = logging.getLogger("unscan")


class BrowserApi(SourcesApi):
    """The source list together with the browser that adds pages to it."""

    def __init__(self) -> None:
        """Start without a browser window."""
        super().__init__()
        self._browser = BrowserSession()
        self._opened = ""  # the address the browser was opened with, until its first page arrives

    def open_browser(self, address: str) -> dict[str, object]:
        """Open the built-in browser on the first web address in the text."""
        urls = parse_links(address)
        if not urls or not site_of(urls[0]):
            return error("browser.need_link")
        with self._sources_lock:
            if self._browser.running:
                return error("browser.already_open")
            try:
                self._browser.open(urls[0], self._settings.language)
            except OSError as exc:
                LOG.exception("Could not open the browser")
                return error("browser.failed", str(exc))
            self._opened = urls[0]
        return {}

    def poll_browser(self) -> dict[str, object]:
        """Add the pages captured since the last call and say whether the browser is open.

        While a conversion runs, the pages stay waiting.
        """
        # Asked before reading, so pages written just before the window closed are not lost.
        running = self._browser.running
        with self._sources_lock:
            if self._converting():
                return {"running": True}
            pages = self._browser.new_pages()
            if not pages:
                return {"running": running, "failed": not running and self._browser.failed()}
            added = sum([self._take_page(page) for page in pages])
            return {
                **self._changed(),
                "running": running,
                "added": added,
                "full": added < len(pages),
            }

    def browser_sites(self) -> dict[str, object]:
        """Return the websites the browser keeps a sign-in for."""
        return {"sites": list_sites()}

    def forget_site(self, site: str) -> dict[str, object]:
        """Sign out of a website: close its browser window and delete what it stored."""
        if site not in list_sites():
            return self.browser_sites()
        if self._browser.running and site_of(self._browser.url) == site:
            self._browser.close()
        try:
            forget(site)
        except OSError as exc:
            LOG.exception("Could not delete the data of a website")
            return error("browser.forget_failed", str(exc))
        if sys.platform == "darwin":
            from .ui_browser import forget_shared_data

            forget_shared_data(site)
        return self.browser_sites()

    def _take_page(self, page: CapturedPage) -> bool:
        """Put a captured page where the link to it was, or else at the end of the list."""
        replaced = (page.url, self._opened)
        self._opened = ""
        info = describe_source(page, "", f"s{next(self._ids)}")
        for index, (source, _) in enumerate(self._sources):
            if isinstance(source, str) and source in replaced:
                self._sources[index] = (page, info)
                return True
        if len(self._sources) == MAX_SOURCES:
            return False
        self._sources.append((page, info))
        return True
