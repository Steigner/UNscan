"""Build the cached Docling converters for the hare, the turtle and the extra full-page models.

Docling is imported only inside functions so that importing this module stays cheap.
"""

from __future__ import annotations

import gc
import os
from collections.abc import Callable, Iterable
from copy import copy
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

from . import fast_options
from .fast_options import FastOptions
from .models import _GLM_MLX_REPO, _turtle_repo
from .pipeline_stages import cancel_scope as cancel_scope
from .pipeline_stages import guard_stages, guarded, is_scanned_page
from .settings import Language
from .turtle_regions import keep_formula_text, turtle_assembly

if TYPE_CHECKING:
    from docling.datamodel.accelerator_options import AcceleratorOptions
    from docling.datamodel.base_models import Page
    from docling.datamodel.document import ConversionResult
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.datamodel.vlm_engine_options import (
        MlxVlmEngineOptions,
        TransformersVlmEngineOptions,
    )
    from docling.document_converter import DocumentConverter
    from docling.models.base_ocr_model import BaseOcrModel
    from docling.pipeline.standard_pdf_pipeline import StandardPdfPipeline


def _release(cache: Callable[..., object]) -> None:
    """Drop a cached converter and its weights so two pipelines never stay resident."""
    if cache.cache_info().currsize:  # type: ignore[attr-defined]
        cache.cache_clear()  # type: ignore[attr-defined]
        gc.collect()


def hare_converter(
    root: Path, language: Language, options: FastOptions | None = None
) -> DocumentConverter:
    """Return the cached standard-pipeline converter with the Fast model's chosen readers.

    Only one speed's converter stays resident: building this one releases the turtle's.
    Scanned pages in a mixed PDF get full-page OCR; other pages keep native text.

    Args:
        root: Model directory used as Docling's ``artifacts_path``.
        language: Preferred language of the text reader.
        options: The text, table and formula readers (see ``fast_options``); the defaults when
            None.

    Returns:
        A converter for images and PDFs; the last combination is reused.
    """
    _release(_cached_turtle)
    _release(_cached_page_vlm)
    return _cached_hare(root, language, options or FastOptions())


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
def _cached_hare(root: Path, language: Language, fast: FastOptions) -> DocumentConverter:
    from docling.datamodel.pipeline_options import OcrMode, PdfPipelineOptions
    from docling.pipeline.standard_pdf_pipeline import StandardPdfPipeline
    from transformers.utils.logging import disable_progress_bar

    class ScanAwarePipeline(StandardPdfPipeline):
        """Apply full-page OCR to scan pages within a mixed document."""

        def _init_models(self) -> None:
            super()._init_models()
            guard_stages(self)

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
        ocr_options=fast_options.ocr_options(fast.reader, root, language),
        table_structure_options=fast_options.table_options(fast.tables),
        do_code_enrichment=fast.formulas,
        do_formula_enrichment=fast.formulas,
    )
    if fast.formulas:
        engine = _transformers_options(options.accelerator_options)
        options.code_formula_options = fast_options.code_formula_options(engine)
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


def html_converter() -> DocumentConverter:
    """Read cleaned HTML and its inlined pictures."""
    from docling.datamodel.backend_options import HTMLBackendOptions
    from docling.datamodel.base_models import InputFormat
    from docling.document_converter import DocumentConverter, HTMLFormatOption

    # A 10 MiB picture fits in Docling's 20 MiB data URI limit, even with base64.
    options = HTMLBackendOptions(
        fetch_images=True,
        enable_remote_fetch=False,
        enable_local_fetch=False,
        infer_furniture=False,
        add_title=False,
    )
    return DocumentConverter(
        allowed_formats=[InputFormat.HTML],
        format_options={InputFormat.HTML: HTMLFormatOption(backend_options=options)},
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
            self.assemble_model = turtle_assembly(self.assemble_model, stage)
            guard_stages(self)

        def _assemble_document(self, conv_res: ConversionResult) -> ConversionResult:
            conv_res = super()._assemble_document(conv_res)
            keep_formula_text(conv_res.document)
            return conv_res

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
            self.build_pipe = [guarded(model) for model in self.build_pipe]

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
