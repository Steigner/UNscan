"""Generate the shipping icons, the SVG logo and the Noto art used by the web interface."""

import argparse
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory, gettempdir
from urllib.request import urlopen

from icon_art import draw_icon, svg_text
from PIL import Image, ImageDraw
from PIL.PngImagePlugin import PngInfo

PACKAGE = Path(__file__).resolve().parents[1] / "src" / "unscan"
ASSETS = PACKAGE / "assets"
WEB_IMAGES = PACKAGE / "web" / "img"
NOTO_PNGS = (
    "https://raw.githubusercontent.com/googlefonts/noto-emoji/"
    "de7f127a26f7044e5647490af9e3b187d9532703/png/512"
)
NOTO_IMAGES = (("hare", "1f407"), ("turtle", "1f422"), ("coffee", "2615"))
ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)
ICON_SIZE = 1024
DRAW_SIZE = ICON_SIZE * 4
RESAMPLE = Image.Resampling.LANCZOS
LIGHT = "#edf1f7"
DARK = "#202631"


def _download_noto_images() -> dict[str, Image.Image]:
    illustrations: dict[str, Image.Image] = {}
    with TemporaryDirectory(prefix="unscan_noto_") as directory:
        for name, codepoint in NOTO_IMAGES:
            source = f"{NOTO_PNGS}/emoji_u{codepoint}.png"
            download = Path(directory) / f"{name}.png"
            with urlopen(source, timeout=30) as response, download.open("wb") as output:
                copyfileobj(response, output)
            with Image.open(download, formats=["PNG"]) as original:
                if original.size != (512, 512):
                    raise ValueError(f"Expected a 512 px image from {source}, got {original.size}")
                illustrations[name] = original.convert("RGBA").resize((128, 128), RESAMPLE)
    return illustrations


def _save_icon_preview(icon: Image.Image, frames: dict[int, Image.Image], path: Path) -> None:
    preview = Image.new("RGBA", (1408, 1088), LIGHT)
    preview.paste(DARK, (1088, 0, 1408, 1088))
    preview.paste(LIGHT, (1088, 496, 1408, 792))
    draw = ImageDraw.Draw(preview)

    preview.alpha_composite(icon, (32, 32))
    draw.text((32, 1060), "1024 px", fill=DARK, font_size=16)
    for size, top, ink in ((256, 100, LIGHT), (32, 606, DARK), (16, 910, LIGHT)):
        preview.alpha_composite(frames[size], (1248 - size // 2, top))
        draw.text((1248, top + size + 16), f"{size} px", fill=ink, anchor="mt", font_size=16)
    preview.convert("RGB").save(path)


def _save_noto_preview(illustrations: dict[str, Image.Image], path: Path) -> None:
    width = 208 * len(illustrations)
    preview = Image.new("RGBA", (width, 416), LIGHT)
    preview.paste(DARK, (0, 208, width, 416))
    draw = ImageDraw.Draw(preview)
    for column, (name, image) in enumerate(illustrations.items()):
        left = 40 + 208 * column
        for top, ink in ((24, DARK), (232, LIGHT)):
            preview.alpha_composite(image, (left, top))
            draw.text((left + 64, top + 144), name.title(), fill=ink, anchor="mt", font_size=16)
    preview.convert("RGB").save(path)


def _change_notice(codepoint: str) -> PngInfo:
    """Build the PNG text chunks Apache-2.0 asks for on modified files.

    Args:
        codepoint: Noto Emoji code point of the source image, e.g. ``1f407``.

    Returns:
        Text chunks naming the source, its licence and our change.
    """
    info = PngInfo()
    info.add_text("Source", f"Noto Emoji, {NOTO_PNGS}/emoji_u{codepoint}.png")
    info.add_text("License", "Apache-2.0; see NOTICE.md next to this file")
    info.add_text("Comment", "Modified by UNscan: converted to RGBA, resized to 128 px.")
    return info


def _save_icons() -> None:
    drawing = draw_icon(DRAW_SIZE)
    icon = drawing.resize((ICON_SIZE, ICON_SIZE), RESAMPLE)
    frames = {size: drawing.resize((size, size), RESAMPLE) for size in ICO_SIZES}

    ASSETS.mkdir(parents=True, exist_ok=True)
    WEB_IMAGES.mkdir(parents=True, exist_ok=True)
    # The same drawing is the favicon.
    (WEB_IMAGES / "icon.svg").write_text(svg_text(), encoding="utf-8", newline="\n")
    icon.save(ASSETS / "icon.png")
    frames[256].save(
        ASSETS / "icon.ico",
        sizes=[frame.size for frame in frames.values()],
        append_images=[frames[size] for size in ICO_SIZES if size != 256],
    )
    icon.save(ASSETS / "icon.icns")
    _save_icon_preview(icon, frames, Path(gettempdir()) / "unscan_icon_preview.png")


def _save_noto_images() -> None:
    illustrations = _download_noto_images()
    for name, codepoint in NOTO_IMAGES:
        illustrations[name].save(WEB_IMAGES / f"{name}.png", pnginfo=_change_notice(codepoint))
    _save_noto_preview(illustrations, Path(gettempdir()) / "unscan_noto_preview.png")


def main() -> None:
    """Regenerate the icons and the web interface pictures (the Noto art needs the network)."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--icon-only", action="store_true", help="skip the Noto download")
    args = parser.parse_args()
    _save_icons()
    if not args.icon_only:
        _save_noto_images()


if __name__ == "__main__":
    main()
