"""Build the cached Docling converters for the hare, the turtle and the extra full-page models.

Docling is imported only inside functions so that importing this module stays cheap.
"""

from __future__ import annotations

import gc
import logging
import os
import re
import threading
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from copy import copy
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from typing import TYPE_CHECKING

from PIL import Image

from .models import _GLM_MLX_REPO, _turtle_repo
from .settings import Language

_log = logging.getLogger(__name__)
_TRUNCATION_MARKER = " […]"
_cancel: threading.Event | None = None

if TYPE_CHECKING:
    from docling.datamodel.accelerator_options import AcceleratorOptions
    from docling.datamodel.base_models import Cluster, Page, Table
    from docling.datamodel.document import ConversionResult
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.datamodel.vlm_engine_options import (
        MlxVlmEngineOptions,
        TransformersVlmEngineOptions,
    )
    from docling.document_converter import DocumentConverter
    from docling.models.base_ocr_model import BaseOcrModel
    from docling.models.stages.vlm_convert.vlm_convert_model import VlmConvertModel
    from docling.pipeline.standard_pdf_pipeline import StandardPdfPipeline


class _Cancelled(Exception):
    """Raised inside a pipeline stage once a cancel request is seen."""


@contextmanager
def cancel_scope(event: threading.Event | None) -> Iterator[None]:
    """Make the pipelines stop at their next safe point once the event is set.

    Docling swallows exceptions raised in its progress callback, so the stages check the
    request themselves: a stopped stage fails its page without work. One conversion runs
    at a time, so a module variable serves Docling's worker threads.

    Args:
        event: The cancel request; None disables stopping.

    Yields:
        Nothing.
    """
    global _cancel
    _cancel = event
    try:
        yield
    finally:
        _cancel = None


def _stop_if_cancelled() -> None:
    if _cancel is not None and _cancel.is_set():
        raise _Cancelled


def _guarded(model: Callable[..., Iterable[Page]]) -> Callable[..., Iterable[Page]]:
    """Wrap a stage model so that it refuses its next batch once a cancel was requested."""

    def run(result: ConversionResult, pages: Iterable[Page]) -> Iterable[Page]:
        _stop_if_cancelled()
        return model(result, pages)

    return run


def _guard_stages(pipeline: StandardPdfPipeline) -> None:
    """Make every stage model of a built pipeline refuse its next batch after a cancel."""
    for stage in "preprocessing layout ocr table assemble".split():
        setattr(pipeline, f"{stage}_model", _guarded(getattr(pipeline, f"{stage}_model")))


def is_scanned_page(page: Page) -> bool:
    """Tell whether one bitmap covers at least 90% of the page, as in a scan.

    Args:
        page: A Docling page with an initialized backend.

    Returns:
        True for a scanned page; False when the page has no valid backend or size.
    """
    from docling_core.types.doc import BoundingBox

    backend, size = page._backend, page.size
    if backend is None or size is None or not backend.is_valid():
        return False
    bounds = BoundingBox(l=0, t=0, r=size.width, b=size.height)
    return any(
        bounds.intersection_area_with(bitmap) >= 0.9 * bounds.area()
        for bitmap in backend.get_bitmap_rects()
    )


def _release(cache: Callable[..., object]) -> None:
    """Drop a cached converter and its weights so two pipelines never stay resident."""
    if cache.cache_info().currsize:  # type: ignore[attr-defined]
        cache.cache_clear()  # type: ignore[attr-defined]
        gc.collect()


def hare_converter(root: Path, language: Language) -> DocumentConverter:
    """Return the cached standard-pipeline converter with RapidOCR.

    Only one speed's converter stays resident: building this one releases the turtle's.
    Scanned pages in a mixed PDF get full-page OCR; other pages keep native text.

    Args:
        root: Model directory used as Docling's ``artifacts_path``.
        language: App language that selects the RapidOCR recognizer.

    Returns:
        A converter for images and PDFs; the last combination is reused.
    """
    _release(_cached_turtle)
    _release(_cached_page_vlm)
    return _cached_hare(root, language)


def turtle_converter(root: Path) -> DocumentConverter:
    """Return the cached converter that reads Heron regions with GLM-OCR.

    Only one speed's converter stays resident: building this one releases the hare's.

    Args:
        root: Model directory used as Docling's ``artifacts_path``.

    Returns:
        A converter for images and PDFs; the last root is reused.
    """
    _release(_cached_hare)
    _release(_cached_page_vlm)
    return _cached_turtle(root)


