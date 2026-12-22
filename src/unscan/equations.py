"""Turn the LaTeX of a formula into a native equation: MathML for ODF, Office Math (OMML) for Word.

A formula reader (CodeFormulaV2 in the Fast model, GLM-OCR in the Thorough one) writes LaTeX.
latex2mathml turns it into MathML, which ODF documents hold as a formula object. Word needs its
own Office Math, so this module translates the MathML elements latex2mathml writes into it.
Anything it does not know keeps its text, so a formula is never lost; LaTeX that cannot be read
at all comes back as None and the caller keeps the LaTeX as plain text.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable

from latex2mathml.converter import convert
from lxml import etree

from .odf import xml_safe

MATHML = "http://www.w3.org/1998/Math/MathML"
OMML = "http://schemas.openxmlformats.org/officeDocument/2006/math"
_log = logging.getLogger(__name__)
_PARSER = etree.XMLParser(resolve_entities=False, no_network=True)
_CM_PER_EM = 0.423  # 12 point
# Operators that Word draws as one big symbol with limits and an argument.
_INTEGRALS = set("∫∬∭∮∯∰")
_NARY = _INTEGRALS | set("∑∏∐⋀⋁⋂⋃⨀⨁⨂⨄⨆")
# Accents over a letter: the MathML character, and the combining character Word expects.
_ACCENTS = {
    "^": "̂",
    "ˆ": "̂",
    "¯": "̄",
    "~": "̃",
    "˜": "̃",
    "˙": "̇",
    "¨": "̈",
    "ˇ": "̌",
    "´": "́",
    "`": "̀",
    "˘": "̆",
    "→": "⃗",
    "←": "⃖",
}
_BARS = set("―‾_")  # \overline and \underline
_BRACES = {"⏞": ("top", "bot"), "⏟": ("bot", "top")}
_OPENING = {"(": ")", "[": "]", "{": "}", "|": "|", "‖": "‖", "⟨": "⟩", "⌊": "⌋", "⌈": "⌉"}
_SPACES = ((0.9, " "), (0.4, " "), (0.25, " "), (0.2, " "), (0.1, " "))


# The start of a text whose LaTeX latex2mathml copies as it is, up to the first "}". A backslash
# and the sign after it are skipped as a pair, so "\\text" is a line break and a word.
_TEXT_START = re.compile(r"\\[^a-zA-Z]|(\\(?:text(?:bf|it|md|normal|rm|sf|tt|up)?|mbox))\s*\{")
_TEXT_TOKEN = re.compile(r"\\([a-zA-Z]+)(\s*)|\\(.)|(.)", re.DOTALL)
# In text, a backslash makes these signs plain or writes a space; three signs have their own word.
_TEXT_ESCAPED = {**{sign: sign for sign in "#$%&_{}"}, " ": " ", ",": "\u2009"}
_TEXT_WORDS = {"textbackslash": "\\", "textasciicircum": "^", "textasciitilde": "~"}


def mathml(latex: str, display: bool = True) -> etree._Element | None:
    """Return a formula as a MathML ``<math>`` element, or None when the LaTeX cannot be read."""
    held, texts = _hold_texts(latex.strip())
    try:
        text = convert(held, display="block" if display else "inline")
        math = etree.fromstring(text.encode("utf-8"), _PARSER)
    except Exception:  # noqa: BLE001 - the reader may write LaTeX latex2mathml does not know
        _log.info("Keeping a formula as text: %r", latex[:200])
        return None
    for node in math.iter(f"{{{MATHML}}}mtext"):
        if node.text in texts:
            node.text = xml_safe(texts[node.text]).replace(" ", "\xa0")  # as latex2mathml does
    return math


def _hold_texts(latex: str) -> tuple[str, dict[str, str]]:
    r"""Put a placeholder in each text and return the characters the texts stand for.

    latex2mathml would show "50 \%" for "50 %", end a text at an escaped "}" and write "<" and
    "&" into its XML as they are, which makes the whole formula unreadable.
    """
    texts: dict[str, str] = {}
    parts: list[str] = []
    done = position = 0
    while (start := _TEXT_START.search(latex, position)) is not None:
        position = start.end()
        if not start[1]:
            continue
        read = _read_text(latex, position)
        if read is None:  # no closing "}": latex2mathml decides
            break
        key = f"unscantext{len(texts)}"
        texts[key], position = read
        parts += [latex[done : start.start()], start[1], "{", key, "}"]
        done = position
    return "".join([*parts, latex[done:]]), texts


def _read_text(latex: str, start: int) -> tuple[str, int] | None:
    """Read a text from just after its "{": the characters it stands for and where it ends."""
    characters: list[str] = []
    depth = 0
    for token in _TEXT_TOKEN.finditer(latex, start):
        word, blank, escaped, char = token.groups()
        if word is not None:  # a command this does not know stays as it is written
            characters.append(_TEXT_WORDS.get(word) or f"\\{word}{blank}")
        elif escaped is not None:
            characters.append(_TEXT_ESCAPED.get(escaped, "\\" + escaped))
        elif char == "{":
            depth += 1
        elif char == "}" and depth:
            depth -= 1
        elif char == "}":
            return "".join(characters), token.end()
        else:
            characters.append("\xa0" if char == "~" else char)
    return None


def omml(latex: str, display: bool = True) -> etree._Element | None:
    """Return a formula as Word's ``<m:oMathPara>`` (display) or ``<m:oMath>`` (in a line).

    Returns:
        The element for a Word paragraph, or None when the LaTeX cannot be read.
    """
    math = mathml(latex, display)
    if math is None or not len(math):
        return None
    try:
        equation = _m("oMath", *_sequence(math))
    except RecursionError:  # brackets hundreds of levels deep: keep the LaTeX as text
        _log.info("Keeping a deeply nested formula as text: %r", latex[:200])
        return None
    return _m("oMathPara", equation) if display else equation


def formula_object(latex: str, display: bool = True) -> tuple[bytes, float, float] | None:
    """Return a formula as the MathML file of an OpenDocument formula object, and its size.

    The LaTeX stays in the file as an annotation. The text that holds the object needs its size;
    this is only a guess from the characters and the stacking (LibreOffice lays formulas out
    itself), in centimetres at 12 point.

    Returns:
        The file's bytes, its width and its height, or None when the LaTeX cannot be read.
    """
    math = mathml(latex, display)
    if math is None or not len(math):
        return None
    width, height = _size(math)
    semantics = etree.Element(f"{{{MATHML}}}semantics")
    etree.SubElement(semantics, f"{{{MATHML}}}mrow").extend(list(math))
    annotation = etree.SubElement(semantics, f"{{{MATHML}}}annotation")
    annotation.set("encoding", "application/x-tex")
    annotation.text = xml_safe(latex.strip())
    math.append(semantics)
    content = etree.tostring(math, xml_declaration=True, encoding="UTF-8")
    return content, max(width, 1.0) * _CM_PER_EM, max(height, 1.2) * _CM_PER_EM


def _size(node: etree._Element) -> tuple[float, float]:
    """Guess a MathML node's width and height in em."""
    name = _name(node)
    if name in ("mi", "mn", "mo", "mtext"):
        text = (node.text or "").strip()
        return 0.55 * len(text) + (0.5 if name == "mo" else 0.0), 1.2
    if name == "mspace":
        return _em(node), 0.0
    parts = [_size(child) for child in _children(node) if _name(child) != "annotation"]
    if not parts:
        return 0.0, 0.0
    widths, heights = [part[0] for part in parts], [part[1] for part in parts]
    scripts = max(widths[1:], default=0.0) * 0.7
    if name == "mfrac":
        return max(widths) + 0.3, sum(heights) + 0.2
    if name in ("msub", "msup", "msubsup"):
        return widths[0] + scripts, heights[0] + 0.4 * (len(parts) - 1)
    if name in ("munder", "mover", "munderover"):
        return max(widths[0], scripts), heights[0] + 0.7 * sum(heights[1:])
    if name in ("msqrt", "mroot"):
        return sum(widths) + 1.0, max(heights) + 0.3
    if name == "mtable":
        return max(widths) + 0.5, sum(heights) + 0.2 * len(parts)
    if name == "mtr":
        return sum(widths) + 1.0 * (len(parts) - 1), max(heights)
    return sum(widths), max(heights)


