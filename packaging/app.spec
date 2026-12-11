# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller recipe for UNscan (one-folder, windowed).

Run from the repository root:  uv run pyinstaller packaging/app.spec --noconfirm
Windows produces dist/UNscan/UNscan.exe, macOS dist/UNscan.app, Linux dist/UNscan/UNscan.
See docs/build-and-release.md ("Lessons from the prototype") for why each block exists.
"""

import importlib.util
import re
import sys
import tomllib
from pathlib import Path

from PyInstaller.utils.hooks import (
    collect_all,
    collect_data_files,
    collect_dynamic_libs,
    collect_submodules,
    copy_metadata,
)

ROOT = Path(SPECPATH).parent  # noqa: F821 - SPECPATH is injected by PyInstaller
SRC = ROOT / "src"
ASSETS = SRC / "unscan" / "assets"
WEB = SRC / "unscan" / "web"
APP_NAME = "UNscan"
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"][
    "version"
]

datas = [
    (str(ASSETS), "unscan/assets"),  # icons, Word template, NOTICE.md
    (str(WEB), "unscan/web"),  # the page: HTML, CSS, JavaScript, IBM Plex, pictures
    (str(ROOT / "LICENSE"), "."),
]
binaries = []
hiddenimports = []
excludes = []


def add_all(package: str) -> None:
    """Collect every module, data file and binary of a package."""
    package_datas, package_binaries, package_imports = collect_all(package)
    datas.extend(package_datas)
    binaries.extend(package_binaries)
    hiddenimports.extend(package_imports)


# Docling builds its pipelines from plugins and lazy imports, so take all of it. That includes
# the standard pipeline (hare) and the VLM stage with its inference engines (turtle). EasyOCR is
# imported only when the user picks it, so PyInstaller would never find it.
for name in (
    "docling",
    "docling_core",
    "docling_ibm_models",
    "docling_parse",
    "rapidocr",
    "easyocr",
):
    add_all(name)
# pywebview picks its window backend at run time: WebView2 through pythonnet on Windows, WKWebView
# through PyObjC on macOS, Qt WebEngine through qtpy and PySide6 on Linux. Take the Windows
# runtime pieces and all of pywebview with its scripts.
add_all("webview")
if sys.platform == "win32":
    for name in ("clr_loader", "pythonnet"):
        add_all(name)
# LGPL-3.0 asks for its text and the GPL-3.0 text next to the program. They are needed for Qt on
# Linux (the PySide6 wheels do not include them) and on every system for python-bidi, which
# EasyOCR imports.
datas.append((str(ROOT / "packaging" / "licenses"), "licenses"))
if sys.platform.startswith("linux"):
    # Only the Qt modules pywebview's Qt window imports through qtpy. PyInstaller's PySide6 hooks
    # then bring Qt WebEngine with its helper process, resources and translations. All of qtpy
    # would pull in every Qt module (3D, Quick, SQL drivers) and double the size.
    for _module in (
        "QtCore",
        "QtGui",
        "QtWidgets",
        "QtNetwork",
        "QtWebChannel",
        "QtWebEngineCore",
        "QtWebEngineWidgets",
    ):
        hiddenimports += [f"qtpy.{_module}", f"PySide6.{_module}"]
    # Qt WebEngine links to the QtQuick and QtQml libraries, so the hooks would add those modules
    # with every QML plugin (3D, multimedia, virtual keyboard). A Widgets window needs only the
    # libraries, which come along as WebEngine's dependencies. qtpy tries DataVisualization only
    # in an optional import.
    excludes += [
        "PySide6.QtQml",
        "PySide6.QtQuick",
        "PySide6.QtQuickWidgets",
        "PySide6.QtDataVisualization",
        "qtpy.QtDataVisualization",
    ]
if sys.platform == "darwin":
    # GLM-OCR runs through MLX on Apple Silicon. Docling imports ocrmac (macOS text recognition,
    # a text reader of Fast) only when the user picks it.
    for name in ("mlx", "mlx_vlm", "ocrmac"):
        if importlib.util.find_spec(name) is not None:
            add_all(name)

datas += collect_data_files("latex2mathml")

# transformers loads models lazily by name, which PyInstaller cannot see. Keep its core, the
# Auto* classes, the model code GLM-OCR needs (glm_ocr inherits from glm4v; its processor
# is glm46v's) and CodeFormulaV2's (idefics3 with a llama text model and a GPT-2 tokenizer, the
# formula and code reader of Fast), and leave out the several hundred other model families.
_TRANSFORMERS_MODELS = (
    "transformers.models.auto",
    "transformers.models.glm_ocr",
    "transformers.models.glm46v",
    "transformers.models.glm4v",
    "transformers.models.idefics3",
    "transformers.models.llama",
    "transformers.models.gpt2",
)


def _keep_transformers_module(name: str) -> bool:
    return not name.startswith("transformers.models.") or name.startswith(_TRANSFORMERS_MODELS)


hiddenimports += collect_submodules("transformers", filter=_keep_transformers_module)
hiddenimports += collect_submodules("unscan")

# torchvision: the stable-ABI extension modules (_C_stable, image_stable) are not found by
# the dynamic-library scan, so add them by hand.
binaries += collect_dynamic_libs("torchvision")
_torchvision = importlib.util.find_spec("torchvision")
if _torchvision is not None and _torchvision.submodule_search_locations:
    _folder = Path(next(iter(_torchvision.submodule_search_locations)))
    for _lib in _folder.glob("*_stable.*"):
        if _lib.suffix in {".pyd", ".so", ".dylib"}:
            binaries.append((str(_lib), "torchvision"))

# Docling finds its plugins through entry points, and transformers and our own version check
# read package metadata, so the .dist-info folders must ship.
for distribution in (
    "docling",
    "docling-slim",
    "docling-core",
    "docling-ibm-models",
    "transformers",
    "unscan",
):
    datas += copy_metadata(distribution)
# python-bidi (LGPL-3.0) ships its own licence texts and the list of the Rust crates compiled
# into it in its .dist-info folder.
datas += copy_metadata("python-bidi")

a = Analysis(  # noqa: F821
    [str(ROOT / "packaging" / "launcher.py")],
    pathex=[str(SRC)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    # LGPL-3.0 lets users swap the library for their own build. PyInstaller would put python-bidi's
    # Python files into the archive inside the program, so keep them as plain files next to its
    # compiled part in _internal/bidi.
    module_collection_mode={"bidi": "py"},
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)  # noqa: F821


def windows_version_info():
    """Name, publisher and version in the Windows file properties.

    Code signing (SignPath) requires them, and antivirus heuristics trust a file more with them.
    """
    from PyInstaller.utils.win32.versioninfo import (
        FixedFileInfo,
        StringFileInfo,
        StringStruct,
        StringTable,
        VarFileInfo,
        VarStruct,
        VSVersionInfo,
    )

    # "0.2.0b1" -> (0, 2, 0, 0): Windows takes four numbers, the pre-release mark stays in the text.
    numbers = tuple(int(part) for part in re.match(r"\d+\.\d+\.\d+", VERSION)[0].split(".")) + (0,)
    texts = {
        "CompanyName": "UNscan contributors",
        "FileDescription": APP_NAME,
        "FileVersion": VERSION,
        "InternalName": APP_NAME,
        "LegalCopyright": "MIT License, UNscan contributors",
        "OriginalFilename": f"{APP_NAME}.exe",
        "ProductName": APP_NAME,
        "ProductVersion": VERSION,
    }
    return VSVersionInfo(
        ffi=FixedFileInfo(filevers=numbers, prodvers=numbers),
        kids=[
            StringFileInfo(
                [StringTable("040904B0", [StringStruct(k, v) for k, v in texts.items()])]
            ),
            VarFileInfo([VarStruct("Translation", [0x0409, 1200])]),  # US English, Unicode
        ],
    )


exe = EXE(  # noqa: F821
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=APP_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ASSETS / "icon.ico") if sys.platform == "win32" else None,
    version=windows_version_info() if sys.platform == "win32" else None,
)
coll = COLLECT(  # noqa: F821
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name=APP_NAME,
)

if sys.platform == "darwin":
    app = BUNDLE(  # noqa: F821
        coll,
        name=f"{APP_NAME}.app",
        icon=str(ASSETS / "icon.icns"),
        bundle_identifier="io.github.steigner.unscan",
        version=VERSION,
        info_plist={
            "CFBundleName": APP_NAME,
            "CFBundleDisplayName": APP_NAME,
            "CFBundleShortVersionString": VERSION,
            "NSHighResolutionCapable": True,
            # The browser also opens http:// pages, which App Transport Security refuses.
            "NSAppTransportSecurity": {"NSAllowsArbitraryLoadsInWebContent": True},
        },
    )
