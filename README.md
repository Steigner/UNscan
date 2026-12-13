# UNscan

[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/Steigner/UNscan/badge)](https://scorecard.dev/viewer/?uri=github.com/Steigner/UNscan)

Turn a screenshot, web clipping, scan, photo or PDF into a Word document you can actually edit.
A small, free, open-source desktop app for Windows, macOS and Linux. Local files work offline.

[User guide](https://steigner.github.io/UNscan/guide/) · [What's new](CHANGELOG.md)

Free converters often give you Word files full of text boxes, broken tables and wrong
diacritics. UNscan builds real Word headings, paragraphs, lists and tables instead. It is
built on [Docling](https://github.com/docling-project/docling).

## What it does

1. Drop a file onto the window, click "Choose file", or paste a screenshot with Ctrl+V
   (Cmd+V on macOS).
2. Pick the output: Word (`.docx`), Excel (`.xlsx`, tables), OpenDocument text (`.odt`) or
   spreadsheet (`.ods`, tables) for LibreOffice, plain text (`.txt`) or Markdown (`.md`), or
   just a preview that saves nothing. Name the file if you like, and press "Convert". The result
   is saved next to the file, and a preview of it can be opened.

- **Inputs:** PNG, JPG/JPEG, GIF, WEBP and PDF (digital or scanned).
- **Links and multiple inputs:** combine files, screenshots and links to web pages, PDFs or images.
- **Pages behind a sign-in:** a built-in browser to sign in, preview and add the whole page.
- **Word output:** no text boxes and no absolute positioning. Headings, lists and tables are
  real Word headings, lists and tables, and pictures stay pictures.

🐇 **Fast** is the default model: screenshots, clippings and digital PDFs take about
3–15 seconds per page and use about 1.4 GB of RAM. 🐢 **Thorough** (experimental, about 2.7 GB)
is a slow option for difficult scans. The window adapts to any screen, from a small laptop to 4K.

## Languages

The app and website offer English, Czech, French, German, Spanish, Brazilian Portuguese,
Simplified Chinese, Japanese, Italian and Polish. Choose the interface language in the
header. The app remembers your choice. The built-in Fast OCR model reads Czech, English, French,
German, Italian, Japanese, Polish, Portuguese, Simplified Chinese and Spanish.

## First run: model download

On first start, the app asks before downloading the Fast models (562 MB). If you choose
"Not now", clicking "Convert" with a missing model brings back the prompt.
After the download, local conversions work offline. Your documents never leave your
computer, and there is no telemetry. Settings show which models are installed and let you
download, delete, rename or add them (extra models for enthusiasts, from Docling's official
catalogue). One switch lets the app check GitHub for a newer version. Another shows "Add a model…"
in Settings, which loads the list from the project website when opened. Both switches are off by default.
The "Support me" button in Settings opens a pop-up with the Ko-fi donation form; the app contacts ko-fi.com
only while that pop-up is open. The built-in browser goes online only while its window is open.

## Install

Download the latest installer from the GitHub Releases page of this repository:

- **Windows 10/11 (64-bit):** `UNscan-Setup.exe`. It installs for your user only, so no
  administrator rights are needed.
- **macOS on Apple Silicon (M1 and newer):** `UNscan.dmg`. Drag the app to Applications.
- **Linux (x86_64, glibc 2.35 or newer, for example Ubuntu 22.04):** `UNscan-x86_64.AppImage`.
  Make it executable (`chmod +x UNscan-x86_64.AppImage`) and run it.

Early builds are not code-signed. Windows SmartScreen may warn you ("More info", then "Run
anyway"), and macOS may ask you to allow the app in System Settings, Privacy & Security.
Uninstalling keeps downloaded models. Settings deletes the Fast models. To remove all
downloaded models, including Turtle models, remove the `UNscan` folder in
`%LOCALAPPDATA%` (Windows), `~/Library/Application Support` (macOS) or `~/.local/share/unscan`
(Linux).

## For developers

You need [uv](https://docs.astral.sh/uv/). It installs Python 3.13 and all dependencies.

```bash
uv sync                          # create .venv with everything
uv run python -m unscan    # start the app
```

The same executable also runs without a window:

```bash
uv run python -m unscan --convert scan.png result.docx --speed hare --language cs
uv run python -m unscan --convert scan.png https://example.com/report.pdf result.docx
uv run python -m unscan --download hare --status-file status.txt
```

### Tests and checks

```bash
uv run pytest                          # fast tests; slow ones need downloaded models
uv run ruff format --check && uv run ruff check
uv run python scripts/check_sizes.py   # file size limits
```

On pushes to `main` and on pull requests, GitHub runs the tests on Windows, macOS and Linux
(`tests.yml`) and the other checks once (`checks.yml`), each only when a file it looks at changed.

### Build the installer locally

```bash
uv run pyinstaller packaging/app.spec --noconfirm
```

This writes `dist/UNscan/` (Windows, Linux) or `dist/UNscan.app` (macOS). On Linux,
`bash packaging/appimage.sh` then makes `dist/UNscan-x86_64.AppImage`. On Windows,
[Inno Setup](https://jrsoftware.org/isinfo.php) then turns the folder into an installer:
`iscc /DAppVersion=0.2.0 packaging\windows.iss`. PyInstaller cannot build for another system,
so each system builds its own installer.

### Make a release

1. Set `version` in `pyproject.toml` (the only place with it) and run `uv lock`. Add the
   version to [CHANGELOG.md](CHANGELOG.md) and to the website's "What's new" page.
2. Commit, then tag it, for example `git tag v0.2.0` and `git push origin v0.2.0`. The tag must
   equal the `pyproject.toml` version with a `v` in front, otherwise the workflow stops.
3. The release workflow builds the Windows installer, the macOS disk image and the Linux
   AppImage and attaches them, with their SHA-256 sums, to a new **draft** GitHub Release. Try them
   on real machines, then publish the draft. Details: [docs/build-and-release.md](docs/build-and-release.md).

### Build the website

The project website in `site/` is generated from the locale files and templates for GitHub Pages.

```bash
uv run python scripts/build_site.py                                     # write the pages
UNSCAN_HOME=.test-home uv run python scripts/make_site_images.py  # scans and screenshots
```

Details, the domain switch and the search-engine checklist are in [docs/website.md](docs/website.md).

### Documentation

All design documents are in [docs/](docs/INDEX.md): [product](docs/product.md),
[architecture](docs/architecture.md), [OCR and models](docs/ocr-and-models.md),
[coding rules](docs/rules.md), [build and release](docs/build-and-release.md), the
[website](docs/website.md) and the [roadmap](docs/roadmap.md).

## Licence and credits

UNscan is released under the [MIT licence](LICENSE). It stands on the work of others:

- [Docling](https://github.com/docling-project/docling) (MIT), the document conversion engine.
- [GLM-OCR](https://huggingface.co/zai-org/GLM-OCR) (MIT), the model behind the Thorough mode.
- [pywebview](https://pywebview.flowrl.com/) (BSD-3-Clause), which shows the window.
- [RapidOCR](https://github.com/RapidAI/RapidOCR) and the PaddleOCR models it runs
  (Apache-2.0), the text recognition behind 🐇 Fast.
- [EasyOCR](https://github.com/JaidedAI/EasyOCR) (Apache-2.0), an older text reader you can add
  as an extra model.
- [Noto Emoji](https://github.com/googlefonts/noto-emoji) (Apache-2.0), the hare, turtle and coffee
  pictures. See [NOTICE.md](src/unscan/assets/NOTICE.md) for the full licence text.
- [IBM Plex](https://github.com/IBM/plex) (SIL OFL 1.1), the bundled typeface. The licence is in
  [OFL.txt](src/unscan/web/fonts/OFL.txt). The look follows [IBM Carbon](https://carbondesignsystem.com/).
