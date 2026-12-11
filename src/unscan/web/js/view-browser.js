/* What the page shows for the built-in browser: its buttons and the list of sign-ins. */
(function () {
  'use strict';

  const { h, icon, state: S } = window.OTG;
  const t = (key, values) => OTG.i18n.t(key, values);
  // The failures a signed-in browser can get past.
  const BEHIND_A_SIGN_IN = ['error.link_empty', 'error.link_refused', 'error.link_failed'];

  /** Under the link field: open the address in the browser instead of downloading it. */
  function browserButton() {
    return h('button', {
      type: 'button', class: 'btn ghost sm', 'data-f': 'browser-open', onclick: OTG.act.openBrowserFromField,
    }, icon('launch'), h('span', null, t('browser.open')));
  }

  /** In the error message of a link that could not be read. */
  function browserRetry(error) {
    const source = S.sources[(error.source || 1) - 1];
    if (!source || source.kind !== 'LINK' || !BEHIND_A_SIGN_IN.includes(error.key)) return null;
    return h('button', {
      type: 'button', class: 'btn tertiary md', 'data-f': 'browser-retry',
      onclick: () => OTG.act.openBrowser(source.url),
    }, h('span', null, t('browser.open')), icon('launch'));
  }

  /** The Settings section: the way to the list of websites with a sign-in. */
  function signInsSection() {
    return [
      h('h3', { class: 'sh spaced' }, t('web.title')),
      h('button', { type: 'button', class: 'btn tertiary md', 'data-f': 'signins-open', onclick: OTG.act.openSignIns },
        h('span', null, t('browser.signins')), icon('arrow')),
    ];
  }

  /** The pop-up with every website the browser keeps a sign-in for. */
  function signInsModal() {
    const body = h('div', { class: 'mb scroll signins-list' },
      h('p', { class: 'cat-intro' }, t(S.sites.length ? 'browser.signins_note' : 'browser.signins_empty')),
      S.sites.length > 0 && h('div', { class: 'fgroup' }, S.sites.map((site) => h('div', { class: 'row' },
        h('div', { class: 'grow' }, h('div', { class: 'rt ell', title: site }, site)),
        h('button', {
          type: 'button', class: 'btn ghost dang sm', 'data-f': 'forget-' + site,
          'aria-label': `${t('browser.signout')}: ${site}`, onclick: () => OTG.act.forgetSite(site),
        }, icon('trash'), h('span', null, t('browser.signout')))))));
    const close = OTG.views.actionButton(t('dialog.close'), 'primary', OTG.act.closeOverlay, null, 'modal-no');
    return OTG.views.modalShell(t('web.title'), t('browser.signins'), 'm-signins', body,
      h('div', { class: 'mf' }, close), true, 'signins');
  }

  window.OTG.views = Object.assign(window.OTG.views || {}, { browserButton, browserRetry, signInsSection, signInsModal });
})();
