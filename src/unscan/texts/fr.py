"""French interface texts."""

TEXTS: dict[str, str] = {
    "header.language": "Langue de l’application",
    "header.settings": "Paramètres",
    "main.title": "Convertir un document",
    "main.subtitle": (
        "Convertissez une image ou un PDF en fichier modifiable. La conversion se fait sur "
        "votre ordinateur."
    ),
    "step.file": "Fichier",
    "step.output": "Sortie",
    "drop.title": "Déposez ici une image ou un PDF",
    "drop.subtitle": "ou collez une capture d’écran avec {paste}",
    "drop.choose": "Choisir un fichier",
    "drop.formats": "PNG, JPG, GIF, WEBP ou PDF",
    "drop.release": "Déposez le fichier n’importe où dans la fenêtre",
    "file.remove": "Retirer le fichier",
    "file.hint": "Un autre fichier ? Déposez-le ici ou cliquez sur ×.",
    "file.preview_alt": "Aperçu du fichier sélectionné",
    "file.pasted_name": "Capture d’écran collée",
    "model.label": "Modèle de reconnaissance",
    "model.hare.name": "Rapide",
    "model.hare.desc": (
        "Captures d’écran, extraits du web et PDF numériques. En général 3–15 s par page."
    ),
    "model.turtle.name": "Approfondi (expérimental)",
    "model.turtle.desc": (
        "Modèle plus lent pour les scans difficiles. Des minutes par page, {size} à télécharger."
    ),
    "model.tag_installed": "Installé",
    "model.tag_download": "À télécharger",
    "model.help_installed": "Installé · {size} · fonctionne hors ligne",
    "model.help_missing": "Non installé. {size} seront téléchargés avant la première utilisation.",
    "format.label": "Format de sortie",
    "format.docx": "Word",
    "format.xlsx": "Excel",
    "format.odt": "ODT",
    "format.ods": "ODS",
    "format.txt": "Texte",
    "format.md": "Markdown",
    "format.preview": "Aperçu",
    "format.help.docx": (
        "Titres, paragraphes, listes et tableaux deviennent de vrais éléments Word, "
        "pas des zones de texte."
    ),
    "format.help.xlsx": (
        "Chaque tableau trouvé est enregistré sur sa propre feuille. Idéal pour les chiffres."
    ),
    "format.help.odt": (
        "Texte OpenDocument pour LibreOffice, Google Docs et Word. De vrais "
        "titres, listes et tableaux."
    ),
    "format.help.ods": (
        "Feuille de calcul OpenDocument pour LibreOffice, Google Sheets et Excel. "
        "Chaque tableau a sa feuille."
    ),
    "format.help.txt": "Texte brut sans mise en forme.",
    "format.help.md": "Texte qui garde sa structure : titres, listes et tableaux.",
    "format.help.preview": (
        "Rien n’est enregistré. Vous voyez le résultat ici et pouvez l’enregistrer ensuite."
    ),
    "format.convert.docx": "Convertir en Word",
    "format.convert.xlsx": "Convertir en Excel",
    "format.convert.odt": "Convertir en ODT",
    "format.convert.ods": "Convertir en ODS",
    "format.convert.txt": "Convertir en texte",
    "format.convert.md": "Convertir en Markdown",
    "format.convert.preview": "Afficher l’aperçu",
    "out.label": "Enregistrer dans",
    "out.change": "Modifier…",
    "out.name": "Nom du fichier",
    "out.renamed": "Ce nom existe déjà. Le fichier sera enregistré sous {name}.",
    "footer.need_file": "Choisissez d’abord un fichier.",
    "footer.local": "Le traitement se fait uniquement sur cet ordinateur.",
    "convert.retry": "Réessayer",
    "busy.label": "Conversion en cours",
    "busy.title": "Lecture de votre document…",
    "busy.loading_models": "Chargement des modèles (la première fois seulement)…",
    "busy.stage": "Reconnaissance du texte et des tableaux…",
    "busy.page": "Page {current} sur {total}",
    "busy.cancel": "Annuler",
    "busy.aria": "Conversion du document",
    "busy.refused": "Veuillez patienter jusqu’à la fin du traitement du document en cours.",
    "done.title": "Terminé en {seconds} s",
    "done.saved": "Enregistré sous {path}",
    "done.not_saved": "Le document a été lu mais n’est pas encore enregistré.",
    "done.show_in_folder": "Afficher dans le dossier",
    "done.preview": "Aperçu du document",
    "done.copy": "Copier le texte",
    "done.copied": "Le texte a été copié dans le presse-papiers.",
    "done.new": "Nouveau document",
    "done.save_more": "Enregistrer aussi en…",
    "done.more_formats": "Autres formats",
    "done.open": "Ouvrir le fichier",
    "done.save_word": "Enregistrer en Word",
    "done.saved_as": "Enregistré sous {name}",
    "done.empty": "Aucun texte n’a été trouvé dans le document.",
    "result.no_tables": "Aucun tableau trouvé. Enregistrez plutôt le document au format Word.",
    "error.convert_title": "La conversion a échoué",
    "error.unsupported": "Format non pris en charge. Utilisez PNG, JPG, GIF, WEBP ou PDF.",
    "error.unreadable": (
        "Impossible de lire ce fichier. Essayez de l’ouvrir ou choisissez une autre image ou un "
        "autre PDF."
    ),
    "error.clipboard_empty": (
        "Le presse-papiers ne contient pas d’image. Copiez d’abord une capture d’écran."
    ),
    "error.models_missing": "Les modèles de ce mode n’ont pas encore été téléchargés.",
    "error.needs_fast": (
        "Ce lecteur de texte fonctionne avec le modèle Rapide. Téléchargez d’abord Rapide dans les "
        "Paramètres."
    ),
    "error.generic": (
        "La conversion a échoué. Vous pouvez copier les détails et signaler le problème."
    ),
    "error.save_failed": (
        "Impossible d’enregistrer le fichier. Est-il ouvert dans un autre logiciel ?"
    ),
    "error.cell_too_long": (
        "Une cellule de tableau dépasse la limite d’Excel (32 767 caractères). Enregistrez "
        "plutôt le document au format Word."
    ),
    "error.open_failed": (
        "Impossible d’ouvrir le fichier. Ouvrez-le depuis le dossier où vous l’avez enregistré."
    ),
    "error.copy_details": "Copier les détails",
    "error.copied": "Les détails ont été copiés dans le presse-papiers.",
    "settings.title": "Paramètres",
    "settings.save_failed": "Impossible d’enregistrer le réglage. Réessayez.",
    "settings.close": "Fermer les paramètres",
    "settings.models": "Modèles",
    "settings.installed": "Installé · {size}",
    "settings.missing": "Non installé · {size}",
    "settings.delete": "Supprimer",
    "settings.download": "Télécharger",
    "settings.path": "Les modèles sont stockés dans {path}",
    "settings.appearance": "Apparence",
    "settings.theme_system": "Système",
    "settings.theme_light": "Clair",
    "settings.theme_dark": "Sombre",
    "settings.updates": "Mises à jour",
    "settings.auto_update": "Rechercher automatiquement les nouvelles versions",
    "settings.auto_update_note": (
        "L’application se connecte à GitHub Releases. Rien sur vos documents n’est envoyé."
    ),
    "settings.online_catalog": "Charger la liste de modèles la plus récente depuis le site web",
    "settings.online_catalog_note": (
        "Affiche « Ajouter un modèle… » dans « Modèles », avec la liste du site du projet. Si "
        "l’option est désactivée, l’application propose uniquement ses deux modèles par défaut."
    ),
    "settings.add_model": "Ajouter un modèle…",
    "settings.edit_model": "Modifier",
    "catalog.title": "Ajouter un modèle",
    "catalog.intro": (
        "Modèles facultatifs de Docling. Sur un portable, certains peuvent prendre "
        "plusieurs minutes par page."
    ),
    "catalog.loading": "Chargement de la liste…",
    "catalog.failed": (
        "La liste des modèles n’a pas pu être chargée depuis le site du projet. Vérifiez votre "
        "connexion Internet."
    ),
    "catalog.source_site": "Liste du site du projet",
    "catalog.fit_quick": "Rapide sur un portable : quelques secondes par page",
    "catalog.fit_light": "Lent sur un portable : des minutes par page",
    "catalog.fit_slow": "Très lent sans carte graphique",
    "catalog.fit_heavy": "Demande une carte graphique puissante",
    "catalog.reason_newer_app": "Demande une version plus récente de l’app",
    "catalog.reason_server": "Demande son propre programme serveur",
    "catalog.reason_own_code": "Exécute son propre code, ce qui n’est pas autorisé",
    "catalog.reason_apple_only": "Réservé aux Mac à puce Apple",
    "catalog.reason_needs_fast": "Demande d’abord le modèle Rapide",
    "catalog.installed": "Installé",
    "catalog.license": "Licence : {license}",
    "edit.title": "Nom et image",
    "edit.name": "Nom",
    "edit.icon": "Image",
    "edit.save": "Enregistrer",
    "edit.reset": "Rétablir les valeurs par défaut",
    "settings.support": "Soutenir le projet",
    "settings.support_note": (
        "Si l’appli vous plaît, vous pouvez soutenir son développement en offrant un café."
    ),
    "settings.support_button": "Me soutenir",
    "settings.version": "Version {version} · licence MIT",
    "settings.licenses": "Licences des modèles et des bibliothèques",
    "support.title": "Me soutenir sur Ko-fi",
    "support.frame": "Page de soutien Ko-fi",
    "support.privacy": (
        "ko-fi.com n’est contacté que tant que cette fenêtre est ouverte. "
        "Vos documents ne sont jamais envoyés."
    ),
    "support.browser": "Ouvrir dans le navigateur",
    "models.label": "Modèle « {name} »",
    "models.confirm_title": "Télécharger un modèle de reconnaissance",
    "models.body": (
        "UNscan doit télécharger environ {size} une seule fois. Le modèle est enregistré dans "
        "{path}. Vous pourrez ensuite convertir vos fichiers hors connexion sur cet ordinateur."
    ),
    "models.download": "Télécharger",
    "models.not_now": "Pas maintenant",
    "models.downloading": "Téléchargement du modèle…",
    "models.progress": "Téléchargement… {percent} %",
    "models.progress_unknown": "Téléchargement…",
    "models.of_size": "sur {size}",
    "models.cancel": "Annuler",
    "models.retry": "Réessayer",
    "models.failed": (
        "Le téléchargement a échoué. Vérifiez votre connexion Internet et réessayez."
    ),
    "models.done": "Le modèle est prêt.",
    "models.delete_title": "Supprimer le modèle « {name} » ?",
    "models.delete_body": (
        "Le modèle sera retiré de cet ordinateur. Vous pourrez le télécharger de nouveau."
    ),
    "models.delete_fast_note": (
        "Ces modèles l’utilisent aussi et ne fonctionneront plus tant que vous ne l’aurez pas "
        "téléchargé de nouveau : {names}."
    ),
    "models.deleted": "Le modèle a été supprimé.",
    "models.busy": (
        "Le modèle ne peut pas être modifié maintenant. Attendez la fin de la conversion "
        "ou du téléchargement."
    ),
    "update.available": "Une nouvelle version {version} est disponible.",
    "update.open": "Ouvrir la page de téléchargement",
    "update.latest": "Vous utilisez la dernière version.",
    "update.failed": (
        "Impossible de rechercher une nouvelle version. Vérifiez votre connexion Internet."
    ),
    "licenses.title": "Licences des modèles et des bibliothèques",
    "licenses.full_text": "Texte complet de la licence",
    "dialog.close": "Fermer",
}
