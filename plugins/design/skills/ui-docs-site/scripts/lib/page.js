// The page's behavior. It finds everything by data-docs-* attributes, so a skin may draw any control it likes.
const all = (q, r = document) => [...r.querySelectorAll(q)], one = (q, r = document) => r.querySelector(q), docs = document.documentElement;
const data = JSON.parse(one('#docs-data').textContent), store = { get: (k) => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* storage may be off */ } } };
// A custom element's value may be set only once it is defined, or the value hides the property it should set.
const put = async (e, v) => { if (e.localName.includes('-')) await customElements.whenDefined(e.localName); if (e.value !== v) e.value = v; };
const label = (b, text) => { const t = one('[data-docs-label]', b) ?? [...b.childNodes].findLast((n) => n.nodeType === 3 && n.data.trim()) ?? b; t.textContent = text; };
/* DRAWING */

// ---- theme ----
const T = data.theme, dark = () => (docs.getAttribute(T.attr) ? docs.getAttribute(T.attr) === T.dark : matchMedia('(prefers-color-scheme: dark)').matches);
const theme = (d) => { docs.setAttribute(T.attr, d ? T.dark : T.light); docs.setAttribute('data-theme', d ? 'dark' : 'light'); if (T.class) { docs.classList.toggle(T.class.dark, d); if (T.class.light) docs.classList.toggle(T.class.light, !d); } };
if (T.class || T.attr !== 'data-theme') theme(dark());

// ---- the example: options, forms and code ----
const state = Object.fromEntries(data.options.map((o) => [o.id, o.default])), sample = one('[data-docs-code]');
let form = data.forms.some((f) => f.id === store.get('docs-form')) ? store.get('docs-form') : data.forms[0]?.id;
const show = () => {
  if (!sample) return;
  const x = data.renderings[data.options.map((o) => state[o.id]).join('/')], f = data.forms.find((y) => y.id === form), text = x.code[form];
  one('[data-docs-preview]').innerHTML = x.preview ?? x.code[data.forms[0].id]; one('code', sample).textContent = text ?? f.missing; one('[data-docs-code-label]', sample).textContent = f.label; one('[data-docs-note]').innerHTML = f.note;
  const copy = one('[data-docs-copy]', sample); if (copy) copy.disabled = text === null;
  for (const e of all('[data-docs-option]')) put(e, state[e.dataset.docsOption]); for (const b of all('[data-docs-form]')) b.setAttribute('aria-pressed', String(b.dataset.docsForm === form));
  sample.dataset.shows = JSON.stringify({ ...state, form });
};
document.addEventListener('change', (e) => { const id = e.target.dataset?.docsOption; if (id && data.options.some((o) => o.id === id)) { state[id] = String(e.target.value); show(); } });
document.addEventListener('click', async (e) => {
  const at = (q) => e.composedPath().find((n) => n.matches?.(q)), f = at('[data-docs-form]'), set = at('[data-docs-set]'), copy = at('[data-docs-copy]');
  if (f) { form = f.dataset.docsForm; store.set('docs-form', form); show(); }
  if (set) { Object.assign(state, JSON.parse(set.dataset.docsSet)); show(); sample?.closest('section').scrollIntoView(); }
  if (at('[data-docs-theme]')) theme(!dark());
  if (copy) { const code = one('pre code', copy.closest('figure')); let said = 'Copied'; try { await navigator.clipboard.writeText(code.textContent); } catch { getSelection().selectAllChildren(code); said = 'Selected'; } label(copy, said); setTimeout(() => label(copy, 'Copy'), 1600); }
  if (at('.d-here a')) one('.d-here').open = false;
});
document.addEventListener('keydown', (e) => { const h = one('.d-here'); if (e.key === 'Escape' && h.open) { h.open = false; one('summary', h).focus(); } });

// ---- geometry ----
for (const g of all('[data-docs-geometry]')) {
  const spec = JSON.parse(one('script', g).textContent), box = one('[data-docs-drawing]', g), pick = one('[data-docs-context]', g), range = one('[data-docs-scale]', g), s = spec.scale;
  let context = spec.contexts[0], scale = s?.default, width = 0;
  const draw = async () => {
    const m = await drawing(box, spec, context, scale); if (!m) return;
    for (const c of all('[data-docs-length]', g)) { const l = spec.lengths.find((x) => x.name === c.dataset.docsLength), v = l.values?.[c.dataset.context], known = v && typeof v === 'object' ? v[scale] : v; c.textContent = l.values ? (known ?? '') : c.dataset.context === context.id ? m[l.measure] ?? '' : c.textContent; }
    const out = one('[data-docs-scale-value]', g); if (out) out.textContent = scale + (s.unit ?? '');
    box.dataset.context = context.id; if (s) box.dataset.scale = scale; box.dataset.drawn = String(Number(box.dataset.drawn ?? 0) + 1);
  };
  pick?.addEventListener('change', () => { context = spec.contexts.find((c) => c.id === String(pick.value)); draw(); }); range?.addEventListener('input', () => { scale = Number(range.value); draw(); });
  g.redraw = draw; new ResizeObserver(([x]) => { if (Math.abs(x.contentRect.width - width) > 0.5) { width = x.contentRect.width; draw(); } }).observe(box); document.fonts?.ready.then(draw);
}

// ---- where the reader is ----
const parts = all('main > section[id]'), rail = one('.d-rail'), head = one('.d-header'); let now = '';
const lands = (x) => (parseFloat(getComputedStyle(docs).scrollPaddingTop) || 0) + (parseFloat(getComputedStyle(x).scrollMarginTop) || 0) + 8; // where a link to it stops
const spy = () => {
  const under = one('summary', head)?.offsetParent ? one('summary', head).getBoundingClientRect().bottom : head.getBoundingClientRect().bottom, s = innerHeight + scrollY >= docs.scrollHeight - 4 ? parts.at(-1) : parts.findLast((x) => x.getBoundingClientRect().top <= Math.max(under + 40, lands(x))) ?? parts[0];
  if (s.id === now) return; now = s.id;
  for (const a of all('[data-docs-spy]')) a.hash === `#${now}` ? a.setAttribute('aria-current', 'location') : a.removeAttribute('aria-current');
  one('[data-docs-here]').textContent = one('h2', s).textContent;
  const a = one('[data-docs-spy][aria-current]', rail)?.getBoundingClientRect(), r = rail.getBoundingClientRect(); if (a && r.height && (a.bottom > r.bottom || a.top < r.top)) rail.scrollBy(0, a.top - r.top - r.height / 2);
};
addEventListener('scroll', spy, { passive: true }); addEventListener('resize', spy); spy();
for (const e of all('[data-docs-live]')) e.hidden = false;
show(); docs.dataset.docsReady = '';
