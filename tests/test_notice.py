"""Test that the licence notice is read into chapters and stays in step with the other copies."""

import pytest

from scripts.sitegen.licences import COMPONENTS
from unscan import ui_api
from unscan.notice import NOTICE_FILE, load_notice, parse_notice, plain
from unscan.settings import Settings
from unscan.ui_api import Api

FONT_LICENCE = NOTICE_FILE.parents[1] / "web" / "fonts" / "OFL.txt"

SAMPLE = """# Title

Intro with a [link](https://x.example) and `code`.
More intro.

## MIT

- [Alpha](https://a.example): Does *a* thing.
- [Beta](https://b.example)
  A detail with `code`.
  - A listed detail

```text
  Full text
    indented
```

## Other

- [Gamma](https://g.example): Third.
"""


def test_plain_removes_markdown_marks() -> None:
    """Show words, not link syntax or backticks."""
    assert plain("A [link](https://x.example), `code`, **bold**") == "A link, code, bold"


def test_the_sample_is_split_into_chapters() -> None:
    """Keep the order, the components with their details and the licence text as written."""
    notice = parse_notice(SAMPLE)
    assert notice.intro == "Intro with a link and code. More intro."
    assert [chapter.title for chapter in notice.chapters] == ["MIT", "Other"]
    mit = notice.chapters[0]
    assert [(c.name, c.url, c.role) for c in mit.components] == [
        ("Alpha", "https://a.example", "Does *a* thing."),
        ("Beta", "https://b.example", ""),
    ]
    assert mit.components[1].details == ["A detail with code.", "A listed detail"]
    assert mit.text == "  Full text\n    indented"
    assert notice.chapters[1].text == ""


@pytest.mark.parametrize(
    "markdown",
    ["## A\n\nsome loose line", "```text\nnever closed", "```text\nx\n```", "## A\n- not a link"],
)
def test_lines_outside_the_supported_form_are_errors(markdown: str) -> None:
    """A typo in the file must not silently drop text."""
    with pytest.raises(ValueError):
        parse_notice(markdown)


def test_the_shipped_notice_is_grouped_by_licence() -> None:
    """The window gets one chapter per licence, and the two licence texts that are bundled."""
    data = load_notice()
    chapters = {chapter["title"]: chapter for chapter in data["chapters"]}
    assert list(chapters) == [
        "MIT",
        "Apache-2.0",
        "BSD-3-Clause",
        "BSD-2-Clause",
        "MIT-CMU",
        "CDLA-Permissive-2.0",
        "SIL Open Font License 1.1",
        "LGPL-3.0",
        "GPL-2.0 with the bootloader exception",
    ]
    assert data["intro"].startswith("UNscan is released under the MIT licence")
    assert chapters["Apache-2.0"]["text"].lstrip().startswith("Apache License")
    assert chapters["MIT"]["text"] == "" and chapters["MIT-CMU"]["text"] == ""
    for chapter in chapters.values():
        assert chapter["components"], chapter["title"]
        for component in chapter["components"]:
            assert component["url"].startswith("https://") and component["role"], component
    assert "```" not in repr(data) and "](" not in repr(data)


def test_the_font_licence_is_the_one_that_ships_with_the_font() -> None:
    """Show the text of web/fonts/OFL.txt, not a copy that could drift."""
    chapter = next(c for c in load_notice()["chapters"] if c["title"].startswith("SIL"))
    assert chapter["text"] == FONT_LICENCE.read_text(encoding="utf-8").strip("\n")


def test_the_website_and_the_app_name_the_same_components() -> None:
    """Every component of the website's list (but the app itself) is in the notice, same licence."""
    in_notice = {
        component["name"]: chapter["title"]
        for chapter in load_notice()["chapters"]
        for component in chapter["components"]
    }
    for group in COMPONENTS:
        for key, label, _url, licence in group:
            if key == "unscan":
                continue
            assert label in in_notice, label
            if licence and licence != "SIL Open Font License 1.1":
                assert in_notice[label] == licence, label
    assert in_notice["IBM Plex"] == "SIL Open Font License 1.1"


def test_the_bridge_hands_the_chapters_to_the_page(monkeypatch: pytest.MonkeyPatch) -> None:
    """Return the chapters, and an empty list instead of an error when the file is broken."""
    api = Api(Settings())
    assert [c["title"] for c in api.notice()["chapters"]][:2] == ["MIT", "Apache-2.0"]

    def broken() -> dict[str, object]:
        raise ValueError("line 3: not understood")

    monkeypatch.setattr(ui_api, "load_notice", broken)
    assert api.notice() == {"intro": "", "chapters": []}
