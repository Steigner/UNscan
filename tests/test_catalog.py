"""Test reading the model catalogue and deciding what can run on this computer."""

import json
import platform
import sys
from pathlib import Path

import pytest

from unscan import catalog
from unscan.catalog import (
    BUNDLED_CATALOG,
    CatalogModel,
    availability,
    listing,
    load_catalog,
    parse_catalog,
    size_for,
)

SITE_COPY = Path(__file__).resolve().parents[1] / "site" / "models.json"


def _entry(**changes: object) -> dict:
    entry = {
        "id": "tiny_ocr",
        "kind": "vlm_page",
        "name": "Tiny OCR",
        "params": "258M",
        "output": "DocTags",
        "engines": {"transformers": True, "mlx": False, "api": False, "vllm": False},
        "in_docling": True,
        "repos": {"transformers": "acme/tiny-ocr"},
        "remote_code": {"transformers": False, "mlx": False},
        "size_mb": {"transformers": 500},
        "license": "apache-2.0",
        "fit": "light",
        "model_card": "https://huggingface.co/acme/tiny-ocr",
        "note": "A tiny model.",
    }
    entry.update(changes)
    return entry


def _model(**changes: object) -> CatalogModel:
    parsed = parse_catalog({"schema": 1, "models": [_entry(**changes)]})
    assert parsed, changes
    return parsed[0]


def test_the_bundled_catalogue_is_valid_and_matches_the_site_copy() -> None:
    """Ship exactly what the website serves, and only models the app can understand."""
    assert BUNDLED_CATALOG.read_bytes() == SITE_COPY.read_bytes()
    document = json.loads(BUNDLED_CATALOG.read_text(encoding="utf-8"))
    models = parse_catalog(document)
    assert len(models) >= 20
    assert len({model.id for model in models}) == len(models)
    kinds = {item["kind"] for item in document["models"]}
    assert kinds == {"vlm_page", "ocr_engine", "component"}  # the website shows all of them
    assert all(model.note and model.name for model in models)


def test_entries_the_app_cannot_use_are_skipped() -> None:
    """A newer or damaged catalogue never breaks the list."""
    document = {
        "schema": 1,
        "models": [
            _entry(),
            _entry(id="ocr_easyocr", kind="ocr_engine"),
            _entry(id="hare"),  # a built-in id
            _entry(id="Bad Id!"),
            _entry(id="nameless", name=""),
            "not a dict",
            None,
        ],
    }
    assert [model.id for model in parse_catalog(document)] == ["tiny_ocr"]


def test_odd_values_are_cleaned_instead_of_trusted() -> None:
    """Unknown fit becomes the cautious one; text is cut; foreign links are dropped."""
    model = _model(
        fit="blazing",
        license="x" * 500,
        model_card="https://evil.example/x",
        size_mb={"transformers": -5, "mlx": "big", "other": 3},
        repos={"transformers": "acme/x", "mlx": 7},
    )
    assert model.fit == "heavy"
    assert len(model.license) == 40
    assert model.model_card == ""
    assert model.size_mb == {}
    assert model.repos == {"transformers": "acme/x"}


@pytest.mark.parametrize("document", [[], {"schema": 2, "models": []}, {"schema": 1}, "x", None])
def test_a_foreign_document_is_not_a_catalogue(document: object) -> None:
    """Refuse anything that is not a version 1 catalogue."""
    with pytest.raises(ValueError):
        parse_catalog(document)


def test_clean_notes_keeps_only_supported_nonempty_text() -> None:
    """Normalize whitespace, limit length and ignore malformed translations."""
    assert catalog.clean_notes(["Czech"]) == {}
    assert catalog.clean_notes(
        {"cs": "  Malý\n\tmodel. ", "pt-BR": "x" * 410, "xx": "Unknown", "de": 42, "fr": " \t"}
    ) == {"cs": "Malý model.", "pt-BR": "x" * 400}


def test_a_parsed_model_carries_its_notes() -> None:
    """Keep the English note and the supported translations from a schema 1 entry."""
    model = _model(notes={"cs": " Malý model. ", "xx": "Unknown"})
    assert model.note == "A tiny model."
    assert model.notes == {"cs": "Malý model."}


def test_note_for_uses_the_requested_language_or_english() -> None:
    """Return the language of the text that was selected."""
    model = _model(notes={"cs": "Malý model."})
    assert catalog.note_for(model, "cs") == ("Malý model.", "cs")
    assert catalog.note_for(model, "de") == ("A tiny model.", "en")


