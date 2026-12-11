"""The chain that puts a new version number on the screen of a person who reinstalls the app.

pyproject.toml holds the number. The build reads it into the package metadata, PyInstaller
copies that metadata into the app, the app reads it back for Settings, and the Windows installer
must not leave the old metadata beside the new one.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

from unscan import __version__

ROOT = Path(__file__).resolve().parents[1]


def _project_version() -> str:
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"][
        "version"
    ]


def test_the_app_shows_the_version_of_the_project() -> None:
    assert __version__ == _project_version()


def test_the_release_has_notes_in_the_changelog() -> None:
    # The release job takes its text from this section and stops without it.
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.search(rf"^## {re.escape(_project_version())} ", changelog, re.MULTILINE)


def test_the_bundle_carries_the_metadata_the_version_is_read_from() -> None:
    spec = (ROOT / "packaging" / "app.spec").read_text(encoding="utf-8")
    assert re.search(
        r'for distribution in \(.*?"unscan",.*?\):\s+datas \+= copy_metadata', spec, re.S
    )


def test_an_update_removes_the_old_libraries_first() -> None:
    # Without it the old .dist-info folder stays beside the new one and the old number is read.
    script = (ROOT / "packaging" / "windows.iss").read_text(encoding="utf-8")
    section = script.split("[InstallDelete]", 1)[1].split("\n[", 1)[0]
    assert r"{app}\_internal" in section
    assert "filesandordirs" in section
