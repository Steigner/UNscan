"""Read the page regions Heron found with GLM-OCR, for the Thorough (turtle) model.

``pipelines`` builds the converter; this module crops each text, table and formula region, asks
GLM-OCR to read it and puts the answer where Docling's page assembly expects it. Docling is
imported only inside functions so that importing this module stays cheap.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Iterable
from io import BytesIO
from typing import TYPE_CHECKING

from PIL import Image

from .pipeline_stages import is_scanned_page, stop_if_cancelled

_log = logging.getLogger(__name__)
TRUNCATION_MARKER = " […]"

if TYPE_CHECKING:
    from docling.datamodel.base_models import Cluster, Page, Table
    from docling.datamodel.document import ConversionResult
    from docling.models.stages.vlm_convert.vlm_convert_model import VlmConvertModel
    from docling_core.types.doc import DoclingDocument


def turtle_image_scale(width: float, height: float) -> float:
    """Compute the render scale for turtle page images.

    Args:
        width: Page width in points.
        height: Page height in points.

    Returns:
        The smaller of 2 and the factor that makes the long side 2,000 px.
    """
    return min(2.0, 2000 / max(width, height))


def _turtle_table(page: Page, cluster: Cluster, content: str) -> Table:
    from docling.backend.md_backend import MarkdownDocumentBackend
    from docling.datamodel.base_models import InputFormat, Table
    from docling.datamodel.document import InputDocument
    from docling_core.transforms.serializer.markdown import MarkdownDocSerializer
    from docling_core.types.doc import TableCell, TableData

    truncated = content.endswith(TRUNCATION_MARKER)
    if truncated:
        # Parse without the marker, then put it back on the last cell so the cut stays visible.
        content = content.removesuffix(TRUNCATION_MARKER)
    markdown = re.sub(r"^```\w*\r?\n|```$", "", content)
    stream = BytesIO(markdown.encode("utf-8"))
    source = InputDocument(
        path_or_stream=stream,
        format=InputFormat.MD,
        filename="table.md",
        backend=MarkdownDocumentBackend,
    )
    backend = MarkdownDocumentBackend(in_doc=source, path_or_stream=stream)
    try:
        parsed = backend.convert()
    finally:
        backend.unload()
    if parsed.tables:
        # Rich cell references point into the temporary parser document.
        serializer = MarkdownDocSerializer(doc=parsed)
        cells = []
        row_offset = 0
        for item in parsed.tables:
            for cell in item.data.table_cells:
                # `_get_text` is a private docling-core API: pinned by uv.lock and covered
                # by the slow table test.
                values = cell.model_dump(exclude={"ref"})
                values.update(
                    text=cell._get_text(parsed, doc_serializer=serializer),
                    start_row_offset_idx=cell.start_row_offset_idx + row_offset,
                    end_row_offset_idx=cell.end_row_offset_idx + row_offset,
                )
                cells.append(TableCell.model_validate(values))
            row_offset += item.data.num_rows
        data = TableData(
            num_rows=row_offset,
            num_cols=max(item.data.num_cols for item in parsed.tables),
            table_cells=cells,
        )
    else:
        cell = TableCell(
            text=parsed.export_to_text().strip() or content,
            start_row_offset_idx=0,
            end_row_offset_idx=1,
            start_col_offset_idx=0,
            end_col_offset_idx=1,
        )
        data = TableData(num_rows=1, num_cols=1, table_cells=[cell])
    if truncated and data.table_cells:
        last = data.table_cells[-1]
        data.table_cells[-1] = last.model_copy(update={"text": last.text + TRUNCATION_MARKER})
    return Table(
        id=cluster.id,
        label=cluster.label,
        cluster=cluster,
        page_no=page.page_no,
        otsl_seq=[],
        num_rows=data.num_rows,
        num_cols=data.num_cols,
        table_cells=data.table_cells,
    )


def turtle_text_scale(width: float, height: float) -> float:
    """Compute the render scale for a text crop handed to GLM-OCR.

    Small text lines read best when enlarged: on the Czech screenshot, 4x crops gave the
    lowest error rate and the right heading, while native-size and 1.2-2x crops did not.

    Args:
        width: Crop width in page units.
        height: Crop height in page units.

    Returns:
        The smaller of 4 and the factor that makes the crop's long side 2,000 px.
    """
    return min(4.0, 2000 / max(width, height, 1.0))


def _turtle_crop(page: Page, cluster: Cluster, scale: float, text: bool) -> Image.Image | None:
    from docling_core.types.doc import BoundingBox

    if page.size is None:
        return None
    box, pad = cluster.bbox, min(4.0, 2 / scale)
    x_pad, y_pad = (6.0, 3.0) if text else (pad, pad)
    crop = BoundingBox(
        l=max(0, box.l - x_pad),
        t=max(0, box.t - y_pad),
        r=min(page.size.width, box.r + x_pad),
        b=min(page.size.height, box.b + y_pad),
    )
    if text:
        scale = turtle_text_scale(crop.width, crop.height)
    image = page.get_image(scale=scale, cropbox=crop)
    if image is not None and max(image.size) > 2000:
        image.thumbnail((2000, 2000), Image.Resampling.LANCZOS)
    return image


def _add_page_cluster_if_unreadable(page: Page) -> None:
    """Heron may see a small text snippet as a picture; read such a page as a whole."""
    from docling.datamodel.base_models import Cluster
    from docling_core.types.doc import BoundingBox, DocItemLabel

    layout = page.predictions.layout
    if layout is None or page.size is None:
        return
    if all(cluster.label == DocItemLabel.PICTURE for cluster in layout.clusters):
        width, height = page.size.as_tuple()
        bounds = BoundingBox(l=0, t=0, r=width, b=height)
        free_id = max((cluster.id for cluster in layout.clusters), default=-1) + 1
        layout.clusters.append(Cluster(id=free_id, label=DocItemLabel.TEXT, bbox=bounds))


def _region_prompt(cluster: Cluster, scan: bool, text_prompt: str) -> str | None:
    from docling.models.base_layout_model import TABLE_LABELS, TEXT_ELEM_LABELS
    from docling_core.types.doc import DocItemLabel

    if cluster.label in TABLE_LABELS:
        return "Table Recognition:"
    if cluster.label == DocItemLabel.FORMULA:
        return "Formula Recognition:"
    if cluster.label in TEXT_ELEM_LABELS and (scan or not cluster.cells):
        return text_prompt
    return None


def _read_region(stage: VlmConvertModel, image: Image.Image, prompt: str, where: str) -> str:
    """Run GLM-OCR on one crop; a cut-off reading keeps its text and ends with a marker."""
    from docling.datamodel.base_models import VlmStopReason

    prediction = next(stage.process_images((image,), prompt=prompt))
    if prediction.stop_reason == VlmStopReason.INFERENCE_ERROR:
        raise RuntimeError(f"GLM-OCR: {prediction.stop_reason}")
    content = prediction.text.strip()
    if prediction.stop_reason == VlmStopReason.LENGTH:
        _log.warning("GLM-OCR reached its token limit on %s; keeping the partial text.", where)
        content += TRUNCATION_MARKER
    return content


def _recognize_turtle_page(page: Page, stage: VlmConvertModel) -> dict[int, str]:
    from docling.datamodel.base_models import TableStructurePrediction

    backend, layout = page._backend, page.predictions.layout
    if layout is None or page.size is None or backend is None or not backend.is_valid():
        return {}
    _add_page_cluster_if_unreadable(page)
    scan = is_scanned_page(page)
    scale = turtle_image_scale(*page.size.as_tuple())
    text_prompt = stage.options.model_spec.prompt
    texts: dict[int, str] = {}
    tables = TableStructurePrediction()
    for cluster in layout.clusters:
        stop_if_cancelled()
        prompt = _region_prompt(cluster, scan, text_prompt)
        if prompt is None:
            continue
        image = _turtle_crop(page, cluster, scale, text=prompt == text_prompt)
        if image is None or min(image.size) == 0:
            continue
        content = _read_region(stage, image, prompt, f"page {page.page_no}, region {cluster.id}")
        if prompt == "Table Recognition:":
            tables.table_map[cluster.id] = _turtle_table(page, cluster, content)
        else:
            markup = (
                r"^\$\$?|\$\$?$|^\\\[|\\\]$"
                if prompt == "Formula Recognition:"
                else r"^(?:#{1,6}|[-*+]) +"
            )
            texts[cluster.id] = re.sub(markup, "", content).strip()
    page.predictions.tablestructure = tables
    return texts


def turtle_assembly(
    assemble: Callable[[ConversionResult, Iterable[Page]], Iterable[Page]], stage: VlmConvertModel
) -> Callable[[ConversionResult, Iterable[Page]], Iterable[Page]]:
    """Wrap Docling's page assembly so that it uses GLM-OCR's reading of each region."""
    from docling.datamodel.base_models import TextElement

    def recognize(result: ConversionResult, pages: Iterable[Page]) -> Iterable[Page]:
        for page in pages:
            texts = _recognize_turtle_page(page, stage)
            for assembled in assemble(result, (page,)):
                if assembled.assembled is not None:
                    for element in assembled.assembled.elements:
                        if isinstance(element, TextElement) and element.id in texts:
                            element.text = texts[element.id]
                yield assembled

    return recognize


def keep_formula_text(document: DoclingDocument) -> None:
    """Keep GLM-OCR's reading of each formula as the formula's text.

    Docling builds a formula with empty text and the page's own text as ``orig``, waiting for a
    formula reader to fill in the text. Here GLM-OCR already read the region, so ``orig`` holds
    its LaTeX.
    """
    from docling_core.types.doc import DocItemLabel

    for item in document.texts:
        if item.label == DocItemLabel.FORMULA and not item.text and item.orig:
            item.text = item.orig
