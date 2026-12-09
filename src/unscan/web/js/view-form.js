/* Header and the form: choose a file, choose the output. */
(function () {
  'use strict';

  const { h, icon, state: S } = window.OTG;
  const t = (key, values) => OTG.i18n.t(key, values);

  function header() {
    const langOpen = S.menu === 'lang';
    const language = S.languages[S.lang] || S.lang;
    return [
      h('div', { class: 'hactions' },
        h('div', { class: 'hwrap', 'data-menu-root': '' },
          h('button', {
            type: 'button', class: 'hbtn' + (langOpen ? ' on' : ''), 'data-f': 'lang',
            'aria-haspopup': 'menu', 'aria-expanded': String(langOpen),
            'aria-label': `${t('header.language')} (${language})`,
            title: t('header.language'), onclick: () => OTG.act.toggleMenu('lang'),
          }, icon('lang'), h('span', { lang: S.lang }, language), icon('chev')),
          langOpen && OTG.views.languageMenu()),
        h('button', {
          type: 'button', class: 'hbtn', 'data-f': 'settings', 'aria-label': t('header.settings'),
          onclick: OTG.act.openSettings,
        },
          icon('gear'), h('span', { class: 'hlabel' }, t('header.settings')))),
    ];
  }

  function step(number, title, id) {
    return h('h2', { class: 'sec', id }, h('span', { class: 'num' }, number), title);
  }

  function dropZone() {
    return h('button', { type: 'button', class: 'drop', 'data-f': 'drop', onclick: OTG.act.chooseFile },
      icon('upload', 32),
      h('span', { class: 'dt' }, t('drop.title')),
      h('span', { class: 'dd' }, t('drop.subtitle', { paste: S.app.paste })),
      h('span', { class: 'btn tertiary md' }, t('drop.choose'), icon('add')),
      h('span', { class: 'df' }, t('drop.formats')));
  }

  function fileMeta(file) {
    const dims = file.width ? `${file.width} × ${file.height} px` : '';
    return [file.kind, dims, file.size ? OTG.i18n.bytes(file.size) : ''].filter(Boolean).join(' · ');
  }

  function fileName(file) {
    const dot = file.name.lastIndexOf('.');
    const split = !file.pasted && dot > 0;
    return h('span', { class: 'nm' },
      h('b', { title: file.name }, split ? file.name.slice(0, dot) : file.name),
      split && h('span', null, file.name.slice(dot)));
  }

  function fileTile() {
    const file = S.file;
    return h('div', { class: 'tile' },
      h('div', { class: 'file' },
        icon(file.kind === 'PDF' ? 'document' : 'image', 20),
        h('div', { class: 'fn' }, fileName(file), h('span', { class: 'meta' }, fileMeta(file))),
        h('span', { class: 'okmark' }, icon('checkf', 20)),
        h('button', {
          type: 'button', class: 'ibtn', 'data-f': 'remove', 'aria-label': t('file.remove'),
          title: t('file.remove'), onclick: OTG.act.removeFile,
        }, icon('close', 20))),
      h('div', { class: 'thumb' }, S.thumb || icon('image', 32)),
      h('div', { class: 'help' }, t('file.hint')));
  }

  function modelField() {
    const open = S.menu === 'model';
    const id = S.model;
    return h('div', null,
      h('span', { class: 'lbl', id: 'l-model' }, t('model.label')),
      h('div', { class: 'rel', 'data-menu-root': '' },
        h('button', {
          type: 'button', class: 'fld' + (open ? ' open' : ''), 'data-f': 'model',
          'aria-labelledby': 'l-model', 'aria-haspopup': 'listbox', 'aria-expanded': String(open),
          onclick: () => OTG.act.toggleMenu('model'),
        }, OTG.modelInfo.icon(id),
        h('span', { class: 'ell' }, h('b', null, OTG.modelInfo.name(id))), icon('chev')),
        open && OTG.views.modelMenu()),
      h('div', { class: 'help' }, modelHelp()));
  }

  function modelHelp() {
    const info = S.models[S.model];
    const size = OTG.i18n.megabytes(info.size_mb);
    const status = info.installed ? t('model.help_installed', { size }) : t('model.help_missing', { size });
    const options = S.model === 'hare' && info.installed ? OTG.views.fastSummary() : '';
    return [OTG.modelInfo.note(S.model), [status, options].filter(Boolean).join(' · ')].filter(Boolean).join(' ');
  }

  function formatSwitcher() {
    return h('div', null,
      h('span', { class: 'lbl', id: 'l-fmt' }, t('format.label')),
      h('div', { class: 'cs fit', role: 'radiogroup', 'aria-labelledby': 'l-fmt', onkeydown: OTG.act.formatKeys },
        OTG.formats.map((id) => h('button', {
          type: 'button', role: 'radio', 'data-f': 'fmt-' + id,
          'aria-checked': String(id === S.format), tabindex: id === S.format ? '0' : '-1',
          onclick: () => OTG.act.setFormat(id),
        }, t('format.' + id)))),
      h('div', { class: 'help' }, t('format.help.' + S.format)));
  }

  function folderField() {
    return h('div', null,
      h('label', { class: 'lbl', for: 'out-dir' }, t('out.label')),
      h('div', { class: 'pair' },
        h('output', { class: 'fld', id: 'out-dir', title: S.folder },
          icon('folder'), h('span', { class: 'ell' }, S.folder)),
        h('button', { type: 'button', class: 'btn tertiary md', 'data-f': 'folder', onclick: OTG.act.chooseFolder },
          t('out.change'))));
  }

  /** The file name the user may change; the extension follows the chosen format. */
  function nameField() {
    const hasFile = S.step !== 'empty';
    return h('div', null,
      h('label', { class: 'lbl', for: 'out-name' }, t('out.name')),
      h('div', { class: 'namebox' + (hasFile ? '' : ' off') },
        h('input', {
          type: 'text', id: 'out-name', 'data-f': 'out-name', value: S.outStem, disabled: !hasFile,
          autocomplete: 'off', spellcheck: 'false', maxlength: '120',
          oninput: (event) => OTG.act.typeName(event.target.value),
          onchange: OTG.act.commitName,
          onkeydown: (event) => { if (event.key === 'Enter') event.target.blur(); },
        }),
        h('span', { class: 'sfx' }, '.' + S.format)),
      h('div', { class: 'help', id: 'out-hint', hidden: !(hasFile && S.outRenamed) },
        t('out.renamed', { name: S.outName })));
  }

  /** Update the "name is taken" line in place: a redraw would take the focus from the field. */
  function showNameHint() {
    const hint = document.getElementById('out-hint');
    if (!hint) return;
    hint.hidden = !S.outRenamed;
    hint.textContent = t('out.renamed', { name: S.outName });
  }

  function errorNote() {
    const error = S.error;
    return h('div', { class: 'note er', role: 'alert' },
      icon('errf', 20),
      h('div', { class: 'nb' },
        h('div', { class: 'nt' }, t('error.convert_title')), h('div', null, t(error.key))),
      error.details && h('button', { type: 'button', class: 'btn ghost md', onclick: OTG.act.copyDetails },
        icon('copy'), t('error.copy_details')));
  }

  function formView() {
    const hasFile = S.step !== 'empty';
    return h('div', { class: 'shell' },
      h('h1', { class: 'h1' }, t('main.title')),
      h('p', { class: 'sub' }, t('main.subtitle')),
      S.step === 'error' && errorNote(),
      h('div', { class: 'grid' },
        h('section', { class: 'col', 'aria-labelledby': 'h-file' },
          step(1, t('step.file'), 'h-file'), hasFile ? fileTile() : dropZone()),
        h('section', { class: 'col', 'aria-labelledby': 'h-out' },
          step(2, t('step.output'), 'h-out'),
          // Nothing is saved for the preview, so there is no folder and no file name to ask for.
          h('div', { class: 'tile form' }, modelField(), formatSwitcher(),
            S.format !== 'preview' && [folderField(), nameField()]))));
  }

  function formFooter() {
    const empty = S.step === 'empty';
    const retry = S.step === 'error';
    const label = retry ? t('convert.retry') : t('format.convert.' + S.format);
    return [
      h('div', { class: 'fn' }, icon(empty ? 'info' : 'lock'),
        h('span', null, empty ? t('footer.need_file') : t('footer.local'))),
      h('div', { class: 'fa' },
        h('button', {
          type: 'button', class: 'btn xl primary', 'data-f': 'convert', disabled: empty,
          onclick: OTG.act.convert,
        }, h('span', null, label), icon(retry ? 'renew' : 'arrow', 20))),
    ];
  }

  window.OTG.views = Object.assign(window.OTG.views || {}, { header, formView, formFooter, showNameHint });
})();
