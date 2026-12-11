"""Render every page and file of the website, and write them to site/."""

from __future__ import annotations

from pathlib import Path

from . import files, home, subpages
from .config import PAGES, SITE_DIR, Page
from .texts import Texts


def render_page(page: Page) -> str:
    """Render one page in its language."""
    texts = Texts(page.lang)
    if page.key == "home":
        return home.render(page, texts)
    if page.key == "licences":
        return subpages.licences(page, texts)
    if page.key == "models":
        return subpages.catalog(page, texts)
    if page.key == "guide":
        return subpages.guide(page, texts)
    if page.key == "changes":
        return subpages.changes(page, texts)
    raise KeyError(f"unknown page {page.key!r}")


def render_all() -> dict[Path, str]:
    """Render everything. The result maps each file to its text."""
    result = {page.file: render_page(page) for page in PAGES}
    result[SITE_DIR / "404.html"] = subpages.not_found(Texts("en"))
    result[SITE_DIR / "sitemap.xml"] = files.sitemap()
    result[SITE_DIR / "robots.txt"] = files.robots()
    result[SITE_DIR / "llms.txt"] = files.llms()
    return result


def stale_files() -> list[Path]:
    """List the generated files that differ from what the texts and templates produce."""
    stale = []
    for path, content in render_all().items():
        current = path.read_text(encoding="utf-8") if path.is_file() else None
        if current != content:
            stale.append(path)
    return stale


def write_all() -> list[Path]:
    """Write every generated file and return their paths."""
    rendered = render_all()
    for path, content in rendered.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
    return list(rendered)
