"""Make the pictures of the project website in site/img/ from our own sample document.

It draws a printed sample page, makes it look scanned, converts it with the real app (the Fast
model must be installed, for example in .test-home), photographs the app window around that
result and draws the social cards. Run it again after the app's look changes:

    UNSCAN_HOME=.test-home uv run python scripts/make_site_images.py

Edge (Windows) or Chrome must be installed.
"""

from __future__ import annotations

import argparse
import html
import os
import random
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SITE_IMG = ROOT / "site" / "img"
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from sitegen.config import LANGUAGES  # noqa: E402
from sitegen.sample import SAMPLES, Sample, sample_language  # noqa: E402
from sitegen.texts import Texts  # noqa: E402
from web_snapshot import find_browser, mock_data, take_snapshots  # noqa: E402

PAGE_CSS = """
body { margin: 0; background: #fff; font-family: 'Times New Roman', serif; color: #1c1c1c; }
.page { width: 700px; padding: 44px 48px 52px; }
h1 { font-size: 31px; margin: 0 0 18px; font-family: Arial, sans-serif; }
p { font-size: 19px; line-height: 1.45; margin: 0 0 14px; }
ul { font-size: 19px; line-height: 1.55; margin: 0 0 22px; padding-left: 28px; }
table { border-collapse: collapse; width: 100%; font-size: 18px; }
th, td { border: 1px solid #444; padding: 7px 12px; text-align: left; }
th { background: #e4e4e4; }
td:nth-child(n+2), th:nth-child(n+2) { text-align: right; }
"""


def page_html(sample: Sample, language: str) -> str:
    """Return the printed sample page as a small HTML document."""
    esc = html.escape
    head = "".join(f"<th>{esc(cell)}</th>" for cell in sample.header)
    rows = "".join(
        "<tr>" + "".join(f"<td>{esc(cell)}</td>" for cell in row) + "</tr>" for row in sample.rows
    )
    bullets = "".join(f"<li>{esc(item)}</li>" for item in sample.bullets)
    return (
        f'<!doctype html><html lang="{language}"><meta charset="utf-8">'
        f'<style>{PAGE_CSS}</style><div class="page">'
        f"<h1>{esc(sample.title)}</h1><p>{esc(' '.join(sample.sentences))}</p>"
        f"<ul>{bullets}</ul><table><tr>{head}</tr>{rows}</table></div>"
    )


def shoot(html_text: str, target: Path, size: tuple[int, int], scale: int = 1) -> None:
    """Draw HTML in headless Edge and save a PNG.

    Args:
        html_text: A complete HTML document.
        target: The PNG to write.
        size: Window width and height in CSS pixels.
        scale: Device scale factor.
    """
    with TemporaryDirectory() as temp:
        page = Path(temp) / "page.html"
        page.write_text(html_text, encoding="utf-8")
        command = [
            find_browser(),
            "--headless=new",
            "--disable-gpu",
            "--disable-background-networking",
            "--no-first-run",
            f"--user-data-dir={Path(temp) / 'profile'}",
            "--hide-scrollbars",
            f"--window-size={size[0]},{size[1]}",
            f"--force-device-scale-factor={scale}",
            "--virtual-time-budget=3000",
            f"--screenshot={target}",
            page.as_uri(),
        ]
        subprocess.run(command, check=True, capture_output=True, timeout=60)


def make_scan(raw: Path, target: Path) -> None:
    """Make a clean page picture look like a quick scan: tilt, grey paper, noise, softness."""
    image = Image.open(raw).convert("L")
    image = image.rotate(-0.9, resample=Image.Resampling.BICUBIC, expand=True, fillcolor=236)
    image = image.point(lambda value: int(value * 0.93 + 8)).filter(ImageFilter.GaussianBlur(0.7))
    generator = random.Random(7)
    pixels = image.load()
    for y in range(image.height):
        for x in range(image.width):
            pixels[x, y] = max(0, min(255, pixels[x, y] + generator.randint(-7, 7)))
    image.convert("RGB").save(target)


def save_web(source: Path, target: Path, width: int, quality: int = 78) -> None:
    """Save a smaller WebP copy of a picture."""
    image = Image.open(source).convert("RGB")
    height = round(image.height * width / image.width)
    image.resize((width, height), Image.Resampling.LANCZOS).save(target, "WEBP", quality=quality)
    print(f"{target.relative_to(ROOT)}  {width}x{height}  {target.stat().st_size // 1024} kB")


def convert_scan(scan: Path, language: str) -> object:
    """Convert the scan with the real Fast model and print what it read."""
    from unscan.convert import convert
    from unscan.export_other import document_markdown

    document = convert(scan, "hare", language)  # type: ignore[arg-type]
    print(f"--- what the app read ({language}) ---\n{document_markdown(document)}\n")
    return document


