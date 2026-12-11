/* A stand-in for the Python side, used only by scripts/web_snapshot.py to draw the page in a
 * plain browser. The data comes from mock-data.js (generated from the real Python code).
 * The URL hash picks the screen: #ready, #converting, #done, #error, #settings, #dark ...
 * Several inputs: #multi (PDF, PNG, link), #link (one link), #many (8 inputs), #dl-link
 * (downloading), #skipped (a warning toast), #inputflow and #dropflow (click-throughs). */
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
    const stem = (name || '').trim() || defaultStem();
    const collision = flags.has('planflow') && fmt === 'docx';
    const nameForFormat = `${stem}${collision ? ' (2)' : ''}.${fmt}`;
    return {
      folder, stem, name: fmt === 'preview' || !sources.length ? '' : nameForFormat,
      renamed: collision || (flags.has('renamed') && fmt !== 'preview'),
    };
  };
  // The inputs, kept like Python keeps them; every call that changes them answers with the whole list.
  const MAX = 50;
  let sources = [];
  const drops = new Map();
  let counter = 0;
  const base = () => D.file || { name: 'scan.png', kind: 'PNG', size: 655000, width: 954, height: 772, thumbnail: '', pasted: false };
  const fileItem = (name, kind) => ({ ...base(), id: 's' + (++counter), name, kind: kind || 'PNG', url: null, pasted: false,
    ...(kind === 'PDF' ? { width: null, height: null, size: 1240000 } : {}) });
  const label = (url) => url.replace(/^https?:\/\//i, '').replace(/\/$/, '');
  const linkItem = (url) => ({ id: 's' + (++counter), name: label(url), kind: 'LINK', url, size: null, width: null, height: null,
    thumbnail: '', pasted: false });
  function defaultStem() {
    const first = sources[0];
    if (!first) return '';
    if (first.kind !== 'LINK') return first.name.replace(/\.[^.]+$/, '');
    const last = new URL(first.url).pathname.split('/').filter(Boolean).pop();
    return last ? last.replace(/\.[^.]+$/, '') : new URL(first.url).hostname;
  }
  const answer = (skipped) => ({ sources: sources.map((item) => ({ ...item })), ...plan(format, ''), skipped });
  function seed() {
    if (flags.has('link')) sources = [linkItem('https://en.wikipedia.org/wiki/Optical_character_recognition')];
    else if (flags.has('many')) {
      sources = [fileItem('Annual report 2026 - final version with a very long name that does not fit.pdf', 'PDF'),
        fileItem('scan 1.png'), fileItem('scan 2.png'), linkItem('https://example.com/docs/report.pdf'),
        linkItem('https://www.example.org/a/very/long/path/that/goes/on/and/on/page.html?query=1&other=2'),
        fileItem('scan 3.png'), fileItem('scan 10.png'), { ...fileItem('Pasted screenshot'), pasted: true }];
    } else if (flags.has('multi')) {
      sources = [fileItem('scan 1.pdf', 'PDF'), fileItem('Tab. 1.5.png'), linkItem('https://example.com/docs/report.pdf')];
    } else if (flags.has('planflow') || flags.has('dropflow')) sources = [fileItem('a.png')];
    else sources = [fileItem(base().name, base().kind)];
    return answer(flags.has('skipped') ? 2 : 0);
  }
  const added = (items, skipped) => {
    const room = MAX - sources.length;
    if (!items.length || room <= 0) return { error: 'sources.too_many', details: '' };
    sources = sources.concat(items.slice(0, room));
    phase = 'idle';
    return answer((skipped || 0) + Math.max(0, items.length - room));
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
  if (['flows', 'fastflow', 'inputflow', 'raceflow', 'dropflow'].some((name) => flags.has(name))) {
    window.requestAnimationFrame = (callback) => setTimeout(callback, 16);
  }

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
        folder, ...fastState(),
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
      browser_sites: async () => ({ sites: ['bmedic.cz', 'wikipedia.org'] }),
      open_link: async () => {},
      check_update: async () => ({ state: 'latest' }),
      choose_file: async () => added([fileItem('scan ' + (counter + 1) + '.pdf', 'PDF'), fileItem('Tab. 1.5 (' + (counter + 2) + ').png')]),
      paste_image: async () => (flags.has('clipboard-image')
        ? added([{ ...fileItem('Pasted screenshot'), pasted: true }]) : { error: 'error.clipboard_empty', details: '' }),
      add_links: async (text) => {
        if (flags.has('slowadd')) await sleep(700); // Python still busy when Convert is clicked (#raceflow)
        const found = (text.match(/https?:\/\/[^\s]+/gi) || []).filter((url) => /^https?:\/\/[^/.]+\./i.test(url));
        const fresh = found.filter((url) => !sources.some((item) => item.url === url));
        if (!found.length) return { error: 'error.link_invalid', details: '' };
        if (!fresh.length) return { ...answer(found.length), changed: false };
        const result = added(fresh.map(linkItem), found.length - fresh.length);
        if (flags.has('planflow')) await sleep(700); // deliver the old format after it changes
        return result;
      },
      add_dropped: async (id, refuse) => {
        const item = drops.get(id);
        drops.delete(id);
        if (!item) return { cancelled: true };
        if (refuse || phase === 'converting') return { error: 'busy.refused', details: '' };
        return added([item]);
      },
      remove_source: async (id) => { sources = sources.filter((item) => item.id !== id); return answer(0); },
      move_source: async (id, step) => {
        const at = sources.findIndex((item) => item.id === id);
        const to = at + step;
        if (at >= 0 && to >= 0 && to < sources.length) [sources[at], sources[to]] = [sources[to], sources[at]];
        return answer(0);
      },
      clear: async () => { phase = 'idle'; sources = []; folder = D.folder; return answer(0); },
      choose_folder: async (name) => { folder = 'C:\\Users\\Jana\\Desktop'; return plan(format, name); },
      plan: async (fmt, name) => {
        const result = plan(fmt, name);
        if (flags.has('planflow') && fmt === 'docx') await sleep(1100);
        return result;
      },
      start_convert: async (model, fmt, name) => {
        if (!sources.length) return { error: 'error.unreadable', details: '' };
        format = fmt; typedName = name;
        phase = flags.has('error') ? 'error' : ['converting', 'dl-link', 'raceconv', 'dropflow']
          .some((name) => flags.has(name)) ? 'converting' : 'done';
        return {};
      },
      poll: async () => {
        await sleep(80);
        const total = sources.length;
        if (phase === 'idle') return { phase, ...answer(0) };
        if (phase === 'converting') {
          const stage = flags.has('dl-link') ? 'downloading' : flags.has('pages') ? 'converting' : 'loading_models';
          return { phase, elapsed: 7.4, stage, page: 2, total_pages: 5, source: Math.min(2, total), total_sources: total };
        }
        if (phase === 'error' && total > 2) {
          return { phase, error: { key: 'error.link_failed', details: 'HTTP 404', source: 3, source_name: sources[2].name } };
        }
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
    const wantsFile = ['multi', 'link', 'many', 'skipped', 'dl-link', 'ready', 'converting', 'done', 'error', 'unsaved', 'settings', 'model-menu', 'lang-menu',
      'export-menu', 'delete', 'confirm', 'downloading', 'toast', 'open', 'catalog', 'edit', 'catalog-confirm', 'renamed', 'typed']
      .some((name) => flags.has(name));
    if (wantsFile) act.onFileChosen(seed());
    await sleep(60);
    if (flags.has('typed')) { act.typeName('Moje smlouva'); await sleep(400); }
    if (['converting', 'done', 'error', 'unsaved', 'export-menu', 'open', 'dl-link'].some((n) => flags.has(n))) await act.convert();
    await sleep(500);
    if (flags.has('open')) act.togglePreview();
    if (flags.has('licenses')) await act.showLicenses();
    if (flags.has('licenses-open')) { act.toggleChapter(0); act.toggleChapter(1); act.toggleChapterText(1); }
    if (flags.has('settings')) act.openSettings();
    if (flags.has('support')) act.openSupport();
    if (flags.has('signins')) { act.openSettings(); await sleep(60); act.openSignIns(); }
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
    if (flags.has('inputflow')) await inputFlow();
    if (flags.has('fastflow')) await fastFlow();
    if (flags.has('raceflow')) await raceFlow();
    if (flags.has('dropflow')) await dropFlow();
  });

  /* Convert during a pending add. #planflow switches formats, #fmt-preview pastes a duplicate. */
  async function raceFlow() {
    const S = window.OTG.state;
    const log = [];
    try {
      window.OTG.act.onFileChosen(seed());
      await sleep(100);
      const adding = window.OTG.act.addLinks('https://slow.example.com/a.pdf');
      await sleep(100);
      log.push(`link pending: step = ${S.step}, inputs = ${S.sources.length}`);
      if (flags.has('planflow')) {
        await window.OTG.act.setFormat('md');
        await adding;
        await sleep(500); // the slower Word plan has also answered before Convert is clicked
        log.push(`before Convert: format = ${S.format}, plan = ${S.outName}`);
      }
      document.querySelector('[data-f="convert"]').click();
      await adding;
      await sleep(30);
      log.push(`after starting Convert: step = ${S.step}, inputs = ${S.sources.length}`);
      await sleep(900);
      log.push(`after the poll: step = ${S.step}, result = ${Boolean(S.result)}`);
      if (flags.has('planflow')) log.push(`plan = ${S.outName}, saved = ${S.result.saved}`);
      if (S.step === 'done' && S.format === 'preview') {
        const data = new DataTransfer();
        data.setData('text/plain', 'https://slow.example.com/a.pdf');
        document.body.dispatchEvent(new ClipboardEvent('paste', {
          clipboardData: data, bubbles: true, cancelable: true,
        }));
        await window.OTG.act.inQueue(() => {});
        log.push(`duplicate: step = ${S.step}, preview open = ${S.previewOpen}`);
        log.push(`toast = ${S.toast.text}`);
      }
      if (S.step === 'converting') {
        window.OTG.act.onFileChosen(answer(0)); // inject a stale list answer
        await sleep(300);
        log.push(`late answer while converting: step = ${S.step}, inputs = ${S.sources.length}`);
      }
    } catch (error) {
      log.push(`ERROR ${error.message}`);
    }
    const box = document.createElement('pre');
    box.id = 'flows';
    Object.assign(box.style, { position: 'fixed', left: '0', top: '60px', zIndex: '999', background: '#fff', color: '#000', margin: '0', padding: '8px', font: '12px monospace', whiteSpace: 'pre-wrap' });
    box.textContent = log.join('\n');
    document.body.append(box);
  }

  /* Simulate a native drop between polls and, separately, a job reset before the next poll. */
  async function dropFlow() {
    const { state: S, act } = window.OTG;
    const log = [];
    const names = () => S.sources.map((item) => item.name).join(' | ');
    try {
      act.onFileChosen(seed());
      await act.convert();
      await sleep(120);
      phase = 'done';
      drops.set(1, fileItem('refused.png'));
      window.OTG.onFilesDropped(1);
      await act.inQueue(() => {});
      log.push(`worker finished, page busy: ${S.step}, ${S.sources.length} inputs`);
      log.push(`toast = ${S.toast.text}`);
      await sleep(400);
      log.push(`next poll: ${S.step}, result = ${Boolean(S.result)}`);

      await act.convert();
      sources.push(fileItem('recovered.png'));
      phase = 'idle';
      await sleep(400);
      log.push(`idle recovery: ${S.step}, ${names()}`);

      drops.set(2, fileItem('accepted.png'));
      window.OTG.onFilesDropped(2);
      window.OTG.onFilesDropped(2);
      await act.inQueue(() => {});
      log.push(`drop consumed once: ${S.step}, ${names()}`);
    } catch (error) {
      log.push(`ERROR ${error.message}`);
    }
    const box = document.createElement('pre');
    box.id = 'flows';
    Object.assign(box.style, {
      position: 'fixed', left: '0', top: '60px', zIndex: '999', background: '#fff', color: '#000',
      margin: '0', padding: '8px', font: '12px monospace', whiteSpace: 'pre-wrap',
    });
    box.textContent = log.join('\n');
    document.body.append(box);
  }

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

  /* Add, paste, move and remove inputs as a user would and print what happened (#inputflow). */
  async function inputFlow() {
    const S = window.OTG.state;
    const log = [];
    const names = () => S.sources.map((item) => item.name).join(' | ');
    const click = async (name) => {
      const element = document.querySelector(`[data-f="${name}"]`);
      if (!element) throw new Error(`no ${name}`);
      element.click();
      await sleep(200);
    };
    const paste = async (target, text) => {
      const data = new DataTransfer();
      data.setData('text/plain', text);
      const event = new ClipboardEvent('paste', { clipboardData: data, bubbles: true, cancelable: true });
      target.dispatchEvent(event);
      await sleep(250);
      return event.defaultPrevented;
    };
    try {
      log.push(`start: step = ${S.step}, drop zone = ${Boolean(document.querySelector('[data-f="drop"]'))}`);
      const field = document.getElementById('link-in');
      field.value = 'https://example.com/docs/report.pdf';
      field.dispatchEvent(new Event('input'));
      field.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }));
      await sleep(300);
      log.push(`typed link + Enter: ${names()}; field now "${document.getElementById('link-in').value}"; focus = ${document.activeElement.dataset.f}`);
      const prevented = await paste(document.getElementById('link-in'), 'https://a.example.com/x\nhttps://b.example.com/y.png\n');
      log.push(`multi-line paste in the field: prevented = ${prevented}, ${S.sources.length} inputs`);
      log.push(`single address in the field: prevented = ${await paste(document.getElementById('link-in'), 'https://c.example.com/z')}`);
      document.activeElement.blur();
      await paste(document.body, 'https://d.example.com/page and https://e.example.com/page2');
      log.push(`global paste of links on body: ${S.sources.length} inputs, last = ${S.sources[S.sources.length - 1].name}`);
      await paste(document.body, 'no link here');
      log.push(`global paste of text without a link: toast = ${S.toast && S.toast.text}`);
      await click('dn-' + S.sources[0].id);
      log.push(`moved first down: ${names()}`);
      await click('up-' + S.sources[1].id);
      log.push(`moved it up again: ${names()}; focus = ${document.activeElement.dataset.f}`);
      await click('rm-' + S.sources[0].id);
      log.push(`removed first: ${S.sources.length} inputs; focus = ${document.activeElement.dataset.f}; name field = ${S.outStem}`);
      await click('add-files');
      log.push(`added files: ${S.sources.length} inputs`);
      while (S.sources.length) await click('rm-' + S.sources[0].id);
      log.push(`all removed: step = ${S.step}, focus = ${document.activeElement.dataset.f}`);
    } catch (error) {
      log.push(`ERROR ${error.message}`);
    }
    const box = document.createElement('pre');
    box.id = 'flows';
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
      window.OTG.act.onFileChosen(seed());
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
