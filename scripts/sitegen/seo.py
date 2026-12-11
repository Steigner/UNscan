"""Structured data (JSON-LD) for search engines."""

from __future__ import annotations

import json
from typing import Any

from .config import (
    APP_NAME,
    LANGUAGES,
    LATEST_URL,
    LINK_MIT,
    SITE_URL,
    Page,
    app_version,
    find_page,
)
from .markup import strip_marks
from .texts import Texts


def _script(data: dict[str, Any]) -> str:
    """Wrap a JSON-LD object in its script element."""
    text = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{text}\n</script>'


def website(page: Page, texts: Texts) -> dict[str, Any]:
    """Describe the whole site."""
    return {
        "@type": "WebSite",
        "@id": SITE_URL + "#website",
        "url": SITE_URL,
        "name": APP_NAME,
        "description": texts("meta.tagline"),
        "inLanguage": page.lang,
    }


def software(page: Page, texts: Texts, image: str) -> dict[str, Any]:
    """Describe the app so that search engines can show it as software."""
    return {
        "@type": "SoftwareApplication",
        "@id": SITE_URL + "#app",
        "name": APP_NAME,
        "description": texts("meta.description"),
        "applicationCategory": "BusinessApplication",
        "operatingSystem": "Windows 10, Windows 11, macOS, Linux",
        "softwareVersion": app_version(),
        "inLanguage": list(LANGUAGES),
        "isAccessibleForFree": True,
        "license": LINK_MIT,
        "downloadUrl": LATEST_URL,
        "screenshot": image,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        "featureList": [strip_marks(item["title"]) for item in texts.raw("features.items")],
    }


def faq(texts: Texts) -> dict[str, Any]:
    """List the questions of the page so that they can be shown as rich results."""
    return {
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": item["q"],
                "acceptedAnswer": {"@type": "Answer", "text": strip_marks(item["a"])},
            }
            for item in texts.raw("faq.items")
        ],
    }


def breadcrumb(page: Page, label: str) -> dict[str, Any]:
    """Describe the path from the home page to a sub page."""
    home = find_page("home", page.lang)
    assert home is not None
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": APP_NAME, "item": home.url},
            {"@type": "ListItem", "position": 2, "name": label, "item": page.url},
        ],
    }


def graph(*items: dict[str, Any]) -> str:
    """Return one script element with all the given objects."""
    return _script({"@context": "https://schema.org", "@graph": list(items)})
