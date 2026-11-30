/* The Ko-fi pop-up.
 *
 * Its iframe lives in #support, outside #layer. The page redraws #layer often, and moving an
 * iframe in the DOM reloads it, which would lose what the user has typed. The iframe exists
 * only while the pop-up is open, so ko-fi.com is contacted only then. */
(function () {
  'use strict';

  const { h, icon, clear, state: S } = window.OTG;
  const t = (key, values) => OTG.i18n.t(key, values);
  // No top navigation: the framed page must never replace the app.
  const SANDBOX = 'allow-scripts allow-same-origin allow-forms allow-popups allow-popups-to-escape-sandbox';

  function supportModal() {
    return h('div', { class: 'modal support', role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': 'm-support' },
      h('div', { class: 'mh' },
        h('h2', { class: 'mt', id: 'm-support' }, t('support.title')),
        h('button', {
          type: 'button', class: 'ibtn big', 'data-f': 'modal-close', 'aria-label': t('dialog.close'),
          onclick: OTG.act.closeOverlay,
        }, icon('close', 20))),
      h('iframe', {
        class: 'kofi-frame', src: S.app.supportEmbed, title: t('support.frame'),
        sandbox: SANDBOX, referrerpolicy: 'no-referrer',
      }),
      h('div', { class: 'sf' },
        h('span', { class: 'grow' }, t('support.privacy')),
        h('button', {
          type: 'button', class: 'btn tertiary md', 'data-f': 'support-browser',
          onclick: () => OTG.act.openLink('support'),
        }, h('span', null, t('support.browser')), icon('launch'))));
  }

  /** Make #support match the state: build the pop-up once when it opens, drop it when it closes. */
  function syncSupport(host) {
    const wanted = Boolean(S.modal && S.modal.type === 'support');
    if (wanted && !host.firstChild) host.append(supportModal());
    if (!wanted && host.firstChild) clear(host);
  }

  window.OTG.views = Object.assign(window.OTG.views || {}, { syncSupport });
})();
