# Build and release

## Supported systems

- Windows 10 and 11, 64-bit.
- macOS on Apple Silicon (M1 and newer). Intel Macs are out: current PyTorch versions no longer
  support them. Revisit only if the build without PyTorch works
  ([ocr-and-models.md](ocr-and-models.md#which-parts-of-docling-we-install)).

## How Python becomes an installer

Python is not compiled. PyInstaller copies our code, the Python interpreter and all libraries
into one folder and adds a small launcher, so users don't need Python.

1. **PyInstaller** (one-folder mode) builds `dist/<App>/` with `<App>.exe` on Windows, or
   `dist/<App>.app` on macOS. The recipe is `packaging/app.spec`; its entry script is the tiny
   `packaging/launcher.py`, because the package's `__main__.py` uses relative imports. The local build
   takes about 7 minutes and the folder is about 1.1 GB.
2. **Windows:** Inno Setup (`packaging/windows.iss`) turns the folder into `<App>-Setup.exe`.
   It installs per user into `%LOCALAPPDATA%\Programs\<App>` without admin rights, adds a Start
   menu entry and an uninstaller, and speaks Czech and English.
3. **macOS:** `hdiutil` packs the `.app` into `<App>.dmg`. Users drag the app to Applications.
4. **Models are not in the installer.** They are downloaded on first run. The app shows the
   bundled catalogue (`assets/models.json`) by default. Before a release, run
   `uv run python scripts/build_model_catalog.py --check`. If there are differences, rebuild both
   copies with `uv run python scripts/build_model_catalog.py`, rebuild the site with
   `uv run python scripts/build_site.py`, and commit. See [catalog-maintenance.md](catalog-maintenance.md).
5. **Icon:** `assets/icon.ico` (Windows), `assets/icon.icns` (macOS) and `web/img/icon.svg`
   (favicon), all drawn from one list of shapes in `scripts/icon_art.py`. Run
   `uv run python scripts/make_icons.py --icon-only` after changing it.

Use one-folder mode, not one-file: a single exe unpacks about 1 GB on every start, and antivirus
programs flag it more often.

## Lessons from the prototype

The prototype's PyInstaller command needed these settings for Docling. Move them into `app.spec`:

- collect everything from `docling`, `docling_core`, `docling_ibm_models`, `docling_parse` and
  `rapidocr`;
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

Free for public repositories, including the macOS machines.

- `.github/workflows/ci.yml` runs on every push and pull request on a Windows machine:
  `uv lock --check`, `uv sync --frozen`, `ruff format --check`, `ruff check`, the size-limit check
  and the fast tests.
- `.github/workflows/release.yml` runs when a tag `v*` is pushed:
  1. two jobs run in parallel, on `windows-latest` and `macos-latest`;
  2. each runs `uv sync --frozen` and PyInstaller, then Inno Setup or `hdiutil`;
  3. each uploads its installer as a workflow artifact;
  4. a final job downloads both and creates a **draft** GitHub Release with `<App>-Setup.exe` and
     `<App>.dmg`. A maintainer publishes it by hand after trying both installers.

PyInstaller cannot build for another system, so each system builds its own installer.

## Making a release

1. Update `version` in `pyproject.toml`. It is the only place with the version number; the About
   dialog and the installer read it from there.
2. Commit, then run `git tag v0.1.0` and `git push origin v0.1.0`.
3. Wait for the release workflow, then try both installers on real machines.

## Code signing (later, milestone M3)

Early builds are unsigned. Windows shows a SmartScreen warning and macOS blocks the app until the
user allows it in System Settings. That is fine for testers, not for the public release.

- **Windows:** SignPath (free for open-source projects after an application) or a paid
  certificate. A new signature still shows warnings until the app gains reputation.
- **macOS:** Apple Developer Program membership; `codesign`, `notarytool` and `stapler` run in
  the release workflow.
- Signing keys and passwords live in GitHub Secrets, never in the repository.
