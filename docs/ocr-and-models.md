# OCR, models and offline mode

## OCR pipelines

Measured 2026-11-22 on a Ryzen 7 4800H laptop (8 cores, no GPU), one page per sample from `data/`.

| | Hare (default) | Turtle (experimental) |
|---|---|---|
| Docling path | standard pipeline: Heron layout, TableFormer, RapidOCR | standard pipeline: Heron layout, then GLM-OCR reads each region |
| Seconds per page | 3–15 | 73–637 (tables are the slowest) |
| First conversion (models load) | about 15–30 s | about 90–250 s |
| Peak RAM | about 1.4 GB | 5.4–6.2 GB |
| Download | 562 MB | about 2.7 GB on Windows with Heron already installed |

On the `data/` samples the hare is as accurate as the turtle and 25–40× faster. The turtle's value on really
hard inputs (phone photos, poor scans, formulas, handwriting) is not proven yet; see the roadmap.

## Hare: standard pipeline

1. the Heron **layout model** finds the blocks: headings, paragraphs, lists, tables, pictures;
2. **TableFormer** rebuilds rows, columns and merged cells of each table;
3. **RapidOCR** (PP-OCRv6 small, multilingual, ONNX) reads text where the page has no text layer.

- RapidOCR beat EasyOCR on the Czech samples: the same diacritics, 2–4× faster, better punctuation and table
  cells. EasyOCR left the dependencies on 2026-11-22 and came back on 2026-12-09 only as an option of
  Fast (see below).
- OCR runs at a 1.5× render scale. The bundled checkpoints recognise Czech, English, French,
  German, Italian, Japanese, Polish, Portuguese, Simplified Chinese and Spanish.
- Digital PDFs keep their exact text. A page where one image covers at least 90 % is OCR'd in full, replacing
  any copier text layer.
- Known slips: visually similar letters in bold fonts (`dráždlvost`, `HI.`).

## Turtle: GLM-OCR ("Thorough" in the window)

- GLM-OCR (Zhipu, 0.9B parameters, MIT licence), weights `zai-org/GLM-OCR` (2.66 GB).
- Docling 2.151's `glm_ocr` preset runs inside the standard pipeline: Heron finds the regions, GLM-OCR reads each
  text region, table and formula with the matching prompt, and Docling assembles and orders the page. If Heron
  finds only pictures on a page, GLM-OCR reads the whole page.
- Page images: long side at most 2000 px. Text crops are enlarged up to 4× (still at most 2000 px); smaller
  enlargements broke Czech words.
- Generation: temperature 0, repetition penalty 1.1, at most 4096 tokens per region.
- Windows: transformers on the CPU (FP32), 4–8 threads (half the logical cores). Apple Silicon: Docling picks
  the MLX engine and the `mlx-community/GLM-OCR-bf16` weights (not tested yet).
- Choose "Thorough" in the model list, or use `--convert ... --speed turtle` on the command line. GLM-OCR can
  repeat or invent text. Check its output against the source.

## What we install from Docling

`docling[rapidocr,vlm,easyocr]`: the `docling-slim` standard extras (PyTorch, layout and table models),
RapidOCR with ONNX Runtime, inline VLM support (transformers; MLX on Apple Silicon) and EasyOCR (with
scikit-image and python-bidi, which is LGPL-3.0; see the notice). PyTorch is the CPU-only build on
Windows. docling-core has no Word export, so the app writes Word itself (`export_docx.py`).

## Model downloads

- On first start a dialog explains what the Fast model needs (562 MB), where it is stored and that
  the app works offline afterwards. The download starts only when the user clicks "Download".
  Pressing "Convert" while the chosen model is missing opens the same dialog; the conversion
  starts after a successful download. The user can pick the Thorough model (about 2.7 GB) in the
  model list: the dialog names the model and its size first.
- Settings list both models with "Download" or "Delete" (after a confirmation). Nothing can be
  deleted or downloaded while a conversion or another download is running.
- Download GLM-OCR from the command line with `<App> --download turtle --status-file PATH`.
  The download also fetches Heron if it isn't already installed.
- Models go to the app's `models/` folder (see [architecture.md](architecture.md#files-on-disk)). Heron is
  shared: deleting one speed keeps it while the other speed is ready.
- The desktop runs `<App> --download <speed> --status-file PATH` in a short-lived child process
  (`model_manager.py`). The command writes `progress <0..1|?>`, `done` or `error <message>` to the
  status file. The page polls it, shows progress, can terminate the child to cancel, and offers a retry.
  Either pipeline writes its `<speed>.ready` marker only after every artifact is verified on disk.