def _em(node: etree._Element) -> float:
    match = re.fullmatch(r"\s*(-?[0-9.]+)\s*em\s*", node.get("width") or "")
    try:
        return float(match.group(1)) if match else 0.0
    except ValueError:  # such as "1.2.3em"
        return 0.0


# ----- building Office Math ---------------------------------------------------------------------


def _m(tag: str, *children: etree._Element, **values: str) -> etree._Element:
    """Make an Office Math element; ``values`` become ``m:val`` properties in its ``*Pr`` child."""
    element = etree.Element(f"{{{OMML}}}{tag}", nsmap={"m": OMML})
    if values:
        properties = etree.SubElement(element, f"{{{OMML}}}{tag}Pr")
        for name, value in values.items():
            etree.SubElement(properties, f"{{{OMML}}}{name}").set(f"{{{OMML}}}val", value)
    element.extend(children)
    return element


def _run(text: str, plain: bool = False) -> etree._Element:
    run = _m("r")
    if plain:  # upright, as for function names, words and numbers
        properties = etree.SubElement(run, f"{{{OMML}}}rPr")
        etree.SubElement(properties, f"{{{OMML}}}sty").set(f"{{{OMML}}}val", "p")
    content = etree.SubElement(run, f"{{{OMML}}}t")
    content.text = text
    if text != text.strip():
        content.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    return run


