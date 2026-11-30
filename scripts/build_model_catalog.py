"""Build the model catalogue (models.json) from the official Docling model catalogue page.

The page decides which models are officially supported. For every full-page model the script adds
what the page does not say, taken from the installed Docling (repositories, pinned revisions,
engines, whether the model runs its own code) and from the Hugging Face API (download size,
licence, languages). Our own one-line descriptions and their translations live in
``scripts/model_notes.json``.

The result is written twice, with identical content: ``site/models.json`` (published on the
project website, the source of truth) and ``src/unscan/assets/models.json`` (the copy the
app falls back to when the website cannot be reached). Needs the network. Example:

    uv run python scripts/build_model_catalog.py

To compare with the committed catalogue without rewriting either copy:

    uv run python scripts/build_model_catalog.py --check [--report report.md]

Exit codes for the check: 0 (up to date), 1 (differences) and 2 (could not build).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import catalog_diff  # noqa: E402

PAGE_URL = "https://docling-project.github.io/docling/usage/model_catalog/"
HF_API = "https://huggingface.co/api/models/"
PYPI_URL = "https://pypi.org/pypi/docling/json"
LOOKUP_FAILED = catalog_diff.LOOKUP_FAILED
NOTES = ROOT / "scripts" / "model_notes.json"
SITE_COPY = ROOT / "site" / "models.json"
APP_COPY = ROOT / "src" / "unscan" / "assets" / "models.json"
_USER_AGENT = "unscan-catalog-builder"
_TIMEOUT = 30
_WEIGHT_SUFFIXES = (".safetensors", ".bin", ".pth", ".pt")
_SKIP_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".md", ".gitattributes", ".mp4")
_SMALL_FILE = 20_000_000

# Page section titles of the stages that make up the overview table.
STAGES = {
    "Layout": "layout",
    "OCR": "ocr",
    "Table Structure": "table_structure",
    "Picture Classifier": "picture_classifier",
    "VLM Convert": "vlm_convert",
    "Picture Description": "picture_description",
    "Code & Formula": "code_formula",
}


class _Tables(HTMLParser):
    """Collect every table of the article as rows of cell text, with the nearest heading."""

    def __init__(self) -> None:
        super().__init__()
        self.tables: list[dict] = []
        self._heading = ""
        self._in_heading = False
        self._article = False
        self._cell: list[str] | None = None
        self._row: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag == "article":
            self._article = True
        if not self._article:
            return
        if tag in ("h2", "h3", "h4"):
            self._in_heading, self._heading = True, ""
        elif tag == "table":
            self.tables.append({"heading": self._heading, "rows": []})
        elif tag == "tr":
            self._row = []
        elif tag in ("td", "th"):
            self._cell = []
        elif self._cell is not None and tag in ("li", "br", "p"):
            self._cell.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag == "article":
            self._article = False
        if tag in ("h2", "h3", "h4"):
            self._in_heading = False
        elif tag in ("td", "th") and self._cell is not None and self._row is not None:
            lines = "".join(self._cell).split("\n")
            self._row.append("\n".join(line.strip() for line in lines if line.strip()))
            self._cell = None
        elif tag == "tr" and self._row is not None and self.tables:
            if self._row:
                self.tables[-1]["rows"].append(self._row)
            self._row = None

    def handle_data(self, data: str) -> None:
        if self._in_heading:
            self._heading += data
        if self._cell is not None:
            self._cell.append(re.sub(r"\s+", " ", data))


def _get(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": _USER_AGENT})
    with urlopen(request, timeout=_TIMEOUT) as response:  # noqa: S310 - fixed https URLs
        return response.read()


def parse_tables(html: str) -> list[dict]:
    """Return the article's tables as ``{"heading": ..., "rows": [[cell, ...], ...]}``."""
    parser = _Tables()
    parser.feed(html)
    return parser.tables


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def _parameters_m(text: str) -> float | None:
    """Turn ``258M``, ``3B``, ``3.34B (MoE)`` or ``-`` into millions of parameters."""
    match = re.match(r"\s*([\d.]+)\s*([MB])", text)
    if not match:
        return None
    return float(match.group(1)) * (1000 if match.group(2) == "B" else 1)


