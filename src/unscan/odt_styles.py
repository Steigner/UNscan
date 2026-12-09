"""The page and the named styles of an exported ``.odt``: the same look as the Word template.

Names with ``_20_`` are how OpenDocument spells a space; programs match the built-in ones
(``Heading_20_1`` is "Heading 1"), so headings and lists stay real in LibreOffice and Word.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .odf import document_root, node

if TYPE_CHECKING:
    from xml.etree.ElementTree import Element

# The page of assets/template.docx: US Letter with 3.175 cm side and 2.54 cm top margins.
PAGE_WIDTH_CM = 21.59
PAGE_HEIGHT_CM = 27.94
SIDE_MARGIN_CM = 3.175
TOP_MARGIN_CM = 2.54
CONTENT_WIDTH_CM = PAGE_WIDTH_CM - 2 * SIDE_MARGIN_CM

STANDARD = "Standard"
TITLE = "Title"
CAPTION = "Caption"
CODE = "Preformatted_20_Text"
LIST_TEXT = "List_20_Contents"
TABLE_HEAD = "Table_20_Heading"
TABLE_TEXT = "Table_20_Contents"
PICTURE = "Picture"
FORMULA = "Formula"
HEADINGS = {1: "Heading_20_1", 2: "Heading_20_2", 3: "Heading_20_3"}
BULLETS = "Bullet_20_List"
NUMBERS = "Numbering_20_List"
BOLD = "Bold"
ITALIC = "Italic"
BOLD_ITALIC = "BoldItalic"
LIST_LEVELS = 10
LIST_INDENT_CM = 0.635

_HEADING_COLOR = "#1F3B5B"
_BULLET_CHARS = ("•", "◦", "▪")
_NUMBER_FORMATS = ("1", "a", "i")


def styles_document() -> Element:
    """Build ``styles.xml``: fonts, named styles, the page and its master page."""
    root = document_root("office:document-styles")
    fonts = node(root, "office:font-face-decls")
    for name, generic in (("Calibri", "swiss"), ("Consolas", "modern")):
        node(
            fonts,
            "style:font-face",
            {"style:name": name, "svg:font-family": name, "style:font-family-generic": generic},
        )

    styles = node(root, "office:styles")
    default = node(styles, "style:default-style", {"style:family": "paragraph"})
    node(default, "style:text-properties", {"style:font-name": "Calibri", "fo:font-size": "11pt"})
    _add_paragraph_styles(styles)
    for name, properties in (
        (BOLD, {"fo:font-weight": "bold"}),
        (ITALIC, {"fo:font-style": "italic"}),
        (BOLD_ITALIC, {"fo:font-weight": "bold", "fo:font-style": "italic"}),
    ):
        style = node(styles, "style:style", {"style:name": name, "style:family": "text"})
        node(style, "style:text-properties", properties)
    _add_list_style(styles, BULLETS, "Bullet List")
    _add_list_style(styles, NUMBERS, "Numbering List")

    layout_name = "pm1"
    layout = node(
        node(root, "office:automatic-styles"), "style:page-layout", {"style:name": layout_name}
    )
    node(
        layout,
        "style:page-layout-properties",
        {
            "fo:page-width": f"{PAGE_WIDTH_CM}cm",
            "fo:page-height": f"{PAGE_HEIGHT_CM}cm",
            "fo:margin-left": f"{SIDE_MARGIN_CM}cm",
            "fo:margin-right": f"{SIDE_MARGIN_CM}cm",
            "fo:margin-top": f"{TOP_MARGIN_CM}cm",
            "fo:margin-bottom": f"{TOP_MARGIN_CM}cm",
            "style:print-orientation": "portrait",
        },
    )
    node(
        node(root, "office:master-styles"),
        "style:master-page",
        {"style:name": "Standard", "style:page-layout-name": layout_name},
    )
    return root


def _add_paragraph_styles(styles: Element) -> None:
    standard = {"fo:margin-top": "0cm", "fo:margin-bottom": "0.212cm", "fo:line-height": "115%"}
    _paragraph(styles, STANDARD, None, paragraph=standard)
    _paragraph(
        styles,
        TITLE,
        "Title",
        paragraph={"fo:margin-bottom": "0.529cm", "fo:line-height": "100%"},
        text={"fo:font-size": "26pt", "fo:color": "#17365D"},
    )
    for level, (name, size, before) in enumerate(
        (
            (HEADINGS[1], "14pt", "0.847cm"),
            (HEADINGS[2], "13pt", "0.353cm"),
            (HEADINGS[3], "11pt", "0.353cm"),
        ),
        start=1,
    ):
        _paragraph(
            styles,
            name,
            f"Heading {level}",
            outline=level,
            paragraph={
                "fo:margin-top": before,
                "fo:margin-bottom": "0cm",
                "fo:keep-with-next": "always",
            },
            text={"fo:font-size": size, "fo:font-weight": "bold", "fo:color": _HEADING_COLOR},
        )
    _paragraph(
        styles,
        CAPTION,
        "Caption",
        paragraph={"fo:line-height": "100%"},
        text={"fo:font-size": "9pt", "fo:font-weight": "bold", "fo:color": "#4F81BD"},
    )
    _paragraph(
        styles,
        CODE,
        "Preformatted Text",
        text={"style:font-name": "Consolas", "fo:font-size": "10pt"},
    )
    _paragraph(styles, LIST_TEXT, "List Contents", paragraph={"fo:margin-bottom": "0.106cm"})
    _paragraph(
        styles,
        TABLE_TEXT,
        "Table Contents",
        paragraph={"fo:margin-bottom": "0cm", "fo:line-height": "100%"},
    )
    _paragraph(
        styles, TABLE_HEAD, "Table Heading", parent=TABLE_TEXT, text={"fo:font-weight": "bold"}
    )
    _paragraph(styles, PICTURE, "Picture", paragraph={"fo:margin-top": "0.212cm"})
    _paragraph(styles, FORMULA, "Formula", paragraph={"fo:text-align": "center"})


def _paragraph(
    styles: Element,
    name: str,
    display: str | None,
    *,
    parent: str | None = STANDARD,
    outline: int | None = None,
    paragraph: dict[str, str] | None = None,
    text: dict[str, str] | None = None,
) -> None:
    attributes = {"style:name": name, "style:family": "paragraph"}
    if display:
        attributes["style:display-name"] = display
    if parent and name != STANDARD:
        attributes["style:parent-style-name"] = parent
    if outline:
        attributes["style:default-outline-level"] = str(outline)
    style = node(styles, "style:style", attributes)
    if paragraph:
        node(style, "style:paragraph-properties", paragraph)
    if text:
        node(style, "style:text-properties", text)


def _add_list_style(styles: Element, name: str, display: str) -> None:
    """Add a list style with bullets or numbers; each level steps in by half an inch."""
    style = node(styles, "text:list-style", {"style:name": name, "style:display-name": display})
    for level in range(1, LIST_LEVELS + 1):
        kind = (level - 1) % 3
        if name == BULLETS:
            attributes = {"text:level": str(level), "text:bullet-char": _BULLET_CHARS[kind]}
            entry = node(style, "text:list-level-style-bullet", attributes)
        else:
            attributes = {
                "text:level": str(level),
                "style:num-suffix": ".",
                "style:num-format": _NUMBER_FORMATS[kind],
            }
            entry = node(style, "text:list-level-style-number", attributes)
        properties = node(
            entry,
            "style:list-level-properties",
            {"text:list-level-position-and-space-mode": "label-alignment"},
        )
        position = f"{LIST_INDENT_CM * level:.3f}cm"
        node(
            properties,
            "style:list-level-label-alignment",
            {
                "text:label-followed-by": "listtab",
                "text:list-tab-stop-position": position,
                "fo:text-indent": f"-{LIST_INDENT_CM}cm",
                "fo:margin-left": position,
            },
        )
