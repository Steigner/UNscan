"""The files next to the pages that search engines and AI assistants read."""

from __future__ import annotations

from xml.sax.saxutils import escape

from .config import APP_NAME, LATEST_URL, PAGES, REPO_URL, SITE_URL, Page, find_page
from .markup import strip_marks
from .texts import Texts


def _alternates(page: Page) -> list[Page]:
    return [p for p in PAGES if p.key == page.key]


def sitemap() -> str:
    """Return sitemap.xml with every page and its language versions."""
    entries = []
    for page in PAGES:
        links = ""
        versions = _alternates(page)
        if len(versions) > 1:
            links = "".join(
                f'<xhtml:link rel="alternate" hreflang="{p.lang}" href="{escape(p.url)}"/>'
                for p in versions
            )
            default = find_page(page.key, "en")
            if default is not None:
                url = escape(default.url)
                links += f'<xhtml:link rel="alternate" hreflang="x-default" href="{url}"/>'
        entries.append(f"<url><loc>{escape(page.url)}</loc>{links}</url>")
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(entries) + "\n</urlset>\n"
    )


def robots() -> str:
    """Return robots.txt: everything may be crawled, and here is the sitemap."""
    return f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n"


def llms() -> str:
    """Return llms.txt, a short plain description for AI assistants."""
    texts = Texts("en")
    facts = [strip_marks(fact) for fact in texts.raw("hero.facts")]
    home = find_page("home", "en")
    models = find_page("models", "en")
    licences = find_page("licences", "en")
    assert home and models and licences
    lines = [
        f"# {APP_NAME}",
        "",
        f"> {texts('meta.description')}",
        "",
        "## Key facts",
        "",
        "- Inputs: PNG, JPG, GIF, WEBP and PDF (digital or scanned), or a pasted screenshot",
        "- Outputs: Word (.docx), Excel (.xlsx), OpenDocument text (.odt) and spreadsheet (.ods),",
        "  plain text and Markdown",
        "- LibreOffice reads the OpenDocument files; Google Docs and Google Sheets open all",
        "  of them (no direct Google export)",
        "- Systems: Windows 10 and 11 (64-bit), macOS on Apple silicon",
        "- Languages: English, Czech, German, French, Italian",
        *[f"- {fact}" for fact in facts],
        "",
        "## Links",
        "",
        f"- [Home]({home.url}): what it does, how it works and the FAQ",
        f"- [Download]({LATEST_URL}): the latest release on GitHub",
        f"- [Source code]({REPO_URL}): MIT licence",
        f"- [Model catalogue]({models.url}): optional extra models with size and licence",
        f"- [Licences and credits]({licences.url}): every component and its licence",
        "",
    ]
    return "\n".join(lines)
