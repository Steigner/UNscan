"""Check the reader of formulas that KaTeX drew without MathML (web/browser/formulas.js).

katex_markup.json holds what KaTeX 0.19 draws for each source. The script reads it back in
headless Microsoft Edge, the engine of the built-in browser on Windows.
"""

import html
import json
import re
import subprocess
from pathlib import Path

import pytest

from unscan.equations import omml

SCRIPT = Path(__file__).parents[1] / "src" / "unscan" / "web" / "browser" / "formulas.js"
CASES = json.loads(Path(__file__).with_name("katex_markup.json").read_text(encoding="utf-8"))
EDGE = next(
    (
        path
        for path in (
            Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
            Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        )
        if path.is_file()
    ),
    None,
)
EXPECTED = [
    r"\lambda = \frac{v}{f}",
    r"0{,}1 \, \text{s}",
    r"v_{\text{vzduch}}^{2}",
    r"\sqrt[3]{x + 1}",
    r"\vec{F} = m \overrightarrow{A B}",
    r"\left| \frac{\frac{a}{b}}{\frac{c}{d}} \right|",
    r"\sum_{i = 1}^{n} \log x_{i}",
    r"\begin{cases} x & x > 0 \\ - x & x < 0 \end{cases}",
    r"\binom{n}{k} + y''",
    r"\mathrm{H}_{2} + \mathrm{A} \rightleftharpoons \mathrm{B}",
    r"\text{a\textbackslash{}b \#1 \textasciicircum{}\textasciitilde{} 5\%}",
    r"A \backslash B",
]


@pytest.fixture(scope="module")
def read_back(tmp_path_factory: pytest.TempPathFactory) -> list[str]:
    """Return the TeX the script reads from each stored formula."""
    if EDGE is None:
        pytest.skip("needs Microsoft Edge")
    folder = tmp_path_factory.mktemp("formulas")
    markup = json.dumps([case["markup"] for case in CASES]).replace("</", "<\\/")
    page = folder / "page.html"
    page.write_text(
        f'<!doctype html><meta charset="utf-8"><body><pre id="out"></pre>'
        f'<script src="{SCRIPT.as_uri()}"></script><script>'
        f"const read = {markup}.map((markup) => {{"
        "const holder = document.createElement('div'); holder.innerHTML = markup;"
        "return window.__unscanKatex(holder.firstElementChild).tex; });"
        "document.getElementById('out').textContent = JSON.stringify(read);</script>",
        encoding="utf-8",
    )
    command = [
        str(EDGE),
        "--headless",
        "--disable-gpu",
        "--no-first-run",
        "--allow-file-access-from-files",
        f"--user-data-dir={folder / 'profile'}",
        "--dump-dom",
        page.as_uri(),
    ]
    dom = subprocess.run(command, capture_output=True, check=True, timeout=60).stdout
    found = re.search(r'<pre id="out">(.*?)</pre>', dom.decode("utf-8"), re.DOTALL)
    return json.loads(html.unescape(found[1]))


@pytest.mark.parametrize("index", range(len(EXPECTED)), ids=[case["source"] for case in CASES])
def test_drawn_formula_is_read_back_as_an_equation(read_back: list[str], index: int) -> None:
    """A drawn formula comes back with its parts in reading order, ready for Word."""
    assert read_back[index] == EXPECTED[index]
    assert omml(read_back[index]) is not None
