"""Test the options of the Fast model: their files, their Docling options and their download."""

import os
from pathlib import Path

import pytest

from unscan import fast_options
from unscan.fast_options import (
    ADDON_SIZES_MB,
    ADDONS,
    READERS,
    TABLE_MODES,
    FastOptions,
    addon_of,
    addon_ready,
    clean_options,
    code_formula_options,
    delete_addon,
    download_addon,
    download_target,
    is_reserved,
    missing,
    ocr_options,
    reader_available,
    table_options,
)
from unscan.settings import LANGUAGE_CODES


def test_the_defaults_need_nothing_beyond_fast() -> None:
    assert FastOptions().addons() == ()
    assert FastOptions("macos_vision", "fast").addons() == ()


def test_each_downloaded_choice_names_its_add_on() -> None:
    options = FastOptions("easyocr", "fast", formulas=True)
    assert options.addons() == ("easyocr", "codeformula")
    assert set(ADDONS) <= {*READERS, *TABLE_MODES, "codeformula"}
    assert set(ADDON_SIZES_MB) == set(ADDONS)


def test_stored_values_that_are_not_valid_fall_back_to_the_defaults() -> None:
    assert clean_options("easyocr", "fast", True) == FastOptions("easyocr", "fast", True)
    assert clean_options("tesseract", ["x"], 1) == FastOptions()
    assert clean_options(None, None, None) == FastOptions()


def test_download_names_of_add_ons_never_name_a_model() -> None:
    for addon in ADDONS:
        target = download_target(addon)
        assert addon_of(target) == addon and is_reserved(target)
    assert addon_of("fast_tesseract") is None
    assert addon_of("hare") is None and addon_of(None) is None
    assert not is_reserved("granite_docling")


def test_the_ten_languages_need_only_the_recognisers_we_download() -> None:
    """Docling's own language table must not ask for a checkpoint that is not in the folder."""
    from docling.models.stages.ocr.easyocr_model import (
        _resolve_easyocr_recognition_models,
        resolve_easyocr_codes,
    )

    for language in LANGUAGE_CODES:
        codes = resolve_easyocr_codes([f"iso:{language}"])
        needed = _resolve_easyocr_recognition_models(codes)
        assert set(needed) <= set(fast_options._EASYOCR_RECOGNISERS), language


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
            ("det", "cls", "rec"), fast_options._RAPIDOCR_FILES.values(), strict=True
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


def test_the_built_in_reader_is_rapidocr_small(tmp_path: Path) -> None:
    options = ocr_options("rapidocr_small", tmp_path, "de")
    assert options.kind == "rapidocr" and options.model_size != "medium"
    assert options.lang[0].startswith("iso:de")


def test_the_larger_rapidocr_reads_only_its_own_folder(tmp_path: Path) -> None:
    """Pin all three files, so that the Fast model's folder is never needed or touched."""
    options = ocr_options("rapidocr_medium", tmp_path, "cs")
    assert options.kind == "rapidocr" and options.model_size == "medium"
    assert options.lang[0].startswith("iso:cs")  # Docling adds the script
    folder = tmp_path / "RapidOcr-medium"
    assert Path(options.det_model_path) == folder / "PP-OCRv6_det_medium.onnx"
    assert Path(options.cls_model_path) == folder / "ch_ppocr_mobile_v2.0_cls_mobile.onnx"
    assert Path(options.rec_model_path) == folder / "PP-OCRv6_rec_medium.onnx"


def test_easyocr_and_macos_vision_take_the_language_the_user_chose(tmp_path: Path) -> None:
    assert ocr_options("easyocr", tmp_path, "ja").lang[0].startswith("iso:ja")
    vision = ocr_options("macos_vision", tmp_path, "fr")
    assert vision.kind == "ocrmac" and vision.lang[0].startswith("iso:fr")


