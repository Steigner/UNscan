"""Make the pictures of the built-in browser for the website in site/img/.

It opens the real browser window of the app on a small lesson page of our own, once for each
language, photographs the window with the page and the bar, presses "Capture page" and
photographs the preview too. Run it again after the browser's look changes (Windows only):

    uv run python scripts/make_browser_images.py
"""

from __future__ import annotations

import argparse
import ctypes
import os
import subprocess
import sys
import threading
import time
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SITE_IMG = ROOT / "site" / "img"
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from sitegen.config import LANGUAGES  # noqa: E402

SIZE = (1200, 760)  # the same as the pictures of the app
WINDOW = (960, 608)  # at 125 % display scaling the window is exactly SIZE
ADDRESS = "https://physics.example.org/course/lesson-12"
WAIT_SECONDS = 25

LESSON = (ROOT / "scripts" / "browser_lesson.html").read_text(encoding="utf-8")

# The bar sits in a closed shadow root; for the pictures it is opened, so the script can press it.
OPEN_ROOT = (
    "const attach = Element.prototype.attachShadow;"
    "Element.prototype.attachShadow = function (options) {"
    "  const root = attach.call(this, { ...options, mode: 'open' });"
    "  if (this.id === 'unscan-bar') window.__root = root;"
    "  return root;"
    "};\n"
)
SET_ADDRESS = f"window.__root.querySelector('input').value = {ADDRESS!r}; true"
PRESS_CAPTURE = "window.__root.querySelector('button.main').click(); true"
PREVIEW_SHOWN = "!!window.__root && !window.__root.querySelector('.preview').hidden"


def photograph(path: Path) -> None:
    """Save the window of this process, as Windows draws it, at the size of the site pictures."""
    user32, gdi = ctypes.windll.user32, ctypes.windll.gdi32
    handles: list[int] = []
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def visit(hwnd: int, _: int) -> bool:
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        title = ctypes.create_unicode_buffer(200)
        user32.GetWindowTextW(hwnd, title, 200)
        if owner.value == os.getpid() and user32.IsWindowVisible(hwnd) and title.value:
            handles.append(hwnd)
        return True

    user32.EnumWindows(callback(visit), 0)
    rect = wintypes.RECT()
    user32.GetWindowRect(handles[0], ctypes.byref(rect))
    width, height = rect.right - rect.left, rect.bottom - rect.top
    screen = user32.GetDC(None)
    device = gdi.CreateCompatibleDC(screen)
    gdi.CreateCompatibleBitmap.restype = ctypes.c_void_p
    bitmap = gdi.CreateCompatibleBitmap(screen, width, height)
    gdi.SelectObject(device, ctypes.c_void_p(bitmap))
    user32.PrintWindow(handles[0], device, 2)  # 2: also what the web view draws
    header = (ctypes.c_uint32 * 10)(40, width, -height, 1 | (32 << 16), 0, 0, 0, 0, 0, 0)
    pixels = ctypes.create_string_buffer(width * height * 4)
    gdi.GetDIBits(device, ctypes.c_void_p(bitmap), 0, height, pixels, ctypes.byref(header), 0)
    picture = Image.frombuffer("RGBA", (width, height), pixels.raw, "raw", "BGRA", 0, 1)
    picture.convert("RGB").resize(SIZE, Image.Resampling.LANCZOS).save(path)


def wait_for(window: object, script: str) -> None:
    """Wait until a script in the page answers true."""
    deadline = time.monotonic() + WAIT_SECONDS
    while time.monotonic() < deadline:
        try:
            if window.run_js(script):
                return
        except Exception:  # noqa: BLE001 - the page is still loading
            pass
        time.sleep(0.3)
    raise TimeoutError(script)


def shoot(language: str, folder: Path) -> None:
    """Open the browser on the lesson in one language and photograph its two states."""
    from unscan import ui_browser

    ctypes.windll.user32.SetProcessDPIAware()  # the picture is of real pixels

    class Lesson(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802 - the name http.server asks for
            body = LESSON.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_: object) -> None:
            return

    server = HTTPServer(("127.0.0.1", 0), Lesson)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    page_script = ui_browser.page_script

    def walk(window: object, _folder: Path, script: str, closed: threading.Event) -> None:
        try:
            wait_for(window, "document.readyState === 'complete'")
            window.run_js(script)
            wait_for(window, "!!window.__root")
            window.run_js(SET_ADDRESS)
            time.sleep(0.5)
            photograph(folder / "page.png")
            window.run_js(PRESS_CAPTURE)
            wait_for(window, PREVIEW_SHOWN)
            time.sleep(1.5)  # the formulas are laid out
            photograph(folder / "preview.png")
        finally:
            closed.set()
            window.destroy()

    ui_browser._serve = walk
    ui_browser.page_script = lambda code: OPEN_ROOT + page_script(code)
    ui_browser._window_size = lambda: WINDOW
    ui_browser.run_browser(f"http://127.0.0.1:{server.server_address[1]}/", folder, language)


def main() -> None:
    """Make the pictures of all languages, or the pictures of one language into a folder."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--one", metavar="LANGUAGE", help="only this language, into --folder")
    parser.add_argument("--folder", type=Path)
    arguments = parser.parse_args()
    if arguments.one:
        shoot(arguments.one, arguments.folder)
        return
    for language in LANGUAGES:
        with TemporaryDirectory() as temporary:
            folder = Path(temporary)
            # A home of its own: the sign-in folder of the lesson stays out of the real one.
            environment = {**os.environ, "UNSCAN_HOME": str(folder / "home")}
            command = [sys.executable, __file__, "--one", language, "--folder", str(folder)]
            subprocess.run(command, check=True, env=environment, timeout=120)
            for state in ("page", "preview"):
                target = SITE_IMG / f"browser-{state}-{language}.webp"
                Image.open(folder / f"{state}.png").save(target, quality=86, method=6)
            print(language)


if __name__ == "__main__":
    main()
