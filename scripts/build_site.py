"""Build the project website in site/ (HTML pages, sitemap.xml, robots.txt, llms.txt).

    uv run python scripts/build_site.py          # write the files
    uv run python scripts/build_site.py --check  # fail if the files are out of date (for CI)

The CSS, script, fonts and pictures in site/ are written by hand or by make_site_images.py.
"""

from __future__ import annotations

import argparse

from sitegen.build import stale_files, write_all
from sitegen.config import ROOT


def main() -> int:
    """Write the site, or with ``--check`` only report files that are out of date."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="do not write, fail if stale")
    args = parser.parse_args()
    if args.check:
        stale = stale_files()
        for path in stale:
            print(f"out of date: {path.relative_to(ROOT).as_posix()}")
        return int(bool(stale))
    for path in write_all():
        print(path.relative_to(ROOT).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
