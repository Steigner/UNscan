"""Export Docling documents as editable OpenDocument text (``.odt``).

The counterpart of ``export_docx.py``: headings, lists, tables and pictures become the matching
OpenDocument elements. Never text boxes or absolute positioning (a product anti-goal).
"""

from __future__ import annotations

import re
from io import BytesIO
from typing import TYPE_CHECKING, NamedTuple

from docling_core.types.doc import (
    ContentLayer,
    DocItemLabel,
    InlineGroup,
    ListGroup,
    ListItem,
    OrderedList,
    PictureItem,
    RichTableCell,
    SectionHeaderItem,
    TableItem,
    TextItem,
)

from .equations import formula_object
from .export_other import item_pieces
from .odf import add_text, document_root, node, write_package, xml_safe
from .odt_styles import (
    BOLD,
    BOLD_ITALIC,
    BULLETS,
    CAPTION,
    CODE,
    CONTENT_WIDTH_CM,
    FORMULA,
    HEADINGS,
    ITALIC,
    LIST_INDENT_CM,
    LIST_TEXT,
    NUMBERS,
    PICTURE,
    STANDARD,
    TABLE_HEAD,
    TABLE_TEXT,
    TITLE,
    styles_document,
)

if TYPE_CHECKING:
    from pathlib import Path
    from xml.etree.ElementTree import Element

    from docling_core.types.doc import DoclingDocument, NodeItem, TableCell

MIME_TYPE = "application/vnd.oasis.opendocument.text"
_TEXT_STYLES = {
    DocItemLabel.TITLE: TITLE,
    DocItemLabel.CAPTION: CAPTION,
    DocItemLabel.CODE: CODE,
}
_NUMBER_MARKER = re.compile(r"\W*([0-9]{1,9})\W*")
_EMBED = {"xlink:type": "simple", "xlink:show": "embed", "xlink:actuate": "onLoad"}
_CELL_PADDING_CM = 0.4
_CM_PER_INCH = 2.54


class _Open(NamedTuple):
    """An element that later items may still be added to, and how deep it sits in the document."""

    depth: int
    element: Element
    is_list: bool


def export_odt(document: DoclingDocument, path: Path) -> None:
    """Save the document in reading order using native OpenDocument elements.

    Args:
        document: Converted document with the OCR and layout results.
        path: Destination OpenDocument text file.
    """
    writer = _Writer(document)
    content = document_root("office:document-content")
    content.append(writer.styles)
    writer.write_items(node(node(content, "office:body"), "office:text"), CONTENT_WIDTH_CM)
    write_package(path, MIME_TYPE, content, styles_document(), writer.pictures, writer.formulas)


