# ruff: noqa: E501
"""Test reading the official Docling catalogue page, without the network."""

import pytest

from scripts import build_model_catalog as build

PAGE = """
<article>
<h2>Stages and Models Overview</h2>
<table>
<tr><th>Stage</th><th>Model Family</th><th>Models</th></tr>
<tr><td>Layout<br>Document structure detection</td><td>Object Detection</td>
  <td><ul><li>docling-layout-heron \u2b50</li><li>docling-layout-v2 (legacy, no longer supported)</li></ul></td></tr>
<tr><td>Purpose: Detects document elements</td></tr>
<tr><td>VLM Convert<br>Full page conversion</td><td>VLMs</td><td><ul><li>Granite-Docling-258M</li></ul></td></tr>
<tr><td>Purpose: Converts entire pages</td></tr>
</table>
<h3>OCR Engines</h3>
<table>
<tr><th>OCR Engine</th><th>Backend</th><th>Language Support</th><th>Notes</th></tr>
<tr><td>EasyOCR</td><td>PyTorch</td><td>80+ languages</td><td>GPU-accelerated</td></tr>
</table>
<h4>VLM Convert Stage</h4>
<table>
<tr><th>Preset ID</th><th>Model</th><th>Parameters</th><th>Transformers</th><th>MLX</th><th>API</th><th>vLLM</th><th>Output Format</th></tr>
<tr><td>granite_docling</td><td>Granite-Docling-258M</td><td>258M</td><td>\u2705</td><td>\u2705</td><td>Ollama</td><td>\u274c</td><td>DocTags</td></tr>
<tr><td>gemma_12b</td><td>Gemma-3-12B</td><td>12B</td><td>\u274c</td><td>\u2705</td><td>\u274c</td><td>\u274c</td><td>Markdown</td></tr>
<tr><td>dolphin</td><td>Dolphin</td><td>-</td><td>\u2705</td><td>\u274c</td><td>\u274c</td><td>\u274c</td><td>Markdown</td></tr>
</table>
</article>
"""


def test_the_full_page_models_are_read_with_their_engines() -> None:
    """Take preset, size and the engine flags from the page table."""
    models = build.parse_full_page(build.parse_tables(PAGE))
    assert [m["id"] for m in models] == ["granite_docling", "gemma_12b", "dolphin"]
    granite, gemma, dolphin = models
    assert granite["params_m"] == 258 and granite["output"] == "DocTags"
    assert granite["engines"] == {"transformers": True, "mlx": True, "api": "Ollama", "vllm": False}
    assert gemma["engines"]["transformers"] is False and gemma["params_m"] == 12000
    assert dolphin["params_m"] is None and dolphin["params"] == ""


def test_building_blocks_and_ocr_engines_are_read_for_the_website() -> None:
    """Keep every stage's models, skipping legacy ones, and mark the default."""
    tables = build.parse_tables(PAGE)
    components, stages = build.parse_components(tables)
    assert [(c["stage"], c["name"], c["default"]) for c in components] == [
        ("layout", "docling-layout-heron", True)
    ]
    assert {s["id"]: s["purpose"] for s in stages}["layout"] == "Detects document elements"
    engines = build.parse_ocr_engines(tables)
    assert engines[0]["id"] == "ocr_easyocr" and engines[0]["note"] == "GPU-accelerated"


@pytest.mark.parametrize(
    ("params_m", "size_mb", "fit"),
    [
        (258, 525, "light"),
        (1300, 2600, "light"),
        (3000, 7500, "slow"),
        (12000, 25000, "heavy"),
        (800, 9000, "slow"),
        (400, 20000, "heavy"),
        (None, 500, "heavy"),
        (500, None, "heavy"),
    ],
)
def test_the_laptop_rating(params_m: float | None, size_mb: int | None, fit: str) -> None:
    """Judge by parameters and download size together; unknown means cautious."""
    assert build.rate(params_m, size_mb) == fit
