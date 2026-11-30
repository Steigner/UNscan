"""Test catalogue comparison and monthly Markdown reports without the network."""

import pytest

from scripts import catalog_diff


def test_identical_catalogues_ignore_the_generated_date() -> None:
    old = {"generated": "2026-11-27", "models": [{"id": "granite"}]}
    assert not catalog_diff.compare(old, old)
    assert not catalog_diff.compare(old, {**old, "generated": "2026-12-01"})


def test_added_and_removed_models_follow_catalogue_order() -> None:
    kept = {"id": "granite"}
    removed = [{"id": "smol"}, {"id": "dolphin"}]
    added = [{"id": "paddle"}, {"id": "gemma"}]
    old = {"models": [*removed, kept, {"name": "missing id"}, {"id": 1}]}
    new = {"models": [{"name": "also missing id"}, *added, {"id": 2}, kept]}
    differences = catalog_diff.compare(old, new)

    assert differences
    assert differences.added == added
    assert differences.removed == removed
    assert not differences.changed


def test_changed_models_use_dotted_fields_and_compare_lists_whole() -> None:
    old_first = {
        "id": "first",
        "params": "258M",
        "params_m": 258,
        "engines": {"api": False},
        "repos": {"mlx": "old/repo"},
        "remote_code": {"transformers": False},
        "languages": ["en"],
    }
    old_second = {"id": "second", "license": "unknown"}
    new_first = {
        **old_first,
        "params_m": 260,
        "engines": {"api": "Ollama"},
        "repos": {"mlx": "new/repo"},
        "remote_code": {"transformers": True},
        "languages": ["en", "cs"],
    }
    new_second = {**old_second, "license": "apache-2.0"}
    differences = catalog_diff.compare(
        {"models": [old_first, old_second]}, {"models": [new_second, new_first]}
    )

    assert [model for model, _ in differences.changed] == [new_second, new_first]
    assert differences.changed[0][1] == [catalog_diff.Change("license", "unknown", "apache-2.0")]
    assert {change.field: (change.old, change.new) for change in differences.changed[1][1]} == {
        "engines.api": (False, "Ollama"),
        "repos.mlx": ("old/repo", "new/repo"),
        "remote_code.transformers": (False, True),
        "languages": (["en"], ["en", "cs"]),
    }


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        ({"mlx": 525}, {"mlx": 570}, []),
        ({"mlx": 500}, {"mlx": 550}, []),
        ({"mlx": 525}, {"mlx": 600}, [("size_mb.mlx", 525, 600)]),
        ({}, {"mlx": 525}, [("size_mb.mlx", catalog_diff.MISSING, 525)]),
        ({"mlx": 525}, {}, [("size_mb.mlx", 525, catalog_diff.MISSING)]),
        ({"mlx": 0}, {"mlx": 10}, [("size_mb.mlx", 0, 10)]),
    ],
)
def test_download_sizes_use_tolerance(
    before: dict[str, int], after: dict[str, int], expected: list[tuple[str, object, object]]
) -> None:
    old = {"models": [{"id": "granite", "size_mb": before}]}
    model = {"id": "granite", "size_mb": after}
    differences = catalog_diff.compare(old, {"models": [model]})

    assert differences.changed == (
        [(model, [catalog_diff.Change(*change) for change in expected])] if expected else []
    )


@pytest.mark.parametrize(
    ("before", "after"),
    [({"repos": {}}, {}), ({}, {"repos": {}}), ({"repos": {}}, {"repos": "acme/x"})],
)
def test_an_empty_mapping_differs_from_a_missing_field(before: dict, after: dict) -> None:
    old = {"models": [{"id": "granite", **before}]}
    new = {"models": [{"id": "granite", **after}]}
    differences = catalog_diff.compare(old, new)

    old_value = before.get("repos", catalog_diff.MISSING)
    new_value = after.get("repos", catalog_diff.MISSING)
    assert differences.changed[0][1] == [catalog_diff.Change("repos", old_value, new_value)]


