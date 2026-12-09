# ruff: noqa: E501
"""Test reading the official Docling catalogue page, without the network."""

import json

import pytest

from scripts import build_model_catalog as build
from scripts import catalog_ocr
from unscan.settings import LANGUAGE_CODES

PAGE = """
<article>
<h2>Stages and Models Overview</h2>
<table>
<tr><th>Stage</th><th>Model Family</th><th>Models</th></tr>
<tr><td>Layout<br>Document structure detection</td><td>Object Detection</td>
  <td><ul><li>docling-layout-heron \u2b50</li><li>docling-layout-v2 (legacy, no longer supported)</li></ul></td></tr>
<tr><td>Purpose: Detects document elements</td></tr>
<tr><td>VLM Convert<br>Full page conversion</td><td>VLMs</td><td><ul><li>Granite-Docling-258M</li></ul></td></tr>
<tr><td>Purpose: Converts entire pages</td></tr>
</table>
<h3>OCR Engines</h3>
<table>
<tr><th>OCR Engine</th><th>Backend</th><th>Language Support</th><th>Notes</th></tr>
<tr><td>EasyOCR</td><td>PyTorch</td><td>80+ languages</td><td>GPU-accelerated</td></tr>
</table>
<h4>VLM Convert Stage</h4>
<table>
<tr><th>Preset ID</th><th>Model</th><th>Parameters</th><th>Transformers</th><th>MLX</th><th>API</th><th>vLLM</th><th>Output Format</th></tr>
<tr><td>granite_docling</td><td>Granite-Docling-258M</td><td>258M</td><td>\u2705</td><td>\u2705</td><td>Ollama</td><td>\u274c</td><td>DocTags</td></tr>
<tr><td>gemma_12b</td><td>Gemma-3-12B</td><td>12B</td><td>\u274c</td><td>\u2705</td><td>\u274c</td><td>\u274c</td><td>Markdown</td></tr>
<tr><td>dolphin</td><td>Dolphin</td><td>-</td><td>\u2705</td><td>\u274c</td><td>\u274c</td><td>\u274c</td><td>Markdown</td></tr>
</table>
</article>
"""


def test_the_full_page_models_are_read_with_their_engines() -> None:
    """Take preset, size and the engine flags from the page table."""
    models = build.parse_full_page(build.parse_tables(PAGE))
    assert [m["id"] for m in models] == ["granite_docling", "gemma_12b", "dolphin"]
    granite, gemma, dolphin = models
    assert granite["params_m"] == 258 and granite["output"] == "DocTags"
    assert granite["engines"] == {"transformers": True, "mlx": True, "api": "Ollama", "vllm": False}
    assert gemma["engines"]["transformers"] is False and gemma["params_m"] == 12000
    assert dolphin["params_m"] is None and dolphin["params"] == ""


def test_building_blocks_and_ocr_engines_are_read_for_the_website() -> None:
    """Keep every stage's models, skipping legacy ones, and mark the default."""
    tables = build.parse_tables(PAGE)
    components, stages = build.parse_components(tables)
    assert [(c["stage"], c["name"], c["default"]) for c in components] == [
        ("layout", "docling-layout-heron", True)
    ]
    assert {s["id"]: s["purpose"] for s in stages}["layout"] == "Detects document elements"
    engines = build.parse_ocr_engines(tables)
    assert engines[0]["id"] == "ocr_easyocr" and engines[0]["note"] == "GPU-accelerated"


@pytest.mark.parametrize(
    ("params_m", "size_mb", "fit"),
    [
        (258, 525, "light"),
        (1300, 2600, "light"),
        (3000, 7500, "slow"),
        (12000, 25000, "heavy"),
        (800, 9000, "slow"),
        (400, 20000, "heavy"),
        (None, 500, "heavy"),
        (500, None, "heavy"),
    ],
)
def test_the_laptop_rating(params_m: float | None, size_mb: int | None, fit: str) -> None:
    """Judge by parameters and download size together; unknown means cautious."""
    assert build.rate(params_m, size_mb) == fit


def test_localized_notes_use_app_order_and_warn_about_unknown_and_missing_languages() -> None:
    """Keep usable translations and group the warnings by reason."""
    entry = {
        "notes": {
            "ja": "  Last\t translation ",
            "xx": "Unknown",
            "cs": "First\n  translation",
            "en": "English",
            "de": " \t ",
            "es": 123,
            "fr": "",
        }
    }
    warnings: list[str] = []

    result = build.localized_notes("example", entry, warnings)

    assert list(result.items()) == [("cs", "First translation"), ("ja", "Last translation")]
    assert warnings == [
        "example: notes in unknown languages: en, xx",
        "example: notes missing for de, es, fr, it, pl, pt-BR, zh-CN",
    ]


