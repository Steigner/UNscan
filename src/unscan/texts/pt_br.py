"""Brazilian Portuguese interface texts."""

TEXTS: dict[str, str] = {
    "header.language": "Idioma do aplicativo",
    "header.settings": "Configurações",
    "main.title": "Converter um documento",
    "main.subtitle": (
        "Converta imagens, PDFs e páginas da web em um arquivo editável. A conversão acontece no "
        "seu computador."
    ),
    "step.file": "Arquivos e links",
    "step.output": "Saída",
    "drop.title": "Arraste imagens ou PDFs para cá",
    "drop.subtitle": "ou cole uma captura de tela ou um link com {paste}",
    "drop.choose": "Selecionar arquivos",
    "drop.formats": "PNG, JPG, GIF, WEBP ou PDF · ou um link para uma página da web",
    "drop.release": "Solte os arquivos em qualquer lugar da janela",
    "file.preview_alt": "Prévia do arquivo selecionado",
    "file.pasted_name": "Captura de tela colada",
    "link.placeholder": "https://…",
    "link.label": "Link para uma página da web, uma imagem ou um PDF",
    "link.add": "Adicionar",
    "link.help": "Cole um ou mais links: uma página da web, uma imagem ou um PDF.",
    "browser.open": "Abrir no navegador do UNscan",
    "browser.need_link": "Primeiro cole o endereço da página no campo do link.",
    "browser.already_open": "A janela do navegador já está aberta.",
    "browser.failed": "Não foi possível abrir a janela do navegador.",
    "browser.added": "Páginas adicionadas pelo navegador: {count}",
    "browser.captured": "Página do navegador",
    "browser.signins": "Logins em sites",
    "browser.signins_note": (
        "Nos sites abertos no navegador do UNscan, você continua conectado neste computador."
    ),
    "browser.signins_empty": "Nenhum site foi aberto no navegador do UNscan ainda.",
    "browser.signout": "Sair",
    "browser.forget_failed": (
        "Não foi possível sair. Feche a janela do navegador e tente novamente."
    ),
    "web.title": "Navegador do UNscan",
    "web.back": "Voltar",
    "web.reload": "Recarregar",
    "web.address": "Endereço da página",
    "web.capture": "Capturar página",
    "web.reading": "Lendo a página…",
    "web.preview": "É isto que o UNscan vai ler",
    "web.preview_note": (
        "A página inteira, sem partes ocultas nem menus flutuantes. Abra antes as seções "
        "recolhidas."
    ),
    "web.add": "Adicionar ao UNscan",
    "web.cancel": "Voltar à página",
    "web.added": "Adicionado ao UNscan: {count}",
    "web.empty": "Não há nada para ler nesta página.",
    "web.failed": "Não foi possível ler a página.",
    "web.hide": "Ocultar esta barra",
    "web.leave": "Voltar ao UNscan",
    "sources.list": "Entradas",
    "sources.add_files": "Adicionar arquivos",
    "sources.remove": "Remover {name}",
    "sources.up": "Mover {name} para cima",
    "sources.down": "Mover {name} para baixo",
    "sources.combined": "Entradas: {count} → combinadas em um único arquivo, nesta ordem",
    "sources.skipped": (
        "Itens ignorados: {count} (incompatíveis, duplicados ou que não são um link)."
    ),
    "sources.too_many": "É possível combinar no máximo {max} entradas.",
    "model.label": "Modelo de reconhecimento",
    "model.hare.name": "Rápido",
    "model.hare.desc": (
        "Para capturas de tela, recortes da web e PDFs digitais. Geralmente leva de 3 a 15 s "
        "por página."
    ),
    "model.turtle.name": "Detalhado (experimental)",
    "model.turtle.desc": (
        "Para digitalizações difíceis. Leva alguns minutos por página e exige um download de "
        "{size}."
    ),
    "model.tag_installed": "Instalado",
    "model.tag_download": "Pendente de download",
    "model.help_installed": "Instalado · {size} · funciona offline",
    "model.help_missing": "Disponível após um download inicial de {size}.",
    "format.label": "Formato de saída",
    "format.docx": "Word",
    "format.xlsx": "Excel",
    "format.odt": "ODT",
    "format.ods": "ODS",
    "format.txt": "Texto",
    "format.md": "Markdown",
    "format.preview": "Prévia",
    "format.help.docx": (
        "Títulos, parágrafos, listas e tabelas são salvos como elementos editáveis do Word."
    ),
    "format.help.xlsx": "Cada tabela encontrada é salva em uma aba da planilha.",
    "format.help.odt": (
        "Texto OpenDocument com títulos, listas e tabelas editáveis. Abre no LibreOffice, no "
        "Documentos Google e no Word."
    ),
    "format.help.ods": (
        "Planilha OpenDocument para LibreOffice, Planilhas Google e Excel. Cada tabela fica "
        "em uma aba."
    ),
    "format.help.txt": "Texto simples, sem formatação.",
    "format.help.md": "Texto que mantém a estrutura de títulos, listas e tabelas.",
    "format.help.preview": "Nada é salvo. Você vê o resultado aqui e pode salvá-lo depois.",
    "format.convert.docx": "Converter para Word",
    "format.convert.xlsx": "Converter para Excel",
    "format.convert.odt": "Converter para ODT",
    "format.convert.ods": "Converter para ODS",
    "format.convert.txt": "Converter para texto",
    "format.convert.md": "Converter para Markdown",
    "format.convert.preview": "Mostrar prévia",
    "out.label": "Salvar em",
    "out.change": "Alterar…",
    "out.name": "Nome do arquivo",
    "out.renamed": "Esse nome já existe. O arquivo será salvo como {name}.",
    "footer.need_file": "Adicione primeiro um arquivo ou um link.",
    "footer.local": "A conversão acontece neste computador.",
    "convert.retry": "Tentar novamente",
    "busy.label": "Convertendo",
    "busy.title": "Lendo o documento…",
    "busy.loading_models": "Carregando os modelos pela primeira vez…",
    "busy.stage": "Reconhecendo textos e tabelas…",
    "busy.page": "Página {current} de {total}",
    "busy.source": "Entrada {current} de {total}",
    "busy.inputs": "Entradas: {count}",
    "busy.downloading": "Baixando o link…",
    "busy.cancel": "Cancelar",
    "busy.aria": "Conversão de documento",
    "busy.refused": "Aguarde a conclusão da conversão atual.",
    "done.title": "Concluído em {seconds} s",
    "done.saved": "Salvo como {path}",
    "done.not_saved": "O documento já foi lido e ainda precisa ser salvo.",
    "done.show_in_folder": "Mostrar na pasta",
    "done.preview": "Prévia do documento",
    "done.copy": "Copiar texto",
    "done.copied": "Texto copiado para a área de transferência.",
    "done.new": "Novo documento",
    "done.save_more": "Salvar também como…",
    "done.more_formats": "Mais formatos",
    "done.open": "Abrir arquivo",
    "done.save_word": "Salvar como Word",
    "done.saved_as": "Salvo como {name}",
    "done.empty": "Nenhum texto foi encontrado no documento.",
    "result.no_tables": "Nenhuma tabela foi encontrada. Escolha Word para salvar o documento.",
    "error.convert_title": "Não foi possível converter o arquivo",
    "error.unsupported": "Formato incompatível. Use PNG, JPG, GIF, WEBP ou PDF.",
    "error.unreadable": (
        "Não foi possível ler o arquivo. Tente abri-lo ou selecione outra imagem ou PDF."
    ),
    "error.clipboard_empty": (
        "A área de transferência não contém imagens. Copie uma captura de tela primeiro."
    ),
    "error.link_invalid": (
        "Isso não é um endereço da web. Um link precisa começar com http:// ou https://."
    ),
    "error.link_failed": (
        "Não foi possível baixar o link. Verifique o endereço e sua conexão com a internet."
    ),
    "error.link_too_big": "O arquivo do link é grande demais para ser baixado.",
    "error.link_unsupported": "Este link não leva a uma página da web, a uma imagem nem a um PDF.",
    "error.link_refused": (
        "O site não permitiu que o UNscan baixasse a página. Ele bloqueia downloads "
        "automáticos ou pede seu consentimento primeiro. Abra o link no navegador, "
        "salve a página como PDF e converta esse arquivo."
    ),
    "error.link_empty": (
        "Esta página não tem texto que o UNscan consiga ler. Talvez exija login ou só "
        "mostre o texto com JavaScript. Abra-a no navegador do UNscan."
    ),
    "error.in_source": "Entrada {number}: {name}",
    "error.models_missing": "Baixe os modelos necessários antes de converter.",
    "error.option_missing": (
        "Está faltando uma opção escolhida para o modelo Rápido. Escolha outra em Configurações ou"
        " baixe-a novamente."
    ),
    "error.generic": (
        "Não foi possível concluir a conversão. Você pode copiar os detalhes para relatar o "
        "problema."
    ),
    "error.save_failed": (
        "Não foi possível salvar o arquivo. Feche-o se estiver aberto em outro programa e "
        "tente novamente."
    ),
    "error.cell_too_long": (
        "Uma célula excede o limite de 32.767 caracteres do Excel. Salve o documento em Word."
    ),
    "error.open_failed": (
        "Não foi possível abrir o arquivo. Tente abri-lo pela pasta onde foi salvo."
    ),
    "error.copy_details": "Copiar detalhes",
    "error.copied": "Detalhes copiados para a área de transferência.",
    "settings.title": "Configurações",
    "settings.save_failed": "Não foi possível salvar a configuração. Tente novamente.",
    "settings.close": "Fechar configurações",
    "settings.models": "Modelos",
    "settings.installed": "Instalado · {size}",
    "settings.missing": "Pendente de download · {size}",
    "settings.delete": "Excluir",
    "settings.download": "Baixar",
    "settings.path": "Os modelos ficam em {path}",
    "settings.appearance": "Aparência",
    "settings.theme_system": "Usar tema do sistema",
    "settings.theme_light": "Claro",
    "settings.theme_dark": "Escuro",
    "settings.updates": "Atualizações",
    "settings.auto_update": "Buscar novas versões automaticamente",
    "settings.auto_update_note": (
        "O aplicativo consulta o GitHub Releases. Seus documentos ficam no computador."
    ),
    "settings.online_catalog": "Carregar a lista de modelos mais recente do site",
    "settings.online_catalog_note": (
        "Mostra “Adicionar modelo…” em “Modelos”, com a lista do site do projeto. Com a opção "
        "desativada, o aplicativo oferece apenas seus dois modelos padrão."
    ),
    "settings.add_model": "Adicionar modelo…",
    "settings.edit_model": "Editar",
    "settings.fast_options": "Opções",
    "settings.support": "Apoiar o projeto",
    "settings.support_note": "Você pode apoiar o desenvolvimento do UNscan com um café.",
    "settings.support_button": "Apoiar o projeto",
    "settings.version": "Versão {version} · Licença MIT",
    "settings.licenses": "Licenças de modelos e bibliotecas",
    "catalog.title": "Adicionar modelo",
    "catalog.intro": (
        "Modelos opcionais do Docling. Em um notebook, cada página pode levar alguns minutos."
    ),
    "catalog.loading": "Carregando a lista…",
    "catalog.failed": (
        "Não foi possível carregar a lista de modelos do site do projeto. Verifique sua conexão "
        "com a internet."
    ),
    "catalog.source_site": "Lista do site do projeto",
    "catalog.fit_light": "Alguns minutos por página em um notebook",
    "catalog.fit_slow": "Muito lento sem placa de vídeo",
    "catalog.fit_heavy": "Requer placa de vídeo potente",
    "catalog.reason_newer_app": "Requer uma versão mais recente do aplicativo",
    "catalog.reason_server": "Requer um servidor próprio",
    "catalog.reason_own_code": "Executa código próprio e está bloqueado",
    "catalog.reason_apple_only": "Somente para Mac com chip da Apple",
    "catalog.installed": "Instalado",
    "catalog.license": "Licença: {license}",
    "edit.title": "Nome e imagem",
    "edit.name": "Nome",
    "edit.icon": "Imagem",
    "edit.save": "Salvar",
    "edit.reset": "Restaurar padrão",
    "support.title": "Apoiar o projeto no Ko-fi",
    "support.frame": "Página de apoio no Ko-fi",
    "support.privacy": (
        "A conexão com o Ko-fi só acontece enquanto esta janela está aberta. Seus documentos "
        "ficam no computador."
    ),
    "support.browser": "Abrir no navegador",
    "models.label": "Modelo “{name}”",
    "models.confirm_title": "Baixar um modelo de reconhecimento",
    "models.body": (
        "O UNscan precisa baixar cerca de {size} uma única vez. O modelo será salvo em "
        "{path}. Depois, você poderá converter arquivos offline neste computador."
    ),
    "models.download": "Baixar",
    "models.not_now": "Agora não",
    "models.downloading": "Baixando o modelo…",
    "models.progress": "Baixando… {percent}%",
    "models.progress_unknown": "Baixando…",
    "models.of_size": "de {size}",
    "models.cancel": "Cancelar",
    "models.retry": "Tentar novamente",
    "models.failed": "O download falhou. Confira sua conexão com a internet e tente novamente.",
    "models.done": "O modelo está pronto.",
    "models.delete_title": "Excluir o modelo “{name}”?",
    "models.delete_body": (
        "O modelo será removido deste computador. Você pode baixá-lo novamente quando precisar."
    ),
    "models.deleted": "O modelo foi excluído.",
    "models.busy": "Aguarde a conclusão da conversão ou do download para trocar de modelo.",
    "fast.intro": (
        "O modelo Rápido lê uma página em várias etapas. Aqui você pode mudar algumas delas. As "
        "partes extras são baixadas uma vez e depois funcionam offline."
    ),
    "fast.reader": "Leitor de texto",
    "fast.tables": "Tabelas",
    "fast.formulas": "Fórmulas e código",
    "fast.reader_small": "Padrão",
    "fast.reader_small_note": "RapidOCR, parte do modelo Rápido.",
    "fast.reader_medium": "RapidOCR maior",
    "fast.reader_medium_note": (
        "A versão maior do leitor padrão. Nos nossos testes, ela leu quase tão bem, só um pouco "
        "mais devagar, sem ganho claro."
    ),
    "fast.reader_easyocr": "EasyOCR",
    "fast.reader_easyocr_note": (
        "Um leitor de texto mais antigo, que trabalha com uma escrita por vez. Nos nossos testes, "
        "ele foi cerca de duas vezes mais lento, perdeu travessões no texto e deixou algumas "
        "células de tabela em branco. Está disponível para comparação."
    ),
    "fast.reader_vision": "Reconhecimento de texto do macOS",
    "fast.reader_vision_note": (
        "O reconhecimento de texto da Apple que vem no macOS. Nada para baixar."
    ),
    "fast.tables_accurate": "Preciso",
    "fast.tables_accurate_note": "Lê com cuidado a estrutura de cada tabela.",
    "fast.tables_fast": "Mais rápido",
    "fast.tables_fast_note": (
        "Cerca de duas vezes mais rápido. Nos nossos testes, leu uma tabela igualmente bem, mas "
        "colocou células no lugar errado em outras duas tabelas."
    ),
    "fast.formulas_off": "Desligado",
    "fast.formulas_off_note": (
        "As fórmulas ficam como texto, do jeito que o leitor de texto as viu."
    ),
    "fast.formulas_on": "Ler fórmulas e código",
    "fast.formulas_on_note": (
        "Outro modelo lê as fórmulas, que os documentos Word e ODT depois mostram como equações de"
        " verdade, e mantém o layout do código. No nosso teste, ele acrescentou cerca de 15 s por "
        "página."
    ),
    "fast.downloaded": "Baixado · {size}",
    "fast.to_download": "Baixar · {size}",
    "fast.delete": "Excluir {name}",
    "fast.summary": "Opções: {options}.",
    "fast.summary_tables": "tabelas mais rápidas",
    "fast.summary_formulas": "fórmulas e código",
    "fast.delete_also": "As opções baixadas dele também são excluídas.",
    "update.available": "A versão {version} está disponível.",
    "update.open": "Abrir página de download",
    "update.latest": "Você já está usando a versão mais recente.",
    "update.failed": "Não foi possível buscar uma nova versão. Confira sua conexão com a internet.",
    "licenses.title": "Licenças de modelos e bibliotecas",
    "licenses.full_text": "Texto completo da licença",
    "dialog.close": "Fechar",
}
