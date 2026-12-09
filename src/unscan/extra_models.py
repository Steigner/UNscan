"""Store, download and remove the extra models the user added from the catalogue.

An extra model leaves two files in the model folder: ``<id>.json`` (what the Settings list shows,
written before the download starts) and ``<id>.ready`` (written by the download child after the
last file arrived; it holds the name of the folder with the files). The model is a Docling
full-page preset, whose repository is looked up in Docling itself and never taken from the
catalogue, or one of the app's classic OCR engines. An OCR engine only replaces the text reader
of the Fast model, so it works only while Fast is installed. This module must not import any
user-interface library; Docling is imported only inside the functions that need it.
"""

from __future__ import annotations

import json
import re
import shutil
from collections.abc import Callable
from pathlib import Path

from .catalog import ENGINES, CatalogModel, clean_notes
from .ocr_engines import OCR_ENGINES, download_ocr_engine, is_ocr_engine
from .settings import SPEEDS, is_model_id

_FOLDER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,150}")
_TEXT_FIELDS = ("name", "params", "output", "license", "note", "fit", "model_card")


def _store_text(value: object, limit: int) -> str:
    return " ".join(value.split())[:limit] if isinstance(value, str) else ""


def snapshot_path(model_id: str, root: Path) -> Path:
    """Return where the description of an extra model is stored."""
    return root / f"{model_id}.json"


def write_snapshot(model: CatalogModel, engine: str, size_mb: int, root: Path) -> None:
    """Store what the app needs to list and run an extra model without the catalogue.

    Args:
        model: The catalogue entry the user chose.
        engine: ``mlx`` or ``transformers``, or the key of a classic OCR engine.
        size_mb: Download size in MB for that engine.
        root: The model folder.
    """
    data = {
        "id": model.id,
        "name": model.name,
        "params": model.params,
        "output": model.output,
        "license": model.license,
        "note": model.note,
        "notes": model.notes,
        "fit": model.fit,
        "model_card": model.model_card,
        "engine": engine,
        "size_mb": size_mb,
    }
    root.mkdir(parents=True, exist_ok=True)
    snapshot_path(model.id, root).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def read_snapshot(model_id: str, root: Path) -> dict[str, object] | None:
    """Read and check the stored description of an extra model.

    Returns:
        The description with every field cut to a sane length, or None when it is missing or
        damaged.
    """
    if not is_model_id(model_id) or model_id in SPEEDS:
        return None
    try:
        data = json.loads(snapshot_path(model_id, root).read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None
    if (
        not isinstance(data, dict)
        or data.get("id") != model_id
        or data.get("engine") not in (*ENGINES, *OCR_ENGINES)
    ):
        return None
    size = data.get("size_mb")
    checked: dict[str, object] = {
        "id": model_id,
        "engine": data["engine"],
        "size_mb": size if isinstance(size, int) and 0 <= size <= 500_000 else 0,
        "notes": clean_notes(data.get("notes")),
    }
    for key in _TEXT_FIELDS:
        checked[key] = _store_text(data.get(key), 400)
    return checked


def uses_fast(model_id: str, root: Path) -> bool:
    """Tell whether an extra model is a classic OCR engine, which reads with Fast's other models.

    Such an engine brings only its text reader. The page layout (Heron) and the tables
    (TableFormer) come from the Fast model's folders, so it cannot convert without Fast.
    """
    entry = read_snapshot(model_id, root)
    return entry is not None and is_ocr_engine(entry["engine"])


def folder_of(model_id: str, root: Path) -> str | None:
    """Return the name of the folder holding an installed model's files, from its ready marker."""
    try:
        name = (root / f"{model_id}.ready").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return name if _FOLDER.fullmatch(name) and name not in {".", ".."} else None


def installed_extras(root: Path) -> list[dict[str, object]]:
    """List the extra models that are completely downloaded, in name order."""
    found = []
    if root.is_dir():
        for path in root.glob("*.json"):
            entry = read_snapshot(path.stem, root)
            if entry is not None and folder_of(path.stem, root) is not None:
                found.append(entry)
    return sorted(found, key=lambda entry: str(entry["name"]).lower())


def download_extra(model_id: str, root: Path) -> str:
    """Fetch the files of an extra model with Docling's downloader (runs in the online child).

    Args:
        model_id: The Docling full-page preset id, or the id of a classic OCR engine; its
            description must already be stored.
        root: The model folder.

    Returns:
        The name of the folder that now holds the model.

    Raises:
        RuntimeError: The model is unknown to this app version, cannot run here, or the
            download left no model files.
    """
    entry = read_snapshot(model_id, root)
    if entry is None:
        raise RuntimeError(f"No stored description for {model_id}")
    if is_ocr_engine(entry["engine"]):
        return download_ocr_engine(str(entry["engine"]), root)
    return _download_page_model(model_id, entry, root)


def _download_page_model(model_id: str, entry: dict[str, object], root: Path) -> str:
    """Fetch the repository of a full-page model for the engine chosen when it was added."""
    from docling.datamodel.pipeline_options import VlmConvertOptions
    from docling.datamodel.vlm_engine_options import VlmEngineType
    from docling.models.utils.hf_model_download import download_hf_model

    try:
        spec = VlmConvertOptions.from_preset(model_id).model_spec
    except Exception as exc:  # noqa: BLE001 - an unknown preset means an older Docling
        raise RuntimeError("This model needs a newer version of the app.") from exc
    engine = VlmEngineType(entry["engine"])
    if not spec.is_engine_supported(engine):
        raise RuntimeError("This model does not support the engine chosen for this computer.")
    if spec.trust_remote_code and engine is VlmEngineType.TRANSFORMERS:
        raise RuntimeError("This model runs its own code, which the app does not allow.")
    repo = spec.get_repo_id(engine)
    folder = repo.replace("/", "--")
    if not _FOLDER.fullmatch(folder) or folder in {".", ".."}:
        raise RuntimeError(f"Unexpected repository name {repo!r}")
    local_dir = root / folder
    download_hf_model(repo_id=repo, revision=spec.get_revision(engine), local_dir=local_dir)
    if not (local_dir / "config.json").is_file():
        raise RuntimeError(f"Download incomplete, missing: {folder}/config.json")
    return folder


def expected_bytes(model_id: str, root: Path) -> int:
    """Return the download size an extra model announced, in bytes (never zero)."""
    entry = read_snapshot(model_id, root)
    size = entry["size_mb"] if entry else 0
    return max(1, int(size) if isinstance(size, int) else 0) * 1_000_000


def delete_extra(model_id: str, root: Path, others: Callable[[], list[str]] | None = None) -> None:
    """Remove an extra model's files, marker and description.

    The files stay when another installed model uses the same folder.

    Args:
        model_id: The model to remove.
        root: The model folder.
        others: Returns the ids of the other installed extra models; defaults to scanning ``root``.
    """
    folder = folder_of(model_id, root)
    (root / f"{model_id}.ready").unlink(missing_ok=True)
    snapshot_path(model_id, root).unlink(missing_ok=True)
    if folder is None:
        return
    others_ids = others() if others else [str(e["id"]) for e in installed_extras(root)]
    if any(other != model_id and folder_of(other, root) == folder for other in others_ids):
        return
    directory = root / folder
    if directory.is_symlink():
        directory.unlink()
    elif directory.is_dir():
        shutil.rmtree(directory)
