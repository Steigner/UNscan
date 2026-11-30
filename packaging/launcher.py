"""Entry script for PyInstaller.

The package's own ``__main__.py`` uses relative imports, so it cannot be the entry script of a
frozen app. This file starts it instead.
"""

import multiprocessing

from unscan.__main__ import main

if __name__ == "__main__":
    # PyInstaller's recommended spot; main() calls it again first thing, which is harmless.
    multiprocessing.freeze_support()
    raise SystemExit(main())
