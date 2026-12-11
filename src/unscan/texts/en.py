"""English interface texts (also the fallback for unknown languages)."""

TEXTS: dict[str, str] = {
    "header.language": "App language",
    "header.settings": "Settings",
    "main.title": "Convert a document",
    "main.subtitle": (
        "Turn images, PDFs and web pages into an editable file. Conversion runs on your computer."
    ),
    "step.file": "Files and links",
    "step.output": "Output",
    "drop.title": "Drop images or PDFs here",
    "drop.subtitle": "or paste a screenshot or a link with {paste}",
    "drop.choose": "Choose files",
    "drop.formats": "PNG, JPG, GIF, WEBP or PDF · or a link to a web page",
    "drop.release": "Drop the files anywhere in the window",
    "file.preview_alt": "Preview of the selected file",
    "file.pasted_name": "Pasted screenshot",
    "link.placeholder": "https://…",
    "link.label": "Link to a web page, image or PDF",
    "link.add": "Add",
    "link.help": "Paste one or more links: a web page, an image or a PDF.",
    "browser.open": "Open in the UNscan browser",
    "browser.need_link": "Paste the address of the page into the link field first.",
    "browser.already_open": "The browser window is already open.",
    "browser.failed": "The browser window could not be opened.",
    "browser.added": "Pages added from the browser: {count}",
    "browser.captured": "Page from the browser",
    "browser.signins": "Website sign-ins",
    "browser.signins_note": (
        "Websites opened in the UNscan browser keep you signed in on this computer."
    ),
    "browser.signins_empty": "No website has been opened in the UNscan browser yet.",
    "browser.signout": "Sign out",
    "browser.forget_failed": "Could not sign out. Close the browser window and try again.",
    "web.title": "UNscan browser",
    "web.back": "Back",
    "web.reload": "Reload",
    "web.address": "Page address",
    "web.capture": "Capture page",
    "web.reading": "Reading the page…",
    "web.preview": "This is what UNscan will read",
    "web.preview_note": (
        "The whole page, without hidden parts and floating menus. Open folded sections first."
    ),
    "web.add": "Add to UNscan",
    "web.cancel": "Back to the page",
    "web.added": "Added to UNscan: {count}",
    "web.empty": "There is nothing to read on this page.",
    "web.failed": "The page could not be read.",
    "web.hide": "Hide this bar",
    "web.leave": "Back to UNscan",
    "sources.list": "Inputs",
    "sources.add_files": "Add files",
    "sources.remove": "Remove {name}",
    "sources.up": "Move {name} up",
    "sources.down": "Move {name} down",
    "sources.combined": "Inputs: {count} → combined into one file, in this order",
    "sources.skipped": "Skipped items: {count} (unsupported, duplicate or not a link).",
    "sources.too_many": "At most {max} inputs can be combined.",
    "model.label": "Recognition model",
    "model.hare.name": "Fast",
    "model.hare.desc": "Screenshots, web clippings and digital PDFs. Usually 3–15 s per page.",
    "model.turtle.name": "Thorough (experimental)",
    "model.turtle.desc": "A slower model for difficult scans. Minutes per page, {size} download.",
    "model.tag_installed": "Installed",
    "model.tag_download": "Not downloaded",
    "model.help_installed": "Installed · {size} · works offline",
    "model.help_missing": "Not installed. {size} is downloaded before first use.",
    "format.label": "Output format",
    "format.docx": "Word",
    "format.xlsx": "Excel",
    "format.odt": "ODT",
    "format.ods": "ODS",
    "format.txt": "Text",
    "format.md": "Markdown",
    "format.preview": "Preview",
    "format.help.docx": (
        "Headings, paragraphs, lists and tables become real Word elements, not text boxes."
    ),
    "format.help.xlsx": "Each table found is saved on its own sheet. Good for numbers and tables.",
    "format.help.odt": (
        "OpenDocument text for LibreOffice, Google Docs and Word. Real headings, lists and tables."
    ),
    "format.help.ods": (
        "OpenDocument spreadsheet for LibreOffice, Google Sheets and Excel. Each "
        "table gets its own sheet."
    ),
    "format.help.txt": "Plain text without formatting.",
    "format.help.md": "Text that keeps its structure: headings, lists and tables.",
    "format.help.preview": "Nothing is saved. You see the result here and can save it afterwards.",
    "format.convert.docx": "Convert to Word",
    "format.convert.xlsx": "Convert to Excel",
    "format.convert.odt": "Convert to ODT",
    "format.convert.ods": "Convert to ODS",
    "format.convert.txt": "Convert to text",
    "format.convert.md": "Convert to Markdown",
    "format.convert.preview": "Show preview",
    "out.label": "Save to",
    "out.change": "Change…",
    "out.name": "File name",
    "out.renamed": "That name is taken. It will be saved as {name}.",
    "footer.need_file": "Add a file or a link first.",
    "footer.local": "Processing happens only on this computer.",
    "convert.retry": "Try again",
    "busy.label": "Converting",
    "busy.title": "Reading your document…",
    "busy.loading_models": "Loading models (only the first time)…",
    "busy.stage": "Recognising text and tables…",
    "busy.page": "Page {current} of {total}",
    "busy.source": "Input {current} of {total}",
    "busy.inputs": "Inputs: {count}",
    "busy.downloading": "Downloading the link…",
    "busy.cancel": "Cancel",
    "busy.aria": "Document conversion",
    "busy.refused": "Please wait until the current document is done.",
    "done.title": "Done in {seconds} s",
    "done.saved": "Saved as {path}",
    "done.not_saved": "The document was read but is not saved yet.",
    "done.show_in_folder": "Show in folder",
    "done.preview": "Document preview",
    "done.copy": "Copy text",
    "done.copied": "The text was copied to the clipboard.",
    "done.new": "New document",
    "done.save_more": "Also save as…",
    "done.more_formats": "More formats",
    "done.open": "Open file",
    "done.save_word": "Save as Word",
    "done.saved_as": "Saved as {name}",
    "done.empty": "No text was found in the document.",
    "result.no_tables": "No tables found. Save as Word instead.",
    "error.convert_title": "Conversion failed",
    "error.unsupported": "This file type is not supported. Use PNG, JPG, GIF, WEBP or PDF.",
    "error.unreadable": "Could not read this file. Try opening it or choose another image or PDF.",
    "error.clipboard_empty": "The clipboard has no image. Copy a screenshot first.",
    "error.link_invalid": "That is not a web address. A link must start with http:// or https://.",
    "error.link_failed": (
        "The link could not be downloaded. Check the address and your internet connection."
    ),
    "error.link_too_big": "The linked file is too large to download.",
    "error.link_unsupported": "This link leads to neither a web page, an image nor a PDF.",
    "error.link_refused": (
        "The website did not let UNscan download the page. It blocks automated downloads or "
        "asks for consent first. Open the link in your browser, save the page as a PDF and "
        "convert that PDF."
    ),
    "error.link_empty": (
        "This page has no text UNscan can read. It may need you to sign in, or it shows "
        "its text only with JavaScript. Open it in the UNscan browser."
    ),
    "error.in_source": "Input {number}: {name}",
    "error.models_missing": "The models for this mode are not downloaded yet.",
    "error.option_missing": (
        "An option chosen for the Fast model is missing. Choose another one in Settings, or "
        "download it again."
    ),
    "error.generic": "The conversion failed. You can copy the details and report the problem.",
    "error.save_failed": "The file could not be saved. Is it open in another program?",
    "error.cell_too_long": (
        "A table cell is longer than Excel allows (32,767 characters). Save as Word instead."
    ),
    "error.open_failed": (
        "The file could not be opened. Open it from the folder where you saved it."
    ),
    "error.copy_details": "Copy details",
    "error.copied": "The details were copied to the clipboard.",
    "settings.title": "Settings",
    "settings.save_failed": "Could not save the setting. Try again.",
    "settings.close": "Close settings",
    "settings.models": "Models",
    "settings.installed": "Installed · {size}",
    "settings.missing": "Not installed · {size}",
    "settings.delete": "Delete",
    "settings.download": "Download",
    "settings.path": "Models are stored in {path}",
    "settings.appearance": "Appearance",
    "settings.theme_system": "System",
    "settings.theme_light": "Light",
    "settings.theme_dark": "Dark",
    "settings.updates": "Updates",
    "settings.auto_update": "Check for new versions automatically",
    "settings.auto_update_note": (
        "The app connects to GitHub Releases. Nothing about your documents is sent."
    ),
    "settings.online_catalog": "Load the latest model list from the website",
    "settings.online_catalog_note": (
        "Shows “Add a model…” under Models, with the list from the project website. When off, the "
        "app offers only its two default models."
    ),
    "settings.add_model": "Add a model…",
    "settings.edit_model": "Edit",
    "settings.fast_options": "Options",
    "catalog.title": "Add a model",
    "catalog.intro": "Optional models from Docling. They can take minutes per page on a laptop.",
    "catalog.loading": "Loading the list…",
    "catalog.failed": (
        "The model list could not be loaded from the project website. Check your internet "
        "connection."
    ),
    "catalog.source_site": "List from the project website",
    "catalog.fit_light": "Slow on a laptop: minutes per page",
    "catalog.fit_slow": "Very slow without a graphics card",
    "catalog.fit_heavy": "Needs a powerful graphics card",
    "catalog.reason_newer_app": "Needs a newer app version",
    "catalog.reason_server": "Needs its own server program",
    "catalog.reason_own_code": "Runs its own code, which is not allowed",
    "catalog.reason_apple_only": "Only for Apple Silicon Macs",
    "catalog.installed": "Installed",
    "catalog.license": "Licence: {license}",
    "edit.title": "Name and picture",
    "edit.name": "Name",
    "edit.icon": "Picture",
    "edit.save": "Save",
    "edit.reset": "Reset to default",
    "settings.support": "Support the project",
    "settings.support_note": "If you enjoy the app, a coffee can help support its development.",
    "settings.support_button": "Support me",
    "settings.version": "Version {version} · MIT licence",
    "settings.licenses": "Model and library licences",
    "support.title": "Support me on Ko-fi",
    "support.frame": "Ko-fi support page",
    "support.privacy": (
        "ko-fi.com is contacted only while this window is open. Your documents are never sent."
    ),
    "support.browser": "Open in browser",
    "models.label": "Model “{name}”",
    "models.confirm_title": "Download a recognition model",
    "models.body": (
        "UNscan needs to download about {size} once. The model is stored in {path}. You can "
        "then convert files offline on this computer."
    ),
    "models.download": "Download",
    "models.not_now": "Not now",
    "models.downloading": "Downloading the model…",
    "models.progress": "Downloading… {percent} %",
    "models.progress_unknown": "Downloading…",
    "models.of_size": "of {size}",
    "models.cancel": "Cancel",
    "models.retry": "Try again",
    "models.failed": "The download failed. Check your internet connection and try again.",
    "models.done": "The model is ready.",
    "models.delete_title": "Delete the “{name}” model?",
    "models.delete_body": (
        "The model is removed from this computer. You can download it again later."
    ),
    "models.deleted": "The model was deleted.",
    "models.busy": "The model cannot be changed right now. Wait for the conversion or download.",
    "fast.intro": (
        "Fast reads a page in several steps. You can change some of them here. Extra parts are "
        "downloaded once and then work offline."
    ),
    "fast.reader": "Text reader",
    "fast.tables": "Tables",
    "fast.formulas": "Formulas and code",
    "fast.reader_small": "Standard",
    "fast.reader_small_note": "RapidOCR, part of Fast.",
    "fast.reader_medium": "Larger RapidOCR",
    "fast.reader_medium_note": (
        "The larger version of the standard reader. In our tests it read about as well, only a "
        "little slower, with no clear gain."
    ),
    "fast.reader_easyocr": "EasyOCR",
    "fast.reader_easyocr_note": (
        "An older text reader that handles one script at a time. In our tests it was about twice "
        "as slow, dropped dashes in text and left some table cells empty. Offered for comparison."
    ),
    "fast.reader_vision": "macOS text recognition",
    "fast.reader_vision_note": "Apple's text recognition, built into macOS. Nothing to download.",
    "fast.tables_accurate": "Accurate",
    "fast.tables_accurate_note": "Reads the structure of each table carefully.",
    "fast.tables_fast": "Faster",
    "fast.tables_fast_note": (
        "About twice as fast. In our tests it read one table just as well, but put cells in the "
        "wrong place in two other tables."
    ),
    "fast.formulas_off": "Off",
    "fast.formulas_off_note": "Formulas stay text, as the text reader saw them.",
    "fast.formulas_on": "Read formulas and code",
    "fast.formulas_on_note": (
        "Another model reads formulas, which Word and ODT documents then show as real equations, "
        "and keeps the layout of code. In our test it added about 15 s per page."
    ),
    "fast.downloaded": "Downloaded · {size}",
    "fast.to_download": "Download · {size}",
    "fast.delete": "Delete {name}",
    "fast.summary": "Options: {options}.",
    "fast.summary_tables": "faster tables",
    "fast.summary_formulas": "formulas and code",
    "fast.delete_also": "Its downloaded options are deleted too.",
    "update.available": "A new version {version} is available.",
    "update.open": "Open the download page",
    "update.latest": "You are using the latest version.",
    "update.failed": "Could not check for a new version. Check your internet connection.",
    "licenses.title": "Model and library licences",
    "licenses.full_text": "Full licence text",
    "dialog.close": "Close",
}