def app_screens(language: str, document: object, scan: Path, sample: Sample, work: Path) -> None:
    """Photograph the app with the sample file and its result, in both themes."""
    named = work / sample.file_name
    named.write_bytes(scan.read_bytes())
    data = mock_data(language, document, named)
    data["name"] = sample.result_name
    data["folder"] = sample.folder
    # The result preview starts folded in the app; the picture shows it open.
    steps = ("ready", "done,open")
    states = [f"{step},{theme}" for step in steps for theme in ("light", "dark")]
    for path in take_snapshots(work / "shots", ["1200x760"], states, language, "1.5", data):
        parts = path.name.split("_")[0].split("+")
        step, theme = parts[0], parts[-1]
        save_web(path, SITE_IMG / f"app-{step}-{theme}-{language}.webp", 1200, 80)


def social_card(language: str, title: str, tag: str, shot: Path) -> None:
    """Draw the 1200x630 picture shown when the site is shared."""
    icon = (ROOT / "src/unscan/web/img/icon.svg").read_text(encoding="utf-8")
    fonts = ROOT / "site" / "fonts"
    face = (
        "@font-face{font-family:P;font-weight:300;src:url('"
        + (fonts / "ibm-plex-sans-latin-300-normal.woff2").as_uri()
        + "')}@font-face{font-family:P;font-weight:600;src:url('"
        + (fonts / "ibm-plex-sans-latin-600-normal.woff2").as_uri()
        + "')}"
    )
    card = (
        f'<!doctype html><html lang="{language}"><meta charset="utf-8"><style>{face}'
        "body{margin:0;width:1200px;height:630px;background:#0f62fe;color:#fff;"
        "font-family:P,Arial,sans-serif;overflow:hidden;position:relative}"
        ".brand{position:absolute;left:72px;top:64px;display:flex;align-items:center;gap:16px;"
        "font-size:30px;font-weight:600}.brand svg{width:44px;height:44px}"
        "h1{position:absolute;left:72px;top:170px;width:560px;margin:0;font-size:68px;"
        "font-weight:300;line-height:1.1}"
        ".tag{position:absolute;left:72px;bottom:64px;font-size:26px;font-weight:600}"
        ".shot{position:absolute;left:640px;top:170px;width:800px;border:0;"
        "box-shadow:0 12px 40px rgba(0,0,0,.35)}</style>"
        f'<div class="brand">{icon}<span>UNscan</span></div>'
        f'<h1>{html.escape(title)}</h1><div class="tag">{html.escape(tag)}</div>'
        f'<img class="shot" src="{shot.as_uri()}">'
    )
    shoot(card, SITE_IMG / f"social-{language}.png", (1200, 630))


def favicons() -> None:
    """Write the favicon files from the app icon."""
    icon = Image.open(ROOT / "src/unscan/assets/icon.png").convert("RGBA")
    site = ROOT / "site"
    (site / "favicon.svg").write_text(
        (ROOT / "src/unscan/web/img/icon.svg").read_text(encoding="utf-8"), encoding="utf-8"
    )
    icon.save(site / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    flat = Image.new("RGB", icon.size, "#0f62fe")
    flat.paste(icon, mask=icon.getchannel("A"))
    flat.resize((180, 180), Image.Resampling.LANCZOS).save(site / "apple-touch-icon.png")


def make_language_images(language: str, work: Path) -> None:
    """Generate a real conversion example and screenshots in the interface language."""
    document_language = sample_language(language)
    sample = SAMPLES[document_language]
    raw = work / f"raw-{document_language}.png"
    scan = work / f"scan-{document_language}.png"
    if not scan.exists():
        shoot(page_html(sample, document_language), raw, (796, 560), scale=2)
        make_scan(raw, scan)
        save_web(scan, SITE_IMG / f"scan-{document_language}.webp", 640)
    document = convert_scan(scan, document_language)
    app_screens(language, document, scan, sample, work)
    texts = Texts(language)
    social_card(
        language,
        texts("meta.card_title"),
        texts("meta.card_tag"),
        SITE_IMG / f"app-done-light-{language}.webp",
    )


def main() -> None:
    """Make every picture."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--lang", choices=LANGUAGES, action="append", help="generate one locale")
    args = parser.parse_args()
    if "UNSCAN_HOME" not in os.environ:
        raise SystemExit("Set UNSCAN_HOME to a folder with the Fast model, e.g. .test-home")
    SITE_IMG.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temp:
        work = Path(temp)
        for language in args.lang or LANGUAGES:
            make_language_images(language, work)
    if not args.lang:
        favicons()


if __name__ == "__main__":
    main()
