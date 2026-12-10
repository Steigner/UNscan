/* Start-up, drawing the page and the global events. */
(function () {
  'use strict';

  const { h, clear, state: S, set } = window.OTG;
  const $ = (id) => document.getElementById(id);
  const systemDark = window.matchMedia('(prefers-color-scheme: dark)');
  let pendingFocus = null;
  let pasteTimer = null;
  const PASTE_WAIT_MS = 150;

  /** Move focus to the element with this data-f name after the next draw. */
  OTG.restoreFocus = (name) => {
    pendingFocus = name;
  };

  function mainContent() {
    const v = OTG.views;
    if (S.step === 'converting') return [v.convertingView(), v.convertingFooter()];
    if (S.step === 'done') return [v.doneView(), v.doneFooter()];
    return [v.formView(), v.formFooter()];
  }

  function fill(node, children) {
    clear(node).append(...children.flat().filter(Boolean));
  }

  function keepScroll(selector) {
    const el = document.querySelector(selector);
    return el ? () => { const again = document.querySelector(selector); if (again) again.scrollTop = el.scrollTop; } : () => {};
  }

  function focusAfterDraw(previous) {
    // The user is typing in the Ko-fi form: do not take the focus away from it.
    if (document.activeElement && document.activeElement.tagName === 'IFRAME') return;
    const wanted = pendingFocus || previous;
    pendingFocus = null;
    const overlay = [...document.querySelectorAll('.panel, .modal')].pop();
    let target = wanted ? document.querySelector(`[data-f="${wanted}"]`) : null;
    if (overlay && !(target && overlay.contains(target))) {
      target = overlay.querySelector('[data-f]') || overlay.querySelector('button');
    }
    if (!target && S.menu) {
      const menu = document.querySelector('.menu, .hmenu');
      target = menu && (menu.querySelector('.sel') || menu.querySelector('.mi'));
    }
    if (target && target !== document.activeElement) {
      target.focus({ preventScroll: true });
      // A field drawn again keeps what the user typed; the cursor goes to the end of it.
      if (target.tagName === 'INPUT' && target.type === 'text') target.setSelectionRange(target.value.length, target.value.length);
    }
  }

  function render() {
    applyTheme();
    const active = document.activeElement;
    const previous = active && active.dataset ? active.dataset.f : null;
    const restoreMain = keepScroll('.main');
    const restorePreview = keepScroll('.pv');
    const restoreCatalog = keepScroll('.cat-list');
    const restoreLicences = keepScroll('.lic-list');
    const restoreSources = keepScroll('.srcs');
    const [content, footer] = mainContent();
    document.body.dataset.step = S.step;
    fill($('hdr'), OTG.views.header());
    fill($('main'), [content]);
    fill($('ftr'), footer);
    fill($('layer'), OTG.views.layer());
    OTG.views.syncSupport($('support'));
    const modal = Boolean(S.panel || S.modal);
    for (const id of ['hdr', 'main', 'ftr']) $(id).toggleAttribute('inert', modal);
    restoreMain();
    restorePreview();
    restoreCatalog();
    restoreLicences();
    restoreSources();
    // The settings panel stays under the name dialog; only the top layer takes the keyboard.
    const panel = document.querySelector('.panel');
    if (panel) panel.toggleAttribute('inert', Boolean(S.modal));
    focusAfterDraw(previous);
  }

  function closestMenuRoot(node) {
    return node.closest ? node.closest('[data-menu-root]') : null;
  }

  function onKeyDown(event) {
    const mod = event.ctrlKey || event.metaKey;
    // In a text field, Ctrl+V pastes text and Ctrl+O is not ours either.
    const typing = event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement;
    // A reload would drop the page state while Python still holds the file and the job.
    if (event.key === 'F5' || (mod && event.key.toLowerCase() === 'r')) {
      event.preventDefault();
    } else if (event.key === 'Escape') {
      if (S.modal || S.panel || S.menu) {
        event.preventDefault();
        const trigger = S.menu ? { lang: 'lang', model: 'model', export: 'more' }[S.menu] : null;
        OTG.act.closeOverlay();
        if (trigger) OTG.restoreFocus(trigger);
      }
    } else if (mod && !typing && event.key.toLowerCase() === 'v' && !S.modal && !S.panel) {
      expectPaste();
    } else if (mod && !typing && event.key.toLowerCase() === 'o' && !S.modal && !S.panel) {
      event.preventDefault();
      OTG.act.chooseFile();
    } else if (S.menu && ['ArrowDown', 'ArrowUp'].includes(event.key)) {
      const items = [...document.querySelectorAll('.menu .mi, .hmenu .mi')];
      if (!items.length) return;
      event.preventDefault();
      const at = items.indexOf(document.activeElement);
      const step = event.key === 'ArrowDown' ? 1 : -1;
      items[(at + step + items.length) % items.length].focus();
    }
  }

  /** Ctrl+V or ⌘V pressed with nothing to type in: the `paste` event normally follows at once.
   * If a browser engine sends none for a page without a text field, the image is pasted after all. */
  function expectPaste() {
    clearTimeout(pasteTimer);
    pasteTimer = setTimeout(OTG.act.pasteImage, PASTE_WAIT_MS);
  }

  /** A link (or several) on the clipboard is added; anything else is asked from Python as an image. */
  function onPaste(event) {
    clearTimeout(pasteTimer);
    const target = event.target;
    const typing = target instanceof HTMLInputElement || target instanceof HTMLTextAreaElement;
    if (typing || S.modal || S.panel) return;
    event.preventDefault();
    const text = event.clipboardData ? event.clipboardData.getData('text/plain') : '';
    if (/https?:\/\/\S/i.test(text)) OTG.act.addLinks(text);
    else OTG.act.pasteImage();
  }

  function onDocumentClick(event) {
    if (S.menu && !closestMenuRoot(event.target)) set({ menu: null });
  }

  function watchDrag() {
    let depth = 0;
    const hasFiles = (event) => event.dataTransfer && [...event.dataTransfer.types].includes('Files');
    window.addEventListener('dragenter', (event) => {
      if (!hasFiles(event)) return;
      depth++;
      if (!S.dragging) set({ dragging: true });
    });
    window.addEventListener('dragleave', () => {
      depth = Math.max(0, depth - 1);
      if (!depth && S.dragging) set({ dragging: false });
    });
    window.addEventListener('dragover', (event) => event.preventDefault());
    // Python reads the dropped path itself; here we only reset the highlight, in the capture phase
    // because pywebview stops the event from bubbling.
    window.addEventListener('drop', (event) => {
      event.preventDefault();
      depth = 0;
      set({ dragging: false });
    }, true);
  }

  /** Light or dark: the user's choice, or the operating system's when the choice is "system". */
  function applyTheme() {
    const dark = S.theme === 'dark' || (S.theme === 'system' && systemDark.matches);
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  }

  function watchTheme() {
    applyTheme();
    systemDark.addEventListener('change', applyTheme);
  }

  async function init() {
    const boot = await window.pywebview.api.bootstrap();
    OTG.i18n.setLanguage(boot.language, boot.texts);
    document.title = boot.app_name;
    const { model, output_format: format, auto_update: autoUpdate,
      online_catalog: onlineCatalog, theme } = boot.settings;
    set({
      ready: true,
      app: { name: boot.app_name, version: boot.version, paste: boot.paste, modelsPath: boot.models_path, supportEmbed: boot.support_embed },
      languages: boot.languages, lang: boot.language, folder: boot.folder,
      model, format, autoUpdate, onlineCatalog, theme, models: boot.models, labels: boot.labels,
      icons: boot.icons, fast: boot.fast, addons: boot.addons, readers: boot.readers,
    });
    if (!boot.models.hare.installed) OTG.act.askDownload('hare', false);
    if (autoUpdate) OTG.act.checkUpdate(false);
  }

  OTG.onRender(render);
  OTG.onFilesDropped = (id) => { OTG.act.onFilesDropped(id); };
  watchTheme();
  watchDrag();
  document.addEventListener('keydown', onKeyDown);
  document.addEventListener('paste', onPaste);
  // The browser's own menu (reload, print, save as) does not belong in an app.
  document.addEventListener('contextmenu', (event) => event.preventDefault());
  document.addEventListener('click', onDocumentClick);
  // pywebview announces its bridge with this event; the page may also load after it fired.
  if (window.pywebview && window.pywebview.api && window.pywebview.api.bootstrap) init();
  else window.addEventListener('pywebviewready', init);
})();
