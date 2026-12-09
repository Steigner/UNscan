"""Test loading and saving the application's preferences."""

import json
from pathlib import Path

import pytest

from unscan.fast_options import FastOptions
from unscan.settings import (
    ICONS,
    Settings,
    clean_label,
    is_model_id,
    load_settings,
    save_settings,
    system_language,
)


def test_defaults_when_file_missing(app_home: Path) -> None:
    """Load defaults without creating the default config directory."""
    assert load_settings() == Settings("hare", "en")
    assert load_settings().online_catalog is False
    assert not app_home.exists()


def test_roundtrip(app_home: Path) -> None:
    """Save both preferences to the default path and load them back."""
    settings = Settings("turtle", "it", "xlsx", True, online_catalog=True, theme="dark")
    settings.fast_tables = "fast"
    path = app_home / "config" / "settings.json"

    save_settings(settings)

    assert json.loads(path.read_text(encoding="utf-8")) == {
        "model": "turtle",
        "language": "it",
        "output_format": "xlsx",
        "auto_update": True,
        "online_catalog": True,
        "theme": "dark",
        "model_labels": {},
        "fast_reader": "rapidocr_small",
        "fast_tables": "fast",
        "fast_formulas": False,
    }
    assert load_settings() == settings

    custom_path = app_home / "Vlastní nastavení" / "preferences.json"
    save_settings(Settings("hare", "fr"), custom_path)
    assert load_settings(custom_path) == Settings("hare", "fr")
    assert load_settings() == settings

    save_settings(Settings(), custom_path)
    assert load_settings(custom_path) == Settings("hare", "en")


@pytest.mark.parametrize("contents", [b'{"model":', b"[]", b"null", b"\xff"])
def test_broken_json_falls_back_to_defaults(tmp_path: Path, contents: bytes) -> None:
    """Use defaults when the settings file cannot provide a JSON object."""
    path = tmp_path / "settings.json"
    path.write_bytes(contents)

    assert load_settings(path) == Settings("hare", "en")


@pytest.mark.parametrize(
    "contents",
    ['{"language": "cs", "x": ' + "9" * 5000 + "}", "[" * 100_000 + "]" * 100_000],
)
def test_undecodable_json_falls_back_to_defaults(tmp_path: Path, contents: str) -> None:
    """Use defaults when the JSON decoder itself gives up (huge numbers, deep nesting)."""
    path = tmp_path / "settings.json"
    path.write_text(contents, encoding="utf-8")

    assert load_settings(path) == Settings("hare", "en")


def test_invalid_values_fall_back_per_field(tmp_path: Path) -> None:
    """Keep valid preferences even when the other field is invalid."""
    path = tmp_path / "settings.json"
    path.write_text('{"model": "Not A Model!", "language": "cs"}', encoding="utf-8")
    assert load_settings(path) == Settings("hare", "cs")

    path.write_text('{"model": "turtle", "language": []}', encoding="utf-8")
    assert load_settings(path) == Settings("turtle", "en")

    path.write_text('{"output_format": "pdf", "auto_update": "yes", "theme": 3}', encoding="utf-8")
    assert load_settings(path) == Settings()

    path.write_text('{"output_format": "preview"}', encoding="utf-8")
    assert load_settings(path).output_format == "preview"

    path.write_text('{"online_catalog": "yes"}', encoding="utf-8")
    assert load_settings(path).online_catalog is False


def test_unknown_keys_are_ignored(tmp_path: Path) -> None:
    """Load supported fields and default missing fields in existing files."""
    path = tmp_path / "settings.json"
    path.write_text('{"language": "de", "colour": "red"}', encoding="utf-8")

    assert load_settings(path) == Settings("hare", "de")


@pytest.mark.parametrize(
    ("locale", "language"),
    [
        ("cs_CZ.UTF-8", "cs"),
        ("es-MX", "es"),
        ("ja_JP.UTF-8", "ja"),
        ("pl-PL", "pl"),
        ("pt_BR.UTF-8", "pt-BR"),
        ("pt-PT", "pt-BR"),
        ("zh_Hans_SG", "zh-CN"),
        ("zh_CN.UTF-8", "zh-CN"),
        ("zh-Hant-TW", "en"),
        ("nl-NL", "en"),
    ],
)
def test_system_language_reads_the_environment(
    monkeypatch: pytest.MonkeyPatch, locale: str, language: str
) -> None:
    """Map the locale name to a supported language and fall back to English."""
    monkeypatch.delenv("LC_ALL", raising=False)
    monkeypatch.delenv("LC_MESSAGES", raising=False)
    monkeypatch.setenv("LANG", locale)
    assert system_language() == language


def test_there_are_24_distinct_pictures() -> None:
    """Offer a 6 by 4 grid of plain emoji."""
    assert len(ICONS) == 24 and len(set(ICONS)) == 24
    assert all(len(icon) == 1 for icon in ICONS)  # no variation selectors


@pytest.mark.parametrize(
    ("value", "valid"),
    [
        ("hare", True),
        ("granite_docling", True),
        ("surya_ocr2_5", True),
        ("Hare", False),
        ("1x", False),
        ("../x", False),
        ("", False),
        ("a" * 41, False),
        (None, False),
        (5, False),
    ],
)
def test_model_ids(value: object, valid: bool) -> None:
    """Accept only short lowercase ids, which are safe as file names."""
    assert is_model_id(value) is valid


def test_labels_are_cleaned() -> None:
    """Trim and cut the name, drop control characters, accept only the offered pictures."""
    assert clean_label("  Moje  ", ICONS[3]) == {"name": "Moje", "icon": ICONS[3]}
    assert clean_label("x" * 99, "")["name"] == "x" * 30
    assert clean_label("a\x00b\nc", "") == {"name": "abc", "icon": ""}
    assert clean_label("", "not-offered") is None
    assert clean_label("   ", "") is None
    assert clean_label("", ICONS[0]) == {"name": "", "icon": ICONS[0]}


def test_labels_survive_saving_and_bad_ones_are_dropped(app_home: Path) -> None:
    """Keep valid labels per model and ignore the rest of a damaged file."""
    labels = {
        "hare": {"name": "Rychlík", "icon": ICONS[0]},
        "granite_docling": {"name": "Kachna", "icon": ""},
    }
    save_settings(Settings(model="granite_docling", model_labels=labels))
    assert load_settings() == Settings(model="granite_docling", model_labels=labels)

    path = app_home / "config" / "settings.json"
    path.write_text(
        '{"model_labels": {"hare": {"name": "ok"}, "Bad Id": {"name": "x"}, "turtle": 5, '
        '"x": {"name": "", "icon": "nope"}}}',
        encoding="utf-8",
    )
    assert load_settings().model_labels == {"hare": {"name": "ok", "icon": ""}}
    path.write_text('{"model_labels": []}', encoding="utf-8")
    assert load_settings().model_labels == {}


def test_options_of_the_fast_model_that_are_not_valid_get_their_defaults(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text(
        json.dumps({"fast_reader": "easyocr", "fast_tables": "magic", "fast_formulas": "yes"}),
        encoding="utf-8",
    )
    loaded = load_settings(path)
    assert loaded.fast_options() == FastOptions(reader="easyocr")
