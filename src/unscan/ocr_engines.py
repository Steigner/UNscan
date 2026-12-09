"""Classic OCR engines an extra model can use in place of RapidOCR small in the standard pipeline.

An extra model whose stored engine is one of ``OCR_ENGINES`` is not a vision-language model: Heron
finds the page layout and TableFormer reads the tables as in the Fast model, and only the text
reader changes. Each engine keeps its files in a folder of its own, so deleting one never harms
the Fast model. Docling is imported only inside the functions that need it. This module must not
import any user-interface library or the catalogue.
"""

from __future__ import annotations

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from docling.datamodel.pipeline_options import OcrOptions

    from .settings import Language

OCR_ENGINES = ("rapidocr_medium", "easyocr")
_FOLDERS = {"rapidocr_medium": "RapidOcr-medium", "easyocr": "EasyOcr"}
_RAPIDOCR_FILES = {
    "det_model_path": "PP-OCRv6_det_medium.onnx",
    "cls_model_path": "ch_ppocr_mobile_v2.0_cls_mobile.onnx",
    "rec_model_path": "PP-OCRv6_rec_medium.onnx",
}
# Docling's own language table picks these four recognisers for the app's ten languages, and one
# detector for all of them (checked by a test). EasyOCR cannot mix Latin and Chinese or Japanese.
_EASYOCR_RECOGNISERS = ["english_g2", "latin_g2", "zh_sim_g2", "japanese_g2"]
_EASYOCR_FILES = ("craft_mlt_25k.pth", *(f"{name}.pth" for name in _EASYOCR_RECOGNISERS))


def is_ocr_engine(engine: object) -> bool:
    """Tell whether a stored engine name is one of the classic OCR engines."""
    return isinstance(engine, str) and engine in OCR_ENGINES


def _fetch_rapidocr_medium(staging: Path) -> None:
    from docling.models.stages.ocr.rapid_ocr_model import RapidOcrModel

    # Every language of the app reads the same three checkpoints, so Czech fetches them all.
    RapidOcrModel.download_models(
        backend="onnxruntime", lang="iso:cs", local_dir=staging, model_size="medium"
    )


def _fetch_easyocr(staging: Path) -> None:
    from docling.models.stages.ocr.easyocr_model import EasyOcrModel

    EasyOcrModel.download_models(
        detection_models=["craft"], recognition_models=_EASYOCR_RECOGNISERS, local_dir=staging
    )


def _expected_files(engine: str) -> tuple[str, ...]:
    return _EASYOCR_FILES if engine == "easyocr" else tuple(_RAPIDOCR_FILES.values())


def download_ocr_engine(engine: str, root: Path) -> str:
    """Fetch the files of an OCR engine (runs in the online child).

    The files arrive in a staging folder and are moved into place one by one, so a stopped
    download never leaves a half-written file where the converter looks.

    Args:
        engine: One of ``OCR_ENGINES``.
        root: The model folder.

    Returns:
        The name of the folder that now holds the engine.

    Raises:
        RuntimeError: The engine is unknown or the download left a file missing.
    """
    if not is_ocr_engine(engine):
        raise RuntimeError(f"Unknown OCR engine {engine!r}")
    folder = _FOLDERS[engine]
    target = root / folder
    target.mkdir(parents=True, exist_ok=True)
    fetch = _fetch_easyocr if engine == "easyocr" else _fetch_rapidocr_medium
    with TemporaryDirectory(prefix=".download-", dir=target) as staging:
        fetch(Path(staging))
        for path in Path(staging).iterdir():
            path.replace(target / path.name)
    missing = [name for name in _expected_files(engine) if not (target / name).is_file()]
    if missing:
        raise RuntimeError(f"Download incomplete, missing: {folder}/{', '.join(missing)}")
    return folder


def ocr_options(engine: str, root: Path, language: Language) -> OcrOptions:
    """Build Docling's OCR options for an engine, reading only files in the model folder.

    Args:
        engine: One of ``OCR_ENGINES``.
        root: The model folder, which is also Docling's ``artifacts_path``.
        language: The language the user chose; Docling turns it into the engine's own code.

    Returns:
        The options for the standard pipeline's ``ocr_options``.

    Raises:
        ValueError: The engine is unknown.
    """
    from docling.datamodel.pipeline_options import EasyOcrOptions, RapidOcrOptions

    if engine == "easyocr":
        # Docling reads EasyOCR files from <root>/EasyOcr and never downloads when it has a root.
        # EasyOCR still makes a folder for custom networks in its home, ~/.EasyOCR unless this
        # is set; it reads the variable when Docling first imports it, after this call.
        os.environ["EASYOCR_MODULE_PATH"] = str(root / _FOLDERS[engine])
        return EasyOcrOptions(lang=[f"iso:{language}"])
    if engine == "rapidocr_medium":
        folder = root / _FOLDERS[engine]
        paths = {option: str(folder / name) for option, name in _RAPIDOCR_FILES.items()}
        return RapidOcrOptions(lang=[f"iso:{language}"], scale=1.5, model_size="medium", **paths)
    raise ValueError(f"Unknown OCR engine {engine!r}")
