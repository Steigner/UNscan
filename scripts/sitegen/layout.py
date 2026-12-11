"""The parts every page shares: <head>, header, footer and the page shell."""

from __future__ import annotations

from unscan.settings import LANGUAGES

from .config import (
    APP_NAME,
    BING_TOKEN,
    LINUX_FILE,
    MACOS_FILE,
    MIN_DOWNLOADS_SHOWN,
    RELEASES_URL,
    REPO,
    REPO_URL,
    SEARCH_CONSOLE_TOKEN,
    SITE_URL,
    WINDOWS_FILE,
    Page,
    alternates,
    asset_url,
    find_page,
    relative_url,
)
from .markup import icon, inline, page_link, plain, sprite
from .texts import Texts

CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
    "font-src 'self'; connect-src https://api.github.com; base-uri 'self'; form-action 'none'"
)
PRELOAD_FONTS = ("ibm-plex-sans-latin-400-normal", "ibm-plex-sans-latin-300-normal")
PRELOAD_FONTS_LATIN_EXT = (
    "ibm-plex-sans-latin-ext-400-normal",
    "ibm-plex-sans-latin-ext-300-normal",
)


def head(page: Page, texts: Texts, title: str, description: str, ld: str, image: str) -> str:
    """Return the <head> element."""
    lines = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{plain(title)}</title>",
        f'<meta name="description" content="{plain(description)}">',
        '<meta name="robots" content="index, follow, max-image-preview:large">',
        f'<link rel="canonical" href="{page.url}">',
    ]
    versions = alternates(page)
    if len(versions) > 1:
        lines += [f'<link rel="alternate" hreflang="{p.lang}" href="{p.url}">' for p in versions]
        default = find_page(page.key, "en")
        if default is not None:
            lines.append(f'<link rel="alternate" hreflang="x-default" href="{default.url}">')
    lines += [
        '<meta name="color-scheme" content="light dark">',
        '<meta name="theme-color" content="#161616">',
        f'<meta http-equiv="Content-Security-Policy" content="{CSP}">',
    ]
    if SEARCH_CONSOLE_TOKEN:
        lines.append(f'<meta name="google-site-verification" content="{SEARCH_CONSOLE_TOKEN}">')
    if BING_TOKEN:
        lines.append(f'<meta name="msvalidate.01" content="{BING_TOKEN}">')
    lines += [
        '<meta property="og:type" content="website">',
        f'<meta property="og:site_name" content="{APP_NAME}">',
        f'<meta property="og:title" content="{plain(title)}">',
        f'<meta property="og:description" content="{plain(description)}">',
        f'<meta property="og:url" content="{page.url}">',
        f'<meta property="og:locale" content="{texts("locale")}">',
        f'<meta property="og:image" content="{SITE_URL}{image}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{plain(texts("meta.image_alt"))}">',
        '<meta name="twitter:card" content="summary_large_image">',
    ]
    lines += [
        f'<meta property="og:locale:alternate" content="{Texts(p.lang)("locale")}">'
        for p in versions
        if p.lang != page.lang
    ]
    fonts = PRELOAD_FONTS + (PRELOAD_FONTS_LATIN_EXT if page.lang in {"cs", "pl"} else ())
    lines += [
        f'<link rel="preload" href="{asset_url(page, f"fonts/{name}.woff2")}" as="font" '
        'type="font/woff2" crossorigin>'
        for name in fonts
    ]
    lines += [
        f'<link rel="stylesheet" href="{asset_url(page, "css/base.css")}">',
        f'<link rel="stylesheet" href="{asset_url(page, "css/sections.css")}">',
        f'<link rel="icon" href="{asset_url(page, "favicon.svg")}" type="image/svg+xml">',
        f'<link rel="icon" href="{asset_url(page, "favicon.ico")}" sizes="48x48">',
        f'<link rel="apple-touch-icon" href="{asset_url(page, "apple-touch-icon.png")}">',
        ld,
    ]
    return "<head>\n" + "\n".join(lines) + "\n</head>"


def language_picker(page: Page, texts: Texts, *, root: str = "") -> str:
    """Link to the matching page in each language, falling back to its home page."""
    options = []
    for lang, name in LANGUAGES.items():
        target = find_page(page.key, lang) or find_page("home", lang)
        assert target is not None
        href = relative_url(page, target)
        if root:
            href = root + (f"{target.directory}/" if target.directory else "")
        current = ' aria-current="true"' if lang == page.lang else ""
        check = icon("checkmark", 16) if current else ""
        options.append(
            f'<li><a href="{href}" hreflang="{lang}" lang="{lang}"{current}>'
            f"<span>{plain(name)}</span>{check}</a></li>"
        )
    label = plain(texts("nav.language"))
    name = plain(LANGUAGES[page.lang])
    return (
        '<details class="language-picker">'
        f'<summary class="language-trigger" aria-label="{label} ({name})" title="{label}">'
        f'{icon("translate", 16)}<span class="language-name" lang="{page.lang}">{name}</span>'
        f"{icon('chevron--down', 16)}</summary>"
        f'<ul class="language-menu" aria-label="{label}">{"".join(options)}</ul></details>'
    )


