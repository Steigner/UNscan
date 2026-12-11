"""Japanese interface texts."""

TEXTS: dict[str, str] = {
    "header.language": "アプリの言語",
    "header.settings": "設定",
    "main.title": "文書を変換",
    "main.subtitle": (
        "画像、PDF、Web ページを編集できるファイルに変換します。処理はお使いのコンピューターで行わ"
        "れます。"
    ),
    "step.file": "ファイルとリンク",
    "step.output": "出力",
    "drop.title": "画像や PDF をここにドラッグ",
    "drop.subtitle": "または {paste} でスクリーンショットやリンクを貼り付け",
    "drop.choose": "ファイルを選択",
    "drop.formats": "PNG、JPG、GIF、WEBP、PDF、または Web ページへのリンク",
    "drop.release": "ウィンドウ内でファイルをドロップ",
    "file.preview_alt": "選択したファイルのプレビュー",
    "file.pasted_name": "貼り付けたスクリーンショット",
    "link.placeholder": "https://…",
    "link.label": "Web ページ、画像、PDF へのリンク",
    "link.add": "追加",
    "link.help": "リンクを 1 つまたは複数貼り付けられます（Web ページ、画像、PDF）。",
    "browser.open": "UNscan ブラウザーで開く",
    "browser.need_link": "先にページのアドレスをリンク欄に貼り付けてください。",
    "browser.already_open": "ブラウザーのウィンドウはすでに開いています。",
    "browser.failed": "ブラウザーのウィンドウを開けませんでした。",
    "browser.added": "ブラウザーから追加したページ: {count}",
    "browser.captured": "ブラウザーから取り込んだページ",
    "browser.signins": "ウェブサイトのログイン",
    "browser.signins_note": (
        "UNscan ブラウザーで開いたサイトは、このコンピューターでログインしたままになります。"
    ),
    "browser.signins_empty": "UNscan ブラウザーで開いたサイトはまだありません。",
    "browser.signout": "ログアウト",
    "browser.forget_failed": (
        "ログアウトできませんでした。ブラウザーのウィンドウを閉じて、もう一度お試しください。"
    ),
    "web.title": "UNscan ブラウザー",
    "web.back": "戻る",
    "web.reload": "再読み込み",
    "web.address": "ページのアドレス",
    "web.capture": "ページを取り込む",
    "web.reading": "ページを読み取っています…",
    "web.preview": "UNscan が読み取る内容",
    "web.preview_note": (
        "非表示の部分と浮動メニューを除くページ全体です。折りたたまれた項目は先に開いてください。"
    ),
    "web.add": "UNscan に追加",
    "web.cancel": "ページに戻る",
    "web.added": "UNscan に追加しました: {count}",
    "web.empty": "このページには読み取る内容がありません。",
    "web.failed": "ページを読み取れませんでした。",
    "web.hide": "このバーを隠す",
    "web.leave": "UNscan に戻る",
    "sources.list": "入力",
    "sources.add_files": "ファイルを追加",
    "sources.remove": "{name} を取り除く",
    "sources.up": "{name} を上へ移動",
    "sources.down": "{name} を下へ移動",
    "sources.combined": "入力：{count} 件 → この順番で 1 つのファイルにまとめます",
    "sources.skipped": "スキップした項目：{count} 件（非対応、重複、またはリンクではないもの）。",
    "sources.too_many": "まとめられる入力は最大 {max} 件です。",
    "model.label": "認識モデル",
    "model.hare.name": "高速",
    "model.hare.desc": (
        "スクリーンショット、ウェブの切り抜き、デジタル PDF 向け。通常は 1 ページあたり "
        "3～15 秒です。"
    ),
    "model.turtle.name": "詳細（試験版）",
    "model.turtle.desc": (
        "読み取りにくいスキャン向け。1 ページあたり数分かかり、{size} のダウンロードが必要です。"
    ),
    "model.tag_installed": "インストール済み",
    "model.tag_download": "要ダウンロード",
    "model.help_installed": "インストール済み · {size} · オフラインで使用可能",
    "model.help_missing": "初回の使用前に {size} のダウンロードが必要です。",
    "format.label": "出力形式",
    "format.docx": "Word",
    "format.xlsx": "Excel",
    "format.odt": "ODT",
    "format.ods": "ODS",
    "format.txt": "テキスト",
    "format.md": "Markdown",
    "format.preview": "プレビュー",
    "format.help.docx": "見出し、段落、リスト、表は Word で編集できる形式で保存されます。",
    "format.help.xlsx": "検出した表はそれぞれ別のシートに保存されます。",
    "format.help.odt": (
        "編集できる見出し、リスト、表を保持する OpenDocument 文書です。LibreOffice、Google "
        "ドキュメント、Word で開けます。"
    ),
    "format.help.ods": (
        "LibreOffice、Google スプレッドシート、Excel で開ける OpenDocument "
        "表計算ファイルです。表ごとに別のシートに保存されます。"
    ),
    "format.help.txt": "書式なしのプレーンテキストです。",
    "format.help.md": "見出し、リスト、表の構造を保持するテキストです。",
    "format.help.preview": "何も保存されません。結果はここで確認でき、あとから保存できます。",
    "format.convert.docx": "Word に変換",
    "format.convert.xlsx": "Excel に変換",
    "format.convert.odt": "ODT に変換",
    "format.convert.ods": "ODS に変換",
    "format.convert.txt": "テキストに変換",
    "format.convert.md": "Markdown に変換",
    "format.convert.preview": "プレビューを表示",
    "out.label": "保存先",
    "out.change": "変更…",
    "out.name": "ファイル名",
    "out.renamed": "この名前は既に使われています。{name} として保存されます。",
    "footer.need_file": "先にファイルまたはリンクを追加してください。",
    "footer.local": "処理はこのコンピューターで行われます。",
    "convert.retry": "再試行",
    "busy.label": "変換中",
    "busy.title": "文書を読み込んでいます…",
    "busy.loading_models": "初回使用のためモデルを読み込んでいます…",
    "busy.stage": "文字と表を認識しています…",
    "busy.page": "{total} ページ中 {current} ページ",
    "busy.source": "{total} 件中 {current} 件目",
    "busy.inputs": "入力：{count} 件",
    "busy.downloading": "リンクをダウンロードしています…",
    "busy.cancel": "キャンセル",
    "busy.aria": "文書の変換",
    "busy.refused": "現在の変換が終わるまでお待ちください。",
    "done.title": "{seconds} 秒で完了",
    "done.saved": "{path} として保存しました",
    "done.not_saved": "文書を読み込みました。保存先を選んで保存してください。",
    "done.show_in_folder": "フォルダーに表示",
    "done.preview": "文書のプレビュー",
    "done.copy": "テキストをコピー",
    "done.copied": "テキストをクリップボードにコピーしました。",
    "done.new": "別の文書を変換",
    "done.save_more": "別の形式でも保存…",
    "done.more_formats": "その他の形式",
    "done.open": "ファイルを開く",
    "done.save_word": "Word で保存",
    "done.saved_as": "{name} として保存しました",
    "done.empty": "文書からテキストが見つかりませんでした。",
    "result.no_tables": (
        "表が見つかりませんでした。文書を保存するには Word 形式を選択してください。"
    ),
    "error.convert_title": "変換できませんでした",
    "error.unsupported": (
        "このファイル形式には対応していません。PNG、JPG、GIF、WEBP、PDF を選択してください。"
    ),
    "error.unreadable": (
        "ファイルを読み取れませんでした。ファイルを開けるか確認するか、別の画像や PDF "
        "を選択してください。"
    ),
    "error.clipboard_empty": (
        "クリップボードに画像がありません。先にスクリーンショットをコピーしてください。"
    ),
    "error.link_invalid": (
        "Web アドレスではありません。リンクは http:// または https:// で始まる必要があります。"
    ),
    "error.link_failed": (
        "リンクをダウンロードできませんでした。アドレスとインターネット接続を確認してください。"
    ),
    "error.link_too_big": "リンク先のファイルが大きすぎてダウンロードできません。",
    "error.link_unsupported": "このリンクの先は Web ページ・画像・PDF のいずれでもありません。",
    "error.link_refused": (
        "ウェブサイトが UNscan にページのダウンロードを許可しませんでした。"
        "自動ダウンロードがブロックされているか、事前に同意が必要です。"
        "ブラウザーでリンクを開き、ページを PDF として保存してから、その PDF を変換してください。"
    ),
    "error.link_empty": (
        "このページには UNscan が読み取れるテキストがありません。ログインが必要か、JavaSc"
        "ript でのみテキストが表示される可能性があります。UNscan ブラウザーで開いてくださ"
        "い。"
    ),
    "error.in_source": "入力 {number}：{name}",
    "error.models_missing": "変換に必要なモデルをダウンロードしてください。",
    "error.option_missing": (
        "「高速」モデルに選んだオプションが見つかりません。設定で別のものを選ぶか、もう一度ダウ"
        "ンロードしてください。"
    ),
    "error.generic": "変換を完了できませんでした。詳細をコピーして問題を報告できます。",
    "error.save_failed": (
        "ファイルを保存できませんでした。ほかのアプリで開いている場合は閉じてから再試行してく"
        "ださい。"
    ),
    "error.cell_too_long": (
        "セルの内容が Excel の上限（32,767 文字）を超えています。Word 形式で保存してください。"
    ),
    "error.open_failed": "ファイルを開けませんでした。保存先のフォルダーから開いてみてください。",
    "error.copy_details": "詳細をコピー",
    "error.copied": "詳細をクリップボードにコピーしました。",
    "settings.title": "設定",
    "settings.save_failed": "設定を保存できませんでした。もう一度お試しください。",
    "settings.close": "設定を閉じる",
    "settings.models": "モデル",
    "settings.installed": "インストール済み · {size}",
    "settings.missing": "要ダウンロード · {size}",
    "settings.delete": "削除",
    "settings.download": "ダウンロード",
    "settings.path": "モデルの保存先は {path} です",
    "settings.appearance": "外観",
    "settings.theme_system": "システム設定に従う",
    "settings.theme_light": "ライト",
    "settings.theme_dark": "ダーク",
    "settings.updates": "アップデート",
    "settings.auto_update": "新しいバージョンを自動で確認",
    "settings.auto_update_note": (
        "GitHub Releases で更新を確認します。文書はこのコンピューターに保存されたままです。"
    ),
    "settings.online_catalog": "ウェブサイトから最新のモデル一覧を読み込む",
    "settings.online_catalog_note": (
        "有効にすると、「モデル」に「モデルを追加…」が表示され、プロジェクトサイトの一覧を利用できます。無効の場合、アプリが提供するのは既定の2つのモデルだけです。"
    ),
    "settings.add_model": "モデルを追加…",
    "settings.edit_model": "編集",
    "settings.fast_options": "オプション",
    "settings.support": "プロジェクトを支援",
    "settings.support_note": "UNscan が役に立ったら、開発者にコーヒーを贈って開発を支援できます。",
    "settings.support_button": "プロジェクトを支援",
    "settings.version": "バージョン {version} · MIT ライセンス",
    "settings.licenses": "モデルとライブラリのライセンス",
    "catalog.title": "モデルを追加",
    "catalog.intro": (
        "Docling の追加モデルです。ノートパソコンでは 1 ページに数分かかる場合があります。"
    ),
    "catalog.loading": "一覧を読み込んでいます…",
    "catalog.failed": (
        "プロジェクトサイトからモデル一覧を読み込めませんでした。"
        "インターネット接続を確認してください。"
    ),
    "catalog.source_site": "プロジェクトサイトのモデル一覧",
    "catalog.fit_light": "ノートパソコンでは 1 ページに数分",
    "catalog.fit_slow": "グラフィックカードがない環境では非常に低速",
    "catalog.fit_heavy": "高性能なグラフィックカードが必要",
    "catalog.reason_newer_app": "新しいバージョンのアプリが必要",
    "catalog.reason_server": "専用のサーバーが必要",
    "catalog.reason_own_code": "独自のコードを実行するため無効",
    "catalog.reason_apple_only": "Apple シリコン搭載の Mac のみ",
    "catalog.installed": "インストール済み",
    "catalog.license": "ライセンス：{license}",
    "edit.title": "名前とアイコン",
    "edit.name": "名前",
    "edit.icon": "アイコン",
    "edit.save": "保存",
    "edit.reset": "既定値に戻す",
    "support.title": "Ko-fi でプロジェクトを支援",
    "support.frame": "Ko-fi の支援ページ",
    "support.privacy": (
        "このウィンドウを開いている間だけ Ko-fi に接続します。文書はこのコンピューターに保存"
        "されたままです。"
    ),
    "support.browser": "ブラウザーで開く",
    "models.label": "「{name}」モデル",
    "models.confirm_title": "認識モデルをダウンロード",
    "models.body": (
        "初回に約 {size} のダウンロードが必要です。モデルは {path} "
        "に保存されます。ダウンロード後はこのコンピューターでオフライン変換できます。"
    ),
    "models.download": "ダウンロード",
    "models.not_now": "後で",
    "models.downloading": "モデルをダウンロードしています…",
    "models.progress": "ダウンロード中… {percent}%",
    "models.progress_unknown": "ダウンロード中…",
    "models.of_size": "（全 {size}）",
    "models.cancel": "キャンセル",
    "models.retry": "再試行",
    "models.failed": (
        "ダウンロードできませんでした。インターネット接続を確認して再試行してください。"
    ),
    "models.done": "モデルを使用できます。",
    "models.delete_title": "モデル「{name}」を削除しますか？",
    "models.delete_body": (
        "モデルはこのコンピューターから削除されます。必要なときに再ダウンロードできます。"
    ),
    "models.deleted": "モデルを削除しました。",
    "models.busy": "変換やダウンロードが終わってからモデルを変更してください。",
    "fast.intro": (
        "「高速」モデルはページを複数の段階で読み取ります。ここではその一部を変更できます。追"
        "加のパーツは一度ダウンロードすれば、その後はオフラインで使えます。"
    ),
    "fast.reader": "文字認識",
    "fast.tables": "表",
    "fast.formulas": "数式とコード",
    "fast.reader_small": "標準",
    "fast.reader_small_note": "RapidOCR。「高速」モデルに含まれています。",
    "fast.reader_medium": "大きい RapidOCR",
    "fast.reader_medium_note": (
        "標準の文字認識の大きい版です。私たちのテストではほぼ同じ精度で、少し遅く、はっきりした改善"
        "はありませんでした。"
    ),
    "fast.reader_easyocr": "EasyOCR",
    "fast.reader_easyocr_note": (
        "古いタイプの文字認識で、一度に 1 つの文字体系しか扱えません。私たちのテストでは約 2 倍遅く"
        "、文章でダッシュが抜け、表のセルが空になる箇所もありました。比較用に用意しています。"
    ),
    "fast.reader_vision": "macOS の文字認識",
    "fast.reader_vision_note": (
        "macOS に組み込まれた Apple の文字認識です。ダウンロードは不要です。"
    ),
    "fast.tables_accurate": "精度優先",
    "fast.tables_accurate_note": "各表の構造を丁寧に読み取ります。",
    "fast.tables_fast": "速度優先",
    "fast.tables_fast_note": (
        "約 2 倍速くなります。私たちのテストでは 1 つの表は同じように読み取れましたが、別の 2 つの"
        "表ではセルの位置がずれました。"
    ),
    "fast.formulas_off": "オフ",
    "fast.formulas_off_note": "数式は文字認識が読み取ったとおりのテキストのままになります。",
    "fast.formulas_on": "数式とコードを読み取る",
    "fast.formulas_on_note": (
        "別のモデルが数式を読み取り、Word と ODT の文書では本物の数式として表示され"
        "ます。コードのレイアウトも保たれます。私たちのテストでは 1 ページあたり約 15 "
        "秒長くかかりました。"
    ),
    "fast.downloaded": "ダウンロード済み · {size}",
    "fast.to_download": "ダウンロード · {size}",
    "fast.delete": "{name} を削除",
    "fast.summary": "オプション：{options}。",
    "fast.summary_tables": "表は速度優先",
    "fast.summary_formulas": "数式とコード",
    "fast.delete_also": "ダウンロードしたオプションも削除されます。",
    "update.available": "新しいバージョン {version} が利用できます。",
    "update.open": "ダウンロードページを開く",
    "update.latest": "最新バージョンをお使いです。",
    "update.failed": (
        "新しいバージョンを確認できませんでした。インターネット接続を確認してください。"
    ),
    "licenses.title": "モデルとライブラリのライセンス",
    "licenses.full_text": "ライセンス全文",
    "dialog.close": "閉じる",
}
