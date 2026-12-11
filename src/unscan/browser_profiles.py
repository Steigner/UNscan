"""Keep the website data of the built-in browser: one folder for each site it was opened for.

A folder holds that site's cookies and storage, so deleting it signs the user out. On macOS all
web views share one data store (see ui_browser); there the folder only records the site.
This module must not import any user-interface library.
"""

from __future__ import annotations

import re
import shutil
import time
from pathlib import Path
from urllib.parse import urlsplit

from .links import is_web_url
from .settings import app_dirs

# A host name, or an IP address with ":" written as "_": safe as one folder name.
_SITE = re.compile(r"[a-z0-9_-]+(\.[a-z0-9_-]+)*")
_DELETE_TRIES = 10
# Windows cannot create a folder named like one of its devices, also not before the first dot.
_DEVICE = re.compile(r"(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?", re.IGNORECASE)


def site_of(url: str) -> str:
    """Name the site of a web address: ``example.org`` for ``https://www.example.org/page``.

    Returns:
        The host in ASCII without a leading "www.", or an empty string for anything else,
        also for a name Windows keeps for its devices (``nul``, ``com1``).
    """
    if not is_web_url(url):
        return ""
    try:
        host = (urlsplit(url).hostname or "").rstrip(".").encode("idna").decode("ascii")
    except UnicodeError:
        return ""
    site = host.lower().replace(":", "_").removeprefix("www.")
    return site if _SITE.fullmatch(site) and not _DEVICE.fullmatch(site) else ""


def profiles_dir() -> Path:
    """Return the folder of all profiles, in the same local app data folder as the models."""
    return app_dirs().models.parent / "browser"


def profile_dir(site: str) -> Path:
    """Return the folder for one site named by ``site_of``; it is not created."""
    return profiles_dir() / site


def list_sites() -> list[str]:
    """Return the sites the browser keeps data for, in alphabetical order."""
    try:
        folders = list(profiles_dir().iterdir())
    except OSError:
        return []
    return sorted(path.name for path in folders if path.is_dir() and _SITE.fullmatch(path.name))


def forget(site: str) -> None:
    """Delete everything the browser keeps for a site; an unknown site is ignored.

    Raises:
        OSError: The files are still in use or cannot be deleted.
    """
    # Only a listed name is deleted, so nothing outside the profiles folder can be reached.
    if site not in list_sites():
        return
    for attempt in range(1, _DELETE_TRIES + 1):
        try:
            shutil.rmtree(profile_dir(site))
            return
        except FileNotFoundError:
            return
        except OSError:
            if attempt == _DELETE_TRIES:
                raise
            time.sleep(0.3)  # the browser engine lets go of its files shortly after it closes
