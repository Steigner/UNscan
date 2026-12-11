"""The guide, release notes, licences, model catalogue and 404 page."""

from __future__ import annotations

import html
import json

from unscan.catalog import CatalogModel, note_for, parse_catalog

from . import seo
from .config import APP_NAME, RELEASES_URL, SITE_DIR, Page, base_path
from .layout import CSP, language_picker, shell
from .licences import COMPONENTS
from .markup import inline, page_link, plain, sprite
from .texts import Texts


def _crumbs(page: Page, texts: Texts, label: str) -> str:
    """Return the breadcrumb trail of a sub page."""
    return (
        f'<nav class="crumbs" aria-label="{plain(texts("nav.breadcrumb"))}"><ol>'
        f'<li><a href="{page_link(page, "home")}">UNscan</a></li>'
        f'<li aria-current="page">{html.escape(label)}</li></ol></nav>'
    )


def _page_head(
    page: Page, texts: Texts, label: str, title: str, intro: str, *, wrap: str = "wrap"
) -> str:
    """Return the top of a sub page: breadcrumbs, the one h1 and an intro."""
    return (
        f'<section class="band band-white page-head"><div class="{wrap}">'
        f"{_crumbs(page, texts, label)}<h1>{html.escape(title)}</h1>"
        f'<p class="intro">{inline(intro, page)}</p></div></section>'
    )


def _sub_page(
    page: Page, texts: Texts, *, title: str, description: str, body: str, label: str
) -> str:
    """Wrap sub page content with the shared shell and breadcrumb data."""
    image = f"img/social-{page.lang}.png"
    ld = seo.graph(seo.website(page, texts), seo.breadcrumb(page, label))
    return shell(page, texts, title=title, description=description, body=body, ld=ld, image=image)


def licences(page: Page, texts: Texts) -> str:
    """Build the licences and credits page."""
    head = "".join(f'<th scope="col">{cell}</th>' for cell in texts.raw("licences.head"))
    groups = []
    for name, rows in zip(texts.raw("licences.groups"), COMPONENTS, strict=True):
        body = "".join(
            f'<tr><th scope="row"><a href="{url}" rel="noopener">{html.escape(label)}</a></th>'
            f"<td>{plain(texts(f'licences.purposes.{key}'))}</td>"
            f"<td>{plain(licence or texts(f'licences.terms.{key}'))}</td></tr>"
            for key, label, url, licence in rows
        )
        groups.append(
            f"<h2>{html.escape(name)}</h2>"
            f'<div class="table-scroll"><table class="dt"><thead><tr>{head}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>"
        )
    full = f'<p class="intro">{inline(texts("licences.full"), page)}</p>'
    content = (
        _page_head(
            page,
            texts,
            texts("licences.breadcrumb"),
            texts("licences.title"),
            texts("licences.intro"),
        )
        + '<section class="band"><div class="wrap prose">'
        + "".join(groups)
        + full
        + "</div></section>"
    )
    return _sub_page(
        page,
        texts,
        title=texts("licences.meta_title"),
        description=texts("licences.meta_description"),
        body=content,
        label=texts("licences.breadcrumb"),
    )


_CLI_EXAMPLES = (
    "uv run python -m unscan --convert a.png b.pdf out.docx",
    "uv run python -m unscan --convert https://example.com/ article.odt",
    "uv run python -m unscan --convert scan.png result.docx "
    "--speed hare --language {language} --reader rapidocr_small --tables accurate --formulas",
)


def _article(page: Page, texts: Texts, content: str) -> str:
    """Build the shared heading and narrow reading column of a text page."""
    key = page.key
    title = texts(f"{key}.title")
    head = _page_head(page, texts, title, title, texts(f"{key}.intro"), wrap="wrap article")
    body = head + f'<div class="band"><div class="wrap prose article">{content}</div></div>'
    return _sub_page(
        page,
        texts,
        title=texts(f"{key}.meta_title"),
        description=texts(f"{key}.intro"),
        body=body,
        label=title,
    )


def guide(page: Page, texts: Texts) -> str:
    """Build the user guide and its linked table of contents."""
    sections = texts.raw("guide.sections")
    links = "".join(
        f'<li><a href="#{key}">{plain(section["title"])}</a></li>'
        for key, section in sections.items()
    )
    label = plain(texts("guide.contents"))
    contents = (
        f'<nav class="guide-contents" aria-label="{label}"><h2>{label}</h2><ul>{links}</ul></nav>'
    )
    commands = html.escape("\n\n".join(_CLI_EXAMPLES).format(language=page.lang))
    examples = f"<pre><code>{commands}</code></pre>"
    body = []
    for key, section in sections.items():
        paragraphs = "".join(f"<p>{inline(text, page)}</p>" for text in section["paragraphs"])
        example = examples if key == "command-line" else ""
        body.append(
            f'<section><h2 id="{key}">{plain(section["title"])}</h2>{paragraphs}{example}</section>'
        )
    return _article(page, texts, contents + "".join(body))