def test_listing_labels_the_language_of_each_note() -> None:
    """The catalogue can contain translated and English notes side by side."""
    models = [_model(notes={"cs": "Malý model."}), _model(id="plain_model")]
    rows = {row["id"]: row for row in listing(models, set(), language="cs")}
    assert (rows["tiny_ocr"]["note"], rows["tiny_ocr"]["note_lang"]) == ("Malý model.", "cs")
    assert (rows["plain_model"]["note"], rows["plain_model"]["note_lang"]) == (
        "A tiny model.",
        "en",
    )


def test_offline_catalogue_uses_the_bundled_copy_without_fetching() -> None:
    """Keep the catalogue offline unless the user opts in."""

    def unexpected_fetch(url: str) -> bytes:
        pytest.fail(f"Unexpected fetch: {url}")

    bundled = parse_catalog(json.loads(BUNDLED_CATALOG.read_text(encoding="utf-8")))
    assert load_catalog(False, unexpected_fetch) == (bundled, "offline")


def test_the_website_list_is_preferred_and_the_bundled_one_is_the_fallback() -> None:
    """Fall back to the shipped copy for every kind of failure."""
    body = json.dumps({"schema": 1, "models": [_entry(id="from_site")]}).encode()
    assert load_catalog(True, lambda url: body) == (parse_catalog(json.loads(body)), "site")
    assert catalog.CATALOG_URL.startswith("https://")

    def offline(url: str) -> bytes:
        raise OSError("no network")

    nested = b"[" * 10_000 + b"]" * 10_000
    bundled = parse_catalog(json.loads(BUNDLED_CATALOG.read_text(encoding="utf-8")))
    for fetch in (offline, lambda url: b"<html>", lambda url: b'{"schema": 9}', lambda url: nested):
        assert load_catalog(True, fetch) == (bundled, "bundled")


def test_a_huge_answer_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """Read at most a couple of megabytes from the website."""

    class Response:
        def __enter__(self) -> "Response":
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def read(self, size: int) -> bytes:
            return b"x" * size

    monkeypatch.setattr(catalog, "urlopen", lambda *args, **kwargs: Response())
    with pytest.raises(ValueError):
        catalog._fetch("https://example.org/models.json")


@pytest.fixture
def windows(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "platform", "win32")


def test_a_plain_model_runs_with_transformers(windows: None) -> None:
    """Pick the only engine there is."""
    assert availability(_model()) == ("transformers", None)


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"in_docling": False}, "newer_app"),
        (
            {"repos": {}, "engines": {"transformers": False, "mlx": False, "api": "Ollama"}},
            "server",
        ),
        ({"remote_code": {"transformers": True}}, "own_code"),
        ({"repos": {"mlx": "acme/mlx"}}, "apple_only"),
    ],
)
def test_models_that_cannot_run_here_say_why(windows: None, changes: dict, reason: str) -> None:
    """Report the reason as a key the page translates."""
    assert availability(_model(**changes)) == (None, reason)


def test_apple_silicon_prefers_mlx_when_it_is_installed(monkeypatch: pytest.MonkeyPatch) -> None:
    """MLX first on an M-series Mac, but only with the mlx-vlm package."""
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(platform, "machine", lambda: "arm64")
    both = _model(repos={"transformers": "acme/t", "mlx": "acme/m"})
    monkeypatch.setattr(catalog, "find_spec", lambda name: object())
    assert availability(both) == ("mlx", None)
    monkeypatch.setattr(catalog, "find_spec", lambda name: None)
    assert availability(both) == ("transformers", None)


def test_size_depends_on_the_engine() -> None:
    """Use the engine's size, else the smallest known one."""
    model = _model(size_mb={"transformers": 900, "mlx": 700})
    assert size_for(model, "transformers") == 900
    assert size_for(model, None) == 700
    assert size_for(_model(size_mb={}), "mlx") == 0


def test_the_listing_puts_usable_light_models_first(windows: None) -> None:
    """Order by what can run, then by weight, then by name."""
    models = parse_catalog(
        {
            "schema": 1,
            "models": [
                _entry(id="b_heavy", name="B", fit="heavy"),
                _entry(id="a_server", name="A", repos={}, fit="light"),
                _entry(id="c_light", name="C", fit="light"),
                _entry(id="d_slow", name="D", fit="slow"),
            ],
        }
    )
    rows = listing(models, {"d_slow"})
    assert [row["id"] for row in rows] == ["c_light", "d_slow", "b_heavy", "a_server"]
    assert rows[1]["installed"] is True and rows[0]["installed"] is False
    assert rows[3]["available"] is False and rows[3]["reason"] == "server"
