"""Test the opt-in update check without touching the network."""

import json
from urllib.error import HTTPError, URLError

import pytest

from unscan.updates import RELEASES_PAGE, check_for_update, parse_version


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("v1.2.3", (1, 2, 3)),
        ("0.1.0", (0, 1, 0)),
        (" v2 ", (2,)),
        ("1.0.0-rc1", (1, 0, 0)),
        ("x", ()),
    ],
)
def test_parse_version(text: str, expected: tuple[int, ...]) -> None:
    """Read the leading numbers of a tag."""
    assert parse_version(text) == expected


def _release(tag: str) -> bytes:
    return json.dumps({"tag_name": tag}).encode()


def test_newer_release_is_reported() -> None:
    """Offer the download page of a newer version."""
    release = check_for_update("0.1.0", lambda url: _release("v0.2.0"))
    assert release is not None
    assert (release.version, release.url) == ("0.2.0", RELEASES_PAGE)


@pytest.mark.parametrize("tag", ["v0.1.0", "v0.0.9", "0.1"])
def test_same_or_older_release_is_ignored(tag: str) -> None:
    """Say nothing when the app is current."""
    assert check_for_update("0.1.0", lambda url: _release(tag)) is None


def test_only_the_github_api_is_asked() -> None:
    """Request one fixed HTTPS address."""
    seen: list[str] = []

    def fetch(url: str) -> bytes:
        seen.append(url)
        return _release("v0.1.0")

    check_for_update("0.1.0", fetch)
    assert seen == ["https://api.github.com/repos/Steigner/OCR-TextGrab/releases/latest"]


@pytest.mark.parametrize("code", [403, 404, 500])
def test_http_errors_are_failures(code: int) -> None:
    """Report every HTTP error, also the 404 GitHub sends until the first release exists."""

    def refused(url: str) -> bytes:
        raise HTTPError("https://api.github.com", code, "reply", {}, None)  # type: ignore[arg-type]

    with pytest.raises(OSError):
        check_for_update("0.1.0", refused)


def test_network_and_format_errors_propagate() -> None:
    """Let the caller turn them into one friendly message."""

    def offline(url: str) -> bytes:
        raise URLError("no network")

    with pytest.raises(OSError):
        check_for_update("0.1.0", offline)
    with pytest.raises(ValueError):
        check_for_update("0.1.0", lambda url: b"<html>")
    with pytest.raises(ValueError):
        check_for_update("0.1.0", lambda url: _release("nightly"))
