"""Compare two model catalogues and write Markdown for the monthly check.

Used by ``build_model_catalog.py --check``, which rebuilds the catalogue and hands it to
``check``. Requires no network or Docling: the caller passes the PyPI lookup in.
"""

import json
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

SIZE_TOLERANCE = 0.10
MISSING = object()
# The build script puts this in a warning when Hugging Face did not answer; sizes and licences
# are then unknown, so the comparison would report changes that did not happen.
LOOKUP_FAILED = "Hugging Face lookup failed"

_TRIAGE = (
    "## What to do\n\n"
    "| What changed | What we do | New app release? |\n"
    "|---|---|---|\n"
    "| Information only: notes, sizes, licences, or a new model that the Docling in this "
    "repository already knows | Update `scripts/model_notes.json` (with translations), run "
    "`uv run python scripts/build_model_catalog.py` and `uv run python scripts/build_site.py`, "
    "and commit both. After GitHub Pages publishes them, apps with the model list switched on "
    "see the changes the next time it is opened. | No |\n"
    "| A new model needs a newer Docling (`in_docling: false`) | Nothing at once: the app lists "
    "it as needing a newer version. Later: upgrade Docling, run the tests and one real "
    "conversion, then release. | Yes |\n"
    "| A model was removed or renamed, or its repository changed | First check what happens "
    "to a copy that users already downloaded (its `<id>.ready` marker), then update the "
    "catalogue. | Depends |\n\n"
    "The full procedure is in `docs/catalog-maintenance.md`."
)


@dataclass(frozen=True)
class Change:
    """A field and its values before and after the rebuild."""

    field: str
    old: object
    new: object


@dataclass(frozen=True)
class Differences:
    """The additions, removals and changes between two catalogues."""

    added: list[dict]
    removed: list[dict]
    changed: list[tuple[dict, list[Change]]]
    document: list[Change]

    def __bool__(self) -> bool:
        """Return whether any catalogue changes were found."""
        return bool(self.added or self.removed or self.changed or self.document)


def _by_id(document: dict) -> dict[str, dict]:
    return {
        entry["id"]: entry
        for entry in document.get("models", [])
        if isinstance(entry, dict) and isinstance(entry.get("id"), str)
    }


def _flatten(entry: dict, prefix: str = "") -> dict[str, object]:
    fields: dict[str, object] = {}
    for key, value in entry.items():
        field = prefix + key
        if isinstance(value, dict) and value:
            fields.update(_flatten(value, field + "."))
        else:
            # An empty mapping stays a value, so "repos": {} differs from no "repos" at all.
            fields[field] = value
    return fields


def _changes(old: dict, new: dict, *, ignore: tuple[str, ...]) -> list[Change]:
    changes = []
    for field in sorted((old.keys() | new.keys()) - set(ignore)):
        before, after = old.get(field, MISSING), new.get(field, MISSING)
        if before != after:
            changes.append(Change(field, before, after))
    # A mapping that was or became empty is already shown by the keys it gained or lost.
    return [
        change
        for change in changes
        if {} not in (change.old, change.new)
        or not any(other.field.startswith(change.field + ".") for other in changes)
    ]


def _within_size_tolerance(change: Change) -> bool:
    return (
        change.field.startswith("size_mb.")
        and isinstance(change.old, (int, float))
        and isinstance(change.new, (int, float))
        and abs(change.new - change.old) <= SIZE_TOLERANCE * change.old
    )


def compare(old: dict, new: dict) -> Differences:
    """Compare committed and rebuilt catalogues, keeping model order.

    Args:
        old: The committed catalogue document.
        new: The rebuilt catalogue document.

    Returns:
        Model differences and changes to the catalogue's top-level fields.
    """
    old_models, new_models = _by_id(old), _by_id(new)
    added = [entry for key, entry in new_models.items() if key not in old_models]
    removed = [entry for key, entry in old_models.items() if key not in new_models]
    changed = []
    for key, entry in new_models.items():
        if key not in old_models:
            continue
        changes = _changes(_flatten(old_models[key]), _flatten(entry), ignore=("params_m",))
        significant = [change for change in changes if not _within_size_tolerance(change)]
        if significant:
            changed.append((entry, significant))
    return Differences(added, removed, changed, _changes(old, new, ignore=("models", "generated")))


def _version_numbers(text: str) -> tuple[int, ...]:
    match = re.match(r"v?(\d+(?:\.\d+)*)", text.strip())
    return tuple(int(part) for part in match.group(1).split(".")) if match else ()


def _facts(committed: dict, rebuilt: dict, latest_docling: str | None) -> str:
    local_version = rebuilt["docling_version"]
    newest = latest_docling or "unknown (PyPI did not answer)"
    lines = [
        f"- Committed catalogue: built on {committed['generated']} "
        f"with Docling {committed['docling_version']}.",
        f"- Docling in this repository: {local_version}. Newest on PyPI: {newest}.",
    ]
    if latest_docling and _version_numbers(latest_docling) > _version_numbers(local_version):
        lines.append(
            "- A newer Docling is available. New models may need it: look for "
            '"not known to the Docling in this repository" below.'
        )
    return "\n".join(lines)


def _model_label(entry: dict) -> str:
    return f"`{entry['id']}` {entry['name']}"


