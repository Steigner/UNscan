/* Texts and number formatting for the active language. */
(function () {
  'use strict';

  const state = { lang: 'en', texts: {} };

  function setLanguage(lang, texts) {
    state.lang = lang;
    state.texts = texts;
    document.documentElement.lang = lang;
  }

  /** Look up a message and fill its `{name}` placeholders. */
  function t(key, values) {
    const message = state.texts[key];
    if (message === undefined) return key;
    return message.replace(/\{(\w+)\}/g, (all, name) => (values && name in values ? values[name] : all));
  }

  function number(value, digits) {
    return new Intl.NumberFormat(state.lang, {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    }).format(value);
  }

  /** 4,2 s */
  function seconds(value) {
    return number(value, 1);
  }

  /** Model sizes come in decimal megabytes: 562 MB, 2,7 GB. */
  function megabytes(mb) {
    return mb >= 1000 ? number(mb / 1000, 1) + ' GB' : number(mb, 0) + ' MB';
  }

  /** File sizes in bytes: 655 kB. */
  function bytes(size) {
    if (size >= 1e6) return number(size / 1e6, 1) + ' MB';
    if (size >= 1e3) return number(size / 1e3, 0) + ' kB';
    return number(size, 0) + ' B';
  }

  /** 0:07 */
  function clock(totalSeconds) {
    const whole = Math.floor(totalSeconds);
    const minutes = Math.floor(whole / 60);
    return minutes + ':' + String(whole % 60).padStart(2, '0');
  }

  window.OTG = window.OTG || {};
  Object.assign(window.OTG, { i18n: { state, setLanguage, t, number, seconds, megabytes, bytes, clock } });
})();
