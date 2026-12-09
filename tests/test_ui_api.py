"""Test the bridge between the web page and Python without opening a window."""

import json
from pathlib import Path

import pytest
from PIL import Image

from unscan import ui_api, ui_models
from unscan.extra_models import read_snapshot
from unscan.settings import ICONS, LANGUAGES, Settings, app_dirs, load_settings
from unscan.ui_api import Api


class FakeWindow:
    """Records what the API asks the window to do."""

    def __init__(self) -> None:
        self.dialog_answer: list[str] | None = None
        self.dialogs: list[tuple[object, dict]] = []
        self.scripts: list[str] = []

    def create_file_dialog(self, kind: object, **options: object) -> list[str] | None:
        self.dialogs.append((kind, options))
        return self.dialog_answer

    def evaluate_js(self, script: str) -> None:
        self.scripts.append(script)


@pytest.fixture
def window(monkeypatch: pytest.MonkeyPatch) -> FakeWindow:
    """Give every Api the same fake window."""
    fake = FakeWindow()
    monkeypatch.setattr(Api, "_window", staticmethod(lambda: fake))
    monkeypatch.setattr(Api, "_bind_drop", lambda self: None)
    return fake


@pytest.fixture
def png(tmp_path: Path) -> Path:
    """A small supported input."""
    path = tmp_path / "in" / "Scan 1.png"
    path.parent.mkdir()
    Image.new("RGB", (40, 30), "white").save(path)
    return path


def test_bootstrap_has_everything_for_the_first_screen(app_home: Path, window: FakeWindow) -> None:
    """Send texts, languages, settings and the model list in one call."""
    boot = Api(Settings(language="cs")).bootstrap()
    assert boot["language"] == "cs" and boot["texts"]["main.title"] == "Převést dokument"
    assert list(boot["languages"].items()) == list(LANGUAGES.items())
    assert boot["settings"] == {
        "model": "hare",
        "output_format": "docx",
        "auto_update": False,
        "online_catalog": False,
        "theme": "system",
    }
    assert set(boot["models"]) == {"hare", "turtle"}
    assert boot["paste"] in {"Ctrl+V", "⌘V"} and boot["folder"]
    assert boot["support_embed"].startswith("https://ko-fi.com/")


@pytest.mark.parametrize(
    ("language", "title"),
    [("de", "Dokument umwandeln"), ("pt-BR", "Converter um documento"), ("zh-CN", "转换文档")],
)
def test_language_and_options_are_saved(app_home: Path, language: str, title: str) -> None:
    """Persist what the user picks and refuse anything else."""
    api = Api(Settings())
    assert api.set_language(language)["texts"]["main.title"] == title
    assert api.set_language("xx")["error"] == "error.generic"
    assert api.set_option("model", "turtle") == {}
    assert api.set_option("output_format", "preview") == {}
    assert api.set_option("output_format", "md") == {}
    assert api.set_option("auto_update", True) == {}
    assert api.set_option("online_catalog", True) == {}
    assert api.set_option("theme", "dark") == {}
    assert load_settings() == Settings(
        "turtle", language, "md", True, online_catalog=True, theme="dark"
    )
    for name, value in (
        ("model", "rocket"),
        ("output_format", "pdf"),
        ("theme", "blue"),
        ("online_catalog", 1),
        ("auto_update", 0),
    ):
        assert api.set_option(name, value)["error"] == "error.generic"


