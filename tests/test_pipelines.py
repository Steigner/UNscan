"""Test the converter helpers that need no models."""

import gc
import logging
import subprocess
import sys
import threading
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import pytest
from docling.datamodel.base_models import Cluster, VlmStopReason
from docling_core.types.doc import BoundingBox, DocItemLabel, Size
from PIL import Image

from unscan import pipeline_stages, pipelines, turtle_regions
from unscan.fast_options import FastOptions
from unscan.pipelines import hare_converter, turtle_converter, turtle_thread_count
from unscan.turtle_regions import turtle_image_scale, turtle_text_scale


def test_turtle_page_images_are_downscaled() -> None:
    assert turtle_image_scale(4000, 3000) == 0.5
    assert turtle_image_scale(3000, 4000) == 0.5
    assert turtle_image_scale(800, 600) == 2.0


def test_turtle_text_crops_are_enlarged_within_the_size_cap() -> None:
    assert turtle_text_scale(500, 20) == 4.0
    assert turtle_text_scale(1000, 50) == 2.0
    assert turtle_text_scale(5000, 800) == 0.4
    assert 600 * turtle_text_scale(600, 40) <= 2000
    assert turtle_text_scale(0, 0) == 4.0


@pytest.mark.parametrize(
    ("cpus", "threads"), [(None, 4), (2, 4), (8, 4), (12, 6), (16, 8), (64, 8)]
)
def test_turtle_thread_count(cpus: int | None, threads: int) -> None:
    assert turtle_thread_count(cpus) == threads


def test_importing_the_converters_does_not_load_docling() -> None:
    code = (
        "import sys, unscan.convert, unscan.pipelines;"
        "assert not [m for m in sys.modules if m.split('.')[0] in {'docling', 'huggingface_hub'}]"
    )
    subprocess.run([sys.executable, "-c", code], check=True)


def _fake_builders(monkeypatch: pytest.MonkeyPatch) -> None:
    @lru_cache(maxsize=1)
    def build_hare(root: object, language: object, fast: object) -> object:
        return object()

    @lru_cache(maxsize=1)
    def build_turtle(root: object) -> object:
        return object()

    @lru_cache(maxsize=1)
    def build_page(root: object, preset: object, engine: object) -> object:
        return object()

    monkeypatch.setattr(pipelines, "_cached_hare", build_hare)
    monkeypatch.setattr(pipelines, "_cached_turtle", build_turtle)
    monkeypatch.setattr(pipelines, "_cached_page_vlm", build_page)


@pytest.mark.parametrize("first", ["hare", "turtle"])
def test_only_one_speed_stays_cached(monkeypatch: pytest.MonkeyPatch, first: str) -> None:
    _fake_builders(monkeypatch)
    collected: list[bool] = []
    monkeypatch.setattr(gc, "collect", lambda *args: collected.append(True) or 0)
    builds = {
        "hare": lambda: hare_converter("models", "en"),
        "turtle": lambda: turtle_converter("models"),
    }
    caches = {"hare": pipelines._cached_hare, "turtle": pipelines._cached_turtle}
    second = "turtle" if first == "hare" else "hare"

    first_converter = builds[first]()
    assert builds[first]() is first_converter
    assert not collected
    builds[second]()

    assert caches[first].cache_info().currsize == 0
    assert caches[second].cache_info().currsize == 1
    assert collected
    assert builds[first]() is not first_converter
    assert caches[second].cache_info().currsize == 0


def _page(clusters: list[Cluster]) -> SimpleNamespace:
    layout = SimpleNamespace(clusters=clusters)
    backend = SimpleNamespace(is_valid=lambda: True, get_bitmap_rects=lambda: [])
    return SimpleNamespace(
        page_no=3,
        size=Size(width=200, height=100),
        _backend=backend,
        predictions=SimpleNamespace(layout=layout, tablestructure=None),
        get_image=lambda scale, cropbox: Image.new("RGB", (80, 20), "white"),
    )


def _stage(stop_reason: VlmStopReason, text: str = "partial text") -> SimpleNamespace:
    prediction = SimpleNamespace(stop_reason=stop_reason, text=text)
    return SimpleNamespace(
        options=SimpleNamespace(model_spec=SimpleNamespace(prompt="Text Recognition:")),
        process_images=lambda images, prompt: iter([prediction]),
    )


def _text_cluster(cluster_id: int = 0) -> Cluster:
    bbox = BoundingBox(l=10, t=10, r=150, b=30)
    return Cluster(id=cluster_id, label=DocItemLabel.TEXT, bbox=bbox)


