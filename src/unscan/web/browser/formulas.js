/* Reads a formula that KaTeX drew without MathML back from its layout, as MathML and TeX.
 * Some sites keep only the drawn spans, and their order is not the reading order: a fraction
 * lists its denominator first. The positions KaTeX writes say what is above what. A stack this
 * file does not know stays a stack, top to bottom, so nothing is silently turned around. */
(function () {
  'use strict';
  if (window.__unscanKatex) return;

  const NS = 'http://www.w3.org/1998/Math/MathML';
  const COMMANDS = {
    '−': '-', '⋅': '\\cdot', '×': '\\times', '÷': '\\div', '±': '\\pm', '∓': '\\mp', '∘': '\\circ',
    '≈': '\\approx', '≐': '\\doteq', '≅': '\\cong', '≡': '\\equiv', '≠': '\\neq', '≤': '\\leq',
    '≥': '\\geq', '≪': '\\ll', '≫': '\\gg', '∼': '\\sim', '∝': '\\propto', '→': '\\rightarrow',
    '←': '\\leftarrow', '↔': '\\leftrightarrow', '⇒': '\\Rightarrow', '⇐': '\\Leftarrow',
    '⇔': '\\Leftrightarrow', '⇌': '\\rightleftharpoons', '↑': '\\uparrow', '↓': '\\downarrow',
    '∞': '\\infty', '∂': '\\partial', '∇': '\\nabla', '∑': '\\sum', '∏': '\\prod', '∫': '\\int',
    '∮': '\\oint', '∈': '\\in', '∉': '\\notin', '⊂': '\\subset', '∪': '\\cup', '∩': '\\cap',
    '∅': '\\emptyset', '∀': '\\forall', '∃': '\\exists', '∥': '\\parallel', '⊥': '\\perp',
    '∠': '\\angle', '′': '\\prime', '…': '\\ldots', '⋯': '\\cdots', 'ℏ': '\\hbar', 'µ': '\\mu',
    '‖': '\\|', '⟨': '\\langle', '⟩': '\\rangle', '⌊': '\\lfloor', '⌋': '\\rfloor',
    '⌈': '\\lceil', '⌉': '\\rceil', '#': '\\#', '$': '\\$', '%': '\\%', '&': '\\&', '_': '\\_', '{': '\\{', '}': '\\}',
    '\\': '\\backslash',
  };
  const GREEK = ('α alpha β beta γ gamma δ delta ϵ epsilon ε varepsilon ζ zeta η eta θ theta '
    + 'ϑ vartheta ι iota κ kappa λ lambda μ mu ν nu ξ xi π pi ρ rho σ sigma τ tau υ upsilon '
    + 'ϕ phi φ varphi χ chi ψ psi ω omega Γ Gamma Δ Delta Θ Theta Λ Lambda Ξ Xi Π Pi Σ Sigma '
    + 'Υ Upsilon Φ Phi Ψ Psi Ω Omega').split(' ');
  for (let i = 0; i < GREEK.length; i += 2) COMMANDS[GREEK[i]] = '\\' + GREEK[i + 1];
  // In \text{} the backslash, caret and tilde have commands of their own; the other signs take a backslash.
  const TEXT_SIGNS = { '\\': '\\textbackslash{}', '^': '\\textasciicircum{}', '~': '\\textasciitilde{}' };

  const FUNCTIONS = ['arccos', 'arcsin', 'arctan', 'cos', 'cot', 'exp', 'lim', 'ln', 'log', 'max',
    'min', 'sin', 'tan'];
  const FONTS = { mathrm: 'normal', mathbf: 'bold', mathbb: 'double-struck', mathcal: 'script' };
  const ACCENTS = { '^': 'hat', 'ˆ': 'hat', 'ˉ': 'bar', '¯': 'bar', '~': 'tilde', '˜': 'tilde',
    '˙': 'dot', '¨': 'ddot' };
  // The stacked pieces of a tall bracket.
  const PIECES = { '⎛': '(', '⎜': '(', '⎝': '(', '⎞': ')', '⎟': ')', '⎠': ')', '⎡': '[', '⎢': '[',
    '⎣': '[', '⎤': ']', '⎥': ']', '⎦': ']', '⎧': '{', '⎨': '{', '⎩': '{', '⎫': '}', '⎬': '}',
    '⎭': '}', '∣': '|' };
  // A tall bracket drawn as a picture is known by the width of its drawing: [opening, closing].
  const DRAWN = { 333: ['|', '|'], 556: ['‖', '‖'], 667: ['[', ']'], 875: ['(', ')'] };
  const SKIPPED = ['strut', 'pstrut', 'vlist-s', 'arraycolsep', 'nulldelimiter', 'mathml',
    'frac-line', 'overline-line', 'underline-line'];

  // KaTeX 0.17 and later prefixes some class names with "katex-".
  const has = (element, name) => element.classList.contains(name)
    || element.classList.contains('katex-' + name);
  const clean = (text) => text.replace(/​/g, '');

  function mml(name, children = [], attributes = {}) {
    const node = document.createElementNS(NS, name);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    node.append(...children);
    return node;
  }

  /** One piece of a formula: its TeX, its MathML and what sort of thing it is. */
  const atom = (tex, node, kind = 'group') => ({ tex, node, kind });
  const empty = () => atom('{}', mml('mrow'));
  const space = (tex, width, kind) => atom(tex, mml('mspace', [], { width }), kind);

  /** Settle what spans and spacing split: numbers, a space before a unit, a struck "=". */
  function tidy(atoms) {
    const out = [];
    let gap = false;
    for (const next of atoms) {
      const last = out[out.length - 1];
      if (next.kind === 'space') {
        gap = true;
        continue;
      }
      const binom = next.tex === ')' && last && last.kind === 'nobar'
        && out.length > 1 && out[out.length - 2].tex === '(';
      if (binom) {
        out.splice(-2, 2, binomial(last.values));
      } else if (last && last.kind === 'not') {
        out.pop();
        out.push(next.tex === '=' ? atom('\\neq', mml('mo', ['≠']), 'op') : next);
      } else if (last && last.kind === 'num' && !gap && (next.kind === 'num' || next.kind === 'decimal')) {
        last.tex += next.tex;
        last.node.textContent += next.node.textContent;
      } else {
        if (gap && last && last.kind === 'num' && ['num', 'unit', 'text'].includes(next.kind)) {
          out.push(space('\\,', '0.167em', 'hard'));
        }
        out.push(next);
      }
      gap = false;
    }
    return out;
  }

  /** A stack without a bar between round brackets is "n over k". */
  function binomial([top, bottom]) {
    const fence = (sign) => mml('mo', [sign]);
    const stackOf = mml('mfrac', [top.node, bottom.node], { linethickness: '0' });
    return atom(`\\binom{${top.tex}}{${bottom.tex}}`, mml('mrow', [fence('('), stackOf, fence(')')]));
  }

  function row(atoms) {
    const parts = tidy(atoms);
    if (parts.length === 1) return parts[0];
    return atom(parts.map((part) => part.tex).join(' '), mml('mrow', parts.map((part) => part.node)), 'row');
  }

  const group = (element) => row(read(element, []));

  /** "{,}" is a decimal comma: KaTeX draws it as a comma alone in an ordinary atom. */
  const decimal = (element) => has(element, 'mord')
    || (has(element.parentElement, 'mord') && element.parentElement.textContent === ',');

  function symbol(char, element) {
    if (char === ' ') return space('\\ ', '0.25em', 'hard');
    if (char === '') return atom('', mml('mrow'), 'not'); // the stroke of "not equal"
    if (char === ',' && decimal(element)) return atom('{,}', mml('mn', [',']), 'decimal');
    const tex = COMMANDS[char] || char;
    if (/[0-9]/.test(char)) return atom(tex, mml('mn', [char]), 'num');
    if (/\p{L}/u.test(char)) return atom(tex, mml('mi', [char]), 'letter');
    const kind = ['mbin', 'mrel', 'mpunct'].some((name) => has(element, name)) ? 'op' : 'sign';
    return atom(tex, mml('mo', [char === '−' ? '−' : char]), kind);
  }

  function leaf(element, data, out) {
    const text = clean(data);
    if (!text) return;
    if (/^[0-9][0-9.]*$/.test(text)) {
      out.push(atom(text, mml('mn', [text]), 'num'));
      return;
    }
    const font = Object.keys(FONTS).find((name) => has(element, name));
    if (font && /^\p{L}+$/u.test(text)) {
      out.push(atom(`\\${font}{${text}}`, mml('mi', [text], { mathvariant: FONTS[font] }), 'unit'));
      return;
    }
    for (const char of text) out.push(symbol(char, element));
  }

  /** The parts of a vlist as KaTeX wrote them: where each one sits, and its box. */
  function stack(element) {
    const list = element.querySelector(':scope > .vlist-t > .vlist-r > .vlist');
    return [...(list ? list.children : [])].filter((box) => box.style.top).map((box) => {
      const strut = box.querySelector(':scope > .pstrut');
      const top = parseFloat(box.style.top);
      return { top, raise: -top - parseFloat((strut && strut.style.height) || '0'), box };
    });
  }

  const fromTheTop = (parts) => [...parts].sort((a, b) => a.top - b.top);
  const drawing = (part) => Boolean(part.box.querySelector('svg, .hide-tail, .accent-body'));

  function matrix(cells, name = 'matrix') {
    const tex = cells.map((line) => line.map((cell) => cell.tex).join(' & ')).join(' \\\\ ');
    const rows = cells.map((line) => mml('mtr', line.map((cell) => mml('mtd', [cell.node]))));
    return atom(`\\begin{${name}} ${tex} \\end{${name}}`, mml('mtable', rows), 'table');
  }

  function fraction(element, out) {
    const parts = fromTheTop(stack(element));
    const bar = parts.some((part) => part.box.querySelector(':scope > .frac-line'));
    const values = parts.filter((part) => !part.box.querySelector(':scope > .frac-line'))
      .map((part) => group(part.box));
    if (bar && values.length === 2) {
      const [top, bottom] = values;
      out.push(atom(`\\frac{${top.tex}}{${bottom.tex}}`, mml('mfrac', [top.node, bottom.node])));
    } else if (values.length) {
      const stackOf = matrix(values.map((value) => [value]));
      if (!bar && values.length === 2) Object.assign(stackOf, { kind: 'nobar', values });
      out.push(stackOf);
    }
  }

  /** What the script belongs to: the atom before it, with all the digits of a number. */
  function baseOf(out) {
    while (out.length && out[out.length - 1].kind === 'space') out.pop();
    const last = out[out.length - 1];
    if (!last || last.kind === 'op') return empty();
    out.pop();
    while (last.kind === 'num' && out.length && out[out.length - 1].kind === 'num') {
      const before = out.pop();
      last.tex = before.tex + last.tex;
      last.node.textContent = before.node.textContent + last.node.textContent;
    }
    return last;
  }

  function scripts(element, out) {
    const parts = fromTheTop(stack(element))
      .map((part) => ({ raise: part.raise, value: group(part.box) }))
      .filter((part) => part.value.tex);
    if (!parts.length) return;
    const base = baseOf(out);
    const high = parts.length > 1 || parts[0].raise > 0 ? parts[0].value : null;
    const low = parts.length > 1 || !high ? parts[parts.length - 1].value : null;
    const text = base.kind === 'row' ? `{${base.tex}}` : base.tex;
    const primes = high && !low && /^′+$/.test(high.node.textContent) ? high.node.textContent.length : 0;
    const tex = primes ? text + "'".repeat(primes)
      : text + (low ? `_{${low.tex}}` : '') + (high ? `^{${high.tex}}` : '');
    const name = low && high ? 'msubsup' : low ? 'msub' : 'msup';
    out.push(atom(tex, mml(name, [base, low, high].filter(Boolean).map((part) => part.node)), base.kind));
  }

  /** Limits under and over a big operator, or a label over or under a sign. */
  function limits(element, out) {
    const parts = fromTheTop(stack(element));
    let at = parts.findIndex((part) => part.box.querySelector('.mop, .op-symbol, .mrel, .mbin'));
    if (at < 0) at = parts.length - 1;
    const base = group(parts[at].box);
    const over = at > 0 ? group(parts[0].box) : null;
    const under = at < parts.length - 1 ? group(parts[parts.length - 1].box) : null;
    const big = /^\\(sum|prod|int|oint|lim|max|min)$/.test(base.tex);
    let tex = base.tex;
    if (big) tex += (under ? `_{${under.tex}}` : '') + (over ? `^{${over.tex}}` : '');
    else {
      if (under) tex = `\\underset{${under.tex}}{${tex}}`;
      if (over) tex = `\\overset{${over.tex}}{${tex}}`;
    }
    const name = under && over ? 'munderover' : under ? 'munder' : 'mover';
    const nodes = [base, under, over].filter(Boolean).map((part) => part.node);
    out.push(atom(tex, mml(name, nodes), 'group'));
  }

  function squareRoot(element, out) {
    const mark = [...element.children].find((child) => has(child, 'root'));
    const inside = stack(element).find((part) => has(part.box, 'svg-align'));
    const body = inside ? group(inside.box) : empty();
    const degree = mark ? group(mark) : null;
    out.push(degree
      ? atom(`\\sqrt[${degree.tex}]{${body.tex}}`, mml('mroot', [body.node, degree.node]))
      : atom(`\\sqrt{${body.tex}}`, mml('msqrt', [body.node])));
  }

  /** Which way a drawn arrow points; two halves make a double one. */
  function arrowSign(box) {
    const drawn = box.querySelectorAll('svg');
    const view = (drawn[0] && drawn[0].getAttribute('viewBox')) || '';
    if (drawn.length > 1) return view.endsWith(' 716') ? '⇌' : '↔';
    const keep = (drawn[0] && drawn[0].getAttribute('preserveAspectRatio')) || '';
    if (keep === 'none') return '^'; // a wide hat
    // Only a drawing that stretches (400000 wide) says its direction; the short arrow is \vec.
    return view.startsWith('0 0 400000 ') && keep.startsWith('xMin') ? '←' : '→';
  }

  /** A mark over a letter. KaTeX draws the arrow of a vector as a picture. */
  function accent(element, out) {
    const parts = stack(element);
    const body = row(parts.filter((part) => !drawing(part)).flatMap((part) => read(part.box, [])));
    const mark = parts.find(drawing);
    let sign = mark ? clean(mark.box.textContent).trim() : '';
    if (!sign && mark) sign = arrowSign(mark.box);
    const long = [...body.node.textContent].length > 1;
    const arrows = { '→': long ? 'overrightarrow' : 'vec', '←': 'overleftarrow', '↔': 'overleftrightarrow' };
    const command = ACCENTS[sign] || arrows[sign];
    const tex = command ? `\\${command}{${body.tex}}` : `\\overset{${sign}}{${body.tex}}`;
    out.push(atom(tex, mml('mover', [body.node, mml('mo', [sign])], { accent: 'true' })));
  }

  function line(command, tag, sign) {
    return (element, out) => {
      const body = row(stack(element).flatMap((part) => read(part.box, [])));
      out.push(atom(`\\${command}{${body.tex}}`, mml(tag, [body.node, mml('mo', [sign])])));
    };
  }

  /** The long arrow of a reaction, with what is written over and under it. */
  function arrow(element, out) {
    const parts = fromTheTop(stack(element));
    const at = parts.findIndex(drawing);
    const over = at > 0 ? group(parts[0].box) : null;
    const under = at >= 0 && at < parts.length - 1 ? group(parts[parts.length - 1].box) : null;
    const sign = at >= 0 ? arrowSign(parts[at].box) : '→';
    let tex = COMMANDS[sign];
    if (under && under.tex) tex = `\\underset{${under.tex}}{${tex}}`;
    if (over && over.tex) tex = `\\overset{${over.tex}}{${tex}}`;
    const nodes = [mml('mo', [sign]), under && under.node, over && over.node].filter(Boolean);
    const name = under && over ? 'munderover' : under ? 'munder' : over ? 'mover' : 'mrow';
    out.push(atom(tex, mml(name, nodes), 'op'));
  }

  function table(element, out) {
    const columns = [...element.children].filter((child) => /col-align/.test(child.className)).map(stack);
    const tops = [...new Set(columns.flat().map((part) => part.top))].sort((a, b) => a - b);
    out.push(matrix(tops.map((top) => columns.map((column) => {
      const part = column.find((one) => one.top === top);
      return part ? group(part.box) : atom('', mml('mrow'));
    }))));
  }

  /** What stands between two brackets that grow; a lone "{" before a table makes cases. */
  function inner(element, out) {
    const [first, last] = [element.firstElementChild, element.lastElementChild];
    const atoms = read(element, []);
    if (!first || first === last || !has(first, 'mopen') || !has(last, 'mclose')) {
      out.push(...atoms);
      return;
    }
    const left = has(first, 'nulldelimiter') ? null : atoms.shift();
    const right = has(last, 'nulldelimiter') ? null : atoms.pop();
    const body = row(atoms);
    const nodes = [left, body, right].filter(Boolean).map((part) => part.node);
    let tex = `\\left${left ? left.tex : '.'} ${body.tex} \\right${right ? right.tex : '.'}`;
    if (left && left.tex === '\\{' && !right && body.kind === 'table') {
      tex = body.tex.replace(/\{matrix\}/g, '{cases}');
    }
    out.push(atom(tex, mml('mrow', nodes), 'row'));
  }

  /** The name of a function, such as "sin": KaTeX may draw it letter by letter. */
  function operator(element, out) {
    const text = clean(element.textContent);
    if (element.querySelector('.vlist-t') || !/^\p{L}{2,}$/u.test(text)) {
      read(element, out);
      return;
    }
    const tex = FUNCTIONS.includes(text) ? '\\' + text : `\\operatorname{${text}}`;
    out.push(atom(tex, mml('mi', [text]), 'function'));
  }

  /** A tall bracket: one big sign, a stack of pieces, or only a picture. */
  function bracket(element, out) {
    const opening = Boolean(element.closest('.mopen'));
    const text = clean(element.textContent).trim();
    const drawing = element.querySelector('svg');
    const width = ((drawing && drawing.getAttribute('viewBox')) || '').split(' ')[2];
    const known = DRAWN[width] || DRAWN[875];
    const sign = text ? PIECES[text[0]] || text[0] : known[opening ? 0 : 1];
    out.push(atom(COMMANDS[sign] || sign, mml('mo', [sign]), 'sign'));
  }

  function words(element, out) {
    if (element.querySelector('.vlist-t')) {
      read(element, out);
      return;
    }
    const text = clean(element.textContent).replace(/ /g, ' ');
    const tex = text.replace(/[\\#$%&_{}^~]/g, (sign) => TEXT_SIGNS[sign] || '\\' + sign);
    out.push(atom(`\\text{${tex}}`, mml('mtext', [text]), 'text'));
  }

  function gapOf(element, out) {
    if (element.textContent.includes(' ')) {
      out.push(space('\\ ', '0.25em', 'hard'));
      return;
    }
    const width = parseFloat(element.style.marginRight) || 0;
    if (width >= 0.9) out.push(space('\\quad', '1em', 'hard'));
    else if (width > 0) out.push(space('', '0.167em', 'space'));
  }

  /** Any other stack, such as a boxed or struck part: its parts from the top down. */
  function stacked(element, out) {
    const boxes = element.querySelectorAll(':scope > .vlist-r:first-child > .vlist > span');
    const values = fromTheTop([...boxes].map((box) => ({ top: parseFloat(box.style.top) || 0, box })))
      .map((part) => group(part.box))
      .filter((value) => value.node.textContent);
    const mark = (selector) => element.querySelector(':scope > .vlist-r > .vlist > ' + selector);
    const frame = mark('span > .fbox') ? ['boxed', 'box']
      : mark('.svg-align svg line') ? ['cancel', 'updiagonalstrike'] : null;
    if (values.length === 1 && frame) {
      const framed = mml('menclose', [values[0].node], { notation: frame[1] });
      out.push(atom(`\\${frame[0]}{${values[0].tex}}`, framed));
    } else if (values.length === 1) out.push(values[0]);
    else if (values.length) out.push(matrix(values.map((value) => [value])));
  }

  const HANDLERS = [
    ['mfrac', fraction], ['msupsub', scripts], ['op-limits', limits], ['mop', operator],
    ['sqrt', squareRoot],
    ['accent', accent], ['overline', line('overline', 'mover', '‾')],
    ['underline', line('underline', 'munder', '_')], ['x-arrow', arrow], ['mtable', table],
    ['minner', inner], ['delimsizing', bracket], ['text', words], ['mspace', gapOf],
    ['vlist-t', stacked],
  ];

  function visit(element, out) {
    // A phantom only takes up room; drawings are read by the handler that expects them.
    if (!(element instanceof HTMLElement) || element.style.color === 'transparent'
        || SKIPPED.some((name) => has(element, name))) return;
    const found = HANDLERS.find(([name]) => has(element, name));
    if (found) found[1](element, out);
    else read(element, out);
  }

  /** Add the atoms of an element to a list; a script takes the atom before it as its base. */
  function read(element, out) {
    for (const child of element.childNodes) {
      if (child.nodeType === Node.TEXT_NODE) leaf(element, child.data, out);
      else if (child.nodeType === Node.ELEMENT_NODE) visit(child, out);
    }
    return out;
  }

  /** The formula a KaTeX element draws, or null when it holds no drawing. */
  window.__unscanKatex = function katex(element) {
    const drawn = element.querySelector('.katex-html');
    if (!drawn) return null;
    const body = group(drawn);
    return { math: mml('math', [body.node]), tex: body.tex };
  };
})();