def _engine_cell(text: str) -> bool | str:
    text = text.strip()
    if text.startswith("✅"):
        return True
    if text.startswith("❌") or not text:
        return False
    return text.replace("\n", ", ")


def parse_components(tables: list[dict]) -> tuple[list[dict], list[dict]]:
    """Read the overview table.

    Returns:
        The building-block models (every stage except OCR and full-page) and the stage list.
    """
    overview = next(t for t in tables if t["rows"] and "Stage" in t["rows"][0][0])
    components: list[dict] = []
    stage = None
    purposes: dict[str, str] = {}
    for row in overview["rows"][1:]:
        if len(row) == 3:
            title = row[0].split("\n")[0]
            stage = STAGES.get(title, _slug(title))
            for line in row[2].split("\n"):
                name = line.replace("⭐", "").strip()
                if not name or "no longer supported" in name or name == "Work in progress":
                    continue
                if stage in ("vlm_convert", "ocr"):
                    continue
                components.append(
                    {
                        "id": f"{stage}_{_slug(name)}",
                        "kind": "component",
                        "stage": stage,
                        "name": name,
                        "default": "⭐" in line,
                    }
                )
        elif row[0].startswith("Purpose:") and stage:
            purposes.setdefault(stage, row[0].removeprefix("Purpose:").strip())
    stage_list = [
        {"id": stage_id, "label": label, "purpose": purposes.get(stage_id, "")}
        for label, stage_id in STAGES.items()
    ]
    return components, stage_list


def parse_ocr_engines(tables: list[dict]) -> list[dict]:
    """Read the OCR engine table."""
    table = next(t for t in tables if t["rows"] and t["rows"][0][0] == "OCR Engine")
    engines = []
    for name, backend, languages, note in (row[:4] for row in table["rows"][1:]):
        engines.append(
            {
                "id": f"ocr_{_slug(name)}",
                "kind": "ocr_engine",
                "stage": "ocr",
                "name": name,
                "backend": backend,
                "languages_text": languages,
                "note": note,
            }
        )
    return engines


def parse_full_page(tables: list[dict]) -> list[dict]:
    """Read the full-page (VLM convert) preset table."""
    table = next(t for t in tables if t["rows"] and t["rows"][0][0] == "Preset ID")
    if "Output Format" not in table["rows"][0]:
        raise ValueError("The full-page table has no Output Format column")
    # The first "Preset ID" table is the full-page one; later ones are other stages.
    models = []
    for row in table["rows"][1:]:
        preset, name, params, transformers, mlx, api, vllm, output = row[:8]
        models.append(
            {
                "id": preset,
                "kind": "vlm_page",
                "stage": "vlm_convert",
                "name": name,
                "params": params if params != "-" else "",
                "params_m": _parameters_m(params),
                "engines": {
                    "transformers": _engine_cell(transformers) is True,
                    "mlx": _engine_cell(mlx) is True,
                    "api": _engine_cell(api),
                    "vllm": _engine_cell(vllm) is True,
                },
                "output": output.replace("\n", " "),
            }
        )
    return models


def _docling_facts(preset: str) -> dict:
    """Ask the installed Docling what it knows about a full-page preset."""
    from docling.datamodel.pipeline_options import VlmConvertOptions
    from docling.datamodel.vlm_engine_options import VlmEngineType

    try:
        spec = VlmConvertOptions.from_preset(preset).model_spec
    except Exception:  # noqa: BLE001 - an unknown preset means the page is newer than Docling
        return {"in_docling": False}
    facts: dict = {
        "in_docling": True,
        "remote_code": bool(spec.trust_remote_code),
        "repos": {},
        "revisions": {},
        "model_card_repo": spec.default_repo_id,
    }
    for engine in (VlmEngineType.TRANSFORMERS, VlmEngineType.MLX):
        if spec.is_engine_supported(engine):
            facts["repos"][engine.value] = spec.get_repo_id(engine)
            facts["revisions"][engine.value] = spec.get_revision(engine) or "main"
    return facts


