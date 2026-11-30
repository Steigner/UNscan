# Website

The project website is a static site in `site/`, published with GitHub Pages. Its job is to get
the app downloaded: explain the promise in one screen, show the result, answer the doubts and rank
in search engines. It has two languages (English at the root, Czech under `cs/`), a licences page
in both and an English-only model catalogue.

## What is in `site/`

| Path | Written by | What it is |
|---|---|---|
| `index.html`, `cs/index.html` | `scripts/build_site.py` | Home page in English and Czech |
| `licences/`, `cs/licence/` | `scripts/build_site.py` | Every component and its licence |
| `models/` | `scripts/build_site.py` | The model catalogue, rendered from `models.json` |
| `404.html`, `sitemap.xml`, `robots.txt`, `llms.txt` | `scripts/build_site.py` | Support files |
| `css/`, `js/`, `fonts/` | by hand | IBM Carbon look, IBM Plex (OFL), a small script |
| `img/`, `favicon.*` | `scripts/make_site_images.py` | Scans, app screenshots, social cards |
| `models.json` | `scripts/build_model_catalog.py` | The catalogue the app downloads |

The HTML is generated because two languages share one header, footer, structured data and
language links. Written by hand they would drift apart, which hurts search ranking. The generator
is the standard library only (`scripts/sitegen/`); what it writes is plain HTML.

## Change things

- **Texts:** `scripts/sitegen/texts_en*.py` and `texts_cs*.py`. A test checks that both languages
  have the same keys. Marks inside a text: `**bold**`, `` `Ctrl+V` `` for a key, `[words](target)`
  where the target is a web address, `@page` or `#anchor`.
- **Layout and sections:** `scripts/sitegen/home.py`, `layout.py`, `demo.py`, `subpages.py`.
- **Look:** `site/css/base.css` (tokens, header, footer, buttons) and `sections.css` (the hero demo and
  the sections). No inline styles or scripts: the page's CSP forbids them (a test checks).
- **The sample document** in the hero demo, the pictured scan and the app screenshots:
  `scripts/sitegen/sample.py`. It is our own text, so no third-party material appears.
- Then run `uv run python scripts/build_site.py`. `--check` only reports stale files, and
  `tests/test_site.py` fails when they are stale.

## Look at it locally

`uv run python scripts/serve_site.py` serves `site/` at `http://localhost:8000/` and opens the
browser. Do not open the folder as `file:///.../site/`: a file address has no "index.html by
default", so the browser lists the folder, and every link of the site (`./#features`, `cs/`,
`models/`) is a folder address. On GitHub Pages they all work.

## The domain and the name

`SITE_URL` in `scripts/sitegen/config.py` is the only place with the address. When the project gets
its own domain: set `SITE_URL`, add a `site/CNAME` file with the domain, run the build and set the
domain in the repository's Pages settings. The old `github.io` address then redirects to it, so the
app's `models.json` address keeps working. The app name (`APP_NAME`, a test compares it with the
app) and the repository (`REPO`) are there too. The app is called Unscan, but the repository is
still `Steigner/OCR-TextGrab`, so `SITE_URL`, `REPO`, the update check (`updates.py`) and the model
catalogue address (`catalog.py`) keep the old slug. After renaming the repository on GitHub, change
those four places and the `Pages` address (GitHub redirects the repository, but not a Pages site).

Optional tokens for Google Search Console and Bing (`SEARCH_CONSOLE_TOKEN`, `BING_TOKEN`) add the
verification meta tags.

## Pictures

`UNSCAN_HOME=.test-home uv run python scripts/make_site_images.py` draws the sample page,
makes it look scanned, converts it with the real Fast model, photographs the app window (light and
dark) around that real result and draws the social cards. Run it again when the app's look
changes, then rebuild the site. Edge or Chrome must be installed.

## Publishing

`.github/workflows/pages.yml` uploads `site/` whenever it changes on `main`. One-time setup:
repository Settings, Pages, Source: GitHub Actions.

## Downloads and the counter

- The buttons link to `releases/latest/download/<file>` (`Unscan-Setup.exe`,
  `Unscan.dmg`). These addresses work without any script as soon as a release is published.
- `site/js/site.js` puts the visitor's system first. On a phone it offers to email the link.
- It also reads the public GitHub releases API once per hour per visitor, shows the version and
  adds up `download_count` of the two files. The count appears only above `MIN_DOWNLOADS_SHOWN`
  (100), so a small number does not put people off. If the request fails, nothing is shown.
- The site sets no cookies and has no analytics, so there is no banner. The browser contacts
  `api.github.com` for the counter; the CSP allows only that address.

## Search engine optimisation

Done in the generated pages: one `h1` per page and sensible `h2`/`h3` structure; titles under 65
and descriptions under 160 characters; canonical address; `hreflang` between the languages;
Open Graph and Twitter cards with a 1200x630 picture; JSON-LD (`WebSite`, `SoftwareApplication`,
`FAQPage`, `BreadcrumbList`); `sitemap.xml`, `robots.txt`, `llms.txt`; self-hosted fonts, no
framework, lazy images with sizes, a first screen that needs no image to render; the model
catalogue as real HTML. Tests in `tests/test_site.py` guard most of it.

Searches the pages are written for: scan / screenshot / PDF to Word, editable Word from a scanned
PDF, image table to Excel, offline OCR, Czech OCR (`převod skenu do Wordu`, `OCR zdarma`,
`screenshot do Wordu`).

For the owner, after the first public release: verify the site in Google Search Console and Bing
Webmaster Tools and submit `sitemap.xml`; get a few honest links (the GitHub repository, the Docling
community, Czech tech sites and forums, Reddit, Hacker News "Show HN", AlternativeTo, Slant,
winget and Homebrew listings); add the real screenshots of the signed build; add a named author
(an About line) once you want one; later, comparison pages ("PDF24 alternative") written from your own
measured comparison (roadmap M2).

## Rules for the content

- Only claims we can back: every number comes from `docs/ocr-and-models.md` or the app. No invented
  ratings, reviews, user counts or testimonials. A downloads number comes only from GitHub.
- Say the limits: the Thorough model is experimental, OCR is never perfect, early builds are not
  signed.
- The list of network use on the home page must match [rules.md](rules.md#offline-and-privacy).
