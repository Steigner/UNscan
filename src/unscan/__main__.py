"""Launch the desktop app, its browser window, a local conversion or a model download."""

from __future__ import annotations

import argparse
import multiprocessing
import os
import sys
from pathlib import Path
from typing import cast

from . import APP_NAME
from .fast_options import READERS, TABLE_MODES, FastOptions
from .models import enable_offline_mode, run_download
from .settings import (
    LANGUAGE_CODES,
    OUTPUT_FORMATS,
    Language,
    OutputFormat,
    app_dirs,
    is_model_id,
    migrate_app_dirs,
)
from .source_info import MAX_SOURCES, Source


def _download(speed: str, status_file: Path) -> int:
    try:
        with status_file.open("w", encoding="utf-8", buffering=1) as status:

            def report(progress: float | None) -> None:
                status.write(f"progress {'?' if progress is None else progress}\n")

            try:
                run_download(speed, app_dirs().models, report)
            except Exception as exc:
                message = " ".join(str(exc).splitlines()) or type(exc).__name__
                status.write(f"error {message}\n")
                return 1
            status.write("done\n")
            return 0
    except OSError as exc:
        print(exc, file=sys.stderr)
        return 1


def _convert(
    sources: list[Source], output: Path, speed: str, language: Language, fast: FastOptions
) -> int:
    from .batch import convert_sources
    from .convert import ConversionError
    from .export_files import exporters
    from .export_other import NoTablesError
    from .texts import t

    try:
        document = convert_sources(sources, speed, language, fast=fast)
        exporters()[_output_format(output)](document, output)
    except ConversionError as exc:
        print(t(exc.text_key, language), file=sys.stderr)
        if exc.source is not None:
            print(
                t("error.in_source", language, number=exc.source, name=exc.source_name),
                file=sys.stderr,
            )
        if exc.details:
            print(exc.details, file=sys.stderr)
        return 1
    except NoTablesError:
        print(t("result.no_tables", language), file=sys.stderr)
        return 1
    except OSError as exc:
        print(t("error.save_failed", language), exc, file=sys.stderr)
        return 1
    return 0


def _output_format(output: Path) -> OutputFormat:
    """Return the format an output file name asks for; the extension is not case-sensitive."""
    return cast(OutputFormat, output.suffix.lower().lstrip("."))


def _conversion_paths(
    parser: argparse.ArgumentParser, arguments: list[str]
) -> tuple[list[Source], Path]:
    if len(arguments) < 2:
        parser.error("--convert requires at least one input and an output path")
    *inputs, name = arguments
    if len(inputs) > MAX_SOURCES:
        parser.error(f"--convert combines at most {MAX_SOURCES} inputs")
    output = Path(name)
    if _output_format(output) not in OUTPUT_FORMATS:
        endings = [f".{fmt}" for fmt in OUTPUT_FORMATS]
        parser.error(f"output must end in {', '.join(endings[:-1])}, or {endings[-1]}")
    return [value if "://" in value else Path(value) for value in inputs], output


def _browse(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    """Run the built-in browser; the app starts this as its own process."""
    if args.capture_dir is None:
        parser.error("--browser requires --capture-dir")
    from .ui_browser import run_browser

    return run_browser(args.browser, args.capture_dir, args.language or "en")


def _model_argument(text: str) -> str:
    """Accept ``hare``, ``turtle`` or the id of an extra model."""
    if not is_model_id(text):
        raise argparse.ArgumentTypeError(f"invalid model id {text!r}")
    return text


def _ensure_std_streams() -> None:
    """Give a windowed app (no console) real streams, because libraries may write to them."""
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """Dispatch the app, offline conversion, or a child: the browser window or a download.

    Args:
        argv: Arguments to parse, defaulting to the process arguments.

    Returns:
        The exit code for the selected command.
    """
    multiprocessing.freeze_support()
    _ensure_std_streams()
    migrate_app_dirs()
    arguments = sys.argv[1:] if argv is None else argv
    if not arguments:
        enable_offline_mode()
        from .ui_main import run_app

        run_app()
        return 0

    parser = argparse.ArgumentParser(prog=APP_NAME)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--download", metavar="MODEL", type=_model_argument)
    mode.add_argument(
        "--convert",
        nargs="+",
        metavar="PATH_OR_URL",
        help="convert INPUT [INPUT ...] OUTPUT, with file paths or HTTP(S) links as inputs",
    )
    # The app starts its browser window with these; they are not for people.
    mode.add_argument("--browser", metavar="URL", help=argparse.SUPPRESS)
    parser.add_argument("--capture-dir", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--status-file", type=Path)
    parser.add_argument("--speed", metavar="MODEL", type=_model_argument)
    parser.add_argument("--language", choices=LANGUAGE_CODES)
    # The options of the Fast model (see fast_options); other models ignore them.
    parser.add_argument("--reader", choices=READERS)
    parser.add_argument("--tables", choices=TABLE_MODES)
    parser.add_argument("--formulas", action="store_true")
    try:
        args = parser.parse_args(arguments)
        if args.browser is not None:
            return _browse(parser, args)
        conversion_options = (args.speed, args.language, args.reader, args.tables)
        if args.download is not None:
            if args.status_file is None or args.formulas or any(conversion_options):
                parser.error("--download requires --status-file and accepts no conversion options")
            return _download(args.download, args.status_file)

        if args.status_file is not None:
            parser.error("--status-file requires --download")
        sources, output = _conversion_paths(parser, args.convert)
    except SystemExit as exc:
        return int(exc.code)

    enable_offline_mode()
    default = FastOptions()
    fast = FastOptions(args.reader or default.reader, args.tables or default.tables, args.formulas)
    return _convert(sources, output, args.speed or "hare", args.language or "en", fast)


if __name__ == "__main__":
    sys.exit(main())
