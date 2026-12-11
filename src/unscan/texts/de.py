"""German interface texts."""

TEXTS: dict[str, str] = {
    "header.language": "App-Sprache",
    "header.settings": "Einstellungen",
    "main.title": "Dokument umwandeln",
    "main.subtitle": (
        "Wandeln Sie Bilder, PDF-Dateien und Webseiten in eine bearbeitbare Datei um. Die "
        "Umwandlung läuft auf Ihrem Computer."
    ),
    "step.file": "Dateien und Links",
    "step.output": "Ausgabe",
    "drop.title": "Ziehen Sie Bilder oder PDF-Dateien hierher",
    "drop.subtitle": "oder fügen Sie mit {paste} einen Screenshot oder Link ein",
    "drop.choose": "Dateien auswählen",
    "drop.formats": "PNG, JPG, GIF, WEBP oder PDF · oder ein Link zu einer Webseite",
    "drop.release": "Dateien einfach irgendwo im Fenster ablegen",
    "file.preview_alt": "Vorschau der ausgewählten Datei",
    "file.pasted_name": "Eingefügter Screenshot",
    "link.placeholder": "https://…",
    "link.label": "Link zu einer Webseite, einem Bild oder einer PDF-Datei",
    "link.add": "Hinzufügen",
    "link.help": "Fügen Sie einen oder mehrere Links ein: Webseite, Bild oder PDF-Datei.",
    "browser.open": "Im UNscan-Browser öffnen",
    "browser.need_link": "Fügen Sie zuerst die Adresse der Seite in das Linkfeld ein.",
    "browser.already_open": "Das Browserfenster ist bereits geöffnet.",
    "browser.failed": "Das Browserfenster konnte nicht geöffnet werden.",
    "browser.added": "Aus dem Browser hinzugefügte Seiten: {count}",
    "browser.captured": "Seite aus dem Browser",
    "browser.signins": "Anmeldungen bei Websites",
    "browser.signins_note": (
        "Bei Websites, die im UNscan-Browser geöffnet wurden, bleiben Sie auf diesem "
        "Computer angemeldet."
    ),
    "browser.signins_empty": "Im UNscan-Browser wurde noch keine Website geöffnet.",
    "browser.signout": "Abmelden",
    "browser.forget_failed": (
        "Abmelden nicht möglich. Schließen Sie das Browserfenster und versuchen Sie es erneut."
    ),
    "web.title": "UNscan-Browser",
    "web.back": "Zurück",
    "web.reload": "Neu laden",
    "web.address": "Adresse der Seite",
    "web.capture": "Seite erfassen",
    "web.reading": "Seite wird gelesen…",
    "web.preview": "Das wird UNscan lesen",
    "web.preview_note": (
        "Die ganze Seite ohne ausgeblendete Teile und schwebende Menüs. Klappen Sie "
        "Abschnitte vorher auf."
    ),
    "web.add": "Zu UNscan hinzufügen",
    "web.cancel": "Zurück zur Seite",
    "web.added": "Zu UNscan hinzugefügt: {count}",
    "web.empty": "Auf dieser Seite gibt es nichts zu lesen.",
    "web.failed": "Die Seite konnte nicht gelesen werden.",
    "web.hide": "Leiste ausblenden",
    "web.leave": "Zurück zu UNscan",
    "sources.list": "Eingaben",
    "sources.add_files": "Dateien hinzufügen",
    "sources.remove": "{name} entfernen",
    "sources.up": "{name} nach oben",
    "sources.down": "{name} nach unten",
    "sources.combined": "Eingaben: {count} → in dieser Reihenfolge zu einer Datei zusammengefasst",
    "sources.skipped": (
        "Übersprungene Einträge: {count} (nicht unterstützt, doppelt oder kein Link)."
    ),
    "sources.too_many": "Es können höchstens {max} Eingaben zusammengefasst werden.",
    "model.label": "Erkennungsmodell",
    "model.hare.name": "Schnell",
    "model.hare.desc": "Screenshots, Web-Ausschnitte und digitale PDFs. Meist 3–15 s pro Seite.",
    "model.turtle.name": "Gründlich (experimentell)",
    "model.turtle.desc": (
        "Langsameres Modell für schwierige Scans. Minuten pro Seite, {size} Download."
    ),
    "model.tag_installed": "Installiert",
    "model.tag_download": "Nicht geladen",
    "model.help_installed": "Installiert · {size} · funktioniert offline",
    "model.help_missing": "Nicht installiert. Vor der ersten Nutzung werden {size} geladen.",
    "format.label": "Ausgabeformat",
    "format.docx": "Word",
    "format.xlsx": "Excel",
    "format.odt": "ODT",
    "format.ods": "ODS",
    "format.txt": "Text",
    "format.md": "Markdown",
    "format.preview": "Vorschau",
    "format.help.docx": (
        "Überschriften, Absätze, Listen und Tabellen werden echte Word-Elemente, keine Textfelder."
    ),
    "format.help.xlsx": (
        "Jede gefundene Tabelle wird auf einem eigenen Blatt gespeichert. Gut für Zahlen."
    ),
    "format.help.odt": (
        "OpenDocument-Text für LibreOffice, Google Docs und Word. Echte "
        "Überschriften, Listen und Tabellen."
    ),
    "format.help.ods": (
        "OpenDocument-Tabelle für LibreOffice, Google Tabellen und Excel. Jede "
        "Tabelle bekommt ein eigenes Blatt."
    ),
    "format.help.txt": "Reiner Text ohne Formatierung.",
    "format.help.md": "Text mit erhaltener Gliederung: Überschriften, Listen und Tabellen.",
    "format.help.preview": (
        "Es wird nichts gespeichert. Sie sehen das Ergebnis hier und können es danach speichern."
    ),
    "format.convert.docx": "In Word umwandeln",
    "format.convert.xlsx": "In Excel umwandeln",
    "format.convert.odt": "In ODT umwandeln",
    "format.convert.ods": "In ODS umwandeln",
    "format.convert.txt": "In Text umwandeln",
    "format.convert.md": "In Markdown umwandeln",
    "format.convert.preview": "Vorschau anzeigen",
    "out.label": "Speichern in",
    "out.change": "Ändern…",
    "out.name": "Dateiname",
    "out.renamed": "Dieser Name ist schon vergeben. Gespeichert wird als {name}.",
    "footer.need_file": "Fügen Sie zuerst eine Datei oder einen Link hinzu.",
    "footer.local": "Die Verarbeitung erfolgt nur auf diesem Computer.",
    "convert.retry": "Erneut versuchen",
    "busy.label": "Umwandlung läuft",
    "busy.title": "Dokument wird gelesen…",
    "busy.loading_models": "Modelle werden geladen (nur beim ersten Mal)…",
    "busy.stage": "Text und Tabellen werden erkannt…",
    "busy.page": "Seite {current} von {total}",
    "busy.source": "Eingabe {current} von {total}",
    "busy.inputs": "Eingaben: {count}",
    "busy.downloading": "Link wird heruntergeladen…",
    "busy.cancel": "Abbrechen",
    "busy.aria": "Dokumentumwandlung",
    "busy.refused": "Bitte warten Sie, bis das aktuelle Dokument verarbeitet ist.",
    "done.title": "Fertig in {seconds} s",
    "done.saved": "Gespeichert als {path}",
    "done.not_saved": "Das Dokument wurde gelesen, ist aber noch nicht gespeichert.",
    "done.show_in_folder": "Im Ordner anzeigen",
    "done.preview": "Dokumentvorschau",
    "done.copy": "Text kopieren",
    "done.copied": "Der Text wurde in die Zwischenablage kopiert.",
    "done.new": "Neues Dokument",
    "done.save_more": "Auch speichern als…",
    "done.more_formats": "Weitere Formate",
    "done.open": "Datei öffnen",
    "done.save_word": "Als Word speichern",
    "done.saved_as": "Gespeichert als {name}",
    "done.empty": "Im Dokument wurde kein Text gefunden.",
    "result.no_tables": "Keine Tabellen gefunden. Speichern Sie stattdessen als Word.",
    "error.convert_title": "Umwandlung fehlgeschlagen",
    "error.unsupported": (
        "Dieser Dateityp wird nicht unterstützt. Nutzen Sie PNG, JPG, GIF, WEBP oder PDF."
    ),
    "error.unreadable": (
        "Die Datei konnte nicht gelesen werden. Öffnen Sie sie oder wählen Sie ein anderes Bild "
        "oder eine andere PDF-Datei."
    ),
    "error.clipboard_empty": (
        "In der Zwischenablage ist kein Bild. Kopieren Sie zuerst einen Screenshot."
    ),
    "error.link_invalid": (
        "Das ist keine Webadresse. Ein Link muss mit http:// oder https:// beginnen."
    ),
    "error.link_failed": (
        "Der Link konnte nicht heruntergeladen werden. Prüfen Sie die Adresse und Ihre "
        "Internetverbindung."
    ),
    "error.link_too_big": "Die verlinkte Datei ist zu groß zum Herunterladen.",
    "error.link_unsupported": (
        "Dieser Link führt weder zu einer Webseite noch zu einem Bild oder einer PDF-Datei."
    ),
    "error.link_refused": (
        "Die Website hat den Download durch UNscan abgelehnt. Sie blockiert automatische "
        "Downloads oder verlangt zuerst Ihre Zustimmung. Öffnen Sie den Link im Browser, "
        "speichern Sie die Seite als PDF und wandeln Sie diese Datei um."
    ),
    "error.link_empty": (
        "Diese Seite enthält keinen Text, den UNscan lesen kann. Vielleicht ist eine "
        "Anmeldung nötig, oder der Text erscheint nur mit JavaScript. Öffnen Sie die "
        "Seite im UNscan-Browser."
    ),
    "error.in_source": "Eingabe {number}: {name}",
    "error.models_missing": "Die Modelle für diesen Modus sind noch nicht geladen.",
    "error.option_missing": (
        "Eine für das Modell Schnell gewählte Option fehlt. Wählen Sie in den Einstellungen eine "
        "andere oder laden Sie sie erneut herunter."
    ),
    "error.generic": (
        "Die Umwandlung ist fehlgeschlagen. Sie können die Details kopieren und das Problem melden."
    ),
    "error.save_failed": (
        "Die Datei konnte nicht gespeichert werden. Ist sie in einem anderen Programm geöffnet?"
    ),
    "error.cell_too_long": (
        "Eine Tabellenzelle ist länger, als Excel erlaubt (32.767 Zeichen). "
        "Speichern Sie stattdessen als Word."
    ),
    "error.open_failed": (
        "Die Datei konnte nicht geöffnet werden. Öffnen Sie sie aus "
        "dem Ordner, in dem Sie sie gespeichert haben."
    ),
    "error.copy_details": "Details kopieren",
    "error.copied": "Die Details wurden in die Zwischenablage kopiert.",
    "settings.title": "Einstellungen",
    "settings.save_failed": (
        "Die Einstellung konnte nicht gespeichert werden. Versuchen Sie es erneut."
    ),
    "settings.close": "Einstellungen schließen",
    "settings.models": "Modelle",
    "settings.installed": "Installiert · {size}",
    "settings.missing": "Nicht installiert · {size}",
    "settings.delete": "Löschen",
    "settings.download": "Herunterladen",
    "settings.path": "Die Modelle liegen in {path}",
    "settings.appearance": "Darstellung",
    "settings.theme_system": "System",
    "settings.theme_light": "Hell",
    "settings.theme_dark": "Dunkel",
    "settings.updates": "Aktualisierungen",
    "settings.auto_update": "Automatisch nach neuen Versionen suchen",
    "settings.auto_update_note": (
        "Die App verbindet sich mit GitHub Releases. Über Ihre Dokumente wird nichts gesendet."
    ),
    "settings.online_catalog": "Aktuelle Modellliste von der Website laden",
    "settings.online_catalog_note": (
        "Zeigt unter „Modelle“ die Schaltfläche „Modell hinzufügen…“ mit der Liste von der "
        "Projektwebsite. Ist die Option aus, bietet die App nur ihre zwei Standardmodelle an."
    ),
    "settings.add_model": "Modell hinzufügen…",
    "settings.edit_model": "Bearbeiten",
    "settings.fast_options": "Optionen",
    "catalog.title": "Modell hinzufügen",
    "catalog.intro": (
        "Optionale Modelle von Docling. Auf einem Laptop kann eine Seite mehrere Minuten dauern."
    ),
    "catalog.loading": "Liste wird geladen…",
    "catalog.failed": (
        "Die Modellliste konnte nicht von der Projektwebsite geladen werden. Prüfen Sie Ihre "
        "Internetverbindung."
    ),
    "catalog.source_site": "Liste von der Projektwebsite",
    "catalog.fit_light": "Auf dem Laptop langsam: Minuten pro Seite",
    "catalog.fit_slow": "Ohne Grafikkarte sehr langsam",
    "catalog.fit_heavy": "Braucht eine leistungsstarke Grafikkarte",
    "catalog.reason_newer_app": "Braucht eine neuere App-Version",
    "catalog.reason_server": "Braucht ein eigenes Serverprogramm",
    "catalog.reason_own_code": "Führt eigenen Code aus, was nicht erlaubt ist",
    "catalog.reason_apple_only": "Nur für Macs mit Apple-Chip",
    "catalog.installed": "Installiert",
    "catalog.license": "Lizenz: {license}",
    "edit.title": "Name und Bild",
    "edit.name": "Name",
    "edit.icon": "Bild",
    "edit.save": "Speichern",
    "edit.reset": "Auf Standard zurücksetzen",
    "settings.support": "Projekt unterstützen",
    "settings.support_note": (
        "Wenn Ihnen die App gefällt, können Sie ihre Entwicklung mit einem Kaffee unterstützen."
    ),
    "settings.support_button": "Mich unterstützen",
    "settings.version": "Version {version} · MIT-Lizenz",
    "settings.licenses": "Lizenzen der Modelle und Bibliotheken",
    "support.title": "Mich auf Ko-fi unterstützen",
    "support.frame": "Ko-fi-Unterstützungsseite",
    "support.privacy": (
        "ko-fi.com wird nur kontaktiert, solange dieses Fenster geöffnet ist. "
        "Ihre Dokumente werden nie gesendet."
    ),
    "support.browser": "Im Browser öffnen",
    "models.label": "Modell „{name}“",
    "models.confirm_title": "Erkennungsmodell herunterladen",
    "models.body": (
        "UNscan muss einmalig etwa {size} herunterladen. Das Modell wird in {path} gespeichert. "
        "Danach können Sie Dateien offline auf diesem Computer umwandeln."
    ),
    "models.download": "Herunterladen",
    "models.not_now": "Nicht jetzt",
    "models.downloading": "Modell wird geladen…",
    "models.progress": "Download… {percent} %",
    "models.progress_unknown": "Download…",
    "models.of_size": "von {size}",
    "models.cancel": "Abbrechen",
    "models.retry": "Erneut versuchen",
    "models.failed": (
        "Der Download ist fehlgeschlagen. Prüfen Sie Ihre "
        "Internetverbindung und versuchen Sie es erneut."
    ),
    "models.done": "Das Modell ist bereit.",
    "models.delete_title": "Modell „{name}“ löschen?",
    "models.delete_body": (
        "Das Modell wird von diesem Computer entfernt. Sie können es später erneut laden."
    ),
    "models.deleted": "Das Modell wurde gelöscht.",
    "models.busy": (
        "Das Modell kann gerade nicht geändert werden. Warten Sie auf Umwandlung oder Download."
    ),
    "fast.intro": (
        "Das Modell Schnell liest eine Seite in mehreren Schritten. Einige davon können Sie hier "
        "ändern. Zusätzliche Teile werden einmal heruntergeladen und funktionieren dann offline."
    ),
    "fast.reader": "Texterkennung",
    "fast.tables": "Tabellen",
    "fast.formulas": "Formeln und Code",
    "fast.reader_small": "Standard",
    "fast.reader_small_note": "RapidOCR, Teil des Modells Schnell.",
    "fast.reader_medium": "Größeres RapidOCR",
    "fast.reader_medium_note": (
        "Die größere Version der Standard-Texterkennung. In unseren Tests las sie ungefähr gleich "
        "gut, nur etwas langsamer, ohne klaren Vorteil."
    ),
    "fast.reader_easyocr": "EasyOCR",
    "fast.reader_easyocr_note": (
        "Ein älterer Texterkenner, der jeweils nur eine Schrift verarbeitet. In unseren Tests war "
        "er etwa doppelt so langsam, ließ im Text Gedankenstriche aus und ließ einige "
        "Tabellenzellen leer. Er ist zum Vergleichen gedacht."
    ),
    "fast.reader_vision": "Texterkennung von macOS",
    "fast.reader_vision_note": (
        "Die in macOS eingebaute Texterkennung von Apple. Nichts wird heruntergeladen."
    ),
    "fast.tables_accurate": "Genau",
    "fast.tables_accurate_note": "Liest den Aufbau jeder Tabelle sorgfältig.",
    "fast.tables_fast": "Schneller",
    "fast.tables_fast_note": (
        "Etwa doppelt so schnell. In unseren Tests las es eine Tabelle genauso gut, setzte aber in "
        "zwei anderen Tabellen Zellen an falsche Stellen."
    ),
    "fast.formulas_off": "Aus",
    "fast.formulas_off_note": "Formeln bleiben Text, so wie die Texterkennung sie gesehen hat.",
    "fast.formulas_on": "Formeln und Code lesen",
    "fast.formulas_on_note": (
        "Ein weiteres Modell liest Formeln, die Word- und ODT-Dokumente dann als echte Gleichungen"
        " zeigen, und behält das Layout von Code bei. In unserem Test kamen etwa 15 s pro Seite "
        "hinzu."
    ),
    "fast.downloaded": "Heruntergeladen · {size}",
    "fast.to_download": "Herunterladen · {size}",
    "fast.delete": "{name} löschen",
    "fast.summary": "Optionen: {options}.",
    "fast.summary_tables": "schnellere Tabellen",
    "fast.summary_formulas": "Formeln und Code",
    "fast.delete_also": "Seine heruntergeladenen Optionen werden ebenfalls gelöscht.",
    "update.available": "Eine neue Version {version} ist verfügbar.",
    "update.open": "Download-Seite öffnen",
    "update.latest": "Sie verwenden die neueste Version.",
    "update.failed": (
        "Neue Versionen konnten nicht geprüft werden. Prüfen Sie Ihre Internetverbindung."
    ),
    "licenses.title": "Lizenzen der Modelle und Bibliotheken",
    "licenses.full_text": "Vollständiger Lizenztext",
    "dialog.close": "Schließen",
}
