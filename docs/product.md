# Product

## In one sentence

A tiny, free, open-source desktop app for Windows, macOS and Linux that turns a screenshot, web
clipping, scan, photo or PDF into a Word document you can actually work with. It reads local
files offline and is built on Docling.

## Why it exists

- Free tools (for example PDF24) often produce Word files that are hard to edit: text split into
  boxes line by line, broken tables, wrong diacritics.
- Windows, macOS and Office have built-in OCR, but many people don't know about it, and it mostly
  copies plain text, not the structure of the document.
- Online converters need the document uploaded. Many documents must not leave the computer.

## Who it is for

- Ordinary people who clip things from the internet: articles, tables, slides, screenshots.
  Office workers with scans too. They are not technical and won't read a manual.
- Inputs are often Czech, so diacritics must be right. English, German, French and Italian
  matter too.
- Mostly Windows, some macOS and Linux.

It is not for OCR specialists, bulk or automated processing, or developers who need an API.

## What it does in v1

- **Inputs:** PNG, JPG/JPEG, GIF, WEBP, PDF (digital or scanned), a screenshot pasted with
  Ctrl+V (Cmd+V on macOS), files dropped onto the window or picked with "Choose file".
- **Links and multiple inputs:** combine up to 50 files, screenshots or web links in one result.
- **Built-in browser:** for web pages behind a sign-in or drawn by JavaScript. The user signs in,
  sees a preview of what will be read and adds the whole page; formulas become equations. A
  pop-up in Settings lists the websites that keep a sign-in ([browser.md](browser.md)).
- **Outputs:** Word `.docx` (the main output), Excel `.xlsx` (tables), OpenDocument text `.odt`
  and spreadsheet `.ods` (tables; LibreOffice, Google Docs and Sheets), plain text `.txt` and
  Markdown `.md`. A last choice, "Preview", saves nothing and only shows the result.
- **Conversion:** the user chooses sources, a model, an output format and, if they like, their own
  file name, then presses one button ("Convert to Word"). Fast (hare, Docling's standard
  pipeline) is the default; Thorough (turtle, experimental) is a slow option. The result is
  saved automatically (its full path is shown, with "Show in folder"); a document preview can be
  unfolded; "Also save as…" writes the other formats.
- **App language:** 10 interface languages match the website. The header picker remembers the
  selection. English is the fallback when the system locale is unavailable.
- **Models:** on first start, the app asks before downloading the Fast model (562 MB). If the
  user defers, "Convert" asks again while the model is missing. After the download, the app
  converts and works offline. The model list shows what each model is good for; Settings let users
  download or delete each one, rename it and give it one of 24 pictures.
- **Extra models (for enthusiasts)** are listed on the project website. Turn on "Load the latest
  model list from the website" to show "Add a model…" in Settings. The list shows full-page models
  from Docling's official catalogue with a short note in the interface language, size, licence
  and a recommendation for an ordinary office laptop. The switch is off by default. With it off,
  the app offers only its two default models.
- **Updates:** an off-by-default switch in Settings checks GitHub Releases for a newer version
  and shows a link. It never installs anything and sends nothing about the documents.
- **Looks:** IBM Carbon: Gray 10 and Gray 100 themes (they follow the system; Settings can force Light or Dark), square corners,
  IBM Plex (bundled, so the app stays offline), inline notifications, a content switcher for the
  format and a 64 px action bar at the bottom. It scales from a 760 px window to 4K.

## Quality bar: "a Word file you can work with"

- Text flows in normal paragraphs. No text boxes, no absolute positioning.
- Headings are real Word headings, so a table of contents works.
- Lists are real Word lists. Tables are real Word tables. Pictures stay pictures.
- Diacritics and numbers are correct.

## Goals

- Better document structure than other free tools, checked on the sample inputs in `data/`.
- One window, almost no choices, sensible defaults.
- Runs on an ordinary laptop: CPU only, 16 GB RAM.
- A small codebase that a junior developer can read ([rules.md](rules.md)).

## Non-goals for v1

- Editing, merging, splitting or signing PDFs.
- An editor inside the app. Users fix the result in Word or Excel.
- Batch or folder processing.
- Cloud OCR, user accounts, telemetry, automatic installation of updates.
- GPU acceleration, Intel Macs, Linux on ARM, mobile.

## Anti-goals (a failure even if it "works")

- Word output that looks right but is painful to edit.
- Network access is limited to agreed model downloads, opt-in version and model list checks,
  the open Ko-fi pop-up, the open built-in browser and fetching the links the user chose to convert.
- Silently invented, repeated or dropped text.
- Code that only its author understands.

## Success

- Someone drops a clipping into the window and gets a usable Word file without help.
- People enjoy the app and recommend it to friends and colleagues.

## Alternatives

Research from 2026-11-22. Free tools that already turn scans into Word or Excel:

- **PDF24 Creator** (Windows, free, offline, Czech OCR): two steps, OCR first, then convert.
- **PDFgear** (Windows and macOS, free): scan to Word with Czech OCR on Windows.
- **DocWen** (open source, AGPL): similar idea, focused on Chinese documents.
- **Excel "Data from Picture"** (Microsoft 365): one table from an image straight into cells.
- **ABBYY FineReader** (paid, about 1,500–2,200 CZK a year): the quality reference.

Small GUIs around Docling exist, but none exports to Word and Excel. Docling alone is therefore
not our advantage. The advantage must be the quality of the output, simplicity and a pleasant app.

## Name and icon

- The app is called **UNscan** (chosen 2026-11-29): it turns a scan back into something you can edit.
  It replaced the working name "OCR-TextGrab", which clashed with "Text Grab", an existing
  open-source OCR app for Windows (PowerToys Text Extractor is based on it). The GitHub repository
  is `Steigner/UNscan` (renamed from `OCR-TextGrab` on 2026-12-08, see
  [website.md](website.md#the-domain-and-the-name)).
- The icon is our own simple drawing in the IBM Carbon look: scan-frame corners around a letter T.
  It must not copy the Docling logo or mascot, so nobody mistakes the app for an official Docling
  product.
