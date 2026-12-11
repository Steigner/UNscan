"""Check the generated website: it is up to date and its pages are sound for search engines."""

from __future__ import annotations

import json
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree

import pytest

from scripts.sitegen import config
from scripts.sitegen.build import render_all, render_page, stale_files
from scripts.sitegen.config import PAGES, SITE_DIR, Page, relative_url
from scripts.sitegen.subpages import _model_row, runs_in_app
from scripts.sitegen.texts import ENGLISH_ONLY, TRANSLATIONS, Texts, key_paths
from unscan import APP_NAME
from unscan.catalog import parse_catalog
from unscan.settings import LANGUAGES


class PageFacts(HTMLParser):
    """Collect the facts about a page that search engines care about."""

    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self.h1 = 0
        self.ids: set[str] = set()
        self.links: list[str] = []
        self.assets: list[str] = []
        self.meta: dict[str, str] = {}
        self.canonical = ""
        self.alternates: dict[str, str] = {}
        self.language_links: dict[str, dict[str, str]] = {}
        self.language = ""
        self.images: list[dict[str, str | None]] = []
        self.json_ld: list[str] = []
        self.inline_styles = 0
        self.inline_scripts = 0
        self._in_title = False
        self._in_ld = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Record what one start tag tells us."""
        attr = {name: value or "" for name, value in attrs}
        self._record_ids(tag, attr)
        if tag == "title":
            self._in_title = True
        elif tag == "h1":
            self.h1 += 1
        elif tag == "meta":
            self.meta[attr.get("name") or attr.get("property") or attr.get("http-equiv", "")] = (
                attr.get("content", "")
            )
        elif tag == "link":
            self._record_link(attr)
        elif tag == "a" and "href" in attr:
            self._record_anchor(attr)
        elif tag == "img":
            self.images.append(attr)
            self.assets.append(attr.get("src", ""))
        elif tag == "script":
            self._record_script(attr)
        elif tag == "source":
            self.assets.append(attr.get("srcset", ""))

    def _record_ids(self, tag: str, attr: dict[str, str]) -> None:
        if tag == "html":
            self.language = attr.get("lang", "")
        if "id" in attr:
            self.ids.add(attr["id"])
        if "style" in attr:
            self.inline_styles += 1

    def _record_anchor(self, attr: dict[str, str]) -> None:
        self.links.append(attr["href"])
        if "hreflang" in attr:
            self.language_links[attr["hreflang"]] = attr

    def _record_link(self, attr: dict[str, str]) -> None:
        relation = attr.get("rel", "")
        if relation == "canonical":
            self.canonical = attr["href"]
        elif relation == "alternate" and "hreflang" in attr:
            self.alternates[attr["hreflang"]] = attr["href"]
        elif relation in ("stylesheet", "preload", "icon", "apple-touch-icon"):
            self.assets.append(attr["href"])

    def _record_script(self, attr: dict[str, str]) -> None:
        if attr.get("type") == "application/ld+json":
            self._in_ld = True
        elif "src" in attr:
            self.assets.append(attr["src"])
        else:
            self.inline_scripts += 1

    def handle_endtag(self, tag: str) -> None:
        """Leave the title and JSON-LD blocks."""
        if tag == "title":
            self._in_title = False
        elif tag == "script":
            self._in_ld = False

    def handle_data(self, data: str) -> None:
        """Collect the title text and the JSON-LD text."""
        if self._in_title:
            self.title += data
        elif self._in_ld:
            self.json_ld.append(data)


def facts(page_file: Path) -> PageFacts:
    """Parse a generated page."""
    parser = PageFacts()
    parser.feed(page_file.read_text(encoding="utf-8"))
    return parser


def test_generated_files_are_up_to_date() -> None:
    """Fail when texts or templates changed and scripts/build_site.py was not run."""
    assert stale_files() == [], "run: uv run python scripts/build_site.py"


def test_all_languages_have_the_same_texts() -> None:
    """Every translated page has the same keys across all locales."""
    english = key_paths(TRANSLATIONS["en"])
    shared = {path for path in english if path.split(".")[0] not in ENGLISH_ONLY}
    for lang, data in TRANSLATIONS.items():
        assert key_paths(data) == (english if lang == "en" else shared), lang


def test_the_app_name_matches_the_app() -> None:
    """The site names the app exactly as the app does."""
    assert config.APP_NAME == APP_NAME


def test_every_language_has_one_model_catalogue_page() -> None:
    """Every language has a catalogue, with a localized address in Czech."""
    assert sorted(page.lang for page in PAGES if page.key == "models") == sorted(LANGUAGES)
    assert config.find_page("models", "cs") == Page("models", "cs", "cs/modely")


@pytest.mark.parametrize(("key", "czech_slug"), [("guide", "navod"), ("changes", "novinky")])
def test_every_language_links_to_the_new_pages(key: str, czech_slug: str) -> None:
    """Every home page links to the new pages in its own language at the expected addresses."""
    assert sorted(page.lang for page in PAGES if page.key == key) == sorted(LANGUAGES)
    for lang in LANGUAGES:
        directory = "" if lang == "en" else f"{lang.lower()}/"
        slug = czech_slug if lang == "cs" else key
        page = config.find_page(key, lang)
        assert page == Page(key, lang, directory + slug)
        assert page.file.is_file()
        home = config.find_page("home", lang)
        assert relative_url(home, page) in facts(home.file).links


@pytest.mark.parametrize("lang", LANGUAGES)
def test_guide_contents_links_to_each_section(lang: str) -> None:
    """The guide's table of contents links to every section heading."""
    page = config.find_page("guide", lang)
    found = facts(page.file)
    for section in Texts(lang).raw("guide.sections"):
        assert section in found.ids
        assert f"#{section}" in found.links


