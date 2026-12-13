# Rules: how we write code and docs

The main rule is KISS: keep it simple. When in doubt, choose the boring, obvious solution that a
junior developer understands on first reading.

## Size limits (checked in CI)

| What | Limit |
|---|---|
| Python file | max 500 lines, aim for about 300 |
| Function | aim for 40 lines or fewer; complexity max 10 (ruff `C901`) |
| Document in `docs/` | max 150 lines |
| Line length in code | max 100 characters |

When a file grows past its target, split it by responsibility, not just by size.

## Readable code

- Plain functions first. Use a class only for something that keeps state: the main window, a
  dialog, the settings dataclass.
- No inheritance trees, plugin systems, metaclasses, clever decorators or global mutable state.
- Clear names. No abbreviations except well-known ones (`pdf`, `ocr`, `ui`).
- Comments explain *why*. The code shows *what*.
- One module, one responsibility (see [architecture.md](architecture.md#modules)).
- Modules outside `ui_*` never import `webview` or any other UI library.
- The web page has no framework, no bundler and no inline scripts or styles (see the CSP in
  `web/index.html`). Its `.js` and `.css` files obey the same 500-line limit.
- Logic raises clear exceptions. The UI catches them and shows a human message.
- Code, comments, docstrings and docs are in English.

## Docstrings: Google style, everywhere

Every module, class and public function has a docstring. Every function has type hints.

```python
def export_docx(document: DoclingDocument, path: Path, template: Path | None = None) -> None:
    """Write a Docling document to a Word file.

    Headings become Word headings, tables become Word tables and pictures
    are placed inline. Text boxes are never used.

    Args:
        document: The converted document.
        path: Where to save the .docx file.
        template: A .docx file whose styles are used. The default template if None.

    Raises:
        OSError: If the file cannot be written.
    """
```

A module docstring says in 1–3 lines what the module is for and what it must not do.

## Dependencies

- v1 runtime dependencies: `docling-slim` with the chosen extras (they bring PyTorch and
  transformers), `pywebview`, `python-docx`, `openpyxl`, `pillow`, `beautifulsoup4` (already used
  by Docling, about 110 KB compressed).
- A new dependency needs one line in the pull request: what it is for and how big it is.
- Prefer the standard library. No pandoc, no web frameworks, no config or DI frameworks.

## Offline and privacy

- Only six things may use the network: the download child process started by `models.py`, only
  after the user clicks "Download"; `updates.py`, only while the user has switched on
  "Check for new versions automatically" in Settings (off by default); `catalog.py`, only while the
  user has switched on "Load the latest model list from the website" in Settings (off by default)
  and opens "Add a model…" (one request for `models.json` on the project website); the Ko-fi
  iframe of the "Support me" pop-up, which exists only while the user has that pop-up open; the
  [built-in browser](browser.md), only while the user has its window open; and the links the user
  adds, only when they start a conversion.
- The built-in browser is a separate process and loads pages as any browser does. It keeps their
  cookies and storage on this computer until the user signs out of the site in Settings. UNscan
  does not read passwords.
- Link conversion makes HTTP(S) requests for the linked file or HTML (through the system proxy
  when one is set, like the update check). It follows HTTP(S) redirects and up to three quick
  `<meta http-equiv="refresh">` redirects with delays of at most five seconds. It also fetches
  picture addresses from `<img>` in the retained main content, including lazy-loading attributes
  when the primary address is missing or a placeholder.
  Redirects and picture requests can reach non-public addresses only if the input link is non-public.
  Through a proxy, UNscan can check local DNS results but cannot verify the proxy's destination peer.
  At most 40 pictures are tried, with limits of 10 MiB and 40 million pixels per picture
  and 60 MiB and 150 million pixels per page. UNscan
  checks PNG, JPEG, GIF and WEBP by their bytes and passes them to Docling as inline data.
  Requests send the UNscan User-Agent with no cookies, login or referrer. Scripts, stylesheets
  and frames are never fetched. Docling reads pictures from inline data only.
- The model catalogue is data, never code. It can only name Docling presets that the installed
  Docling already knows; the repository, revision and engine are looked up in Docling itself
  (`extra_models.py`), never taken from the catalogue. A model that needs `trust_remote_code`
  (its own code) is not offered and is refused again at download time.
- The CSP allows frames from `https://ko-fi.com` and nothing else (`frame-src`; a test checks
  it). The iframe is sandboxed without top navigation and sends no referrer.
- No telemetry, no crash reporting. The version check sends no information about the user.
- Support and release links are handed to the user's browser (`open_link`).
- Docling never uploads documents. Temporary files are deleted after conversion.

## Tests

- `pytest`. Tests live in `tests/`, one test file per module.
- Fast tests need no models, finish in under 30 seconds and run on every push that changes code.
- Exporters are tested with small `DoclingDocument`s built inside the test.
- One slow end-to-end test (marked `slow`) converts a sample image with real models. Run it
  before every release.

## Tools and enforcement

- `uv` manages Python and the dependencies. `uv.lock` is committed.
- `ruff format` formats the code. `ruff check` lints it, docstrings included.
- A short script checks the size limits.
- CI fails on lint errors, missing docstrings, files over the limits or failing tests.

```toml
[tool.ruff]
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "D", "C901"]

[tool.ruff.lint.pydocstyle]
convention = "google"

[tool.ruff.lint.mccabe]
max-complexity = 10
```

## Docs

- Each file in `docs/` covers one topic and stays under 150 lines.
- When code changes behaviour that a doc describes, update the doc in the same pull request.