def test_an_unknown_reader_or_table_reader_has_no_options(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Unknown"):
        ocr_options("tesseract", tmp_path, "cs")
    with pytest.raises(ValueError, match="Unknown"):
        table_options("granite_vision")


def test_the_table_choices_reach_docling() -> None:
    assert table_options("accurate").mode.value == "accurate"
    assert table_options("fast").mode.value == "fast"
    assert set(TABLE_MODES) == {"accurate", "fast"}  # both come with Fast


def test_formulas_are_read_by_code_formula_v2_with_the_given_engine() -> None:
    from docling.datamodel.vlm_engine_options import TransformersVlmEngineOptions

    engine = TransformersVlmEngineOptions(torch_dtype="float32")
    options = code_formula_options(engine)
    assert options.model_spec.default_repo_id == "docling-project/CodeFormulaV2"
    assert options.engine_options is engine


def test_the_add_on_folders_are_where_docling_looks() -> None:
    from docling.datamodel.pipeline_options import CodeFormulaVlmOptions

    repo = CodeFormulaVlmOptions.from_preset("codeformulav2").model_spec.default_repo_id
    assert fast_options._FOLDERS["codeformula"] == repo.replace("/", "--")


def test_add_ons_keep_their_files_apart_from_the_fast_model() -> None:
    """Deleting an add-on removes its folder, so the folders must not be the Fast model's."""
    fast_folders = {"RapidOcr", "docling-project--docling-models"}
    assert set(fast_options._FOLDERS.values()).isdisjoint(fast_folders)
    assert len(set(fast_options._FOLDERS.values())) == len(ADDONS)


def test_easyocr_keeps_its_home_in_its_own_folder(tmp_path: Path) -> None:
    """EasyOCR would otherwise make ~/.EasyOCR in the user's home folder."""
    ocr_options("easyocr", tmp_path, "cs")
    assert os.environ["EASYOCR_MODULE_PATH"] == str(tmp_path / "EasyOcr")


def _fake_fetch(monkeypatch: pytest.MonkeyPatch, addon: str, names: tuple[str, ...]) -> None:
    def fetch(staging: Path) -> None:
        for name in names:
            (staging / name).write_bytes(b"weights")
        (staging / ".cache").mkdir()  # the downloader's bookkeeping

    monkeypatch.setitem(fast_options._FETCH, addon, fetch)


@pytest.mark.parametrize("addon", ADDONS)
def test_a_download_publishes_the_files_in_the_add_ons_own_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, addon: str
) -> None:
    """The files leave the staging folder one by one; nothing of the staging stays."""
    folder = tmp_path / fast_options._FOLDERS[addon]
    (folder / ".download-old").mkdir(parents=True)  # a stopped download left this behind
    _fake_fetch(monkeypatch, addon, fast_options._EXPECTED[addon])
    download_addon(addon, tmp_path)
    files = sorted(path.name for path in folder.iterdir())
    assert files == sorted(fast_options._EXPECTED[addon])


def test_a_download_with_a_file_missing_is_not_complete(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Fail instead of letting the app mark a half add-on ready."""
    _fake_fetch(monkeypatch, "easyocr", ("craft_mlt_25k.pth",))
    with pytest.raises(RuntimeError, match="incomplete.*latin_g2"):
        download_addon("easyocr", tmp_path)


def test_an_unknown_add_on_is_not_downloaded(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="Unknown"):
        download_addon("../evil", tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_deleting_an_add_on_removes_its_marker_and_folder_only(tmp_path: Path) -> None:
    for addon in ("easyocr", "codeformula"):
        folder = tmp_path / fast_options._FOLDERS[addon]
        folder.mkdir()
        for name in fast_options._EXPECTED[addon]:
            (folder / name).touch()
        (tmp_path / f"{download_target(addon)}.ready").write_text("", encoding="utf-8")
    assert addon_ready("easyocr", tmp_path)
    delete_addon("easyocr", tmp_path)
    delete_addon("../evil", tmp_path)
    assert not addon_ready("easyocr", tmp_path) and not (tmp_path / "EasyOcr").exists()
    assert addon_ready("codeformula", tmp_path)


def test_macos_vision_runs_only_on_a_mac_with_ocrmac(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(fast_options.importlib.util, "find_spec", lambda name: object())
    monkeypatch.setattr(fast_options.sys, "platform", "win32")
    assert not reader_available("macos_vision") and reader_available("easyocr")
    monkeypatch.setattr(fast_options.sys, "platform", "darwin")
    assert reader_available("macos_vision")
    monkeypatch.setattr(fast_options.importlib.util, "find_spec", lambda name: None)
    assert not reader_available("macos_vision")


def test_missing_names_what_the_options_lack(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(fast_options.sys, "platform", "win32")
    (tmp_path / f"{download_target('rapidocr_medium')}.ready").write_text("", encoding="utf-8")
    assert missing(FastOptions("rapidocr_medium", "fast"), tmp_path) == ["rapidocr_medium"]
    folder = tmp_path / "RapidOcr-medium"
    folder.mkdir()
    for name in fast_options._EXPECTED["rapidocr_medium"]:
        (folder / name).touch()
    assert missing(FastOptions(), tmp_path) == []
    assert missing(FastOptions("rapidocr_medium", "fast"), tmp_path) == []
    assert missing(FastOptions("easyocr", "fast", True), tmp_path) == [
        "easyocr",
        "codeformula",
    ]
    assert missing(FastOptions("macos_vision"), tmp_path) == ["macos_vision"]