def _repo_facts(repo: str) -> dict:
    """Size, licence and parameter count of a Hugging Face repository.

    The model cards' language lists are not used: they are often missing or wrong.
    """
    data = json.loads(_get(f"{HF_API}{quote(repo, safe='/')}?blobs=true"))
    files = {sibling["rfilename"]: sibling.get("size") or 0 for sibling in data.get("siblings", [])}
    files = {
        name: size
        for name, size in files.items()
        if not name.startswith(("assets/", "images/", "onnx/"))
        and not name.endswith(_SKIP_SUFFIXES)
    }
    weights = {n: s for n, s in files.items() if n.endswith(".safetensors")} or {
        n: s for n, s in files.items() if n.endswith(_WEIGHT_SUFFIXES)
    }
    small = {n: s for n, s in files.items() if n not in weights and s < _SMALL_FILE}
    total = sum(weights.values()) + sum(small.values())
    card = data.get("cardData") or {}
    tagged = [
        tag.removeprefix("license:") for tag in data.get("tags", []) if tag.startswith("license:")
    ]
    parameters = (data.get("safetensors") or {}).get("total")
    return {
        "size_mb": round(total / 1_000_000),
        "license": str(
            card.get("license") or card.get("license_name") or (tagged[0] if tagged else "unknown")
        ),
        "parameters_m": round(parameters / 1_000_000) if parameters else None,
        "gated": bool(data.get("gated")),
    }


def rate(params_m: float | None, size_mb: int | None) -> str:
    """Judge a model for a typical office laptop: ``light``, ``slow`` or ``heavy``.

    Args:
        params_m: Parameters in millions, or None when unknown.
        size_mb: Download size in MB, or None when unknown.

    Returns:
        ``light`` runs fine on a CPU, ``slow`` works but takes minutes per page and needs about
        16 GB of memory, ``heavy`` needs a strong graphics card or a lot of memory.
    """
    if params_m is None or size_mb is None:
        return "heavy"
    if params_m <= 1500 and size_mb <= 3500:
        return "light"
    if params_m <= 4500 and size_mb <= 10_000:
        return "slow"
    return "heavy"


def _hugging_face_facts(
    model: dict, card_repo: str | None, warnings: list[str]
) -> tuple[dict[str, int], dict]:
    """Look up the download size of every engine's repository and the model's licence."""
    sizes: dict[str, int] = {}
    info: dict | None = None
    for engine, repo in model["repos"].items():
        try:
            repo_info = _repo_facts(repo)
        except OSError as error:
            warnings.append(f"{model['id']}: {LOOKUP_FAILED} for {repo} ({error})")
            continue
        sizes[engine] = repo_info["size_mb"]
        if info is None or engine == "transformers":
            info = repo_info
    if info is None and card_repo:
        try:
            info = _repo_facts(card_repo)
        except OSError as error:
            warnings.append(f"{model['id']}: {LOOKUP_FAILED} for {card_repo} ({error})")
    return sizes, info or {}


def enrich(model: dict, notes: dict, warnings: list[str]) -> dict:
    """Add Docling and Hugging Face facts and our own note to one full-page model."""
    facts = _docling_facts(model["id"])
    model["in_docling"] = facts["in_docling"]
    # The page decides which in-process engines a model officially has; Docling's own table is
    # more permissive for some models.
    usable = [engine for engine in ("transformers", "mlx") if model["engines"][engine]]
    model["repos"] = {e: r for e, r in facts.get("repos", {}).items() if e in usable}
    model["revisions"] = {e: r for e, r in facts.get("revisions", {}).items() if e in usable}
    # Only the Transformers engine can run a repository's own code; MLX ports are native.
    model["remote_code"] = {"transformers": facts.get("remote_code", False), "mlx": False}
    note_data = notes.get(model["id"], {})
    model["remote_code"].update(note_data.get("remote_code", {}))
    card_repo = facts.get("model_card_repo")
    if card_repo and ("/" not in card_repo or ":" in card_repo):
        card_repo = None  # an Ollama tag, not a Hugging Face repository
    for engine in usable:
        if engine not in model["repos"]:
            warnings.append(f"{model['id']}: the page lists {engine} but Docling has no repository")
    sizes, info = _hugging_face_facts(model, card_repo, warnings)
    model["size_mb"] = sizes
    model["license"] = info.get("license", "unknown")
    model["gated"] = info.get("gated", False)
    if model["params_m"] is None:
        model["params_m"] = info.get("parameters_m")
        if model["params_m"]:
            value = model["params_m"]
            model["params"] = f"{value / 1000:g}B" if value >= 1000 else f"{value:g}M"
    reference = sizes.get("transformers") or sizes.get("mlx")
    model["fit"] = rate(model["params_m"], reference)
    if card_repo:
        model["model_card"] = f"https://huggingface.co/{card_repo}"
    note = notes.get(model["id"])
    if note is None:
        warnings.append(f"{model['id']}: no entry in scripts/model_notes.json, using a plain note")
        note = {"note": f"{model['name']}: {model['output']} output."}
    model["note"] = note["note"]
    model["notes"] = localized_notes(model["id"], notes.get(model["id"]), warnings)
    if "fit" in note:
        model["fit"] = note["fit"]
    return model


