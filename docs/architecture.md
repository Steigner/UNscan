# Architecture

## Stack

| Part | Choice | Why |
|---|---|---|
| Language | Python 3.13 | Docling is a Python library |
| Reading documents | Docling (`docling-slim` + only the extras we use) | Layout, tables, OCR and GLM-OCR in one library |
| UI | pywebview + plain HTML, CSS and JavaScript in the IBM Carbon style | The system web view draws it (WebView2 on Windows, WKWebView on macOS; bundled Qt WebEngine on Linux), so it scales to any screen |
| Word / Excel | `python-docx` / `openpyxl` | Small, well known, full control over styles |
| Packaging | PyInstaller + Inno Setup (Windows) / DMG (macOS) / AppImage (Linux) | See [build-and-release.md](build-and-release.md) |

Tauri was considered and dropped: it adds Rust next to Python. The web UI has no framework, no bundler
and no network access of its own: the page, its scripts, styles and fonts are plain files in
`web/`. Outside content comes only from the Ko-fi pop-up and the [built-in browser](browser.md).

## Data flow

```text
web page (file dialog, drop, Ctrl+V, links, model and format choice)
   │  pywebview.api            ▲ JSON results, polled every 250 ms
   ▼                           │
ui_api.py ──► workflow.py ──► batch.py ──► convert.py ──► DoclingDocument ──► exports and preview
 (bridge)      (one job)      (links and ordered inputs) (combined result)
```

`settings.py` provides the settings, `texts/` the UI texts and `models.py` the models.
`convert.py` uses `pipelines.py` to build the Docling converters; only these two modules import Docling.
The window and command line accept built-in and installed extra models.

## Modules

All code lives in `src/unscan/`. The hard limit is 500 lines per file (also for `.js` and `.css`).

| Module | Responsibility |
|---|---|
| `__main__.py` | Start the app; `--download` (child process) and `--convert` (command line) |
| `ui_main.py` | Open the window: size and position from the screen, logging, start of the event loop |
| `ui_api.py`, `ui_models.py`, `ui_sources.py`, `ui_browser_api.py` | Bridge methods for the page, model options, the input list and the browser |
| `ui_browser.py`, `browser_session.py`, `browser_profiles.py` | The [built-in browser](browser.md): its window and process, captured pages, sign-in folders |
| `workflow.py` | One conversion at a time in a thread: progress, auto-save, previews, "save as" |
| `batch.py`, `links.py`, `web_pages.py` | Fetch links, clean HTML and combine the converted inputs in order |
| `link_addresses.py` | Normalize HTTP(S) addresses and classify non-public destinations |
| `model_manager.py` | The one running model download and the delete guard |
| `catalog.py` | Read the model catalogue from the project website when the switch is on and the user opens "Add a model…". Show what can run on this computer and the note in the interface language. |
| `extra_models.py` | Extra models from the catalogue: description file, download (child), delete |
| `fast_options.py` | The options of Fast (text reader, tables, formulas and code): the add-ons they need, their download and Docling options |
| `source_info.py` | Source IDs, names, link addresses, sizes and thumbnails (first page for a PDF) |
| `export_files.py` | Safe, non-overwriting file names; write a format; open or show a file |
| `notice.py` | Read `assets/NOTICE.md` (licences, one chapter per licence) into data for the licence dialog |
| `updates.py` | Opt-in look for a newer GitHub release (off by default) |
| `tls.py` | The system and certifi certificates used for HTTPS requests |
| `texts/` | One module per interface language and the `t()` lookup |
| `convert.py`, `pipelines.py` | Public conversion API; the cached Docling converters (hare with its options, turtle, extra full-page model) |
| `pipeline_stages.py`, `turtle_regions.py` | Stage cancellation and scan detection shared by the converters; how GLM-OCR reads each region |
| `export_docx.py`, `export_other.py` | Word; Excel, text, Markdown and the HTML preview |
| `equations.py` | Formula LaTeX as Word equations (Office Math) and as ODT formula objects (MathML) |
| `export_odt.py`, `export_ods.py` | OpenDocument text and spreadsheet; `odt_styles.py` (page and styles), `odf.py` (XML, text, zip) |
| `models.py`, `settings.py` | Model lifecycle, preferences, app folders and the shared language list |

Only `ui_*` modules import `webview`. The others never import a UI library, so they can be tested
without a window. The web files live in `web/`:

```text
web/index.html          the page: a CSP without inline code, the icon sprite, the script list
web/css/                fonts, tokens (Carbon Gray 10 / Gray 100), base, components, layout
web/js/                 dom, i18n, store, model-info, view-form, view-result, view-overlays,
                        view-sources, view-browser, view-support, view-fast, actions*, app
web/browser/            formulas.js, capture.js, bar.js: added to the pages of the built-in browser
web/fonts/, web/img/    IBM Plex (SIL OFL), the hare, turtle and coffee pictures, icon.svg
                        (the favicon, drawn by scripts/icon_art.py)
```

## Main window

