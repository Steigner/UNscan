/* What happens when the user does something. Talks to Python through pywebview.api. */
(function () {
  'use strict';

  const { h, state: S, set } = window.OTG;
  const t = (key, values) => OTG.i18n.t(key, values);
  const api = () => window.pywebview.api;
  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const THEMES = ['system', 'light', 'dark'];
  const SAVE_WAIT_MS = 5000; // a list read waits no longer for a settings save that hangs
  let toastTimer = null;
  let convertToken = 0;
  let downloadToken = 0;
  let returnFocus = null;
  let savingLanguage = false;
  let savingOnlineCatalog = false;
  let settingsSave = Promise.resolve(); // all language and switch saves; list reads wait for them
  let catalogRequest = Promise.resolve();

  // ----- small helpers -------------------------------------------------------------------------

  function trackSave(save) {
    // A list read waits for every save still running, failed ones too, and keeps no answers.
    const settled = save.then(() => {}, () => {});
    settingsSave = settingsSave.then(() => settled);
  }

  function toast(kind, text, action) {
    clearTimeout(toastTimer);
    set({ toast: { kind, text, action } });
    const ms = action ? 12000 : kind === 'error' || kind === 'warn' ? 8000 : 4000;
    toastTimer = setTimeout(dismissToast, ms);
  }

  function dismissToast() {
    clearTimeout(toastTimer);
    set({ toast: null });
  }

  function problem(result) {
    toast('error', t(result.error));
  }

  async function copy(text) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch (ignored) {
      const box = h('textarea', { class: 'offscreen', 'aria-hidden': 'true' });
      box.value = text;
      document.body.append(box);
      box.select();
      const ok = document.execCommand('copy');
      box.remove();
      return ok;
    }
  }

  function rememberFocus() {
    const active = document.activeElement;
    returnFocus = active && active.dataset ? active.dataset.f || null : null;
  }

  // ----- menus, panels and dialogs -------------------------------------------------------------

  function toggleMenu(name) {
    const menu = S.menu === name ? null : name;
    if (menu === 'lang') OTG.restoreFocus('lang-' + S.lang);
    set({ menu });
  }

  function closeOverlay() {
    if (S.modal && S.modal.type === 'downloading') return;
    if (S.modal && S.modal.type === 'edit') {
      // The name dialog opens above the settings panel and returns to it.
      const id = S.modal.model;
      set({ modal: null });
      return OTG.restoreFocus('edit-' + id);
    }
    set({ menu: null, panel: null, modal: null });
    OTG.restoreFocus(returnFocus);
  }

  function openSettings() {
    rememberFocus();
    set({ panel: 'settings', menu: null });
  }

  function openSupport() {
    // From the settings panel the focus returns to the Settings button, as for the licences.
    if (!S.panel) rememberFocus();
    set({ menu: null, panel: null, modal: { type: 'support' } });
  }

  async function showLicenses() {
    const notice = await api().notice();
    set({ panel: null, modal: { type: 'licenses', notice, open: [], full: [] } });
  }

  /** Add or remove a chapter number in one of the two lists of the licence dialog. */
  function toggleListed(list, number) {
    const modal = S.modal;
    const now = modal[list].includes(number) ? modal[list].filter((n) => n !== number) : [...modal[list], number];
    set({ modal: { ...modal, [list]: now } });
  }

  const toggleChapter = (number) => toggleListed('open', number);
  const toggleChapterText = (number) => toggleListed('full', number);

  async function setLanguage(code) {
    if (savingLanguage) return;
    OTG.restoreFocus('lang');
    set({ menu: null });
    if (code === S.lang) return;
    savingLanguage = true;
    try {
      const save = api().set_language(code);
      trackSave(save);
      const result = await save;
      if (result.error) return problem(result);
      OTG.i18n.setLanguage(code, result.texts);
      set({ lang: code });
    } catch (error) {
      problem({ error: 'settings.save_failed' });
    } finally {
      savingLanguage = false;
    }
  }

  function setModel(id) {
    set({ model: id, menu: null });
    api().set_option('model', id);
    OTG.restoreFocus('model');
  }

  function cycle(event, ids, current, choose, prefix) {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
    if (!step) return;
    event.preventDefault();
    const next = ids[(ids.indexOf(current) + step + ids.length) % ids.length];
    choose(next);
    OTG.restoreFocus(prefix + next);
  }

  const formatKeys = (event) => cycle(event, OTG.formats, S.format, (id) => OTG.act.setFormat(id), 'fmt-');
  const themeKeys = (event) => cycle(event, THEMES, S.theme, setTheme, 'theme-');

  function setTheme(id) {
    set({ theme: id });
    api().set_option('theme', id);
  }

  function togglePreview() {
    set({ previewOpen: !S.previewOpen });
  }

  async function toggleAutoUpdate() {
    const value = !S.autoUpdate;
    set({ autoUpdate: value });
    await api().set_option('auto_update', value);
    if (value) checkUpdate(true);
  }

  async function toggleOnlineCatalog() {
    if (savingOnlineCatalog) return; // one save at a time, like the language
    savingOnlineCatalog = true;
    const value = !S.onlineCatalog;
    // "Add a model…" follows the switch: off hides it at once, on shows it only once Python has
    // saved the choice, so the list never opens before the opt-in is stored.
    if (!value) set({ onlineCatalog: false });
    const save = api().set_option('online_catalog', value);
    trackSave(save);
    let result;
    try {
      result = await save;
    } catch (error) {
      result = { error: 'settings.save_failed' };
    } finally {
      savingOnlineCatalog = false;
    }
    if (!result.error) return set({ onlineCatalog: value });
    set({ onlineCatalog: !value }); // Python kept the old value, so the switch shows it again.
    problem(result);
  }

  async function checkUpdate(announceLatest) {
    const result = await api().check_update();
    if (result.state === 'available') {
      toast('info', t('update.available', { version: result.version }), {
        label: t('update.open'), run: () => api().open_link('release'),
      });
    } else if (result.state === 'latest' && announceLatest) toast('ok', t('update.latest'));
    else if (result.state === 'failed' && announceLatest) toast('error', t('update.failed'));
  }

  const openLink = (name) => api().open_link(name);

  // ----- choosing the input --------------------------------------------------------------------

  function onFileChosen(result) {
    if (!result || result.cancelled) return;
    if (result.error) return problem(result);
    const file = result.file;
    const thumb = file.thumbnail ? h('img', { src: file.thumbnail, alt: t('file.preview_alt') }) : null;
    convertToken++;
    set({
      file, thumb, folder: result.folder, outStem: result.stem, outName: result.name,
      outRenamed: result.renamed, step: 'ready', result: null, paper: null, error: null, menu: null,
    });
  }

  async function chooseFile() {
    if (S.step === 'converting') return toast('warn', t('busy.refused'));
    onFileChosen(await api().choose_file());
  }

  async function pasteImage() {
    if (S.step === 'converting') return toast('warn', t('busy.refused'));
    onFileChosen(await api().paste_image());
  }

  async function removeFile() {
    await api().clear();
    convertToken++;
    set({
      file: null, thumb: null, step: 'empty', result: null, paper: null, error: null, menu: null,
      folder: S.defaultFolder, outStem: '', outName: '', outRenamed: false,
    });
    OTG.restoreFocus('drop');
  }

  async function chooseFolder() {
    const result = await api().choose_folder(S.outStem);
    if (result.cancelled) return;
    if (result.error) return problem(result);
    set({ folder: result.folder, outName: result.name, outRenamed: result.renamed });
  }

  // ----- converting ----------------------------------------------------------------------------

  async function convert() {
    if (S.step === 'empty' || S.step === 'converting') return;
    if (!S.models[S.model].installed) return askDownload(S.model, true);
    const result = await api().start_convert(S.model, S.format, S.outStem);
    if (result.error) return problem(result);
    set({
      step: 'converting', error: null, menu: null,
      busy: { elapsed: 0, stage: 'loading_models', page: null, total: null },
    });
    OTG.restoreFocus('cancel');
    pollConvert(++convertToken);
  }

  async function pollConvert(token) {
    while (token === convertToken && S.step === 'converting') {
      let status;
      try {
        status = await api().poll();
      } catch (ignored) {
        await sleep(500);
        continue;
      }
      if (token !== convertToken) return;
      if (status.phase === 'converting') updateBusy(status);
      else if (status.phase === 'done') return finish(status);
      else if (status.phase === 'error') return set({ step: 'error', error: status.error });
      else return;
      await sleep(250);
    }
  }

  function updateBusy(status) {
    const old = S.busy;
    const busy = { elapsed: status.elapsed, stage: status.stage, page: status.page, total: status.total_pages };
    const structural = busy.stage !== old.stage || busy.page !== old.page || busy.total !== old.total;
    S.busy = busy;
    if (structural) set({ busy });
    else OTG.views.tickBusy();
  }

  function finish(status) {
    const paper = h('div', { class: 'paper' });
    paper.append(...OTG.sanitize(status.html).childNodes);
    // Right-align numbers so columns of figures line up.
    for (const cell of paper.querySelectorAll('td, th')) {
      const text = cell.textContent.trim();
      if (text && /^[-−+]?[\d\s .,]+%?$/.test(text)) cell.classList.add('n');
    }
    // The preview stays folded, unless it is all the user asked for: then nothing else shows the result.
    set({
      result: { ...status, format: S.format }, paper, previewOpen: S.format === 'preview',
      step: 'done', menu: null,
    });
    OTG.restoreFocus('primary');
  }

  async function cancelConvert() {
    convertToken++;
    await api().cancel();
    set({ step: 'ready' });
    OTG.restoreFocus('convert');
  }

  function newDocument() {
    return removeFile();
  }

  // ----- the result ----------------------------------------------------------------------------

  async function openFile() {
    const result = await api().open_saved();
    if (result.error) problem(result);
  }

  async function showInFolder() {
    const result = await api().show_saved();
    if (result.error) problem(result);
  }

  async function saveAs(id) {
    set({ menu: null });
    const result = await api().save_as(id);
    if (result.error) return problem(result);
    set({ result: { ...S.result, saved: result.path, save_error: null } });
    toast('ok', t('done.saved_as', { name: result.name }));
  }

  async function copyText() {
    if (await copy(S.result.text)) toast('ok', t('done.copied'));
  }

  async function copyDetails() {
    if (S.error && (await copy(S.error.details))) toast('ok', t('error.copied'));
  }

  // ----- models --------------------------------------------------------------------------------

  function askDownload(model, thenConvert, from) {
    if (!S.modal) rememberFocus();
    set({ panel: null, menu: null, modal: { type: 'confirm', model, thenConvert, from } });
  }

  function askDelete(model) {
    set({ panel: null, modal: { type: 'delete', model } });
  }

  async function startDownload(model, thenConvert) {
    const result = await api().download_model(model);
    if (result.error) {
      set({ modal: null });
      return problem(result);
    }
    const from = S.modal && S.modal.from; // where the dialogs go back to
    set({ modal: { type: 'downloading', model, thenConvert, from, progress: null, failed: false } });
    pollDownload(++downloadToken);
  }

  async function pollDownload(token) {
    while (token === downloadToken && S.modal && S.modal.type === 'downloading') {
      const status = await api().download_status();
      if (token !== downloadToken) return;
      // A model that is still downloading is not in the list yet: keep what the dialogs show.
      const waiting = S.modal && S.models[S.modal.model];
      S.models = status.models;
      OTG.act.takeFast(status);
      if (waiting && !S.models[S.modal.model]) S.models[S.modal.model] = waiting;
      if (status.state === 'done') return downloaded();
      if (status.state === 'error') return set({ modal: { ...S.modal, failed: true } });
      if (status.state === 'idle') return;
      updateDownload(status.progress);
      await sleep(400);
    }
  }

  function updateDownload(progress) {
    const modal = S.modal;
    if ((modal.progress === null) !== (progress === null)) return set({ modal: { ...modal, progress } });
    modal.progress = progress;
    const bar = document.getElementById('dl-bar');
    const caption = document.getElementById('dl-caption');
    if (!bar || progress === null) return;
    const percent = Math.round(progress * 100);
    bar.style.width = percent + '%';
    caption.textContent = t('models.progress', { percent });
  }

  function downloaded() {
    const { model, thenConvert: again, from } = S.modal;
    if (from === 'fast') return OTG.act.addonDownloaded();
    set({ modal: null, models: S.models });
    toast('ok', t('models.done'));
    // A model added from the catalogue is what the user wants to use next.
    if (!OTG.modelInfo.isBuiltin(model) && S.models[model]) setModel(model);
    if (again) convert();
    else OTG.restoreFocus(returnFocus);
  }

  async function cancelDownload() {
    downloadToken++;
    const from = S.modal && S.modal.from;
    const result = await api().cancel_download();
    set({ modal: null, models: result.models });
    if (from === 'fast') return OTG.act.openFastOptions();
    OTG.restoreFocus(returnFocus);
  }

  async function deleteModel(model) {
    set({ modal: null });
    const result = await api().delete_model(model);
    if (result.error) return problem(result);
    OTG.act.takeFast(result); // deleting Fast deletes the parts of its options too
    set({ models: result.models, labels: result.labels });
    if (S.model === model || !S.models[S.model]) setModel('hare');
    toast('ok', t('models.deleted'));
  }

  // ----- adding a model from the catalogue and naming models ----------------------------------

  async function loadCatalog() {
    const loading = { state: 'loading', models: [] };
    set({ catalog: loading });
    // The read belongs to this open dialog: a newer read, closing it or another dialog drops it.
    const current = () => S.catalog === loading && S.modal && S.modal.type === 'catalog';
    // Wait, a few seconds from now at most, for a language or switch that is still being saved,
    // and read one list at a time: the bridge remembers the last list for downloads.
    const saved = Promise.race([settingsSave, sleep(SAVE_WAIT_MS)]);
    const request = catalogRequest.then(async () => {
      await saved;
      return current() ? api().catalog() : null;
    });
    catalogRequest = request.catch(() => {});
    let result;
    try {
      result = await request;
    } catch (error) {
      result = { error: 'catalog.failed' };
    }
    if (!current() || result === null) return;
    if (result.error) return set({ catalog: { state: 'error', models: [] } });
    set({ catalog: { state: 'ready', models: result.models } });
  }

  function openCatalog() {
    if (!S.onlineCatalog) return; // a button drawn before the switch went off can still be hit
    // From Settings the list is read again: the switch, the language or the website may have
    // changed. Back from a declined download, the list that was shown stays.
    const fresh = S.panel === 'settings' || S.catalog.state !== 'ready';
    if (!S.modal && !S.panel) rememberFocus();
    set({ panel: null, menu: null, modal: { type: 'catalog' } });
    if (fresh) loadCatalog();
  }

  function addCatalogModel(entry) {
    // The download dialogs read the name and size from S.models until the model is installed.
    const known = {
      installed: false, builtin: false, size_mb: entry.size_mb, name: entry.name, params: entry.params,
      note: entry.note,
    };
    set({ models: { ...S.models, [entry.id]: known } });
    askDownload(entry.id, false, 'catalog');
  }

  function openEdit(model) {
    const label = S.labels[model] || {};
    set({ modal: { type: 'edit', model, name: label.name || '', icon: label.icon || '' } });
  }

  /** Typing must not redraw the page, or the field would lose the focus. */
  function editName(value) {
    S.modal.name = value;
  }

  function pickIcon(picture) {
    set({ modal: { ...S.modal, icon: S.modal.icon === picture ? '' : picture } });
  }

  function resetLabel() {
    set({ modal: { ...S.modal, name: '', icon: '' } });
  }

  async function saveLabel() {
    const { model, name, icon } = S.modal;
    const result = await api().set_model_label(model, name, icon);
    if (result.error) return problem(result);
    set({ labels: result.labels, modal: null });
    OTG.restoreFocus('edit-' + model);
  }

  window.OTG.act = {
    toggleMenu, closeOverlay, openSettings, openSupport, showLicenses, toggleChapter, toggleChapterText,
    setLanguage, setModel, formatKeys, themeKeys, setTheme, togglePreview, toggleAutoUpdate, toggleOnlineCatalog,
    checkUpdate, openLink, onFileChosen, chooseFile,
    pasteImage, removeFile, chooseFolder, convert, cancelConvert, newDocument, openFile,
    showInFolder, saveAs, copyText, copyDetails, askDownload, askDelete, startDownload,
    cancelDownload, deleteModel, dismissToast, toast, loadCatalog, openCatalog, addCatalogModel, openEdit,
    editName, pickIcon, resetLabel, saveLabel,
  };
})();
