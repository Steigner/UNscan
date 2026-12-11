"""Polish interface texts."""

TEXTS: dict[str, str] = {
    "header.language": "Język aplikacji",
    "header.settings": "Ustawienia",
    "main.title": "Konwertuj dokument",
    "main.subtitle": (
        "Zamień obrazy, pliki PDF i strony internetowe na plik, który możesz edytować. Konwersja "
        "odbywa się na Twoim komputerze."
    ),
    "step.file": "Pliki i linki",
    "step.output": "Wynik",
    "drop.title": "Przeciągnij tutaj obrazy lub pliki PDF",
    "drop.subtitle": "lub wklej zrzut ekranu albo link za pomocą {paste}",
    "drop.choose": "Wybierz pliki",
    "drop.formats": "PNG, JPG, GIF, WEBP lub PDF · albo link do strony internetowej",
    "drop.release": "Upuść pliki w dowolnym miejscu okna",
    "file.preview_alt": "Podgląd wybranego pliku",
    "file.pasted_name": "Wklejony zrzut ekranu",
    "link.placeholder": "https://…",
    "link.label": "Link do strony internetowej, obrazu lub pliku PDF",
    "link.add": "Dodaj",
    "link.help": "Wklej jeden lub kilka linków: do strony internetowej, obrazu lub pliku PDF.",
    "browser.open": "Otwórz w przeglądarce UNscan",
    "browser.need_link": "Najpierw wklej adres strony w polu linku.",
    "browser.already_open": "Okno przeglądarki jest już otwarte.",
    "browser.failed": "Nie udało się otworzyć okna przeglądarki.",
    "browser.added": "Strony dodane z przeglądarki: {count}",
    "browser.captured": "Strona z przeglądarki",
    "browser.signins": "Logowania na stronach",
    "browser.signins_note": (
        "Strony otwarte w przeglądarce UNscan pamiętają logowanie na tym komputerze."
    ),
    "browser.signins_empty": "W przeglądarce UNscan nie otwarto jeszcze żadnej strony.",
    "browser.signout": "Wyloguj",
    "browser.forget_failed": (
        "Nie udało się wylogować. Zamknij okno przeglądarki i spróbuj ponownie."
    ),
    "web.title": "Przeglądarka UNscan",
    "web.back": "Wstecz",
    "web.reload": "Odśwież",
    "web.address": "Adres strony",
    "web.capture": "Przechwyć stronę",
    "web.reading": "Odczytywanie strony…",
    "web.preview": "To właśnie odczyta UNscan",
    "web.preview_note": (
        "Cała strona bez ukrytych części i pływających menu. Zwinięte sekcje najpierw rozwiń."
    ),
    "web.add": "Dodaj do UNscan",
    "web.cancel": "Wróć do strony",
    "web.added": "Dodano do UNscan: {count}",
    "web.empty": "Na tej stronie nie ma nic do odczytania.",
    "web.failed": "Nie udało się odczytać strony.",
    "web.hide": "Ukryj ten pasek",
    "web.leave": "Wróć do UNscan",
    "sources.list": "Elementy",
    "sources.add_files": "Dodaj pliki",
    "sources.remove": "Usuń {name}",
    "sources.up": "Przesuń {name} w górę",
    "sources.down": "Przesuń {name} w dół",
    "sources.combined": "Elementy: {count} → zostaną połączone w jeden plik w tej kolejności",
    "sources.skipped": (
        "Pominięte elementy: {count} (nieobsługiwane, zduplikowane lub niebędące linkiem)."
    ),
    "sources.too_many": "Można połączyć najwyżej {max} elementów.",
    "model.label": "Model rozpoznawania",
    "model.hare.name": "Szybki",
    "model.hare.desc": (
        "Do zrzutów ekranu, wycinków stron i cyfrowych PDF-ów. Zwykle 3–15 s na stronę."
    ),
    "model.turtle.name": "Dokładny (eksperymentalny)",
    "model.turtle.desc": "Do trudnych skanów. Działa wolniej i wymaga pobrania {size}.",
    "model.tag_installed": "Zainstalowany",
    "model.tag_download": "Do pobrania",
    "model.help_installed": "Zainstalowany · {size} · działa offline",
    "model.help_missing": "Wymaga jednorazowego pobrania {size}.",
    "format.label": "Format wyjściowy",
    "format.docx": "Word",
    "format.xlsx": "Excel",
    "format.odt": "ODT",
    "format.ods": "ODS",
    "format.txt": "Tekst",
    "format.md": "Markdown",
    "format.preview": "Podgląd",
    "format.help.docx": (
        "Nagłówki, akapity, listy i tabele są zapisywane jako edytowalne elementy Worda."
    ),
    "format.help.xlsx": "Każda wykryta tabela trafia do osobnego arkusza.",
    "format.help.odt": (
        "Edytowalny dokument OpenDocument z nagłówkami, listami i tabelami. Otworzysz go w "
        "LibreOffice, Dokumentach Google i Wordzie."
    ),
    "format.help.ods": (
        "Arkusz OpenDocument dla LibreOffice, Arkuszy Google i Excela. Każda tabela trafia "
        "do osobnego arkusza."
    ),
    "format.help.txt": "Zwykły tekst bez formatowania.",
    "format.help.md": "Tekst z zachowaną strukturą nagłówków, list i tabel.",
    "format.help.preview": (
        "Nic nie jest zapisywane. Wynik zobaczysz tutaj i możesz go potem zapisać."
    ),
    "format.convert.docx": "Konwertuj do Worda",
    "format.convert.xlsx": "Konwertuj do Excela",
    "format.convert.odt": "Konwertuj do ODT",
    "format.convert.ods": "Konwertuj do ODS",
    "format.convert.txt": "Konwertuj na tekst",
    "format.convert.md": "Konwertuj do Markdown",
    "format.convert.preview": "Pokaż podgląd",
    "out.label": "Zapisz w",
    "out.change": "Zmień…",
    "out.name": "Nazwa pliku",
    "out.renamed": "Ta nazwa jest już zajęta. Plik zostanie zapisany jako {name}.",
    "footer.need_file": "Najpierw dodaj plik lub link.",
    "footer.local": "Konwersja odbywa się na tym komputerze.",
    "convert.retry": "Spróbuj ponownie",
    "busy.label": "Konwertowanie",
    "busy.title": "Odczytywanie dokumentu…",
    "busy.loading_models": "Ładowanie modeli przy pierwszym użyciu…",
    "busy.stage": "Rozpoznawanie tekstu i tabel…",
    "busy.page": "Strona {current} z {total}",
    "busy.source": "Element {current} z {total}",
    "busy.inputs": "Elementy: {count}",
    "busy.downloading": "Pobieranie linku…",
    "busy.cancel": "Anuluj",
    "busy.aria": "Konwersja dokumentu",
    "busy.refused": "Poczekaj na zakończenie bieżącej konwersji.",
    "done.title": "Gotowe w {seconds} s",
    "done.saved": "Zapisano jako {path}",
    "done.not_saved": "Dokument został odczytany i czeka na zapisanie.",
    "done.show_in_folder": "Pokaż w folderze",
    "done.preview": "Podgląd dokumentu",
    "done.copy": "Kopiuj tekst",
    "done.copied": "Skopiowano tekst do schowka.",
    "done.new": "Nowy dokument",
    "done.save_more": "Zapisz też jako…",
    "done.more_formats": "Więcej formatów",
    "done.open": "Otwórz plik",
    "done.save_word": "Zapisz jako Word",
    "done.saved_as": "Zapisano jako {name}",
    "done.empty": "W dokumencie nie znaleziono tekstu.",
    "result.no_tables": "Nie znaleziono tabel. Wybierz format Word, aby zapisać dokument.",
    "error.convert_title": "Nie udało się przekonwertować pliku",
    "error.unsupported": "Nieobsługiwany format pliku. Użyj PNG, JPG, GIF, WEBP lub PDF.",
    "error.unreadable": (
        "Nie udało się odczytać pliku. Spróbuj go otworzyć lub wybierz inny obraz albo PDF."
    ),
    "error.clipboard_empty": "W schowku nie ma obrazu. Najpierw skopiuj zrzut ekranu.",
    "error.link_invalid": (
        "To nie jest adres internetowy. Link musi zaczynać się od http:// lub https://."
    ),
    "error.link_failed": "Nie udało się pobrać linku. Sprawdź adres i połączenie z internetem.",
    "error.link_too_big": "Plik, do którego prowadzi link, jest za duży, aby go pobrać.",
    "error.link_unsupported": "Ten link nie prowadzi do strony internetowej, obrazu ani pliku PDF.",
    "error.link_refused": (
        "Witryna nie pozwoliła aplikacji UNscan pobrać strony. Blokuje automatyczne "
        "pobieranie lub najpierw prosi o zgodę. Otwórz link w przeglądarce, zapisz stronę "
        "jako plik PDF i przekonwertuj ten plik."
    ),
    "error.link_empty": (
        "Ta strona nie ma tekstu, który UNscan mógłby odczytać. Może wymagać logowania "
        "albo pokazuje tekst tylko z JavaScriptem. Otwórz ją w przeglądarce UNscan."
    ),
    "error.in_source": "Element {number}: {name}",
    "error.models_missing": "Przed konwersją pobierz potrzebne modele.",
    "error.option_missing": (
        "Brakuje opcji wybranej dla modelu Szybki. Wybierz inną w Ustawieniach albo pobierz ją "
        "ponownie."
    ),
    "error.generic": (
        "Nie udało się ukończyć konwersji. Możesz skopiować szczegóły i zgłosić problem."
    ),
    "error.save_failed": (
        "Nie udało się zapisać pliku. Jeśli jest otwarty w innym programie, zamknij go i "
        "spróbuj ponownie."
    ),
    "error.cell_too_long": (
        "Komórka przekracza limit 32 767 znaków w Excelu. Zapisz dokument w formacie Word."
    ),
    "error.open_failed": (
        "Nie udało się otworzyć pliku. Spróbuj otworzyć go z folderu, w którym został zapisany."
    ),
    "error.copy_details": "Kopiuj szczegóły",
    "error.copied": "Skopiowano szczegóły do schowka.",
    "settings.title": "Ustawienia",
    "settings.save_failed": "Nie udało się zapisać ustawienia. Spróbuj ponownie.",
    "settings.close": "Zamknij ustawienia",
    "settings.models": "Modele",
    "settings.installed": "Zainstalowany · {size}",
    "settings.missing": "Do pobrania · {size}",
    "settings.delete": "Usuń",
    "settings.download": "Pobierz",
    "settings.path": "Modele są przechowywane w {path}",
    "settings.appearance": "Wygląd",
    "settings.theme_system": "Zgodny z systemem",
    "settings.theme_light": "Jasny",
    "settings.theme_dark": "Ciemny",
    "settings.updates": "Aktualizacje",
    "settings.auto_update": "Automatycznie sprawdzaj dostępność nowych wersji",
    "settings.auto_update_note": (
        "Aplikacja sprawdza GitHub Releases. Dokumenty pozostają na komputerze."
    ),
    "settings.online_catalog": "Wczytuj najnowszą listę modeli z witryny",
    "settings.online_catalog_note": (
        "W sekcji „Modele” pojawi się przycisk „Dodaj model…” z listą z witryny projektu. Gdy "
        "opcja jest wyłączona, aplikacja oferuje tylko dwa domyślne modele."
    ),
    "settings.add_model": "Dodaj model…",
    "settings.edit_model": "Edytuj",
    "settings.fast_options": "Opcje",
    "settings.support": "Wesprzyj projekt",
    "settings.support_note": "Możesz wesprzeć rozwój UNscan, stawiając autorowi kawę.",
    "settings.support_button": "Wesprzyj projekt",
    "settings.version": "Wersja {version} · Licencja MIT",
    "settings.licenses": "Licencje modeli i bibliotek",
    "catalog.title": "Dodaj model",
    "catalog.intro": (
        "Opcjonalne modele Docling. Na laptopie odczyt strony może zająć kilka minut."
    ),
    "catalog.loading": "Wczytywanie listy…",
    "catalog.failed": (
        "Nie udało się wczytać listy modeli z witryny projektu. Sprawdź połączenie z internetem."
    ),
    "catalog.source_site": "Lista z witryny projektu",
    "catalog.fit_light": "Kilka minut na stronę na laptopie",
    "catalog.fit_slow": "Bardzo wolny bez karty graficznej",
    "catalog.fit_heavy": "Wymaga wydajnej karty graficznej",
    "catalog.reason_newer_app": "Wymaga nowszej wersji aplikacji",
    "catalog.reason_server": "Wymaga osobnego serwera",
    "catalog.reason_own_code": "Uruchamia własny kod i jest zablokowany",
    "catalog.reason_apple_only": "Tylko na Maki z układem Apple",
    "catalog.installed": "Zainstalowany",
    "catalog.license": "Licencja: {license}",
    "edit.title": "Nazwa i obrazek",
    "edit.name": "Nazwa",
    "edit.icon": "Obrazek",
    "edit.save": "Zapisz",
    "edit.reset": "Przywróć domyślne",
    "support.title": "Wesprzyj projekt na Ko-fi",
    "support.frame": "Strona wsparcia na Ko-fi",
    "support.privacy": (
        "Połączenie z Ko-fi jest aktywne tylko wtedy, gdy to okno jest otwarte. Dokumenty "
        "pozostają na komputerze."
    ),
    "support.browser": "Otwórz w przeglądarce",
    "models.label": "Model „{name}”",
    "models.confirm_title": "Pobierz model rozpoznawania",
    "models.body": (
        "UNscan wymaga jednorazowego pobrania około {size}. Model zostanie zapisany w "
        "{path}. Potem możesz konwertować pliki offline na tym komputerze."
    ),
    "models.download": "Pobierz",
    "models.not_now": "Nie teraz",
    "models.downloading": "Pobieranie modelu…",
    "models.progress": "Pobieranie… {percent}%",
    "models.progress_unknown": "Pobieranie…",
    "models.of_size": "z {size}",
    "models.cancel": "Anuluj",
    "models.retry": "Spróbuj ponownie",
    "models.failed": (
        "Pobieranie się nie powiodło. Sprawdź połączenie z internetem i spróbuj ponownie."
    ),
    "models.done": "Model jest gotowy.",
    "models.delete_title": "Usunąć model „{name}”?",
    "models.delete_body": (
        "Model zostanie usunięty z komputera. Możesz pobrać go ponownie w dowolnym momencie."
    ),
    "models.deleted": "Model został usunięty.",
    "models.busy": "Poczekaj na zakończenie konwersji lub pobierania, aby zmienić model.",
    "fast.intro": (
        "Model Szybki odczytuje stronę w kilku krokach. Niektóre z nich możesz tu zmienić. "
        "Dodatkowe części pobiera się raz, a potem działają bez internetu."
    ),
    "fast.reader": "Czytnik tekstu",
    "fast.tables": "Tabele",
    "fast.formulas": "Wzory i kod",
    "fast.reader_small": "Standardowy",
    "fast.reader_small_note": "RapidOCR, część modelu Szybki.",
    "fast.reader_medium": "Większy RapidOCR",
    "fast.reader_medium_note": (
        "Większa wersja standardowego czytnika. W naszych testach czytała mniej więcej tak samo "
        "dobrze, tylko nieco wolniej, bez wyraźnej poprawy."
    ),
    "fast.reader_easyocr": "EasyOCR",
    "fast.reader_easyocr_note": (
        "Starszy czytnik tekstu, który obsługuje naraz tylko jedno pismo. W naszych testach był "
        "około dwa razy wolniejszy, w tekście gubił myślniki, a niektóre komórki tabel zostawiał "
        "puste. Oferujemy go do porównań."
    ),
    "fast.reader_vision": "Rozpoznawanie tekstu w macOS",
    "fast.reader_vision_note": (
        "Rozpoznawanie tekstu firmy Apple wbudowane w macOS. Nic nie trzeba pobierać."
    ),
    "fast.tables_accurate": "Dokładne",
    "fast.tables_accurate_note": "Starannie odczytuje układ każdej tabeli.",
    "fast.tables_fast": "Szybsze",
    "fast.tables_fast_note": (
        "Około dwa razy szybsze. W naszych testach równie dobrze odczytało jedną tabelę, ale w "
        "dwóch innych tabelach umieściło komórki w złych miejscach."
    ),
    "fast.formulas_off": "Wyłączone",
    "fast.formulas_off_note": "Wzory zostają tekstem, tak jak zobaczył je czytnik tekstu.",
    "fast.formulas_on": "Odczytuj wzory i kod",
    "fast.formulas_on_note": (
        "Kolejny model odczytuje wzory, które dokumenty Word i ODT pokazują potem jako prawdziwe "
        "równania, i zachowuje układ kodu. W naszym teście dodał około 15 s na stronę."
    ),
    "fast.downloaded": "Pobrano · {size}",
    "fast.to_download": "Pobierz · {size}",
    "fast.delete": "Usuń {name}",
    "fast.summary": "Opcje: {options}.",
    "fast.summary_tables": "szybsze tabele",
    "fast.summary_formulas": "wzory i kod",
    "fast.delete_also": "Jego pobrane opcje również zostaną usunięte.",
    "update.available": "Dostępna jest wersja {version}.",
    "update.open": "Otwórz stronę pobierania",
    "update.latest": "Używasz najnowszej wersji.",
    "update.failed": (
        "Nie udało się sprawdzić dostępności aktualizacji. Sprawdź połączenie z internetem."
    ),
    "licenses.title": "Licencje modeli i bibliotek",
    "licenses.full_text": "Pełny tekst licencji",
    "dialog.close": "Zamknij",
}
