"""Show the website in your browser the way GitHub Pages will serve it.

    uv run python scripts/serve_site.py          # http://localhost:8000/
    uv run python scripts/serve_site.py 8080     # another port

Opening site/index.html straight from the disk works, but a folder address such as
file:///.../site/#features only lists the folder: a file address has no "index.html by default".
Every link of the site (./#features, cs/, models/) is a folder address, so browse it through this
small local server instead. Stop it with Ctrl+C.
"""

from __future__ import annotations

import sys
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SITE_DIR = Path(__file__).resolve().parents[1] / "site"
HOST = "127.0.0.1"


def main() -> int:
    """Serve site/ until interrupted."""
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    handler = partial(SimpleHTTPRequestHandler, directory=str(SITE_DIR))
    with ThreadingHTTPServer((HOST, port), handler) as server:
        address = f"http://localhost:{port}/"
        print(f"Serving {SITE_DIR} at {address} (Ctrl+C to stop)")
        webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