def test_czech_catalogue_shows_the_translated_model_note() -> None:
    """The Czech Granite-Docling row uses the note from the catalogue data."""
    data = json.loads((SITE_DIR / "models.json").read_text(encoding="utf-8"))
    model = next(item for item in data["models"] if item["id"] == "granite_docling")
    rendered = render_page(Page("models", "cs", "cs/modely"))
    row = next(row for row in rendered.split("</tr>") if escape(model["name"]) in row)
    assert f"<td>{escape(model['notes']['cs'])}</td>" in row


def test_model_row_marks_an_english_fallback_note() -> None:
    """A note without a Czech translation is escaped and marked as English."""
    entry = {"kind": "vlm_page", "id": "test_model", "name": "Test", "note": "A <small> reader."}
    (model,) = parse_catalog({"schema": 1, "models": [entry]})
    assert '<td lang="en">A &lt;small&gt; reader.</td>' in _model_row(model, Texts("cs"))


@pytest.mark.parametrize(
    ("in_docling", "api_only", "has_repo", "expected"),
    [
        (False, True, False, "newer"),
        (True, True, True, "api"),
        (True, False, False, "api"),
        (True, False, True, "yes"),
    ],
)
def test_runs_in_app(in_docling: bool, api_only: bool, has_repo: bool, expected: str) -> None:
    """A newer app is required before checking whether a model needs a server."""
    entry = {
        "kind": "vlm_page",
        "id": "test_model",
        "name": "Test",
        "in_docling": in_docling,
        "engines": {"transformers": not api_only},
        "repos": {"transformers": "owner/test"} if has_repo else {},
    }
    (model,) = parse_catalog({"schema": 1, "models": [entry]})
    assert runs_in_app(model) == expected


@pytest.mark.parametrize("page", PAGES, ids=lambda page: f"{page.key}-{page.lang}")
def test_a_page_has_the_basics_search_engines_need(page: Page) -> None:
    """One h1, a title and description of sensible length, a canonical address and a picture."""
    found = facts(page.file)
    assert found.h1 == 1
    assert found.language == page.lang
    assert 20 <= len(found.title) <= 65, found.title
    assert 70 <= len(found.meta["description"]) <= 160
    assert found.canonical == page.url
    social_image = found.meta["og:image"]
    assert social_image.startswith(config.SITE_URL)
    assert (SITE_DIR / social_image.removeprefix(config.SITE_URL)).is_file()
    assert found.meta["twitter:card"] == "summary_large_image"
    assert 0 < len(found.json_ld)