def test_region_cut_by_the_token_limit_keeps_text_and_marks_it(
    caplog: pytest.LogCaptureFixture,
) -> None:
    page = _page([_text_cluster()])

    with caplog.at_level(logging.WARNING, logger="unscan.pipelines"):
        texts = turtle_regions._recognize_turtle_page(page, _stage(VlmStopReason.LENGTH))

    assert texts == {0: "partial text […]"}
    assert "page 3, region 0" in caplog.text


def test_region_with_an_inference_error_still_fails() -> None:
    page = _page([_text_cluster()])

    with pytest.raises(RuntimeError, match="GLM-OCR"):
        turtle_regions._recognize_turtle_page(page, _stage(VlmStopReason.INFERENCE_ERROR))


def test_finished_region_has_no_marker() -> None:
    page = _page([_text_cluster()])

    texts = turtle_regions._recognize_turtle_page(
        page, _stage(VlmStopReason.END_OF_SEQUENCE, "# Done")
    )

    assert texts == {0: "Done"}


@pytest.mark.parametrize("picture_ids", [[], [0], [0, 4]])
def test_page_with_only_pictures_is_read_as_a_whole(picture_ids: list[int]) -> None:
    bbox = BoundingBox(l=10, t=10, r=50, b=30)
    pictures = [Cluster(id=i, label=DocItemLabel.PICTURE, bbox=bbox) for i in picture_ids]
    page = _page(pictures)

    texts = turtle_regions._recognize_turtle_page(
        page, _stage(VlmStopReason.END_OF_SEQUENCE, "INVOICE")
    )

    page_cluster = page.predictions.layout.clusters[-1]
    assert page_cluster.label == DocItemLabel.TEXT
    assert page_cluster.id == max([*picture_ids, -1]) + 1
    assert page_cluster.bbox.as_tuple() == (0, 0, 200, 100)
    assert texts == {page_cluster.id: "INVOICE"}


@pytest.mark.parametrize(
    "cut",
    ["| a | b |\n|---|---|\n| 1 | 2 |", "| a | b |\n|---|---|\n| 1 | 2"],
    ids=["after-pipe", "mid-cell"],
)
def test_cut_table_keeps_the_marker_in_its_last_cell(cut: str) -> None:
    cluster = Cluster(id=0, label=DocItemLabel.TABLE, bbox=BoundingBox(l=0, t=0, r=10, b=10))
    content = cut + turtle_regions.TRUNCATION_MARKER

    table = turtle_regions._turtle_table(SimpleNamespace(page_no=1), cluster, content)

    assert table.num_cols == 2
    assert table.table_cells[-1].text == "2 […]"


def test_page_with_a_text_region_gets_no_extra_cluster() -> None:
    page = _page([_text_cluster()])

    turtle_regions._recognize_turtle_page(page, _stage(VlmStopReason.END_OF_SEQUENCE))

    assert len(page.predictions.layout.clusters) == 1


def _regions(count: int) -> list[Cluster]:
    return [_text_cluster(index) for index in range(count)]


def test_turtle_stops_between_regions_once_cancelled() -> None:
    cancel = threading.Event()
    read: list[str] = []

    def process_images(images: object, prompt: str) -> object:
        read.append(prompt)
        cancel.set()  # The user cancels while the first region is being read.
        return iter([SimpleNamespace(stop_reason=VlmStopReason.END_OF_SEQUENCE, text="text")])

    stage = _stage(VlmStopReason.END_OF_SEQUENCE)
    stage.process_images = process_images

    with pipelines.cancel_scope(cancel), pytest.raises(pipeline_stages._Cancelled):
        turtle_regions._recognize_turtle_page(_page(_regions(4)), stage)

    assert len(read) == 1


def test_cancel_scope_is_inactive_outside_its_block() -> None:
    cancel = threading.Event()
    cancel.set()
    with pipelines.cancel_scope(cancel):
        pass

    texts = turtle_regions._recognize_turtle_page(_page(_regions(2)), _stage(VlmStopReason.LENGTH))

    assert sorted(texts) == [0, 1]


def _stage_models(**models: object) -> SimpleNamespace:
    names = "preprocessing layout ocr table assemble".split()
    pipeline = SimpleNamespace(
        **{f"{name}_model": models.get(name, lambda *_: []) for name in names}
    )
    pipeline.enrichment_pipe = []
    return pipeline


def test_guarded_stage_stops_the_remaining_pages_once_cancelled() -> None:
    cancel = threading.Event()
    processed: list[int] = []

    def layout(result: object, pages: list[int]) -> list[int]:
        processed.extend(pages)
        if pages == [2]:
            cancel.set()
        return pages

    pipeline = _stage_models(layout=layout)
    pipeline_stages.guard_stages(pipeline)
    failures = 0
    with pipelines.cancel_scope(cancel):
        for page in range(1, 6):
            try:
                pipeline.layout_model(None, [page])
            except pipeline_stages._Cancelled:
                failures += 1

    assert processed == [1, 2]
    assert failures == 3


