/* The converting screen and the result screen. */
(function () {
  'use strict';

  const { h, icon, rich, state: S } = window.OTG;
  const t = (key, values) => OTG.i18n.t(key, values);

  function convertingView() {
    const busy = S.busy;
    const known = busy.stage === 'converting' && busy.total;
    let caption = t('busy.stage');
    if (busy.stage === 'loading_models') caption = t('busy.loading_models');
    else if (known) caption = t('busy.page', { current: busy.page || 0, total: busy.total });
    const bar = h('div', {
      class: 'pbar' + (known ? '' : ' ind'), role: 'progressbar', 'aria-label': t('busy.aria'),
    }, h('span', { id: 'busy-bar' }));
    if (known) bar.firstChild.style.width = Math.round(((busy.page || 0) / busy.total) * 100) + '%';
    return h('div', { class: 'shell grow' },
      h('div', { class: 'center', role: 'status', 'aria-live': 'polite' },
        h('div', { class: 'cbox' },
          h('div', { class: 'mlbl' }, t('busy.label')),
          h('h2', null, t('busy.title')),
          h('div', { class: 'meta fileline' }, icon('image'), h('span', { class: 'nowrap' }, S.file ? S.file.name : '')),
          bar,
          h('div', { class: 'help split' },
            h('span', { id: 'busy-caption' }, caption),
            h('span', { id: 'busy-clock' }, OTG.i18n.clock(busy.elapsed))))));
  }

  /** Update the moving parts of the converting screen without redrawing the page. */
  function tickBusy() {
    const busy = S.busy;
    const clock = document.getElementById('busy-clock');
    if (clock) clock.textContent = OTG.i18n.clock(busy.elapsed);
    return Boolean(clock);
  }

  function doneNote() {
    const result = S.result;
    if (!result.saved) {
      const key = result.save_error ? result.save_error.key : 'done.not_saved';
      return h('div', { class: 'note warn', role: 'status' },
        icon('warn', 20),
        h('div', { class: 'nb' }, h('div', { class: 'nt' }, t('done.title', { seconds: OTG.i18n.seconds(result.seconds) })),
          h('div', null, t(key))));
    }
    return h('div', { class: 'note ok', role: 'status' },
      icon('checkf', 20),
      h('div', { class: 'nb' },
        h('div', { class: 'nt' }, t('done.title', { seconds: OTG.i18n.seconds(result.seconds) })),
        h('div', null, rich(t('done.saved', { name: '{name}', folder: '{folder}' }), {
          name: h('b', null, result.saved.name), folder: result.saved.folder,
        }))),
      h('button', { type: 'button', class: 'btn ghost md', onclick: OTG.act.showInFolder },
        t('done.show_in_folder')));
  }

  function tab(id, label) {
    const selected = S.tab === id;
    return h('button', {
      type: 'button', role: 'tab', class: 'tab', 'aria-selected': String(selected),
      'data-f': 'tab-' + id, tabindex: selected ? '0' : '-1', onclick: () => OTG.act.setTab(id),
    }, label);
  }

  function preview() {
    if (S.tab === 'md') return h('pre', { class: 'md' }, S.result.markdown || t('done.empty'));
    if (!S.paper || !S.paper.childNodes.length) return h('div', { class: 'paper' }, h('p', null, t('done.empty')));
    return S.paper;
  }

  function doneView() {
    return h('div', { class: 'shell grow' },
      doneNote(),
      h('div', { class: 'pvt' },
        h('div', { class: 'tabs', role: 'tablist', 'aria-label': t('done.tabs'), onkeydown: OTG.act.tabKeys },
          tab('doc', t('done.tab_doc')), tab('md', t('done.tab_md')),
          h('span', { class: 'grow' }),
          h('button', { type: 'button', class: 'btn ghost md', 'data-f': 'copy', onclick: OTG.act.copyText },
            icon('copy'), t('done.copy'))),
        h('div', { class: 'pv', tabindex: '0', role: 'tabpanel' }, preview())));
  }

  function exportMenu() {
    const items = OTG.formats.filter((id) => id !== S.result.format);
    return h('div', { class: 'menu up', role: 'menu', 'aria-label': t('done.more_formats') },
      items.map((id) => h('button', {
        type: 'button', role: 'menuitem', class: 'mi', onclick: () => OTG.act.saveAs(id),
      }, h('span', { class: 'grow' }, t('format.' + id)), h('span', { class: 'mut' }, '.' + id))));
  }

  function doneFooter() {
    const open = S.menu === 'export';
    const saved = Boolean(S.result.saved);
    return [
      h('div', { class: 'fn' },
        h('button', { type: 'button', class: 'btn ghost', 'data-f': 'new', onclick: OTG.act.newDocument },
          icon('renew'), t('done.new'))),
      h('div', { class: 'fa' },
        h('div', { class: 'rel fh', 'data-menu-root': '' },
          h('button', {
            type: 'button', class: 'btn xl secondary', 'data-f': 'more', 'aria-haspopup': 'menu',
            'aria-expanded': String(open), onclick: () => OTG.act.toggleMenu('export'),
          }, h('span', null, t('done.save_more')), icon('chev', 20)),
          open && exportMenu()),
        h('button', {
          type: 'button', class: 'btn xl primary', 'data-f': 'primary',
          onclick: saved ? OTG.act.openFile : () => OTG.act.saveAs('docx'),
        }, h('span', null, saved ? t('done.open') : t('done.save_word')), icon(saved ? 'launch' : 'dl', 20))),
    ];
  }

  function convertingFooter() {
    return [
      h('div', { class: 'fn' }, icon('lock'), h('span', null, t('footer.local'))),
      h('div', { class: 'fa' },
        h('button', { type: 'button', class: 'btn xl secondary', 'data-f': 'cancel', onclick: OTG.act.cancelConvert },
          h('span', null, t('busy.cancel')), icon('close', 20))),
    ];
  }

  window.OTG.views = Object.assign(window.OTG.views || {}, {
    convertingView, convertingFooter, doneView, doneFooter, tickBusy,
  });
})();
