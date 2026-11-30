"""Test where the app stores files on supported platforms."""

import sys
from pathlib import Path

import pytest

from unscan import APP_NAME, __version__
from unscan.settings import AppDirs, app_dirs, ensure_dirs


def test_env_override(app_home: Path) -> None:
    """Use the override for all three paths without creating directories."""
    assert app_dirs() == AppDirs(
        config=app_home / "config",
        models=app_home / "models",
        logs=app_home / "logs",
    )
    assert not app_home.exists()


def test_windows_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep config in Roaming and models and logs in Local."""
    roaming = tmp_path / "Roaming"
    local = tmp_path / "Local"
    monkeypatch.delenv("UNSCAN_HOME", raising=False)
    monkeypatch.setenv("APPDATA", str(roaming))
    monkeypatch.setenv("LOCALAPPDATA", str(local))
    with monkeypatch.context() as patch:
        patch.setattr(sys, "platform", "win32")
        dirs = app_dirs()

    assert dirs == AppDirs(
        config=roaming / APP_NAME,
        models=local / APP_NAME / "models",
        logs=local / APP_NAME / "logs",
    )


def test_windows_paths_do_not_need_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Use APPDATA and LOCALAPPDATA even when no home directory can be resolved."""
    monkeypatch.delenv("UNSCAN_HOME", raising=False)
    for name in ("USERPROFILE", "HOMEDRIVE", "HOMEPATH", "HOME"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    with monkeypatch.context() as patch:
        patch.setattr(sys, "platform", "win32")
        dirs = app_dirs()

    assert dirs.config == tmp_path / "Roaming" / APP_NAME
    assert dirs.models == tmp_path / "Local" / APP_NAME / "models"


def test_macos_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Use the user's macOS Application Support and Logs directories."""
    monkeypatch.delenv("UNSCAN_HOME", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    with monkeypatch.context() as patch:
        patch.setattr(sys, "platform", "darwin")
        dirs = app_dirs()

    library = tmp_path / "Library"
    config = library / "Application Support" / APP_NAME
    assert dirs == AppDirs(
        config=config,
        models=config / "models",
        logs=library / "Logs" / APP_NAME,
    )


def test_ensure_dirs_creates_folders(app_home: Path) -> None:
    """Create missing directories, including their parent, on demand."""
    dirs = app_dirs()

    ensure_dirs(dirs)
    ensure_dirs(dirs)

    assert dirs.config.is_dir()
    assert dirs.models.is_dir()
    assert dirs.logs.is_dir()


def test_version_is_text() -> None:
    """Expose a nonempty textual version."""
    assert isinstance(__version__, str)
    assert __version__
