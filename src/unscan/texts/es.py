"""Spanish interface texts."""

TEXTS: dict[str, str] = {
    "header.language": "Idioma de la aplicación",
    "header.settings": "Configuración",
    "main.title": "Convertir un documento",
    "main.subtitle": (
        "Convierte una imagen o un PDF en un archivo editable. La conversión se realiza en "
        "tu equipo."
    ),
    "step.file": "Archivo",
    "step.output": "Salida",
    "drop.title": "Arrastra aquí una imagen o un PDF",
    "drop.subtitle": "o pega una captura de pantalla con {paste}",
    "drop.choose": "Seleccionar archivo",
    "drop.formats": "PNG, JPG, GIF, WEBP o PDF",
    "drop.release": "Suelta el archivo en cualquier parte de la ventana",
    "file.remove": "Quitar archivo",
    "file.hint": "Arrastra otro archivo o pulsa × para quitar este.",
    "file.preview_alt": "Vista previa del archivo seleccionado",
    "file.pasted_name": "Captura de pantalla pegada",
    "model.label": "Modelo de reconocimiento",
    "model.hare.name": "Rápido",
    "model.hare.desc": (
        "Para capturas de pantalla, recortes web y PDF digitales. Suele tardar de 3 a 15 s "
        "por página."
    ),
    "model.turtle.name": "Minucioso (experimental)",
    "model.turtle.desc": (
        "Para escaneos difíciles. Tarda varios minutos por página y requiere descargar {size}."
    ),
    "model.tag_installed": "Instalado",
    "model.tag_download": "Pendiente de descarga",
    "model.help_installed": "Instalado · {size} · funciona sin conexión",
    "model.help_missing": "Disponible tras una descarga inicial de {size}.",
    "format.label": "Formato de salida",
    "format.docx": "Word",
    "format.xlsx": "Excel",
    "format.odt": "ODT",
    "format.ods": "ODS",
    "format.txt": "Texto",
    "format.md": "Markdown",
    "format.preview": "Vista previa",
    "format.help.docx": (
        "Los títulos, párrafos, listas y tablas se guardan como elementos editables de Word."
    ),
    "format.help.xlsx": "Cada tabla detectada se guarda en una hoja de cálculo independiente.",
    "format.help.odt": (
        "Documento de texto OpenDocument con títulos, listas y tablas editables. Se abre en "
        "LibreOffice, Documentos de Google y Word."
    ),
    "format.help.ods": (
        "Hoja de cálculo OpenDocument para LibreOffice, Hojas de cálculo de Google y Excel. "
        "Cada tabla va en su propia hoja."
    ),
    "format.help.txt": "Texto sin formato.",
    "format.help.md": "Texto que conserva la estructura de títulos, listas y tablas.",
    "format.help.preview": "No se guarda nada. Verás el resultado aquí y podrás guardarlo después.",
    "format.convert.docx": "Convertir a Word",
    "format.convert.xlsx": "Convertir a Excel",
    "format.convert.odt": "Convertir a ODT",
    "format.convert.ods": "Convertir a ODS",
    "format.convert.txt": "Convertir a texto",
    "format.convert.md": "Convertir a Markdown",
    "format.convert.preview": "Mostrar vista previa",
    "out.label": "Guardar en",
    "out.change": "Cambiar…",
    "out.name": "Nombre del archivo",
    "out.renamed": "Ese nombre ya existe. Se guardará como {name}.",
    "footer.need_file": "Selecciona un archivo para empezar.",
    "footer.local": "La conversión se realiza en este equipo.",
    "convert.retry": "Reintentar",
    "busy.label": "Convirtiendo",
    "busy.title": "Leyendo el documento…",
    "busy.loading_models": "Cargando los modelos por primera vez…",
    "busy.stage": "Reconociendo texto y tablas…",
    "busy.page": "Página {current} de {total}",
    "busy.cancel": "Cancelar",
    "busy.aria": "Conversión de documentos",
    "busy.refused": "Espera a que termine la conversión en curso.",
    "done.title": "Listo en {seconds} s",
    "done.saved": "Guardado como {path}",
    "done.not_saved": "El documento se leyó y está pendiente de guardar.",
    "done.show_in_folder": "Mostrar en la carpeta",
    "done.preview": "Vista previa del documento",
    "done.copy": "Copiar texto",
    "done.copied": "Texto copiado al portapapeles.",
    "done.new": "Nuevo documento",
    "done.save_more": "Guardar también como…",
    "done.more_formats": "Más formatos",
    "done.open": "Abrir archivo",
    "done.save_word": "Guardar como Word",
    "done.saved_as": "Guardado como {name}",
    "done.empty": "No se encontró texto en el documento.",
    "result.no_tables": "No se encontraron tablas. Elige Word para guardar el documento.",
    "error.convert_title": "No se pudo convertir el archivo",
    "error.unsupported": "Este tipo de archivo no es compatible. Usa PNG, JPG, GIF, WEBP o PDF.",
    "error.unreadable": (
        "No se pudo leer el archivo. Intenta abrirlo o selecciona otra imagen u otro PDF."
    ),
    "error.clipboard_empty": (
        "El portapapeles no contiene una imagen. Copia primero una captura de pantalla."
    ),
    "error.models_missing": "Descarga los modelos necesarios antes de convertir.",
    "error.needs_fast": (
        "Este lector de texto funciona junto con el modelo Rápido. Primero descarga Rápido en "
        "Configuración."
    ),
    "error.generic": (
        "No se pudo completar la conversión. Puedes copiar los detalles para informar del problema."
    ),
    "error.save_failed": (
        "No se pudo guardar el archivo. Ciérralo si está abierto en otra aplicación y vuelve "
        "a intentarlo."
    ),
    "error.cell_too_long": (
        "Una celda supera el límite de Excel de 32 767 caracteres. Guarda el documento en Word."
    ),
    "error.open_failed": (
        "No se pudo abrir el archivo. Intenta abrirlo desde la carpeta donde se guardó."
    ),
    "error.copy_details": "Copiar detalles",
    "error.copied": "Detalles copiados al portapapeles.",
    "settings.title": "Configuración",
    "settings.save_failed": "No se pudo guardar el ajuste. Vuelve a intentarlo.",
    "settings.close": "Cerrar configuración",
    "settings.models": "Modelos",
    "settings.installed": "Instalado · {size}",
    "settings.missing": "Pendiente de descarga · {size}",
    "settings.delete": "Eliminar",
    "settings.download": "Descargar",
    "settings.path": "Los modelos se guardan en {path}",
    "settings.appearance": "Apariencia",
    "settings.theme_system": "Usar tema del sistema",
    "settings.theme_light": "Claro",
    "settings.theme_dark": "Oscuro",
    "settings.updates": "Actualizaciones",
    "settings.auto_update": "Buscar nuevas versiones automáticamente",
    "settings.auto_update_note": (
        "La aplicación consulta GitHub Releases. Tus documentos se quedan en el equipo."
    ),
    "settings.online_catalog": "Cargar la lista de modelos más reciente desde el sitio web",
    "settings.online_catalog_note": (
        "Muestra «Añadir un modelo…» en «Modelos», con la lista del sitio web del proyecto. Si "
        "desactivas esta opción, la aplicación solo ofrece sus dos modelos predeterminados."
    ),
    "settings.add_model": "Añadir un modelo…",
    "settings.edit_model": "Editar",
    "settings.support": "Apoyar el proyecto",
    "settings.support_note": "Puedes apoyar el desarrollo de UNscan invitando a un café.",
    "settings.support_button": "Apoyar el proyecto",
    "settings.version": "Versión {version} · Licencia MIT",
    "settings.licenses": "Licencias de modelos y bibliotecas",
    "catalog.title": "Añadir un modelo",
    "catalog.intro": (
        "Modelos opcionales de Docling. En un portátil, algunos pueden tardar varios "
        "minutos por página."
    ),
    "catalog.loading": "Cargando la lista…",
    "catalog.failed": (
        "No se pudo cargar la lista de modelos del sitio web del proyecto. Comprueba tu conexión "
        "a Internet."
    ),
    "catalog.source_site": "Lista del sitio web del proyecto",
    "catalog.fit_quick": "Rápido en un portátil: segundos por página",
    "catalog.fit_light": "Varios minutos por página en un portátil",
    "catalog.fit_slow": "Muy lento sin tarjeta gráfica",
    "catalog.fit_heavy": "Requiere una tarjeta gráfica potente",
    "catalog.reason_newer_app": "Requiere una versión más reciente de la aplicación",
    "catalog.reason_server": "Requiere un servidor propio",
    "catalog.reason_own_code": "Ejecuta código propio y está bloqueado",
    "catalog.reason_apple_only": "Solo para Mac con chip de Apple",
    "catalog.reason_needs_fast": "Requiere descargar antes el modelo Rápido",
    "catalog.installed": "Instalado",
    "catalog.license": "Licencia: {license}",
    "edit.title": "Nombre e imagen",
    "edit.name": "Nombre",
    "edit.icon": "Imagen",
    "edit.save": "Guardar",
    "edit.reset": "Restaurar valores predeterminados",
    "support.title": "Apoyar el proyecto en Ko-fi",
    "support.frame": "Página de apoyo en Ko-fi",
    "support.privacy": (
        "La conexión con Ko-fi solo se abre mientras se muestra esta ventana. Tus documentos "
        "se quedan en el equipo."
    ),
    "support.browser": "Abrir en el navegador",
    "models.label": "Modelo «{name}»",
    "models.confirm_title": "Descargar un modelo de reconocimiento",
    "models.body": (
        "UNscan necesita una descarga inicial de unos {size}. El modelo se guarda en {path}. "
        "Después podrás convertir archivos sin conexión en este equipo."
    ),
    "models.download": "Descargar",
    "models.not_now": "Ahora no",
    "models.downloading": "Descargando el modelo…",
    "models.progress": "Descargando… {percent} %",
    "models.progress_unknown": "Descargando…",
    "models.of_size": "de {size}",
    "models.cancel": "Cancelar",
    "models.retry": "Reintentar",
    "models.failed": (
        "No se pudo completar la descarga. Comprueba la conexión a Internet y vuelve a intentarlo."
    ),
    "models.done": "El modelo ya está listo.",
    "models.delete_title": "¿Eliminar el modelo «{name}»?",
    "models.delete_body": (
        "El modelo se eliminará de este equipo. Puedes volver a descargarlo cuando lo necesites."
    ),
    "models.delete_fast_note": (
        "Estos modelos también lo usan y no funcionarán hasta que vuelvas a descargarlo: {names}."
    ),
    "models.deleted": "Se eliminó el modelo.",
    "models.busy": "Espera a que termine la conversión o la descarga para cambiar el modelo.",
    "update.available": "Ya está disponible la versión {version}.",
    "update.open": "Abrir página de descarga",
    "update.latest": "Ya tienes la última versión.",
    "update.failed": "No se pudo buscar una nueva versión. Comprueba la conexión a Internet.",
    "licenses.title": "Licencias de modelos y bibliotecas",
    "licenses.full_text": "Texto completo de la licencia",
    "dialog.close": "Cerrar",
}