def test_document_changes_compare_whole_values_and_unknown_fields() -> None:
    old = {"models": [], "docling_version": "2.9", "stages": [{"id": "layout"}]}
    new = {
        "models": [],
        "docling_version": "2.10",
        "stages": [{"id": "ocr"}],
        "new_field": {"value": 1},
    }
    differences = catalog_diff.compare(old, new)

    assert differences
    assert {change.field: (change.old, change.new) for change in differences.document} == {
        "docling_version": ("2.9", "2.10"),
        "stages": ([{"id": "layout"}], [{"id": "ocr"}]),
        "new_field": (catalog_diff.MISSING, {"value": 1}),
    }


def test_report_includes_differences_facts_and_triage() -> None:
    committed = {
        "generated": "2026-11-27",
        "docling_version": "2.9",
        "source": "https://example.org/catalogue",
        "models": [
            {"id": "removed", "name": "Removed"},
            {"id": "granite", "name": "Granite", "size_mb": {"mlx": 525}, "license": "old"},
        ],
    }
    rebuilt = {
        **committed,
        "docling_version": "2.10",
        "models": [
            {"id": "newer", "name": "Newer", "kind": "vlm_page", "in_docling": False},
            {"id": "known", "name": "Known", "kind": "vlm_page", "in_docling": True},
            {"id": "ocr", "name": "OCR", "kind": "ocr_engine"},
            {"id": "granite", "name": "Granite", "size_mb": {"mlx": 610}, "note": "č | a"},
        ],
    }
    report = catalog_diff.report(
        catalog_diff.compare(committed, rebuilt),
        committed=committed,
        rebuilt=rebuilt,
        latest_docling="2.11",
        warnings=["Example warning"],
    )

    assert report.startswith(
        "The monthly check rebuilt the model catalogue from "
        "[Docling's model catalogue](https://example.org/catalogue) "
        "and found differences from `site/models.json`."
    )
    assert "- Committed catalogue: built on 2026-11-27 with Docling 2.9." in report
    assert "- Docling in this repository: 2.10. Newest on PyPI: 2.11." in report
    assert 'look for "not known to the Docling in this repository" below.' in report
    assert "## Added models\n\n- `newer` Newer" in report
    assert (
        " — **not known to the Docling in this repository**: "
        "the app lists it as needing a newer version" in report
    )
    assert "- `known` Known — known to the Docling in this repository" in report
    assert "- `ocr` OCR (ocr_engine)" in report
    assert "## Removed models\n\n- `removed` Removed" in report
    assert "## Changed models\n\n### `granite` Granite\n\n| Field | Before | Now |" in report
    assert '| `license` | "old" | — |' in report
    assert r'| `note` | — | "č \| a" |' in report
    assert "| `size_mb.mlx` | 525 | 610 (+16 %) |" in report
    assert "## Other changes\n\n| Field | Before | Now |" in report
    assert '| `docling_version` | "2.9" | "2.10" |' in report
    assert "## Warnings from the build\n\n- Example warning" in report
    assert "## What to do\n\n| What changed | What we do | New app release? |" in report
    assert "| No |\n" in report and "| Yes |\n" in report and "| Depends |\n" in report
    assert "The full procedure is in `docs/catalog-maintenance.md`." in report


@pytest.mark.parametrize(
    ("latest", "is_newer"), [("2.9", False), ("2.10", False), ("v2.11rc1", True), (None, False)]
)
def test_report_compares_leading_version_numbers(latest: str | None, is_newer: bool) -> None:
    document = {
        "models": [],
        "generated": "2026-11-27",
        "source": "https://example.org/catalogue",
        "docling_version": "2.10",
    }
    report = catalog_diff.report(
        catalog_diff.compare(document, document),
        committed=document,
        rebuilt=document,
        latest_docling=latest,
        warnings=[],
    )

    assert ("A newer Docling is available." in report) is is_newer
    assert ("unknown (PyPI did not answer)" in report) is (latest is None)
    assert [line for line in report.splitlines() if line.startswith("## ")] == ["## What to do"]


def test_failure_report_names_error_and_message() -> None:
    report = catalog_diff.failure_report(ValueError("the full-page table is missing"))

    assert report.startswith("The monthly check could not rebuild the model catalogue.")
    assert "```\nValueError: the full-page table is missing\n```" in report
    assert "Actions, Model catalogue check, Run workflow" in report
