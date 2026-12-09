/* Choosing the options of the Fast model, and downloading or deleting the parts they need.
 * Loaded after actions.js, whose download and delete dialogs these reuse. */
(function () {
  'use strict';

  const { state: S, set } = window.OTG;
  const t = (key, values) => OTG.i18n.t(key, values);
  const api = () => window.pywebview.api;
  const SETTING = { reader: 'fast_reader', tables: 'fast_tables', formulas: 'fast_formulas' };
  let pending = null; // the choice that waits for its download: { group, value }

  /** Keep what Python says about the options, from any answer that carries it. */
  function takeFast(result) {
    if (result && result.fast) Object.assign(S, { fast: result.fast, addons: result.addons, readers: result.readers });
  }

  function openFastOptions() {
    if (!S.models.hare.installed) return; // a button drawn before Fast was deleted can still be hit
    pending = null;
    set({ panel: null, menu: null, modal: { type: 'fast' } });
  }

  async function chooseFastOption(group, value) {
    const addon = OTG.modelInfo.addonFor(group, value);
    if (addon && !(S.addons[addon] || {}).installed) {
      pending = { group, value };
      return OTG.act.askDownload('fast_' + addon, false, 'fast');
    }
    const result = await api().set_fast_option(SETTING[group], group === 'formulas' ? value === 'on' : value);
    if (result.error) return OTG.act.toast('error', t(result.error));
    takeFast(result);
    set({ fast: S.fast });
    OTG.restoreFocus(`fo-${group}-${value}`);
  }

  /** The part an option needs is downloaded: choose that option and go back to the options. */
  async function addonDownloaded() {
    const choice = pending;
    pending = null;
    set({ modal: { type: 'fast' } });
    OTG.act.toast('ok', t('models.done'));
    if (choice) await chooseFastOption(choice.group, choice.value);
  }

  function askDeleteAddon(addon) {
    set({ modal: { type: 'delete', model: 'fast_' + addon, from: 'fast' } });
  }

  async function deleteAddon(model) {
    set({ modal: { type: 'fast' } });
    const result = await api().delete_model(model);
    if (result.error) return OTG.act.toast('error', t(result.error));
    takeFast(result);
    set({ models: result.models });
    OTG.act.toast('ok', t('models.deleted'));
  }

  /** The arrow keys move between the choices of a group; Enter or Space chooses one. A choice is
   * not made on the way, as it may need a download. */
  function fastKeys(event) {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
    const choices = [...event.currentTarget.querySelectorAll('[role="radio"]')];
    const at = choices.indexOf(document.activeElement);
    if (!step || at < 0) return;
    event.preventDefault();
    choices[(at + step + choices.length) % choices.length].focus();
  }

  Object.assign(window.OTG.act, {
    takeFast, openFastOptions, chooseFastOption, addonDownloaded, askDeleteAddon, deleteAddon, fastKeys,
  });
})();
