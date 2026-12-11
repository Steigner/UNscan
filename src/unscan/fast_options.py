"""The options of the Fast model: its text reader, its table reader and its formula reader.

Fast is Docling's standard pipeline: Heron finds the page layout, a text reader reads the text and
TableFormer reads the tables. The defaults (RapidOCR small, TableFormer accurate, no formula
reader) come with Fast's own download. Every other choice is an add-on: it is downloaded into a
folder of its own and marked ready with ``fast_<add-on>.ready``, so removing one never harms
Fast. An add-on runs inside Fast's pipeline next to Fast's other models, so it is useful only
while Fast is installed, and deleting Fast deletes the add-ons too. Docling is imported only
inside the functions that need it. This module must not import any user-interface library or
the catalogue.
"""

from __future__ import annotations

import importlib.util
import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from docling.datamodel.pipeline_options import (
        BaseTableStructureOptions,
        CodeFormulaVlmOptions,
        OcrOptions,
    )
    from docling.datamodel.vlm_engine_options import TransformersVlmEngineOptions

    from .settings import Language

READERS = ("rapidocr_small", "rapidocr_medium", "easyocr", "macos_vision")
# Docling's TableFormerV2 is left out: with transformers 5.24 it fails, and with its output class
# patched it found one cell in every table (tested on 2026-12-09 with docling-ibm-models 4.0.4).
TABLE_MODES = ("accurate", "fast")
# Download sizes in MB: the OCR engines as measured on 2026-12-09 for all ten languages together,
# CodeFormulaV2 as the Hugging Face API listed it that day.
ADDON_SIZES_MB = {"rapidocr_medium": 139, "easyocr": 153, "codeformula": 640}
ADDONS = tuple(ADDON_SIZES_MB)
_PREFIX = "fast_"
_FOLDERS = {
    "rapidocr_medium": "RapidOcr-medium",
    "easyocr": "EasyOcr",
    # Docling looks for it under the name of its Hugging Face repository.
    "codeformula": "docling-project--CodeFormulaV2",
}
_RAPIDOCR_FILES = {
    "det_model_path": "PP-OCRv6_det_medium.onnx",
    "cls_model_path": "ch_ppocr_mobile_v2.0_cls_mobile.onnx",
    "rec_model_path": "PP-OCRv6_rec_medium.onnx",
}
# Docling's own language table picks these four recognisers for the app's ten languages, and one
# detector for all of them (checked by a test). EasyOCR cannot mix Latin and Chinese or Japanese.
_EASYOCR_RECOGNISERS = ["english_g2", "latin_g2", "zh_sim_g2", "japanese_g2"]
_EXPECTED = {
    "rapidocr_medium": tuple(_RAPIDOCR_FILES.values()),
    "easyocr": ("craft_mlt_25k.pth", *(f"{name}.pth" for name in _EASYOCR_RECOGNISERS)),
    "codeformula": ("config.json", "model.safetensors", "tokenizer.json"),
}
_CODE_FORMULA_PRESET = "codeformulav2"


@dataclass(frozen=True)
class FastOptions:
    """The readers the Fast model uses; the defaults need nothing beyond Fast itself."""

    reader: str = "rapidocr_small"
    tables: str = "accurate"
    formulas: bool = False  # read formulas and code with CodeFormulaV2

    def addons(self) -> tuple[str, ...]:
        """Return the add-ons these options read, in the order of ``ADDONS``."""
        wanted = {self.reader, self.tables, "codeformula" if self.formulas else ""}
        return tuple(addon for addon in ADDONS if addon in wanted)


def clean_options(reader: object, tables: object, formulas: object) -> FastOptions:
    """Build options from stored values, keeping the default for each value that is not valid."""
    default = FastOptions()
    return FastOptions(
        reader=str(reader) if reader in READERS else default.reader,
        tables=str(tables) if tables in TABLE_MODES else default.tables,
        formulas=formulas if isinstance(formulas, bool) else default.formulas,
    )


def download_target(addon: str) -> str:
    """Return the name the download child and the ready marker use for an add-on."""
    return _PREFIX + addon


def addon_of(target: object) -> str | None:
    """Return the add-on a download name stands for, or None when it names a model."""
    if isinstance(target, str) and target.startswith(_PREFIX):
        addon = target.removeprefix(_PREFIX)
        return addon if addon in ADDONS else None
    return None


def is_reserved(model_id: object) -> bool:
    """Tell whether an id belongs to the add-ons, so that no extra model may use it."""
    return isinstance(model_id, str) and model_id.startswith(_PREFIX)


def addon_ready(addon: str, root: Path) -> bool:
    """Tell whether an add-on was downloaded completely."""
    return (
        addon in ADDONS
        and (root / f"{download_target(addon)}.ready").is_file()
        and not _missing_files(addon, root / _FOLDERS[addon])
    )


def reader_available(reader: str) -> bool:
    """Tell whether a text reader can run here: macOS Vision needs a Mac and the ocrmac package."""
    if reader == "macos_vision":
        return sys.platform == "darwin" and importlib.util.find_spec("ocrmac") is not None
    return reader in READERS


def missing(options: FastOptions, root: Path) -> list[str]:
    """List what the options need and this computer lacks: add-ons, or macOS Vision elsewhere."""
    lacking = [addon for addon in options.addons() if not addon_ready(addon, root)]
    if not reader_available(options.reader):
        lacking.append(options.reader)
    return lacking


