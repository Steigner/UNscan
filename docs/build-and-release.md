# Build and release

## Supported systems

- Windows 10 and 11, 64-bit.
- macOS on Apple Silicon (M1 and newer). Intel Macs are out: current PyTorch versions no longer
  support them. Revisit only if the build without PyTorch works
  ([ocr-and-models.md](ocr-and-models.md#which-parts-of-docling-we-install)).
- Linux on x86_64 with glibc 2.35 or newer (Ubuntu 22.04, Debian 12, Fedora 36 and later), as an
  AppImage. The window is Qt WebEngine (PySide6), bundled whole, so no system web view is needed.

## How Python becomes an installer

Python is not compiled. PyInstaller copies our code, the Python interpreter and all libraries
into one folder and adds a small launcher, so users don't need Python.

1. **PyInstaller** (one-folder mode) builds `dist/<App>/` with `<App>.exe` on Windows or `<App>`
   on Linux, or `dist/<App>.app` on macOS. The recipe is `packaging/app.spec`; its entry script is
   the tiny `packaging/launcher.py`, because the package's `__main__.py` uses relative imports. The
   local build takes about 7 minutes and the folder is about 1.1 GB. On Windows the `.exe` gets its
   name, publisher and version in the file properties (SignPath requires them).
2. **Windows:** Inno Setup (`packaging/windows.iss`) turns the folder into `<App>-Setup.exe`.
   It installs per user into `%LOCALAPPDATA%\Programs\<App>` without admin rights, adds a Start
   menu entry and an uninstaller, and speaks Czech and English.
3. **macOS:** `hdiutil` packs the `.app` into `<App>.dmg`. Users drag the app to Applications.
4. **Linux:** `bash packaging/appimage.sh` packs the folder into `<App>-x86_64.AppImage` with
   appimagetool. The script downloads appimagetool and the AppImage runtime once into
   `build/appimage/` and checks them against pinned SHA-256 sums. Users make the file executable
   and run it. The PyTorch build is the small CPU one on Linux too (PyPI's default brings CUDA).
   PyInstaller copies every library it finds into the folder, except glibc and the graphics
   drivers. The release workflow therefore first installs the X11, NSS and ALSA libraries that Qt
   links to, so the AppImage carries them and runs on desktops without them.
5. **Models are not in the installer.** They are downloaded on first run. The catalogue lives on
   the project website. Before a release, run `uv run python scripts/build_model_catalog.py --check`.
   If there are differences, rebuild the catalogue with
   `uv run python scripts/build_model_catalog.py` and regenerate the site with
   `uv run python scripts/build_site.py`, and commit. See [catalog-maintenance.md](catalog-maintenance.md).
6. **Icon:** `assets/icon.ico` (Windows), `assets/icon.icns` (macOS), `assets/icon.png` (Linux)
   and `web/img/icon.svg` (favicon), all drawn from one list of shapes in `scripts/icon_art.py`. Run
   `uv run python scripts/make_icons.py --icon-only` after changing it.

Use one-folder mode, not one-file: a single exe unpacks about 1 GB on every start, and antivirus
programs flag it more often.

## Lessons from the prototype

The prototype's PyInstaller command needed these settings for Docling. Move them into `app.spec`:

- collect everything from `docling`, `docling_core`, `docling_ibm_models`, `docling_parse`,
  `rapidocr`, `easyocr` and on macOS `ocrmac` (Docling imports the last two only when the user
  picks them in the options of Fast); keep the transformers model code of GLM-OCR and
  CodeFormulaV2 (`idefics3`, `llama`, `gpt2`);
- copy `packaging/licenses` (LGPL-3.0 and GPL-3.0) on every system: python-bidi, which EasyOCR needs;
- collect `webview` (pywebview and its WebView2 files), `clr_loader`, `pythonnet` on Windows, the
  `web/` folder and the data files of `latex2mathml`;
- collect the `torchvision` binaries, including `_C_stable.pyd` and `image_stable.pyd`;
- copy the package metadata of `docling` and `docling-slim`;
- run `multiprocessing.freeze_support()` first in `__main__.py`.

The prototype build was 992 MB, of which PyTorch was 379 MB.

The window needs the Microsoft Edge WebView2 runtime on Windows (preinstalled on Windows 11 and
current Windows 10) and the system WKWebView on macOS. A frozen build with pywebview was smoke-tested on
Windows 11 on 2026-11-27: the window opens, the page, fonts and the Python bridge work.

## GitHub Actions

Free for public repositories, including the macOS machines. In a private repository the minutes
are limited and macOS minutes count ten times, so make the repository public before the first tag.
Every action is pinned to a commit SHA, with its version in a comment.

- Pushes to `main` and pull requests start only the workflows whose files changed (`paths`), and
  a newer push cancels the older run of the same branch:
  - `.github/workflows/tests.yml`: the fast tests on Windows, macOS and Ubuntu, when `src/`,
    `tests/`, `scripts/`, `site/` or the dependencies changed. Documentation alone skips it.
  - `.github/workflows/checks.yml`: `uv lock --check`, `ruff format --check`, `ruff check` and the
    size-limit check, once on Ubuntu with only the development tools, when a `.py`, `.js`,
    `.css` or `.md` file or the dependencies changed.
  - `.github/workflows/pages.yml`: the website, when `site/` changed.
  - Changes to `packaging/` start nothing: try them with "Run workflow" on the release workflow.
- `.github/workflows/release.yml` runs when a tag `v*` is pushed:
  1. three jobs run in parallel, on `windows-latest`, `macos-latest` and `ubuntu-22.04` (the oldest
     runner, so the AppImage works with older glibc versions);
  2. each runs `uv sync --frozen` and PyInstaller, then Inno Setup, `hdiutil` or `appimage.sh`;
  3. each uploads its installer as a workflow artifact;
  4. a final job downloads the three, writes `SHA256SUMS.txt`, creates a build provenance
     attestation and a **draft** GitHub Release with `<App>-Setup.exe`, `<App>.dmg`,
     `<App>-x86_64.AppImage` and the sums. Its text is the version's section of `CHANGELOG.md`,
     followed by GitHub's list of commits. A maintainer publishes it after trying the installers.
- "Run workflow" on the release workflow (manual start) builds the three installers without a
  release. They stay as workflow artifacts for 90 days: a way to try the packaging.

PyInstaller cannot build for another system, so each system builds its own installer.

## Making a release

1. Update `version` in `pyproject.toml` and run `uv lock`. It is the only place with the version
   number; the About dialog and the installer read it from there.
2. Add a section `## <version> (<date>)` to `CHANGELOG.md`, and the news to the website
   (`scripts/sitegen/locales/*.json`, then `uv run python scripts/build_site.py`). Without the
   section the release workflow stops before it creates the release.
3. Commit, then run `git tag v0.2.0` and `git push origin v0.2.0` (with the new version).
4. Wait for the release workflow, then try the installers on real machines.

## Checking a download

```bash
sha256sum --check --ignore-missing SHA256SUMS.txt               # the file is not damaged
gh attestation verify UNscan-Setup.exe --repo <owner>/<repository>  # built here, from this commit
```

Attestations of public repositories are free; a private repository needs GitHub Enterprise Cloud.

## Code signing (later, milestone M3)

Early builds are unsigned. Windows shows a SmartScreen warning and macOS blocks the app until the
user allows it in System Settings. That is fine for testers, not for the public release.

- **Windows:** SignPath (free for open-source projects after an application) or a paid
  certificate. A new signature still shows warnings until the app gains reputation.
- **macOS:** Apple Developer Program membership; `codesign`, `notarytool` and `stapler` run in
  the release workflow.
- Signing keys and passwords live in GitHub Secrets, never in the repository.
