# Changelog

What changed in each version of UNscan. The release workflow copies the section of the tagged
version into the GitHub Release.

## 0.2.1 (2026-12-11)

### New

- **Built-in browser.** For pages behind a sign-in or drawn only by JavaScript, choose "Open in
  the UNscan browser" under the link field, sign in, capture the whole page and check the preview
  before adding it. Pictures, tables and formulas come along, and formulas become editable
  equations. Your sign-ins stay on your computer, and you can remove them in Settings.

### Fixed

- **Windows:** an update now removes the old program files first. Before, UNscan could keep
  showing the old version number and offer the same update again.
- List items that contain a link, bold text or a formula no longer get an empty bullet in Word
  and OpenDocument files.

## 0.2.0 (2026-12-11)

### New

- **Web pages and links.** Paste or type a link to a web page, a picture or a PDF. UNscan
  downloads it when you press Convert. From a web page it keeps the main content: headings,
  text, lists, tables and pictures, without menus and other site chrome. Share links from
  Dropbox, Google Drive, GitHub and Wikimedia Commons work too.
- **Several inputs, one document.** Add up to 50 files, screenshots and links, change their
  order and get one combined Word, Excel, OpenDocument, text or Markdown file. The command line
  takes several inputs as well: `--convert first.png second.pdf result.docx`.
- **Options of the Fast model** (Settings, Fast, Options): choose the text reader (the standard
  or larger RapidOCR, EasyOCR, or Apple Vision on a Mac), fast or accurate tables, and the
  recognition of formulas and code.
- **Real equations.** Recognised formulas become editable equations in Word and LibreOffice
  documents, and the preview shows them as formulas.

### Changed

- When a website refuses automatic downloads or shows a consent page first, UNscan says so and
  suggests saving the page as a PDF in your browser.
- A link is downloaded only when you start a conversion. Pictures and redirects from a public
  page never reach addresses in your own network.
- Settings show the commands of each model (rename, Options, Delete, Download) in one row.
- The name is written UNscan everywhere.

### Fixed

- The Thorough model keeps the text of formulas.
- The licences of the libraries that EasyOCR needs are shipped with the app.

## 0.1.0 (2026-12-08)

The first release: scans, screenshots and PDFs to Word, Excel, OpenDocument, text and Markdown,
with the Fast and Thorough models and the interface in 10 languages.
