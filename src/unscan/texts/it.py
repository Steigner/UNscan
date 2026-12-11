"""Italian interface texts."""

TEXTS: dict[str, str] = {
    "header.language": "Lingua dell’app",
    "header.settings": "Impostazioni",
    "main.title": "Converti un documento",
    "main.subtitle": (
        "Converta immagini, PDF e pagine web in un file modificabile. La conversione avviene sul "
        "suo computer."
    ),
    "step.file": "File e link",
    "step.output": "Output",
    "drop.title": "Trascini qui immagini o PDF",
    "drop.subtitle": "oppure incolli uno screenshot o un link con {paste}",
    "drop.choose": "Scegli file",
    "drop.formats": "PNG, JPG, GIF, WEBP o PDF · oppure un link a una pagina web",
    "drop.release": "Rilasci i file in un punto qualsiasi della finestra",
    "file.preview_alt": "Anteprima del file selezionato",
    "file.pasted_name": "Screenshot incollato",
    "link.placeholder": "https://…",
    "link.label": "Link a una pagina web, a un’immagine o a un PDF",
    "link.add": "Aggiungi",
    "link.help": "Incolli uno o più link: una pagina web, un’immagine o un PDF.",
    "browser.open": "Apri nel browser di UNscan",
    "browser.need_link": "Prima incolla l’indirizzo della pagina nel campo del link.",
    "browser.already_open": "La finestra del browser è già aperta.",
    "browser.failed": "Impossibile aprire la finestra del browser.",
    "browser.added": "Pagine aggiunte dal browser: {count}",
    "browser.captured": "Pagina dal browser",
    "browser.signins": "Accessi ai siti web",
    "browser.signins_note": (
        "Nei siti aperti nel browser di UNscan l’accesso resta attivo su questo computer."
    ),
    "browser.signins_empty": "Nel browser di UNscan non è ancora stato aperto nessun sito.",
    "browser.signout": "Esci",
    "browser.forget_failed": "Impossibile uscire. Chiudi la finestra del browser e riprova.",
    "web.title": "Browser di UNscan",
    "web.back": "Indietro",
    "web.reload": "Ricarica",
    "web.address": "Indirizzo della pagina",
    "web.capture": "Acquisisci pagina",
    "web.reading": "Lettura della pagina…",
    "web.preview": "Questo è ciò che UNscan leggerà",
    "web.preview_note": (
        "La pagina intera, senza parti nascoste né menu mobili. Apri prima le sezioni chiuse."
    ),
    "web.add": "Aggiungi a UNscan",
    "web.cancel": "Torna alla pagina",
    "web.added": "Aggiunto a UNscan: {count}",
    "web.empty": "In questa pagina non c’è nulla da leggere.",
    "web.failed": "Impossibile leggere la pagina.",
    "web.hide": "Nascondi questa barra",
    "web.leave": "Torna a UNscan",
    "sources.list": "Elementi",
    "sources.add_files": "Aggiungi file",
    "sources.remove": "Rimuovi {name}",
    "sources.up": "Sposta {name} in alto",
    "sources.down": "Sposta {name} in basso",
    "sources.combined": "Elementi: {count} → uniti in un unico file, in questo ordine",
    "sources.skipped": "Elementi saltati: {count} (non supportati, duplicati o non un link).",
    "sources.too_many": "Si possono unire al massimo {max} elementi.",
    "model.label": "Modello di riconoscimento",
    "model.hare.name": "Rapido",
    "model.hare.desc": ("Screenshot, ritagli dal web e PDF digitali. Di solito 3–15 s per pagina."),
    "model.turtle.name": "Accurato (sperimentale)",
    "model.turtle.desc": (
        "Modello più lento per scansioni difficili. Minuti per pagina, download di {size}."
    ),
    "model.tag_installed": "Installato",
    "model.tag_download": "Da scaricare",
    "model.help_installed": "Installato · {size} · funziona offline",
    "model.help_missing": "Non installato. Prima del primo utilizzo si scaricano {size}.",
    "format.label": "Formato di output",
    "format.docx": "Word",
    "format.xlsx": "Excel",
    "format.odt": "ODT",
    "format.ods": "ODS",
    "format.txt": "Testo",
    "format.md": "Markdown",
    "format.preview": "Anteprima",
    "format.help.docx": (
        "Titoli, paragrafi, elenchi e tabelle diventano veri "
        "elementi di Word, non caselle di testo."
    ),
    "format.help.xlsx": (
        "Ogni tabella trovata viene salvata in un foglio a sé. Ideale per numeri e tabelle."
    ),
    "format.help.odt": (
        "Testo OpenDocument per LibreOffice, Google Documenti e Word. Veri "
        "titoli, elenchi e tabelle."
    ),
    "format.help.ods": (
        "Foglio OpenDocument per LibreOffice, Fogli Google ed Excel. Ogni tabella ha il suo foglio."
    ),
    "format.help.txt": "Testo semplice senza formattazione.",
    "format.help.md": "Testo che mantiene la struttura: titoli, elenchi e tabelle.",
    "format.help.preview": "Non viene salvato nulla. Vedi il risultato qui e puoi salvarlo dopo.",
    "format.convert.docx": "Converti in Word",
    "format.convert.xlsx": "Converti in Excel",
    "format.convert.odt": "Converti in ODT",
    "format.convert.ods": "Converti in ODS",
    "format.convert.txt": "Converti in testo",
    "format.convert.md": "Converti in Markdown",
    "format.convert.preview": "Mostra anteprima",
    "out.label": "Salva in",
    "out.change": "Cambia…",
    "out.name": "Nome del file",
    "out.renamed": "Questo nome esiste già. Verrà salvato come {name}.",
    "footer.need_file": "Aggiunga prima un file o un link.",
    "footer.local": "L’elaborazione avviene solo su questo computer.",
    "convert.retry": "Riprova",
    "busy.label": "Conversione in corso",
    "busy.title": "Lettura del documento…",
    "busy.loading_models": "Caricamento dei modelli (solo la prima volta)…",
    "busy.stage": "Riconoscimento di testo e tabelle…",
    "busy.page": "Pagina {current} di {total}",
    "busy.source": "Elemento {current} di {total}",
    "busy.inputs": "Elementi: {count}",
    "busy.downloading": "Download del link in corso…",
    "busy.cancel": "Annulla",
    "busy.aria": "Conversione del documento",
    "busy.refused": "Attenda il termine dell’elaborazione del documento corrente.",
    "done.title": "Completato in {seconds} s",
    "done.saved": "Salvato come {path}",
    "done.not_saved": "Il documento è stato letto ma non è ancora salvato.",
    "done.show_in_folder": "Mostra nella cartella",
    "done.preview": "Anteprima del documento",
    "done.copy": "Copia testo",
    "done.copied": "Il testo è stato copiato negli appunti.",
    "done.new": "Nuovo documento",
    "done.save_more": "Salva anche come…",
    "done.more_formats": "Altri formati",
    "done.open": "Apri file",
    "done.save_word": "Salva come Word",
    "done.saved_as": "Salvato come {name}",
    "done.empty": "Nel documento non è stato trovato alcun testo.",
    "result.no_tables": "Nessuna tabella trovata. Salvi invece il documento come Word.",
    "error.convert_title": "Conversione non riuscita",
    "error.unsupported": "Tipo di file non supportato. Usi PNG, JPG, GIF, WEBP o PDF.",
    "error.unreadable": (
        "Impossibile leggere il file. Provi ad aprirlo o scelga un’altra immagine o un altro PDF."
    ),
    "error.clipboard_empty": "Negli appunti non c’è nessuna immagine. Copi prima uno screenshot.",
    "error.link_invalid": (
        "Questo non è un indirizzo web. Un link deve iniziare con http:// o https://."
    ),
    "error.link_failed": (
        "Non è stato possibile scaricare il link. Controlli l’indirizzo e la connessione a "
        "internet."
    ),
    "error.link_too_big": "Il file collegato è troppo grande per essere scaricato.",
    "error.link_unsupported": (
        "Questo link non porta né a una pagina web, né a un’immagine, né a un PDF."
    ),
    "error.link_refused": (
        "Il sito non ha permesso a UNscan di scaricare la pagina. Blocca i download "
        "automatici o chiede prima il tuo consenso. Apri il link nel browser, salva la "
        "pagina come PDF e converti quel file."
    ),
    "error.link_empty": (
        "Questa pagina non ha testo che UNscan possa leggere. Forse richiede l’accesso, "
        "oppure mostra il testo solo con JavaScript. Aprila nel browser di UNscan."
    ),
    "error.in_source": "Elemento {number}: {name}",
    "error.models_missing": "I modelli per questa modalità non sono ancora stati scaricati.",
    "error.option_missing": (
        "Manca un’opzione scelta per il modello Rapido. Ne scelga un’altra nelle Impostazioni o la"
        " scarichi di nuovo."
    ),
    "error.generic": (
        "La conversione non è riuscita. Può copiare i dettagli e segnalare il problema."
    ),
    "error.save_failed": "Impossibile salvare il file. È aperto in un altro programma?",
    "error.cell_too_long": (
        "Una cella della tabella supera il limite di Excel (32.767 caratteri). "
        "Salvi invece il documento come Word."
    ),
    "error.open_failed": (
        "Impossibile aprire il file. Lo apra dalla cartella in cui lo ha salvato."
    ),
    "error.copy_details": "Copia dettagli",
    "error.copied": "I dettagli sono stati copiati negli appunti.",
    "settings.title": "Impostazioni",
    "settings.save_failed": "Impossibile salvare l’impostazione. Riprovi.",
    "settings.close": "Chiudi le impostazioni",
    "settings.models": "Modelli",
    "settings.installed": "Installato · {size}",
    "settings.missing": "Non installato · {size}",
    "settings.delete": "Elimina",
    "settings.download": "Scarica",
    "settings.path": "I modelli sono salvati in {path}",
    "settings.appearance": "Aspetto",
    "settings.theme_system": "Sistema",
    "settings.theme_light": "Chiaro",
    "settings.theme_dark": "Scuro",
    "settings.updates": "Aggiornamenti",
    "settings.auto_update": "Cerca automaticamente nuove versioni",
    "settings.auto_update_note": (
        "L’app si collega a GitHub Releases. Non viene inviato nulla sui suoi documenti."
    ),
    "settings.online_catalog": "Carica l’elenco aggiornato dei modelli dal sito web",
    "settings.online_catalog_note": (
        "Mostra «Aggiungi un modello…» in «Modelli», con l’elenco dal sito del progetto. Se "
        "l’opzione è disattivata, l’app offre solo i suoi due modelli predefiniti."
    ),
    "settings.add_model": "Aggiungi un modello…",
    "settings.edit_model": "Modifica",
    "settings.fast_options": "Opzioni",
    "catalog.title": "Aggiungi un modello",
    "catalog.intro": (
        "Modelli facoltativi di Docling. Su un portatile l’elaborazione può richiedere qualche "
        "minuto per pagina."
    ),
    "catalog.loading": "Caricamento dell’elenco…",
    "catalog.failed": (
        "Impossibile caricare l’elenco dei modelli dal sito del progetto. Controlla la "
        "connessione a Internet."
    ),
    "catalog.source_site": "Elenco dal sito del progetto",
    "catalog.fit_light": "Lento su un portatile: minuti per pagina",
    "catalog.fit_slow": "Molto lento senza scheda grafica",
    "catalog.fit_heavy": "Richiede una scheda grafica potente",
    "catalog.reason_newer_app": "Richiede una versione più recente dell’app",
    "catalog.reason_server": "Richiede un proprio programma server",
    "catalog.reason_own_code": "Esegue codice proprio, cosa non consentita",
    "catalog.reason_apple_only": "Solo per Mac con chip Apple",
    "catalog.installed": "Installato",
    "catalog.license": "Licenza: {license}",
    "edit.title": "Nome e immagine",
    "edit.name": "Nome",
    "edit.icon": "Immagine",
    "edit.save": "Salva",
    "edit.reset": "Ripristina predefiniti",
    "settings.support": "Sostieni il progetto",
    "settings.support_note": ("Se l’app le piace, può sostenerne lo sviluppo offrendo un caffè."),
    "settings.support_button": "Sostienimi",
    "settings.version": "Versione {version} · licenza MIT",
    "settings.licenses": "Licenze di modelli e librerie",
    "support.title": "Sostienimi su Ko-fi",
    "support.frame": "Pagina di sostegno Ko-fi",
    "support.privacy": (
        "ko-fi.com viene contattato solo mentre questa finestra è aperta. "
        "I suoi documenti non vengono mai inviati."
    ),
    "support.browser": "Apri nel browser",
    "models.label": "Modello «{name}»",
    "models.confirm_title": "Scarica un modello di riconoscimento",
    "models.body": (
        "UNscan deve scaricare circa {size} una sola volta. Il modello viene salvato in {path}. "
        "Da quel momento potrà convertire i file offline su questo computer."
    ),
    "models.download": "Scarica",
    "models.not_now": "Non ora",
    "models.downloading": "Download del modello…",
    "models.progress": "Download… {percent} %",
    "models.progress_unknown": "Download…",
    "models.of_size": "di {size}",
    "models.cancel": "Annulla",
    "models.retry": "Riprova",
    "models.failed": "Download non riuscito. Controlli la connessione a Internet e riprovi.",
    "models.done": "Il modello è pronto.",
    "models.delete_title": "Eliminare il modello «{name}»?",
    "models.delete_body": "Il modello verrà rimosso da questo computer. Potrà scaricarlo di nuovo.",
    "models.deleted": "Il modello è stato eliminato.",
    "models.busy": (
        "Ora non è possibile modificare il modello. Attenda la fine della conversione "
        "o del download."
    ),
    "fast.intro": (
        "Il modello Rapido legge una pagina in più passaggi. Qui può cambiarne alcuni. Le parti "
        "aggiuntive si scaricano una volta e poi funzionano offline."
    ),
    "fast.reader": "Lettore di testo",
    "fast.tables": "Tabelle",
    "fast.formulas": "Formule e codice",
    "fast.reader_small": "Standard",
    "fast.reader_small_note": "RapidOCR, incluso nel modello Rapido.",
    "fast.reader_medium": "RapidOCR più grande",
    "fast.reader_medium_note": (
        "La versione più grande del lettore standard. Nei nostri test ha letto più o meno allo "
        "stesso modo, solo un po’ più lentamente e senza un vantaggio chiaro."
    ),
    "fast.reader_easyocr": "EasyOCR",
    "fast.reader_easyocr_note": (
        "Un lettore di testo più datato, che gestisce una sola scrittura alla volta. Nei nostri "
        "test è stato circa due volte più lento, ha perso dei trattini nel testo e ha lasciato "
        "vuote alcune celle di tabella. È offerto per fare confronti."
    ),
    "fast.reader_vision": "Riconoscimento del testo di macOS",
    "fast.reader_vision_note": (
        "Il riconoscimento del testo di Apple integrato in macOS. Non serve scaricare nulla."
    ),
    "fast.tables_accurate": "Preciso",
    "fast.tables_accurate_note": "Legge con cura la struttura di ogni tabella.",
    "fast.tables_fast": "Più veloce",
    "fast.tables_fast_note": (
        "Circa due volte più veloce. Nei nostri test ha letto altrettanto bene una tabella, ma in "
        "altre due tabelle ha messo alcune celle nel posto sbagliato."
    ),
    "fast.formulas_off": "Disattivato",
    "fast.formulas_off_note": (
        "Le formule restano testo, così come le ha viste il lettore di testo."
    ),
    "fast.formulas_on": "Leggere formule e codice",
    "fast.formulas_on_note": (
        "Un altro modello legge le formule, che i documenti Word e ODT mostrano poi come vere "
        "equazioni, e mantiene l’impaginazione del codice. Nel nostro test ha aggiunto circa 15 s "
        "per pagina."
    ),
    "fast.downloaded": "Scaricato · {size}",
    "fast.to_download": "Scarica · {size}",
    "fast.delete": "Elimina {name}",
    "fast.summary": "Opzioni: {options}.",
    "fast.summary_tables": "tabelle più veloci",
    "fast.summary_formulas": "formule e codice",
    "fast.delete_also": "Vengono eliminate anche le sue opzioni scaricate.",
    "update.available": "È disponibile la nuova versione {version}.",
    "update.open": "Apri la pagina di download",
    "update.latest": "Sta usando la versione più recente.",
    "update.failed": "Impossibile cercare nuove versioni. Controlli la connessione a Internet.",
    "licenses.title": "Licenze di modelli e librerie",
    "licenses.full_text": "Testo completo della licenza",
    "dialog.close": "Chiudi",
}