@pytest.mark.parametrize("page", PAGES, ids=lambda page: f"{page.key}-{page.lang}")
def test_every_link_and_file_of_a_page_exists(page: Page) -> None:
    """Relative links point to generated pages, anchors exist and assets are on disk."""
    found = facts(page.file)
    for reference in found.assets:
        if not reference:
            continue
        assert (page.file.parent / reference.split(" ")[0]).resolve().is_file(), reference
    for link in found.links:
        parsed = urlparse(link)
        if parsed.scheme or link.startswith("mailto:"):
            continue
        target = (page.file.parent / parsed.path).resolve() if parsed.path else page.file
        if target.is_dir():
            target = target / "index.html"
        assert target.is_file(), link
        if parsed.fragment:
            assert parsed.fragment in facts(target).ids, link


@pytest.mark.parametrize("page", PAGES, ids=lambda page: f"{page.key}-{page.lang}")
def test_a_page_follows_the_content_security_policy(page: Page) -> None:
    """No inline styles or scripts, and every image has a text and a size."""
    found = facts(page.file)
    assert found.inline_styles == 0 and found.inline_scripts == 0
    for image in found.images:
        assert image.get("alt") is not None
        assert image.get("width") and image.get("height")


def test_language_versions_point_to_each_other() -> None:
    """Pages with translations list all of them, including themselves and x-default."""
    for page in PAGES:
        versions = [p for p in PAGES if p.key == page.key]
        alternates = facts(page.file).alternates
        if len(versions) == 1:
            assert alternates == {}
            continue
        assert alternates == {
            **{version.lang: version.url for version in versions},
            "x-default": config.find_page(page.key, "en").url,
        }


@pytest.mark.parametrize("page", PAGES, ids=lambda page: f"{page.key}-{page.lang}")
def test_language_picker_matches_the_app(page: Page) -> None:
    """Every language is reachable from the same page, or from its localized home."""
    links = facts(page.file).language_links
    assert list(links) == list(LANGUAGES)
    for lang, link in links.items():
        target = config.find_page(page.key, lang) or config.find_page("home", lang)
        assert link["lang"] == lang and link["href"] == relative_url(page, target)
        assert ("aria-current" in link) == (lang == page.lang)


def test_home_structured_data_is_valid_json_with_the_questions() -> None:
    """The home page describes the software and all its FAQ entries in JSON-LD."""
    for lang in config.LANGUAGES:
        home = config.find_page("home", lang)
        data = json.loads("".join(facts(home.file).json_ld))
        kinds = {item["@type"] for item in data["@graph"]}
        assert {"WebSite", "SoftwareApplication", "FAQPage"} <= kinds
        faq = next(item for item in data["@graph"] if item["@type"] == "FAQPage")
        assert len(faq["mainEntity"]) == len(TRANSLATIONS[lang]["faq"]["items"])
        software = next(i for i in data["@graph"] if i["@type"] == "SoftwareApplication")
        assert software["softwareVersion"] == config.app_version()
        assert software["inLanguage"] == list(LANGUAGES)
        assert software["offers"]["price"] == "0"


def test_the_not_found_page_is_not_indexed_and_the_sitemap_lists_every_page() -> None:
    """404.html asks not to be indexed. sitemap.xml has the address of every page."""
    rendered = render_all()
    assert "noindex" in rendered[SITE_DIR / "404.html"]
    sitemap = ElementTree.fromstring(rendered[SITE_DIR / "sitemap.xml"])
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "x": "http://www.w3.org/1999/xhtml"}
    entries = {entry.findtext("s:loc", namespaces=ns): entry for entry in sitemap}
    assert set(entries) == {page.url for page in PAGES}
    for page in PAGES:
        alternates = {
            link.get("hreflang"): link.get("href")
            for link in entries[page.url].findall("x:link", ns)
        }
        assert alternates == facts(page.file).alternates


def test_the_site_makes_no_claims_we_cannot_back() -> None:
    """No invented ratings or reviews in structured data."""
    for page in PAGES:
        text = page.file.read_text(encoding="utf-8")
        assert "aggregateRating" not in text and '"Review"' not in text
