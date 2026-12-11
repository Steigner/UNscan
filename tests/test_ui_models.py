"""Test the bridge methods for the options of the Fast model."""

from pathlib import Path

import pytest
from conftest import FakeWindow

from unscan import fast_options, ui_api
from unscan.settings import Settings, app_dirs, load_settings
from unscan.ui_api import Api


def _ready(*markers: str) -> None:
    root = app_dirs().models
    root.mkdir(parents=True, exist_ok=True)
    for marker in markers:
        (root / f"{marker}.ready").write_text("", encoding="utf-8")
        if addon := fast_options.addon_of(marker):
            folder = root / fast_options._FOLDERS[addon]
            folder.mkdir(exist_ok=True)
            for name in fast_options._EXPECTED[addon]:
                (folder / name).touch()


@pytest.fixture(autouse=True)
def _no_mac(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test as on Windows: macOS Vision is not offered."""
    monkeypatch.setattr(fast_options.sys, "platform", "win32")


def test_only_options_that_can_run_here_are_accepted(app_home: Path) -> None:
    _ready("hare", "fast_easyocr")
    api = Api(Settings())
    result = api.set_fast_option("fast_reader", "easyocr")
    assert result["fast"] == {"reader": "easyocr", "tables": "accurate", "formulas": False}
    assert result["readers"] == ["rapidocr_small", "rapidocr_medium", "easyocr"]
    assert result["addons"]["easyocr"]["installed"] is True
    assert api.set_fast_option("fast_tables", "fast")["fast"]["tables"] == "fast"
    for name, value in (
        ("fast_reader", "rapidocr_medium"),  # not downloaded
        ("fast_reader", "macos_vision"),  # not a Mac
        ("fast_reader", "tesseract"),
        ("fast_tables", "tableformer_v2"),  # left out of this app
        ("fast_formulas", True),
        ("fast_formulas", 1),
        ("model", "hare"),
    ):
        assert api.set_fast_option(name, value)["error"] == "error.generic", (name, value)
    assert load_settings().fast_options() == fast_options.FastOptions("easyocr", "fast")


def test_a_failed_save_keeps_the_old_choice(
    app_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(settings: Settings) -> None:
        raise OSError("disk full")

    monkeypatch.setattr("unscan.ui_models.save_settings", broken)
    api = Api(Settings())
    assert api.set_fast_option("fast_tables", "fast")["error"] == "settings.save_failed"
    assert api._settings.fast_tables == "accurate"


def test_an_option_whose_files_are_gone_goes_back_to_its_default(app_home: Path) -> None:
    """A choice deleted outside the app must not stay on screen."""
    _ready("hare")
    api = Api(Settings(fast_reader="easyocr", fast_tables="fast", fast_formulas=True))
    assert api.fast_state()["fast"] == {
        "reader": "rapidocr_small",
        "tables": "fast",
        "formulas": False,
    }
    assert load_settings().fast_options() == fast_options.FastOptions(tables="fast")


def test_options_download_only_together_with_fast(
    app_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    started: list[str] = []
    monkeypatch.setattr(ui_api.ModelManager, "start", lambda self, model: started.append(model))
    api = Api(Settings())
    assert api.download_model("fast_codeformula")["error"] == "error.generic"
    _ready("hare")
    assert api.download_model("fast_codeformula") == {}
    assert api.download_model("fast_unknown")["error"] == "error.generic"
    assert started == ["fast_codeformula"]


def test_deleting_an_option_or_fast_puts_back_the_defaults(app_home: Path) -> None:
    _ready("hare", "fast_easyocr", "fast_codeformula")
    api = Api(Settings())
    api.set_fast_option("fast_reader", "easyocr")
    api.set_fast_option("fast_formulas", True)
    api.set_fast_option("fast_tables", "fast")

    result = api.delete_model("fast_easyocr")
    assert result["fast"] == {"reader": "rapidocr_small", "tables": "fast", "formulas": True}
    assert result["addons"]["easyocr"]["installed"] is False

    result = api.delete_model("hare")
    assert result["fast"] == {"reader": "rapidocr_small", "tables": "fast", "formulas": False}
    assert result["addons"]["codeformula"]["installed"] is False
    assert result["models"]["hare"]["installed"] is False
    assert api.delete_model("fast_unknown")["error"] == "error.generic"


def test_a_conversion_with_fast_takes_the_chosen_options(
    app_home: Path, monkeypatch: pytest.MonkeyPatch, window: FakeWindow, png: Path
) -> None:
    _ready("hare", "fast_easyocr")
    jobs: list[object] = []
    monkeypatch.setattr(ui_api.Workflow, "start", lambda self, job: jobs.append(job))
    api = Api(Settings())
    api.set_fast_option("fast_reader", "easyocr")
    window.dialog_answer = [str(png)]
    api.choose_file()
    assert api.start_convert("hare", "docx") == {}
    assert jobs[0].fast == fast_options.FastOptions(reader="easyocr")