def _added_model(entry: dict) -> str:
    label = _model_label(entry)
    if entry["kind"] != "vlm_page":
        return f"{label} ({entry['kind']})"
    if entry["in_docling"]:
        return f"{label} — known to the Docling in this repository"
    return (
        f"{label} — **not known to the Docling in this repository**: "
        "the app lists it as needing a newer version"
    )


def _cell(value: object) -> str:
    text = "—" if value is MISSING else json.dumps(value, ensure_ascii=False)
    if len(text) > 120:
        text = text[:119] + "…"
    return text.replace("|", r"\|")


def _now_cell(change: Change) -> str:
    text = _cell(change.new)
    if (
        change.field.startswith("size_mb.")
        and isinstance(change.old, (int, float))
        and isinstance(change.new, (int, float))
    ):
        if change.old == 0:
            return f"{text} (percent change undefined from 0)"
        percent = (change.new - change.old) / change.old * 100
        return f"{text} ({percent:+.0f} %)"
    return text


def _table(changes: list[Change]) -> str:
    lines = ["| Field | Before | Now |", "|---|---|---|"]
    for change in changes:
        field = change.field.replace("|", r"\|")
        lines.append(f"| `{field}` | {_cell(change.old)} | {_now_cell(change)} |")
    return "\n".join(lines)


def report(
    differences: Differences,
    *,
    committed: dict,
    rebuilt: dict,
    latest_docling: str | None,
    warnings: list[str],
) -> str:
    """Write the monthly catalogue differences as Markdown.

    Args:
        differences: The results of comparing committed and rebuilt catalogues.
        committed: The committed catalogue document.
        rebuilt: The rebuilt catalogue document.
        latest_docling: The newest version on PyPI, if available.
        warnings: The warnings from rebuilding the catalogue.

    Returns:
        The Markdown issue body.
    """
    sections = [
        "The monthly check rebuilt the model catalogue from "
        f"[Docling's model catalogue]({rebuilt['source']}) "
        "and found differences from `site/models.json`.",
        _facts(committed, rebuilt, latest_docling),
    ]
    if differences.added:
        sections.append(
            "## Added models\n\n" + "\n".join(f"- {_added_model(e)}" for e in differences.added)
        )
    if differences.removed:
        sections.append(
            "## Removed models\n\n" + "\n".join(f"- {_model_label(e)}" for e in differences.removed)
        )
    if differences.changed:
        sections.append("## Changed models")
        sections.extend(
            f"### {_model_label(entry)}\n\n{_table(changes)}"
            for entry, changes in differences.changed
        )
    if differences.document:
        sections.append("## Other changes\n\n" + _table(differences.document))
    if warnings:
        sections.append("## Warnings from the build\n\n" + "\n".join(f"- {w}" for w in warnings))
    return "\n\n".join([*sections, _TRIAGE]) + "\n"


def failure_report(error: BaseException) -> str:
    """Describe a catalogue build failure and the steps to investigate it.

    Args:
        error: The exception that prevented a successful rebuild.

    Returns:
        The Markdown failure issue body.
    """
    return (
        "The monthly check could not rebuild the model catalogue.\n\n"
        f"```\n{type(error).__name__}: {error}\n```\n\n"
        "Most likely Docling's model catalogue page changed its layout, or a website did not "
        "answer. Read the log of the run (linked below). If the page changed, fix "
        "`scripts/build_model_catalog.py`; if a website did not answer, run the workflow again "
        "(Actions, Model catalogue check, Run workflow).\n"
    )


def write_report(markdown: str, path: Path | None) -> None:
    """Write a report as UTF-8 with Unix line ends, or do nothing when there is no path."""
    if path is not None:
        path.write_text(markdown, encoding="utf-8", newline="\n")


def write_failure_report(error: BaseException, path: Path | None) -> None:
    """Write the report of a failed check, if possible.

    A report that cannot be written is only printed as a problem, so the check still ends with
    exit code 2 (failed) and never with an uncaught error, whose code 1 means "differences".
    """
    try:
        write_report(failure_report(error), path)
    except OSError as write_error:
        print(f"Could not write the report: {write_error}", file=sys.stderr)


def check(
    rebuilt: dict,
    warnings: list[str],
    report_path: Path | None,
    *,
    committed_path: Path,
    latest: Callable[[], str | None],
) -> int:
    """Compare a rebuilt catalogue with the committed one and report the result.

    Args:
        rebuilt: The catalogue the build script just made in memory.
        warnings: The build script's warnings.
        report_path: Where to write the Markdown report, or None.
        committed_path: The committed ``site/models.json``.
        latest: Returns the newest Docling version on PyPI; asked only when something changed.

    Returns:
        0 when the catalogue is up to date, 1 when it changed, 2 when a Hugging Face lookup
        failed and the comparison cannot be trusted.
    """
    rebuilt = json.loads(json.dumps(rebuilt))
    failed_lookups = [warning for warning in warnings if LOOKUP_FAILED in warning]
    if failed_lookups:
        markdown = failure_report(RuntimeError("; ".join(failed_lookups)))
        write_report(markdown, report_path)
        print(markdown, end="")
        return 2
    committed = json.loads(committed_path.read_text(encoding="utf-8"))
    differences = compare(committed, rebuilt)
    if not differences:
        print("The model catalogue is up to date.")
        return 0
    markdown = report(
        differences,
        committed=committed,
        rebuilt=rebuilt,
        latest_docling=latest(),
        warnings=warnings,
    )
    print(markdown, end="")
    write_report(markdown, report_path)
    return 1
