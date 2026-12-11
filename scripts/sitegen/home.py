"""The home page: one long page that explains the app and gets it downloaded."""

from __future__ import annotations

from urllib.parse import quote

from . import seo
from .config import (
    LATEST_URL,
    LINUX_FILE,
    MACOS_FILE,
    REPO_URL,
    SITE_URL,
    SUPPORT_URL,
    WINDOWS_FILE,
    Page,
    asset_url,
)
from .demo import demo
from .layout import shell
from .markup import icon, inline, plain
from .texts import Texts

DIRECT = LATEST_URL + "/download/"
# The systems of the download cards: key, name, logo and the file that the link downloads.
SYSTEMS = (
    ("windows", "Windows", "logo--windows", WINDOWS_FILE),
    ("macos", "macOS", "logo--apple", MACOS_FILE),
    ("linux", "Linux", "logo--linux", LINUX_FILE),
)
# The SmartScreen screenshots (the owner's, with what to click marked): file name, width, height.
SMARTSCREEN = (("smartscreen-more-info", 664, 607), ("smartscreen-run-anyway", 664, 607))


def download_buttons(texts: Texts, where: str) -> str:
    """Return the three download buttons. The script puts the visitor's system first."""
    windows = texts("hero.download_windows")
    macos = texts("hero.download_macos")
    linux = texts("hero.download_linux")
    return (
        f'<div class="dl" data-dl="{where}">'
        f'<a class="btn btn-primary" data-os="windows" href="{DIRECT}{WINDOWS_FILE}" '
        f'data-primary="{plain(windows)}" data-secondary="{plain(texts("hero.also_windows"))}">'
        f"<span>{windows}</span>{icon('download')}</a>"
        f'<a class="btn btn-tertiary" data-os="macos" href="{DIRECT}{MACOS_FILE}" '
        f'data-primary="{plain(macos)}" data-secondary="{plain(texts("hero.also_macos"))}">'
        f"<span>{texts('hero.also_macos')}</span>{icon('download')}</a>"
        f'<a class="btn btn-tertiary" data-os="linux" href="{DIRECT}{LINUX_FILE}" '
        f'data-primary="{plain(linux)}" data-secondary="{plain(texts("hero.also_linux"))}">'
        f"<span>{texts('hero.also_linux')}</span>{icon('download')}</a></div>"
    )


def system_cards(texts: Texts) -> str:
    """Return a card for each system with a direct link to its installer.

    The cards work without the script, which only marks the visitor's own system.
    """
    cards = "".join(
        f'<li class="os-card" data-os="{key}">'
        f'<span class="os-tag" hidden>{texts("cta.yours")}</span>'
        f"{icon(logo, 56, 'os-logo')}"
        f"<h3>{name}</h3>"
        f'<p class="os-detail">{texts(f"cta.detail_{key}")}</p>'
        f'<a class="btn btn-primary" href="{DIRECT}{file}" '
        f'aria-label="{plain(texts(f"hero.download_{key}"))}">'
        f"<span>{texts('cta.get')}</span>{icon('download')}</a>"
        f'<p class="os-file">{file}</p></li>'
        for key, name, logo, file in SYSTEMS
    )
    return f'<ul class="os-cards">{cards}</ul>'


def hero(page: Page, texts: Texts) -> str:
    """Return the first screen: promise, download buttons and the demo."""
    facts = "".join(
        f"<li>{icon('checkmark', 20)}<span>{inline(fact, page)}</span></li>"
        for fact in texts.raw("hero.facts")
    )
    mail = f"mailto:?subject={quote(texts('hero.mobile_subject'))}&body={quote(page.url)}"
    return (
        '<section class="hero" aria-labelledby="hero-title"><div class="wrap hero-grid">'
        '<div class="hero-copy">'
        f'<h1 id="hero-title">{inline(texts("hero.title"), page)}</h1>'
        f'<p class="lead">{inline(texts("hero.lead"), page)}</p>'
        f'<p class="small">{inline(texts("hero.whats_new"), page)}</p>'
        f"{download_buttons(texts, 'hero')}"
        f'<p class="dl-mobile" hidden>{texts("hero.mobile")} '
        f'<a href="{mail}">{texts("hero.mobile_link")}</a></p>'
        f'<ul class="facts">{facts}</ul>'
        '<p class="stats" data-stats hidden>'
        f'<span data-version="{plain(texts("hero.version"))}"></span>'
        f'<span data-downloads="{plain(texts("hero.downloads"))}"></span></p>'
        f'<a class="textlink" href="{REPO_URL}" rel="noopener">{texts("hero.source")}'
        f"{icon('launch', 16)}</a></div>"
        f'<div class="hero-demo">{demo(page, texts)}</div></div></section>'
    )


