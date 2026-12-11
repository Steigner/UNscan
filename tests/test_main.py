"""Test command-line behavior without opening the desktop app."""

import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from unscan import __main__
from unscan.__main__ import main
from unscan.fast_options import FastOptions
from unscan.settings import Speed, app_dirs


@pytest.mark.parametrize("mode", ["window", "convert", "download"])
def test_main_migrates_before_dispatch(
    app_home: Path, monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    from unscan import ui_main

    calls = []

    def dispatch(*args: object) -> int:
        calls.append(mode)
        return 0

    arguments = {
        "window": [],
        "convert": ["--convert", "in.png", "out.docx"],
        "download": ["--download", "hare", "--status-file", str(app_home / "status.txt")],
    }
    monkeypatch.setattr(__main__, "migrate_app_dirs", lambda: calls.append("migration"))
    monkeypatch.setattr(ui_main, "run_app", dispatch)
    monkeypatch.setattr(__main__, "_convert", dispatch)
    monkeypatch.setattr(__main__, "_download", dispatch)
    assert main(arguments[mode]) == 0
    assert calls == ["migration", mode]


def test_main_usage_error_returns_2(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--convert", "input.png"]) == 2
    assert "usage:" in capsys.readouterr().err


@pytest.mark.parametrize("fails", [False, True])
def test_main_download_status_file(
    app_home: Path, monkeypatch: pytest.MonkeyPatch, fails: bool
) -> None:
    def download(speed: Speed, root: Path, report: Callable[[float | None], None]) -> None:
        assert speed == "hare"
        assert root == app_dirs().models == app_home / "models"
        report(None)
        report(0.5)
        if fails:
            raise OSError("Download failed\nConnection ended.")
        report(1.0)

    monkeypatch.setattr(__main__, "run_download", download)
    status = app_home.parent / "download status.txt"

    assert main(["--download", "hare", "--status-file", str(status)]) == int(fails)
    terminal = ["error Download failed Connection ended."] if fails else ["progress 1.0", "done"]
    assert status.read_text(encoding="utf-8").splitlines() == [
        "progress ?",
        "progress 0.5",
        *terminal,
    ]


def test_main_replaces_missing_std_streams(monkeypatch: pytest.MonkeyPatch) -> None:
    # A windowed PyInstaller app on Windows starts with sys.stdout and sys.stderr set to None.
    monkeypatch.setattr("sys.stdout", None)
    monkeypatch.setattr("sys.stderr", None)

    assert main(["--convert", "input.png"]) == 2
    assert sys.stdout is not None
    assert sys.stderr is not None
    sys.stderr.write("libraries such as tqdm may write here\n")


@pytest.mark.parametrize(
    "name", ["out.docx", "out.XLSX", "out.odt", "out.ods", "out.txt", "out.md"]
)
def test_main_accepts_every_output_format(name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    called: list[tuple[list[Path], Path]] = []
    monkeypatch.setattr(
        __main__, "_convert", lambda source, output, *_: called.append((source, output)) or 0
    )

    assert main(["--convert", "in.png", name]) == 0
    assert called == [([Path("in.png")], Path(name))]


def test_main_keeps_multiple_inputs_in_order(monkeypatch: pytest.MonkeyPatch) -> None:
    called = []
    monkeypatch.setattr(__main__, "_convert", lambda *args: called.append(args) or 0)
    address = "https://example.test/scan.pdf"
    assert main(["--convert", "scan.png", address, "another.pdf", "out.docx"]) == 0
    assert called[0][:2] == ([Path("scan.png"), address, Path("another.pdf")], Path("out.docx"))


def test_main_rejects_too_many_inputs(capsys: pytest.CaptureFixture[str]) -> None:
    inputs = [f"in{number}.png" for number in range(51)]
    assert main(["--convert", *inputs, "out.docx"]) == 2
    assert "--convert combines at most 50 inputs" in capsys.readouterr().err


def test_main_rejects_an_unknown_output_format(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--convert", "in.png", "out.pdf"]) == 2
    assert "output must end in .docx, .xlsx, .odt, .ods, .txt, or .md" in capsys.readouterr().err


def test_main_passes_the_options_of_the_fast_model(monkeypatch: pytest.MonkeyPatch) -> None:
    called: list[FastOptions] = []
    monkeypatch.setattr(
        __main__, "_convert", lambda source, output, speed, language, fast: called.append(fast) or 0
    )
    arguments = ["--convert", "in.png", "out.docx", "--reader", "easyocr", "--formulas"]
    assert main(arguments) == 0
    assert main(["--convert", "in.png", "out.docx"]) == 0
    assert called == [FastOptions(reader="easyocr", formulas=True), FastOptions()]


def test_main_download_takes_no_options_of_the_fast_model(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    status = tmp_path / "status.txt"
    assert main(["--download", "fast_easyocr", "--status-file", str(status), "--formulas"]) == 2
    assert "accepts no conversion options" in capsys.readouterr().err
