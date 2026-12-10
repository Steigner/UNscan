"""Test adding and arranging inputs through the bridge."""

from pathlib import Path

import pytest
from conftest import FakeWindow
from docling_core.types.doc import DoclingDocument

from unscan import batch, ui_sources
from unscan.settings import Settings
from unscan.ui_api import Api


def test_arrange_links_and_files(
    app_home: Path, window: FakeWindow, png: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ui_sources, "documents_folder", lambda: Path("DOCS"))
    api = Api(Settings())
    url = "https://example.com/docs/report.pdf?token=abcd"
    answer = api.add_links(f"<{url}> bad {url} https://example.com/")
    link, home = answer["sources"]
    assert answer["skipped"] == 2 and answer["name"] == "report.docx"
    assert answer["folder"] == "DOCS"
    assert link == {
        "id": link["id"],
        "name": "example.com/docs/report.pdf",
        "kind": "LINK",
        "url": url,
        "size": None,
        "width": None,
        "height": None,
        "thumbnail": "",
        "pasted": False,
    }

    scan2 = png.with_name("Scan 2.png")
    scan10 = png.with_name("Scan 10.png")
    for path in (scan2, scan10):
        path.write_bytes(png.read_bytes())
    window.dialog_answer = [str(scan10), str(scan2), str(scan10), "note.txt"]
    answer = api.choose_file()
    assert window.dialogs[-1][1]["allow_multiple"] is True
    assert answer["skipped"] == 2 and answer["folder"] == str(png.parent)
    assert [row["name"] for row in answer["sources"][2:]] == ["Scan 2.png", "Scan 10.png"]
    assert api.move_source(link["id"], -1)["sources"][0] == link
    assert api.move_source(home["id"], -1)["name"] == "example.com.docx"
    assert api.plan("md", "Typed")["name"] == "Typed.md"
    assert api.remove_source(home["id"])["sources"][0] == link
    assert api.clear()["sources"] == []
    assert api.add_links(url)["sources"][0]["id"] != link["id"]


def test_link_limit_and_busy_refusal(app_home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    api = Api(Settings())
    assert api.add_links("not http:///no-host")["error"] == "error.link_invalid"
    result = api.add_links(" ".join(f"https://example.test/{n}" for n in range(52)))
    assert len(result["sources"]) == 50 and result["skipped"] == 2
    assert api.add_links("https://example.test/extra")["error"] == "sources.too_many"
    assert api.add_links("https://example.test/0")["skipped"] == 1
    source_id = result["sources"][0]["id"]
    monkeypatch.setattr(api._workflow, "status", lambda: {"phase": "converting"})
    assert api.choose_file()["error"] == "busy.refused"
    assert api.paste_image()["error"] == "busy.refused"
    assert api.remove_source(source_id)["error"] == "busy.refused"
    assert api.move_source(source_id, 1)["error"] == "busy.refused"
    assert api.add_links("https://example.test/extra")["error"] == "busy.refused"
    assert api.start_convert("hare", "md")["error"] == "busy.refused"
    # "New document" always works: it cancels the conversion and empties the list.
    assert api.clear()["sources"] == []


def test_duplicate_links_keep_a_finished_preview(
    app_home: Path, monkeypatch: pytest.MonkeyPatch, sample_document: DoclingDocument
) -> None:
    """Keep the converted document when every pasted link is already listed."""
    monkeypatch.setattr(batch, "convert_sources", lambda *args: sample_document)
    api = Api(Settings())
    first = api.add_links("https://example.test/a.pdf")
    assert api.start_convert("hare", "preview") == {}
    api._workflow.wait(10)
    finished = api.poll()
    assert finished["phase"] == "done" and finished["saved"] is None

    again = api.add_links("https://example.test/a.pdf")
    assert "error" not in again and again["skipped"] == 1
    assert again["sources"] == first["sources"] and again["changed"] is False
    assert api.poll() == finished
    assert api.add_links("nothing here")["error"] == "error.link_invalid"

    added = api.add_links("https://example.test/b.pdf")
    status = api.poll()
    assert status["phase"] == "idle" and status["sources"] == added["sources"]


def test_paste_all_supported_files(
    app_home: Path, png: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    another = png.with_name("second.png")
    another.write_bytes(png.read_bytes())
    clipboard = [str(another), "unreadable.txt", str(png), str(another)]
    monkeypatch.setattr(ui_sources.ImageGrab, "grabclipboard", lambda: clipboard)
    result = Api(Settings()).paste_image()
    assert [row["name"] for row in result["sources"]] == [another.name, png.name]
    assert result["skipped"] == 2


def test_drop_all_supported_files(app_home: Path, window: FakeWindow, png: Path) -> None:
    """Append a drop in order only when the page consumes its notification."""
    another = png.with_name("second.png")
    another.write_bytes(png.read_bytes())
    dropped = [another, png, png.with_suffix(".txt"), another]
    api = Api(Settings())
    api._on_drop({"dataTransfer": {"files": [{"pywebviewFullPath": str(p)} for p in dropped]}})
    assert api.poll()["sources"] == []
    assert window.scripts == ["window.OTG && OTG.onFilesDropped(1)"]
    answer = api.add_dropped(1)
    assert [row["name"] for row in answer["sources"]] == [another.name, png.name]
    assert answer["stem"] == "second" and answer["skipped"] == 2
    assert api.add_dropped(1) == {"cancelled": True}


@pytest.mark.parametrize("refusal", ["at_drop", "at_add", "page_busy"])
def test_refused_drop_is_discarded(
    app_home: Path, png: Path, window: FakeWindow, monkeypatch: pytest.MonkeyPatch, refusal: str
) -> None:
    """Reject drops while either the bridge or the page is converting."""
    api = Api(Settings())
    phase = "converting" if refusal == "at_drop" else "idle"
    monkeypatch.setattr(api._workflow, "status", lambda: {"phase": phase})
    api._on_drop({"dataTransfer": {"files": [{"pywebviewFullPath": str(png)}]}})
    phase = "converting" if refusal == "at_add" else "done"
    assert api.add_dropped(1, refuse=refusal == "page_busy")["error"] == "busy.refused"
    phase = "idle"
    assert api.add_dropped(1) == {"cancelled": True}
    assert api.poll()["sources"] == []