@pytest.mark.parametrize("entry", [{}, {"notes": ["translation"]}])
def test_localized_notes_treat_absent_or_invalid_translation_maps_as_empty(entry: dict) -> None:
    """Report every translation as missing when the entry lacks a dictionary."""
    warnings: list[str] = []

    assert build.localized_notes("example", entry, warnings) == {}
    assert warnings == [
        "example: notes missing for cs, de, es, fr, it, pl, pt-BR, zh-CN, ja",
    ]


def test_localized_notes_skip_models_without_an_entry() -> None:
    """Leave warnings about an absent entry to the caller."""
    warnings: list[str] = []

    assert build.localized_notes("example", None, warnings) == {}
    assert warnings == []


def test_enrich_keeps_the_plain_note_and_empty_translations_without_an_entry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Use the fallback note and warn once when a model has no entry."""
    model = build.parse_full_page(build.parse_tables(PAGE))[0]
    model["engines"].update(transformers=False, mlx=False)
    monkeypatch.setattr(build, "_docling_facts", lambda _: {"in_docling": True})
    warnings: list[str] = []

    result = build.enrich(model, {}, warnings)

    assert result["note"] == "Granite-Docling-258M: DocTags output."
    assert result["notes"] == {}
    assert warnings == [
        "granite_docling: no entry in scripts/model_notes.json, using a plain note",
    ]


def test_enrich_copies_the_note_and_its_translations(monkeypatch: pytest.MonkeyPatch) -> None:
    """A model with an entry gets our English note and the cleaned translations."""
    model = build.parse_full_page(build.parse_tables(PAGE))[0]
    model["engines"].update(transformers=False, mlx=False)
    monkeypatch.setattr(build, "_docling_facts", lambda _: {"in_docling": True})
    notes = {
        "granite_docling": {"note": "Tiny.", "notes": {"cs": " Malý\n model. ", "de": "Klein."}}
    }
    warnings: list[str] = []

    result = build.enrich(model, notes, warnings)

    assert result["note"] == "Tiny."
    assert result["notes"] == {"cs": "Malý model.", "de": "Klein."}
    assert warnings == ["granite_docling: notes missing for es, fr, it, pl, pt-BR, zh-CN, ja"]


def test_committed_model_notes_use_known_languages_and_non_empty_text() -> None:
    """Check the shape and content of the committed translation maps.

    A missing translation is only a warning of the build script, so an entry may lack some
    languages or the whole map.
    """
    entries = json.loads(build.NOTES.read_text(encoding="utf-8"))
    known = set(LANGUAGE_CODES) - {"en"}

    for model_id, entry in entries.items():
        translations = entry.get("notes", {})
        assert isinstance(translations, dict), model_id
        assert translations.keys() <= known, model_id
        assert all(isinstance(text, str) and text.strip() for text in translations.values()), (
            model_id
        )


def test_the_ocr_engines_the_app_can_run_are_completed() -> None:
    """Keep what the page said, add what the app needs, and append the larger RapidOCR."""
    engines = build.parse_ocr_engines(build.parse_tables(PAGE))
    notes = {"ocr_easyocr": {"note": "Older."}, "ocr_rapidocr_medium": {"note": "Larger."}}
    warnings: list[str] = []
    described = catalog_ocr.describe_engines(
        engines, notes, lambda model_id, entry, found: {"cs": "x"}, warnings
    )
    by_id = {entry["id"]: entry for entry in described}
    assert list(by_id) == ["ocr_easyocr", "ocr_rapidocr_medium"]
    easy = by_id["ocr_easyocr"]
    assert (easy["ocr"], easy["size_mb"], easy["fit"]) == ("easyocr", {"easyocr": 153}, "quick")
    assert (easy["note"], easy["backend"], easy["notes"]) == ("Older.", "PyTorch", {"cs": "x"})
    assert by_id["ocr_rapidocr_medium"]["ocr"] == "rapidocr_medium"
    assert warnings == []


def test_a_missing_engine_row_or_note_is_a_warning() -> None:
    warnings: list[str] = []
    described = catalog_ocr.describe_engines([], {}, lambda *args: {}, warnings)
    assert [entry["id"] for entry in described] == ["ocr_rapidocr_medium"]
    assert any("no longer lists EasyOCR" in warning for warning in warnings)
    assert any("ocr_rapidocr_medium: no entry" in warning for warning in warnings)
