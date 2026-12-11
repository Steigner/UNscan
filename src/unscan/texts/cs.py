"""Czech interface texts."""

TEXTS: dict[str, str] = {
    "header.language": "Jazyk aplikace",
    "header.settings": "Nastavení",
    "main.title": "Převést dokument",
    "main.subtitle": (
        "Převeďte obrázky, PDF a webové stránky na soubor, který můžete upravovat. Převod probíhá "
        "ve vašem počítači."
    ),
    "step.file": "Soubory a odkazy",
    "step.output": "Výstup",
    "drop.title": "Přetáhněte sem obrázky nebo PDF",
    "drop.subtitle": "nebo vložte snímek obrazovky či odkaz pomocí {paste}",
    "drop.choose": "Vybrat soubory",
    "drop.formats": "PNG, JPG, GIF, WEBP nebo PDF · nebo odkaz na webovou stránku",
    "drop.release": "Pusťte soubory kamkoli do okna",
    "file.preview_alt": "Náhled vybraného souboru",
    "file.pasted_name": "Vložený snímek obrazovky",
    "link.placeholder": "https://…",
    "link.label": "Odkaz na webovou stránku, obrázek nebo PDF",
    "link.add": "Přidat",
    "link.help": "Vložte jeden nebo více odkazů: na webovou stránku, obrázek nebo PDF.",
    "browser.open": "Otevřít v prohlížeči UNscan",
    "browser.need_link": "Nejdřív vložte adresu stránky do pole pro odkaz.",
    "browser.already_open": "Okno prohlížeče už je otevřené.",
    "browser.failed": "Okno prohlížeče se nepodařilo otevřít.",
    "browser.added": "Stránek přidaných z prohlížeče: {count}",
    "browser.captured": "Stránka z prohlížeče",
    "browser.signins": "Přihlášení na webech",
    "browser.signins_note": (
        "Weby otevřené v prohlížeči UNscan si na tomto počítači pamatují vaše přihlášení."
    ),
    "browser.signins_empty": "V prohlížeči UNscan zatím nebyl otevřen žádný web.",
    "browser.signout": "Odhlásit",
    "browser.forget_failed": "Odhlášení se nezdařilo. Zavřete okno prohlížeče a zkuste to znovu.",
    "web.title": "Prohlížeč UNscan",
    "web.back": "Zpět",
    "web.reload": "Načíst znovu",
    "web.address": "Adresa stránky",
    "web.capture": "Zachytit stránku",
    "web.reading": "Čtu stránku…",
    "web.preview": "Tohle UNscan přečte",
    "web.preview_note": (
        "Celá stránka bez skrytých částí a plovoucích nabídek. Sbalené oddíly nejdřív rozbalte."
    ),
    "web.add": "Přidat do UNscan",
    "web.cancel": "Zpět na stránku",
    "web.added": "Přidáno do UNscan: {count}",
    "web.empty": "Na této stránce není co číst.",
    "web.failed": "Stránku se nepodařilo přečíst.",
    "web.hide": "Skrýt lištu",
    "web.leave": "Zpět do UNscan",
    "sources.list": "Vstupy",
    "sources.add_files": "Přidat soubory",
    "sources.remove": "Odebrat {name}",
    "sources.up": "Posunout {name} nahoru",
    "sources.down": "Posunout {name} dolů",
    "sources.combined": "Vstupů: {count} → spojí se do jednoho souboru v tomto pořadí",
    "sources.skipped": (
        "Přeskočené položky: {count} (nepodporované, duplicitní nebo to není odkaz)."
    ),
    "sources.too_many": "Lze spojit nejvýše {max} vstupů.",
    "model.label": "Model rozpoznávání",
    "model.hare.name": "Rychlý",
    "model.hare.desc": "Screenshoty, výstřižky z webu a digitální PDF. Obvykle 3–15 s na stranu.",
    "model.turtle.name": "Důkladný (experimentální)",
    "model.turtle.desc": "Pomalejší model pro obtížné skeny. Minuty na stranu, stažení {size}.",
    "model.tag_installed": "Nainstalováno",
    "model.tag_download": "Ke stažení",
    "model.help_installed": "Nainstalováno · {size} · funguje offline",
    "model.help_missing": "Není nainstalován. Před prvním použitím se stáhne {size}.",
    "format.label": "Formát výstupu",
    "format.docx": "Word",
    "format.xlsx": "Excel",
    "format.odt": "ODT",
    "format.ods": "ODS",
    "format.txt": "Text",
    "format.md": "Markdown",
    "format.preview": "Náhled",
    "format.help.docx": (
        "Nadpisy, odstavce, seznamy a tabulky budou skutečné prvky Wordu, ne textová pole."
    ),
    "format.help.xlsx": (
        "Každá nalezená tabulka se uloží na samostatný list. Hodí se pro čísla a tabulky."
    ),
    "format.help.odt": (
        "Text OpenDocument pro LibreOffice, Dokumenty Google i Word. Skutečné "
        "nadpisy, seznamy a tabulky."
    ),
    "format.help.ods": (
        "Tabulka OpenDocument pro LibreOffice, Tabulky Google i Excel. Každá "
        "tabulka dostane vlastní list."
    ),
    "format.help.txt": "Prostý text bez formátování.",
    "format.help.md": "Text se zachovaným členěním: nadpisy, seznamy a tabulky.",
    "format.help.preview": (
        "Nic se neuloží. Výsledek uvidíte jen v náhledu a můžete ho potom uložit."
    ),
    "format.convert.docx": "Převést do Wordu",
    "format.convert.xlsx": "Převést do Excelu",
    "format.convert.odt": "Převést do ODT",
    "format.convert.ods": "Převést do ODS",
    "format.convert.txt": "Převést na text",
    "format.convert.md": "Převést na Markdown",
    "format.convert.preview": "Zobrazit náhled",
    "out.label": "Uložit do",
    "out.change": "Změnit…",
    "out.name": "Název souboru",
    "out.renamed": "Tento název už existuje. Soubor se uloží jako {name}.",
    "footer.need_file": "Nejdřív přidejte soubor nebo odkaz.",
    "footer.local": "Zpracování proběhne jen v tomto počítači.",
    "convert.retry": "Zkusit znovu",
    "busy.label": "Probíhá převod",
    "busy.title": "Čtu váš dokument…",
    "busy.loading_models": "Načítám modely (jen poprvé)…",
    "busy.stage": "Rozpoznávám text a tabulky…",
    "busy.page": "Strana {current} z {total}",
    "busy.source": "Vstup {current} z {total}",
    "busy.inputs": "Vstupů: {count}",
    "busy.downloading": "Stahuji odkaz…",
    "busy.cancel": "Zrušit",
    "busy.aria": "Převod dokumentu",
    "busy.refused": "Počkejte prosím na dokončení zpracování aktuálního dokumentu.",
    "done.title": "Hotovo za {seconds} s",
    "done.saved": "Uloženo jako {path}",
    "done.not_saved": "Dokument je přečtený, ale zatím není uložený.",
    "done.show_in_folder": "Zobrazit ve složce",
    "done.preview": "Náhled dokumentu",
    "done.copy": "Kopírovat text",
    "done.copied": "Text byl zkopírován do schránky.",
    "done.new": "Nový dokument",
    "done.save_more": "Uložit i jako…",
    "done.more_formats": "Další formáty",
    "done.open": "Otevřít soubor",
    "done.save_word": "Uložit jako Word",
    "done.saved_as": "Uloženo jako {name}",
    "done.empty": "V dokumentu nebyl nalezen žádný text.",
    "result.no_tables": "Nepodařilo se najít žádné tabulky. Uložte dokument jako Word.",
    "error.convert_title": "Převod se nezdařil",
    "error.unsupported": "Nepodporovaný typ souboru. Použijte PNG, JPG, GIF, WEBP nebo PDF.",
    "error.unreadable": (
        "Soubor se nepodařilo přečíst. Zkuste ho otevřít nebo vyberte jiný obrázek či PDF."
    ),
    "error.clipboard_empty": "Ve schránce není obrázek. Nejprve zkopírujte snímek obrazovky.",
    "error.link_invalid": "To není webová adresa. Odkaz musí začínat http:// nebo https://.",
    "error.link_failed": (
        "Odkaz se nepodařilo stáhnout. Zkontrolujte adresu a připojení k internetu."
    ),
    "error.link_too_big": "Soubor, na který odkaz vede, je příliš velký ke stažení.",
    "error.link_unsupported": "Tento odkaz nevede na webovou stránku, obrázek ani PDF.",
    "error.link_refused": (
        "Web nedovolil aplikaci UNscan stáhnout stránku. Blokuje automatické stahování nebo "
        "nejdřív žádá o souhlas. Otevřete odkaz v prohlížeči, uložte stránku jako PDF a "
        "převeďte tento soubor."
    ),
    "error.link_empty": (
        "Na této stránce není text, který by UNscan přečetl. Možná vyžaduje přihlášení, "
        "nebo text zobrazuje jen pomocí JavaScriptu. Otevřete ji v prohlížeči UNscan."
    ),
    "error.in_source": "Vstup {number}: {name}",
    "error.models_missing": "Modely pro tento režim ještě nejsou stažené.",
    "error.option_missing": (
        "Volba zvolená pro model Rychlý chybí. Vyberte v Nastavení jinou, nebo ji stáhněte znovu."
    ),
    "error.generic": "Převod se nezdařil. Můžete zkopírovat podrobnosti a nahlásit problém.",
    "error.save_failed": "Soubor se nepodařilo uložit. Není otevřený v jiném programu?",
    "error.cell_too_long": (
        "Buňka tabulky je delší, než Excel umožňuje (32 767 znaků). Uložte dokument jako Word."
    ),
    "error.open_failed": (
        "Soubor se nepodařilo otevřít. Otevřete ho ze složky, do které jste ho uložili."
    ),
    "error.copy_details": "Kopírovat podrobnosti",
    "error.copied": "Podrobnosti byly zkopírovány do schránky.",
    "settings.title": "Nastavení",
    "settings.save_failed": "Nastavení se nepodařilo uložit. Zkuste to znovu.",
    "settings.close": "Zavřít nastavení",
    "settings.models": "Modely",
    "settings.installed": "Nainstalováno · {size}",
    "settings.missing": "Není nainstalován · {size}",
    "settings.delete": "Smazat",
    "settings.download": "Stáhnout",
    "settings.path": "Modely jsou uloženy v {path}",
    "settings.appearance": "Vzhled",
    "settings.theme_system": "Podle systému",
    "settings.theme_light": "Světlý",
    "settings.theme_dark": "Tmavý",
    "settings.updates": "Aktualizace",
    "settings.auto_update": "Automaticky hledat nové verze",
    "settings.auto_update_note": (
        "Aplikace se připojí ke GitHub Releases. Neodesílá se nic o vašich dokumentech."
    ),
    "settings.online_catalog": "Načítat aktuální seznam modelů z webu",
    "settings.online_catalog_note": (
        "V části Modely přibude „Přidat model…“ se seznamem z webu projektu. Když je vypnuto, "
        "aplikace nabízí jen své dva výchozí modely."
    ),
    "settings.add_model": "Přidat model…",
    "settings.edit_model": "Upravit",
    "settings.fast_options": "Možnosti",
    "catalog.title": "Přidat model",
    "catalog.intro": (
        "Volitelné modely od Doclingu. Na notebooku může převod jedné stránky trvat několik minut."
    ),
    "catalog.loading": "Načítám seznam…",
    "catalog.failed": (
        "Seznam modelů se nepodařilo načíst z webu projektu. Zkontrolujte připojení k internetu."
    ),
    "catalog.source_site": "Seznam z webu projektu",
    "catalog.fit_light": "Na notebooku pomalý: minuty na stránku",
    "catalog.fit_slow": "Bez grafické karty velmi pomalý",
    "catalog.fit_heavy": "Vyžaduje výkonnou grafickou kartu",
    "catalog.reason_newer_app": "Vyžaduje novější verzi aplikace",
    "catalog.reason_server": "Vyžaduje vlastní serverový program",
    "catalog.reason_own_code": "Spouští vlastní kód, což není povoleno",
    "catalog.reason_apple_only": "Jen pro Mac s čipem Apple",
    "catalog.installed": "Nainstalováno",
    "catalog.license": "Licence: {license}",
    "edit.title": "Název a obrázek",
    "edit.name": "Název",
    "edit.icon": "Obrázek",
    "edit.save": "Uložit",
    "edit.reset": "Obnovit výchozí",
    "settings.support": "Podpořte vývoj",
    "settings.support_note": "Pokud se vám aplikace líbí, můžete její vývoj podpořit kávou.",
    "settings.support_button": "Podpořte mě",
    "settings.version": "Verze {version} · licence MIT",
    "settings.licenses": "Licence modelů a knihoven",
    "support.title": "Podpořte mě na Ko-fi",
    "support.frame": "Stránka Ko-fi pro podporu",
    "support.privacy": (
        "Ko-fi se kontaktuje jen po dobu, kdy je toto okno otevřené. "
        "Vaše dokumenty se nikdy neodesílají."
    ),
    "support.browser": "Otevřít v prohlížeči",
    "models.label": "Model „{name}“",
    "models.confirm_title": "Stáhnout model pro rozpoznávání",
    "models.body": (
        "UNscan potřebuje jednorázově stáhnout asi {size}. Model se uloží do {path}. Pak můžete "
        "převádět soubory offline ve svém počítači."
    ),
    "models.download": "Stáhnout",
    "models.not_now": "Teď ne",
    "models.downloading": "Stahuji model…",
    "models.progress": "Stahování… {percent} %",
    "models.progress_unknown": "Stahování…",
    "models.of_size": "z {size}",
    "models.cancel": "Zrušit",
    "models.retry": "Zkusit znovu",
    "models.failed": "Stažení selhalo. Zkontrolujte připojení k internetu a zkuste to znovu.",
    "models.done": "Model je připravený.",
    "models.delete_title": "Smazat model „{name}“?",
    "models.delete_body": "Model se odstraní z tohoto počítače. Později ho můžete stáhnout znovu.",
    "models.deleted": "Model byl smazán.",
    "models.busy": "Model teď nejde změnit. Počkejte na dokončení převodu nebo stahování.",
    "fast.intro": (
        "Model Rychlý čte stránku v několika krocích. Některé z nich tu můžete změnit. Další části"
        " se stáhnou jednou a pak fungují bez internetu."
    ),
    "fast.reader": "Čtečka textu",
    "fast.tables": "Tabulky",
    "fast.formulas": "Vzorce a kód",
    "fast.reader_small": "Standardní",
    "fast.reader_small_note": "RapidOCR, součást modelu Rychlý.",
    "fast.reader_medium": "Větší RapidOCR",
    "fast.reader_medium_note": (
        "Větší verze standardní čtečky. V našich testech četla zhruba stejně dobře, jen o něco "
        "pomaleji, bez zřetelného zlepšení."
    ),
    "fast.reader_easyocr": "EasyOCR",
    "fast.reader_easyocr_note": (
        "Starší čtečka textu, která zvládá vždy jen jedno písmo. V našich testech byla zhruba "
        "dvakrát pomalejší, v textu vynechávala pomlčky a některé buňky tabulek nechala prázdné. "
        "Nabízíme ji pro srovnání."
    ),
    "fast.reader_vision": "Rozpoznávání textu v macOS",
    "fast.reader_vision_note": (
        "Rozpoznávání textu od Applu, které je součástí macOS. Nic se nestahuje."
    ),
    "fast.tables_accurate": "Přesné",
    "fast.tables_accurate_note": "Pečlivě čte stavbu každé tabulky.",
    "fast.tables_fast": "Rychlejší",
    "fast.tables_fast_note": (
        "Zhruba dvakrát rychlejší. V našich testech jednu tabulku přečetlo stejně dobře, ale ve "
        "dvou jiných tabulkách umístilo buňky na špatná místa."
    ),
    "fast.formulas_off": "Vypnuto",
    "fast.formulas_off_note": "Vzorce zůstanou textem, tak jak je viděla čtečka textu.",
    "fast.formulas_on": "Číst vzorce a kód",
    "fast.formulas_on_note": (
        "Další model přečte vzorce, které pak dokumenty Word a ODT zobrazí jako skutečné rovnice, "
        "a zachová rozvržení kódu. V našem testu přidal zhruba 15 s na stránku."
    ),
    "fast.downloaded": "Staženo · {size}",
    "fast.to_download": "Stáhnout · {size}",
    "fast.delete": "Smazat {name}",
    "fast.summary": "Možnosti: {options}.",
    "fast.summary_tables": "rychlejší tabulky",
    "fast.summary_formulas": "vzorce a kód",
    "fast.delete_also": "Smažou se i jeho stažené možnosti.",
    "update.available": "Je dostupná nová verze {version}.",
    "update.open": "Otevřít stránku ke stažení",
    "update.latest": "Používáte nejnovější verzi.",
    "update.failed": "Nové verze se nepodařilo zjistit. Zkontrolujte připojení k internetu.",
    "licenses.title": "Licence modelů a knihoven",
    "licenses.full_text": "Úplné znění licence",
    "dialog.close": "Zavřít",
}
