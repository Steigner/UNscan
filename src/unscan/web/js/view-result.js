/* The converting screen and the result screen. */
(function () {
  'use strict';

  const { h, icon, rich, state: S } = window.OTG;
  const t = (key, values) => OTG.i18n.t(key, values);

  /** "Input 2 of 4 · Page 1 of 5": where the job is now. */
  function busyCaption(busy) {
    const known = busy.stage === 'converting' && busy.total;
    let caption = t('busy.stage');
    if (busy.stage === 'loading_models') caption = t('busy.loading_models');
    else if (busy.stage === 'downloading') caption = t('busy.downloading');
    else if (known) caption = t('busy.page', { current: busy.page || 0, total: busy.total });
    const several = busy.sources > 1 && busy.stage !== 'loading_models' && busy.stage !== 'downloading';
    return several ? `${t('busy.source', { current: busy.source, total: busy.sources })} · ${caption}` : caption;
  }

  /** How far the job is: the pages of this input within all inputs. */
  function busyShare(busy) {
    const within = (busy.page || 0) / busy.total;
    return Math.round(((busy.source - 1 + within) / busy.sources) * 100);
  }

  function inputLine() {
    const first = S.sources[0];
    const many = S.sources.length > 1;
    return h('div', { class: 'meta fileline' }, icon(many ? 'document' : OTG.views.iconName(first)),
      h('span', { class: 'nowrap' }, many ? t('busy.inputs', { count: S.sources.length }) : first.name));
  }

  function convertingView() {
    const busy = S.busy;
    const known = busy.stage === 'converting' && busy.total;
    const bar = h('div', {
      class: 'pbar' + (known ? '' : ' ind'), role: 'progressbar', 'aria-label': t('busy.aria'),
    }, h('span', { id: 'busy-bar' }));
    if (known) bar.firstChild.style.width = busyShare(busy) + '%';
    return h('div', { class: 'shell grow' },
      h('div', { class: 'center', role: 'status', 'aria-live': 'polite' },
        h('div', { class: 'cbox' },
          h('div', { class: 'mlbl' }, t('busy.label')),
          h('h2', null, t('busy.title')),
          inputLine(),
          bar,
          h('div', { class: 'help split' },
            h('span', { id: 'busy-caption' }, busyCaption(busy)),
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
    const seconds = t('done.title', { seconds: OTG.i18n.seconds(result.seconds) });
    if (!result.saved) {
      // Asking for the preview only is not a problem: nothing was meant to be saved.
      const wanted = S.result.format === 'preview' && !result.save_error;
      const key = result.save_error ? result.save_error.key : 'done.not_saved';
      return h('div', { class: 'note ' + (wanted ? 'ok' : 'warn'), role: 'status' },
        icon(wanted ? 'checkf' : 'warn', 20),
        h('div', { class: 'nb' }, h('div', { class: 'nt' }, seconds), h('div', null, t(key))));
    }
    // The whole path as one text, so it can be read and copied in one piece.
    return h('div', { class: 'note ok', role: 'status' },
      icon('checkf', 20),
      h('div', { class: 'nb' },
        h('div', { class: 'nt' }, seconds),
        h('div', null, rich(t('done.saved', { path: '{path}' }), {
          path: h('b', { class: 'path' }, result.saved),
        }))),
      h('button', { type: 'button', class: 'btn ghost md', onclick: OTG.act.showInFolder },
        t('done.show_in_folder')));
  }

  function preview() {
    if (!S.paper || !S.paper.childNodes.length) return h('div', { class: 'paper' }, h('p', null, t('done.empty')));
    return S.paper;
  }

  /** The document preview is folded away; a click on its title unfolds it. */
  function previewBox() {
    const open = S.previewOpen;
    return h('div', { class: 'pvt' + (open ? ' open' : '') },
      h('div', { class: 'pvh' },
        h('button', {
          type: 'button', class: 'disc', 'data-f': 'preview', 'aria-expanded': String(open),
          'aria-controls': 'pv-body', onclick: OTG.act.togglePreview,
        }, h('span', { class: 'grow' }, t('done.preview')), icon('chev', 20)),
        h('button', { type: 'button', class: 'btn ghost md', 'data-f': 'copy', onclick: OTG.act.copyText },
          icon('copy'), t('done.copy'))),
      open && h('div', { class: 'pv', id: 'pv-body', tabindex: '0', role: 'region', 'aria-label': t('done.preview') },
        preview()));
  }

  function doneView() {
    return h('div', { class: 'shell grow' }, doneNote(), previewBox());
  }

  function exportMenu() {
    // The file was written in the chosen format already; without a file, Word is the main button.
    const skip = [S.result.format, S.result.saved ? null : 'docx'];
    const items = OTG.formats.filter((id) => id !== 'preview' && !skip.includes(id));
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
