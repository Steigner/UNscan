# Built-in browser

For web pages a link cannot give: pages behind a sign-in and pages that only JavaScript draws.
The user opens the page in a second window, signs in if needed, presses "Capture page", checks the
preview and presses "Add to UNscan". It is only as much browser as that needs: back, reload and an
address field.

It opens from the button under the link field, and from the error shown when a link is empty,
refused or cannot be downloaded. It takes the first address in that field.

## How it works

1. `ui_browser_api.py` starts `unscan --browser <address> --capture-dir <folder> --language <code>`
   as a separate process (`browser_session.py`). One browser is open at a time.
2. `ui_browser.py` shows the page. Every 0.3 s Python adds the bar (`web/browser/bar.js`, in a
   closed shadow root) to a page that lacks it, or takes a page the user added. The bar has back,
   reload, the address, "Capture page", "Back to UNscan" and a fold button. "Back to UNscan" asks
   Python to close the window; the pages added so far are already saved, and the app window is
   still there.
3. `web/browser/capture.js` copies the live page into plain HTML. The preview in the browser window
   shows exactly that copy.
4. An added page goes as HTML and JSON files into a temporary folder. The app asks every 500 ms and
   puts the page into the source list. It replaces the link to the same page; the first page also
   replaces the link the browser was opened with.
5. Convert reads it with the HTML path of links (`web_pages.py`), but keeps the whole page: no
   main-content extraction. The limits for tables, links and pictures still apply (200 pictures).

## What a capture holds

The live DOM is read instead of taking a screenshot: the text is exact, no OCR is involved, headings,
lists and tables stay what they are, and it works the same on all three systems.

- The whole page from top to bottom, sidebars included. The browser scrolls first, so parts loaded
  on scrolling exist.
- Not taken: hidden and off-screen parts, small floating elements (menus, chat bubbles), scripts,
  form fields, embedded frames, audio and video.
- Pictures are read inside the page, so they work behind a sign-in. Canvas and SVG drawings of 48 px
  or more become pictures. A picture the page may not read stays an address and is fetched like a
  picture of a linked page, without the sign-in.
- Formulas drawn by KaTeX, MathJax or MathML are marked `⟦tex:…⟧`. In running text and tables
  they become equations; in headings, links and code they stay text. Spreadsheets get the LaTeX.
  Docling joins a formula inside a `<span>` with the words beside it, so a captured page loses its
  spans before Docling reads it, and a formula in a list item is read as inline.

## Formulas without MathML

Some sites keep only the spans KaTeX draws. Read in page order they are wrong, not only untidy: a
fraction lists its denominator first, so `v/f` came out as `f v`. `web/browser/formulas.js` reads
the layout back from the positions KaTeX writes and builds MathML for the preview and TeX for the
document. A stack it does not know stays a stack, top to bottom. `tests/test_browser_formulas.py`
checks it on stored KaTeX 0.19 markup (needs Edge, so it runs on Windows).

Not covered: MathJax with its MathML switched off (on by default), and plain links, which read
the downloaded HTML without this script.

## Sign-ins

Each site has its own folder, `browser/<site>/`, next to the models folder (see
[architecture.md](architecture.md#files-on-disk)). It holds that site's cookies and storage, so the
user stays signed in. "Website sign-ins" in Settings opens a pop-up with the sites; "Sign out" closes
that site's window and deletes the folder. A sign-in that goes through another website is stored in
the folder of the site the browser was opened for.

## Safety rules (do not weaken)

- The browser window has no `js_api`: through it, any web page could reach Python objects. Messages
  go one way only: the bar leaves them and Python polls.
- Use `run_js`, not `evaluate_js`. The latter uses `eval`, which a site's content security policy
  can block.
- The address of a captured page comes from the window, never from the page.
- The bar shares the page's JavaScript world, so a hostile page could imitate its message and add a
  list entry itself. It gains nothing more: the entry is read like any page, under the same limits,
  and the user sees it before converting.
- Captured pages are temporary files, deleted when the app closes. The browser writes its errors to
  `browser.log`.

## Systems

| System | Notes |
|---|---|
| Windows | WebView2. Sign-in pop-ups of a set size open as real pop-ups. Tried with a local test site and a public page. |
| macOS | WKWebView has one data store for all web views; the site folder only records the site. "Sign out" removes the site's records (PyObjC), and the app window is not private, so that start does not erase the store. Not tried. |
| Linux | Qt WebEngine with the site folder as its profile. Not tried. |

Some sign-in services (Google, for one) may refuse embedded browsers; this has not been tried.