def changes(page: Page, texts: Texts) -> str:
    """Build translated release notes, most recent release first."""
    versions = []
    for version, release in texts.raw("changes.versions").items():
        date = plain(release["date"])
        sections = []
        for key, entries in release["groups"].items():
            items = "".join(f"<li>{inline(entry, page)}</li>" for entry in entries)
            sections.append(f"<h3>{plain(texts(f'changes.groups.{key}'))}</h3><ul>{items}</ul>")
        summary = f"<p>{inline(release['summary'], page)}</p>" if release["summary"] else ""
        versions.append(
            f'<section><h2 id="v{version}">{plain(version)} <time datetime="{date}">'
            f"{date}</time></h2>{summary}{''.join(sections)}</section>"
        )
    link = f'<a href="{RELEASES_URL}" rel="noopener">{plain(texts("changes.releases"))}</a>'
    return _article(page, texts, f"<p>{link}</p>" + "".join(versions))


def runs_in_app(model: CatalogModel) -> str:
    """Say whether the app can run a model, in a way that does not depend on the computer."""
    if not model.in_docling:
        return "newer"
    if model.api_only or not model.repos:
        return "api"
    if "transformers" in model.repos and not model.remote_code.get("transformers", False):
        return "yes"
    if all(model.remote_code.get(engine, False) for engine in model.repos):
        return "code"
    return "mac"


def _size(model: CatalogModel) -> str:
    """Return the smallest download size of a model in a readable form."""
    if not model.size_mb:
        return "–"
    megabytes = min(model.size_mb.values())
    return f"{megabytes / 1000:.1f} GB" if megabytes >= 1000 else f"{megabytes} MB"


def _model_row(model: CatalogModel, texts: Texts) -> str:
    """Return one row of the catalogue table."""
    name = html.escape(model.name)
    if model.model_card:
        name = f'<a href="{html.escape(model.model_card)}" rel="noopener">{name}</a>'
    params = f'<span class="small">{html.escape(model.params)}</span>' if model.params else ""
    note, note_language = note_for(model, texts.language)
    note_lang_attr = ' lang="en"' if note_language != texts.language else ""
    return (
        f'<tr><th scope="row">{name}<br>{params}</th>'
        f'<td class="nowrap">{_size(model)}</td><td>{html.escape(model.license)}</td>'
        f"<td>{texts(f'catalog.fit.{model.fit}')}</td>"
        f"<td>{texts(f'catalog.runs.{runs_in_app(model)}')}</td>"
        f"<td{note_lang_attr}>{html.escape(note)}</td></tr>"
    )


def catalog(page: Page, texts: Texts) -> str:
    """Build the model catalogue page from site/models.json."""
    data = json.loads((SITE_DIR / "models.json").read_text(encoding="utf-8"))
    models = sorted(parse_catalog(data), key=lambda m: (runs_in_app(m) != "yes", m.name.lower()))
    head = "".join(f'<th scope="col">{cell}</th>' for cell in texts.raw("catalog.head"))
    rows = "".join(_model_row(model, texts) for model in models)
    generated = texts("catalog.generated").replace("{date}", data["generated"])
    generated = generated.replace("{version}", data["docling_version"])
    content = (
        _page_head(
            page,
            texts,
            texts("catalog.breadcrumb"),
            texts("catalog.title"),
            texts("catalog.intro"),
        )
        + '<section class="band"><div class="wrap">'
        + f'<div class="note" role="note"><p><strong>{texts("catalog.warning_title")}</strong> '
        + f"{inline(texts('catalog.warning'), page)}</p></div>"
        + f'<div class="table-scroll"><table class="dt dt-wide"><thead><tr>{head}</tr></thead>'
        + f"<tbody>{rows}</tbody></table></div>"
        + f'<p class="small">{html.escape(generated)}</p></div></section>'
    )
    return _sub_page(
        page,
        texts,
        title=texts("catalog.meta_title"),
        description=texts("catalog.meta_description"),
        body=content,
        label=texts("catalog.breadcrumb"),
    )


def not_found(texts: Texts) -> str:
    """Build 404.html. It is served at any address, so it is small and its links are absolute."""
    root = base_path()
    title = f"{texts('notfound.title')} | {APP_NAME}"
    picker = language_picker(Page("notfound", "en", ""), texts, root=root)
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{html.escape(title)}</title>\n"
        '<meta name="robots" content="noindex">\n'
        f'<meta http-equiv="Content-Security-Policy" content="{CSP}">\n'
        f'<link rel="stylesheet" href="{root}css/base.css">\n'
        f'<link rel="stylesheet" href="{root}css/sections.css">\n'
        f'<link rel="icon" href="{root}favicon.svg" type="image/svg+xml">\n</head>\n<body>\n'
        f'{sprite(picker)}<header class="shell"><div class="shell-in">'
        f'<a class="brand" href="{root}"><img src="{root}favicon.svg" width="24" height="24" '
        f'alt=""><span>{APP_NAME}</span></a><div class="shell-end">{picker}</div></div></header>\n'
        '<main id="main"><section class="band band-white page-head"><div class="wrap">'
        f"<h1>{texts('notfound.title')}</h1>"
        f'<p class="intro">{texts("notfound.text")}</p>'
        f'<p class="actions"><a class="btn btn-primary" href="{root}">'
        f"{texts('notfound.home')}</a></p></div></section></main>\n"
        f'<script src="{root}js/site.js" defer></script>\n</body>\n</html>\n'
    )
