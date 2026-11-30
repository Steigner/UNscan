"""English texts of the website. Plain text with the marks described in markup.py."""

TEXTS: dict[str, object] = {
    "locale": "en_US",
    "language_name": "English",
    "skip": "Skip to content",
    "meta": {
        "title": "Free Scan to Word & Excel Converter, Offline | Unscan",
        "description": (
            "Turn screenshots, scans and PDFs into editable Word and Excel files with real "
            "headings and tables. Free, open-source OCR for Windows and macOS. Works offline."
        ),
        "image_alt": (
            "Unscan turns a scanned page into an editable Word document or Excel sheet."
        ),
        "tagline": "Free, offline scan to Word and Excel converter for Windows and macOS",
    },
    "nav": {
        "label": "Main",
        "features": "Features",
        "how": "How it works",
        "models": "Models",
        "faq": "FAQ",
        "download": "Download",
        "github": "GitHub",
        "language": "Čeština",
        "language_hint": "Tento web v češtině",
    },
    "hero": {
        "title": "Turn screenshots, scans and PDFs into Word and Excel files you can edit",
        "lead": (
            "Unscan reads the text in an image or PDF on your own computer and builds "
            "a real Word document or Excel spreadsheet: headings, lists and tables that "
            "behave like headings, lists and tables. The files open in Google Docs and "
            "Google Sheets too."
        ),
        "download_windows": "Download for Windows",
        "download_macos": "Download for macOS",
        "also_windows": "Also for Windows",
        "also_macos": "Also for macOS",
        "source": "View the source on GitHub",
        "facts": [
            "Free and open source (MIT licence)",
            "Works offline. Nothing is uploaded.",
            "No account, no watermark, no page limit",
        ],
        "version": "Version {v}",
        "downloads": "Downloaded {n} times",
        "mobile": (
            "Unscan runs on Windows and macOS computers. Send yourself the link "
            "and download it there."
        ),
        "mobile_link": "Email me the link",
        "mobile_subject": "Unscan: free scan to Word and Excel converter",
    },
    "demo": {
        "label": "Example: a scanned page and the Word document made from it",
        "scan": "Scanned page",
        "word": "Word document",
        "scan_alt": (
            "A scanned page with the title Spring workshop: plan and budget, a short "
            "paragraph, a list of three points and a table of three priced items."
        ),
        "replay": "Replay",
        "caption": (
            "The blue labels show what Word sees: a real heading, paragraph, list and table. "
            "You edit it like a document you typed yourself, and the text reflows. The "
            "table can go to Excel as a real spreadsheet."
        ),
        "tag_heading": "Heading 1",
        "tag_text": "Paragraph",
        "tag_list": "List",
        "tag_table": "Table",
    },
    "why": {
        "title": "A converted file only helps if you can edit it",
        "intro": (
            "Plenty of free converters give you a file that looks right and fights back "
            "the moment you change a word. Unscan is built around the part that comes "
            "after the conversion: working with the result."
        ),
        "items": [
            {
                "title": "Text boxes break editing",
                "text": (
                    "Paragraphs are ordinary paragraphs that reflow when you type. Headings "
                    "are real Word headings, so the navigation pane and the table of contents "
                    "work."
                ),
            },
            {
                "title": "Tables fall apart",
                "text": (
                    "Rows, columns and merged cells are rebuilt as a real Word table. Send "
                    "the table to Excel instead and numbers and dates arrive as numbers and "
                    "dates."
                ),
            },
            {
                "title": "Your files go to someone else's server",
                "text": (
                    "Online converters need your document uploaded. Unscan never does "
                    "that. After a one-time download of its models it works without internet."
                ),
            },
            {
                "title": "Diacritics go missing",
                "text": (
                    "Recognition runs in English, Czech, German, French or Italian. Czech "
                    "diacritics were a priority from the first day."
                ),
            },
        ],
    },
    "features": {
        "title": "What you get",
        "items": [
            {
                "icon": "document",
                "title": "Real Word structure",
                "text": (
                    "Headings, lists and tables are real Word elements. Pictures stay "
                    "pictures. No text boxes, no absolute positioning."
                ),
            },
            {
                "icon": "locked",
                "title": "Private by design",
                "text": (
                    "Your documents never leave your computer. No account, no telemetry, no ads."
                ),
            },
            {
                "icon": "paste",
                "title": "Paste a screenshot",
                "text": (
                    "Copy a screenshot, press `Ctrl+V` in the window and convert. Files can "
                    "be dropped on the window too."
                ),
            },
            {
                "icon": "table",
                "title": "Word, Excel, LibreOffice",
                "text": (
                    "Save a document as Word or OpenDocument text, tables as Excel or "
                    "OpenDocument spreadsheet, or plain text and Markdown for notes. Google "
                    "Docs and Google Sheets open the files too."
                ),
            },
            {
                "icon": "translate",
                "title": "Five languages",
                "text": (
                    "The app and the text recognition speak English, Czech, German, French "
                    "and Italian."
                ),
            },
            {
                "icon": "flash",
                "title": "Fast on a normal laptop",
                "text": (
                    "The default model reads a page in about 3 to 15 seconds on a laptop "
                    "processor. No graphics card needed."
                ),
            },
            {
                "icon": "code",
                "title": "Open source",
                "text": (
                    "MIT licence. Read the code, build it yourself, fix it or fork it. It is "
                    "built on [Docling](https://github.com/docling-project/docling)."
                ),
            },
            {
                "icon": "chip",
                "title": "More models if you want them",
                "text": (
                    "Fast is the default. Thorough is there for difficult pages. Enthusiasts "
                    "can add more from [the model catalogue](@models)."
                ),
            },
        ],
    },
    "how": {
        "title": "From screenshot to Word or Excel in three steps",
        "steps": [
            {
                "title": "Add your file",
                "text": (
                    "Drop it on the window, click Choose file, or paste a screenshot with "
                    "`Ctrl+V` (`Cmd+V` on macOS). PNG, JPG, GIF, WEBP and PDF work, digital "
                    "or scanned."
                ),
            },
            {
                "title": "Choose the output",
                "text": "Pick Word, Excel, ODT, ODS, Text or Markdown, then press Convert.",
            },
            {
                "title": "Open the result",
                "text": (
                    "It is saved next to your file and shown in a preview. Open it in Word, "
                    "Excel or LibreOffice, upload it to Google Drive for Google Docs or "
                    "Sheets, or use Also save as for another format."
                ),
            },
        ],
        "note_title": "First start:",
        "note": (
            "The app asks before it downloads the Fast model (562 MB). After that it works offline."
        ),
        "shots": "The app window",
        "shot_ready": "File chosen",
        "shot_done": "Result",
        "alt_ready": "Unscan with a scanned page chosen and the Word output selected.",
        "alt_done": "Unscan showing the converted page: heading, text, list and table.",
    },
    "use": {
        "title": "What people use it for",
        "items": [
            {
                "title": "Screenshot to Word",
                "text": (
                    "Clip an article, a slide or a table from the web and get text you can "
                    "quote, edit and reuse."
                ),
            },
            {
                "title": "Scanned PDF to Word",
                "text": (
                    "Turn a scanned letter, contract or handout into a document you can "
                    "edit. Digital PDFs keep their exact text."
                ),
            },
            {
                "title": "Table image to Excel",
                "text": (
                    "Convert a screenshot or scan of a table into a spreadsheet, with "
                    "numbers as numbers."
                ),
            },
            {
                "title": "Image to text or Markdown",
                "text": "Copy the text out of a picture, or save it as Markdown for your notes.",
            },
        ],
    },
    "models": {
        "title": "Fast by default, thorough when you need it",
        "intro": (
            "Most pages need nothing but the default. The second model is there for the "
            "rare page where it might help."
        ),
        "caption": "The two built-in models",
        "head": ["", "Fast (default)", "Thorough (experimental)"],
        "rows": [
            [
                "Good for",
                "Screenshots, clippings, digital and clean scanned PDFs",
                "Difficult pages, if Fast struggles",
            ],
            ["Download", "562 MB", "about 2.7 GB"],
            ["Time per page", "about 3 to 15 seconds", "minutes"],
            ["Memory while converting", "about 1.4 GB", "about 5 to 6 GB"],
        ],
        "note": (
            "Measured on a laptop with a Ryzen 7 4800H processor and no graphics card. On "
            "our test pages Fast was as accurate as Thorough and 25 to 40 times faster, so "
            "start with Fast."
        ),
        "more": "Want to try other models? [Browse the catalogue](@models).",
    },
    "privacy": {
        "title": "Open source, and open about the network",
        "intro": "This is the complete list of times Unscan uses the internet:",
        "items": [
            "When you click Download, to fetch a recognition model.",
            (
                "When you open Add a model, to load the model list from this website. "
                "Without a connection it uses a copy built into the app."
            ),
            (
                "Only if you switch it on in Settings: a check for a newer version on "
                "GitHub. It is off by default."
            ),
            "Only while the Support pop-up is open: the Ko-fi donation form.",
        ],
        "outro": (
            "Your documents never leave your computer, temporary files are deleted after "
            "each conversion and there is no telemetry or crash reporting. "
            "See [licences and credits](@licences) or read the [source code]({repo})."
        ),
    },
    "cta": {
        "title": "Make your next scan editable",
        "text": "Free for Windows and macOS. No account, no catch.",
        "requirements_title": "What you need",
        "requirements": [
            "Windows 10 or 11 (64-bit), or a Mac with Apple silicon (M1 or newer)",
            "About 2 GB of free disk space. The Fast model needs about 1.4 GB of memory",
            "Internet once, to download the recognition model",
        ],
        "warning": (
            "Early builds are not code-signed, so Windows SmartScreen or macOS may ask you "
            "to confirm the installation. [Why?](#faq)"
        ),
        "support": "Like it? You can buy the author a coffee. It is entirely optional.",
        "support_button": "Buy me a coffee",
        "all_downloads": "All versions on GitHub",
    },
    "footer": {
        "product": "Product",
        "project": "Project",
        "about": "About this site",
        "releases": "Releases",
        "issues": "Report an issue",
        "licence": "MIT licence",
        "licences": "Licences and credits",
        "models": "Model catalogue",
        "home": "Home",
        "no_tracking": "This website sets no cookies and has no analytics.",
        "disclaimer": (
            "Unscan is an independent open-source project. It is not affiliated with "
            "or endorsed by IBM, Docling, Microsoft, Google, The Document Foundation or Apple. "
            "Microsoft, Word and "
            "Excel are trademarks of the Microsoft group of companies. Google Docs and "
            "Google Sheets are trademarks of Google LLC. LibreOffice is a trademark of The "
            "Document Foundation. The look of this site follows "
            "the IBM Carbon design system."
        ),
        "english_only": "English",
    },
}
