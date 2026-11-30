"""Build the Word export template from python-docx's default document."""

from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

TEMPLATE_PATH = Path(__file__).resolve().parents[1] / "src/unscan/assets/template.docx"


def main() -> None:
    """Generate the template with the app's paragraph styles."""
    document = Document()
    styles = document.styles

    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)

    styles["Title"].font.size = Pt(26)
    for level in range(1, 10):
        heading = styles[f"Heading {level}"]
        heading.font.bold = True
        heading.font.color.rgb = RGBColor.from_string("1F3B5B")

    code = styles.add_style("Code", WD_STYLE_TYPE.PARAGRAPH)
    code.base_style = normal
    code.font.name = "Consolas"
    code.font.size = Pt(10)
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), "F2F2F2")
    code.element.get_or_add_pPr().append(shading)

    caption = styles["Caption"]
    caption.font.italic = True
    caption.font.size = Pt(9)

    TEMPLATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    document.save(TEMPLATE_PATH)


if __name__ == "__main__":
    main()
