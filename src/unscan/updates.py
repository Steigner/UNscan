"""Look for a newer release on GitHub, only when the user switched update checks on.

This is the only network use besides model downloads. It sends nothing but an anonymous
request for the latest release and never downloads or installs anything. It must not import
any user-interface library.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from urllib.request import Request, urlopen

from .tls import tls_context

RELEASES_API = "https://api.github.com/repos/Steigner/UNscan/releases/latest"
RELEASES_PAGE = "https://github.com/Steigner/UNscan/releases/latest"
_TIMEOUT_SECONDS = 8


@dataclass(frozen=True)
class Release:
    """The newest published version."""

    version: str
    url: str


def parse_version(text: str) -> tuple[int, ...]:
    """Turn ``v1.2.3`` into ``(1, 2, 3)``; anything unreadable gives an empty tuple."""
    match = re.match(r"v?(\d+(?:\.\d+)*)", text.strip())
    return tuple(int(part) for part in match.group(1).split(".")) if match else ()


def _fetch(url: str) -> bytes:
    request = Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "app"})
    with urlopen(request, timeout=_TIMEOUT_SECONDS, context=tls_context()) as response:  # noqa: S310
        return response.read()


def check_for_update(current: str, fetch: Callable[[str], bytes] = _fetch) -> Release | None:
    """Ask GitHub for the latest release.

    Args:
        current: The running version, for example ``0.1.0``.
        fetch: Function returning the response body of a URL; replaced in tests.

    Returns:
        The newer release, or None when this version is the newest.

    Raises:
        OSError: The request failed (no connection, timeout, HTTP error such as the 404 GitHub
            sends while no release is published).
        ValueError: The answer is not a release description.
    """
    data = json.loads(fetch(RELEASES_API))
    latest = parse_version(str(data.get("tag_name", "")))
    if not latest:
        raise ValueError("release without a version")
    if latest > parse_version(current):
        return Release(".".join(map(str, latest)), RELEASES_PAGE)
    return None
