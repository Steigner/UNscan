# Roadmap

## M1: v1 app (in progress, 2026-11-22)

Done:

- All modules from [architecture.md](architecture.md#modules), with fast tests and slow tests on real models.
- Both speeds convert every sample in `data/` offline; timings in
  [ocr-and-models.md](ocr-and-models.md#ocr-pipelines).
- UI in 10 languages, light and dark mode, icons and images.
- PyInstaller spec, Inno Setup script and GitHub Actions workflows (CI and release).

Still open for M1:

- The Windows build tested end to end from the installer on a clean machine: first download, convert, save.
- The macOS build is produced by GitHub Actions but stays untested until someone tries it on an Apple Silicon
  Mac.
- The Linux AppImage tried on a real desktop (Ubuntu, Fedora), not only in WSL.

Done when every sample converts in the built app, the UI looks polished in all 10 languages and in light and
dark mode, and all checks in [rules.md](rules.md) pass.

## M2: Comparison and hard inputs

- Convert the same samples in PDF24 and PDFgear and compare the minutes of manual fixing needed. If our output
  is not better, improve it (engine, settings, writer) before the public release.
- Collect really hard inputs (phone photos, poor scans, stamps, formulas, handwriting) and check whether the
  turtle beats the hare there. If it does not, rethink the turtle: a narrower role, TableFormer for tables, or
  removing it.

## M3: Public release

- Code signing for Windows and macOS, and the project website on GitHub Pages with the downloads (built, see [website.md](website.md); it goes live with the first release).
- A generated third-party notices file for everything the installer bundles (PyTorch, transformers, Docling's
  layout and table models, RapidOCR models and the other libraries).

## Open questions

1. Who tests the macOS builds on a real Apple Silicon Mac?
2. Is the turtle worth its 2.7 GB and minutes per page? On the current samples it is slower and not better.

## Decision log

| Date | Decision |
|---|---|
| 2026-11-22 | Python + Docling + PyInstaller. No Tauri, no pandoc. (The first UI was CustomTkinter, see 2026-11-27.) |
| 2026-11-22 | 100% offline, except model downloads that the user agrees to. |
| 2026-11-22 | KISS rules ([rules.md](rules.md)): max 500 lines per code file, max 150 lines per doc, Google-style docstrings. |
| 2026-11-22 | Code, comments and docs are in English. |
| 2026-11-22 | Windows 10/11 64-bit and macOS on Apple Silicon. |
| 2026-11-22 | Scanned pages are always OCR'd. Only page headers and footers repeated on most pages are removed; nothing else is dropped. |
| 2026-11-22 | Main inputs are clippings and screenshots from the internet, not invoices. |
| 2026-11-22 | Two speeds already in v1: hare (standard pipeline, default) and turtle (GLM-OCR through Docling). |
| 2026-11-22 | UI in English by default; Czech, German, French and Italian selectable. Settings: speed and language only. |
| 2026-11-22 | docling-core 2.108 has no Word export, so we write our own. PyTorch stays (table model, GLM-OCR). |
| 2026-11-22 | Hare OCR engine: RapidOCR (PP-OCRv6 small): the same Czech accuracy as EasyOCR, 2–4× faster. EasyOCR removed. |
| 2026-11-22 | Turtle: Docling's `glm_ocr` preset inside the standard pipeline (Heron regions → GLM-OCR), 4× text crops, 4–8 threads. |
| 2026-11-22 | Downloads run in a child process that reports through a status file; ready markers only after the files are verified. |
| 2026-11-22 | `convert.py` split into `convert.py` (public API) and `pipelines.py` (Docling converters) to stay under 500 lines. |
| 2026-11-27 | UI: pywebview with a plain HTML/CSS/JS page in the IBM Carbon style, responsive from 760 px to 4K, IBM Plex bundled. CustomTkinter removed; its folder was deleted on 2026-11-27. |
| 2026-11-27 | The window offers Fast and Thorough models; convert is one explicit button; the result is saved automatically and never overwrites. |
| 2026-11-27 | An opt-in (off by default) version check against GitHub Releases is allowed; it never installs anything. |
| 2026-11-27 | The Ko-fi donation form is shown in a pop-up (iframe, ko-fi.com only, only while open) from a header button and from Settings. |
| 2026-11-27 | The header shows only the logo, not the name. The icon is a flat SVG in the IBM Carbon look (32 grid, Carbon palette), drawn by `scripts/icon_art.py`; `.ico`, `.icns` and `.png` come from the same shapes. |
| 2026-11-27 | The header has no logo and no "Support me" button any more, only the language menu and Settings; "Support me" (Ko-fi blue, with the cup) moved into Settings. The icon was redrawn without the duck: a Carbon Blue 60 tile with scan-frame corners around a bold T (`scripts/icon_art.py`). |
| 2026-11-27 | Settings has an "Appearance" switch: System (default), Light, Dark. The choice also sets the window's first background colour. |
| 2026-11-27 | Extra models: Settings "Add a model…" lists the full-page models of Docling's official catalogue (`site/models.json` on the GitHub Pages site, bundled fallback copy); download, delete, rename and one of 24 emoji. A fourth allowed network use (opening the list). OCR engines (EasyOCR, Tesseract, ...) are in the catalogue file but not runnable yet. |
| 2026-11-27 | GitHub answers 404 until the first release exists. The update check keeps reporting that as a failure (the user decided so); it works after the first public release. |
| 2026-11-27 | Website: static site in `site/` (IBM Carbon look, English and Czech, licences page, model catalogue page, SEO files), generated by `scripts/build_site.py`, published by `.github/workflows/pages.yml`. No cookies, no analytics; the downloads counter reads the public GitHub API in the visitor's browser. See [website.md](website.md). |
| 2026-11-29 | Two more outputs: OpenDocument text `.odt` and spreadsheet `.ods`, hand-written (stdlib zip and XML, no new dependency) so LibreOffice users and Google Drive get native files. A direct Google Docs or Sheets export was rejected: it needs a Google account, OAuth and an upload, which breaks "offline, no account". Checked against the OASIS ODF 1.2 RelaxNG schema and opened in Word and Excel; not yet opened in LibreOffice itself. |
| 2026-11-29 | The app is called UNscan (was the working name OCR-TextGrab, which clashed with Text Grab). The GitHub repository and its Pages address keep the old slug until the repository is renamed. |
| 2026-11-30 | The monthly catalogue check opens an issue for maintainers to decide what to change. Updates are manual. The app has no copy of the list. "Add a model…" appears only when the user turns on the off-by-default switch. Opening it loads the list from the project website. Model notes and website catalogue pages are available in all 10 languages with machine translations. |
| 2026-12-04 | Linux joins as a third system: an x86_64 AppImage built on Ubuntu 22.04 (glibc 2.35 or newer). The window is pywebview's Qt backend with PySide6 (LGPL-3.0), bundled whole; GTK was rejected because PyInstaller cannot bundle WebKitGTK reliably. PyTorch is the CPU build on Linux as on Windows. CI runs on Windows, macOS and Ubuntu; releases add SHA-256 sums and a build provenance attestation, and every action is pinned to a commit SHA. |
| 2026-12-08 | The repository is renamed to `Steigner/UNscan` before the first release. The website (`steigner.github.io/UNscan/`), the update check and the model catalogue address use the new name. Pages addresses are not redirected after a rename, so this is the address released apps keep. |
| 2026-12-09 | Docling's other stages become options of Fast (Settings → Fast → Options), not catalogue entries: the text reader (RapidOCR small or medium, EasyOCR, macOS Vision on a Mac), tables (accurate or fast) and formulas and code (CodeFormulaV2). The extra readers were not better in our tests; they are offered on the owner's decision. Formulas become real equations in Word and ODT. EasyOCR brings python-bidi (LGPL-3.0). TableFormerV2 is left out (broken with transformers 5.24). |
