"""Tests for turning formula LaTeX into Office Math (OMML) for Word."""

import pytest
from lxml import etree

from unscan.equations import MATHML, OMML, formula_object, mathml, omml

M = {"m": OMML}


def _equation(latex: str, display: bool = True) -> etree._Element:
    result = omml(latex, display)
    assert result is not None
    return result


def _val(element: etree._Element, path: str) -> str | None:
    """Return the ``m:val`` of the first property at ``path`` below ``element``."""
    found = element.find(path, M)
    return None if found is None else found.get(f"{{{OMML}}}val")


def _texts(element: etree._Element) -> str:
    return "".join(element.xpath(".//m:t/text()", namespaces=M))


def test_display_formula_is_a_math_paragraph() -> None:
    """A formula of its own is a math paragraph; one inside a line is a bare equation."""
    display = _equation("a^2 + 8 = 12")
    assert etree.QName(display).localname == "oMathPara"
    assert _texts(display) == "a2+8=12"
    inline = _equation("x", display=False)
    assert etree.QName(inline).localname == "oMath"


@pytest.mark.parametrize("latex", ["", "   ", r"\frac{1}{", r"\{ broken \frac"])
def test_unreadable_latex_gives_none(latex: str) -> None:
    """LaTeX latex2mathml cannot read gives None, so the caller keeps it as text."""
    assert omml(latex) is None


def test_formula_nested_too_deep_gives_none() -> None:
    """Hundreds of nested brackets must not crash the export; the caller keeps the text."""
    assert omml("(" * 500 + "x" + ")" * 500) is None


def test_mathml_reads_latex() -> None:
    """MathML is the shared step, and ODF documents can hold it as it is."""
    math = mathml(r"\frac{a}{b}")
    assert math is not None
    assert etree.QName(math).localname == "math"
    assert mathml(r"\frac{") is None


def test_formula_object_guesses_a_size() -> None:
    """An OpenDocument formula object grows with its content and keeps its LaTeX."""
    small = formula_object("a")
    tall = formula_object(r"\frac{a}{b}")
    wide = formula_object("a + b + c + d")
    assert small is not None and tall is not None and wide is not None
    assert tall[2] > small[2]
    assert wide[1] > small[1]
    assert b'encoding="application/x-tex"' in tall[0]
    assert formula_object(r"\frac{") is None


@pytest.mark.parametrize(
    ("latex", "notation", "strikes"),
    [
        (r"\cancel{x}", "updiagonalstrike", ("strikeBLTR",)),
        (r"\bcancel{x}", "downdiagonalstrike", ("strikeTLBR",)),
        (r"\xcancel{x}", "updiagonalstrike downdiagonalstrike", ("strikeBLTR", "strikeTLBR")),
        (r"\boxed{x}", "box", ()),
    ],
)
def test_word_strikes_and_boxes_preserve_mathml_notation(
    latex: str, notation: str, strikes: tuple[str, ...]
) -> None:
    (box,) = _equation(latex).findall(".//m:borderBox", M)
    assert _texts(box) == "x"
    expected = (*strikes, "hideTop", "hideBot", "hideLeft", "hideRight") if strikes else ()
    assert {
        etree.QName(prop).localname: prop.get(f"{{{OMML}}}val")
        for prop in box.findall("m:borderBoxPr/*", M)
    } == dict.fromkeys(expected, "1")

    formula = formula_object(latex)
    assert formula is not None
    math = etree.fromstring(formula[0])
    assert math.find(".//{*}menclose").get("notation") == notation


def test_fraction_and_binomial() -> None:
    """A fraction has a numerator and a denominator; a binomial has no bar and grows brackets."""
    fraction = _equation(r"\frac{a}{b}").find(".//m:f", M)
    assert _texts(fraction.find("m:num", M)) == "a"
    assert _texts(fraction.find("m:den", M)) == "b"
    binomial = _equation(r"\binom{n}{k} = 1").find(".//m:d", M)
    assert _val(binomial, "m:dPr/m:begChr") == "("
    assert _val(binomial, "m:e/m:f/m:fPr/m:type") == "noBar"


def test_bracket_pairs_grow() -> None:
    """Each pair of brackets becomes a delimiter; a lone bar stays a character."""
    pairs = _equation("(a+b)(c+d)").findall(".//m:d", M)
    assert [_texts(pair) for pair in pairs] == ["a+b", "c+d"]
    (given,) = _equation("P(A|B)").findall(".//m:d", M)
    assert _texts(given) == "A|B"
    (absolute,) = _equation("|x| + 1").findall(".//m:d", M)
    assert _val(absolute, "m:dPr/m:endChr") == "|"


def test_left_right_and_cases() -> None:
    """A LaTeX left and right pair may be empty on one side; cases have no closing brace."""
    bar = _equation(r"\left. \frac{df}{dx} \right|_{x=0}").find(".//m:d", M)
    assert _val(bar, "m:dPr/m:begChr") == ""
    assert _val(bar, "m:dPr/m:endChr") == "|"
    cases = _equation(r"f(x) = \begin{cases} 1 & x > 0 \\ 0 & x \le 0 \end{cases}")
    brace = cases.xpath(".//m:d[m:e/m:m]", namespaces=M)[0]
    assert _val(brace, "m:dPr/m:begChr") == "{"
    assert _val(brace, "m:dPr/m:endChr") == ""
    assert len(brace.findall("m:e/m:m/m:mr", M)) == 2


def test_matrix_rows_and_cells() -> None:
    """A matrix keeps its rows and cells inside brackets that grow with it."""
    matrix = _equation(r"\begin{pmatrix} a & b \\ c & d \end{pmatrix}").find(".//m:d", M)
    rows = matrix.findall("m:e/m:m/m:mr", M)
    assert [[_texts(cell) for cell in row.findall("m:e", M)] for row in rows] == [
        ["a", "b"],
        ["c", "d"],
    ]