class _Writer:
    """Turns the items of one document into OpenDocument elements."""

    def __init__(self, document: DoclingDocument) -> None:
        self.document = document
        self.styles = node(None, "office:automatic-styles")  # tables and pictures need their own
        self.pictures: dict[str, bytes] = {}
        self.formulas: dict[str, bytes] = {}  # formula objects by folder name: their MathML
        self._next_number: dict[Element, int] = {}  # numbered lists only
        self._literal: set[str] = set()  # lists whose markers stay text
        self._literal_styles: set[int] = set()
        self._tables = 0
        cell = {"style:name": "TblCell", "style:family": "table-cell"}
        properties = {"fo:padding": f"{_CELL_PADDING_CM / 2}cm", "fo:border": "0.5pt solid #000000"}
        node(node(self.styles, "style:style", cell), "style:table-cell-properties", properties)
        frame = {"style:name": "Frame", "style:family": "graphic"}
        properties = {
            "style:wrap": "none",
            "style:vertical-pos": "top",
            "style:vertical-rel": "baseline",
        }
        node(node(self.styles, "style:style", frame), "style:graphic-properties", properties)

    def write_items(self, container: Element, width: float, root: NodeItem | None = None) -> None:
        """Write the items below ``root`` (the whole document by default) into ``container``."""
        inline: dict[str, Element] = {}
        open_items: list[_Open] = []
        floating_depth = None
        items = self.document.iterate_items(
            root=root, with_groups=True, included_content_layers=set(ContentLayer)
        )
        for item, depth in items:
            if floating_depth is not None and depth > floating_depth:
                continue
            floating_depth = None
            while open_items and open_items[-1].depth >= depth:
                open_items.pop()
            if isinstance(item, ListGroup | OrderedList):
                self._open_list(open_items, container, depth, item)
                continue
            if isinstance(item, ListItem) and not self._is_literal(item):
                paragraph = self._write_list_item(open_items, container, depth, item)
                if group := item_pieces(self.document, item):
                    inline[group] = paragraph
                continue
            while open_items and open_items[-1].is_list:  # only list items may stand in a list
                open_items.pop()
            target = open_items[-1].element if open_items else container
            if isinstance(item, TextItem):
                self._write_text(target, item, inline)
            elif isinstance(item, TableItem | PictureItem):
                self._write_floating(target, item, width)
                # Cells and attachments were already written by the floating item.
                floating_depth = depth

    def _open_list(
        self,
        open_items: list[_Open],
        container: Element,
        depth: int,
        group: ListGroup | OrderedList,
    ) -> None:
        kind = self._list_kind(group)
        if kind == "literal":
            self._literal.add(group.self_ref)
            return
        target = open_items[-1].element if open_items else container
        if open_items and open_items[-1].is_list:  # a list straight in a list: give it an item
            target = node(target, "text:list-item")
            open_items.append(_Open(depth - 1, target, False))
        element = node(
            target, "text:list", {"text:style-name": NUMBERS if kind == "numbers" else BULLETS}
        )
        if kind == "numbers":
            self._next_number[element] = 1
        open_items.append(_Open(depth, element, True))

    def _list_kind(self, group: ListGroup | OrderedList) -> str:
        """Tell bullets, numbers and lists whose markers (such as ``a)``) have to stay text."""
        items = [ref.resolve(self.document) for ref in group.children]
        items = [item for item in items if isinstance(item, ListItem)]
        if not (isinstance(group, OrderedList) or (items and items[0].enumerated)):
            return "bullets"
        markers = [item.marker.strip() for item in items if item.marker.strip()]
        return (
            "numbers"
            if all(_marker_number(marker) is not None for marker in markers)
            else "literal"
        )

    def _is_literal(self, item: ListItem) -> bool:
        return item.parent is not None and item.parent.cref in self._literal

    def _write_list_item(
        self, open_items: list[_Open], container: Element, depth: int, item: ListItem
    ) -> Element:
        if not open_items or not open_items[-1].is_list:  # an item that lost its list
            parent = open_items[-1].element if open_items else container
            lost = node(parent, "text:list", {"text:style-name": BULLETS})
            open_items.append(_Open(depth - 1, lost, True))
        target = open_items[-1].element
        attributes: dict[str, str] = {}
        if target in self._next_number:  # a numbered list: restart where the marker says so
            number = _marker_number(item.marker.strip())
            expected = self._next_number[target]
            if number is not None and number != expected:
                attributes["text:start-value"] = str(number)
                expected = number
            self._next_number[target] = expected + 1
        entry = node(target, "text:list-item", attributes)
        paragraph = node(entry, "text:p", {"text:style-name": LIST_TEXT})
        _add_runs(paragraph, item)
        open_items.append(_Open(depth, entry, False))
        return paragraph

    def _write_text(
        self,
        target: Element,
        item: TextItem,
        inline: dict[str, Element],
        *,
        style: str | None = None,
    ) -> None:
        parent = item.parent.resolve(self.document) if item.parent else None
        in_line = isinstance(parent, InlineGroup)
        formula = None
        if item.label == DocItemLabel.FORMULA and item.text.strip():
            formula = formula_object(item.text, display=not in_line)
            style = FORMULA if formula is not None and not in_line else style
        if in_line and parent.self_ref in inline:
            paragraph = inline[parent.self_ref]  # the pieces of one inline group share a paragraph
        else:
            paragraph = self._new_paragraph(target, item, style)
            if in_line:
                inline[parent.self_ref] = paragraph
        if isinstance(item, ListItem):
            if marker := item.marker.strip():
                add_text(paragraph, f"{marker} ")
            if group := item_pieces(self.document, item):
                inline[group] = paragraph
        if formula is not None:
            self._write_formula(paragraph, item.text, *formula)
        else:
            _add_runs(paragraph, item)

    def _write_formula(
        self, paragraph: Element, latex: str, content: bytes, width: float, height: float
    ) -> None:
        """Add a formula object; its LaTeX is also the frame's description for other readers."""
        name = f"Object {len(self.formulas) + 1}"
        self.formulas[name] = content
        frame = node(
            paragraph,
            "draw:frame",
            {
                "draw:style-name": "Frame",
                "draw:name": f"Formula{len(self.formulas)}",
                "text:anchor-type": "as-char",
                "svg:width": f"{width:.3f}cm",
                "svg:height": f"{height:.3f}cm",
            },
        )
        node(frame, "draw:object", {**_EMBED, "xlink:href": f"./{name}"})
        node(frame, "svg:desc").text = xml_safe(latex)

    def _new_paragraph(self, target: Element, item: TextItem, style: str | None) -> Element:
        if isinstance(item, SectionHeaderItem) and style is None:
            level = min(max(item.level, 1), len(HEADINGS))
            return node(
                target,
                "text:h",
                {"text:outline-level": str(level), "text:style-name": HEADINGS[level]},
            )
        if style is None:
            if isinstance(item, ListItem):  # an item of a list whose markers stay text
                style = self._literal_style(item)
            else:
                style = _TEXT_STYLES.get(item.label, STANDARD)
        return node(target, "text:p", {"text:style-name": style})

    def _literal_style(self, item: ListItem) -> str:
        """Return a paragraph style that steps in once for each list the item sits in."""
        levels = 0
        parent = item.parent
        while parent is not None:
            ancestor = parent.resolve(self.document)
            levels += isinstance(ancestor, ListGroup | OrderedList)
            parent = ancestor.parent
        levels = max(levels, 1)
        name = f"Lit{levels}"
        if levels not in self._literal_styles:
            self._literal_styles.add(levels)
            attributes = {
                "style:name": name,
                "style:family": "paragraph",
                "style:parent-style-name": LIST_TEXT,
            }
            style = node(self.styles, "style:style", attributes)
            indent = {"fo:margin-left": f"{LIST_INDENT_CM * levels:.3f}cm"}
            node(style, "style:paragraph-properties", indent)
        return name

    def _write_floating(self, target: Element, item: TableItem | PictureItem, width: float) -> None:
        written_cells: set[str] = set()
        if isinstance(item, TableItem):
            written_cells = self._write_table(target, item, width)
        else:
            self._write_picture(target, item, width)
        for ref in item.children:
            if ref.cref not in written_cells:
                self._write_attachment(target, ref.resolve(self.document), width)

    def _write_attachment(
        self, target: Element, root: NodeItem, width: float, *, keep_caption_style: bool = True
    ) -> None:
        inline: dict[str, Element] = {}
        items = self.document.iterate_items(
            root=root, traverse_pictures=True, included_content_layers=set(ContentLayer)
        )
        for item, _ in items:
            if isinstance(item, TextItem):
                caption = keep_caption_style and item.label == DocItemLabel.CAPTION
                self._write_text(target, item, inline, style=CAPTION if caption else STANDARD)
            elif isinstance(item, PictureItem):
                self._write_picture(target, item, width)
            elif isinstance(item, TableItem):
                for cell in _cells_in_reading_order(item):
                    if not isinstance(cell, RichTableCell) and cell.text:
                        add_text(node(target, "text:p", {"text:style-name": STANDARD}), cell.text)

    def _write_table(self, target: Element, item: TableItem, width: float) -> set[str]:
        data = item.data
        # The PDF reading-order stage can supply a fallback cell for an undetected grid.
        rows = data.num_rows or max((c.end_row_offset_idx for c in data.table_cells), default=0)
        cols = data.num_cols or max((c.end_col_offset_idx for c in data.table_cells), default=0)
        layout = _layout(item, rows, cols)
        written_cells: set[str] = set()
        if rows > 0 and cols > 0:
            table = self._new_table(target, width, cols)
            header = node(table, "table:table-header-rows")
            for row in range(rows):
                line = node(header if row == 0 else table, "table:table-row")
                for col in range(cols):
                    written_cells |= self._write_slot(line, layout, row, col, width / cols)
        for source in layout.unplaced:
            self._write_cell_fallback(target, source, width)
            if isinstance(source, RichTableCell):
                written_cells.add(source.ref.cref)
        return written_cells

    def _write_slot(
        self, line: Element, layout: _Layout, row: int, col: int, width: float
    ) -> set[str]:
        """Write the cell, or the covered slot of a merged cell, at one position of a row."""
        if (row, col) in layout.covered:
            node(line, "table:covered-table-cell")
            return set()
        attributes = {"table:style-name": "TblCell", "office:value-type": "string"}
        source, end_row, end_col = layout.placed.get((row, col), (None, row + 1, col + 1))
        if end_row - row > 1:
            attributes["table:number-rows-spanned"] = str(end_row - row)
        if end_col - col > 1:
            attributes["table:number-columns-spanned"] = str(end_col - col)
        cell = node(line, "table:table-cell", attributes)
        return self._write_cell(cell, source, header=row == 0, width=width - _CELL_PADDING_CM)

    def _new_table(self, target: Element, width: float, cols: int) -> Element:
        self._tables += 1
        name = f"Tbl{self._tables}"
        table_style = node(
            self.styles, "style:style", {"style:name": name, "style:family": "table"}
        )
        properties = {"style:width": f"{width:.3f}cm", "table:align": "left"}
        node(table_style, "style:table-properties", properties)
        column_style = node(
            self.styles, "style:style", {"style:name": f"{name}.A", "style:family": "table-column"}
        )
        node(
            column_style,
            "style:table-column-properties",
            {"style:column-width": f"{width / cols:.3f}cm"},
        )
        table = node(target, "table:table", {"table:name": name, "table:style-name": name})
        columns = {"table:style-name": f"{name}.A", "table:number-columns-repeated": str(cols)}
        node(table, "table:table-column", columns)
        return table

    def _write_cell(
        self, cell: Element, source: TableCell | None, *, header: bool, width: float
    ) -> set[str]:
        if isinstance(source, RichTableCell):
            self.write_items(cell, max(1.0, width), root=source.ref.resolve(self.document))
            if not len(cell) and source.text:
                add_text(node(cell, "text:p", {"text:style-name": TABLE_TEXT}), source.text)
            return {source.ref.cref}
        style = TABLE_HEAD if header else TABLE_TEXT
        paragraph = node(cell, "text:p", {"text:style-name": style})
        if source is not None:
            add_text(paragraph, source.text)
        return set()

    def _write_cell_fallback(self, target: Element, source: TableCell, width: float) -> None:
        if isinstance(source, RichTableCell):
            before = len(target)
            root = source.ref.resolve(self.document)
            self._write_attachment(target, root, width, keep_caption_style=False)
            if len(target) > before:
                return
        if source.text:
            add_text(node(target, "text:p", {"text:style-name": STANDARD}), source.text)

    def _write_picture(self, target: Element, item: PictureItem, max_width: float) -> None:
        image = item.get_image(self.document)
        if image is None or image.width == 0 or image.height == 0:
            return
        if image.mode not in ("RGB", "RGBA"):
            image = image.convert("RGBA" if image.has_transparency_data else "RGB")

        dpi = item.image.dpi if item.image is not None and item.image.dpi > 0 else 72
        width = min(max_width, image.width / dpi * _CM_PER_INCH)
        height = width * image.height / image.width
        name = f"Pictures/image{len(self.pictures) + 1}.png"
        with BytesIO() as stream:
            image.save(stream, format="PNG")
            self.pictures[name] = stream.getvalue()

        paragraph = node(target, "text:p", {"text:style-name": PICTURE})
        frame = node(
            paragraph,
            "draw:frame",
            {
                "draw:style-name": "Frame",
                "draw:name": f"Image{len(self.pictures)}",
                "text:anchor-type": "as-char",
                "svg:width": f"{width:.3f}cm",
                "svg:height": f"{height:.3f}cm",
            },
        )
        node(frame, "draw:image", {**_EMBED, "xlink:href": name})


