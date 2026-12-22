"""Test the sign-in folders, the browser process handover and what runs in its window."""

import json
import sys
from pathlib import Path

import pytest

from unscan import __main__, browser_profiles, browser_session, ui_browser, ui_main
from unscan.browser_session import BrowserSession, browser_command, save_page
from unscan.texts import LANGUAGES


@pytest.mark.parametrize(
    ("url", "site"),
    [
        ("https://www.Example.org/a?b=1", "example.org"),
        ("http://online.example.org:8080/x", "online.example.org"),
        ("http://127.0.0.1:8765/", "127.0.0.1"),
        ("https://háčky.cz/", "xn--hky-ela4t.cz"),
        ("http://[::1]/", "__1"),
        ("http://../", ""),
        ("http://nul/", ""),  # Windows cannot name a folder like its devices
        ("http://www.com1.example.org/", ""),
        ("http://console/", "console"),
        ("file:///C:/x", ""),
        ("not a link", ""),
    ],
)
def test_site_of_gives_a_safe_folder_name(url: str, site: str) -> None:
    assert browser_profiles.site_of(url) == site


def test_sites_are_listed_and_forgotten(app_home: Path) -> None:
    assert browser_profiles.list_sites() == []
    for site in ("b.org", "a.org"):
        (browser_profiles.profile_dir(site) / "EBWebView").mkdir(parents=True)
    (app_home / "keep.txt").write_text("not a profile", encoding="utf-8")
    assert browser_profiles.list_sites() == ["a.org", "b.org"]

    browser_profiles.forget("..")
    browser_profiles.forget("unknown.org")
    browser_profiles.forget("a.org")

    assert browser_profiles.list_sites() == ["b.org"]
    assert (app_home / "keep.txt").is_file()


class _Process:
    def __init__(self) -> None:
        self.code: int | None = None
        self.command: list[str] = []

    def poll(self) -> int | None:
        return self.code

    def terminate(self) -> None:
        self.code = 1

    def wait(self, timeout: float) -> int:
        return 1


def test_session_collects_each_page_once(monkeypatch: pytest.MonkeyPatch) -> None:
    process = _Process()

    def popen(command: list[str], **options: object) -> _Process:
        process.command = command
        return process

    monkeypatch.setattr(browser_session.subprocess, "Popen", popen)
    session = BrowserSession()
    assert session.new_pages() == [] and not session.running

    session.open("https://example.org/lesson", "cs")
    folder = Path(process.command[process.command.index("--capture-dir") + 1])
    assert process.command == browser_command("https://example.org/lesson", folder, "cs")
    assert session.running and not session.failed()

    save_page(folder, "https://example.org/1", "<One>", "<p>first</p>")
    save_page(folder, "https://example.org/2", "Two", "<p>second</p>")
    first, second = session.new_pages()
    assert (first.url, first.title, second.title) == ("https://example.org/1", "<One>", "Two")
    assert "<title>&lt;One&gt;</title></head><body><p>first</p>" in first.path.read_text("utf-8")
    assert session.new_pages() == []

    session.close()
    assert not session.running
    session.cleanup()
    assert not folder.exists()


def test_command_of_the_frozen_app_has_no_module_switch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert browser_command("https://a.org", Path("x"), "en")[1:3] == ["-m", "unscan"]
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert browser_command("https://a.org", Path("x"), "en")[1] == "--browser"


def test_main_runs_the_browser(monkeypatch: pytest.MonkeyPatch, app_home: Path) -> None:
    calls = []
    monkeypatch.setattr(ui_browser, "run_browser", lambda *args: calls.append(args) or 0)
    command = browser_command("https://example.org", Path("pages"), "de")[3:]
    assert __main__.main(command) == 0
    assert calls == [("https://example.org", Path("pages"), "de")]
    assert __main__.main(["--browser", "https://example.org"]) == 2


