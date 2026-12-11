"""Open the desktop window that shows the web interface."""

from __future__ import annotations

import logging
import os
import socket
import subprocess
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

import webview

from . import APP_NAME
from .settings import app_dirs, load_settings, system_language
from .ui_api import Api

LOG = logging.getLogger("unscan")
WEB_DIR = Path(__file__).with_name("web")
MIN_SIZE = (760, 560)
_TASKBAR = 56  # room kept free for a taskbar or Dock, in logical pixels
_TITLE_BAR = 32
_TASKBAR_AND_FRAME = _TASKBAR + _TITLE_BAR + 32
_LIGHT_BACKGROUND = "#f4f4f4"
_DARK_BACKGROUND = "#161616"


def system_is_dark() -> bool:
    """Tell whether the operating system uses its dark appearance.

    The window needs the answer before the page loads, to avoid a white flash.
    """
    try:
        if sys.platform == "win32":
            import winreg

            key = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as handle:
                return winreg.QueryValueEx(handle, "AppsUseLightTheme")[0] == 0
        if sys.platform == "darwin":
            result = subprocess.run(
                ["defaults", "read", "-g", "AppleInterfaceStyle"],
                capture_output=True,
                text=True,
                check=False,
            )
            return result.stdout.strip() == "Dark"
    except OSError:
        pass
    return False


def window_is_dark(theme: str) -> bool:
    """Tell whether the window starts dark, for the chosen theme.

    Args:
        theme: ``system``, ``light`` or ``dark``.

    Returns:
        True for ``dark``, and for ``system`` when the operating system is dark.
    """
    return theme == "dark" or (theme == "system" and system_is_dark())


def window_icon() -> str | None:
    """Return the icon file for a window; macOS takes the icon from the app bundle."""
    if sys.platform == "darwin":
        return None
    return str(
        Path(__file__).with_name("assets") / ("icon.ico" if sys.platform == "win32" else "icon.png")
    )


def initial_window(screen_width: int, screen_height: int) -> tuple[int, int, int, int]:
    """Choose the first window size and position for a screen, in logical pixels.

    The window gets about 70 % of the width and 80 % of the height, never below the minimum
    size, and is centred above the taskbar. Larger screens get a larger window; the page scales
    with it.

    Args:
        screen_width: Full screen width.
        screen_height: Full screen height.

    Returns:
        Width, height, x and y.
    """
    width = min(max(round(screen_width * 0.7), 1000), 2000, screen_width)
    height = min(max(round(screen_height * 0.8), 720), 1300, screen_height - _TASKBAR_AND_FRAME)
    width, height = max(width, MIN_SIZE[0]), max(height, MIN_SIZE[1])
    x = max(0, (screen_width - width) // 2)
    y = max(0, (screen_height - _TASKBAR - height - _TITLE_BAR) // 2)
    return width, height, x, y


def setup_logging(file_name: str = "app.log") -> tuple[logging.Handler, Path]:
    """Send the app's log messages to a rotating file in the logs folder.

    Returns:
        The handler, to remove and close at the end, and the logs folder.
    """
    folder = app_dirs().logs
    folder.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        folder / file_name, maxBytes=1024 * 1024, backupCount=3, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    LOG.addHandler(handler)
    return handler, folder


def _storage_options() -> dict[str, object]:
    """Keep website data on macOS, where all web views share one store.

    A private window would erase that store at every start, and with it the sign-ins of the
    built-in browser. A private window is the default elsewhere.
    """
    if sys.platform != "darwin":
        return {}
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    # Without a port of its own, a window that is not private always takes the same one.
    return {"private_mode": False, "http_port": port}


def run_app() -> None:
    """Set up rotating file logs, open the window and run until it closes."""
    handler, _ = setup_logging()
    if sys.platform.startswith("linux"):
        # The Qt window ships inside the app; GTK would need the system's WebKitGTK. Set before
        # webview.screens, which already picks the window backend.
        os.environ.setdefault("PYWEBVIEW_GUI", "qt")
    try:
        config_exists = (app_dirs().config / "settings.json").is_file()
        settings = load_settings()
        if not config_exists:
            settings.language = system_language()
        api = Api(settings)
        screen = webview.screens[0]
        width, height, x, y = initial_window(screen.width, screen.height)
        window = webview.create_window(
            APP_NAME,
            str(WEB_DIR / "index.html"),
            js_api=api,
            width=width,
            height=height,
            x=x,
            y=y,
            min_size=MIN_SIZE,
            background_color=_DARK_BACKGROUND
            if window_is_dark(settings.theme)
            else _LIGHT_BACKGROUND,
            text_select=True,
        )
        window.events.closing += api.shutdown
        webview.start(
            debug=bool(os.environ.get("UNSCAN_DEBUG")),
            icon=window_icon(),
            **_storage_options(),
        )
    finally:
        LOG.removeHandler(handler)
        handler.close()