- The main app process sets `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` before Docling is imported and loads
  every model from `models/`. Model downloads, the opt-in version check, the opt-in latest model
  list, the Ko-fi pop-up and the links the user adds, fetched when a conversion starts
  ([rules.md](rules.md#offline-and-privacy)), are the only network operations.

## Extra models from the catalogue

Settings can show "Add a model…" for enthusiasts. The fast and thorough models are enough for
most documents. The extra ones are the full-page models of Docling's official
[model catalogue](https://docling-project.github.io/docling/usage/model_catalog/) (Granite-Docling,
SmolDocling, Nanonets-OCR2, Dolphin, GOT-OCR 2.0, LightOnOCR, MinerU, Surya and more). Docling's
other stages (text readers, table modes, formulas and code) are options of Fast instead (below).

- **The catalogue** is `site/models.json`, built by `scripts/build_model_catalog.py` and published
  with the project website (GitHub Pages). The script reads the official page, adds repositories
  and revisions from the installed Docling, download size and licence from the Hugging Face API,
  and our notes from `scripts/model_notes.json`. It also lists OCR engines and building blocks
  (layout, tables, ...) for the website. The app offers only the full-page models.
  Turn on "Load the latest model list from the website" under Updates in Settings to show
  "Add a model…". Each time it opens, the app reads the list from the website. If that fails,
  it shows an error with "Try again". With the switch off, the app offers only its two default
  models. Notes are available in 10 languages, with English as the fallback.
  See the monthly check in [catalog-maintenance.md](catalog-maintenance.md#the-monthly-check).
- **Recommendation, not a limit:** every model gets `fit` (`light`, `slow`, `heavy`) from its
  parameters and download size. On a laptop CPU even `light` means minutes per page: Granite-Docling
  (258M) needed more than 18 minutes for a dense Czech table page and then stopped at its
  8192-token limit, so the list says so and the intro tells people that Fast is the better choice.
- **Not offered here** (with the reason shown): models that need their own server (API only),
  models that run their own code (`trust_remote_code`), MLX-only models on other computers than an
  Apple Silicon Mac, and presets that a newer Docling has but this app does not.
- **Downloading:** the page sends the preset id; `ui_api.py` stores `<id>.json` and starts the child
  `<App> --download <id>`. The child asks Docling for the repository and revision of the preset for
  the chosen engine (Transformers or MLX), downloads into `<repo>--<name>/`, and writes
  `<id>.ready` containing that folder name. Deleting removes the folder unless another model shares it.
- **Running:** `pipelines.page_vlm_converter` builds Docling's `VlmPipeline` with the preset (one
  full page per request); it honours cancel like the other pipelines and releases the other
  converters first, so only one model is in memory.
- **Names and pictures:** any model (also the two built-in ones) can be renamed and given one of 24
  emoji (`settings.ICONS`); they are stored as `model_labels` in `settings.json`.

## Options of Fast

Settings → Fast → "Options" (shown once Fast is downloaded) chooses three things. They are stored in
`settings.json` (`fast_reader`, `fast_tables`, `fast_formulas`), are part of the cache key of the Fast
converter (`fast_options.FastOptions`) and exist on the command line as `--reader`, `--tables` and
`--formulas`. Measured 2026-12-09 on the laptop above:

- **Text reader**: RapidOCR small (the default); RapidOCR medium (PP-OCRv6 medium, 139 MB in
  `RapidOcr-medium/`, the three files pinned by path; read like small, one letter worse, slightly
  slower); EasyOCR (153 MB in `EasyOcr/`, recognisers for Latin, English, Chinese and Japanese, one
  script per run; about twice as slow, dropped dashes and table cells; `EASYOCR_MODULE_PATH` points
  to `EasyOcr/`, so nothing goes to `~/.EasyOCR`); macOS Vision (ocrmac, nothing to download, shown
  only on a Mac, untested: there was no Mac). Not offered: Tesseract (separate installation), Surya
  (a GPL plugin), Nemotron OCR (Linux with CUDA 13), KServe (a server).
- **Tables**: TableFormer accurate (default) or fast, both part of Fast. Fast took 9.1 s instead of
  18.6 s on the Czech table page with the same 178 cells, but misplaced cells of an invoice and a
  paper table. TableFormerV2 (docling-ibm-models 4.0.5) is left out: it fails with transformers
  5.24 (`cache` instead of `past_key_values`) and, patched, returned one cell per table.
- **Formulas and code**: Docling's enrichment with CodeFormulaV2 (640 MB in
  `docling-project--CodeFormulaV2/`). Formulas get LaTeX, code keeps its lines and indentation.
  About 13–15 s more per page that has formulas or code, loading included.
- **Add-ons** are the parts that need a download. The download child takes `fast_<add-on>` and
  writes `fast_<add-on>.ready`; the `fast_` prefix can never be an extra model's id. Add-ons need
  Fast (Heron and TableFormer are Fast's files): the page offers them only with Fast installed,
  deleting Fast deletes them, an option whose files are gone falls back to its default
  (`ui_models`), and a conversion that lacks one stops with `error.option_missing`.

## Formulas in the output

- A formula has LaTeX only when a formula reader read it: CodeFormulaV2, or GLM-OCR in Thorough
  (`turtle_regions.keep_formula_text`). Otherwise Docling leaves it empty and
  `convert.keep_unread_formulas` keeps what the text reader saw as a paragraph.
- Word: `equations.py` turns LaTeX into MathML (latex2mathml) and that into Office Math: fractions,
  scripts, roots, sums and integrals, growing brackets, matrices, cases, accents, braces, function
  names. A formula of its own is a display equation, one inside a sentence stays inline, and LaTeX
  that cannot be read stays text. 19 sample formulas were checked in Word.
- ODT: each formula is an embedded formula object (`Object N/content.xml`: MathML with the LaTeX as
  an annotation; the frame's size is a guess). It passes the ODF 1.2 schema and Word turns the
  objects into equations; LibreOffice is untested (not installed here).
- Markdown and text keep Docling's `$$…$$`; the preview shows Docling's MathML.
