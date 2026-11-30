"""The hero demo: one scanned page and the Word document made from it.

The scan is read from top to bottom and the document appears: a real heading, a real paragraph,
a real list and a real table, each with a label that names the Word style. A Replay button plays
the moment again. The sample text comes from sample.py, so it is the text that the real app read
from the pictured scan.
"""

from __future__ import annotations

import html

from .config import Page, asset_url
from .markup import icon, inline, plain
from .sample import SAMPLES, sample_language
from .texts import Texts


def _tag(label: str) -> str:
    """Return the label of an element: its Word style."""
    return f'<span class="tg">{label}</span>'


def _document(page: Page, texts: Texts) -> str:
    """Return the Word page of the demo."""
    lang = sample_language(page.lang)
    sample = SAMPLES[lang]
    esc = html.escape
    sentences = " ".join(f'<span class="ln">{esc(s)}</span>' for s in sample.sentences)
    bullets = "".join(f"<li>{esc(item)}</li>" for item in sample.bullets)
    head = "".join(f"<th>{esc(cell)}</th>" for cell in sample.header)
    rows = "".join(
        "<tr>" + "".join(f"<td>{esc(cell)}</td>" for cell in row) + "</tr>" for row in sample.rows
    )
    return (
        '<div class="sheet">'
        f'<p class="w-title" data-step="1">{_tag(texts("demo.tag_heading"))}'
        f'<span lang="{lang}">{esc(sample.title)}</span></p>'
        f'<p class="w-text" data-step="2">{_tag(texts("demo.tag_text"))}'
        f'<span lang="{lang}">{sentences}</span></p>'
        f'<div class="w-list" data-step="3">{_tag(texts("demo.tag_list"))}'
        f'<ul lang="{lang}">{bullets}</ul></div>'
        f'<div class="w-table" data-step="4">{_tag(texts("demo.tag_table"))}'
        f'<table lang="{lang}"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'
        "</div>"
    )


def _controls(texts: Texts) -> str:
    """Return the replay button."""
    return (
        '<div class="demo-bar">'
        f'<button type="button" class="ghost" data-replay>{icon("restart", 16)}'
        f"<span>{texts('demo.replay')}</span></button></div>"
    )


def demo(page: Page, texts: Texts) -> str:
    """Return the complete hero demo."""
    scan = asset_url(page, f"img/scan-{sample_language(page.lang)}.webp")
    corners = "".join(f'<i class="corner c-{name}"></i>' for name in ("tl", "tr", "bl", "br"))
    return (
        f'<div class="demo play" data-demo role="group" '
        f'aria-label="{plain(texts("demo.label"))}">'
        f"{_controls(texts)}"
        '<div class="demo-stage">'
        f'<figure class="pane scan"><figcaption>{texts("demo.scan")}</figcaption>'
        '<div class="scan-frame">'
        f'<img src="{scan}" width="640" height="456" fetchpriority="high" '
        f'alt="{plain(texts("demo.scan_alt"))}">'
        f'<span class="scan-line" aria-hidden="true"></span>{corners}</div></figure>'
        f'<div class="demo-arrow" aria-hidden="true">{icon("arrow--right", 24)}</div>'
        f'<figure class="pane word"><figcaption>{texts("demo.word")}</figcaption>'
        f"{_document(page, texts)}</figure></div>"
        f'<p class="demo-caption">{inline(texts("demo.caption"), page)}</p>'
        "</div>"
    )
