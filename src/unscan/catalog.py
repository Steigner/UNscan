"""Read the model catalogue: the list of extra models the user may download.

The catalogue is a JSON file kept on the project website (built by
``scripts/build_model_catalog.py`` from the official Docling model catalogue). The app reads
the website copy only when the user has turned on "Load the latest model list from the website"
in Settings (off by default) and opens "Add a model". Otherwise, or if the website copy fails,
the app uses the copy shipped inside the app.

The catalogue is data, never code: it can only name models that Docling in this app already
knows (by preset id), so a changed or hostile catalogue cannot make the app download or run
anything else. This module must not import any user-interface library or Docling.
"""

from __future__ import annotations

import json
import platform
import sys
from collections.abc import Callable
from dataclasses import dataclass
from importlib.util import find_spec
from pathlib import Path
from urllib.request import Request, urlopen

from .settings import LANGUAGE_CODES, SPEEDS, is_model_id

CATALOG_URL = "https://steigner.github.io/OCR-TextGrab/models.json"
BUNDLED_CATALOG = Path(__file__).with_name("assets") / "models.json"
_MAX_BYTES = 2_000_000
_TIMEOUT_SECONDS = 8
_FITS = ("light", "slow", "heavy")
ENGINES = ("mlx", "transformers")


@dataclass(frozen=True)
class CatalogModel:
    """One full-page model of the catalogue that this app can offer."""

    id: str
    name: str
    params: str
    output: str
    license: str
    note: str
    notes: dict[str, str]
    fit: str
    size_mb: dict[str, int]
    repos: dict[str, str]
    remote_code: dict[str, bool]
    in_docling: bool
    api_only: bool
    model_card: str


def _text(value: object, limit: int = 300) -> str:
    return " ".join(str(value).split())[:limit] if isinstance(value, str) else ""


def clean_notes(value: object) -> dict[str, str]:
    """Keep bounded, nonempty model notes for supported interface languages.

    Args:
        value: The decoded translations from a catalogue entry or installed snapshot.

    Returns:
        Cleaned translations by language, or an empty dictionary for invalid input.
    """
    if not isinstance(value, dict):
        return {}
    notes = {}
    for language, note in value.items():
        if language in LANGUAGE_CODES and (text := _text(note, 400)):
            notes[language] = text
    return notes


def _engine_map(value: object, kind: type, keep: Callable[[object], bool]) -> dict:
    if not isinstance(value, dict):
        return {}
    return {k: v for k, v in value.items() if k in ENGINES and isinstance(v, kind) and keep(v)}


def _parse_model(item: object) -> CatalogModel | None:
    """Read one catalogue entry, or None when it is not an installable full-page model."""
    if not isinstance(item, dict) or item.get("kind") != "vlm_page":
        return None
    model_id, name = item.get("id"), _text(item.get("name"), 80)
    if not is_model_id(model_id) or model_id in SPEEDS or not name:
        return None
    engines = item.get("engines")
    card = item.get("model_card")
    return CatalogModel(
        id=str(model_id),
        name=name,
        params=_text(item.get("params"), 20),
        output=_text(item.get("output"), 120),
        license=_text(item.get("license"), 40) or "unknown",
        note=_text(item.get("note"), 400),
        notes=clean_notes(item.get("notes")),
        fit=item.get("fit") if item.get("fit") in _FITS else "heavy",
        size_mb=_engine_map(item.get("size_mb"), int, lambda v: 0 <= v <= 500_000),
        repos=_engine_map(item.get("repos"), str, bool),
        remote_code=_engine_map(item.get("remote_code"), bool, lambda v: True),
        in_docling=item.get("in_docling") is True,
        api_only=isinstance(engines, dict)
        and not (engines.get("transformers") or engines.get("mlx")),
        model_card=card
        if isinstance(card, str) and card.startswith("https://huggingface.co/")
        else "",
    )


def parse_catalog(data: object) -> list[CatalogModel]:
    """Turn a decoded catalogue file into the models this app can offer.

    Entries it does not understand are skipped, so a newer catalogue never breaks an older app.

    Args:
        data: The decoded JSON document.

    Returns:
        The installable models in file order.

    Raises:
        ValueError: The document is not a catalogue of a known version.
    """
    if (
        not isinstance(data, dict)
        or data.get("schema") != 1
        or not isinstance(data.get("models"), list)
    ):
        raise ValueError("not a model catalogue")
    models = (_parse_model(item) for item in data["models"][:300])
    return [model for model in models if model is not None]


