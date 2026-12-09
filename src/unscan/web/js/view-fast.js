/* The options of the Fast model: its text reader, how it reads tables, and whether it reads
 * formulas and code. Some choices need a part that is downloaded once (an add-on). */
(function () {
  'use strict';

  const { h, icon, state: S } = window.OTG;
  const t = (key, values) => OTG.i18n.t(key, values);
  // The keys are spelled out so that the test that every message is used can find them.
  const READERS = {
    rapidocr_small: ['fast.reader_small', 'fast.reader_small_note'],
    rapidocr_medium: ['fast.reader_medium', 'fast.reader_medium_note'],
    easyocr: ['fast.reader_easyocr', 'fast.reader_easyocr_note'],
    macos_vision: ['fast.reader_vision', 'fast.reader_vision_note'],
  };
  const TABLES = {
    accurate: ['fast.tables_accurate', 'fast.tables_accurate_note'],
    fast: ['fast.tables_fast', 'fast.tables_fast_note'],
  };
  const FORMULAS = {
    off: ['fast.formulas_off', 'fast.formulas_off_note'],
    on: ['fast.formulas_on', 'fast.formulas_on_note'],
  };
  function status(addon) {
    const part = S.addons[addon];
    if (!part) return null;
    const size = OTG.i18n.megabytes(part.size_mb);
    return h('span', { class: 'tag ' + (part.installed ? 'ok' : 'gray') },
      t(part.installed ? 'fast.downloaded' : 'fast.to_download', { size }));
  }

  function choice(group, value, [nameKey, noteKey], checked) {
    const addon = OTG.modelInfo.addonFor(group, value);
    const installed = Boolean(addon && S.addons[addon] && S.addons[addon].installed);
    const name = installed ? OTG.modelInfo.name('fast_' + addon) : '';
    return h('div', { class: 'opt' },
      h('button', {
        type: 'button', role: 'radio', class: 'opt-pick', 'aria-checked': String(checked),
        tabindex: checked ? '0' : '-1', 'data-f': `fo-${group}-${value}`,
        onclick: () => OTG.act.chooseFastOption(group, value),
      },
      h('span', { class: 'radio', 'aria-hidden': 'true' }),
      h('span', { class: 'grow' }, h('span', { class: 'rt' }, t(nameKey)), h('span', { class: 'cat-note' }, t(noteKey))),
      addon && status(addon)),
      installed && h('button', {
        type: 'button', class: 'ibtn', 'data-f': 'fdel-' + addon, title: t('fast.delete', { name }),
        'aria-label': t('fast.delete', { name }), onclick: () => OTG.act.askDeleteAddon(addon),
      }, icon('trash')));
  }

  function group(id, title, choices, current) {
    return h('section', { class: 'fgroup' },
      h('h3', { class: 'sh', id: 'fg-' + id }, t(title)),
      h('div', { role: 'radiogroup', 'aria-labelledby': 'fg-' + id, onkeydown: OTG.act.fastKeys },
        Object.entries(choices).map(([value, keys]) => choice(id, value, keys, value === current))));
  }

  function fastModal() {
    // Only the readers this computer can run are offered (macOS text recognition needs a Mac).
    const readers = Object.fromEntries(Object.entries(READERS).filter(([id]) => S.readers.includes(id)));
    const body = h('div', { class: 'mb scroll fast-list' },
      h('p', { class: 'cat-intro' }, t('fast.intro')),
      group('reader', 'fast.reader', readers, S.fast.reader),
      group('tables', 'fast.tables', TABLES, S.fast.tables),
      group('formulas', 'fast.formulas', FORMULAS, S.fast.formulas ? 'on' : 'off'));
    const close = OTG.views.actionButton(t('dialog.close'), 'primary', OTG.act.closeOverlay, null, 'modal-no');
    return OTG.views.modalShell(t('models.label', { name: OTG.modelInfo.name('hare') }), t('settings.fast_options'),
      'm-fast', body, h('div', { class: 'mf' }, close), true, 'fast');
  }

  /** The options that differ from the defaults, for the line under the model field. */
  function fastSummary() {
    const parts = [];
    if (S.fast.reader !== 'rapidocr_small' && READERS[S.fast.reader]) parts.push(t(READERS[S.fast.reader][0]));
    if (S.fast.tables === 'fast') parts.push(t('fast.summary_tables'));
    if (S.fast.formulas) parts.push(t('fast.summary_formulas'));
    if (!parts.length) return '';
    let options = parts.join(', ');
    try {
      options = new Intl.ListFormat(S.lang, { type: 'unit' }).format(parts);
    } catch (ignored) { /* an older web view: the plain list will do */ }
    return t('fast.summary', { options });
  }

  window.OTG.views = Object.assign(window.OTG.views || {}, { fastModal, fastSummary });
})();
