"""Test storing, downloading and removing the extra models without the network."""

import json
from pathlib import Path

import pytest

from unscan import extra_models, models
from unscan.catalog import CatalogModel
from unscan.extra_models import (
    delete_extra,
    download_extra,
    expected_bytes,
    folder_of,
    installed_extras,
    read_snapshot,
    write_snapshot,
)


def _model(model_id: str = "granite_docling", name: str = "Granite-Docling") -> CatalogModel:
    return CatalogModel(
        id=model_id,
        name=name,
        params="258M",
        output="DocTags",
        license="apache-2.0",
        note="Tiny page reader.",
        notes={"cs": "Malý model."},
        fit="light",
        size_mb={"transformers": 525},
        repos={"transformers": "ibm-granite/granite-docling-258M"},
        remote_code={},
        in_docling=True,
        api_only=False,
        model_card="https://huggingface.co/ibm-granite/granite-docling-258M",
    )


def _install(root: Path, model_id: str, folder: str, engine: str = "transformers") -> None:
    write_snapshot(_model(model_id, model_id.title()), engine, 525, root)
    (root / folder).mkdir(exist_ok=True)
    (root / folder / "config.json").write_text("{}", encoding="utf-8")
    (root / f"{model_id}.ready").write_text(folder, encoding="utf-8")


def test_the_description_survives_a_round_trip(tmp_path: Path) -> None:
    """Keep what the Settings list and the converter need."""
    write_snapshot(_model(), "transformers", 525, tmp_path)
    entry = read_snapshot("granite_docling", tmp_path)
    assert entry is not None
    assert (entry["name"], entry["engine"], entry["size_mb"]) == (
        "Granite-Docling",
        "transformers",
        525,
    )
    assert entry["note"] == "Tiny page reader."
    assert entry["notes"] == {"cs": "Malý model."}


@pytest.mark.parametrize("model_id", ["hare", "turtle", "../x", "Bad Id", "", "x" * 60])
def test_built_in_and_odd_ids_have_no_description(tmp_path: Path, model_id: str) -> None:
    """Never read a file named after a built-in model or a path."""
    assert read_snapshot(model_id, tmp_path) is None


@pytest.mark.parametrize(
    "contents",
    [
        "not json",
        "[]",
        json.dumps({"id": "other", "engine": "transformers"}),
        json.dumps({"id": "granite_docling", "engine": "cuda"}),
    ],
)
def test_a_damaged_description_is_ignored(tmp_path: Path, contents: str) -> None:
    """Treat a broken or mismatched file as no description."""
    (tmp_path / "granite_docling.json").write_text(contents, encoding="utf-8")
    assert read_snapshot("granite_docling", tmp_path) is None


@pytest.mark.parametrize("notes", [None, ["Malý model."], {"cs": 42, "xx": "Unknown"}])
def test_stored_text_and_size_are_bounded(tmp_path: Path, notes: object) -> None:
    """A hand-edited file cannot inject huge or wrongly typed values."""
    data = {
        "id": "granite_docling",
        "engine": "mlx",
        "size_mb": "huge",
        "name": "n" * 900,
        "note": 5,
    }
    if notes is not None:
        data["notes"] = notes
    (tmp_path / "granite_docling.json").write_text(json.dumps(data), encoding="utf-8")
    entry = read_snapshot("granite_docling", tmp_path)
    assert entry is not None
    assert len(str(entry["name"])) == 400 and entry["note"] == "" and entry["size_mb"] == 0
    assert entry["notes"] == {}
    assert expected_bytes("granite_docling", tmp_path) == 1_000_000


@pytest.mark.parametrize("text", ["..", ".", "a/b", "a\\b", "", "-x", "x" * 200, "ok folder"])
def test_the_marker_may_only_name_a_plain_folder(tmp_path: Path, text: str) -> None:
    """The delete button must never be steered outside the model folder."""
    (tmp_path / "m.ready").write_text(text, encoding="utf-8")
    assert folder_of("m", tmp_path) is None


def test_only_complete_models_are_listed(tmp_path: Path) -> None:
    """A description without the ready marker is a download that never finished."""
    _install(tmp_path, "granite_docling", "ibm-granite--granite-docling-258M")
    write_snapshot(_model("smoldocling", "Smol"), "transformers", 518, tmp_path)
    assert [entry["id"] for entry in installed_extras(tmp_path)] == ["granite_docling"]
    assert installed_extras(tmp_path / "missing") == []


def test_deleting_removes_files_marker_and_description(tmp_path: Path) -> None:
    """Leave nothing behind, and nothing else."""
    _install(tmp_path, "granite_docling", "folder-a")
    (tmp_path / "hare.ready").touch()
    delete_extra("granite_docling", tmp_path)
    assert sorted(path.name for path in tmp_path.iterdir()) == ["hare.ready"]


def test_a_folder_shared_by_two_models_stays_until_both_are_gone(tmp_path: Path) -> None:
    """Two catalogue entries may point at one repository."""
    _install(tmp_path, "one", "shared")
    _install(tmp_path, "two", "shared")
    delete_extra("one", tmp_path)
    assert (tmp_path / "shared" / "config.json").is_file()
    delete_extra("two", tmp_path)
    assert not (tmp_path / "shared").exists()


def _fake_download(monkeypatch: pytest.MonkeyPatch, seen: list[dict]) -> None:
    def fake(repo_id: str, revision: str, local_dir: Path, **kwargs: object) -> None:
        seen.append({"repo": repo_id, "revision": revision, "dir": local_dir})
        local_dir.mkdir(parents=True, exist_ok=True)
        (local_dir / "config.json").write_text("{}", encoding="utf-8")

    monkeypatch.setattr("docling.models.utils.hf_model_download.download_hf_model", fake)