# ----- downloading and deleting the add-ons ---------------------------------------------------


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


def _fetch_codeformula(staging: Path) -> None:
    from docling.datamodel.pipeline_options import CodeFormulaVlmOptions
    from docling.datamodel.vlm_engine_options import VlmEngineType
    from docling.models.utils.hf_model_download import download_hf_model

    spec = CodeFormulaVlmOptions.from_preset(_CODE_FORMULA_PRESET).model_spec
    engine = VlmEngineType.TRANSFORMERS
    download_hf_model(
        repo_id=spec.get_repo_id(engine), revision=spec.get_revision(engine), local_dir=staging
    )


_FETCH = {
    "rapidocr_medium": _fetch_rapidocr_medium,
    "easyocr": _fetch_easyocr,
    "codeformula": _fetch_codeformula,
}


def _missing_files(addon: str, folder: Path) -> list[str]:
    """List the expected files an add-on is missing."""
    return [name for name in _EXPECTED[addon] if not (folder / name).is_file()]


def download_addon(addon: str, root: Path) -> None:
    """Fetch the files of an add-on (runs in the online child).

    The files arrive in a staging folder and are moved into place one by one, so a stopped
    download never leaves a half-written file where the converter looks. The download child marks
    the add-on ready afterwards.

    Args:
        addon: One of ``ADDONS``.
        root: The model folder.

    Raises:
        RuntimeError: The add-on is unknown or the download left a file missing.
    """
    if addon not in ADDONS:
        raise RuntimeError(f"Unknown option {addon!r}")
    target = root / _FOLDERS[addon]
    target.mkdir(parents=True, exist_ok=True)
    for stale in target.glob(".download-*"):  # left behind by a stopped download
        shutil.rmtree(stale, ignore_errors=True)
    with TemporaryDirectory(prefix=".download-", dir=target) as staging:
        _FETCH[addon](Path(staging))
        for path in Path(staging).iterdir():
            if not path.name.startswith("."):  # the downloader's own bookkeeping stays behind
                path.replace(target / path.name)
    lacking = _missing_files(addon, target)
    if lacking:
        raise RuntimeError(f"Download incomplete, missing: {_FOLDERS[addon]}/{', '.join(lacking)}")


def delete_addon(addon: str, root: Path) -> None:
    """Remove an add-on's ready marker and its folder; missing files are ignored."""
    if addon not in ADDONS:
        return
    (root / f"{download_target(addon)}.ready").unlink(missing_ok=True)
    directory = root / _FOLDERS[addon]
    if directory.is_symlink():
        directory.unlink()
    elif directory.is_dir():
        shutil.rmtree(directory)


# ----- what Docling is told ---------------------------------------------------------------------


def ocr_options(reader: str, root: Path, language: Language) -> OcrOptions:
    """Build Docling's OCR options for a text reader, reading only files in the model folder.

    Args:
        reader: One of ``READERS``.
        root: The model folder, which is also Docling's ``artifacts_path``.
        language: The language the user chose; Docling turns it into the reader's own code.

    Returns:
        The options for the standard pipeline's ``ocr_options``.

    Raises:
        ValueError: The reader is unknown.
    """
    from docling.datamodel.pipeline_options import EasyOcrOptions, OcrMacOptions, RapidOcrOptions

    lang = [f"iso:{language}"]
    if reader == "rapidocr_small":
        # PP-OCRv6 uses one multilingual recognizer, including English.
        return RapidOcrOptions(lang=lang, scale=1.5)
    if reader == "rapidocr_medium":
        folder = root / _FOLDERS[reader]
        paths = {option: str(folder / name) for option, name in _RAPIDOCR_FILES.items()}
        return RapidOcrOptions(lang=lang, scale=1.5, model_size="medium", **paths)
    if reader == "easyocr":
        # Docling reads EasyOCR files from <root>/EasyOcr and never downloads when it has a root.
        # EasyOCR still makes a folder for custom networks in its home, ~/.EasyOCR unless this
        # is set; it reads the variable when Docling first imports it, after this call.
        os.environ["EASYOCR_MODULE_PATH"] = str(root / _FOLDERS[reader])
        return EasyOcrOptions(lang=lang)
    if reader == "macos_vision":
        return OcrMacOptions(lang=lang)
    raise ValueError(f"Unknown text reader {reader!r}")


def table_options(tables: str) -> BaseTableStructureOptions:
    """Build Docling's table options: TableFormer in one of its two modes, both part of Fast.

    Raises:
        ValueError: The table reader is unknown.
    """
    from docling.datamodel.pipeline_options import TableFormerMode, TableStructureOptions

    if tables in TABLE_MODES:
        return TableStructureOptions(mode=TableFormerMode(tables))
    raise ValueError(f"Unknown table reader {tables!r}")


def code_formula_options(engine: TransformersVlmEngineOptions) -> CodeFormulaVlmOptions:
    """Build Docling's options for CodeFormulaV2, run by Transformers on every system."""
    from docling.datamodel.pipeline_options import CodeFormulaVlmOptions

    return CodeFormulaVlmOptions.from_preset(_CODE_FORMULA_PRESET, engine_options=engine)
