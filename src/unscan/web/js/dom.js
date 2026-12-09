/* Tiny DOM helpers: no framework, no build step. */
(function () {
  'use strict';

  const SVG_NS = 'http://www.w3.org/2000/svg';

  /** Create an element. `props` may hold class, text, data-*, aria-*, on* handlers and plain attributes. */
  function h(tag, props, ...children) {
    const el = document.createElement(tag);
    for (const [key, value] of Object.entries(props || {})) {
      if (value === false || value === null || value === undefined) continue;
      if (key === 'class') el.className = value;
      else if (key === 'text') el.textContent = value;
      else if (key.startsWith('on')) el.addEventListener(key.slice(2).toLowerCase(), value);
      else if (key === 'value' || key === 'disabled' || key === 'checked') el[key] = value;
      else el.setAttribute(key, value === true ? '' : String(value));
    }
    append(el, children);
    return el;
  }

  function append(parent, children) {
    for (const child of children.flat(Infinity)) {
      if (child === null || child === undefined || child === false) continue;
      parent.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
  }

  /** An inline Carbon icon from the sprite in index.html. */
  function icon(name, size) {
    const svg = document.createElementNS(SVG_NS, 'svg');
    svg.setAttribute('class', 'i' + (size ? ' i' + size : ''));
    svg.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS(SVG_NS, 'use');
    use.setAttribute('href', '#i-' + name);
    svg.append(use);
    return svg;
  }

  /** Replace `{name}` placeholders in a template by text or DOM nodes (for bold parts). */
  function rich(template, values) {
    const fragment = document.createDocumentFragment();
    for (const part of template.split(/(\{\w+\})/)) {
      const match = /^\{(\w+)\}$/.exec(part);
      if (match && match[1] in values) append(fragment, [values[match[1]]]);
      else if (part) fragment.append(part);
    }
    return fragment;
  }

  function clear(node) {
    node.replaceChildren();
    return node;
  }

  /** Remove everything from untrusted HTML that could run code or leave the page. */
  function sanitize(html) {
    const doc = new DOMParser().parseFromString(html, 'text/html');
    doc.querySelectorAll('script, style, link, iframe, object, embed, form, base, meta, svg')
      .forEach((node) => node.remove());
    for (const node of doc.body.querySelectorAll('*')) {
      for (const attr of [...node.attributes]) {
        const name = attr.name.toLowerCase();
        const isDataImage = name === 'src' && node.tagName === 'IMG' && /^data:image\//i.test(attr.value);
        // A formula on a line of its own is drawn as large as in the document.
        const isMathDisplay = name === 'display' && node.localName === 'math';
        if (!isDataImage && !isMathDisplay && !['colspan', 'rowspan', 'class', 'alt', 'title'].includes(name)) {
          node.removeAttribute(attr.name);
        }
      }
    }
    return doc.body;
  }

  window.OTG = window.OTG || {};
  Object.assign(window.OTG, { h, icon, rich, clear, sanitize });
})();