def _arg(tag: str, node: etree._Element | None) -> etree._Element:
    """Wrap a converted MathML node in an argument element such as ``<m:e>``."""
    return _m(tag, *(_convert(node) if node is not None else []))


# ----- reading MathML -----------------------------------------------------------------------------


def _name(node: etree._Element) -> str:
    return etree.QName(node).localname if isinstance(node.tag, str) else ""


def _text(node: etree._Element) -> str:
    return "".join(node.itertext()).strip()


def _children(node: etree._Element) -> list[etree._Element]:
    return [child for child in node if isinstance(child.tag, str)]


def _nary_symbol(node: etree._Element) -> str | None:
    """Return the big operator a node starts with (∑, ∫ …), alone or with limits."""
    name = _name(node)
    base = _children(node)[0] if name in _SCRIPTS and _children(node) else node
    text = _text(base)
    return text if _name(base) == "mo" and text in _NARY else None


def _is_function(node: etree._Element) -> bool:
    """Tell whether a node is a function name such as sin or log, alone or with scripts."""
    base = _children(node)[0] if _name(node) in _SCRIPTS and _children(node) else node
    return _name(base) == "mi" and len(_text(base)) > 1


def _sequence(parent: etree._Element) -> list[etree._Element]:
    return _items(_children(parent))


def _items(nodes: list[etree._Element]) -> list[etree._Element]:
    """Convert the nodes of a row.

    A pair of brackets becomes a delimiter that grows with what it holds, as Word makes one when
    brackets are typed. A big operator (∑, ∫ …) or a function name (sin, log …) takes the item
    after it as its argument.
    """
    result: list[etree._Element] = []
    index = 0
    while index < len(nodes):
        node = nodes[index]
        symbol = _nary_symbol(node)
        if symbol is not None:
            operand, index = _item(nodes, index + 1)
            result.append(_nary(node, symbol, operand))
        elif _is_function(node) and _has_argument(nodes, index + 1):
            operand, index = _item(nodes, index + 1)
            result.append(_m("func", _arg("fName", node), _m("e", *operand)))
        else:
            converted, index = _item(nodes, index)
            result.extend(converted)
    return result


