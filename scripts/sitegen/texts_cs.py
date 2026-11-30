"""Czech texts of the website. Same keys as texts_en.py (a test checks it)."""

TEXTS: dict[str, object] = {
    "locale": "cs_CZ",
    "language_name": "Čeština",
    "skip": "Přeskočit na obsah",
    "meta": {
        "title": "Převod skenu a PDF do Wordu a Excelu zdarma | Unscan",
        "description": (
            "Převeďte screenshot, sken nebo PDF na upravitelný Word nebo Excel se skutečnými "
            "nadpisy a tabulkami. Bezplatná OCR pro Windows a macOS, funguje offline."
        ),
        "image_alt": (
            "Unscan převádí naskenovanou stránku na upravitelný dokument Wordu nebo "
            "tabulku Excelu."
        ),
        "tagline": "Bezplatný offline převod skenů do Wordu a Excelu pro Windows a macOS",
    },
    "nav": {
        "label": "Hlavní nabídka",
        "features": "Funkce",
        "how": "Jak to funguje",
        "models": "Modely",
        "faq": "Dotazy",
        "download": "Stáhnout",
        "github": "GitHub",
        "language": "English",
        "language_hint": "This site in English",
    },
    "hero": {
        "title": "Převeďte sken, screenshot nebo PDF na Word a Excel, které se dají upravit",
        "lead": (
            "Unscan přečte text z obrázku nebo PDF přímo ve vašem počítači a vytvoří "
            "skutečný dokument Wordu nebo tabulku Excelu: nadpisy, seznamy a tabulky, které "
            "se chovají jako nadpisy, seznamy a tabulky. Soubory otevřete i v Dokumentech "
            "a Tabulkách Google."
        ),
        "download_windows": "Stáhnout pro Windows",
        "download_macos": "Stáhnout pro macOS",
        "also_windows": "Také pro Windows",
        "also_macos": "Také pro macOS",
        "source": "Zdrojový kód na GitHubu",
        "facts": [
            "Zdarma a open source (licence MIT)",
            "Funguje offline. Nic se nenahrává.",
            "Bez účtu, bez vodoznaku, bez limitu stran",
        ],
        "version": "Verze {v}",
        "downloads": "Staženo {n}×",
        "mobile": (
            "Unscan běží na počítačích s Windows a macOS. Pošlete si odkaz a stáhněte ho tam."
        ),
        "mobile_link": "Poslat si odkaz e-mailem",
        "mobile_subject": "Unscan: bezplatný převod skenů do Wordu a Excelu",
    },
    "demo": {
        "label": "Ukázka: naskenovaná stránka a dokument Wordu, který z ní vznikne",
        "scan": "Naskenovaná stránka",
        "word": "Dokument Wordu",
        "scan_alt": (
            "Naskenovaná stránka s nadpisem Jarní workshop: plán a rozpočet, krátkým "
            "odstavcem, seznamem o třech bodech a tabulkou se třemi položkami a cenami."
        ),
        "replay": "Přehrát znovu",
        "caption": (
            "Modré štítky ukazují, co vidí Word: skutečný nadpis, odstavec, seznam a tabulku. "
            "Upravujete to jako dokument, který jste napsali sami, a text se zalamuje. "
            "Tabulku můžete poslat do Excelu jako skutečnou tabulku."
        ),
        "tag_heading": "Nadpis 1",
        "tag_text": "Odstavec",
        "tag_list": "Seznam",
        "tag_table": "Tabulka",
    },
    "why": {
        "title": "Převedený soubor má smysl, jen když se dá upravit",
        "intro": (
            "Spousta bezplatných převodníků vám dá soubor, který vypadá správně a brání se, "
            "jakmile změníte slovo. Unscan je postavený na tom, co přichází po převodu: "
            "na práci s výsledkem."
        ),
        "items": [
            {
                "title": "Textová pole kazí úpravy",
                "text": (
                    "Odstavce jsou obyčejné odstavce, které se při psaní zalamují. Nadpisy "
                    "jsou skutečné nadpisy Wordu, takže funguje navigační podokno i obsah."
                ),
            },
            {
                "title": "Tabulky se rozpadají",
                "text": (
                    "Řádky, sloupce i sloučené buňky se složí do skutečné tabulky Wordu. "
                    "Pošlete tabulku raději do Excelu a čísla i data tam dorazí jako čísla "
                    "a data."
                ),
            },
            {
                "title": "Vaše soubory putují na cizí server",
                "text": (
                    "Online převodníky potřebují dokument nahrát. Unscan to nedělá "
                    "nikdy. Po jednorázovém stažení modelů funguje bez internetu."
                ),
            },
            {
                "title": "Mizí diakritika",
                "text": (
                    "Rozpoznávání funguje česky, anglicky, německy, francouzsky i italsky. "
                    "Česká diakritika byla priorita od prvního dne."
                ),
            },
        ],
    },
    "features": {
        "title": "Co dostanete",
        "items": [
            {
                "icon": "document",
                "title": "Skutečná struktura Wordu",
                "text": (
                    "Nadpisy, seznamy a tabulky jsou skutečné prvky Wordu. Obrázky zůstanou "
                    "obrázky. Žádná textová pole, žádné absolutní umístění."
                ),
            },
            {
                "icon": "locked",
                "title": "Soukromí od základu",
                "text": "Vaše dokumenty neopustí počítač. Bez účtu, bez telemetrie, bez reklam.",
            },
            {
                "icon": "paste",
                "title": "Vložte screenshot",
                "text": (
                    "Zkopírujte screenshot, v okně stiskněte `Ctrl+V` a převeďte. Soubor "
                    "můžete do okna i přetáhnout."
                ),
            },
            {
                "icon": "table",
                "title": "Word, Excel, LibreOffice",
                "text": (
                    "Dokument uložte jako Word nebo text OpenDocument, tabulky jako Excel "
                    "nebo tabulku OpenDocument, případně jako čistý text a Markdown pro "
                    "poznámky. Soubory otevřou také Dokumenty a Tabulky Google."
                ),
            },
            {
                "icon": "translate",
                "title": "Pět jazyků",
                "text": (
                    "Aplikace i rozpoznávání textu mluví česky, anglicky, německy, "
                    "francouzsky a italsky."
                ),
            },
            {
                "icon": "flash",
                "title": "Rychlé na běžném notebooku",
                "text": (
                    "Výchozí model přečte stránku asi za 3 až 15 sekund na procesoru "
                    "notebooku. Grafická karta není potřeba."
                ),
            },
            {
                "icon": "code",
                "title": "Open source",
                "text": (
                    "Licence MIT. Kód si můžete přečíst, sestavit, opravit i rozvětvit. "
                    "Vychází z knihovny [Docling](https://github.com/docling-project/docling)."
                ),
            },
            {
                "icon": "chip",
                "title": "Další modely, když chcete",
                "text": (
                    "Výchozí je Fast. Thorough je pro obtížné stránky. Nadšenci si mohou "
                    "přidat další z [katalogu modelů](@models)."
                ),
            },
        ],
    },
    "how": {
        "title": "Od screenshotu k Wordu nebo Excelu ve třech krocích",
        "steps": [
            {
                "title": "Přidejte soubor",
                "text": (
                    "Přetáhněte ho do okna, klikněte na Vybrat soubor, nebo vložte screenshot "
                    "pomocí `Ctrl+V` (na macOS `Cmd+V`). Funguje PNG, JPG, GIF, WEBP a PDF, "
                    "digitální i naskenované."
                ),
            },
            {
                "title": "Vyberte výstup",
                "text": "Zvolte Word, Excel, ODT, ODS, Text nebo Markdown a stiskněte Převést.",
            },
            {
                "title": "Otevřete výsledek",
                "text": (
                    "Uloží se vedle vašeho souboru a zobrazí se v náhledu. Otevřete ho ve "
                    "Wordu, Excelu nebo LibreOffice, nahrajte ho na Disk Google pro "
                    "Dokumenty nebo Tabulky Google, nebo přes Uložit také jako získáte "
                    "jiný formát."
                ),
            },
        ],
        "note_title": "První spuštění:",
        "note": ("Aplikace se zeptá, než stáhne model Fast (562 MB). Potom funguje offline."),
        "shots": "Okno aplikace",
        "shot_ready": "Soubor vybrán",
        "shot_done": "Výsledek",
        "alt_ready": "Unscan s vybranou naskenovanou stránkou a výstupem Word.",
        "alt_done": "Unscan ukazuje převedenou stránku: nadpis, text, seznam a tabulku.",
    },
    "use": {
        "title": "K čemu to lidé používají",
        "items": [
            {
                "title": "Screenshot do Wordu",
                "text": (
                    "Vystřihněte článek, snímek prezentace nebo tabulku z webu a získejte "
                    "text, který můžete citovat, upravovat a znovu použít."
                ),
            },
            {
                "title": "Naskenované PDF do Wordu",
                "text": (
                    "Z naskenovaného dopisu, smlouvy nebo skripta uděláte dokument, který "
                    "můžete upravit. Digitální PDF si ponechají přesný text."
                ),
            },
            {
                "title": "Obrázek tabulky do Excelu",
                "text": (
                    "Screenshot nebo sken tabulky se změní v tabulku Excelu, kde jsou čísla "
                    "opravdu čísla."
                ),
            },
            {
                "title": "Obrázek na text nebo Markdown",
                "text": "Vyberte text z obrázku, nebo ho uložte jako Markdown do svých poznámek.",
            },
        ],
    },
    "models": {
        "title": "Výchozí je rychlý model, důkladný je po ruce",
        "intro": (
            "Většina stránek nepotřebuje nic než výchozí model. Druhý model je tu pro "
            "vzácnou stránku, kde by mohl pomoci."
        ),
        "caption": "Dva vestavěné modely",
        "head": ["", "Fast (výchozí)", "Thorough (experimentální)"],
        "rows": [
            [
                "Vhodný pro",
                "Screenshoty, výstřižky, digitální a čistě naskenovaná PDF",
                "Obtížné stránky, když si Fast neporadí",
            ],
            ["Stažení", "562 MB", "asi 2,7 GB"],
            ["Čas na stránku", "asi 3 až 15 sekund", "minuty"],
            ["Paměť při převodu", "asi 1,4 GB", "asi 5 až 6 GB"],
        ],
        "note": (
            "Změřeno na notebooku s procesorem Ryzen 7 4800H bez grafické karty. Na našich "
            "testovacích stránkách byl Fast stejně přesný jako Thorough a 25 až 40krát "
            "rychlejší, takže začněte s modelem Fast."
        ),
        "more": "Chcete zkusit jiné modely? [Prohlédněte si katalog](@models).",
    },
    "privacy": {
        "title": "Open source a otevřeně o síti",
        "intro": "Tohle je úplný seznam situací, kdy Unscan používá internet:",
        "items": [
            "Když kliknete na Stáhnout, aby si vzal rozpoznávací model.",
            (
                "Když otevřete Přidat model, aby načetl seznam modelů z tohoto webu. Bez "
                "připojení použije kopii zabudovanou v aplikaci."
            ),
            (
                "Jen když to zapnete v Nastavení: kontrola nové verze na GitHubu. Ve "
                "výchozím stavu je vypnutá."
            ),
            "Jen dokud je otevřené okno Podpořit: formulář pro dar na Ko-fi.",
        ],
        "outro": (
            "Vaše dokumenty neopustí počítač, dočasné soubory se po každém převodu smažou "
            "a neexistuje žádná telemetrie ani hlášení pádů. Viz [licence a poděkování]"
            "(@licences) nebo [zdrojový kód]({repo})."
        ),
    },
    "cta": {
        "title": "Ať je váš další sken upravitelný",
        "text": "Zdarma pro Windows a macOS. Bez účtu, bez háčku.",
        "requirements_title": "Co potřebujete",
        "requirements": [
            "Windows 10 nebo 11 (64bitové), nebo Mac s čipem Apple (M1 a novější)",
            "Asi 2 GB volného místa na disku. Model Fast potřebuje při převodu asi 1,4 GB paměti",
            "Internet jednou, ke stažení rozpoznávacího modelu",
        ],
        "warning": (
            "První verze nejsou podepsané certifikátem, takže vás Windows SmartScreen nebo "
            "macOS mohou požádat o potvrzení instalace. [Proč?](#faq)"
        ),
        "support": "Líbí se vám? Autorovi můžete koupit kávu. Je to zcela dobrovolné.",
        "support_button": "Koupit kávu",
        "all_downloads": "Všechny verze na GitHubu",
    },
    "footer": {
        "product": "Produkt",
        "project": "Projekt",
        "about": "O tomto webu",
        "releases": "Verze ke stažení",
        "issues": "Nahlásit chybu",
        "licence": "Licence MIT",
        "licences": "Licence a poděkování",
        "models": "Katalog modelů",
        "home": "Úvod",
        "no_tracking": "Tento web nenastavuje cookies a nemá žádnou analytiku.",
        "disclaimer": (
            "Unscan je nezávislý open source projekt. Nesouvisí s IBM, Doclingem, "
            "Microsoftem, Googlem, The Document Foundation ani Applem a tyto firmy ho "
            "nedoporučují. Microsoft, Word "
            "a Excel jsou ochranné známky skupiny společností Microsoft. Dokumenty Google "
            "a Tabulky Google jsou ochranné známky společnosti Google LLC. LibreOffice je "
            "ochranná známka The Document Foundation. Vzhled webu "
            "vychází z designového systému IBM Carbon."
        ),
        "english_only": "anglicky",
    },
}
