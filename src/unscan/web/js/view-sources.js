/* Step 1: the inputs. A drop area while the list is empty, then the list with its link field. */
(function () {
  'use strict';

  const { h, icon, state: S } = window.OTG;
  const t = (key, values) => OTG.i18n.t(key, values);

  // A link to download, or a page already taken over from the browser: both are web pages.
  const isLink = (source) => source.kind === 'LINK' || source.kind === 'PAGE';
  const iconName = (source) => (isLink(source) ? 'link' : source.kind === 'PDF' ? 'document' : 'image');

  function dropZone() {
    return h('button', { type: 'button', class: 'drop', 'data-f': 'drop', onclick: OTG.act.chooseFile },
      icon('upload', 32),
      h('span', { class: 'dt' }, t('drop.title')),
      h('span', { class: 'dd' }, t('drop.subtitle', { paste: S.app.paste })),
      h('span', { class: 'btn tertiary md' }, t('drop.choose'), icon('add')),
      h('span', { class: 'df' }, t('drop.formats')));
  }

  /** The text field for links; a pasted list of addresses goes to Python whole. */
  function linkField() {
    return h('div', { class: 'linkbox' },
      h('div', { class: 'pair' },
        h('input', {
          type: 'text', class: 'fld', id: 'link-in', 'data-f': 'link-in', value: S.linkText,
          placeholder: t('link.placeholder'), 'aria-label': t('link.label'), 'aria-describedby': 'link-help',
          autocomplete: 'off', spellcheck: 'false', inputmode: 'url',
          oninput: (event) => OTG.act.typeLink(event.target.value),
          onpaste: OTG.act.pasteIntoLink,
          onkeydown: (event) => { if (event.key === 'Enter') { event.preventDefault(); OTG.act.addLinkFromField(); } },
        }),
        h('button', { type: 'button', class: 'btn tertiary md', 'data-f': 'link-add', onclick: OTG.act.addLinkFromField },
          t('link.add'), icon('add'))),
      h('div', { class: 'help', id: 'link-help' }, t('link.help')),
      OTG.views.browserButton());
  }

  function fileMeta(source) {
    if (source.kind === 'PAGE') return `${t('browser.captured')} · ${source.url}`;
    if (isLink(source)) return source.url || '';
    const dims = source.width ? `${source.width} × ${source.height} px` : '';
    return [source.kind, dims, source.size ? OTG.i18n.bytes(source.size) : ''].filter(Boolean).join(' · ');
  }

  /** The name without its extension in bold, so a long name still shows what kind of file it is. */
  function sourceName(source) {
    const dot = source.name.lastIndexOf('.');
    const split = !isLink(source) && !source.pasted && dot > 0;
    return h('span', { class: 'nm', title: isLink(source) && source.url ? source.url : source.name },
      h('b', null, split ? source.name.slice(0, dot) : source.name),
      split && h('span', null, source.name.slice(dot)));
  }

  /** A small picture, or the icon of its kind; with only one input the big preview shows the picture. */
  function smallThumb(source, small) {
    const picture = small && S.thumbs[source.id];
    return h('span', { class: 'sthumb' + (picture ? ' pic' : '') }, picture || icon(iconName(source), 20));
  }

  function moveButton(source, step, disabled) {
    const key = step < 0 ? 'sources.up' : 'sources.down';
    const label = t(key, { name: source.name });
    return h('button', {
      type: 'button', class: 'ibtn', 'data-f': (step < 0 ? 'up-' : 'dn-') + source.id, 'aria-label': label,
      title: label, disabled, onclick: () => OTG.act.moveSource(source.id, step),
    }, icon(step < 0 ? 'arrowup' : 'arrowdown', 20));
  }

  function sourceRow(source, index, count) {
    const remove = t('sources.remove', { name: source.name });
    return h('li', { class: 'src', 'data-id': source.id },
      h('span', { class: 'sn', 'aria-hidden': 'true' }, index + 1),
      smallThumb(source, count > 1),
      h('div', { class: 'sm' }, sourceName(source),
        h('span', { class: 'meta ell', title: isLink(source) ? source.url : '' }, fileMeta(source))),
      h('div', { class: 'sa' },
        moveButton(source, -1, index === 0), moveButton(source, 1, index === count - 1),
        h('button', {
          type: 'button', class: 'ibtn', 'data-f': 'rm-' + source.id, 'aria-label': remove, title: remove,
          onclick: () => OTG.act.removeSource(source.id),
        }, icon('close', 20))));
  }

  /** One input that is a picture or a PDF keeps its big preview: it is worth a look. */
  function bigPreview() {
    const only = S.sources[0];
    if (S.sources.length !== 1 || isLink(only)) return null;
    return h('div', { class: 'thumb' }, S.thumbs[only.id] || icon(iconName(only), 32));
  }

  function inputList() {
    const count = S.sources.length;
    return h('div', { class: 'tile' },
      h('ol', { class: 'srcs', 'aria-label': t('sources.list') },
        S.sources.map((source, index) => sourceRow(source, index, count))),
      h('div', { class: 'srcadd' },
        h('button', { type: 'button', class: 'btn tertiary md', 'data-f': 'add-files', onclick: OTG.act.chooseFile },
          t('sources.add_files'), icon('add')),
        count > 1 && h('span', { class: 'help flat', role: 'status' }, t('sources.combined', { count }))),
      linkField(),
      bigPreview());
  }

  /** Everything inside the first step. */
  function inputsStep() {
    return S.sources.length ? inputList() : [dropZone(), linkField()];
  }

  window.OTG.views = Object.assign(window.OTG.views || {}, { inputsStep, sourceName, iconName });
})();
