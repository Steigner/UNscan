/* A stand-in for the Python side, used only by scripts/web_snapshot.py to draw the page in a
 * plain browser. The data comes from mock-data.js (generated from the real Python code).
 * The URL hash picks the screen: #ready, #converting, #done, #error, #settings, #dark ... */
(function () {
  'use strict';

  const D = window.MOCK_DATA;
  const flags = new Set(location.hash.replace('#', '').split(','));
  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const models = {
    hare: { installed: !flags.has('nohare'), size_mb: 562, builtin: true },
    turtle: { installed: flags.has('turtle'), size_mb: 2657, builtin: true },
  };
  if (flags.has('extra')) {
    models.granite_docling = {
      installed: true, builtin: false, size_mb: 525, name: 'Granite-Docling-258M', params: '258M',
      note: 'Tiny page reader from IBM that writes Docling\'s own format.', license: 'apache-2.0', fit: 'light',
    };
  }
  // The plan the real bridge returns: the cleaned name, the free file name and whether it was numbered.
  const plan = (fmt, name) => {
    const stem = (name || '').trim() || D.stem;
    return {
      folder: folder, stem, name: fmt === 'preview' ? '' : `${stem}.${fmt}`,
      renamed: flags.has('renamed') && fmt !== 'preview',
    };
  };
  let folder = D.folder;
  let format = flags.has('xlsx') ? 'xlsx' : flags.has('fmt-preview') ? 'preview' : 'docx';
  let typedName = '';
  const labels = flags.has('labels') ? { hare: { name: 'Moje rychlé', icon: '🦊' }, granite_docling: { name: 'Malá kachna', icon: '🦆' } } : {};
  let phase = 'idle';
  let downloaded = 0;
  let downloading = '';
  // The options of Fast: 'easyocr', 'fasttables' and 'formulas' choose them, 'mac' offers macOS Vision.
  const fast = {
    reader: flags.has('easyocr') ? 'easyocr' : 'rapidocr_small', tables: flags.has('fasttables') ? 'fast' : 'accurate',
    formulas: flags.has('formulas'),
  };
  const addons = {
    rapidocr_medium: { installed: false, size_mb: 139 }, easyocr: { installed: flags.has('easyocr'), size_mb: 153 },
    codeformula: { installed: flags.has('formulas'), size_mb: 640 },
  };
  const readers = ['rapidocr_small', 'rapidocr_medium', 'easyocr', ...(flags.has('mac') ? ['macos_vision'] : [])];
  const fastState = () => ({ fast: { ...fast }, addons, readers });
  const SETTING = { fast_reader: 'reader', fast_tables: 'tables', fast_formulas: 'formulas' };

  if (flags.has('dark') || flags.has('light')) {
    const real = window.matchMedia.bind(window);
    window.matchMedia = (query) => (query.includes('prefers-color-scheme')
      ? { matches: flags.has('dark'), addEventListener() {}, media: query } : real(query));
  }

  // Headless Edge draws no frames while its virtual clock runs, so the page would not be redrawn
  // between the steps of the click-through below; timers work.
  if (flags.has('flows') || flags.has('fastflow')) window.requestAnimationFrame = (callback) => setTimeout(callback, 16);

  window.pywebview = {
    api: {
      bootstrap: async () => ({
        app_name: 'UNscan', version: '0.1.0', platform: 'win32', paste: 'Ctrl+V',
        support_embed: 'https://ko-fi.com/steigner/?hidefeed=true&widget=true&embed=true&preview=true',
        language: D.language, languages: D.languages, texts: D.texts[D.language],
        settings: {
          model: flags.has('turtle') ? 'turtle' : 'hare',
          output_format: format,
          auto_update: false, online_catalog: flags.has('online'),
          theme: flags.has('theme-dark') ? 'dark' : flags.has('theme-light') ? 'light' : 'system',
        },
        labels, icons: D.icons, models, models_path: 'C:\\Users\\Jana\\AppData\\Local\\UNscan\\models',
        ...fastState(),
      }),
      set_fast_option: async (name, value) => { fast[SETTING[name]] = value; return fastState(); },
      set_language: async (code) => { D.language = code; return { texts: D.texts[code] }; },
      set_option: async (name, value) => { if (name === 'output_format') format = value; return {}; },
      // 'unreachable' imitates a failed request for the website's model list.
      catalog: async () => flags.has('unreachable') ? { error: 'catalog.failed' } : ({
        models: D.catalog.map((m) => ({ ...m, installed: Boolean(models[m.id]) })),
      }),
      set_model_label: async (id, name, icon) => { if (name || icon) labels[id] = { name, icon }; else delete labels[id]; return { labels }; },
      notice: async () => D.notice,
      open_link: async () => {},
      check_update: async () => ({ state: 'latest' }),
      choose_file: async () => ({ file: D.file, ...plan(format, '') }),
      paste_image: async () => ({ error: 'error.clipboard_empty', details: '' }),
      clear: async () => { phase = 'idle'; return {}; },
      choose_folder: async (name) => { folder = 'C:\\Users\\Jana\\Desktop'; return plan(format, name); },
      plan: async (fmt, name) => plan(fmt, name),
      start_convert: async (model, fmt, name) => {
        format = fmt; typedName = name;
        phase = flags.has('error') ? 'error' : flags.has('converting') ? 'converting' : 'done';
        return {};
      },
      poll: async () => {
        await sleep(80);
        if (phase === 'converting') return { phase, elapsed: 7.4, stage: flags.has('pages') ? 'converting' : 'loading_models', page: 2, total_pages: 5 };
        if (phase === 'error') return { phase, error: { key: 'error.generic', details: 'Traceback (most recent call last): ...' } };
        const unsaved = flags.has('unsaved') || format === 'preview';
        return { phase: 'done', seconds: 4.2, saved: unsaved ? null : `${folder}\\${plan(format, typedName).name}`,
          save_error: flags.has('unsaved') ? { key: 'result.no_tables', details: '' } : null,
          html: D.html, text: D.text, has_tables: true };
      },
      cancel: async () => { phase = 'idle'; return {}; },
      save_as: async (fmt) => ({ name: 'Tab. 1.5.' + fmt, path: `${folder}\\Tab. 1.5.${fmt}` }),
      open_saved: async () => ({}),
      show_saved: async () => ({}),
      download_model: async (id) => { downloaded = 0; downloading = id; return {}; },
      download_status: async () => {
        await sleep(50);
        downloaded = flags.has('dlerror') ? downloaded : Math.min(1, downloaded + 0.2);
        // The click-through finishes a download of a part of the options of Fast.
        if (flags.has('fastflow') && downloading.startsWith('fast_')) {
          addons[downloading.slice(5)].installed = true;
          return { state: 'done', progress: 1, models, ...fastState() };
        }
        return { state: flags.has('dlerror') ? 'error' : 'running', speed: 'turtle', progress: flags.has('dlerror') ? 0.3 : 0.45, models, ...fastState() };
      },
      cancel_download: async () => ({ models }),
      delete_model: async (id) => {
        if (id.startsWith('fast_')) addons[id.slice(5)].installed = false;
        if (id === 'fast_easyocr' || id === 'fast_rapidocr_medium') fast.reader = 'rapidocr_small';
        delete models[id]; delete labels[id]; return { models, labels, ...fastState() };
      },
    },
  };

  /* Drive the page into the requested state once it has started. */
  window.addEventListener('load', async () => {
    await sleep(150);
    const act = window.OTG.act;
    const wantsFile = ['ready', 'converting', 'done', 'error', 'unsaved', 'settings', 'model-menu', 'lang-menu',
      'export-menu', 'delete', 'confirm', 'downloading', 'toast', 'open', 'catalog', 'edit', 'catalog-confirm', 'renamed', 'typed']
      .some((name) => flags.has(name));
    if (wantsFile) act.onFileChosen({ file: D.file, ...plan(format, '') });
    await sleep(60);
    if (flags.has('typed')) { act.typeName('Moje smlouva'); await sleep(400); }
    if (['converting', 'done', 'error', 'unsaved', 'export-menu', 'open'].some((n) => flags.has(n))) await act.convert();
    await sleep(500);
    if (flags.has('open')) act.togglePreview();
    if (flags.has('licenses')) await act.showLicenses();
    if (flags.has('licenses-open')) { act.toggleChapter(0); act.toggleChapter(1); act.toggleChapterText(1); }
    if (flags.has('settings')) act.openSettings();
    if (flags.has('support')) act.openSupport();
    if (flags.has('model-menu')) act.toggleMenu('model');
    if (flags.has('lang-menu')) act.toggleMenu('lang');
    if (flags.has('export-menu')) act.toggleMenu('export');
    if (flags.has('delete')) act.askDelete('hare');
    if (flags.has('confirm')) act.askDownload('turtle', false);
    if (flags.has('downloading')) { act.askDownload('turtle', false); await sleep(80); await act.startDownload('turtle', false); }
    if (flags.has('toast')) act.toast('ok', 'Uloženo jako Tab. 1.5.xlsx');
    if (flags.has('catalog')) { act.openCatalog(); }
    if (flags.has('catalog-confirm')) { await act.loadCatalog(); act.addCatalogModel(window.MOCK_DATA.catalog[0]); }
    if (flags.has('edit')) { act.openSettings(); await sleep(60); act.openEdit('hare'); }
    if (flags.has('fast-options')) { act.openSettings(); await sleep(60); act.openFastOptions(); }
    if (flags.has('fast-confirm')) { act.openFastOptions(); await sleep(60); act.chooseFastOption('formulas', 'on'); }
    if (flags.has('fast-delete')) { act.openFastOptions(); await sleep(60); act.askDeleteAddon('codeformula'); }
    if (flags.has('flows')) await clickThrough();
    if (flags.has('fastflow')) await fastFlow();
  });

  /* Choose, download and delete options of Fast as a user would and print what happened (#fastflow). */
  async function fastFlow() {
    const S = window.OTG.state;
    const click = async (name) => {
      const element = document.querySelector(`[data-f="${name}"]`);
      if (!element) throw new Error(`no ${name}`);
      element.click();
      await sleep(120);
    };
    const log = [];
    try {
      window.OTG.act.openSettings();
      await sleep(60);
      await click('fast-options');
      log.push(`opened: ${S.modal.type}`);
      await click('fo-tables-fast');
      log.push(`tables = ${S.fast.tables}, checked = ${document.querySelector('[data-f="fo-tables-fast"]').getAttribute('aria-checked')}`);
      await click('fo-reader-easyocr');
      log.push(`easyocr asks: ${S.modal.type} ${S.modal.model}`);
      await click('modal-no');
      log.push(`declined, back in: ${S.modal.type}, reader = ${S.fast.reader}`);
      await click('fo-reader-easyocr');
      await click('modal-yes');
      await sleep(700);
      log.push(`downloaded, back in: ${S.modal && S.modal.type}, reader = ${S.fast.reader}, installed = ${S.addons.easyocr.installed}`);
      await click('fdel-easyocr');
      log.push(`delete asks: ${S.modal.type} ${S.modal.model}`);
      await click('modal-yes');
      await sleep(100);
      log.push(`deleted, back in: ${S.modal.type}, reader = ${S.fast.reader}, installed = ${S.addons.easyocr.installed}`);
      await click('modal-no');
      log.push(`closed: modal = ${S.modal}, help = ${document.querySelector('.help').textContent}`);
    } catch (error) {
      log.push(`ERROR ${error.message}`);
    }
    const box = document.createElement('pre');
    Object.assign(box.style, { position: 'fixed', left: '0', top: '60px', zIndex: '999', background: '#fff', color: '#000', margin: '0', padding: '8px', font: '12px monospace', whiteSpace: 'pre-wrap' });
    box.textContent = log.join('\n');
    document.body.append(box);
  }

  /* Click through the form as a user would and print what happened on the page (#flows).
   * The screenshot then shows whether every step ran without an error. */
  async function clickThrough() {
    const S = window.OTG.state;
    const click = async (selector) => {
      const element = document.querySelector(selector);
      if (!element) throw new Error(`nothing matches ${selector}`);
      element.click();
      await sleep(250);
    };
    const log = [];
    try {
      window.OTG.act.onFileChosen({ file: D.file, ...plan(format, '') });
      await sleep(100);
      await click('[data-f="fmt-preview"]');
      log.push(`preview: name field hidden = ${!document.getElementById('out-name')}, button = ${document.querySelector('[data-f="convert"]').textContent}`);
      await click('[data-f="fmt-docx"]');
      const input = document.getElementById('out-name');
      input.value = 'Smlouva.docx';
      input.dispatchEvent(new Event('input'));
      await sleep(400);
      input.dispatchEvent(new Event('change'));
      await sleep(300);
      log.push(`typed: stem = ${S.outStem}, planned = ${S.outName}, field = ${document.getElementById('out-name').value}`);
      await click('[data-f="folder"]');
      log.push(`folder = ${S.folder}`);
      await click('[data-f="convert"]');
      await sleep(900);
      log.push(`step = ${S.step}, saved = ${S.result && S.result.saved}, preview open = ${S.previewOpen}`);
      await click('[data-f="preview"]');
      log.push(`preview open = ${S.previewOpen}, document drawn = ${Boolean(document.querySelector('.pv .paper'))}`);
      await click('[data-f="more"]');
      log.push(`save-as menu = ${[...document.querySelectorAll('.menu .mi')].map((m) => m.textContent).join(' | ')}`);
    } catch (error) {
      log.push(`ERROR ${error.message}`);
    }
    const box = document.createElement('pre');
    box.id = 'flows';
    Object.assign(box.style, { position: 'fixed', left: '0', top: '60px', zIndex: '999', background: '#fff', color: '#000', margin: '0', padding: '8px', font: '12px monospace', whiteSpace: 'pre-wrap' });
    box.textContent = log.join('\n');
    document.body.append(box);
  }
})();