1. A header shows only the language menu and Settings (no logo, no name). "Support me" lives in Settings. Below, step 1 is the file
   (a drop area or a list of sources with previews) and step 2 the output: model, format,
   folder and file name. The format list ends with "Preview": nothing is saved then, and the folder
   and name fields are hidden. The user may type their own file name (the extension follows the
   format; an existing file is never overwritten, the page says which name it will get). The big
   button at the bottom says what happens, for example "Convert to Word".
2. The user drops or chooses files, pastes a screenshot, adds links or captures pages in the browser.
   They can reorder the list. Python reads the dropped paths itself through pywebview DOM events.
3. "Convert" runs the job in the background. The page polls for stage, source, page and elapsed time.
   "Cancel" returns to steps 1 and 2 at once; work stops at the next safe point and a new job waits.
4. The default name comes from the first source, the default folder from the first local file or
   else Documents. Existing files are kept (`name (2).docx`). The user can choose a name, folder or
   "Preview"; the page shows the full path, "Show in folder" and a folded document preview (Docling
   HTML, open at once after "Preview"). "Also save as…" writes other formats.
5. A missing model opens the download dialog first. When it finishes, the conversion starts.
6. On error: a short human message, a "Copy details" button, full details in the log file.

Light and dark mode follow the system until the user picks Light or Dark in Settings
("Appearance", saved as `theme` in `settings.json`). All texts come from `texts/`; switching the language needs
no restart. Preview HTML comes from OCR text, so the page treats it as untrusted: a sanitising
parser, no inline code (CSP) and no links.

## Responsive layout

Everything is sized in `rem`. The root size grows with the window (16 px up to about 1750 px of
width, 17 px at Full HD, 20 px at 2560, 28 px at 3840) and is capped by the height. Below 720 px the
two columns stack; below 640 px of height the intro text goes away. The content is centred and at
most 100 rem wide. The first window is 70 % × 80 % of the screen, between 1000 × 720 and 2000 × 1300.
`scripts/web_snapshot.py` draws the page in Edge at any size with a mock of the Python side.

## Conversion

- `convert_sources` downloads links first, then reads each file, screenshot or page in list order.
  A failed input stops the whole job. Docling concatenates the documents and renumbers their pages.
- Linked PDFs and images use the selected OCR model. HTML is cleaned and read directly with
  Docling's HTML backend, which can embed pictures from the page. A page captured in the browser
  is read the same way but kept whole.
- Pasted images, GIF and WEBP files are saved as a temporary PNG first (the first frame of a GIF).
- One Docling converter per speed is built on first use (in `pipelines.py`) and reused, because loading
  models is slow. Docling is imported on the first conversion, so the window appears instantly.
- Digital PDF pages: the text layer is read directly, so the text is exact.
- Scanned pages (one image covering about 90 % or more of the page) are always OCR'd.
- After conversion, `convert.py` removes page headers and footers whose text (ignoring numbers)
  repeats on most pages. Every export and the preview use this same cleaned document.

## Word and Excel export

Styles come from one built-in template, `assets/template.docx` (`scripts/make_template.py` writes
it). Never use text boxes or absolute positioning (a product anti-goal). Headings, lists, tables
and pictures become the matching Word elements (details in `export_docx.py`). Excel gets one sheet per table ("Table 1", …) with typed
cells (numbers, unambiguous dates; leading zeros stay text); a document without tables says so.

OpenDocument (`.odt`, `.ods`) is the same result for LibreOffice, written with the standard
library only (zip and XML, no new dependency). `.odt` copies the Word template's page and
styles; `.ods` shares the cell rules of the Excel export (`cell_value`, `merged_ranges`). A
numbered list whose markers are letters (`a)`) keeps them as text, like the Word export.
Checked against the OASIS ODF 1.2 schema and opened in Word and Excel (see the roadmap).

## Threading

- One background thread runs a conversion. Its result is kept in a `Job`; the page polls it.
- One conversion at a time. Cancel marks the job and the next job joins the old thread first.
- API methods run in pywebview's own threads; dialogs are created through the window.

## Files on disk

| What | Windows | macOS | Linux |
|---|---|---|---|
| Settings | `%APPDATA%\<App>\settings.json` | `~/Library/Application Support/<App>/settings.json` | `~/.local/share/unscan/config/settings.json` |
| Models | `%LOCALAPPDATA%\<App>\models\` | `~/Library/Application Support/<App>/models/` | `~/.local/share/unscan/models/` |
| Extra models | in `models/`: `<id>.json` (description), `<id>.ready` (marker: the folder name), the files in `<repo>/` | same | same |
| Add-ons of Fast | in `models/`: `fast_<add-on>.ready` and `RapidOcr-medium/`, `EasyOcr/`, `docling-project--CodeFormulaV2/` | same | same |
| Logs | `%LOCALAPPDATA%\<App>\logs\` | `~/Library/Logs/<App>/` | `~/.local/share/unscan/logs/` |

A missing or broken settings file falls back to defaults. The app never crashes because of it.
