/* The inputs: files, pasted images and links, in the order they are combined. Loaded after
 * actions.js, which keeps the rest of what the user can do. */
(function () {
  'use strict';

  const { h, state: S, set } = window.OTG;
  const t = (key, values) => OTG.i18n.t(key, values);
  const api = () => window.pywebview.api;
  const MAX_SOURCES = 50; // the same limit as Python's: it sends no values with `sources.too_many`
  const ADDRESS = /https?:\/\/\S+/gi;
  let calls = Promise.resolve(); // list changes run one after the other, so the answers keep their order

  const busy = () => S.step === 'converting';

  function refuse() {
    OTG.act.toast('warn', t('busy.refused'));
  }

  /** Run one call after the ones before it: list changes and the start of a conversion share this queue. */
  function serial(call) {
    const next = calls.then(call, call);
    calls = next.then(() => {}, () => {});
    return next;
  }

  /** A list change. Once a conversion runs, Python refuses it, also one that waited in the queue. */
  function change(call) {
    if (busy()) return refuse();
    return serial(() => (busy() ? refuse() : call()));
  }

  function problem(result) {
    const values = { max: MAX_SOURCES };
    OTG.act.toast('error', t(result.error, values));
  }

  /** Make one <img> per source with a picture, once, and forget the ones that left the list. */
  function takeThumbs(sources) {
    const thumbs = {};
    for (const source of sources) {
      if (!source.thumbnail) continue;
      thumbs[source.id] = S.thumbs[source.id] || h('img', { src: source.thumbnail, alt: t('file.preview_alt') });
    }
    return thumbs;
  }

  /** Show the current inputs after a change or an idle poll. */
  function applySources(answer) {
    const sources = answer.sources;
    const typed = S.nameTyped && sources.length > 0;
    OTG.act.forgetJob();
    set({
      sources, thumbs: takeThumbs(sources), folder: answer.folder,
      outStem: typed ? S.outStem : answer.stem,
      outName: '', outRenamed: false, nameTyped: typed,
      step: sources.length ? 'ready' : 'empty', result: null, paper: null, error: null, menu: null,
    });
    OTG.act.refreshPlan();
  }

  function onFileChosen(answer) {
    if (busy() || !answer || answer.cancelled) return;
    if (answer.error) return problem(answer);
    if (answer.changed !== false) applySources(answer);
    if (answer.skipped > 0) OTG.act.toast('warn', t('sources.skipped', { count: answer.skipped }));
  }

  function chooseFile() {
    return change(async () => onFileChosen(await api().choose_file()));
  }

  function pasteImage() {
    return change(async () => onFileChosen(await api().paste_image()));
  }

  /** Consume the drop through the same queue, including when it must be discarded. */
  function onFilesDropped(id) {
    const wasBusy = busy();
    return serial(async () => {
      const answer = await api().add_dropped(id, wasBusy || busy());
      if (answer.error === 'busy.refused') return refuse();
      onFileChosen(answer);
    });
  }

  /** Add every http(s) address in `text` (one per line or word); true on success. */
  function addLinks(text) {
    return change(async () => {
      const answer = await api().add_links(text);
      if (busy()) return false; // the field keeps the text: nothing was added to the page
      onFileChosen(answer);
      return Boolean(answer && !answer.error && !answer.cancelled);
    });
  }

  /** Remember what is typed in the link field; the page is not redrawn while the user types. */
  function typeLink(value) {
    S.linkText = value;
  }

  async function addLinkFromField() {
    const text = S.linkText.trim();
    if (!text) return;
    OTG.restoreFocus('link-in');
    if (await addLinks(text)) set({ linkText: '' });
  }

  /** Chromium strips the line breaks of pasted text in a one-line field; pasted lists go to Python whole. */
  function pasteIntoLink(event) {
    const text = (event.clipboardData && event.clipboardData.getData('text/plain')) || '';
    const several = (text.match(ADDRESS) || []).length > 1;
    if (!/[\r\n]/.test(text.trim()) && !several) return;
    event.preventDefault();
    OTG.restoreFocus('link-in');
    addLinks(text);
  }

  /** Move an input one place up (-1) or down (+1) and keep the focus on a button that still works. */
  function moveSource(id, step) {
    return change(async () => {
      const answer = await api().move_source(id, step);
      if (busy()) return;
      if (answer.error) return problem(answer);
      const at = answer.sources.findIndex((source) => source.id === id);
      const last = answer.sources.length - 1;
      const stays = step < 0 ? (at === 0 ? 'dn-' : 'up-') : (at === last ? 'up-' : 'dn-');
      OTG.restoreFocus(stays + id);
      applySources(answer);
    });
  }

  function removeSource(id) {
    return change(async () => {
      const before = S.sources.findIndex((source) => source.id === id);
      const answer = await api().remove_source(id);
      if (busy()) return;
      if (answer.error) return problem(answer);
      // The focus goes to the input that took the place of the removed one.
      const next = answer.sources[Math.min(before, answer.sources.length - 1)];
      OTG.restoreFocus(next ? 'rm-' + next.id : 'drop');
      applySources(answer);
    });
  }

  /** Forget every input and any result: "New document". */
  function clearSources() {
    return serial(async () => {
      applySources(await api().clear());
      OTG.restoreFocus('drop');
    });
  }

  Object.assign(window.OTG.act, {
    onFileChosen, inQueue: serial, chooseFile, pasteImage, addLinks, typeLink,
    addLinkFromField, pasteIntoLink,
    moveSource, removeSource, clearSources, onFilesDropped, applySources,
  });
})();
