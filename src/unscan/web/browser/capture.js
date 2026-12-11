/* Runs inside a web page shown by the UNscan browser: copies what the page shows into plain HTML.
 * The whole page is taken, from top to bottom. Hidden parts, floating menus, scripts and form
 * fields are left out. Pictures are read inside the page, so they work behind a sign-in. */
(function () {
  'use strict';
  if (window.__unscanCapture) return;

  const SKIP = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE', 'IFRAME', 'OBJECT', 'EMBED',
    'AUDIO', 'VIDEO', 'INPUT', 'SELECT', 'TEXTAREA', 'LINK', 'META', 'TITLE', 'HEAD']);
  const KEEP = new Set(['H1', 'H2', 'H3', 'H4', 'H5', 'H6', 'P', 'UL', 'OL', 'LI', 'DL', 'DT', 'DD',
    'TABLE', 'THEAD', 'TBODY', 'TFOOT', 'TR', 'TD', 'TH', 'CAPTION', 'PRE', 'CODE', 'BLOCKQUOTE',
    'STRONG', 'B', 'EM', 'I', 'U', 'S', 'SUB', 'SUP', 'BR', 'HR', 'FIGURE', 'FIGCAPTION', 'A']);
  // Where a formula must stay plain text: no equations in headings, links and code.
  const PLAIN_MATH = 'h1, h2, h3, h4, h5, h6, a, pre, code';
  const PICTURE_BYTES = 8 * 1024 * 1024;
  const TOTAL_CHARS = 50 * 1024 * 1024;
  const MAX_SIDE = 2000;
  const MIN_PICTURE = 48; // smaller ones are icons

  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

  function scrolls(element) {
    return element.scrollHeight > element.clientHeight + 100
      && /auto|scroll/.test(getComputedStyle(element).overflowY);
  }

  /** Scroll through the page and its scrolling boxes, so that parts loaded on scrolling exist. */
  async function loadEverything() {
    for (const picture of document.querySelectorAll('img[loading="lazy"]')) picture.loading = 'eager';
    const page = document.scrollingElement || document.documentElement;
    const boxes = [page, ...[...document.body.querySelectorAll('*')].filter(scrolls)].slice(0, 6);
    for (const box of boxes) {
      const start = box.scrollTop;
      for (let step = 0; step < 60 && step * box.clientHeight * 0.9 < box.scrollHeight; step++) {
        box.scrollTo({ top: step * box.clientHeight * 0.9, behavior: 'instant' });
        await sleep(80);
      }
      box.scrollTo({ top: start, behavior: 'instant' });
    }
    const decoded = [...document.images].map((picture) => picture.decode().catch(() => {}));
    await Promise.race([Promise.all(decoded), sleep(4000)]);
  }

  /** Whether the reader of the page does not see this element at all. */
  function gone(element, style) {
    if (style.display === 'none') return true;
    if (style.display === 'contents') return false;
    const box = element.getBoundingClientRect();
    // Text for screen readers only, and drawers parked off the left edge.
    if (style.overflow !== 'visible' && box.width <= 1 && box.height <= 1) return true;
    if (box.width > 0 && box.right + window.scrollX <= 0) return true;
    // Toasts, chat bubbles, banners and docked menus float above the page; they are not part of it.
    return style.position === 'fixed' && box.width * box.height < innerWidth * innerHeight * 0.4;
  }

  function mathJaxSource(element) {
    const list = window.MathJax && window.MathJax.startup && window.MathJax.startup.document;
    if (!list || !list.math) return '';
    for (const item of list.math) if (item.typesetRoot === element) return item.math;
    return '';
  }

  /** A formula drawn by KaTeX, MathJax or MathML: its MathML and, when known, its TeX source. */
  function mathOf(element) {
    if (!element.matches('.katex, .katex-display, .mwe-math-element, mjx-container, math')) return null;
    const display = element.matches('.katex-display, [display="true"]')
      || Boolean(element.closest('.katex-display'));
    const math = element.localName === 'math' ? element : element.querySelector('math');
    if (!math) {
      // Without MathML the drawn parts would be read out of order (see formulas.js).
      const drawn = element.matches('.katex, .katex-display') && window.__unscanKatex(element);
      return drawn ? { ...drawn, display } : null;
    }
    const note = math.querySelector('annotation[encoding="application/x-tex"]');
    const tex = (note ? note.textContent : math.getAttribute('alttext') || mathJaxSource(element) || '').trim();
    return { math, tex, display: display || math.getAttribute('display') === 'block' };
  }

  function emitMath(found, parent, context) {
    const shown = found.math.querySelector('semantics > :first-child') || found.math;
    // Fractions, powers and roots mean nothing as a row of letters; there the source says more.
    const layered = shown.querySelector('mfrac, msqrt, mroot, msub, msup, msubsup, munder, mover, mtable');
    const plain = layered && found.tex ? found.tex : shown.textContent.trim();
    if (!found.tex || parent.closest(PLAIN_MATH)) {
      parent.append(` ${plain} `);
      return;
    }
    const mark = context.doc.createElement(found.display ? 'div' : 'code');
    mark.textContent = `⟦tex:${found.tex}⟧`;
    mark.dataset.m = context.math.push(found.math.cloneNode(true)) - 1;
    parent.append(mark);
  }

  function emitPicture(element, parent, context) {
    const box = element.getBoundingClientRect();
    if (box.width < MIN_PICTURE || box.height < MIN_PICTURE) return;
    const picture = context.doc.createElement('img');
    picture.alt = element.getAttribute('alt') || '';
    parent.append(picture);
    context.pictures.push([element, picture]);
  }

  /** The element that stands for this one in the copy: its meaning, not its looks. */
  function copyOf(element, style, doc) {
    const tag = element.tagName.toUpperCase();
    const level = element.getAttribute('role') === 'heading' && Number(element.getAttribute('aria-level'));
    let name = style.display.startsWith('inline') ? 'span' : 'div';
    if (KEEP.has(tag)) name = tag;
    else if (level >= 1 && level <= 6) name = 'h' + level;
    const copy = doc.createElement(name);
    if (tag === 'A' && /^https?:/.test(element.href)) copy.setAttribute('href', element.href);
    for (const key of ['colspan', 'rowspan']) {
      if (element.hasAttribute(key)) copy.setAttribute(key, element.getAttribute(key));
    }
    return copy;
  }

  function childrenOf(element) {
    if (element.shadowRoot) return element.shadowRoot.childNodes;
    if (element.tagName === 'SLOT' && element.assignedNodes().length) return element.assignedNodes();
    return element.childNodes;
  }

  /** Add the text of a node; where the page keeps line breaks, they become <br>. */
  function addText(node, parent, breaks, doc) {
    if (!breaks || !node.data.trim()) {
      parent.append(node.data);
      return;
    }
    node.data.split('\n').forEach((line, index) => {
      if (index) parent.append(doc.createElement('br'));
      parent.append(line);
    });
  }

  function walk(element, parent, context) {
    if (element === context.skip || SKIP.has(element.tagName)) return;
    const style = getComputedStyle(element);
    if (gone(element, style)) return;
    const visible = style.visibility === 'visible';
    const found = mathOf(element);
    if (found) {
      if (visible) emitMath(found, parent, context);
      return;
    }
    if (['IMG', 'CANVAS', 'svg'].includes(element.tagName)) {
      if (visible) emitPicture(element, parent, context);
      return;
    }
    // Boxes side by side would otherwise run together into one word.
    const box = style.display.startsWith('inline-');
    if (box) parent.append(' ');
    const target = style.display === 'contents'
      ? parent : parent.appendChild(copyOf(element, style, context.doc));
    const breaks = /pre/.test(style.whiteSpace) && !target.closest('pre');
    for (const child of childrenOf(element)) {
      if (child.nodeType === Node.ELEMENT_NODE) walk(child, target, context);
      else if (child.nodeType === Node.TEXT_NODE && visible) addText(child, target, breaks, context.doc);
    }
    if (box) parent.append(' ');
  }

  function dataUrl(blob) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = () => reject(reader.error);
      reader.readAsDataURL(blob);
    });
  }

  /** Copy a drawn picture; this throws when another site's picture may not be read. */
  function pixels(source, width, height) {
    const scale = Math.min(1, MAX_SIDE / Math.max(width, height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(width * scale);
    canvas.height = Math.round(height * scale);
    canvas.getContext('2d').drawImage(source, 0, 0, canvas.width, canvas.height);
    return canvas.toDataURL('image/png');
  }

  /** A diagram drawn as SVG, with the colours and fonts the page gave it. */
  async function drawing(svg) {
    const box = svg.getBoundingClientRect();
    const copy = svg.cloneNode(true);
    const from = [svg, ...svg.querySelectorAll('*')];
    const to = [copy, ...copy.querySelectorAll('*')];
    from.forEach((element, index) => {
      const style = getComputedStyle(element);
      for (const name of ['fill', 'stroke', 'stroke-width', 'opacity', 'font-family', 'font-size', 'text-anchor']) {
        to[index].style.setProperty(name, style.getPropertyValue(name));
      }
    });
    copy.setAttribute('width', box.width);
    copy.setAttribute('height', box.height);
    const image = new Image();
    image.src = 'data:image/svg+xml;charset=utf-8,'
      + encodeURIComponent(new XMLSerializer().serializeToString(copy));
    await image.decode();
    return pixels(image, box.width * 2, box.height * 2);
  }

  /** The picture as data; for one that may not be read here, its address. */
  async function pictureData(source) {
    if (source.tagName === 'CANVAS') return source.toDataURL('image/png');
    if (source.tagName === 'svg') return drawing(source);
    const url = source.currentSrc || source.src;
    if (!url) return '';
    try {
      const response = await fetch(url, { signal: AbortSignal.timeout(10000) });
      const blob = await response.blob();
      const known = /^image\/(png|jpeg|gif|webp)$/.test(blob.type);
      if (response.ok && known && blob.size <= PICTURE_BYTES) return await dataUrl(blob);
    } catch (ignored) { /* another site's picture, or the page forbids this: take the pixels */ }
    try {
      return pixels(source, source.naturalWidth || source.width, source.naturalHeight || source.height);
    } catch (ignored) {
      return url; // UNscan downloads it itself, without the sign-in
    }
  }

  async function fillPictures(jobs) {
    let total = 0;
    const next = async () => {
      for (let job = jobs.shift(); job; job = jobs.shift()) {
        const [source, picture] = job;
        const data = await pictureData(source).catch(() => '');
        total += data.length;
        if (data && total <= TOTAL_CHARS) picture.setAttribute('src', data);
        else picture.remove();
      }
    };
    await Promise.all(Array.from({ length: 6 }, next));
  }

  /** Copy the page. `skip` is UNscan's own bar. */
  window.__unscanCapture = async function capture(skip) {
    await loadEverything();
    const doc = document.implementation.createHTMLDocument(''); // nothing in it loads or runs
    const context = { doc, skip, pictures: [], math: [] };
    walk(document.body, doc.body, context);
    await fillPictures(context.pictures);
    const empty = !doc.body.textContent.trim() && !doc.body.querySelector('img');
    return { root: doc.body, math: context.math, title: document.title, empty };
  };
})();