def page_vlm_converter(root: Path, preset: str, engine: str) -> DocumentConverter:
    """Return the cached converter that reads whole pages with one extra catalogue model.

    Only one model's converter stays resident: building this one releases the others.

    Args:
        root: Model directory used as Docling's ``artifacts_path``.
        preset: The Docling full-page preset id, which is also the model id.
        engine: ``transformers`` or ``mlx``; the engine whose files were downloaded.

    Returns:
        A converter for images and PDFs; the last combination is reused.
    """
    _release(_cached_hare)
    _release(_cached_turtle)
    return _cached_page_vlm(root, preset, engine)


@lru_cache(maxsize=1)
def _cached_hare(root: Path, language: Language) -> DocumentConverter:
    from docling.datamodel.pipeline_options import OcrMode, PdfPipelineOptions, RapidOcrOptions
    from docling.pipeline.standard_pdf_pipeline import StandardPdfPipeline
    from transformers.utils.logging import disable_progress_bar

    class ScanAwarePipeline(StandardPdfPipeline):
        """Apply full-page OCR to scan pages within a mixed document."""

        def _init_models(self) -> None:
            super()._init_models()
            _guard_stages(self)

        def _make_ocr_model(
            self, art_path: Path | None
        ) -> Callable[[ConversionResult, Iterable[Page]], Iterable[Page]]:
            regional_ocr: BaseOcrModel = super()._make_ocr_model(art_path)
            full_page_ocr = copy(regional_ocr)
            full_page_ocr.options = regional_ocr.options.model_copy(
                update={"mode": OcrMode.FULL_PAGE}
            )

            def scan_aware_ocr(result: ConversionResult, pages: Iterable[Page]) -> Iterable[Page]:
                for page in pages:
                    ocr = full_page_ocr if is_scanned_page(page) else regional_ocr
                    yield from ocr(result, (page,))

            return scan_aware_ocr

    disable_progress_bar()
    options = PdfPipelineOptions(
        artifacts_path=root,
        do_ocr=True,
        do_table_structure=True,
        generate_picture_images=True,
        images_scale=1.0,
        # PP-OCRv6 uses one multilingual recognizer, including English.
        ocr_options=RapidOcrOptions(lang=[f"iso:{language}"], scale=1.5),
    )
    return _pdf_image_converter(ScanAwarePipeline, options)


def _pdf_image_converter(
    pipeline: type[StandardPdfPipeline], options: PdfPipelineOptions
) -> DocumentConverter:
    from docling.datamodel.base_models import InputFormat
    from docling.document_converter import DocumentConverter, ImageFormatOption, PdfFormatOption

    return DocumentConverter(
        allowed_formats=[InputFormat.IMAGE, InputFormat.PDF],
        format_options={
            InputFormat.IMAGE: ImageFormatOption(pipeline_cls=pipeline, pipeline_options=options),
            InputFormat.PDF: PdfFormatOption(pipeline_cls=pipeline, pipeline_options=options),
        },
    )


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

    truncated = content.endswith(_TRUNCATION_MARKER)
    if truncated:
        # Parse without the marker, then put it back on the last cell so the cut stays visible.
        content = content.removesuffix(_TRUNCATION_MARKER)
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
        data.table_cells[-1] = last.model_copy(update={"text": last.text + _TRUNCATION_MARKER})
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


