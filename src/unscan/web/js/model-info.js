/* What the page shows about a model: its name, picture and a short line saying what it is.
 *
 * A model is one of the two built-in ones (hare, turtle) or one the user added from the catalogue.
 * The user may rename any of them and choose a picture, kept in S.labels. The parts some options
 * of Fast need (add-ons, S.addons) are downloaded and deleted like models, as "fast_<add-on>". */
(function () {
  'use strict';

  const { h, state: S } = window.OTG;
  const t = (key, values) => OTG.i18n.t(key, values);
  const BUILTIN_IMG = { hare: 'img/hare.png', turtle: 'img/turtle.png' };
  const DEFAULT_ICON = '🧩';
  const ADDON = 'fast_';
  /** The add-on each option of Fast needs; the other choices come with Fast. */
  const NEEDS = { reader: { rapidocr_medium: 'rapidocr_medium', easyocr: 'easyocr' }, formulas: { on: 'codeformula' } };
  const ADDON_NAMES = { rapidocr_medium: () => t('fast.reader_medium'), easyocr: () => 'EasyOCR', codeformula: () => 'CodeFormulaV2' };

  const isBuiltin = (id) => Object.prototype.hasOwnProperty.call(BUILTIN_IMG, id);
  const label = (id) => S.labels[id] || {};
  const known = (id) => S.models[id] || {};
  const addonOf = (id) => (id.startsWith(ADDON) && ADDON_NAMES[id.slice(ADDON.length)] ? id.slice(ADDON.length) : null);
  const addonFor = (group, value) => (NEEDS[group] || {})[value] || null;

  /** The user's name for the model, or its own name. */
  function name(id) {
    if (addonOf(id)) return ADDON_NAMES[addonOf(id)]();
    if (label(id).name) return label(id).name;
    return isBuiltin(id) ? t(`model.${id}.name`) : known(id).name || id;
  }

  /** The model's download size as text, for example "562 MB". */
  function sizeText(id) {
    const addon = addonOf(id);
    return OTG.i18n.megabytes((addon ? S.addons[addon] || {} : known(id)).size_mb || 0);
  }

  /** The user's picture, the built-in picture, or a neutral one. */
  function icon(id) {
    if (label(id).icon) return h('span', { class: 'emoji mimg', 'aria-hidden': 'true' }, label(id).icon);
    if (isBuiltin(id)) return h('img', { class: 'mimg', src: BUILTIN_IMG[id], alt: '' });
    return h('span', { class: 'emoji mimg', 'aria-hidden': 'true' }, DEFAULT_ICON);
  }

  /** One short line under the name: what the built-in model is for, or the size of an added one. */
  function about(id) {
    if (isBuiltin(id)) return t(`model.${id}.desc`, { size: sizeText(id) });
    return [known(id).params, sizeText(id)].filter(Boolean).join(' · ');
  }

  /** The small note on what an added model is; empty for the built-in ones. */
  function note(id) {
    if (isBuiltin(id)) return '';
    const model = known(id);
    return (model.notes || {})[S.lang] || model.note || '';
  }

  /** The models the user can pick: both built-in ones, then the downloaded extra ones. */
  const shown = () => Object.keys(S.models).filter((id) => isBuiltin(id) || S.models[id].installed);

  window.OTG.modelInfo = { isBuiltin, name, sizeText, icon, about, note, shown, addonOf, addonFor };
})();
