"""Component names, source URLs and licence identifiers shared by every locale."""

from .config import REPO_URL

COMPONENTS = (
    (
        ("unscan", "UNscan", REPO_URL, "MIT"),
        ("docling", "Docling", "https://github.com/docling-project/docling", "MIT"),
        ("rapidocr", "RapidOCR", "https://github.com/RapidAI/RapidOCR", "Apache-2.0"),
        ("easyocr", "EasyOCR", "https://github.com/JaidedAI/EasyOCR", "Apache-2.0"),
        ("ocrmac", "ocrmac", "https://github.com/straussmaximilian/ocrmac", "MIT"),
        ("latex2mathml", "latex2mathml", "https://github.com/roniemartinez/latex2mathml", "MIT"),
        ("pytorch", "PyTorch", "https://pytorch.org/", ""),
        ("pywebview", "pywebview", "https://pywebview.flowrl.com/", "BSD-3-Clause"),
        ("python_docx", "python-docx", "https://github.com/python-openxml/python-docx", "MIT"),
        ("openpyxl", "openpyxl", "https://openpyxl.readthedocs.io/", "MIT"),
        ("pillow", "Pillow", "https://python-pillow.org/", "MIT-CMU"),
        ("pyinstaller", "PyInstaller", "https://pyinstaller.org/", ""),
    ),
    (
        (
            "heron",
            "Docling Heron",
            "https://huggingface.co/docling-project/docling-layout-heron",
            "Apache-2.0",
        ),
        (
            "tableformer",
            "TableFormer",
            "https://huggingface.co/docling-project/docling-models",
            "CDLA-Permissive-2.0",
        ),
        (
            "codeformula",
            "CodeFormulaV2",
            "https://huggingface.co/docling-project/CodeFormulaV2",
            "CDLA-Permissive-2.0",
        ),
        ("glm_ocr", "GLM-OCR", "https://huggingface.co/zai-org/GLM-OCR", "MIT"),
    ),
    (
        ("plex", "IBM Plex", "https://github.com/IBM/plex", "SIL Open Font License 1.1"),
        ("carbon", "IBM Carbon", "https://carbondesignsystem.com/", "Apache-2.0"),
        ("noto", "Noto Emoji", "https://github.com/googlefonts/noto-emoji", "Apache-2.0"),
    ),
)