def _item(nodes: list[etree._Element], index: int) -> tuple[list[etree._Element], int]:
    """Convert the node at ``index``, or the brackets it opens with all they hold.

    Returns:
        The converted elements, and the index of the next node to read.
    """
    if index >= len(nodes):
        return [], index
    close = _closing(nodes, index)
    if close is None:
        return _convert(nodes[index]), index + 1
    end = (nodes[close].text or "") if close < len(nodes) else ""
    inner = _m("e", *_items(nodes[index + 1 : close]))
    return [_m("d", inner, begChr=nodes[index].text or "", endChr=end)], close + 1


def _has_argument(nodes: list[etree._Element], index: int) -> bool:
    if index >= len(nodes):
        return False
    return _name(nodes[index]) != "mo" or _closing(nodes, index) is not None


def _closing(nodes: list[etree._Element], index: int) -> int | None:
    """Return where the bracket at ``index`` closes, or None when it is not an opening bracket.

    A LaTeX left and right pair is marked as fences; either side may be empty, and a left one
    without a right one (as in cases) holds the rest of the row: then this is ``len(nodes)``.
    Plain brackets need their pair, so a lone bar (as in P(A|B)) stays a character.
    """
    node = nodes[index]
    if _name(node) != "mo":
        return None
    if node.get("fence") == "true" and node.get("form") == "prefix":
        depth = 0
        for position in range(index, len(nodes)):
            form = nodes[position].get("fence") == "true" and nodes[position].get("form")
            depth += 1 if form == "prefix" else -1 if form == "postfix" else 0
            if depth == 0:
                return position
        return len(nodes)
    opening = node.text or ""
    closing = _OPENING.get(opening)
    depth, position = 1, index + 1
    while closing is not None and position < len(nodes):
        text = (nodes[position].text or "") if _name(nodes[position]) == "mo" else ""
        if text == closing:
            depth -= 1
            if depth == 0:
                return position
        elif text == opening:
            depth += 1
        elif opening == closing and text in _OPENING:  # |b (c| d): skip the inner brackets
            inner = _closing(nodes, position)
            position = inner if inner is not None and inner < len(nodes) else position
        position += 1
    return None


def _nary(node: etree._Element, symbol: str, operand: list[etree._Element]) -> etree._Element:
    parts = _children(node)
    name = _name(node)
    lower = parts[1] if name in ("msub", "msubsup", "munder", "munderover") else None
    upper = parts[-1] if name in ("msup", "msubsup", "mover", "munderover") else None
    values = {"chr": symbol, "limLoc": "subSup" if symbol in _INTEGRALS else "undOvr"}
    if lower is None:
        values["subHide"] = "1"
    if upper is None:
        values["supHide"] = "1"
    return _m("nary", _arg("sub", lower), _arg("sup", upper), _m("e", *operand), **values)


def _convert(node: etree._Element) -> list[etree._Element]:
    """Convert one MathML node into the Office Math elements that stand for it."""
    handler = _HANDLERS.get(_name(node))
    if handler is not None:
        return handler(node)
    if _name(node) in _TRANSPARENT:
        return _sequence(node)
    text = _text(node)  # an element this module does not know keeps its text
    return [_run(text)] if text else []


def _token(node: etree._Element) -> list[etree._Element]:
    text = node.text or ""
    if not text:
        return []
    upright = _name(node) != "mi" or len(text) > 1 or node.get("mathvariant") == "normal"
    return [_run(text, plain=upright)]


def _scripts(node: etree._Element) -> list[etree._Element]:
    parts = _children(node) + [None, None]
    base, first, second = parts[0], parts[1], parts[2]
    if _name(node) == "msub":
        if _is_limit_word(base):  # \lim_{x \to 0}, \max_i: the limit goes below
            return [_m("limLow", _arg("e", base), _arg("lim", first))]
        return [_m("sSub", _arg("e", base), _arg("sub", first))]
    if _name(node) == "msup":
        return [_m("sSup", _arg("e", base), _arg("sup", first))]
    return [_m("sSubSup", _arg("e", base), _arg("sub", first), _arg("sup", second))]


def _is_limit_word(node: etree._Element | None) -> bool:
    return node is not None and _name(node) == "mo" and len(_text(node)) > 1