def test_every_stage_model_is_guarded() -> None:
    pipeline = _stage_models()
    originals = {name: model for name, model in vars(pipeline).items() if name.endswith("_model")}
    cancel = threading.Event()
    cancel.set()

    pipeline_stages.guard_stages(pipeline)

    with pipelines.cancel_scope(cancel):
        for name, original in originals.items():
            assert getattr(pipeline, name) is not original
            with pytest.raises(pipeline_stages._Cancelled):
                getattr(pipeline, name)(None, [])


def test_the_page_reader_shares_the_one_model_rule(monkeypatch: pytest.MonkeyPatch) -> None:
    """Building it drops the built-in converters, and they drop it."""
    _fake_builders(monkeypatch)
    monkeypatch.setattr(gc, "collect", lambda *args: 0)
    hare = hare_converter("models", "en")
    page = pipelines.page_vlm_converter("models", "tiny_ocr", "transformers")
    assert pipelines.page_vlm_converter("models", "tiny_ocr", "transformers") is page
    assert pipelines._cached_hare.cache_info().currsize == 0
    turtle_converter("models")
    assert pipelines._cached_page_vlm.cache_info().currsize == 0
    assert hare_converter("models", "en") is not hare


def test_options_of_the_fast_model_get_their_own_cached_converter(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The same options reuse the converter; other options build a new one."""
    _fake_builders(monkeypatch)
    monkeypatch.setattr(gc, "collect", lambda *args: 0)
    turtle_converter("models")
    easy = hare_converter("models", "cs", FastOptions(reader="easyocr"))
    assert hare_converter("models", "cs", FastOptions(reader="easyocr")) is easy
    assert pipelines._cached_turtle.cache_info().currsize == 0
    assert hare_converter("models", "cs") is not easy


def test_the_formula_reader_is_guarded_and_keeps_what_docling_asks_for() -> None:
    """Docling calls it with keywords and also reads its other members."""
    cancel = threading.Event()
    calls: list[dict[str, object]] = []

    def read(**kwargs: object) -> list[object]:
        calls.append(kwargs)
        return []

    read.elements_batch_size = 4  # type: ignore[attr-defined]
    pipeline = _stage_models()
    pipeline.enrichment_pipe = [read]
    pipeline_stages.guard_stages(pipeline)
    guarded = pipeline.enrichment_pipe[0]
    with pipelines.cancel_scope(cancel):
        guarded(doc="d", element_batch=[1])
        cancel.set()
        with pytest.raises(pipeline_stages._Cancelled):
            guarded(doc="d", element_batch=[2])
    assert calls == [{"doc": "d", "element_batch": [1]}]
    assert guarded.elements_batch_size == 4


def test_the_hare_pipeline_hands_docling_the_chosen_readers(tmp_path: Path) -> None:
    """Text reader, table reader and the formula reader reach Docling's options."""
    from docling.datamodel.base_models import InputFormat

    def options(fast: FastOptions) -> object:
        converter = pipelines._cached_hare(tmp_path, "cs", fast)
        return converter.format_to_options[InputFormat.PDF].pipeline_options

    try:
        default = options(FastOptions())
        assert default.ocr_options.kind == "rapidocr" and default.ocr_options.model_size != "medium"
        assert default.table_structure_options.mode.value == "accurate"
        assert not default.do_formula_enrichment and not default.do_code_enrichment
        chosen = options(FastOptions("easyocr", "fast", formulas=True))
        assert chosen.ocr_options.kind == "easyocr"
        assert chosen.table_structure_options.mode.value == "fast"
        assert chosen.do_formula_enrichment and chosen.do_code_enrichment
        assert chosen.code_formula_options.model_spec.name == "CodeFormulaV2"
        assert chosen.code_formula_options.engine_options.engine_type.value == "transformers"
    finally:
        pipelines._cached_hare.cache_clear()


def test_thorough_keeps_glm_ocr_formulas_as_their_text() -> None:
    """Docling leaves a formula's text empty and puts the region's reading into ``orig``."""
    from docling_core.types.doc import DoclingDocument

    document = DoclingDocument(name="x")
    document.add_text(label=DocItemLabel.FORMULA, text="", orig="E = mc^2")
    document.add_text(label=DocItemLabel.FORMULA, text="", orig="")
    document.add_text(label=DocItemLabel.TEXT, text="", orig="kept as is")
    turtle_regions.keep_formula_text(document)
    assert [item.text for item in document.texts] == ["E = mc^2", "", ""]
