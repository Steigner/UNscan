/* The single state object and a render scheduler. */
(function () {
  'use strict';

  const state = {
    ready: false,
    app: { name: 'Unscan', version: '', paste: 'Ctrl+V', modelsPath: '', supportEmbed: '' },
    languages: {},
    lang: 'en',
    step: 'empty', // empty | ready | converting | done | error
    file: null, // what Python said about the chosen file
    thumb: null, // the <img> element for the preview, created once per file
    model: 'hare',
    format: 'docx',
    folder: '',
    defaultFolder: '',
    outName: '',
    models: { hare: { installed: false, size_mb: 0 }, turtle: { installed: false, size_mb: 0 } },
    labels: {}, // the user's name and picture per model: { id: { name, icon } }
    icons: [], // the pictures the user may choose from
    catalog: { state: 'idle', source: '', models: [] }, // idle | loading | ready | error
    menu: null, // lang | model | export
    panel: null, // settings
    modal: null, // { type: confirm | downloading | delete | licenses | support | catalog | edit, ... }
    busy: { elapsed: 0, stage: 'loading_models', page: null, total: null },
    result: null,
    paper: null, // the sanitised preview element, created once per result
    tab: 'doc',
    error: null, // { key, details }
    toast: null, // { kind, text, action }
    autoUpdate: false,
    onlineCatalog: false, // Read the project's model list only after the user opts in.
    theme: 'system', // system | light | dark
    dragging: false,
  };

  // Every output format, in the order of the form; the same list as settings.OUTPUT_FORMATS.
  const formats = ['docx', 'xlsx', 'odt', 'ods', 'txt', 'md'];

  let scheduled = false;
  let renderer = null;

  /** Register the function that redraws the whole page. */
  function onRender(fn) {
    renderer = fn;
  }

  /** Merge changes into the state and redraw on the next frame. */
  function set(patch) {
    Object.assign(state, patch);
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(() => {
      scheduled = false;
      if (renderer) renderer();
    });
  }

  window.OTG = window.OTG || {};
  Object.assign(window.OTG, { state, set, onRender, formats });
})();