def turtle_thread_count(cpus: int | None) -> int:
    """Choose Docling's thread count for turtle inference.

    Docling defaults to 4 threads. Half the logical CPUs approximates the physical cores
    and cut the scanned-invoice page from 214 s to 164 s with identical output.

    Args:
        cpus: Logical CPU count, or None when unknown.

    Returns:
        Half the CPUs, at least 4 and at most 8 (an unknown count counts as 8).
    """
    return max(4, min(8, (cpus or 8) // 2))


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
        content += _TRUNCATION_MARKER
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
        _stop_if_cancelled()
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


def _turtle_assembly(
    assemble: Callable[[ConversionResult, Iterable[Page]], Iterable[Page]], stage: VlmConvertModel
) -> Callable[[ConversionResult, Iterable[Page]], Iterable[Page]]:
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


def _turtle_engine_options(
    accelerator: AcceleratorOptions,
) -> MlxVlmEngineOptions | TransformersVlmEngineOptions:
    from docling.datamodel.vlm_engine_options import MlxVlmEngineOptions

    if _turtle_repo() == _GLM_MLX_REPO:
        return MlxVlmEngineOptions(repetition_penalty=1.1)
    return _transformers_options(accelerator)


def _transformers_options(accelerator: AcceleratorOptions) -> TransformersVlmEngineOptions:
    import torch
    from docling.datamodel.accelerator_options import AcceleratorDevice
    from docling.datamodel.vlm_engine_options import TransformersVlmEngineOptions
    from docling.utils.accelerator_utils import decide_device

    device = decide_device(
        accelerator.device, [AcceleratorDevice.CPU, AcceleratorDevice.CUDA, AcceleratorDevice.XPU]
    )
    # AVX2 CPUs emulate BF16 arithmetic. FP32 uses their native vector instructions.
    use_fp32 = device == "cpu" and torch.backends.cpu.get_cpu_capability() == "AVX2"
    return TransformersVlmEngineOptions(
        load_in_8bit=False, compile_model=False, torch_dtype="float32" if use_fp32 else None
    )


@lru_cache(maxsize=1)
def _cached_turtle(root: Path) -> DocumentConverter:
    from docling.datamodel.accelerator_options import AcceleratorOptions
    from docling.datamodel.pipeline_options import (
        LayoutObjectDetectionOptions,
        PdfPipelineOptions,
        VlmConvertOptions,
    )
    from docling.models.stages.vlm_convert.vlm_convert_model import VlmConvertModel
    from docling.pipeline.standard_pdf_pipeline import StandardPdfPipeline
    from transformers.utils.logging import disable_progress_bar

    class GlmOcrPipeline(StandardPdfPipeline):
        """Recognize Heron regions with GLM-OCR before Docling orders the page."""

        def _init_models(self) -> None:
            super()._init_models()
            engine = _turtle_engine_options(self.pipeline_options.accelerator_options)
            options = VlmConvertOptions.from_preset("glm_ocr", engine_options=engine)
            generation = {"extra_generation_config": {"repetition_penalty": 1.1}}
            options.model_spec = options.model_spec.model_copy(update=generation)
            stage = VlmConvertModel(
                enabled=True,
                enable_remote_services=False,
                artifacts_path=self.artifacts_path,
                options=options,
                accelerator_options=self.pipeline_options.accelerator_options,
            )
            self.assemble_model = _turtle_assembly(self.assemble_model, stage)
            _guard_stages(self)

    disable_progress_bar()
    threads = turtle_thread_count(os.cpu_count())
    options = PdfPipelineOptions(
        artifacts_path=root,
        accelerator_options=AcceleratorOptions(num_threads=threads),
        do_ocr=False,
        do_table_structure=False,
        generate_picture_images=True,
        layout_options=LayoutObjectDetectionOptions(keep_empty_clusters=True),
    )
    return _pdf_image_converter(GlmOcrPipeline, options)


@lru_cache(maxsize=1)
def _cached_page_vlm(root: Path, preset: str, engine: str) -> DocumentConverter:
    from docling.datamodel.accelerator_options import AcceleratorOptions
    from docling.datamodel.pipeline_options import VlmConvertOptions, VlmPipelineOptions
    from docling.datamodel.vlm_engine_options import MlxVlmEngineOptions
    from docling.pipeline.vlm_pipeline import VlmPipeline
    from transformers.utils.logging import disable_progress_bar

    class CancellablePipeline(VlmPipeline):
        """Read pages with the model and stop at the next page after a cancel request."""

        def __init__(self, pipeline_options: VlmPipelineOptions) -> None:
            super().__init__(pipeline_options)
            self.build_pipe = [_guarded(model) for model in self.build_pipe]

    disable_progress_bar()
    accelerator = AcceleratorOptions(num_threads=turtle_thread_count(os.cpu_count()))
    engine_options = (
        MlxVlmEngineOptions() if engine == "mlx" else _transformers_options(accelerator)
    )
    options = VlmPipelineOptions(
        artifacts_path=root,
        accelerator_options=accelerator,
        vlm_options=VlmConvertOptions.from_preset(preset, engine_options=engine_options),
    )
    return _pdf_image_converter(CancellablePipeline, options)  # type: ignore[arg-type]
