"""The application icon as plain rectangles, written as an SVG file and drawn with Pillow.

One list of shapes feeds both outputs, so the SVG favicon and the .ico, .icns and .png files
cannot drift apart. The art follows the IBM Carbon look: a 32 unit grid, whole-number
coordinates, square strokes, one flat Carbon colour on white, no gradients and no shadows.
The picture says what the app does: scan-frame corners grab a letter T (text). It needs no
network.
"""

from typing import NamedTuple

from PIL import Image, ImageDraw

GRID = 32  # the Carbon icon grid; every coordinate below is in these units

# IBM Carbon colour tokens.
BLUE_60 = "#0f62fe"
WHITE = "#ffffff"


class Rect(NamedTuple):
    """A filled rectangle in grid units."""

    x: float
    y: float
    width: float
    height: float
    radius: float
    colour: str


def _frame(left: int, top: int, right: int, bottom: int, arm: int, stroke: int) -> tuple[Rect, ...]:
    """Build the four corner brackets of a scan frame."""
    colour = WHITE
    return (
        Rect(left, top, arm, stroke, 0, colour),
        Rect(left, top, stroke, arm, 0, colour),
        Rect(right - arm, top, arm, stroke, 0, colour),
        Rect(right - stroke, top, stroke, arm, 0, colour),
        Rect(left, bottom - stroke, arm, stroke, 0, colour),
        Rect(left, bottom - arm, stroke, arm, 0, colour),
        Rect(right - arm, bottom - stroke, arm, stroke, 0, colour),
        Rect(right - stroke, bottom - arm, stroke, arm, 0, colour),
    )


# Back to front: the tile, the scan frame, then the letter T (its bar and its stem).
SHAPES: tuple[Rect, ...] = (
    Rect(1, 1, 30, 30, 4, BLUE_60),
    *_frame(left=6, top=6, right=26, bottom=26, arm=6, stroke=3),
    Rect(11, 11, 10, 3, 0, WHITE),
    Rect(14, 11, 4, 10, 0, WHITE),
)


def _number(value: float) -> str:
    return f"{value:g}"


def _svg_element(shape: Rect) -> str:
    rounding = f' rx="{_number(shape.radius)}"' if shape.radius else ""
    sizes = (
        f'x="{_number(shape.x)}" y="{_number(shape.y)}" '
        f'width="{_number(shape.width)}" height="{_number(shape.height)}"'
    )
    return f'<rect {sizes}{rounding} fill="{shape.colour}"/>'


def svg_text() -> str:
    """Return the icon as an SVG document.

    Returns:
        The text of ``icon.svg``, ending with a newline.
    """
    size = f'width="{GRID}" height="{GRID}" viewBox="0 0 {GRID} {GRID}"'
    body = "\n".join("  " + _svg_element(shape) for shape in SHAPES)
    return f'<svg xmlns="http://www.w3.org/2000/svg" {size}>\n{body}\n</svg>\n'


def draw_icon(size: int) -> Image.Image:
    """Draw the icon with transparent corners.

    Args:
        size: Width and height in pixels. Draw large and shrink the result for sharp edges.

    Returns:
        A square RGBA image.
    """
    scale = size / GRID
    image = Image.new("RGBA", (size, size))
    draw = ImageDraw.Draw(image)
    for shape in SHAPES:
        box = (
            shape.x * scale,
            shape.y * scale,
            (shape.x + shape.width) * scale - 1,
            (shape.y + shape.height) * scale - 1,
        )
        draw.rounded_rectangle(box, radius=shape.radius * scale, fill=shape.colour)
    return image
