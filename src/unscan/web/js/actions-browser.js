/* The built-in browser: open it, take over the pages it adds, and forget sign-ins. Loaded after
 * actions-sources.js, whose queue its list changes share. */
(function () {
  'use strict';

  const { state: S, set } = window.OTG;
  const t = (key, values) => OTG.i18n.t(key, values);
  const api = () => window.pywebview.api;
  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const POLL_MS = 500;
  let watching = false;

  const fail = (result) => OTG.act.toast('error', t(result.error));

  /** One look at the browser; true while its window is open. */
  async function takePages() {
    const answer = await api().poll_browser();
    if (answer.sources) {
      OTG.act.applySources(answer);
      if (answer.added) OTG.act.toast('ok', t('browser.added', { count: answer.added }));
      if (answer.full) OTG.act.toast('warn', t('sources.too_many', { max: 50 }));
    }
    if (answer.failed) fail({ error: 'browser.failed' });
    return answer.running;
  }

  async function watch() {
    if (watching) return;
    watching = true;
    let running = true;
    while (running) {
      await sleep(POLL_MS);
      // In the queue of the list changes, so the answers keep their order.
      running = await OTG.act.inQueue(takePages).catch(() => true);
    }
    watching = false;
    loadSites();
  }

  async function openBrowser(address) {
    const result = await api().open_browser(address);
    if (result.error) return fail(result);
    watch();
  }

  /** The button under the link field: the typed address, or else the first link in the list. */
  function openBrowserFromField() {
    const typed = S.linkText.trim();
    const link = S.sources.find((source) => source.kind === 'LINK');
    return openBrowser(typed || (link ? link.url : ''));
  }

  async function loadSites() {
    const answer = await api().browser_sites();
    set({ sites: answer.sites });
  }

  /** Settings makes way for the pop-up, as it does for the options of Fast. */
  function openSignIns() {
    set({ panel: null, menu: null, modal: { type: 'signins' } });
    return loadSites();
  }

  async function forgetSite(site) {
    const answer = await api().forget_site(site);
    if (answer.error) return fail(answer);
    OTG.restoreFocus('modal-close');
    set({ sites: answer.sites });
  }

  Object.assign(window.OTG.act, { openBrowser, openBrowserFromField, openSignIns, forgetSite });
})();
