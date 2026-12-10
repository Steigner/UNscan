"""Draw the web interface in Microsoft Edge at several window sizes and save screenshots.

The page runs against scripts/web_mock.js instead of the Python side, so this needs no models
and no pywebview. Example:

    uv run python scripts/web_snapshot.py out_folder --size 1920x1080 --state done --lang cs

Edge (Windows) or Chrome must be installed.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "src" / "unscan" / "web"
BROWSERS = (
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
)
SIZES = ("1000x720", "1366x768", "1920x1080", "2560x1440", "3840x2160", "720x560")


def mock_data(
    language: str, document: object | None = None, sample: Path | None = None
) -> dict[str, object]:
    """Build the mock's data from the real Python code, so texts and previews are genuine.

    Args:
        language: App language code.
        document: A converted ``DoclingDocument`` for the result preview. A small made-up one
            if None.
        sample: The image shown as the chosen file. A file from ``data/`` if None.
    """
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT))
    from docling_core.types.doc import DocItemLabel, DoclingDocument

    from tests.conftest import _sample_table
    from unscan.catalog import listing, parse_catalog
    from unscan.export_other import document_html, document_text
    from unscan.notice import load_notice
    from unscan.settings import ICONS
    from unscan.source_info import describe_source
    from unscan.texts import LANGUAGES, texts_for

    if document is None:
        document = DoclingDocument(name="Sample")
        document.add_title("Tab. 1.5 Počet a podíl osob ve věku 15–64 let")
        document.add_text(DocItemLabel.PARAGRAPH, "Příliš žluťoučký kůň úpěl ďábelské ódy.")
        document.add_table(_sample_table())
    sample = sample or next((ROOT / "data").glob("Tab.-1.5*.png"), None)
    info = describe_source(sample, "Pasted") if sample else None
    models = parse_catalog(json.loads((ROOT / "site" / "models.json").read_text(encoding="utf-8")))
    return {
        "language": language,
        "languages": LANGUAGES,
        "texts": {code: texts_for(code) for code in LANGUAGES},
        "file": info.as_dict() if info else None,
        "folder": r"C:\Users\Jana\Documents",
        "stem": "Tab. 1.5 Počet a podíl osob ve věku 15–64 let",
        "html": document_html(document),
        "text": document_text(document),
        "notice": load_notice(),
        "catalog": listing(models, set(), language),
        "icons": list(ICONS),
    }


def find_browser() -> str:
    """Return the first installed Edge or Chrome."""
    for path in BROWSERS:
        if Path(path).is_file():
            return path
    raise SystemExit("Edge or Chrome not found")


def take_snapshots(
    output: Path,
    sizes: list[str],
    states: list[str],
    language: str,
    scale: str,
    data: dict[str, object],
    budget: int = 4000,
) -> list[Path]:
    """Draw the page for every size and state and save one PNG for each.

    Args:
        output: Folder for the screenshots.
        sizes: Window sizes such as ``1920x1080``.
        states: Mock state flags, comma separated, such as ``done,light``.
        language: App language code (also part of the file names).
        scale: Device scale factor, for example ``1.5``.
        data: The mock's data from ``mock_data``.
        budget: Milliseconds of page time before the screenshot; click-through states need more.

    Returns:
        The saved files, in the order of ``sizes`` then ``states``.
    """
    output.mkdir(parents=True, exist_ok=True)
    browser = find_browser()
    saved: list[Path] = []
    with TemporaryDirectory() as temp:
        site = Path(temp) / "web"
        shutil.copytree(WEB, site)
        shutil.copy(ROOT / "scripts" / "web_mock.js", site / "js" / "web_mock.js")
        mock_json = json.dumps(data, ensure_ascii=False)
        (site / "js" / "mock-data.js").write_text(
            f"window.MOCK_DATA = {mock_json};", encoding="utf-8"
        )
        page = (site / "index.html").read_text(encoding="utf-8")
        mock = '<script src="js/mock-data.js"></script><script src="js/web_mock.js"></script>'
        (site / "index.html").write_text(
            page.replace('<script src="js/app.js">', mock + '<script src="js/app.js">'),
            encoding="utf-8",
        )
        for size in sizes:
            for state in states:
                target = output / f"{state.replace(',', '+')}_{size}_{language}.png"
                command = [
                    browser,
                    "--headless=new",
                    "--disable-gpu",
                    "--disable-background-networking",
                    "--no-first-run",
                    f"--user-data-dir={Path(temp) / 'profile'}",
                    "--hide-scrollbars",
                    f"--window-size={size.replace('x', ',')}",
                    f"--force-device-scale-factor={scale}",
                    f"--virtual-time-budget={budget}",
                    f"--screenshot={target}",
                    (site / "index.html").as_uri() + "#" + state,
                ]
                subprocess.run(command, check=True, capture_output=True, timeout=60)
                if not target.is_file():
                    raise RuntimeError(f"No screenshot was saved to {target}")
                saved.append(target)
    return saved


def main() -> None:
    """Parse the arguments and take the screenshots."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--size", action="append", help="WIDTHxHEIGHT, repeatable")
    parser.add_argument("--state", action="append", help="mock state flags, comma separated")
    parser.add_argument("--lang", default="cs")
    parser.add_argument("--scale", default="1", help="device scale factor, for example 1.5")
    parser.add_argument("--budget", type=int, default=4000, help="page time in ms before the shot")
    args = parser.parse_args()
    saved = take_snapshots(
        args.output,
        args.size or ["1920x1080"],
        args.state or ["empty"],
        args.lang,
        args.scale,
        mock_data(args.lang),
        args.budget,
    )
    for path in saved:
        print(path)


if __name__ == "__main__":
    main()
