/* Menus, the settings panel, dialogs and the toast. */
(function () {
  'use strict';

  const { h, icon, state: S } = window.OTG;
  const t = (key, values) => OTG.i18n.t(key, values);
  const info = () => OTG.modelInfo;
  const THEMES = [
    ['system', 'settings.theme_system'], ['light', 'settings.theme_light'], ['dark', 'settings.theme_dark'],
  ];
  // The keys are spelled out so that the test that every message is used can find them.
  const FIT = { light: 'catalog.fit_light', slow: 'catalog.fit_slow', heavy: 'catalog.fit_heavy' };
  const FIT_TAG = { light: 'warn', slow: 'err', heavy: 'err' };
  const REASON = {
    newer_app: 'catalog.reason_newer_app', server: 'catalog.reason_server',
    own_code: 'catalog.reason_own_code', apple_only: 'catalog.reason_apple_only',
  };

  function languageMenu() {
    return h('div', { class: 'hmenu', role: 'menu', 'aria-label': t('header.language') },
      Object.entries(S.languages).map(([code, name]) => h('button', {
        type: 'button', role: 'menuitemradio', 'aria-checked': String(code === S.lang),
        lang: code, 'data-f': 'lang-' + code,
        class: 'mi' + (code === S.lang ? ' sel' : ''), onclick: () => OTG.act.setLanguage(code),
      }, h('span', { class: 'grow' }, name), code === S.lang && icon('check'))));
  }

  function modelMenu() {
    return h('div', { class: 'menu', role: 'listbox', 'aria-labelledby': 'l-model' },
      info().shown().map((id) => {
        const installed = S.models[id].installed;
        return h('button', {
          type: 'button', role: 'option', 'aria-selected': String(id === S.model),
          class: 'mi mm' + (id === S.model ? ' sel' : ''), onclick: () => OTG.act.setModel(id),
        },
        info().icon(id),
        h('span', { class: 'grow' },
          h('span', { class: 'mname' }, info().name(id)),
          h('span', { class: 'mdesc' }, info().about(id))),
        h('span', { class: 'tag ' + (installed ? 'ok' : 'gray') },
          installed ? t('model.tag_installed') : t('model.tag_download')));
      }));
  }

  function toggle(id, label, checked, onclick) {
    return h('button', {
      type: 'button', class: 'tg', role: 'switch', 'aria-label': label, 'data-f': id,
      'aria-checked': String(checked), onclick,
    });
  }

  function modelRow(id) {
    const model = S.models[id];
    const label = (text) => h('span', { class: 'cl' }, text);
    const action = model.installed
      ? h('button', { type: 'button', class: 'btn ghost dang sm', 'data-f': 'del-' + id,
        title: t('settings.delete'), onclick: () => OTG.act.askDelete(id) }, icon('trash'), label(t('settings.delete')))
      : h('button', { type: 'button', class: 'btn tertiary sm', 'data-f': 'get-' + id,
        title: t('settings.download'), onclick: () => OTG.act.askDownload(id, false) },
      icon('dl'), label(t('settings.download')));
    const meta = t(model.installed ? 'settings.installed' : 'settings.missing', { size: info().sizeText(id) });
    // Fast's text reader, tables and formulas can be changed once it is downloaded.
    const options = id === 'hare' && model.installed && h('button', {
      type: 'button', class: 'btn ghost sm', 'data-f': 'fast-options', title: t('settings.fast_options'),
      'aria-label': `${t('settings.fast_options')}: ${info().name(id)}`, onclick: OTG.act.openFastOptions,
    }, icon('adjust'), label(t('settings.fast_options')));
    // One row of commands, all the same size: edit, Options (Fast only), then Delete or Download.
    return h('div', { class: 'row' },
      info().icon(id),
      h('div', { class: 'grow' },
        h('div', { class: 'rt' }, info().name(id)),
        h('div', { class: 'meta' }, meta)),
      h('div', { class: 'cmds' },
        h('button', { type: 'button', class: 'btn ghost sm', 'data-f': 'edit-' + id, title: t('settings.edit_model'),
          'aria-label': `${t('settings.edit_model')}: ${info().name(id)}`, onclick: () => OTG.act.openEdit(id) },
        icon('edit')),
        options,
        action));
  }

  function settingsPanel() {
    return h('aside', { class: 'panel', role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': 'p-title' },
      h('div', { class: 'ph' },
        h('h2', { class: 'mt', id: 'p-title' }, t('settings.title')),
        h('button', { type: 'button', class: 'ibtn big', 'data-f': 'panel-close',
          'aria-label': t('settings.close'), onclick: OTG.act.closeOverlay }, icon('close', 20))),
      h('div', { class: 'pb' },
        h('h3', { class: 'sh' }, t('settings.models')),
        info().shown().map(modelRow),
        S.onlineCatalog && h('div', { class: 'after-models' },
          h('button', { type: 'button', class: 'btn tertiary md', 'data-f': 'add-model', onclick: OTG.act.openCatalog },
            h('span', null, t('settings.add_model')), icon('add'))),
        h('div', { class: 'help flat' }, t('settings.path', { path: S.app.modelsPath })),
        h('h3', { class: 'sh spaced', id: 'l-theme' }, t('settings.appearance')),
        h('div', { class: 'cs', role: 'radiogroup', 'aria-labelledby': 'l-theme', onkeydown: OTG.act.themeKeys },
          THEMES.map(([id, key]) => h('button', {
            type: 'button', role: 'radio', 'data-f': 'theme-' + id,
            'aria-checked': String(id === S.theme), tabindex: id === S.theme ? '0' : '-1',
            onclick: () => OTG.act.setTheme(id),
          }, t(key)))),
        OTG.views.signInsSection(),
        h('h3', { class: 'sh spaced' }, t('settings.updates')),
        h('div', { class: 'row' },
          h('div', { class: 'grow' },
            h('div', { class: 'rt' }, t('settings.auto_update')),
            h('div', { class: 'meta' }, t('settings.auto_update_note'))),
          toggle('autoupdate', t('settings.auto_update'), S.autoUpdate, OTG.act.toggleAutoUpdate)),
        h('div', { class: 'row' },
          h('div', { class: 'grow' },
            h('div', { class: 'rt' }, t('settings.online_catalog')),
            h('div', { class: 'meta' }, t('settings.online_catalog_note'))),
          toggle('onlinecatalog', t('settings.online_catalog'), S.onlineCatalog,
            OTG.act.toggleOnlineCatalog)),
        h('h3', { class: 'sh spaced' }, t('settings.support')),
        h('div', { class: 'kofi' },
          h('div', { class: 'kofi-note' }, t('settings.support_note')),
          h('button', { type: 'button', class: 'btn md kofi-btn', 'data-f': 'support-open', onclick: OTG.act.openSupport },
            h('img', { class: 'kofi-cup', src: 'img/coffee.png', alt: '' }),
            h('span', null, t('settings.support_button'))))),
      h('div', { class: 'pf' },
        h('span', null, t('settings.version', { version: S.app.version })),
        h('button', { type: 'button', class: 'btn ghost sm', onclick: OTG.act.showLicenses },
          h('span', null, t('settings.licenses')))));
  }

  function modalShell(label, title, id, body, actions, closable, extraClass) {
    return h('div', { class: 'modal' + (extraClass ? ' ' + extraClass : ''), role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': id },
      h('div', { class: 'mh' },
        label && h('div', { class: 'mlbl' }, label), h('h2', { class: 'mt', id }, title),
        closable && h('button', { type: 'button', class: 'ibtn big', 'data-f': 'modal-close',
          'aria-label': t('dialog.close'), onclick: OTG.act.closeOverlay }, icon('close', 20))),
      body, actions);
  }

  function actionButton(text, kind, onclick, iconName, focus) {
    return h('button', { type: 'button', class: 'btn xl ' + kind, 'data-f': focus, onclick },
      h('span', null, text), iconName && icon(iconName, 20));
  }

  function confirmModal(modal) {
    const name = info().name(modal.model);
    // A download chosen in the catalogue or the options of Fast returns there when declined.
    const decline = { catalog: OTG.act.openCatalog, fast: OTG.act.openFastOptions }[modal.from] || OTG.act.closeOverlay;
    return modalShell(t('models.label', { name }), t('models.confirm_title'), 'm-title',
      h('div', { class: 'mb' }, t('models.body', { size: info().sizeText(modal.model), path: S.app.modelsPath })),
      h('div', { class: 'mf' },
        actionButton(t('models.not_now'), 'secondary', decline, null, 'modal-no'),
        actionButton(t('models.download'), 'primary', () => OTG.act.startDownload(modal.model, modal.thenConvert), 'dl', 'modal-yes')),
      true);
  }

  function downloadingModal(modal) {
    const name = info().name(modal.model);
    const failed = modal.failed;
    const pct = modal.progress === null ? null : Math.round(modal.progress * 100);
    const bar = h('div', { class: 'pbar' + (pct === null && !failed ? ' ind' : ''), role: 'progressbar' },
      h('span', { id: 'dl-bar' }));
    if (pct !== null) bar.firstChild.style.width = pct + '%';
    if (failed) bar.firstChild.style.width = '0%';
    const caption = failed ? t('models.failed')
      : pct === null ? t('models.progress_unknown') : t('models.progress', { percent: pct });
    const retry = actionButton(t('models.retry'), 'primary',
      () => OTG.act.startDownload(modal.model, modal.thenConvert), 'renew', 'modal-retry');
    return modalShell(t('models.label', { name }), t('models.downloading'), 'm-title2',
      h('div', { class: 'mb', role: 'status', 'aria-live': 'polite' }, bar,
        h('div', { class: 'help split' }, h('span', { id: 'dl-caption', class: failed ? 'err' : '' }, caption),
          !failed && h('span', null, t('models.of_size', { size: info().sizeText(modal.model) })))),
      h('div', { class: 'mf' },
        actionButton(t('models.cancel'), 'secondary', OTG.act.cancelDownload, 'close', 'modal-cancel'),
        failed && retry),
      false);
  }

  function deleteModal(modal) {
    const name = info().name(modal.model);
    // A part of an option of Fast is deleted from the options and goes back to them.
    const option = modal.from === 'fast';
    const withOptions = modal.model === 'hare' && Object.values(S.addons).some((part) => part.installed);
    return modalShell(null, t('models.delete_title', { name }), 'm-title3',
      h('div', { class: 'mb' }, [t('models.delete_body'), withOptions && t('fast.delete_also')].filter(Boolean).join(' ')),
      h('div', { class: 'mf' },
        actionButton(t('models.cancel'), 'secondary', option ? OTG.act.openFastOptions : OTG.act.closeOverlay, null, 'modal-no'),
        actionButton(t('settings.delete'), 'danger',
          () => (option ? OTG.act.deleteAddon : OTG.act.deleteModel)(modal.model), 'trash', 'modal-yes')),
      true);
  }

  // ----- the licences: one chapter per licence, with what belongs to it ---------------------------

  const sourceOf = (url) => url.replace(/^https?:\/\//, '').replace(/\/$/, '');

  function licenceComponent(component) {
    return h('div', { class: 'comp', lang: 'en' },
      h('div', null, h('b', null, component.name), component.role && ` – ${component.role}`),
      h('div', { class: 'meta' }, sourceOf(component.url)),
      component.details.map((detail) => h('div', { class: 'meta' }, detail)));
  }

  function licenceChapter(chapter, number, unfolded, showText) {
    const names = chapter.components.map((component) => component.name).join(' · ');
    const textButton = h('button', {
      type: 'button', class: 'btn ghost sm', 'data-f': 'chap-text-' + number, 'aria-expanded': String(showText),
      onclick: () => OTG.act.toggleChapterText(number),
    }, h('span', null, t('licenses.full_text')), icon('chev'));
    // The notice is written in English, whatever the language of the window.
    return h('section', { class: 'chap' + (unfolded ? ' open' : '') },
      h('button', {
        type: 'button', class: 'disc', 'data-f': 'chap-' + number, 'aria-expanded': String(unfolded),
        'aria-controls': 'chap-body-' + number, onclick: () => OTG.act.toggleChapter(number),
      }, h('span', { class: 'grow', lang: 'en' }, h('span', { class: 'chap-title' }, chapter.title),
        h('span', { class: 'chap-names' }, names)), icon('chev', 20)),
      unfolded && h('div', { class: 'chap-body', id: 'chap-body-' + number },
        chapter.components.map(licenceComponent),
        chapter.text && [textButton, showText && h('pre', { class: 'md wrap lic-text', lang: 'en' }, chapter.text)]));
  }

  function licensesModal() {
    const { notice, open, full } = S.modal;
    const body = h('div', { class: 'mb scroll lic-list', tabindex: '0' },
      notice.intro && h('p', { class: 'lic-intro', lang: 'en' }, notice.intro),
      notice.chapters.map((chapter, number) =>
        licenceChapter(chapter, number, open.includes(number), full.includes(number))));
    return modalShell(null, t('licenses.title'), 'm-title4', body,
      h('div', { class: 'mf' }, actionButton(t('dialog.close'), 'primary', OTG.act.closeOverlay, null, 'modal-no')),
      true, 'licenses');
  }

  // ----- the catalogue of extra models -------------------------------------------------------

  function catalogRow(entry) {
    const installed = Boolean((S.models[entry.id] || {}).installed);
    const tag = entry.available
      ? h('span', { class: 'tag ' + FIT_TAG[entry.fit] }, t(FIT[entry.fit]))
      : h('span', { class: 'tag gray' }, t(REASON[entry.reason] || REASON.newer_app));
    const action = installed
      ? h('span', { class: 'tag ok' }, t('catalog.installed'))
      : h('button', {
        type: 'button', class: 'btn tertiary sm', 'data-f': 'cat-' + entry.id, disabled: !entry.available,
        onclick: () => OTG.act.addCatalogModel(entry),
      }, t('settings.download'));
    const meta = [
      entry.params, entry.size_mb ? OTG.i18n.megabytes(entry.size_mb) : '', t('catalog.license', { license: entry.license }),
    ].filter(Boolean).join(' · ');
    return h('div', { class: 'cat-row' + (entry.available ? '' : ' off') },
      h('div', { class: 'grow' },
        h('div', { class: 'cat-top' }, h('span', { class: 'rt' }, entry.name), tag),
        h('div', { class: 'cat-note', lang: entry.note_lang || 'en' }, entry.note),
        h('div', { class: 'meta' }, meta)),
      action);
  }

  function catalogBody() {
    const catalog = S.catalog;
    if (catalog.state === 'error') {
      return h('div', { class: 'cat-state' }, h('span', null, t('catalog.failed')),
        h('button', { type: 'button', class: 'btn tertiary md', 'data-f': 'cat-retry', onclick: OTG.act.loadCatalog },
          t('models.retry')));
    }
    if (catalog.state !== 'ready') {
      return h('div', { class: 'cat-state', role: 'status', 'aria-live': 'polite' }, t('catalog.loading'));
    }
    return h('div', { class: 'cat-list', tabindex: '0' }, catalog.models.map(catalogRow));
  }

  function catalogModal() {
    const catalog = S.catalog;
    const source = catalog.state === 'ready' ? t('catalog.source_site') : '';
    return modalShell(null, t('catalog.title'), 'm-catalog',
      [h('div', { class: 'cat-intro' }, t('catalog.intro')), catalogBody()],
      h('div', { class: 'sf' }, h('span', { class: 'grow' }, source)),
      true, 'catalog');
  }

  // ----- name and picture of a model -----------------------------------------------------------

  function editModal(modal) {
    const defaultName = info().isBuiltin(modal.model) ? t(`model.${modal.model}.name`) : (S.models[modal.model] || {}).name;
    const grid = h('div', { class: 'emoji-grid', role: 'radiogroup', 'aria-labelledby': 'l-icon' },
      S.icons.map((picture, index) => h('button', {
        type: 'button', role: 'radio', 'data-f': 'icon-' + index, 'aria-checked': String(picture === modal.icon),
        'aria-label': picture, onclick: () => OTG.act.pickIcon(picture),
      }, picture)));
    return modalShell(null, t('edit.title'), 'm-edit',
      h('div', { class: 'mb edit-body' },
        h('label', { class: 'lbl', for: 'edit-name' }, t('edit.name')),
        h('input', {
          type: 'text', id: 'edit-name', class: 'fld', 'data-f': 'edit-name', maxlength: '30', value: modal.name,
          placeholder: defaultName, autocomplete: 'off', oninput: (event) => OTG.act.editName(event.target.value),
          onkeydown: (event) => { if (event.key === 'Enter') OTG.act.saveLabel(); },
        }),
        h('span', { class: 'lbl', id: 'l-icon' }, t('edit.icon')), grid,
        h('button', { type: 'button', class: 'btn ghost sm', 'data-f': 'edit-reset', onclick: OTG.act.resetLabel },
          t('edit.reset'))),
      h('div', { class: 'mf' },
        actionButton(t('models.cancel'), 'secondary', OTG.act.closeOverlay, null, 'modal-no'),
        actionButton(t('edit.save'), 'primary', OTG.act.saveLabel, 'check', 'modal-yes')),
      true, 'edit');
  }

  function modal() {
    const m = S.modal;
    if (!m) return null;
    // The support pop-up is drawn by view-support.js, outside this layer.
    return {
      confirm: confirmModal, downloading: downloadingModal, delete: deleteModal, licenses: licensesModal,
      catalog: catalogModal, edit: editModal, fast: (fast) => OTG.views.fastModal(fast),
      signins: () => OTG.views.signInsModal(),
    }[m.type]?.(m) ?? null;
  }

  function toast() {
    const item = S.toast;
    if (!item) return null;
    const kind = { ok: 'ok', error: 'er', info: 'inf', warn: 'warn' }[item.kind] || 'inf';
    const iconName = { ok: 'checkf', error: 'errf', info: 'info', warn: 'warn' }[item.kind] || 'info';
    return h('div', { class: 'note toast ' + kind, role: item.kind === 'error' ? 'alert' : 'status' },
      icon(iconName, 20),
      h('div', { class: 'nb' }, h('div', { class: 'nt' }, item.text),
        item.action && h('button', { type: 'button', class: 'btn ghost sm inline', onclick: item.action.run }, item.action.label)),
      h('button', { type: 'button', class: 'ibtn', 'aria-label': t('dialog.close'), onclick: OTG.act.dismissToast }, icon('close')));
  }

  function layer() {
    const overlay = S.panel === 'settings' || S.modal;
    return [
      overlay && h('div', { class: 'scrim', onclick: OTG.act.closeOverlay }),
      S.panel === 'settings' && settingsPanel(),
      modal(),
      toast(),
      h('div', { class: 'dropveil' + (S.dragging ? ' on' : ''), 'aria-hidden': 'true' },
        h('div', { class: 'dropveil-box' }, icon('upload', 32), h('span', null, t('drop.release')))),
    ];
  }

  window.OTG.views = Object.assign(window.OTG.views || {}, { languageMenu, modelMenu, layer, modalShell, actionButton });
})();
