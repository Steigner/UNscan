/* The single state object and a render scheduler. */
(function () {
  'use strict';

  const state = {
    ready: false,
    app: { name: 'UNscan', version: '', paste: 'Ctrl+V', modelsPath: '', supportEmbed: '' },
    languages: {},
    lang: 'en',
    step: 'empty', // empty | ready | converting | done | error
    file: null, // what Python said about the chosen file
    thumb: null, // the <img> element for the preview, created once per file
    model: 'hare',
    format: 'docx',
    folder: '',
    defaultFolder: '',
    outStem: '', // the file name as the user typed it, without the extension
    outName: '', // the free file name Python planned, with the extension
    outRenamed: false, // that file name exists already, so Python added a number
    models: { hare: { installed: false, size_mb: 0 }, turtle: { installed: false, size_mb: 0 } },
    labels: {}, // the user's name and picture per model: { id: { name, icon } }
    fast: { reader: 'rapidocr_small', tables: 'accurate', formulas: false }, // the options of Fast
    addons: {}, // the parts some options need: { id: { installed, size_mb } }
    readers: ['rapidocr_small'], // the text readers this computer can run
    icons: [], // the pictures the user may choose from
    catalog: { state: 'idle', models: [] }, // idle | loading | ready | error
    menu: null, // lang | model | export
    panel: null, // settings
    modal: null, // { type: confirm | downloading | delete | licenses | support | catalog | edit | fast, ... }
    // licenses: { notice, open: [chapter numbers that are unfolded], full: [chapters showing their text] }
    busy: { elapsed: 0, stage: 'loading_models', page: null, total: null },
    result: null,
    paper: null, // the sanitised preview element, created once per result
    previewOpen: false, // the document preview is folded away until the user opens it
    error: null, // { key, details }
    toast: null, // { kind, text, action }
    autoUpdate: false,
    onlineCatalog: false, // Read the project's model list only after the user opts in.
    theme: 'system', // system | light | dark
    dragging: false,
  };

  // Every output choice, in the order of the form; the same list as settings.OUTPUT_CHOICES.
  // The last one, "preview", saves no file.
  const formats = ['docx', 'xlsx', 'odt', 'ods', 'txt', 'md', 'preview'];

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
