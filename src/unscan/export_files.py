"""Write converted documents to files and hand saved files to the operating system.

This module must not import any user-interface library.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from .settings import OutputFormat

if TYPE_CHECKING:
    from collections.abc import Callable

    from docling_core.types.doc import DoclingDocument

_INVALID_NAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_MAX_STEM = 120


def documents_folder() -> Path:
    """Return the user's Documents folder, the home for pasted images."""
    if sys.platform == "win32":
        from ctypes import create_unicode_buffer, windll

        buffer = create_unicode_buffer(260)
        if windll.shell32.SHGetFolderPathW(None, 5, None, 0, buffer) == 0:  # CSIDL_PERSONAL
            return Path(buffer.value)
    return Path.home() / "Documents"


def safe_stem(name: str, fallback: str, *, drop_extension: bool = True) -> str:
    """Turn a file name into a stem that every file system accepts.

    Args:
        name: Original file name or title; the extension is dropped.
        fallback: Stem to use when nothing usable is left.
        drop_extension: Keep this False for a name the user typed as a stem, where a dot is part
            of the name ("Invoice 12.5").

    Returns:
        A stem without reserved characters, trailing dots or spaces.
    """
    # splitext, not Path.stem: a name may hold "/" or "\\" and must not be read as a folder path
    text = os.path.splitext(name)[0] if drop_extension else name
    stem = _INVALID_NAME_CHARS.sub(" ", text).strip(" .")
    return " ".join(stem.split())[:_MAX_STEM].strip(" .") or fallback


def unique_path(folder: Path, stem: str, fmt: OutputFormat) -> Path:
    """Find a file name that does not overwrite anything: ``name``, ``name (2)``, ...

    Args:
        folder: Destination folder.
        stem: File name without extension.
        fmt: Output format, which selects the extension.

    Returns:
        A path that does not exist yet.
    """
    candidate = folder / f"{stem}.{fmt}"
    number = 2
    while candidate.exists():
        candidate = folder / f"{stem} ({number}).{fmt}"
        number += 1
    return candidate


def exporters() -> dict[OutputFormat, Callable[[DoclingDocument, Path], object]]:
    """Return the function that writes each output format.

    The writers are imported here, not at the top, because their libraries are slow to load.
    """
    from .export_docx import export_docx
    from .export_ods import export_ods
    from .export_odt import export_odt
    from .export_other import export_markdown, export_text, export_xlsx

    return {
        "docx": export_docx,
        "xlsx": export_xlsx,
        "odt": export_odt,
        "ods": export_ods,
        "txt": export_text,
        "md": export_markdown,
    }


def export_document(document: DoclingDocument, folder: Path, stem: str, fmt: OutputFormat) -> Path:
    """Save a document in one format without overwriting an existing file.

    Args:
        document: The converted document.
        folder: Destination folder; it is created when missing.
        stem: File name without extension.
        fmt: Output format.

    Returns:
        The path of the saved file.

    Raises:
        NoTablesError: Excel or ODS was requested but the document has no tables.
        ValueError: A table cell is too long for Excel.
        OSError: The file or folder cannot be written.
    """
    folder.mkdir(parents=True, exist_ok=True)
    path = unique_path(folder, stem, fmt)
    try:
        exporters()[fmt](document, path)
    except BaseException:
        path.unlink(missing_ok=True)  # never leave a half-written file behind
        raise
    return path


def open_file(path: Path) -> None:
    """Open a file with the program the operating system associates with it.

    Raises:
        OSError: The file is gone or cannot be opened.
    """
    if not path.is_file():
        # Windows would say so, but open and xdg-open fail later, where the user sees nothing.
        raise FileNotFoundError(f"no file at {path}")
    if sys.platform == "win32":
        os.startfile(path)
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path)])


def show_in_folder(path: Path) -> None:
    """Show a file in the system file manager, selecting it where the system can.

    Raises:
        OSError: The file manager cannot be started.
    """
    if sys.platform == "win32":
        # One command-line string with the path in quotes. As list items, a name with spaces or
        # brackets became "/select,C:\...\name (4).txt" in one pair of quotes, and Explorer then
        # ignored it and opened the Documents folder. A file name cannot contain a quote.
        subprocess.Popen(f'explorer /select,"{path}"')
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-R", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path.parent)])