def _over_under(node: etree._Element) -> list[etree._Element]:
    """Accents, bars and braces over or under a letter, else a limit above or below."""
    name = _name(node)
    parts = _children(node) + [None]
    base, mark = parts[0], parts[1]
    if name == "munderover":
        inner = _m("limLow", _arg("e", base), _arg("lim", mark))
        return [_m("limUpp", _m("e", inner), _arg("lim", parts[2]))]
    symbol = _text(mark) if mark is not None and _name(mark) == "mo" else ""
    above = name == "mover"
    if above and symbol in _ACCENTS:
        return [_m("acc", _arg("e", base), chr=_ACCENTS[symbol])]
    if symbol in _BARS:
        return [_m("bar", _arg("e", base), pos="top" if above else "bot")]
    if symbol in _BRACES:  # the brace sits between its text and any label, as Word draws it
        position, edge = _BRACES[symbol]
        return [_m("groupChr", _arg("e", base), chr=symbol, pos=position, vertJc=edge)]
    return [_m("limUpp" if above else "limLow", _arg("e", base), _arg("lim", mark))]


def _fraction(node: etree._Element) -> list[etree._Element]:
    parts = _children(node) + [None, None]
    values = {"type": "noBar"} if node.get("linethickness") in ("0", "0pt", "0em") else {}
    return [_m("f", _arg("num", parts[0]), _arg("den", parts[1]), **values)]


def _root(node: etree._Element) -> list[etree._Element]:
    parts = _children(node)
    if _name(node) == "msqrt":
        return [_m("rad", _m("deg"), _m("e", *_sequence(node)), degHide="1")]
    base, index = (parts + [None, None])[:2]
    return [_m("rad", _arg("deg", index), _arg("e", base))]


def _table(node: etree._Element) -> list[etree._Element]:
    rows = []
    for row in _children(node):
        cells = [_m("e", *_sequence(cell)) for cell in _children(row)]
        rows.append(_m("mr", *(cells or [_m("e")])))
    return [_m("m", *rows)] if rows else []


def _space(node: etree._Element) -> list[etree._Element]:
    quads, rest = divmod(max(_em(node), 0.0), 1.0)
    text = " " * int(quads) + next((s for limit, s in _SPACES if rest >= limit), "")
    return [_run(text)] if text else []


_STRIKES = {
    "horizontalstrike": "strikeH",
    "verticalstrike": "strikeV",
    "updiagonalstrike": "strikeBLTR",
    "downdiagonalstrike": "strikeTLBR",
}


def _enclosure(node: etree._Element) -> list[etree._Element]:
    """Draw the requested strike lines and keep the border for an explicit box."""
    notation = set((node.get("notation") or "box").split())
    strikes = {prop: "1" for name, prop in _STRIKES.items() if name in notation}
    sides = (
        dict.fromkeys(("hideTop", "hideBot", "hideLeft", "hideRight"), "1")
        if strikes and "box" not in notation
        else {}
    )
    return [_m("borderBox", _m("e", *_sequence(node)), **sides, **strikes)]


_SCRIPTS = ("msub", "msup", "msubsup", "munder", "mover", "munderover")
_TRANSPARENT = {"math", "mstyle", "mpadded", "semantics", "mrow"}
_HANDLERS: dict[str, Callable[[etree._Element], list[etree._Element]]] = {
    "mi": _token,
    "mn": _token,
    "mo": _token,
    "mtext": lambda node: [_run(node.text or "", plain=True)] if node.text else [],
    "msub": _scripts,
    "msup": _scripts,
    "msubsup": _scripts,
    "munder": _over_under,
    "mover": _over_under,
    "munderover": _over_under,
    "mfrac": _fraction,
    "msqrt": _root,
    "mroot": _root,
    "mtable": _table,
    "mspace": _space,
    "mphantom": lambda node: [_m("phant", _m("e", *_sequence(node)))],
    "menclose": _enclosure,
    "annotation": lambda node: [],
}