def test_the_repository_comes_from_docling_not_from_the_catalogue(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Fetch what Docling names for the preset, whatever the stored description says."""
    seen: list[dict] = []
    _fake_download(monkeypatch, seen)
    write_snapshot(_model(), "transformers", 525, tmp_path)
    folder = download_extra("granite_docling", tmp_path)
    assert folder == "ibm-granite--granite-docling-258M"
    assert seen[0]["repo"] == "ibm-granite/granite-docling-258M"
    assert seen[0]["dir"] == tmp_path / folder


@pytest.mark.parametrize(
    ("model_id", "engine", "message"),
    [
        ("phi4", "transformers", "own code"),  # runs a repository's own code
        ("gemma_12b", "transformers", "engine"),  # MLX only
        ("not_a_preset", "transformers", "newer version"),
    ],
)
def test_models_this_app_must_not_run_are_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, model_id: str, engine: str, message: str
) -> None:
    """Stop before anything is downloaded."""
    seen: list[dict] = []
    _fake_download(monkeypatch, seen)
    write_snapshot(_model(model_id, "X"), engine, 1, tmp_path)
    with pytest.raises(RuntimeError, match=message):
        download_extra(model_id, tmp_path)
    assert seen == []


def test_a_download_without_files_is_not_ready(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Report an empty transfer instead of marking the model ready."""
    monkeypatch.setattr(
        "docling.models.utils.hf_model_download.download_hf_model", lambda **kwargs: None
    )
    write_snapshot(_model(), "transformers", 525, tmp_path)
    with pytest.raises(RuntimeError, match="incomplete"):
        download_extra("granite_docling", tmp_path)


def test_run_download_marks_an_extra_model_ready(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The child writes the marker with the folder name, then reports completion."""
    write_snapshot(_model(), "transformers", 525, tmp_path)
    monkeypatch.setattr(models, "download_extra", lambda model_id, root: "the-folder")
    progress: list[float | None] = []
    models.run_download("granite_docling", tmp_path, progress.append)
    assert (tmp_path / "granite_docling.ready").read_text(encoding="utf-8") == "the-folder"
    assert progress[0] is None and progress[-1] == 1.0
    assert models.models_ready("granite_docling", tmp_path)
    assert models.download_size_mb("granite_docling", tmp_path) == 525


def test_run_download_refuses_unknown_ids(tmp_path: Path) -> None:
    """The child only accepts model ids."""
    with pytest.raises(RuntimeError):
        models.run_download("../escape", tmp_path, lambda progress: None)
    assert not models.models_ready("../escape", tmp_path)


def test_delete_models_handles_extra_models(tmp_path: Path) -> None:
    """The shared delete entry point reaches the extra-model code."""
    _install(tmp_path, "granite_docling", "folder-a")
    models.delete_models("granite_docling", tmp_path)
    assert not models.models_ready("granite_docling", tmp_path)
    assert not (tmp_path / "folder-a").exists()
    assert extra_models.read_snapshot("granite_docling", tmp_path) is None


def test_an_ocr_engine_description_round_trips(tmp_path: Path) -> None:
    """The Settings list and the converter read the engine key back."""
    write_snapshot(_model("ocr_easyocr", "EasyOCR"), "easyocr", 153, tmp_path)
    entry = read_snapshot("ocr_easyocr", tmp_path)
    assert entry is not None
    assert (entry["engine"], entry["size_mb"]) == ("easyocr", 153)


def test_an_ocr_engine_is_downloaded_by_its_own_module(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Never ask the page-model downloader for it, and never touch Hugging Face."""
    seen: list[str] = []
    monkeypatch.setattr(
        extra_models, "download_ocr_engine", lambda engine, root: seen.append(engine) or "EasyOcr"
    )
    write_snapshot(_model("ocr_easyocr", "EasyOCR"), "easyocr", 153, tmp_path)
    assert download_extra("ocr_easyocr", tmp_path) == "EasyOcr"
    assert seen == ["easyocr"]


def test_deleting_an_ocr_engine_leaves_the_fast_models_files(tmp_path: Path) -> None:
    """The larger RapidOCR has a folder of its own, next to the Fast model's."""
    (tmp_path / "RapidOcr").mkdir()
    (tmp_path / "RapidOcr" / "PP-OCRv6_det_small.onnx").write_text("x", encoding="utf-8")
    _install(tmp_path, "ocr_rapidocr_medium", "RapidOcr-medium", engine="rapidocr_medium")
    delete_extra("ocr_rapidocr_medium", tmp_path)
    assert (tmp_path / "RapidOcr" / "PP-OCRv6_det_small.onnx").is_file()
    assert not (tmp_path / "RapidOcr-medium").exists()


def test_only_an_ocr_engine_uses_the_fast_model(tmp_path: Path) -> None:
    """A text reader keeps Fast's layout and table models; a page model brings its own."""
    write_snapshot(_model("ocr_easyocr", "EasyOCR"), "easyocr", 153, tmp_path)
    write_snapshot(_model(), "transformers", 500, tmp_path)
    assert extra_models.uses_fast("ocr_easyocr", tmp_path) is True
    assert extra_models.uses_fast("granite_docling", tmp_path) is False
    assert extra_models.uses_fast("missing", tmp_path) is False
