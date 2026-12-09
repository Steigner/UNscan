"""German interface texts."""

TEXTS: dict[str, str] = {
    "header.language": "App-Sprache",
    "header.settings": "Einstellungen",
    "main.title": "Dokument umwandeln",
    "main.subtitle": (
        "Wandeln Sie ein Bild oder eine PDF-Datei in eine bearbeitbare Datei um. Die Umwandlung "
        "läuft auf Ihrem Computer."
    ),
    "step.file": "Datei",
    "step.output": "Ausgabe",
    "drop.title": "Ziehen Sie ein Bild oder eine PDF-Datei hierher",
    "drop.subtitle": "oder fügen Sie mit {paste} einen Screenshot ein",
    "drop.choose": "Datei auswählen",
    "drop.formats": "PNG, JPG, GIF, WEBP oder PDF",
    "drop.release": "Datei einfach irgendwo im Fenster ablegen",
    "file.remove": "Datei entfernen",
    "file.hint": "Eine andere Datei? Ziehen Sie sie hierher oder klicken Sie auf ×.",
    "file.preview_alt": "Vorschau der ausgewählten Datei",
    "file.pasted_name": "Eingefügter Screenshot",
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
    "footer.need_file": "Wählen Sie zuerst eine Datei aus.",
    "footer.local": "Die Verarbeitung erfolgt nur auf diesem Computer.",
    "convert.retry": "Erneut versuchen",
    "busy.label": "Umwandlung läuft",
    "busy.title": "Dokument wird gelesen…",
    "busy.loading_models": "Modelle werden geladen (nur beim ersten Mal)…",
    "busy.stage": "Text und Tabellen werden erkannt…",
    "busy.page": "Seite {current} von {total}",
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
    "error.models_missing": "Die Modelle für diesen Modus sind noch nicht geladen.",
    "error.needs_fast": (
        "Diese Texterkennung arbeitet mit dem Modell Schnell zusammen. Laden Sie zuerst Schnell in "
        "den Einstellungen herunter."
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
    "catalog.title": "Modell hinzufügen",
    "catalog.intro": (
        "Optionale Modelle von Docling. Auf einem Laptop kann bei manchen eine Seite "
        "mehrere Minuten dauern."
    ),
    "catalog.loading": "Liste wird geladen…",
    "catalog.failed": (
        "Die Modellliste konnte nicht von der Projektwebsite geladen werden. Prüfen Sie Ihre "
        "Internetverbindung."
    ),
    "catalog.source_site": "Liste von der Projektwebsite",
    "catalog.fit_quick": "Auf dem Laptop schnell: Sekunden pro Seite",
    "catalog.fit_light": "Auf dem Laptop langsam: Minuten pro Seite",
    "catalog.fit_slow": "Ohne Grafikkarte sehr langsam",
    "catalog.fit_heavy": "Braucht eine leistungsstarke Grafikkarte",
    "catalog.reason_newer_app": "Braucht eine neuere App-Version",
    "catalog.reason_server": "Braucht ein eigenes Serverprogramm",
    "catalog.reason_own_code": "Führt eigenen Code aus, was nicht erlaubt ist",
    "catalog.reason_apple_only": "Nur für Macs mit Apple-Chip",
    "catalog.reason_needs_fast": "Braucht zuerst das Modell Schnell",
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
    "models.delete_fast_note": (
        "Auch diese Modelle nutzen es und funktionieren erst wieder, wenn Sie es erneut laden: "
        "{names}."
    ),
    "models.deleted": "Das Modell wurde gelöscht.",
    "models.busy": (
        "Das Modell kann gerade nicht geändert werden. Warten Sie auf Umwandlung oder Download."
    ),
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
