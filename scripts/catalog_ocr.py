"""Describe the classic OCR engines the app can run, for the model catalogue.

Docling's page only names the OCR engines. The app can run two of them in the standard pipeline
(see ``src/unscan/ocr_engines.py``): a larger RapidOCR model and EasyOCR. Their sizes are what a
download measured on 2026-12-09, for all ten interface languages together. The licences are those
of the projects' code; neither states separate terms for its weights. EasyOCR's text-line finder
is the CRAFT model (MIT, NAVER), which NOTICE.md names. Both engines only replace the text reader
of the Fast model, so the app offers them once Fast is installed. Both are described as our own
Czech test showed them: neither beat the Fast model.
"""

from __future__ import annotations

from collections.abc import Callable

# Engine key (the app's name for it) and download size in MB, by catalogue id.
RUNNABLE = {"ocr_rapidocr_medium": ("rapidocr_medium", 139), "ocr_easyocr": ("easyocr", 153)}
_MEDIUM = {
    "id": "ocr_rapidocr_medium",
    "kind": "ocr_engine",
    "stage": "ocr",
    "name": "RapidOCR (medium)",
    "backend": "ONNX",
    "languages_text": "Same ten languages as the Fast model",
    "note": "",
}
_COMMON = {
    "params": "",
    "output": "Text",
    "license": "apache-2.0",
    "fit": "quick",
    "in_docling": True,
}


def describe_engines(
    engines: list[dict],
    notes: dict[str, dict],
    translate: Callable[[str, dict | None, list[str]], dict[str, str]],
    warnings: list[str],
) -> list[dict]:
    """Add what the app needs to run the engines it can, and the larger RapidOCR model.

    Args:
        engines: The OCR engines of the Docling page's table.
        notes: Our own notes by model id.
        translate: Function returning the translations of a model's note.
        warnings: The list to append problems to.

    Returns:
        The page's engines in their order, then the larger RapidOCR model, which the page does not
        list as an engine of its own.
    """
    if not any(engine["id"] == "ocr_easyocr" for engine in engines):
        warnings.append("ocr_easyocr: the page no longer lists EasyOCR")
    rows = [*engines, dict(_MEDIUM)]
    return [
        _complete(row, notes, translate, warnings) if row["id"] in RUNNABLE else row for row in rows
    ]


def _complete(
    row: dict,
    notes: dict[str, dict],
    translate: Callable[[str, dict | None, list[str]], dict[str, str]],
    warnings: list[str],
) -> dict:
    key, size = RUNNABLE[row["id"]]
    entry = {**row, **_COMMON, "ocr": key, "size_mb": {key: size}}
    note = notes.get(row["id"])
    if note is None:
        warnings.append(f"{row['id']}: no entry in scripts/model_notes.json, using the page's note")
    else:
        entry["note"] = note["note"]
    entry["notes"] = translate(row["id"], note, warnings)
    return entry
