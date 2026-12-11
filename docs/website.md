# Website

The project website is a static site in `site/`, published with GitHub Pages. Its job is to get
the app downloaded: explain the promise in one screen, show the result, answer the doubts and rank
in search engines. The home, user guide, release notes, licences and model catalogue are available
in all 10 interface languages.

## What is in `site/`

| Path | Written by | What it is |
|---|---|---|
| `index.html`, `<locale>/index.html` | `scripts/build_site.py` | Home pages |
| `licences/`, `cs/licence/`, `<locale>/licences/` | `scripts/build_site.py` | Component licences |
| `models/`, `cs/modely/`, `<locale>/models/` | `scripts/build_site.py` | Model catalogue pages rendered from `models.json`. Notes use the page's language, with English as the fallback. |
| `guide/`, `cs/navod/`, `<locale>/guide/` | `scripts/build_site.py` | User guide |
| `changes/`, `cs/novinky/`, `<locale>/changes/` | `scripts/build_site.py` | What's new |
| `404.html`, `sitemap.xml`, `robots.txt`, `llms.txt` | `scripts/build_site.py` | Support files |
| `css/`, `js/`, `fonts/` | by hand | IBM Carbon look, IBM Plex (OFL), a small script |
| `img/`, `favicon.*` | `scripts/make_site_images.py` | Scans, app screenshots, social cards |
| `img/smartscreen-*.webp` | by hand | The owner's SmartScreen screenshots, cropped to the dialog, with what to click marked in yellow (section `#safe`) |
| `models.json` | `scripts/build_model_catalog.py` | The single catalogue endpoint for all languages |
| `google67cd278223bc06fd.html` | Google Search Console | Proves ownership of the site. Never delete it: Google checks it again. |

English lives at the root. Other home pages use lowercase locale directories, for example `es/`,
`pt-br/` and `zh-cn/`. The app and website use the same language names and order from
`src/unscan/settings.py`. The generator writes plain HTML, including the picker links, which work
without JavaScript. Links to the model catalogue use the current page language.

## Change things

- **Website texts:** `scripts/sitegen/locales/<code>.json`, using locale codes such as `pt-BR`.
  A test checks that translations have the same keys. A string can use `**bold**`,
  `` `Ctrl+V` `` for a key or `[words](target)` with a web address, `@page` or `#anchor`.
  Use `{ui:settings.fast_options}` for an exact app label in the page language.
- **What's new:** Add the new version first in `changes.versions` in each locale, using
  `CHANGELOG.md` for the text and ISO date. Use the `new`, `changed` and `fixed` groups as
  applicable, and keep the same groups and item counts across locales. Update the home
  `hero.whats_new` line and rebuild the site.
- **App texts:** `src/unscan/texts/`. Match the English keys and keep named placeholders such as
  `{name}` and `{size}`. Translations can be submitted as ordinary pull requests.
- **Layout and sections:** `scripts/sitegen/home.py`, `layout.py`, `demo.py`, `subpages.py`.
- **Look:** `site/css/base.css` (tokens, header, footer, buttons) and `sections.css` (the hero demo and
  the sections). No inline styles or scripts: the page's CSP forbids them (a test checks).
- **The sample document** in the hero demo, the pictured scan and the app screenshots:
  `scripts/sitegen/sample.py`. It is our own text, so no third-party material appears.
- Then run `uv run python scripts/build_site.py`. `--check` only reports stale files, and
  `tests/test_site.py` fails when they are stale.

After rebuilding `models.json`, run `uv run python scripts/build_site.py` to regenerate the site.

## Look at it locally

`uv run python -m http.server 8000 --bind 127.0.0.1 --directory site` serves `site/` at
`http://localhost:8000/`. Do not open the folder as `file:///.../site/`: a file address has no
"index.html by default", so the browser lists the folder, and every link of the site
(`./#features`, `cs/`, `models/`) is a folder address. On GitHub Pages they all work.

Check English and Czech home, guide and release notes in both colour schemes at 390 and 1440 px.
Headless Edge can clamp the window to about 500 px. Use viewport emulation or a same-origin
390 px iframe and check the page viewport width when testing mobile.

## The domain and the name

`SITE_URL` in `scripts/sitegen/config.py` is the only place with the address. When the project gets
its own domain: set `SITE_URL`, add a `site/CNAME` file with the domain, run the build and set the
domain in the repository's Pages settings. The old `github.io` address then redirects to it, so the
app's `models.json` address keeps working. The app name (`APP_NAME`, a test compares it with the
app) and the repository (`REPO`) are there too. The repository is `Steigner/UNscan` (renamed from
`OCR-TextGrab` on 2026-12-08, before the first release). Another rename would mean changing
`SITE_URL`, `REPO`, the update check (`updates.py`) and the model catalogue address (`catalog.py`),
and released apps would lose the catalogue: GitHub redirects the repository, but not a Pages site.

Optional tokens for Google Search Console and Bing (`SEARCH_CONSOLE_TOKEN`, `BING_TOKEN`) add the
verification meta tags.

## Pictures

`UNSCAN_HOME=.test-home uv run python scripts/make_site_images.py` draws the sample pages,
makes it look scanned, converts it with the real Fast model, photographs the app window (light and
dark) around that real result and draws the social cards. Run it again when the app's look
changes, then rebuild the site. Pass `--lang pt-BR` to regenerate one language. Edge or Chrome
must be installed.

## Publishing

`.github/workflows/pages.yml` uploads `site/` whenever it changes on `main`. One-time setup:
repository Settings, Pages, Source: GitHub Actions.

## Downloads and the counter

- The buttons link to `releases/latest/download/<file>` (`UNscan-Setup.exe`,
  `UNscan.dmg`, `UNscan-x86_64.AppImage`). These addresses work without any script as soon as a release is published.
- `site/js/site.js` puts the visitor's system (Windows, macOS or Linux) first. On a phone it offers to email the link.
- It also reads the public GitHub releases API once per hour per visitor, shows the version and
  adds up `download_count` of the three files. The count appears only above `MIN_DOWNLOADS_SHOWN`
  (100), so a small number does not put people off. If the request fails, nothing is shown.
- The site sets no cookies and has no analytics, so there is no banner. The browser contacts
  `api.github.com` for the counter; the CSP allows only that address.

## Search engine optimisation

Done in the generated pages: one `h1` per page and sensible `h2`/`h3` structure; titles under 65
and descriptions under 160 characters; self-canonical addresses; reciprocal `hreflang` links
with English as `x-default`;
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
