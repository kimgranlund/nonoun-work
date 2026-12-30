// A field's value shown in the places it will appear in. Vanilla, no dependencies.
//
// window.fwPlaces(places, templates) returns { node, show(value) }. Each place is a label, a width in px, the number of
// lines the text has there and, when it names one, a template of the project: HTML and CSS whose element with
// `data-value` holds the text. Without a template the text stands in a plain frame of that size. Under each place a
// line says in words whether the text fits, or which part of it does not show in full.
// A template is shown in a frame of its own, so its styles never reach the worksheet. The frame's sandbox runs no
// script, its policy loads nothing but data: images and fonts, and it is inert, so no click or key follows a link in it.
// "allow-same-origin" lets this script write the text and measure it; with no script in the frame it lets nothing out.
// A template's element can hide a method of its document or form behind a name, so whatever measures is taken before
// the template goes in, or called from the prototype.
// The leading semicolon ends a page script's last statement, so the module is never read as a call on it.
;(function () {
  const SHELL = '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; img-src data:; font-src data:"><style>body { margin: 0 }</style><style></style><style>* { text-overflow: clip !important }</style><body>';
  const TALL = 600; // px: a taller template shows its top only, so it never pushes the worksheet away
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const boxOf = (e) => Element.prototype.getBoundingClientRect.call(e);

  // What a place needs to be measured: its text node, a range, a walker from the text up to `top`, its window and, for
  // a template, the frame's own edges and the style that takes the ellipsis away: Safari measures a text with one as if
  // it ended there.
  const measured = (doc, win, top, text, edge, plain) => ({ win, top, text, edge, plain, range: doc.createRange(), up: doc.createTreeWalker(top) });

  // The part of the text that does not show in full, from its first cut word to its last, and the lines it takes.
  function look(t) {
    const clips = [...t.edge];
    if (t.plain) t.plain.disabled = false;
    t.up.currentNode = t.text;
    for (let a = t.up.parentNode(); a !== t.top; a = t.up.parentNode()) {
      const s = t.win.getComputedStyle(a), b = boxOf(a), x = s.overflowX !== 'visible', y = s.overflowY !== 'visible';
      clips.push({ left: x ? b.left : -Infinity, right: x ? b.right : Infinity, top: y ? b.top : -Infinity, bottom: y ? b.bottom : Infinity });
    }
    const rects = (from, to) => { t.range.setStart(t.text, from); t.range.setEnd(t.text, to); return [...t.range.getClientRects()]; };
    // A letter's box is taller than a tight line, so a quarter of it may stand out above or below.
    const shows = (r) => clips.every((c) => r.left >= c.left - 1 && r.right <= c.right + 1 && r.top >= c.top - r.height / 4 && r.bottom <= c.bottom + r.height / 4);
    const words = [...t.text.data.matchAll(/\S+/g)].map((m) => [m.index, m.index + m[0].length]);
    const cut = words.filter(([from, to]) => { const all = rects(from, to); return !all.length || !all.every(shows); });
    let lines = 0, bottom = -Infinity;
    for (const r of rects(0, t.text.data.length).sort((a, b) => a.top - b.top)) if (r.top + r.height / 2 > bottom) { lines++; bottom = r.bottom; }
    if (t.plain) t.plain.disabled = true;
    return { cut: cut.length ? t.text.data.slice(cut[0][0], cut.at(-1)[1]) : '', lines };
  }

  function placeOf(place, template) {
    const node = el('figure', 'fw-place'), view = el('div', 'fw-place-view'), said = el('p', 'fw-place-said');
    node.append(el('figcaption', null, `${place.label} (${place.width} px wide)`), view, said);
    said.setAttribute('aria-live', 'polite');
    let value = null, t = null, frame = null, fonts = null;
    const say = (state, text) => { said.dataset.state = state; if (said.textContent !== text) said.textContent = text; };

    function measure() {
      if (!t) return;
      t.text.data = value;
      if (!view.offsetWidth) return; // hidden: drawn again when it shows
      // no element for the text in the frame, or one the browser took away again
      if (!t.text.isConnected) return say('', 'This template has no element for the text, so nothing is shown or measured here.');
      if (frame) frame.style.height = Math.min(TALL, boxOf(t.top.parentNode).height) + 'px';
      if (!value) return say('', 'No value to show yet.');
      const { cut, lines } = look(t);
      if (cut) say('fail', `Cut off: “${cut}” does not show in full.`);
      else if (lines > place.lines) say('fail', `Too long for this place. Lines: ${lines} of ${place.lines}.`);
      else say('pass', `Fits. Lines: ${lines} of ${place.lines}.`);
      if (fonts && fonts.status === 'loading') fonts.ready.then(draw); // measured again in the template's own type
    }

    // An error stays in this place, so it never stops the worksheet from saving the answer.
    const draw = () => { try { measure(); } catch (e) { say('', `This place could not be measured (${e.message}). The answer is kept.`); } };

    // draws once now, or when a hidden place shows
    const watch = () => new ResizeObserver(() => requestAnimationFrame(draw)).observe(view);

    if (template) {
      const parts = el('template'); parts.innerHTML = template.html;
      frame = el('iframe', 'fw-place-frame');
      frame.setAttribute('sandbox', 'allow-same-origin'); frame.setAttribute('scrolling', 'no');
      frame.inert = true; frame.title = place.label; frame.style.width = place.width + 'px';
      frame.addEventListener('load', () => {
        const doc = frame.contentDocument;
        if (!doc) return say('', 'This template cannot be shown here: open the worksheet in a browser window of its own.');
        const text = doc.createTextNode(''), body = doc.body, inside = doc.importNode(parts.content, true);
        const [, own, plain] = doc.querySelectorAll('style');
        fonts = doc.fonts; own.textContent = template.css;
        t = measured(doc, frame.contentWindow, body, text, [{ left: 0, right: place.width, top: 0, bottom: TALL }], plain);
        const slot = inside.querySelector('[data-value]');
        if (slot) Element.prototype.replaceChildren.call(slot, text);
        body.append(inside);
        watch();
      });
      frame.srcdoc = SHELL;
      view.append(frame);
    } else {
      const box = el('div', 'fw-place-plain'), text = document.createTextNode('');
      box.style.width = place.width + 'px'; box.style.setProperty('--lines', place.lines);
      box.setAttribute('aria-hidden', 'true'); box.append(text); view.append(box);
      t = measured(document, window, view, text, []);
      watch();
    }
    return { node, show: (v) => { value = v; draw(); } };
  }

  window.fwPlaces = function (places, templates) {
    const node = el('div', 'fw-places'), all = places.map((p) => placeOf(p, p.template && templates[p.template]));
    node.setAttribute('role', 'group'); node.setAttribute('aria-label', 'Where it appears');
    node.append(el('p', 'fw-places-l', 'Where it appears'), ...all.map((p) => p.node),
      el('p', 'fw-places-note', 'Not looked at: the project’s real page. A plain frame uses this page’s type, not the project’s.'));
    return { node, show: (value) => all.forEach((p) => p.show(value)) };
  };
})();