@pytest.mark.parametrize("language", list(LANGUAGES))
def test_page_script_carries_the_words_of_the_bar(language: str) -> None:
    script = ui_browser.page_script(language)
    first_line = script.split("\n", 1)[0]
    words = json.loads(first_line.removeprefix("window.__unscanTexts = ").removesuffix(";"))
    assert "{count}" in words["added"] and words["capture"]
    # Every word the scripts ask for is sent to them.
    asked = {part.split(".")[0] for part in _words_in_scripts()}
    assert asked <= words.keys()
    assert "__unscanCapture" in script and "window.__unscan = {" in script


def _words_in_scripts() -> list[str]:
    import re

    bar = (ui_main.WEB_DIR / "browser" / "bar.js").read_text(encoding="utf-8")
    return re.findall(r"\bT\.([a-z_]+)", bar)


class _View:
    """A window that answers the scripts like a page would."""

    def __init__(self, message: str | None, url: str = "https://example.org/lesson") -> None:
        self.message = message
        self.url = url
        self.scripts: list[str] = []
        self.destroyed = False
        self.opened: str | None = None

    def run_js(self, script: str) -> str | None:
        self.scripts.append(script)
        return self.message if script == ui_browser._TAKE else None

    def get_current_url(self) -> str:
        return self.url

    def destroy(self) -> None:
        self.destroyed = True

    def load_url(self, url: str) -> None:
        self.opened = url


def test_step_adds_the_bar_to_a_page_without_it(tmp_path: Path) -> None:
    view = _View(None)
    assert ui_browser._step(view, tmp_path, "BAR", 0) == 0
    assert view.scripts == [ui_browser._TAKE, "BAR"]


def test_step_adds_the_bar_when_the_window_answers_with_a_null_object(tmp_path: Path) -> None:
    class NullObject:  # what macOS may give for JavaScript null: an object that is not False
        pass

    view = _View(None)
    view.message = NullObject()
    assert ui_browser._step(view, tmp_path, "BAR", 0) == 0
    assert view.scripts == [ui_browser._TAKE, "BAR"]


def test_step_takes_a_page_with_the_address_of_the_window(tmp_path: Path) -> None:
    message = json.dumps({"html": "<p>x</p>", "title": "T", "url": "https://claimed.test"})
    view = _View(message)
    assert ui_browser._step(view, tmp_path, "BAR", 2) == 3
    (meta,) = tmp_path.glob("*.json")
    assert json.loads(meta.read_text("utf-8")) == {"url": view.url, "title": "T"}
    assert view.scripts[-1] == "window.__unscan.added(3)"


def test_step_closes_the_window_for_back_to_the_app(tmp_path: Path) -> None:
    view = _View('{"leave": true}')
    assert ui_browser._step(view, tmp_path, "BAR", 2) == 2
    assert view.destroyed
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("typed", "opened"),
    [
        (" example.org/a?b=1 ", "https://example.org/a?b=1"),
        ("HTTP://example.org", "http://example.org"),
        ("https://example.org/a%20b", "https://example.org/a%20b"),
        ("javascript:alert(1)", None),
        ("", None),
    ],
)
def test_step_opens_only_a_web_address_typed_in_the_bar(
    tmp_path: Path, typed: str, opened: str | None
) -> None:
    view = _View(json.dumps({"go": typed}))
    assert ui_browser._step(view, tmp_path, "BAR", 2) == 2
    assert view.opened == opened
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("message", "url"),
    [("{}", "https://a.org"), ('{"html": 5}', "https://a.org"), ('{"html": "x"}', "about:blank")],
)
def test_step_ignores_what_is_not_a_page(tmp_path: Path, message: str, url: str) -> None:
    assert ui_browser._step(_View(message, url), tmp_path, "BAR", 0) == 0
    assert list(tmp_path.iterdir()) == []


def test_only_macos_keeps_website_data_in_the_app_window(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    assert ui_main._storage_options() == {}
    monkeypatch.setattr(sys, "platform", "darwin")
    options = ui_main._storage_options()
    assert options["private_mode"] is False and options["http_port"] > 0
