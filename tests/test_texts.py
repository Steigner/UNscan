"""Test translation coverage, placeholders, fallbacks and that the web page only uses known keys."""

import re
from pathlib import Path
from string import Formatter

import pytest

from unscan.settings import OUTPUT_CHOICES
from unscan.texts import LANGUAGES, TEXTS, t, texts_for

WEB_JS = Path(__file__).resolve().parents[1] / "src" / "unscan" / "web" / "js"


def test_all_languages_have_all_keys() -> None:
    """Require a matching set of UI keys for every supported language."""
    assert set(LANGUAGES) == {
        "en",
        "cs",
        "de",
        "es",
        "fr",
        "it",
        "ja",
        "pl",
        "pt-BR",
        "zh-CN",
    }
    assert TEXTS.keys() == LANGUAGES.keys()
    for language, translations in TEXTS.items():
        assert translations.keys() == TEXTS["en"].keys(), language


def test_placeholders_match_english() -> None:
    """Require the same named format fields as English for each UI key."""
    formatter = Formatter()
    for key, english in TEXTS["en"].items():
        expected = sorted(name for _, name, _, _ in formatter.parse(english) if name is not None)
        for language, translations in TEXTS.items():
            names = sorted(
                name for _, name, _, _ in formatter.parse(translations[key]) if name is not None
            )
            assert names == expected, (language, key)


def test_no_empty_texts() -> None:
    """Require visible text for every translation."""
    for language, translations in TEXTS.items():
        for key, value in translations.items():
            assert value.strip(), (language, key)


def test_t_formats_values_and_falls_back() -> None:
    """Interpolate named arguments, return the key when missing, use English for unknown."""
    assert t("busy.page", "en", current=2, total=5) == "Page 2 of 5"
    assert t("busy.page", "cs", current=2, total=5) == "Strana 2 z 5"
    assert t("nope", "cs") == "nope"
    assert t("busy.cancel", "xx") == "Cancel"


def test_texts_for_returns_a_full_copy() -> None:
    """Hand the page every key and never let it change the catalogue."""
    texts = texts_for("cs")
    assert texts.keys() == TEXTS["en"].keys()
    assert texts["busy.cancel"] == "Zrušit"
    assert texts_for("xx")["busy.cancel"] == "Cancel"
    texts["busy.cancel"] = "changed"
    assert TEXTS["cs"]["busy.cancel"] == "Zrušit"


def _keys_used_by_the_page() -> set[str]:
    """Collect the message keys the web page and its Python bridge ask for."""
    scripts = "\n".join(path.read_text(encoding="utf-8") for path in WEB_JS.glob("*.js"))
    keys = set(re.findall(r"\bt\('([\w.]*\w)'", scripts))
    python = "\n".join(
        (WEB_JS.parents[1] / name).read_text(encoding="utf-8")
        for name in ("ui_api.py", "workflow.py")
    )
    keys |= set(re.findall(r'"((?:error|result|busy|models)\.\w+)"', python))
    for speed in ("hare", "turtle"):
        keys |= {f"model.{speed}.name", f"model.{speed}.desc"}
    for fmt in OUTPUT_CHOICES:
        keys |= {f"format.{fmt}", f"format.help.{fmt}", f"format.convert.{fmt}"}
    return keys


def test_every_key_used_by_the_page_exists() -> None:
    """Catch typos: the page must only ask for messages that are translated."""
    missing = _keys_used_by_the_page() - TEXTS["en"].keys()
    assert not missing, sorted(missing)


def test_every_message_is_used() -> None:
    """Keep the catalogue free of unused messages."""
    source = "\n".join(path.read_text(encoding="utf-8") for path in WEB_JS.glob("*.js"))
    source += "\n".join(path.read_text(encoding="utf-8") for path in WEB_JS.parents[1].glob("*.py"))
    unused = [key for key in TEXTS["en"] if key not in source and not _is_dynamic_key(key)]
    assert not unused, unused


def _is_dynamic_key(key: str) -> bool:
    return key.startswith(("model.hare.", "model.turtle.", "format.help.", "format.convert.")) or (
        key.startswith("format.") and key.count(".") == 1
    )


@pytest.mark.parametrize("language", [code for code in LANGUAGES if code != "en"])
def test_translations_differ_from_english(language: str) -> None:
    """A translation that equals English everywhere was probably forgotten."""
    same = [k for k, v in TEXTS[language].items() if v == TEXTS["en"][k]]
    assert len(same) < len(TEXTS["en"]) // 4, same


def test_the_page_offers_the_formats_python_can_write() -> None:
    """The list in store.js and settings.OUTPUT_CHOICES must not drift apart."""
    store = (WEB_JS / "store.js").read_text(encoding="utf-8")
    match = re.search(r"const formats = \[([^\]]*)\]", store)
    assert match is not None
    assert tuple(re.findall(r"'(\w+)'", match[1])) == OUTPUT_CHOICES