def _add_runs(paragraph: Element, item: TextItem) -> None:
    formatting = item.formatting
    bold = formatting is not None and bool(formatting.bold)
    italic = formatting is not None and bool(formatting.italic)
    if bold or italic:
        style = BOLD_ITALIC if bold and italic else BOLD if bold else ITALIC
        paragraph = node(paragraph, "text:span", {"text:style-name": style})
    add_text(paragraph, item.text)


def _marker_number(marker: str) -> int | None:
    """Return the number of a marker such as ``3.`` or ``(3)``, or None for ``a)`` and ``iv.``."""
    match = _NUMBER_MARKER.fullmatch(marker)
    return int(match[1]) if match else None


def _cells_in_reading_order(item: TableItem) -> list[TableCell]:
    return sorted(
        item.data.table_cells,
        key=lambda cell: (cell.start_row_offset_idx, cell.start_col_offset_idx),
    )


class _Layout(NamedTuple):
    """Where the cells of a table go: by first slot, the slots they cover, and the strays."""

    placed: dict[tuple[int, int], tuple[TableCell, int, int]]
    covered: set[tuple[int, int]]
    unplaced: list[TableCell]


def _layout(item: TableItem, rows: int, cols: int) -> _Layout:
    """Give every cell its slots; a cell outside the grid or overlapping another is unplaced."""
    layout = _Layout({}, set(), [])
    occupied: set[tuple[int, int]] = set()
    for cell in _cells_in_reading_order(item):
        row = cell.start_row_offset_idx
        col = cell.start_col_offset_idx
        end_row = min(cell.end_row_offset_idx, rows)
        end_col = min(cell.end_col_offset_idx, cols)
        slots = {(r, c) for r in range(row, end_row) for c in range(col, end_col)}
        if not (0 <= row < end_row and 0 <= col < end_col) or not occupied.isdisjoint(slots):
            layout.unplaced.append(cell)
            continue
        occupied |= slots
        layout.placed[row, col] = (cell, end_row, end_col)
        layout.covered.update(slots - {(row, col)})
    return layout