def header(page: Page, texts: Texts) -> str:
    """Return the top bar (a Carbon UI shell header)."""
    home = find_page("home", page.lang)
    assert home is not None
    nav = [
        (texts("nav.features"), page_link(page, "home", "#features")),
        (texts("nav.how"), page_link(page, "home", "#how-it-works")),
        (texts("nav.models"), page_link(page, "models")),
        (texts("nav.faq"), page_link(page, "home", "#faq")),
        (texts("nav.guide"), page_link(page, "guide")),
    ]
    links = "".join(f'<a href="{href}">{label}</a>' for label, href in nav)
    return (
        '<header class="shell"><div class="shell-in">'
        f'<a class="brand" href="{relative_url(page, home)}">'
        f'<img src="{asset_url(page, "favicon.svg")}" width="24" height="24" alt="">'
        f"<span>{APP_NAME}</span></a>"
        f'<nav class="shell-nav" aria-label="{plain(texts("nav.label"))}">{links}</nav>'
        '<div class="shell-end">'
        f"{language_picker(page, texts)}"
        f'<a class="shell-icon" href="{REPO_URL}" rel="noopener" aria-label="GitHub">'
        f"{icon('logo--github')}</a>"
        f'<a class="btn btn-primary btn-sm" href="{page_link(page, "home", "#download")}">'
        f"{texts('nav.download')}</a>"
        "</div></div></header>"
    )


def footer(page: Page, texts: Texts) -> str:
    """Return the page footer."""
    product = [
        (texts("footer.home"), page_link(page, "home")),
        (texts("footer.guide"), page_link(page, "guide")),
        (texts("footer.changes"), page_link(page, "changes")),
        (texts("nav.features"), page_link(page, "home", "#features")),
        (texts("nav.how"), page_link(page, "home", "#how-it-works")),
        (texts("nav.faq"), page_link(page, "home", "#faq")),
        (texts("footer.models"), page_link(page, "models")),
    ]
    project = [
        ("GitHub", REPO_URL),
        (texts("footer.releases"), RELEASES_URL),
        (texts("footer.issues"), f"{REPO_URL}/issues"),
        (texts("footer.licence"), f"{REPO_URL}/blob/main/LICENSE"),
        (texts("footer.licences"), page_link(page, "licences")),
    ]

    def column(title: str, links: list[tuple[str, str]]) -> str:
        items = "".join(f'<li><a href="{href}">{label}</a></li>' for label, href in links)
        return f'<div class="foot-col"><h2>{title}</h2><ul>{items}</ul></div>'

    return (
        '<footer class="foot"><div class="wrap foot-grid">'
        f'<div class="foot-about"><p class="foot-brand">{APP_NAME}</p>'
        f"<p>{inline(texts('footer.disclaimer'), page)}</p>"
        f"<p>{inline(texts('footer.no_tracking'), page)}</p></div>"
        f"{column(texts('footer.product'), product)}"
        f"{column(texts('footer.project'), project)}"
        "</div></footer>"
    )


def download_attrs() -> str:
    """Return the data attributes the script reads (repository, files, counter threshold)."""
    return (
        f'data-repo="{REPO}" data-windows="{WINDOWS_FILE}" data-macos="{MACOS_FILE}" '
        f'data-linux="{LINUX_FILE}" '
        f'data-min="{MIN_DOWNLOADS_SHOWN}"'
    )


def shell(
    page: Page,
    texts: Texts,
    *,
    title: str,
    description: str,
    body: str,
    ld: str,
    image: str,
) -> str:
    """Wrap the main content of a page in the shared head, header and footer.

    Args:
        page: The page being built.
        texts: The texts of its language.
        title: The <title> and social title.
        description: The meta description.
        body: The content of <main>.
        ld: The JSON-LD script element.
        image: The social picture, relative to the site root.

    Returns:
        The complete HTML document.
    """
    content = (
        f'<a class="skip" href="#main">{plain(texts("skip"))}</a>'
        f'{header(page, texts)}<main id="main">{body}</main>{footer(page, texts)}'
    )
    return (
        "<!doctype html>\n"
        f'<html lang="{page.lang}">\n'
        f"{head(page, texts, title, description, ld, image)}\n"
        f"<body {download_attrs()}>\n{sprite(content)}\n{content}\n"
        f'<script src="{asset_url(page, "js/site.js")}" defer></script>\n'
        "</body>\n</html>\n"
    )
