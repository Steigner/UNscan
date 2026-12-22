"""The built-in browser: a small window where the user signs in and picks pages for UNscan.

It runs in its own process (see browser_session) and has no bridge to Python. The bar that
UNscan adds to each page only leaves messages, which this module reads. Nothing a web page
does can call into the app.
"""

from __future__ import annotations

import json
import logging
import os
import sys
import threading
from pathlib import Path

import webview

from .browser_profiles import profile_dir, site_of
from .browser_session import save_page
from .links import is_web_url
from .settings import Language
from .texts import t, texts_for
from .ui_main import initial_window, setup_logging, window_icon

LOG = logging.getLogger("unscan")
_SCRIPTS = Path(__file__).with_name("web") / "browser"
_POLL_SECONDS = 0.3
_PAGE_LIMIT = 80 * 1024 * 1024  # characters of one captured page, pictures included
_MIN_SIZE = (640, 480)
_STOP_SECONDS = 5
_LINUX_SIZE = (1100, 760)  # asking for the screen size there would fix the profile folder early
# The words of the bar and the preview.
_TEXT_KEYS = (
    "web.back",
    "web.reload",
    "web.address",
    "web.capture",
    "web.reading",
    "web.preview",
    "web.preview_note",
    "web.add",
    "web.cancel",
    "web.added",
    "web.empty",
    "web.failed",
    "web.hide",
    "web.leave",
)
_TAKE = "window.__unscan ? window.__unscan.take() : null"


def page_script(language: Language) -> str:
    """Join the words and the scripts that are added to every page."""
    words = texts_for(language)  # unformatted: the bar fills in the numbers itself
    texts = {key.removeprefix("web."): words[key] for key in _TEXT_KEYS}
    scripts = [
        (_SCRIPTS / name).read_text(encoding="utf-8")
        for name in ("formulas.js", "capture.js", "bar.js")
    ]
    return "\n".join([f"window.__unscanTexts = {json.dumps(texts)};", *scripts])


def _step(window: webview.Window, folder: Path, script: str, count: int) -> int:
    """Add the bar if the page lacks it, or do what the user asked in it.

    Returns:
        The number of pages added so far.
    """
    message = window.run_js(_TAKE)
    if not isinstance(message, str):  # no bar yet: JavaScript null may come back as NSNull
        window.run_js(script)
        return count
    page = json.loads(message)
    if page.get("leave"):  # "Back to UNscan": the pages added so far are already saved
        window.destroy()
        return count
    if isinstance(page.get("go"), str):  # an address typed in the bar
        url = _typed_url(page["go"])
        if url:
            window.load_url(url)
        return count
    body = page.get("html")
    if not isinstance(body, str) or not 0 < len(body) <= _PAGE_LIMIT:
        return count
    # The address comes from the window, not from the page, which could claim any address.
    url = window.get_current_url() or ""
    if is_web_url(url):
        save_page(folder, url, str(page.get("title") or "")[:200], body)
        count += 1
    window.run_js(f"window.__unscan.added({count})")
    return count


def _typed_url(text: str) -> str | None:
    """Return an address typed in the bar as an http or https URL, or None.

    An address without a scheme gets https. Any other scheme, such as "javascript:", only becomes
    part of the host name.
    """
    text = text.strip()
    scheme, separator, rest = text.partition("://")
    if separator and scheme.lower() in {"http", "https"}:
        url = f"{scheme.lower()}://{rest}"
    else:
        url = "https://" + text
    return url if is_web_url(url) else None


def _serve(window: webview.Window, folder: Path, script: str, closed: threading.Event) -> None:
    count = 0
    while not closed.wait(_POLL_SECONDS):
        try:
            count = _step(window, folder, script, count)
        except Exception:  # noqa: BLE001 - a page that is loading or closing: try again
            LOG.debug("The page did not answer", exc_info=True)


def _allow_sign_in_popups() -> None:
    """Let a sized pop-up window (sign-in with another account) stay a real pop-up.

    pywebview opens every new window in the same view, and then the pop-up cannot report back to
    the page that opened it. Plain "open in a new tab" links still load in the same view.
    """
    from webview.platforms.edgechromium import EdgeChrome

    open_here = EdgeChrome.on_new_window_request

    def on_new_window(view: EdgeChrome, sender: object, args: object) -> None:
        if not args.WindowFeatures.HasSize:  # unhandled: WebView2 opens its own pop-up
            open_here(view, sender, args)

    EdgeChrome.on_new_window_request = on_new_window


def _window_size() -> tuple[int, int]:
    if sys.platform.startswith("linux"):
        return _LINUX_SIZE
    screen = webview.screens[0]
    width, height, _, _ = initial_window(screen.width, screen.height)
    return width, height


def run_browser(url: str, folder: Path, language: Language) -> int:
    """Show the browser on an address until the user closes it.

    Args:
        url: The page to open; its site decides which saved sign-in is used.
        folder: Where captured pages are written for the app.
        language: The language of the bar.

    Returns:
        The exit code of the process.
    """
    site = site_of(url)
    if not site:
        return 2
    handler, _ = setup_logging("browser.log")
    try:
        if sys.platform.startswith("linux"):
            os.environ.setdefault("PYWEBVIEW_GUI", "qt")
        webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = False
        webview.settings["ALLOW_DOWNLOADS"] = True
        webview.settings["ALLOW_FILE_URLS"] = False
        width, height = _window_size()
        if sys.platform == "win32":
            _allow_sign_in_popups()
        window = webview.create_window(
            t("web.title", language),
            url,
            width=width,
            height=height,
            min_size=_MIN_SIZE,
            text_select=True,
        )
        closed = threading.Event()
        window.events.closing += closed.set  # before the view is gone: no new calls into it
        server = threading.Thread(
            target=_serve, args=(window, folder, page_script(language), closed), daemon=True
        )
        profile = profile_dir(site)
        profile.mkdir(parents=True, exist_ok=True)
        webview.start(
            server.start,
            private_mode=False,
            icon=window_icon(),
            storage_path=str(profile),
            debug=bool(os.environ.get("UNSCAN_DEBUG")),
        )
        # A call into the view that is still running when Python exits crashes the process.
        closed.set()
        if server.ident is not None:
            server.join(_STOP_SECONDS)
        return 0
    except Exception:
        LOG.exception("The browser window failed")
        return 1
    finally:
        LOG.removeHandler(handler)
        handler.close()


def forget_shared_data(site: str) -> None:
    """Remove a site from the one website data store that all macOS web views share.

    The request runs on the main thread; nothing waits for it.
    """
    import WebKit
    from PyObjCTools import AppHelper

    def remove() -> None:
        store = WebKit.WKWebsiteDataStore.defaultDataStore()
        types = WebKit.WKWebsiteDataStore.allWebsiteDataTypes()

        def found(records: object) -> None:
            # A record is named by the registrable domain, such as "example.org".
            mine = [
                record
                for record in records
                if site == record.displayName() or site.endswith("." + record.displayName())
            ]
            store.removeDataOfTypes_forDataRecords_completionHandler_(types, mine, lambda: None)

        store.fetchDataRecordsOfTypes_completionHandler_(types, found)

    AppHelper.callAfter(remove)