def test_a_setting_that_cannot_be_saved_keeps_its_old_value(
    app_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Report the failure and leave the old choice, so the switch and the bridge agree."""
    api = Api(Settings(online_catalog=True))
    saved = []

    def save(settings: Settings) -> None:
        assert api._settings_lock.locked()  # no other bridge thread can save an older copy
        saved.append(settings.online_catalog)

    monkeypatch.setattr(ui_api, "save_settings", save)
    assert api.set_option("online_catalog", False) == {}
    assert saved == [False]

    def broken(settings: Settings) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(ui_api, "save_settings", broken)
    assert api.set_option("online_catalog", True)["error"] == "settings.save_failed"
    assert api.set_language("cs")["error"] == "settings.save_failed"
    assert api._settings.online_catalog is False and api._settings.language == "en"


def test_choosing_a_file_describes_it_and_plans_the_output(
    app_home: Path, window: FakeWindow, png: Path
) -> None:
    """Offer the file's folder and a free name next to it."""
    (png.parent / "Scan 1.docx").touch()
    window.dialog_answer = [str(png)]
    result = Api(Settings()).choose_file()
    assert result["file"]["name"] == "Scan 1.png" and result["file"]["width"] == 40
    assert result["folder"] == str(png.parent) and result["name"] == "Scan 1 (2).docx"
    assert result["stem"] == "Scan 1" and result["renamed"] is True


def test_cancelled_dialog_changes_nothing(app_home: Path, window: FakeWindow) -> None:
    """Report a cancel, not an error."""
    assert Api(Settings()).choose_file() == {"cancelled": True}
    assert Api(Settings()).choose_folder() == {"cancelled": True}


def test_unsupported_and_broken_files_are_refused(
    app_home: Path, window: FakeWindow, tmp_path: Path
) -> None:
    """Answer with text keys the page can translate."""
    api = Api(Settings())
    text = tmp_path / "note.txt"
    text.write_text("x")
    window.dialog_answer = [str(text)]
    assert api.choose_file()["error"] == "error.unsupported"
    broken = tmp_path / "broken.png"
    broken.write_bytes(b"nope")
    window.dialog_answer = [str(broken)]
    assert api.choose_file()["error"] == "error.unreadable"


def test_pasted_images_go_to_documents(
    app_home: Path, window: FakeWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A clipboard image has no folder of its own."""
    monkeypatch.setattr(ui_api.ImageGrab, "grabclipboard", lambda: Image.new("RGB", (9, 9)))
    monkeypatch.setattr(ui_api, "documents_folder", lambda: Path("DOCS"))
    result = Api(Settings(language="en")).paste_image()
    assert result["file"]["pasted"] is True and result["folder"] == "DOCS"
    assert result["name"].startswith("Pasted screenshot") and result["name"].endswith(".docx")


@pytest.mark.parametrize(
    ("clipboard", "key"),
    [(None, "error.clipboard_empty"), (["C:/a.txt"], "error.unsupported")],
)
def test_clipboard_without_usable_content(
    app_home: Path, window: FakeWindow, monkeypatch: pytest.MonkeyPatch, clipboard: object, key: str
) -> None:
    """Explain what is wrong."""
    monkeypatch.setattr(ui_api.ImageGrab, "grabclipboard", lambda: clipboard)
    assert Api(Settings()).paste_image()["error"] == key


@pytest.mark.parametrize("problem", [OSError("busy"), NotImplementedError("wl-paste or xclip")])
def test_an_unreadable_clipboard_counts_as_empty(
    app_home: Path, window: FakeWindow, monkeypatch: pytest.MonkeyPatch, problem: Exception
) -> None:
    """Linux without wl-paste or xclip cannot read the clipboard; say it is empty, do not fail."""

    def grab() -> None:
        raise problem

    monkeypatch.setattr(ui_api.ImageGrab, "grabclipboard", grab)
    assert Api(Settings()).paste_image()["error"] == "error.clipboard_empty"


def test_changing_the_folder_and_format_updates_the_plan(
    app_home: Path, window: FakeWindow, png: Path, tmp_path: Path
) -> None:
    """Remember a chosen folder for the session."""
    api = Api(Settings())
    window.dialog_answer = [str(png)]
    api.choose_file()
    target = tmp_path / "elsewhere"
    window.dialog_answer = [str(target)]
    assert api.choose_folder() == {
        "folder": str(target),
        "stem": "Scan 1",
        "name": "Scan 1.docx",
        "renamed": False,
    }
    assert api.plan("xlsx")["name"] == "Scan 1.xlsx"
    assert api.plan("xlsx")["folder"] == str(target)
    assert api.plan("pdf")["error"] == "error.generic"


def test_the_user_can_name_the_output_file(app_home: Path, window: FakeWindow, png: Path) -> None:
    """Use the typed name, keep its dots, drop a typed extension and never overwrite a file."""
    api = Api(Settings())
    window.dialog_answer = [str(png)]
    api.choose_file()
    assert api.plan("docx", "Invoice 12.5")["name"] == "Invoice 12.5.docx"
    assert api.plan("docx", "Report.DOCX")["stem"] == "Report"
    assert api.plan("md", "Report.docx")["name"] == "Report.docx.md"  # not the md extension
    assert api.plan("txt", "a/b:c")["stem"] == "a b c"
    assert api.plan("docx", "   ")["name"] == "Scan 1.docx"  # an empty name means the default
    (png.parent / "Report.docx").touch()
    assert api.plan("docx", "Report") == {
        "folder": str(png.parent),
        "stem": "Report",
        "name": "Report (2).docx",
        "renamed": True,
    }


def test_the_preview_plans_no_file(app_home: Path, window: FakeWindow, png: Path) -> None:
    """Nothing is saved for the preview, so there is no file name to plan."""
    api = Api(Settings())
    window.dialog_answer = [str(png)]
    api.choose_file()
    assert api.plan("preview", "x") == {
        "folder": str(png.parent),
        "stem": "x",
        "name": "",
        "renamed": False,
    }
    assert api.save_as("preview")["error"] == "error.generic"  # it is not a file format


def test_start_convert_checks_before_it_starts(
    app_home: Path, window: FakeWindow, png: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Refuse without a file, with missing models and with bad arguments."""
    api = Api(Settings())
    assert api.start_convert("hare", "docx")["error"] == "error.unreadable"
    window.dialog_answer = [str(png)]
    api.choose_file()
    assert api.start_convert("hare", "docx")["error"] == "error.models_missing"
    assert api.start_convert("rocket", "docx")["error"] == "error.generic"
    started = []
    monkeypatch.setattr(ui_api, "models_ready", lambda speed: True)
    monkeypatch.setattr(api._workflow, "start", started.append)
    assert api.start_convert("turtle", "md") == {}
    job = started[0]
    assert (job.model, job.output_format, job.folder, job.stem) == (
        "turtle",
        "md",
        png.parent,
        "Scan 1",
    )
    assert api.start_convert("turtle", "preview", "My text") == {}
    assert (started[1].output_format, started[1].stem) == ("preview", "My text")


def test_models_cannot_be_deleted_while_converting(
    app_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Protect a model that a running conversion reads."""
    api = Api(Settings())
    monkeypatch.setattr(type(api._workflow), "busy", property(lambda self: True))
    assert api.delete_model("hare")["error"] == "models.busy"
    assert api.delete_model("rocket")["error"] == "error.generic"


def test_saving_without_a_result_is_an_error(app_home: Path) -> None:
    """Do not crash when the page asks too early."""
    api = Api(Settings())
    assert api.save_as("md")["error"] == "error.save_failed"
    assert api.save_as("pdf")["error"] == "error.generic"
    assert api.open_saved()["error"] == "error.open_failed"


def test_only_known_links_open(monkeypatch: pytest.MonkeyPatch) -> None:
    """The page names a link; it never sends an address."""
    opened: list[str] = []
    monkeypatch.setattr(ui_api.webbrowser, "open", opened.append)
    api = Api(Settings())
    api.open_link("support")
    api.open_link("release")
    api.open_link("https://evil.example")
    assert opened == [ui_api.SUPPORT_URL, ui_api.RELEASES_PAGE]


def test_update_check_maps_results(monkeypatch: pytest.MonkeyPatch) -> None:
    """Translate the check into three states for the page."""
    api = Api(Settings())
    monkeypatch.setattr(ui_api, "check_for_update", lambda current: None)
    assert api.check_update() == {"state": "latest"}

    def fail(current: str) -> None:
        raise OSError("offline")

    monkeypatch.setattr(ui_api, "check_for_update", fail)
    assert api.check_update() == {"state": "failed"}


def test_dropped_files_are_accepted_and_pushed_to_the_page(
    app_home: Path, window: FakeWindow, png: Path
) -> None:
    """Read the path pywebview adds to the DOM drop event."""
    api = Api(Settings())
    api._on_drop({"dataTransfer": {"files": [{"name": png.name, "pywebviewFullPath": str(png)}]}})
    script = window.scripts[0]
    assert script.startswith("window.OTG && OTG.onFileChosen(")
    payload = json.loads(script.removeprefix("window.OTG && OTG.onFileChosen(").removesuffix(")"))
    assert payload["file"]["name"] == "Scan 1.png"

    api._on_drop({"dataTransfer": {"files": [{"name": "a.txt", "pywebviewFullPath": "C:/a.txt"}]}})
    assert '"error": "error.unsupported"' in window.scripts[1]
    api._on_drop({"dataTransfer": {"files": []}})
    assert len(window.scripts) == 2


def _catalog(monkeypatch: pytest.MonkeyPatch, *ids: str) -> list[bool]:
    """Make the page's catalogue a short list of plain models that can run everywhere."""
    from unscan.catalog import CatalogModel, parse_catalog

    entries = [
        {
            "id": model_id,
            "kind": "vlm_page",
            "name": model_id.title(),
            "params": "258M",
            "output": "DocTags",
            "engines": {"transformers": True},
            "in_docling": True,
            "repos": {"transformers": "acme/" + model_id},
            "remote_code": {},
            "size_mb": {"transformers": 500},
            "license": "mit",
            "fit": "light",
            "note": "Note.",
            "notes": {"cs": "Malý model."},
        }
        for model_id in ids
    ]
    calls: list[bool] = []

    def load(online: bool) -> list[CatalogModel]:
        calls.append(online)
        return parse_catalog({"schema": 1, "models": entries}) if online else []

    monkeypatch.setattr(ui_models, "load_catalog", load)
    monkeypatch.setattr("unscan.catalog.sys.platform", "win32")
    return calls


def test_the_catalogue_lists_models_only_after_opt_in(
    app_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Offer extra models after the user turns on the website list."""
    calls = _catalog(monkeypatch, "tiny_ocr", "other_ocr")
    api = Api(Settings())
    assert api.catalog() == {"models": []}
    assert api.set_option("online_catalog", True) == {}
    result = api.catalog()
    assert set(result) == {"models"}
    assert [row["id"] for row in result["models"]] == ["other_ocr", "tiny_ocr"]
    assert result["models"][0]["available"] is True and result["models"][0]["size_mb"] == 500
    assert calls == [False, True]


@pytest.mark.parametrize("error", [OSError, ValueError])
def test_the_catalogue_reports_load_errors(
    app_home: Path, monkeypatch: pytest.MonkeyPatch, error: type[Exception]
) -> None:
    """Show the same error for a failed website request or invalid list."""

    def broken(online: bool) -> object:
        assert online
        raise error("bad catalogue")

    monkeypatch.setattr(ui_models, "load_catalog", broken)
    assert Api(Settings(online_catalog=True)).catalog()["error"] == "catalog.failed"


def test_the_catalogue_uses_the_interface_language(
    app_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show the Czech note through the bridge when the interface language is Czech."""
    _catalog(monkeypatch, "tiny_ocr")
    entry = Api(Settings(language="cs", online_catalog=True)).catalog()["models"][0]
    assert (entry["note"], entry["note_lang"]) == ("Malý model.", "cs")


def test_only_models_from_the_shown_list_can_be_downloaded(
    app_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Store the description and start the child for a listed model, refuse anything else."""
    started: list[str] = []
    monkeypatch.setattr(ui_api.ModelManager, "start", lambda self, model: started.append(model))
    _catalog(monkeypatch, "tiny_ocr")
    api = Api(Settings())
    assert api.download_model("tiny_ocr")["error"] == "error.generic"  # the list was never shown
    assert api.set_option("online_catalog", True) == {}
    api.catalog()
    assert api.download_model("tiny_ocr") == {}
    assert api.download_model("not_listed")["error"] == "error.generic"
    assert api.download_model("../x")["error"] == "error.generic"
    assert started == ["tiny_ocr"]
    assert read_snapshot("tiny_ocr", app_dirs().models)["engine"] == "transformers"


def _install_extra(model_id: str = "tiny_ocr") -> None:
    root = app_dirs().models
    root.mkdir(parents=True, exist_ok=True)
    (root / f"{model_id}.json").write_text(
        json.dumps({"id": model_id, "engine": "transformers", "size_mb": 500, "name": "Tiny"}),
        encoding="utf-8",
    )
    (root / f"{model_id}.ready").write_text("acme--tiny", encoding="utf-8")
    (root / "acme--tiny").mkdir()


def test_an_installed_extra_model_can_be_chosen_named_and_deleted(app_home: Path) -> None:
    """Follow one added model through the API."""
    _install_extra()
    api = Api(Settings())
    assert api.set_option("model", "tiny_ocr") == {}
    assert api.set_model_label("tiny_ocr", "  Moje  ", ICONS[2]) == {
        "labels": {"tiny_ocr": {"name": "Moje", "icon": ICONS[2]}}
    }
    assert load_settings().model_labels == {"tiny_ocr": {"name": "Moje", "icon": ICONS[2]}}
    assert api.set_model_label("tiny_ocr", "", "") == {"labels": {}}
    assert api.set_model_label("ghost", "x", "")["error"] == "error.generic"

    api.set_model_label("tiny_ocr", "Moje", "")
    result = api.delete_model("tiny_ocr")
    assert result["labels"] == {} and "tiny_ocr" not in result["models"]
    assert not (app_dirs().models / "acme--tiny").exists()
    assert api.set_option("model", "tiny_ocr")["error"] == "error.generic"


def test_names_and_deletions_save_under_the_settings_lock(
    app_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A slower save of a name must never write an older online switch over a newer choice."""
    _install_extra()
    api = Api(Settings())
    held: list[bool] = []

    def save(settings: Settings) -> None:
        held.append(api._settings_lock.locked())

    monkeypatch.setattr(ui_models, "save_settings", save)
    api.set_model_label("tiny_ocr", "Moje", "")
    api.delete_model("tiny_ocr")
    assert held == [True, True]


def test_bootstrap_falls_back_to_the_fast_model_when_the_chosen_one_is_gone(
    app_home: Path, window: FakeWindow
) -> None:
    """A model deleted outside the app must not leave the page without a model."""
    boot = Api(Settings(model="tiny_ocr")).bootstrap()
    assert boot["settings"]["model"] == "hare"
    assert boot["labels"] == {} and len(boot["icons"]) == 24
    _install_extra()
    boot = Api(Settings(model="tiny_ocr")).bootstrap()
    assert boot["settings"]["model"] == "tiny_ocr"
    assert (
        boot["models"]["tiny_ocr"]["installed"] is True
        and boot["models"]["tiny_ocr"]["builtin"] is False
    )
