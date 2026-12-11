"""The files next to the pages that search engines and AI assistants read."""

from __future__ import annotations

from xml.sax.saxutils import escape

from unscan.settings import LANGUAGES

from .config import APP_NAME, LATEST_URL, PAGES, REPO_URL, SITE_URL, alternates, find_page
from .markup import strip_marks
from .texts import Texts


def sitemap() -> str:
    """Return sitemap.xml with every page and its language versions."""
    entries = []
    for page in PAGES:
        links = ""
        versions = alternates(page)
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
    guide = find_page("guide", "en")
    changes = find_page("changes", "en")
    assert home and models and licences and guide and changes
    lines = [
        f"# {APP_NAME}",
        "",
        f"> {texts('meta.description')}",
        "",
        "## Key facts",
        "",
        "- Inputs: PNG, JPG, GIF, WEBP, PDF (digital or scanned), screenshots and HTTP(S) links",
        "- Combine up to 50 inputs into one file in list order",
        "- Web conversion keeps main content and fetches links only when you start conversion",
        "- A built-in browser captures pages behind a sign-in; sign-ins stay on the computer",
        "- Outputs: Word (.docx), Excel (.xlsx), OpenDocument text (.odt) and spreadsheet (.ods),",
        "  plain text and Markdown",
        "- Fast options: choose a text reader or table mode, or enable editable equations in Word",
        "  and ODT by turning on formula and code recognition",
        "- LibreOffice reads the OpenDocument files; Google Docs and Google Sheets open all",
        "  of them (no direct Google export)",
        "- Systems: Windows 10 and 11 (64-bit), macOS on Apple silicon, Linux x86_64 (AppImage)",
        f"- Interface languages: {', '.join(LANGUAGES.values())}",
        *[f"- {fact}" for fact in facts],
        "",
        "## Links",
        "",
        f"- [Home]({home.url}): what it does, how it works and the FAQ",
        f"- [User guide]({guide.url}): installation, conversion, settings and the command line",
        f"- [What's new]({changes.url}): release notes by version",
        f"- [Download]({LATEST_URL}): the latest release on GitHub",
        f"- [Source code]({REPO_URL}): MIT licence",
        f"- [Model catalogue]({models.url}): optional extra models with size and licence",
        f"- [Licences and credits]({licences.url}): every component and its licence",
        "",
    ]
    return "\n".join(lines)