def test_big_operators_take_their_argument() -> None:
    """Sums go with limits above and below, integrals beside; each takes the next item."""
    total = _equation(r"\sum_{i=1}^{n} (a_i + b_i) = s").find(".//m:nary", M)
    assert _val(total, "m:naryPr/m:chr") == "∑"
    assert _val(total, "m:naryPr/m:limLoc") == "undOvr"
    assert _texts(total.find("m:sub", M)) == "i=1"
    assert _texts(total.find("m:sup", M)) == "n"
    assert _texts(total.find("m:e", M)) == "ai+bi"
    integral = _equation(r"\int f").find(".//m:nary", M)
    assert _val(integral, "m:naryPr/m:limLoc") == "subSup"
    assert _val(integral, "m:naryPr/m:subHide") == "1"
    assert _val(integral, "m:naryPr/m:supHide") == "1"


def test_function_names_and_limits() -> None:
    """sin and log are functions with an argument; lim has its limit below."""
    sine = _equation(r"\sin x + \cos(x) + \log_2 n")
    functions = sine.findall(".//m:func", M)
    assert [_texts(f.find("m:fName", M)) for f in functions] == ["sin", "cos", "log2"]
    assert functions[1].find("m:e/m:d", M) is not None
    assert _val(functions[0], "m:fName/m:r/m:rPr/m:sty") == "p"
    limit = _equation(r"\lim_{x \to 0} x").find(".//m:limLow", M)
    assert _texts(limit.find("m:e", M)) == "lim"
    assert _texts(limit.find("m:lim", M)) == "x→0"


def test_scripts() -> None:
    """Subscripts and superscripts keep their base."""
    both = _equation("x_i^2").find(".//m:sSubSup", M)
    assert [_texts(both.find(part, M)) for part in ("m:e", "m:sub", "m:sup")] == ["x", "i", "2"]
    assert _equation("e^{-x}").find(".//m:sSup", M) is not None


@pytest.mark.parametrize(
    ("latex", "path", "expected"),
    [
        (r"\hat{x}", ".//m:acc/m:accPr/m:chr", "̂"),
        (r"\vec{v}", ".//m:acc/m:accPr/m:chr", "⃗"),
        (r"\overline{AB}", ".//m:bar/m:barPr/m:pos", "top"),
        (r"\underbrace{a+b}_{c}", ".//m:groupChr/m:groupChrPr/m:pos", "bot"),
        (r"\overbrace{a+b}^{c}", ".//m:groupChr/m:groupChrPr/m:vertJc", "bot"),
        (r"\sqrt{x}", ".//m:rad/m:radPr/m:degHide", "1"),
    ],
)
def test_marks_over_and_under(latex: str, path: str, expected: str) -> None:
    """Accents, bars, braces and roots become their Office Math structures."""
    assert _val(_equation(latex), path) == expected


def test_root_with_index() -> None:
    """A root with an index keeps it as the degree."""
    root = _equation(r"\sqrt[3]{x}").find(".//m:rad", M)
    assert _texts(root.find("m:deg", M)) == "3"
    assert _texts(root.find("m:e", M)) == "x"


def test_text_and_spaces_keep_their_blanks() -> None:
    """Words stay upright and keep their spaces; LaTeX spaces become space characters."""
    equation = _equation(r"x \quad \text{if } y")
    runs = equation.findall(".//m:r", M)
    texts = ["".join(run.xpath("m:t/text()", namespaces=M)) for run in runs]
    assert texts[1].strip() == "" and texts[1]
    word = runs[texts.index("if\xa0")]  # latex2mathml writes the space as a no-break one
    assert _val(word, "m:rPr/m:sty") == "p"
    assert word.find("m:t", M).get("{http://www.w3.org/XML/1998/namespace}space") == "preserve"


@pytest.mark.parametrize(
    ("latex", "expected"),
    [
        (r"\text{50\%, \#1 \& a\_b}", "50%,\xa0#1\xa0&\xa0a_b"),
        (r"\text{a\{b\}c} = 1", "a{b}c=1"),
        (r"\text{x < 5}", "x\xa0<\xa05"),
        (r"\text{a\textbackslash{}b\textasciicircum{}c\textasciitilde d~e}", "a\\b^c~d\xa0e"),
        (r"\text{C:\new{}\,x}", "C:\\new\u2009x"),
        (r"a \\text{b}", "atextb"),  # a line break, then letters
    ],
)
def test_text_shows_the_characters_its_latex_stands_for(latex: str, expected: str) -> None:
    """latex2mathml copies a text's LaTeX as it is: escaped signs must come out plain."""
    assert _texts(_equation(latex)) == expected


def test_text_keeps_its_font_and_the_formula_object_its_latex() -> None:
    """Only the characters change: a bold text stays bold and ODF keeps the LaTeX as written."""
    math = mathml(r"\textbf{50\%}")
    assert math is not None
    word = math.find(f".//{{{MATHML}}}mtext")
    assert (word.text, word.get("mathvariant")) == ("50%", "bold")
    found = formula_object(r"\text{50\%}")
    assert found is not None
    assert b">50%</mtext>" in found[0] and rb"\text{50\%}</annotation>" in found[0]


def test_bold_and_blackboard_letters_keep_their_characters() -> None:
    """latex2mathml writes bold and blackboard letters as Unicode math letters; they are kept."""
    assert _texts(_equation(r"\mathbf{F} \in \mathbb{R}")) == "𝐅∈ℝ"
