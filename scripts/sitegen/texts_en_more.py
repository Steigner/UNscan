"""More English texts of the website: FAQ, licences page, catalogue page, 404 page."""

TEXTS: dict[str, object] = {
    "faq": {
        "title": "Questions people ask",
        "items": [
            {
                "q": "Is Unscan really free?",
                "a": (
                    "Yes. It is open source under the MIT licence, with no ads, no watermark, "
                    "no sign-up and no page limit. If it saves you time you can buy the "
                    "author a coffee on Ko-fi, but nothing in the app depends on it."
                ),
            },
            {
                "q": "Are my documents uploaded anywhere?",
                "a": (
                    "No. Recognition runs on your computer, and after you have downloaded the "
                    "models the app works offline. See [the full list](#privacy) of the few "
                    "times it uses the internet."
                ),
            },
            {
                "q": "Which computers does it run on?",
                "a": (
                    "Windows 10 and 11 (64-bit) and Macs with Apple silicon (M1 or newer). "
                    "Intel Macs, Linux and phones are not supported at the moment."
                ),
            },
            {
                "q": "Can it turn a scanned PDF into an editable Word file?",
                "a": (
                    "Yes. It reads digital and scanned PDFs. Scanned pages always go through "
                    "text recognition, and digital PDFs keep their exact text."
                ),
            },
            {
                "q": "Can it turn a picture of a table into an Excel file?",
                "a": (
                    "Yes. Choose Excel and every table in the picture or PDF becomes its own "
                    "sheet. Numbers and dates are written as numbers and dates, merged cells "
                    "stay merged and codes with leading zeros stay text. A page without "
                    "tables has nothing to put in a spreadsheet, and the app tells you so."
                ),
            },
            {
                "q": "Does it work with Google Docs and Google Sheets?",
                "a": (
                    "Through the files, yes. Unscan saves standard Word (.docx), Excel "
                    "(.xlsx) and OpenDocument (.odt, .ods) files, and Google Docs and Google "
                    "Sheets open them: upload the file to Google Drive and open it there. "
                    "The app has no direct export to Google's own formats, because that "
                    "would need a Google account and an upload from the app, and your "
                    "documents stay on your computer."
                ),
            },
            {
                "q": "Can I use it with LibreOffice?",
                "a": (
                    "Yes. Choose ODT for a text document or ODS for tables, the native "
                    "formats of LibreOffice Writer and Calc. The result has the same real "
                    "headings, lists and tables as the Word file. LibreOffice also opens the "
                    "Word and Excel files."
                ),
            },
            {
                "q": "How is it different from the OCR built into Windows, macOS or Office?",
                "a": (
                    "Built-in tools are handy for copying a few lines of text. Unscan "
                    "keeps the structure, so headings, lists and tables arrive in Word as "
                    "real headings, lists and tables."
                ),
            },
            {
                "q": "Does it handle Czech and other diacritics?",
                "a": (
                    "Yes. English, Czech, German, French and Italian are supported, and Czech "
                    "diacritics were a priority from the start. As with any OCR, read the "
                    "result once before you send it on."
                ),
            },
            {
                "q": "How accurate is it?",
                "a": (
                    "On clean screenshots and scans it reads text and tables reliably. "
                    "Blurry phone photos, stamps and handwriting are harder, and no OCR is "
                    "perfect, so proofread important documents. You can try the Thorough "
                    "model on a difficult page, but it is experimental and slow."
                ),
            },
            {
                "q": "Why does Windows or macOS warn me when I install it?",
                "a": (
                    "Early versions are not code-signed yet. Windows SmartScreen may show a "
                    "warning (choose More info, then Run anyway) and macOS may ask you to "
                    "allow the app in System Settings, Privacy & Security. The installers "
                    "are built from the public source code by GitHub Actions, and code "
                    "signing is planned."
                ),
            },
            {
                "q": "Why is the app so big?",
                "a": (
                    "It carries its own text recognition engine, so the installed app takes "
                    "about 1.1 GB. The recognition model (562 MB) is a separate download "
                    "that you approve on first start."
                ),
            },
            {
                "q": "Does it update itself?",
                "a": (
                    "It never installs anything on its own. An optional setting, off by "
                    "default, checks GitHub for a newer version and shows you a link."
                ),
            },
            {
                "q": "Is it affiliated with Docling or IBM?",
                "a": (
                    "No. It is an independent project built on the open-source Docling "
                    "library, and its look follows the IBM Carbon design system."
                ),
            },
            {
                "q": "Where do I report a bug or ask for a feature?",
                "a": "Open an issue on [GitHub]({repo}/issues). Pull requests are welcome too.",
            },
        ],
    },
    "licences": {
        "title": "Licences and credits",
        "meta_title": "Licences and credits | Unscan",
        "meta_description": (
            "Unscan is MIT-licensed and built on open-source libraries and models. "
            "See every component, what it does and which licence it uses."
        ),
        "breadcrumb": "Licences and credits",
        "intro": (
            "Unscan is released under the [MIT licence]({repo}/blob/main/LICENSE). It "
            "stands on the work of others. This page lists the main parts, what each does "
            "here and the licence it is published under. Read each project's own page for "
            "the exact terms of the version we use."
        ),
        "head": ["Component", "What it does here", "Licence"],
        "groups": ["Software", "Models", "Design and artwork"],
        "full": (
            "The full licence texts are in [NOTICE.md]({repo}/blob/main/src/unscan/"
            "assets/NOTICE.md) in the repository. The catalogue of extra models lists the "
            "licence of every model on its [own page](@models)."
        ),
        "rows": [
            [
                ["Unscan", "{repo}", "The app itself", "MIT"],
                [
                    "Docling",
                    "https://github.com/docling-project/docling",
                    "Reads documents and builds their structure",
                    "MIT",
                ],
                [
                    "RapidOCR",
                    "https://github.com/RapidAI/RapidOCR",
                    "Text recognition of the Fast model (PaddleOCR models)",
                    "Apache-2.0",
                ],
                [
                    "PyTorch",
                    "https://pytorch.org/",
                    "Runs the layout and table models",
                    "BSD-3-Clause and others",
                ],
                [
                    "pywebview",
                    "https://pywebview.flowrl.com/",
                    "Shows the app window",
                    "BSD-3-Clause",
                ],
                [
                    "python-docx",
                    "https://github.com/python-openxml/python-docx",
                    "Writes Word files",
                    "MIT",
                ],
                [
                    "openpyxl",
                    "https://openpyxl.readthedocs.io/",
                    "Writes Excel files",
                    "MIT",
                ],
                ["Pillow", "https://python-pillow.org/", "Reads and writes images", "MIT-CMU"],
                [
                    "PyInstaller",
                    "https://pyinstaller.org/",
                    "Packs the app into an installer",
                    "GPL-2.0 with the bootloader exception",
                ],
            ],
            [
                [
                    "Docling layout model (Heron)",
                    "https://huggingface.co/docling-project/docling-layout-heron",
                    "Finds headings, paragraphs, lists, tables and pictures",
                    "Apache-2.0",
                ],
                [
                    "TableFormer",
                    "https://huggingface.co/docling-project/docling-models",
                    "Rebuilds rows, columns and merged cells of tables",
                    "CDLA-Permissive-2.0",
                ],
                [
                    "GLM-OCR",
                    "https://huggingface.co/zai-org/GLM-OCR",
                    "The Thorough model (optional download)",
                    "MIT",
                ],
            ],
            [
                [
                    "IBM Plex",
                    "https://github.com/IBM/plex",
                    "The typeface of the app and this site",
                    "SIL Open Font License 1.1",
                ],
                [
                    "IBM Carbon",
                    "https://carbondesignsystem.com/",
                    "The design system the look follows; icons are Carbon icons",
                    "Apache-2.0",
                ],
                [
                    "Noto Emoji",
                    "https://github.com/googlefonts/noto-emoji",
                    "The hare, turtle and coffee pictures",
                    "Apache-2.0",
                ],
            ],
        ],
    },
    "catalog": {
        "title": "Model catalogue",
        "meta_title": "AI Models for Document OCR: Sizes and Licences | Unscan",
        "meta_description": (
            "Every full-page document model of the Docling catalogue with size, licence, "
            "speed on a laptop and whether Unscan can run it."
        ),
        "breadcrumb": "Model catalogue",
        "intro": (
            "Unscan ships with two models and works well with the first one. This "
            "catalogue lists every full-page model of the official "
            "[Docling model catalogue]({catalog}) for enthusiasts who want to experiment. "
            "The app shows the same list under Settings, Add a model."
        ),
        "warning_title": "A word of caution:",
        "warning": (
            "Even the smallest models need minutes per page on a laptop processor, and in "
            "our test one of them stopped on a dense table page. For everyday documents the "
            "built-in Fast model is the better choice."
        ),
        "head": ["Model", "Size", "Licence", "On a laptop", "In the app", "What it is"],
        "fit": {
            "light": "Minutes per page",
            "slow": "Very slow",
            "heavy": "Needs a powerful computer",
        },
        "runs": {
            "yes": "Yes",
            "mac": "Apple silicon only",
            "no": "No",
            "api": "Needs its own server",
            "code": "Runs its own code",
        },
        "generated": "Catalogue built on {date} from Docling {version}.",
        "model_card": "Model card",
    },
    "notfound": {
        "title": "Page not found",
        "text": "This page does not exist. Go to the home page to download Unscan.",
        "home": "Go to the home page",
        "czech": "Česká verze",
    },
}
