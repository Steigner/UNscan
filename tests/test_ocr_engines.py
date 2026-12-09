"""Test the classic OCR engines: their files, their Docling options and their download."""

import os
from pathlib import Path

import pytest

from unscan import ocr_engines
from unscan.ocr_engines import OCR_ENGINES, download_ocr_engine, is_ocr_engine, ocr_options
from unscan.settings import LANGUAGE_CODES


def test_only_the_known_engines_are_engines() -> None:
    assert all(is_ocr_engine(engine) for engine in OCR_ENGINES)
    assert not any(is_ocr_engine(engine) for engine in ("mlx", "transformers", "", None, 7))


def test_the_ten_languages_need_only_the_recognisers_we_download() -> None:
    """Docling's own language table must not ask for a checkpoint that is not in the folder."""
    from docling.models.stages.ocr.easyocr_model import (
        _resolve_easyocr_recognition_models,
        resolve_easyocr_codes,
    )

    for language in LANGUAGE_CODES:
        codes = resolve_easyocr_codes([f"iso:{language}"])
        needed = _resolve_easyocr_recognition_models(codes)
        assert set(needed) <= set(ocr_engines._EASYOCR_RECOGNISERS), language


def test_the_ten_languages_read_the_same_larger_rapidocr_files() -> None:
    """One download serves every language, and Docling looks for exactly these file names."""
    from docling.models.stages.ocr.rapid_ocr_model import (
        _backend_to_engine_type,
        _rapidocr_artifacts,
        _resolve_rapidocr,
    )

    expected = {
        task: name.removesuffix(".onnx")
        for task, name in zip(
            ("det", "cls", "rec"), ocr_engines._RAPIDOCR_FILES.values(), strict=True
        )
    }
    for language in LANGUAGE_CODES:
        resolved = _resolve_rapidocr(f"iso:{language}", "onnxruntime")
        artifacts = _rapidocr_artifacts(
            Path("x"),
            _backend_to_engine_type("onnxruntime"),
            resolved.ppocr_version,
            resolved.rapidocr_code,
            model_size="medium",
        )
        names = {task: artifact.model_path.stem for task, artifact in artifacts.items()}
        assert names == expected, language


def test_the_larger_rapidocr_reads_only_its_own_folder(tmp_path: Path) -> None:
    """Pin all three files, so that the Fast model's folder is never needed or touched."""
    options = ocr_options("rapidocr_medium", tmp_path, "cs")
    assert options.kind == "rapidocr" and options.model_size == "medium"
    assert options.lang[0].startswith("iso:cs")  # Docling adds the script
    folder = tmp_path / "RapidOcr-medium"
    assert Path(options.det_model_path) == folder / "PP-OCRv6_det_medium.onnx"
    assert Path(options.cls_model_path) == folder / "ch_ppocr_mobile_v2.0_cls_mobile.onnx"
    assert Path(options.rec_model_path) == folder / "PP-OCRv6_rec_medium.onnx"


def test_easyocr_takes_the_language_the_user_chose(tmp_path: Path) -> None:
    options = ocr_options("easyocr", tmp_path, "ja")
    assert options.kind == "easyocr" and options.lang[0].startswith("iso:ja")


def test_an_unknown_engine_has_no_options(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Unknown"):
        ocr_options("tesseract", tmp_path, "cs")


def _fake_fetch(monkeypatch: pytest.MonkeyPatch, engine: str, names: tuple[str, ...]) -> None:
    def fetch(staging: Path) -> None:
        for name in names:
            (staging / name).write_bytes(b"weights")

    monkeypatch.setattr(ocr_engines, f"_fetch_{engine}", fetch)


@pytest.mark.parametrize("engine", OCR_ENGINES)
def test_a_download_publishes_the_files_in_the_engines_own_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, engine: str
) -> None:
    """The files leave the staging folder one by one; nothing of the staging stays."""
    _fake_fetch(monkeypatch, engine, ocr_engines._expected_files(engine))
    folder = download_ocr_engine(engine, tmp_path)
    assert folder == ocr_engines._FOLDERS[engine]
    files = sorted(path.name for path in (tmp_path / folder).iterdir())
    assert files == sorted(ocr_engines._expected_files(engine))


def test_a_download_with_a_file_missing_is_not_complete(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Fail instead of letting the app mark a half engine ready."""
    _fake_fetch(monkeypatch, "easyocr", ("craft_mlt_25k.pth",))
    with pytest.raises(RuntimeError, match="incomplete.*latin_g2"):
        download_ocr_engine("easyocr", tmp_path)


def test_an_unknown_engine_is_not_downloaded(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="Unknown"):
        download_ocr_engine("../evil", tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_engines_keep_their_files_apart_from_the_fast_model() -> None:
    """Deleting an engine removes its folder, so the folders must not be the Fast model's."""
    assert set(ocr_engines._FOLDERS.values()).isdisjoint({"RapidOcr"})
    assert len(set(ocr_engines._FOLDERS.values())) == len(OCR_ENGINES)


def test_easyocr_keeps_its_home_in_its_own_folder(tmp_path: Path) -> None:
    """EasyOCR would otherwise make ~/.EasyOCR in the user's home folder."""
    ocr_options("easyocr", tmp_path, "cs")
    assert os.environ["EASYOCR_MODULE_PATH"] == str(tmp_path / "EasyOcr")