def _fetch(url: str) -> bytes:
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "app"})
    with urlopen(request, timeout=_TIMEOUT_SECONDS) as response:  # noqa: S310 - fixed https URL
        body = response.read(_MAX_BYTES + 1)
    if len(body) > _MAX_BYTES:
        raise ValueError("catalogue too large")
    return body


def load_catalog(
    online: bool, fetch: Callable[[str], bytes] = _fetch
) -> tuple[list[CatalogModel], str]:
    """Read the bundled catalogue, optionally trying the website first.

    Args:
        online: Whether to try the project website first.
        fetch: Function returning the body of a URL; replaced in tests.

    Returns:
        The models and their source: ``site`` if fetched, ``bundled`` on fallback,
        or ``offline`` when the website was skipped.

    Raises:
        OSError: The bundled copy cannot be read.
        ValueError: The bundled copy is not a catalogue.
    """
    if online:
        try:
            return parse_catalog(json.loads(fetch(CATALOG_URL))), "site"
        except (OSError, ValueError, RecursionError):
            pass
    models = parse_catalog(json.loads(BUNDLED_CATALOG.read_text(encoding="utf-8")))
    return models, "bundled" if online else "offline"


def usable_engines(model: CatalogModel) -> list[str]:
    """List the engines that can run a model on this computer, the best first.

    MLX needs an Apple Silicon Mac. A model that runs its own code is not allowed: the app
    never enables that opt-in.
    """
    engines = []
    if (
        sys.platform == "darwin"
        and platform.machine() == "arm64"
        and "mlx" in model.repos
        and not model.remote_code.get("mlx", False)
        and find_spec("mlx_vlm") is not None
    ):
        engines.append("mlx")
    if "transformers" in model.repos and not model.remote_code.get("transformers", False):
        engines.append("transformers")
    return engines


def availability(model: CatalogModel) -> tuple[str | None, str | None]:
    """Choose how a model would run here, or say why it cannot.

    Returns:
        The engine to use, or a reason key (``newer_app``, ``server``, ``apple_only``,
        ``own_code``) that the page turns into a sentence.
    """
    if not model.in_docling:
        return None, "newer_app"
    engines = usable_engines(model)
    if engines:
        return engines[0], None
    if model.api_only or not model.repos:
        return None, "server"
    if all(model.remote_code.get(engine, False) for engine in model.repos):
        return None, "own_code"
    return None, "apple_only"


def size_for(model: CatalogModel, engine: str | None) -> int:
    """Return the download size in MB for an engine, or the smallest known size."""
    if engine and engine in model.size_mb:
        return model.size_mb[engine]
    return min(model.size_mb.values(), default=0)


_FIT_ORDER = {"light": 0, "slow": 1, "heavy": 2}


def note_for(model: CatalogModel, language: str) -> tuple[str, str]:
    """Return the requested translation and its language, falling back to English."""
    note = model.notes.get(language)
    return (note, language) if note else (model.note, "en")


def listing(
    models: list[CatalogModel], installed: set[str], language: str = "en"
) -> list[dict[str, object]]:
    """Describe models for the page, the ones that can run here first and the lightest first.

    Args:
        models: The catalogue models.
        installed: Ids of the models that are already downloaded.
        language: Interface language to use for model notes when available.

    Returns:
        One dictionary per model with what the page shows, the note language and whether
        it can run here.
    """
    rows = []
    for model in models:
        engine, reason = availability(model)
        note, note_lang = note_for(model, language)
        rows.append(
            {
                "id": model.id,
                "name": model.name,
                "params": model.params,
                "output": model.output,
                "license": model.license,
                "note": note,
                "note_lang": note_lang,
                "fit": model.fit,
                "size_mb": size_for(model, engine),
                "available": engine is not None,
                "reason": reason,
                "installed": model.id in installed,
                "model_card": model.model_card,
            }
        )
    rows.sort(key=lambda row: (not row["available"], _FIT_ORDER[str(row["fit"])], str(row["name"])))
    return rows
