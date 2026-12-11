/* The bar of the UNscan browser, added to every page it shows, and the preview of a capture.
 * It lives in a closed shadow root, so the page's styles do not reach it. It calls nothing in
 * the app: it leaves messages that Python picks up with take(). */
(function () {
  'use strict';
  if (window.__unscan) return;

  const T = window.__unscanTexts;
  const CSS = `
    :host { all: initial !important; }
    * { box-sizing: border-box; font: 14px/20px system-ui, sans-serif; }
    .bar, .shrunk { position: fixed; bottom: 12px; z-index: 2147483647; display: flex; gap: 4px;
      align-items: center; padding: 6px; background: #161616; color: #fff;
      box-shadow: 0 4px 16px rgba(0, 0, 0, 0.4); }
    .bar { left: 50%; transform: translateX(-50%); width: min(760px, calc(100vw - 24px)); }
    .shrunk { right: 12px; }
    [hidden] { display: none !important; }
    button { height: 36px; min-width: 36px; padding: 0 12px; border: 0; background: transparent;
      color: inherit; cursor: pointer; white-space: nowrap; }
    button:hover { background: #393939; }
    button:disabled { cursor: progress; opacity: 0.6; }
    button.main { background: #0f62fe; color: #fff; font-weight: 600; }
    button.main:hover { background: #0353e9; }
    button.second { background: #393939; }
    button:focus-visible, input:focus-visible { outline: 2px solid #78a9ff; outline-offset: -2px; }
    input { flex: 1; min-width: 0; height: 36px; padding: 0 8px; border: 0; background: #262626; color: #fff; }
    .status { padding: 0 8px; max-width: 220px; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
    .status:empty { display: none; }
    .preview { position: fixed; inset: 0; z-index: 2147483647; display: flex; flex-direction: column;
      background: #f4f4f4; color: #161616; }
    .head { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; padding: 12px 16px;
      background: #161616; color: #fff; }
    .head .words { flex: 1; min-width: 240px; }
    .head h2 { margin: 0; font-weight: 600; font-size: 16px; }
    .head p { margin: 0; color: #c6c6c6; }
    .scroll { flex: 1; overflow: auto; padding: 24px 16px; }
    .paper { max-width: 820px; margin: 0 auto; padding: 40px 48px; background: #fff; overflow-wrap: break-word; }
    .paper * { font-size: revert; font-weight: revert; line-height: 1.5; max-width: 100%; }
    .paper img { height: auto; display: inline-block; }
    .paper table { border-collapse: collapse; }
    .paper td, .paper th { border: 1px solid #8d8d8d; padding: 4px 8px; vertical-align: top; }
    .paper math, .paper math * { font: revert; }
    .paper a { color: #0043ce; }
  `;

  const make = (tag, properties, ...children) => {
    const node = Object.assign(document.createElement(tag), properties);
    node.append(...children);
    return node;
  };
  const button = (text, onclick, properties) => make('button', { type: 'button', textContent: text, onclick, ...properties });

  const outbox = []; // pages the user added that Python has not taken yet
  let captured = null;

  const host = make('div', { id: 'unscan-bar' });
  const root = host.attachShadow({ mode: 'closed' });
  const sheet = new CSSStyleSheet();
  sheet.replaceSync(CSS);
  root.adoptedStyleSheets = [sheet];

  function go() {
    let url = address.value.trim();
    if (!/^https?:\/\//i.test(url)) url = 'https://' + url;
    location.assign(url);
  }

  const address = make('input', {
    type: 'text', value: location.href, spellcheck: false, ariaLabel: T.address,
    onkeydown: (event) => { if (event.key === 'Enter') go(); },
  });
  const status = make('span', { className: 'status', role: 'status' });
  const read = button(T.capture, showPreview, { className: 'main' });
  const bar = make('div', { className: 'bar' },
    button('←', () => history.back(), { title: T.back, ariaLabel: T.back }),
    button('⟳', () => location.reload(), { title: T.reload, ariaLabel: T.reload }),
    address, status, read,
    button('✕', () => shrink(true), { title: T.hide, ariaLabel: T.hide }));
  const shrunk = make('div', { className: 'shrunk', hidden: true }, button('UNscan', () => shrink(false)));
  const preview = make('div', { className: 'preview', hidden: true });
  root.append(bar, shrunk, preview);

  /** Fold the bar into a small button when it covers something on the page. */
  function shrink(small) {
    bar.hidden = small;
    shrunk.hidden = !small;
  }

  function closePreview() {
    preview.hidden = true;
    preview.replaceChildren();
    captured = null;
  }

  function add() {
    outbox.push({ html: captured.root.innerHTML, title: captured.title });
    closePreview();
  }

  /** Show what was copied, which is exactly what goes into the document. */
  function fillPreview() {
    const paper = make('div', { className: 'paper' });
    paper.append(...[...captured.root.childNodes].map((node) => document.importNode(node, true)));
    for (const mark of paper.querySelectorAll('[data-m]')) {
      mark.replaceChildren(document.importNode(captured.math[mark.dataset.m], true));
    }
    // A link in the preview must not leave the page.
    paper.addEventListener('click', (event) => event.preventDefault());
    const cancel = button(T.cancel, closePreview, { className: 'second' });
    preview.replaceChildren(
      make('div', { className: 'head' },
        make('div', { className: 'words' },
          make('h2', { textContent: T.preview }), make('p', { textContent: T.preview_note })),
        cancel, button(T.add, add, { className: 'main' })),
      make('div', { className: 'scroll', tabIndex: 0 }, paper));
    preview.hidden = false;
    cancel.focus();
  }

  async function showPreview() {
    read.disabled = true;
    status.textContent = T.reading;
    try {
      const result = await window.__unscanCapture(host);
      status.textContent = result.empty ? T.empty : '';
      if (!result.empty) {
        captured = result;
        fillPreview();
      }
    } catch (error) {
      console.error(error);
      status.textContent = T.failed;
    }
    read.disabled = false;
  }

  // Keys typed in the bar are not shortcuts of the page.
  for (const type of ['keydown', 'keyup', 'keypress']) {
    root.addEventListener(type, (event) => event.stopPropagation());
  }
  document.documentElement.append(host);

  window.__unscan = {
    /** The next page the user added, as JSON text ("{}" when there is none). */
    take() {
      // A page that rebuilds itself may drop the bar.
      if (!host.isConnected) document.documentElement.append(host);
      if (root.activeElement !== address && address.value !== location.href) {
        address.value = location.href;
        status.textContent = '';
      }
      return JSON.stringify(outbox.shift() || {});
    },
    added(count) {
      status.textContent = T.added.replace('{count}', count);
    },
  };
})();
