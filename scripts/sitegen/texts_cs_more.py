"""More Czech texts of the website: FAQ, licences page, catalogue page, 404 page."""

TEXTS: dict[str, object] = {
    "faq": {
        "title": "Na co se lidé ptají",
        "items": [
            {
                "q": "Je Unscan opravdu zdarma?",
                "a": (
                    "Ano. Je to open source s licencí MIT, bez reklam, bez vodoznaku, bez "
                    "registrace a bez limitu stran. Pokud vám ušetří čas, můžete autorovi "
                    "koupit kávu na Ko-fi, ale nic v aplikaci na tom nezávisí."
                ),
            },
            {
                "q": "Nahrávají se mé dokumenty někam na internet?",
                "a": (
                    "Ne. Rozpoznávání běží ve vašem počítači a po stažení modelů aplikace "
                    "funguje offline. [Úplný seznam](#privacy) těch několika situací, kdy "
                    "používá internet, najdete výše."
                ),
            },
            {
                "q": "Na kterých počítačích funguje?",
                "a": (
                    "Na Windows 10 a 11 (64bitových) a na Macích s čipem Apple (M1 a "
                    "novější). Macy s Intelem, Linux a telefony zatím nejsou podporované."
                ),
            },
            {
                "q": "Převede naskenované PDF na upravitelný Word?",
                "a": (
                    "Ano. Čte digitální i naskenovaná PDF. Naskenované stránky vždy projdou "
                    "rozpoznáváním textu a digitální PDF si ponechají přesný text."
                ),
            },
            {
                "q": "Udělá z obrázku tabulky soubor Excelu?",
                "a": (
                    "Ano. Zvolte Excel a každá tabulka z obrázku nebo PDF se stane vlastním "
                    "listem. Čísla a data se zapíšou jako čísla a data, sloučené buňky zůstanou "
                    "sloučené a kódy s úvodními nulami zůstanou textem. Stránka bez tabulek "
                    "nemá co do tabulky vložit a aplikace vám to řekne."
                ),
            },
            {
                "q": "Funguje to s Dokumenty a Tabulkami Google?",
                "a": (
                    "Přes soubory ano. Unscan ukládá běžné soubory Wordu (.docx), "
                    "Excelu (.xlsx) a OpenDocument (.odt, .ods) a Dokumenty i Tabulky Google "
                    "je otevřou: nahrajte soubor na Disk Google a otevřete ho tam. Přímý "
                    "export do vlastních formátů Googlu aplikace nemá, protože by potřeboval "
                    "účet Google a nahrávání z aplikace, a vaše dokumenty zůstávají "
                    "v počítači."
                ),
            },
            {
                "q": "Dá se to používat s LibreOffice?",
                "a": (
                    "Ano. Zvolte ODT pro textový dokument nebo ODS pro tabulky, tedy "
                    "domácí formáty LibreOffice Writer a Calc. Výsledek má stejné skutečné "
                    "nadpisy, seznamy a tabulky jako soubor Wordu. LibreOffice otevře i "
                    "soubory Wordu a Excelu."
                ),
            },
            {
                "q": "Čím se liší od OCR zabudovaného ve Windows, macOS nebo Office?",
                "a": (
                    "Vestavěné nástroje se hodí ke zkopírování pár řádků textu. Unscan "
                    "zachová strukturu, takže nadpisy, seznamy a tabulky přijdou do Wordu "
                    "jako skutečné nadpisy, seznamy a tabulky."
                ),
            },
            {
                "q": "Zvládá češtinu a další diakritiku?",
                "a": (
                    "Ano. Podporuje češtinu, angličtinu, němčinu, francouzštinu a italštinu "
                    "a česká diakritika byla priorita od začátku. Jako u každého OCR si "
                    "výsledek před odesláním jednou přečtěte."
                ),
            },
            {
                "q": "Jak je přesný?",
                "a": (
                    "U čistých screenshotů a skenů čte text i tabulky spolehlivě. Rozmazané "
                    "fotky z telefonu, razítka a ručně psaný text jsou těžší a žádné OCR "
                    "není dokonalé, proto důležité dokumenty zkontrolujte. Na obtížné "
                    "stránce můžete zkusit model Thorough, ale je experimentální a pomalý."
                ),
            },
            {
                "q": "Proč mě Windows nebo macOS při instalaci varují?",
                "a": (
                    "První verze zatím nejsou podepsané certifikátem. Windows SmartScreen "
                    "může zobrazit varování (zvolte Další informace a pak Přesto spustit) "
                    "a macOS může chtít, abyste aplikaci povolili v Nastavení systému, "
                    "Soukromí a zabezpečení. Instalátory sestavuje z veřejného zdrojového "
                    "kódu GitHub Actions a podepisování je v plánu."
                ),
            },
            {
                "q": "Proč je aplikace tak velká?",
                "a": (
                    "Nese si vlastní engine pro rozpoznávání textu, takže nainstalovaná "
                    "zabírá asi 1,1 GB. Rozpoznávací model (562 MB) se stahuje zvlášť a "
                    "při prvním spuštění ho schvalujete vy."
                ),
            },
            {
                "q": "Aktualizuje se sama?",
                "a": (
                    "Nikdy si nic sama nenainstaluje. Volitelné nastavení, ve výchozím stavu "
                    "vypnuté, zkontroluje na GitHubu novou verzi a ukáže vám odkaz."
                ),
            },
            {
                "q": "Má něco společného s Doclingem nebo IBM?",
                "a": (
                    "Ne. Je to nezávislý projekt postavený na open source knihovně Docling "
                    "a vzhled vychází z designového systému IBM Carbon."
                ),
            },
            {
                "q": "Kam nahlásím chybu nebo pošlu nápad?",
                "a": "Založte issue na [GitHubu]({repo}/issues). Pull requesty jsou vítané.",
            },
        ],
    },
    "licences": {
        "title": "Licence a poděkování",
        "meta_title": "Licence a poděkování | Unscan",
        "meta_description": (
            "Unscan je pod licencí MIT a staví na open source knihovnách a modelech. "
            "Podívejte se na každou součást, co dělá a pod jakou licencí je vydaná."
        ),
        "breadcrumb": "Licence a poděkování",
        "intro": (
            "Unscan je vydaný pod [licencí MIT]({repo}/blob/main/LICENSE). Stojí na "
            "práci jiných. Tahle stránka vypisuje hlavní součásti, co která dělá a pod "
            "jakou licencí je zveřejněná. Přesné podmínky používané verze najdete na "
            "stránce každého projektu."
        ),
        "head": ["Součást", "Co tu dělá", "Licence"],
        "groups": ["Software", "Modely", "Vzhled a obrázky"],
        "full": (
            "Úplná znění licencí jsou v souboru [NOTICE.md]({repo}/blob/main/src/unscan/"
            "assets/NOTICE.md) v repozitáři. Katalog dalších modelů uvádí licenci každého "
            "modelu na [své stránce](@models)."
        ),
        "rows": [
            [
                ["Unscan", "{repo}", "Samotná aplikace", "MIT"],
                [
                    "Docling",
                    "https://github.com/docling-project/docling",
                    "Čte dokumenty a skládá jejich strukturu",
                    "MIT",
                ],
                [
                    "RapidOCR",
                    "https://github.com/RapidAI/RapidOCR",
                    "Rozpoznávání textu modelu Fast (modely PaddleOCR)",
                    "Apache-2.0",
                ],
                [
                    "PyTorch",
                    "https://pytorch.org/",
                    "Spouští modely rozvržení a tabulek",
                    "BSD-3-Clause a další",
                ],
                [
                    "pywebview",
                    "https://pywebview.flowrl.com/",
                    "Zobrazuje okno aplikace",
                    "BSD-3-Clause",
                ],
                [
                    "python-docx",
                    "https://github.com/python-openxml/python-docx",
                    "Zapisuje soubory Wordu",
                    "MIT",
                ],
                [
                    "openpyxl",
                    "https://openpyxl.readthedocs.io/",
                    "Zapisuje soubory Excelu",
                    "MIT",
                ],
                ["Pillow", "https://python-pillow.org/", "Čte a zapisuje obrázky", "MIT-CMU"],
                [
                    "PyInstaller",
                    "https://pyinstaller.org/",
                    "Balí aplikaci do instalátoru",
                    "GPL-2.0 s výjimkou pro bootloader",
                ],
            ],
            [
                [
                    "Model rozvržení Docling (Heron)",
                    "https://huggingface.co/docling-project/docling-layout-heron",
                    "Najde nadpisy, odstavce, seznamy, tabulky a obrázky",
                    "Apache-2.0",
                ],
                [
                    "TableFormer",
                    "https://huggingface.co/docling-project/docling-models",
                    "Složí řádky, sloupce a sloučené buňky tabulek",
                    "CDLA-Permissive-2.0",
                ],
                [
                    "GLM-OCR",
                    "https://huggingface.co/zai-org/GLM-OCR",
                    "Model Thorough (volitelné stažení)",
                    "MIT",
                ],
            ],
            [
                [
                    "IBM Plex",
                    "https://github.com/IBM/plex",
                    "Písmo aplikace i tohoto webu",
                    "SIL Open Font License 1.1",
                ],
                [
                    "IBM Carbon",
                    "https://carbondesignsystem.com/",
                    "Designový systém, z nějž vzhled vychází; ikony jsou ikony Carbon",
                    "Apache-2.0",
                ],
                [
                    "Noto Emoji",
                    "https://github.com/googlefonts/noto-emoji",
                    "Obrázky zajíce, želvy a kávy",
                    "Apache-2.0",
                ],
            ],
        ],
    },
    "notfound": {
        "title": "Stránka nenalezena",
        "text": "Tahle stránka neexistuje. Na úvodní stránce si můžete stáhnout Unscan.",
        "home": "Na úvodní stránku",
        "czech": "English version",
    },
}
