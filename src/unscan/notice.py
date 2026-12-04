"""Read the licence notice (``assets/NOTICE.md``) into chapters that the window can draw.

The file stays an ordinary Markdown document that people can read on GitHub. Only this small
subset is understood, and anything else is an error so that a typo shows up in the tests:

    # Title                          ignored
    Plain lines before the first chapter are the introduction.
    ## Licence name                  starts a chapter
    - [Name](https://url): role.     one component of the licence
      An indented line, or an indented "- " line, adds a detail to the component above.
    ```text ... ```                  the full licence text of the chapter

This module must not import any user-interface library.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator

NOTICE_FILE = Path(__file__).with_name("assets") / "NOTICE.md"
_COMPONENT = re.compile(r"- \[(?P<name>[^\]]+)\]\((?P<url>[^)\s]+)\)(?::\s*(?P<role>.+))?")
_LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")


@dataclass
class Component:
    """One project or artwork and what the notice says about it."""

    name: str
    url: str
    role: str = ""
    details: list[str] = field(default_factory=list)


@dataclass
class Chapter:
    """Everything under one licence."""

    title: str
    components: list[Component] = field(default_factory=list)
    text: str = ""  # the full licence text, when the notice carries it


@dataclass
class Notice:
    """The introduction and the chapters, in the order of the file."""

    intro: str = ""
    chapters: list[Chapter] = field(default_factory=list)


def plain(text: str) -> str:
    """Remove Markdown marks from a line: a link keeps its words, code loses its backticks."""
    return _LINK.sub(r"\1", text).replace("`", "").replace("**", "").strip()


def parse_notice(markdown: str) -> Notice:
    """Split the notice into an introduction and chapters.

    Args:
        markdown: The text of ``NOTICE.md``.

    Returns:
        The notice; every line of a licence text is kept as it is.

    Raises:
        ValueError: A line is not part of the supported subset.
    """
    notice = Notice()
    intro: list[str] = []
    lines = iter(enumerate(markdown.splitlines(), start=1))
    for number, line in lines:
        chapter = notice.chapters[-1] if notice.chapters else None
        if line.startswith("```"):
            if chapter is None:
                raise ValueError(f"line {number}: a licence text outside a chapter")
            chapter.text = _licence_text(lines)
        elif line.startswith("## "):
            notice.chapters.append(Chapter(title=plain(line[3:])))
        elif not line.strip() or line.startswith("# "):
            continue
        elif chapter is None:
            intro.append(plain(line))
        else:
            _add_line(chapter, line, number)
    notice.intro = " ".join(intro)
    return notice


def _licence_text(lines: Iterator[tuple[int, str]]) -> str:
    """Take the lines up to the closing fence, exactly as written."""
    text: list[str] = []
    for _, line in lines:
        if line.startswith("```"):
            return "\n".join(text).strip("\n")
        text.append(line)
    raise ValueError("a licence text is never closed")


def _add_line(chapter: Chapter, line: str, number: int) -> None:
    """Add a component, or a detail of the last component, to the chapter."""
    if match := _COMPONENT.fullmatch(line):
        chapter.components.append(
            Component(match["name"], match["url"], plain(match["role"] or ""))
        )
    elif line.startswith("  ") and chapter.components:
        chapter.components[-1].details.append(plain(line.strip().removeprefix("- ")))
    else:
        raise ValueError(f"line {number}: not understood: {line!r}")


def load_notice(path: Path = NOTICE_FILE) -> dict[str, object]:
    """Read the notice file and return it as plain data for the web page.

    Raises:
        OSError: The file cannot be read.
        ValueError: The file is not in the supported form.
    """
    return asdict(parse_notice(path.read_text(encoding="utf-8")))