def why(page: Page, texts: Texts) -> str:
    """Return the section about what is wrong with typical converters."""
    items = "".join(
        f"<li><h3>{inline(item['title'], page)}</h3><p>{inline(item['text'], page)}</p></li>"
        for item in texts.raw("why.items")
    )
    return (
        '<section class="band band-white" id="why" aria-labelledby="why-title">'
        '<div class="wrap split">'
        f'<div><h2 id="why-title">{texts("why.title")}</h2>'
        f'<p class="intro">{inline(texts("why.intro"), page)}</p></div>'
        f'<ul class="rows">{items}</ul></div></section>'
    )


def features(page: Page, texts: Texts) -> str:
    """Return the grid of features."""
    tiles = "".join(
        '<li class="tile">'
        f"{icon(item['icon'], 32, 'tile-icon')}"
        f"<h3>{inline(item['title'], page)}</h3><p>{inline(item['text'], page)}</p></li>"
        for item in texts.raw("features.items")
    )
    return (
        '<section class="band" id="features" aria-labelledby="features-title">'
        f'<div class="wrap"><h2 id="features-title">{texts("features.title")}</h2>'
        f'<ul class="tiles">{tiles}</ul></div></section>'
    )


def _shot(page: Page, texts: Texts, step: str) -> str:
    """Return one app screenshot, in the light or dark version that matches the visitor."""
    light = asset_url(page, f"img/app-{step}-light-{page.lang}.webp")
    dark = asset_url(page, f"img/app-{step}-dark-{page.lang}.webp")
    return (
        f'<figure class="shot shot-{step}"><picture>'
        f'<source media="(prefers-color-scheme: dark)" srcset="{dark}">'
        f'<img src="{light}" width="1200" height="760" loading="lazy" '
        f'alt="{plain(texts(f"how.alt_{step}"))}"></picture></figure>'
    )


def how(page: Page, texts: Texts) -> str:
    """Return the three steps with screenshots of the app."""
    steps = "".join(
        f"<li><h3>{inline(step['title'], page)}</h3><p>{inline(step['text'], page)}</p></li>"
        for step in texts.raw("how.steps")
    )
    switch = (
        f'<div class="switch shots-switch" role="group" aria-label="{plain(texts("how.shots"))}">'
        f'<button type="button" data-shot="ready" aria-pressed="true">{texts("how.shot_ready")}'
        "</button>"
        f'<button type="button" data-shot="done" aria-pressed="false">{texts("how.shot_done")}'
        "</button></div>"
    )
    return (
        '<section class="band band-white" id="how-it-works" aria-labelledby="how-title">'
        '<div class="wrap split split-wide">'
        f'<div><h2 id="how-title">{texts("how.title")}</h2><ol class="steps">{steps}</ol>'
        f'<div class="note" role="note">{icon("information", 20)}<p>'
        f"<strong>{texts('how.note_title')}</strong> {inline(texts('how.note'), page)}</p></div>"
        f'<p class="small">{inline(texts("how.guide"), page)}</p>'
        f'</div><div class="shots" data-shots data-shot="ready">{switch}'
        f"{_shot(page, texts, 'ready')}{_shot(page, texts, 'done')}</div></div></section>"
    )


def _browser_shot(page: Page, texts: Texts, state: str) -> str:
    """Return one picture of the built-in browser window (the page, or its preview)."""
    src = asset_url(page, f"img/browser-{state}-{page.lang}.webp")
    return (
        f'<figure class="shot shot-{state}"><img src="{src}" width="1200" height="760" '
        f'loading="lazy" alt="{plain(texts(f"browser.alt_{state}"))}"></figure>'
    )


