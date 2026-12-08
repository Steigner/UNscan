"""Open the desktop window that shows the web interface."""

from __future__ import annotations

import logging
import os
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


def _setup_logging() -> tuple[logging.Handler, Path]:
    folder = app_dirs().logs
    folder.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        folder / "app.log", maxBytes=1024 * 1024, backupCount=3, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    LOG.addHandler(handler)
    return handler, folder


def run_app() -> None:
    """Set up rotating file logs, open the window and run until it closes."""
    handler, _ = _setup_logging()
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
        # macOS takes the icon from the app bundle.
        icon = Path(__file__).with_name("assets") / (
            "icon.ico" if sys.platform == "win32" else "icon.png"
        )
        webview.start(
            debug=bool(os.environ.get("UNSCAN_DEBUG")),
            icon=str(icon) if sys.platform != "darwin" else None,
        )
    finally:
        LOG.removeHandler(handler)
        handler.close()