def localized_notes(model_id: str, entry: dict | None, warnings: list[str]) -> dict[str, str]:
    """Return the translations of a model's note in the app's language order.

    English stays in the existing ``note`` field. Missing or unknown languages produce
    warnings so releases can proceed while translations are incomplete.

    Args:
        model_id: The model's preset ID.
        entry: The model's entry in the notes file, or None if absent.
        warnings: The list to append translation warnings to.

    Returns:
        Non-empty translations with whitespace collapsed.
    """
    from unscan.settings import LANGUAGE_CODES

    if entry is None:
        return {}
    translations = entry.get("notes")
    if not isinstance(translations, dict):
        translations = {}
    known = [code for code in LANGUAGE_CODES if code != "en"]
    unknown = translations.keys() - known
    if unknown:
        warnings.append(f"{model_id}: notes in unknown languages: {', '.join(sorted(unknown))}")
    result: dict[str, str] = {}
    for code in known:
        text = translations.get(code)
        if isinstance(text, str) and text.strip():
            result[code] = " ".join(text.split())
    missing = [code for code in known if code not in result]
    if missing:
        warnings.append(f"{model_id}: notes missing for {', '.join(missing)}")
    return result


def build(html: str, notes: dict) -> tuple[dict, list[str]]:
    """Build the catalogue document from the page text.

    Args:
        html: The saved Docling model catalogue page.
        notes: Our own notes by preset id.

    Returns:
        The catalogue and a list of warnings for the maintainer.
    """
    from importlib.metadata import version

    tables = parse_tables(html)
    components, stages = parse_components(tables)
    warnings: list[str] = []
    models = [enrich(model, notes, warnings) for model in parse_full_page(tables)]
    catalogue = {
        "schema": 1,
        "generated": date.today().isoformat(),
        "source": PAGE_URL,
        "docling_version": version("docling"),
        "stages": stages,
        "models": [*models, *parse_ocr_engines(tables), *components],
    }
    return catalogue, warnings


def latest_docling_version() -> str | None:
    """Return the latest Docling version on PyPI if available."""
    try:
        version = json.loads(_get(PYPI_URL))["info"]["version"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return version if isinstance(version, str) else None


def main(argv: list[str] | None = None) -> int:
    """Build the catalogue, then check it (any failure is exit code 2) or write both copies."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--page", type=Path, help="use a saved copy of the page instead of fetching"
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="build the catalogue in memory and compare it with site/models.json; write nothing",
    )
    parser.add_argument(
        "--report",
        type=Path,
        metavar="PATH",
        help="with --check: also write the Markdown report to PATH",
    )
    args = parser.parse_args(argv)
    if args.report is not None and not args.check:
        parser.error("--report requires --check")
    try:
        html = (
            args.page.read_text(encoding="utf-8") if args.page else _get(PAGE_URL).decode("utf-8")
        )
        notes = json.loads(NOTES.read_text(encoding="utf-8"))
        catalogue, warnings = build(html, notes)
        if args.check:
            return catalog_diff.check(
                catalogue,
                warnings,
                args.report,
                committed_path=SITE_COPY,
                latest=latest_docling_version,
            )
    except Exception as error:
        if not args.check:
            raise
        traceback.print_exc()
        catalog_diff.write_report(catalog_diff.failure_report(error), args.report)
        return 2
    text = json.dumps(catalogue, ensure_ascii=False, indent=2) + "\n"
    for path in (SITE_COPY, APP_COPY):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        print("wrote", path)
    for warning in warnings:
        print("warning:", warning, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
