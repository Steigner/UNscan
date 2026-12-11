"""Test the bridge methods of the built-in browser, without opening a window."""

from pathlib import Path

import pytest
from conftest import FakeWindow
from docling_core.types.doc import DoclingDocument

from unscan import batch, browser_profiles, ui_api, ui_browser_api
from unscan.browser_session import save_page
from unscan.settings import Settings
from unscan.source_info import CapturedPage
from unscan.ui_api import Api

URL = "https://example.org/lesson"


class _Browser:
    """Stands for the browser process; pages are given to it by the test."""

    def __init__(self) -> None:
        self.url = ""
        self.running = False
        self.pages: list[CapturedPage] = []
        self.closed = 0

    def open(self, url: str, language: str) -> None:
        self.url, self.running = url, True

    def new_pages(self) -> list[CapturedPage]:
        pages, self.pages = self.pages, []
        return pages

    def failed(self) -> bool:
        return False

    def close(self) -> None:
        self.running = False
        self.closed += 1

    def cleanup(self) -> None:
        self.close()


@pytest.fixture
def api(app_home: Path, window: FakeWindow) -> Api:
    api = Api(Settings())
    api._browser = _Browser()
    return api


def _page(tmp_path: Path, url: str = URL, title: str = "Lesson 1.2") -> CapturedPage:
    path = tmp_path / "page.html"
    path.write_text(
        "<!doctype html><html><head><title>t</title></head><body><nav>Menu</nav>"
        "<header><h1>Lesson</h1></header><aside>Outline</aside><p>Body text.</p>"
        "<footer>The end</footer></body></html>",
        encoding="utf-8",
    )
    return CapturedPage(path, url, title)


def test_open_browser_needs_an_address_and_one_window(api: Api) -> None:
    assert api.open_browser("not a link")["error"] == "browser.need_link"
    assert api.open_browser(f"see {URL}") == {}
    assert api._browser.url == URL
    assert api.open_browser(URL)["error"] == "browser.already_open"


def test_open_browser_reports_a_failed_start(api: Api, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(url: str, language: str) -> None:
        raise OSError("no")

    monkeypatch.setattr(api._browser, "open", fail)
    assert api.open_browser(URL)["error"] == "browser.failed"


def test_a_captured_page_takes_the_place_of_its_link(api: Api, tmp_path: Path) -> None:
    api.add_links(f"https://example.test/first {URL} https://example.test/last")
    api.open_browser(URL)
    assert api.poll_browser() == {"running": True, "failed": False}

    api._browser.pages = [_page(tmp_path)]
    answer = api.poll_browser()
    assert answer["added"] == 1 and not answer["full"] and answer["running"]
    assert [row["kind"] for row in answer["sources"]] == ["LINK", "PAGE", "LINK"]
    assert answer["sources"][1]["name"] == "Lesson 1.2" and answer["sources"][1]["url"] == URL

    api._browser.pages = [_page(tmp_path, URL + "/2", "Next")]
    api._browser.running = False
    answer = api.poll_browser()
    assert [row["name"] for row in answer["sources"]][-1] == "Next" and not answer["running"]


def test_the_first_page_replaces_the_link_after_a_redirect(api: Api, tmp_path: Path) -> None:
    api.add_links(URL)
    api.open_browser(URL)
    api._browser.pages = [_page(tmp_path, URL + "?signed-in")]
    (row,) = api.poll_browser()["sources"]
    assert row["kind"] == "PAGE" and api.plan("docx")["stem"] == "Lesson 1.2"


def test_pages_wait_while_a_conversion_runs(
    api: Api, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    api._browser.pages = [_page(tmp_path)]
    monkeypatch.setattr(api._workflow, "status", lambda: {"phase": "converting"})
    assert api.poll_browser() == {"running": True}
    assert len(api._browser.pages) == 1


def test_a_captured_page_needs_no_model_check(
    api: Api, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    jobs = []
    monkeypatch.setattr(api._workflow, "start", jobs.append)
    monkeypatch.setattr(ui_api, "models_ready", lambda model: False)
    api._browser.pages = [_page(tmp_path)]
    api.poll_browser()
    assert api.start_convert("hare", "docx") == {}
    assert jobs[0].sources[0].url == URL


def test_a_captured_page_is_converted_whole(tmp_path: Path) -> None:
    page = _page(tmp_path)
    before = page.path.read_bytes()
    document: DoclingDocument = batch.convert_sources([page], "hare", "en")
    text = document.export_to_markdown()
    for kept in ("Menu", "Lesson", "Outline", "Body text.", "The end"):
        assert kept in text
    assert page.path.read_bytes() == before  # the page can be converted again


def test_signing_out_closes_the_window_of_that_site(
    api: Api, monkeypatch: pytest.MonkeyPatch
) -> None:
    for site in ("example.org", "other.org"):
        browser_profiles.profile_dir(site).mkdir(parents=True)
    api.open_browser(URL)
    assert api.forget_site("other.org") == {"sites": ["example.org"]}
    assert api._browser.closed == 0
    assert api.forget_site("nothing.org") == {"sites": ["example.org"]}
    assert api.forget_site("example.org") == {"sites": []}
    assert api._browser.closed == 1

    def fail(site: str) -> None:
        raise OSError("in use")

    browser_profiles.profile_dir("example.org").mkdir(parents=True)
    monkeypatch.setattr(ui_browser_api, "forget", fail)
    assert api.forget_site("example.org")["error"] == "browser.forget_failed"
    assert api.browser_sites() == {"sites": ["example.org"]}


def test_pages_reach_the_list_through_the_real_handover(
    app_home: Path, window: FakeWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Process:
        def poll(self) -> int:
            return 0

    folders = []

    def popen(command: list[str], **options: object) -> Process:
        folders.append(Path(command[command.index("--capture-dir") + 1]))
        return Process()

    monkeypatch.setattr("unscan.browser_session.subprocess.Popen", popen)
    api = Api(Settings())
    api.open_browser(URL)
    save_page(folders[0], URL, "Saved", "<p>text</p>")
    assert api.poll_browser()["sources"][0]["name"] == "Saved"
    api.shutdown()
    assert not folders[0].exists()
