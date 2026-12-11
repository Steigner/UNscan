"""Test where the app stores files on supported platforms."""

import sys
from pathlib import Path

import pytest

from unscan import APP_NAME, __version__, settings
from unscan.settings import (
    AppDirs,
    Settings,
    app_dirs,
    ensure_dirs,
    load_settings,
    migrate_app_dirs,
    save_settings,
)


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


@pytest.mark.parametrize("platform", ["win32", "darwin"])
def test_app_dirs_migrate_old_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, platform: str
) -> None:
    monkeypatch.delenv("UNSCAN_HOME", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    with monkeypatch.context() as patch:
        patch.setattr(sys, "platform", platform)
        dirs = app_dirs()
    files = (
        dirs.config / "settings.json",
        dirs.models / "hare.ready",
        dirs.logs / "unscan.log",
    )
    for path in files:
        old = tmp_path / Path(
            *(part if part != APP_NAME else "Unscan" for part in path.relative_to(tmp_path).parts)
        )
        old.parent.mkdir(parents=True, exist_ok=True)
        old.write_text('{"language": "cs"}', encoding="utf-8")

    # Give Windows CI the same case-sensitive existence check as Linux and case-sensitive APFS.
    exists = Path.exists

    def exact_exists(path: Path, *, follow_symlinks: bool = True) -> bool:
        if path.name == APP_NAME and path.parent.is_dir():
            return any(entry.name == path.name for entry in path.parent.iterdir())
        return exists(path, follow_symlinks=follow_symlinks)

    with monkeypatch.context() as patch:
        patch.setattr(sys, "platform", platform)
        patch.setattr(Path, "exists", exact_exists)
        migrate_app_dirs()
        migrate_app_dirs()
        assert load_settings().language == "cs"
    assert all(path.is_file() for path in files)
    assert not any(folder.name == "Unscan" for folder in tmp_path.rglob("*"))


def test_linux_keeps_its_original_lowercase_location(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("UNSCAN_HOME", raising=False)
    root = tmp_path / ".local" / "share" / "unscan"
    with monkeypatch.context() as patch:
        patch.setattr(sys, "platform", "linux")
        patch.setattr(Path, "home", lambda: tmp_path)
        assert app_dirs() == AppDirs(root / "config", root / "models", root / "logs")
        save_settings(Settings(language="cs"))
        migrate_app_dirs()
        assert load_settings().language == "cs"


def test_app_dir_migration_skips_home_override(monkeypatch: pytest.MonkeyPatch) -> None:
    def unexpected() -> None:
        pytest.fail("Migration must skip directory discovery when UNSCAN_HOME is set")

    monkeypatch.setenv("UNSCAN_HOME", "")
    monkeypatch.setattr(settings, "app_dirs", unexpected)
    migrate_app_dirs()


def test_app_dir_migration_preserves_existing_directory_and_logs_rename_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.delenv("UNSCAN_HOME", raising=False)
    # Distinct spellings let both paths exist on case-insensitive test filesystems.
    monkeypatch.setattr(settings, "APP_NAME", "UNscan-new")
    config = tmp_path / "config" / "UNscan-new"
    logs = tmp_path / "logs" / "UNscan-new"
    monkeypatch.setattr(settings, "app_dirs", lambda: AppDirs(config, config / "models", logs))
    config.mkdir(parents=True)
    old_config = config.with_name("Unscan")
    old_logs = logs.with_name("Unscan")
    old_config.mkdir()
    old_logs.mkdir(parents=True)

    def denied(path: Path, target: Path) -> None:
        assert path == old_logs and target == logs
        raise PermissionError("locked")

    monkeypatch.setattr(Path, "rename", denied)
    migrate_app_dirs()
    assert config.is_dir() and old_config.is_dir() and old_logs.is_dir()
    assert "Could not migrate" in caplog.text and "locked" in caplog.text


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