def browser(page: Page, texts: Texts) -> str:
    """Return the section about pages behind a sign-in, with the browser window."""
    items = "".join(
        f"<li>{icon('checkmark', 20)}<span>{inline(item, page)}</span></li>"
        for item in texts.raw("browser.items")
    )
    switch = (
        '<div class="switch shots-switch" role="group" '
        f'aria-label="{plain(texts("browser.shots"))}">'
        f'<button type="button" data-shot="page" aria-pressed="true">{texts("browser.shot_page")}'
        "</button>"
        f'<button type="button" data-shot="preview" aria-pressed="false">'
        f"{texts('browser.shot_preview')}</button></div>"
    )
    return (
        '<section class="band" id="browser" aria-labelledby="browser-title">'
        '<div class="wrap split split-wide">'
        f'<div><h2 id="browser-title">{texts("browser.title")}</h2>'
        f'<p class="intro">{inline(texts("browser.text"), page)}</p>'
        f'<ul class="checks">{items}</ul>'
        f'<p class="small">{inline(texts("browser.guide"), page)}</p></div>'
        f'<div class="shots" data-shots data-shot="page">{switch}'
        f"{_browser_shot(page, texts, 'page')}{_browser_shot(page, texts, 'preview')}</div>"
        "</div></section>"
    )


def use_cases(page: Page, texts: Texts) -> str:
    """Return the section with typical uses (the searches people make)."""
    cards = "".join(
        f"<li><h3>{inline(item['title'], page)}</h3><p>{inline(item['text'], page)}</p></li>"
        for item in texts.raw("use.items")
    )
    return (
        '<section class="band band-follow" id="use-cases" aria-labelledby="use-title">'
        f'<div class="wrap"><h2 id="use-title">{texts("use.title")}</h2>'
        f'<ul class="uses">{cards}</ul></div></section>'
    )


def models(page: Page, texts: Texts) -> str:
    """Return the comparison of the two built-in models."""
    head = "".join(f'<th scope="col">{cell}</th>' for cell in texts.raw("models.head"))
    rows = "".join(
        f'<tr><th scope="row">{row[0]}</th>'
        + "".join(f"<td>{cell}</td>" for cell in row[1:])
        + "</tr>"
        for row in texts.raw("models.rows")
    )
    return (
        '<section class="band band-white" id="speed" aria-labelledby="speed-title">'
        '<div class="wrap split">'
        f'<div><h2 id="speed-title">{texts("models.title")}</h2>'
        f'<p class="intro">{inline(texts("models.intro"), page)}</p>'
        f'<p class="intro">{inline(texts("models.more"), page)}</p></div>'
        f'<div><table class="dt models-table"><caption>{texts("models.caption")}</caption>'
        f"<thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>"
        f'<p class="small">{inline(texts("models.note"), page)}</p></div></div></section>'
    )


def privacy(page: Page, texts: Texts) -> str:
    """Return the complete list of what the app may use the network for."""
    items = "".join(
        f"<li>{icon('arrow--right', 20)}<span>{inline(item, page)}</span></li>"
        for item in texts.raw("privacy.items")
    )
    return (
        '<section class="band" id="privacy" aria-labelledby="privacy-title">'
        '<div class="wrap split">'
        f'<div><h2 id="privacy-title">{texts("privacy.title")}</h2>'
        f'<p class="intro">{inline(texts("privacy.intro"), page)}</p></div>'
        f'<div><ul class="checks">{items}</ul>'
        f'<p class="intro">{inline(texts("privacy.outro"), page)}</p></div></div></section>'
    )


def faq(page: Page, texts: Texts) -> str:
    """Return the accordion of frequent questions."""
    items = "".join(
        '<details class="acc">'
        f"<summary><span>{inline(item['q'], page)}</span>{icon('chevron--down', 20)}</summary>"
        f'<div class="acc-body"><p>{inline(item["a"], page)}</p></div></details>'
        for item in texts.raw("faq.items")
    )
    return (
        '<section class="band band-white" id="faq" aria-labelledby="faq-title">'
        '<div class="wrap split">'
        f'<h2 id="faq-title">{texts("faq.title")}</h2><div class="accs">{items}</div>'
        "</div></section>"
    )


def _steps(page: Page, texts: Texts, key: str) -> str:
    """Return numbered steps without titles."""
    items = "".join(f"<li><p>{inline(step, page)}</p></li>" for step in texts.raw(key))
    return f'<ol class="steps">{items}</ol>'


def safe(page: Page, texts: Texts) -> str:
    """Return the warnings an unsigned app meets on first start, and what to click."""
    shots = "".join(
        f'<figure class="shot"><img src="{asset_url(page, f"img/{name}.webp")}" '
        f'width="{width}" height="{height}" loading="lazy" alt="{plain(alt)}"></figure>'
        for (name, width, height), alt in zip(
            SMARTSCREEN, texts.raw("safe.windows_alt"), strict=True
        )
    )
    return (
        '<section class="band" id="safe" aria-labelledby="safe-title"><div class="wrap">'
        f'<h2 id="safe-title">{texts("safe.title")}</h2>'
        f'<p class="intro">{inline(texts("safe.intro"), page)}</p><div class="safe">'
        f'<div class="safe-windows"><h3>Windows</h3>{_steps(page, texts, "safe.windows_steps")}'
        f'<div class="safe-shots">{shots}</div></div>'
        f"<div><h3>macOS</h3>{_steps(page, texts, 'safe.macos_steps')}</div>"
        f"<div><h3>Linux</h3>{_steps(page, texts, 'safe.linux_steps')}"
        f'<a class="textlink" href="{DIRECT}{LINUX_FILE}">{texts("safe.linux_download")}'
        f"{icon('download', 16)}</a></div></div>"
        f'<p class="small">{inline(texts("safe.check"), page)}</p></div></section>'
    )


def final_call(page: Page, texts: Texts) -> str:
    """Return the closing section: a download card for each system, and what is needed."""
    needs = "".join(
        f"<li>{icon('checkmark', 20)}<span>{inline(item, page)}</span></li>"
        for item in texts.raw("cta.requirements")
    )
    return (
        '<section class="band band-blue" id="download" aria-labelledby="download-title">'
        '<div class="wrap">'
        f'<h2 id="download-title">{texts("cta.title")}</h2>'
        f'<p class="intro">{inline(texts("cta.text"), page)}</p>'
        f"{system_cards(texts)}"
        f'<p class="os-note">{texts("cta.direct")}</p>'
        '<div class="split cta-more">'
        f'<div><p class="small">{inline(texts("cta.warning"), page)}</p>'
        f'<a class="textlink" href="{LATEST_URL}" rel="noopener">{texts("cta.all_downloads")}'
        f"{icon('launch', 16)}</a></div>"
        f'<div><h3>{texts("cta.requirements_title")}</h3><ul class="checks">{needs}</ul>'
        f'<div class="support"><p>{inline(texts("cta.support"), page)}</p>'
        f'<a class="btn btn-ghost-blue" href="{SUPPORT_URL}" rel="noopener">'
        f"<span>{texts('cta.support_button')}</span>{icon('cafe')}</a></div></div></div>"
        "</div></section>"
    )


def render(page: Page, texts: Texts) -> str:
    """Build the whole home page."""
    image = f"img/social-{page.lang}.png"
    body = "".join(
        section(page, texts)
        for section in (
            hero,
            why,
            features,
            how,
            browser,
            use_cases,
            models,
            privacy,
            faq,
            safe,
            final_call,
        )
    )
    ld = seo.graph(
        seo.website(page, texts),
        seo.software(page, texts, f"{SITE_URL}img/app-done-light-{page.lang}.webp"),
        seo.faq(texts),
    )
    return shell(
        page,
        texts,
        title=texts("meta.title"),
        description=texts("meta.description"),
        body=body,
        ld=ld,
        image=image,
    )
