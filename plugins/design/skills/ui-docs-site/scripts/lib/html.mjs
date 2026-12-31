// The HTML page: structure and hooks. The look comes from a skin (see references/skin.md); this file names no kit.
import { defaults, keyOf } from './record.mjs';
import { at, num } from './markdown.mjs';
export const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
/** A sentence of the record: `code`, **strong** and [links](address). Everything else is text. */
export const rich = (s) => esc(s).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>').replace(/\[([^\]]+)\]\(((?:https?:|\.{0,2}\/|#|[\w-]+\.)[^)\s]*)\)/g, '<a href="$2">$1</a>');
const attr = (o) => Object.entries(o).filter(([, v]) => v !== false && v != null).map(([k, v]) => (v === true ? ` ${k}` : ` ${k}="${esc(v)}"`)).join('');

/** The plain skin: native elements and the d- classes of page.css. A kit's skin replaces any of these. Each must keep the attributes it is given. */
export const plain = {
  head: '', css: '', scripts: '', bodyClass: '', rootAttrs: {}, theme: { attr: 'data-theme', light: 'light', dark: 'dark' },
  button: ({ label, attrs }) => `<button type="button" class="d-button"${attr(attrs)}><span data-docs-label>${esc(label)}</span></button>`,
  select: ({ id, label, options, value, attrs }) => `<label class="d-field" for="${id}"><span>${esc(label)}</span><select id="${id}"${attr(attrs)}>${options.map((o) => `<option value="${esc(o.value)}"${o.value === value ? ' selected' : ''}>${esc(o.label ?? o.value)}</option>`).join('')}</select></label>`,
  range: ({ id, label, min, max, step, value, unit, attrs }) => `<label class="d-field" for="${id}"><span>${esc(label)} <output data-docs-scale-value>${value}${unit ?? ''}</output></span><input id="${id}" type="range"${attr({ min, max, step: step ?? 1, value, ...attrs })}></label>`,
  badge: (text) => `<span class="d-badge">${esc(text)}</span>`,
  details: ({ summary, body }) => `<details class="d-details"><summary>${esc(summary)}</summary><div>${body}</div></details>`,
  table: ({ head, rows, attrs }) => `<div class="d-scroll" tabindex="0" role="group" aria-label="Table"><table class="d-table"${attr(attrs ?? {})}><thead><tr>${head.map((h) => `<th scope="col">${h}</th>`).join('')}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((c, i) => (i ? `<td>${c}</td>` : `<th scope="row">${c}</th>`)).join('')}</tr>`).join('')}</tbody></table></div>`,
};

export function html(r, skin, files) {
  const k = { ...plain, ...skin }, options = r.options ?? [], forms = r.forms ?? [], base = defaults(options), first = r.renderings?.[keyOf(options, base)];
  const code = ({ label, lang, text, attrs = {} }) => `<figure class="d-code"${attr(attrs)}><figcaption><span data-docs-code-label>${esc(label ?? lang ?? 'Code')}</span>${k.button({ label: 'Copy', attrs: { 'data-docs-copy': true, 'data-docs-live': true, hidden: true } })}</figcaption><pre tabindex="0"><code>${esc(text)}</code></pre></figure>`;
  const demo = (h, attrs = {}) => `<div class="d-preview"${attr(attrs)}>${h}</div>`;
  let geometry = 0;
  const block = {
    text: (b) => `<p>${rich(b.text)}</p>`,
    code: (b) => code({ label: b.label, lang: b.lang, text: b.code }),
    playground: (b) => `<div class="d-options" data-docs-live hidden>${options.map((o) => k.select({ id: `docs-${o.id}`, label: o.label, options: o.values, value: base[o.id], attrs: { 'data-docs-option': o.id } })).join('')}</div>${demo(first.preview, { 'data-docs-preview': true })}${forms.length > 1 ? `<div class="d-forms" role="group" aria-label="Way to write it" data-docs-live hidden>${forms.map((f, i) => k.button({ label: f.label, attrs: { 'data-docs-form': f.id, 'aria-pressed': String(i === 0) } })).join('')}</div>` : ''}${code({ label: forms[0].label, lang: forms[0].lang, text: first.code[forms[0].id], attrs: { 'data-docs-code': true } })}<p class="d-quiet" data-docs-note>${rich(forms[0].note ?? '')}</p>`,
    matrix: (b) => {
      const R = options.find((o) => o.id === b.rows), C = options.find((o) => o.id === b.columns), same = (o, v) => o.values.find((x) => x.value === v);
      const box = (row, col) => { const set = { ...base, ...b.fixed, [R.id]: row.value, [C.id]: col.value }; return `<div class="d-cell"><span class="d-cell-label" aria-hidden="true">${esc(col.label ?? col.value)}</span><div inert>${r.renderings[keyOf(options, set)].preview}</div>${`<button type="button" data-docs-live hidden data-docs-set="${esc(JSON.stringify(set))}" aria-label="Show ${esc(`${R.label} ${row.label ?? row.value}, ${C.label} ${col.label ?? col.value}`)} in the example"></button>`}</div>`; };
      return `<div class="d-matrix" style="--columns:${C.values.length}"><div class="d-matrix-head" aria-hidden="true"><span></span>${C.values.map((c) => `<span>${esc(c.label ?? c.value)}</span>`).join('')}</div>${R.values.map((row) => `<div class="d-matrix-row"><div><code>${esc(row.value)}</code>${row.use ? `<p>${rich(row.use)}</p>` : ''}</div>${C.values.map((c) => box(row, same(C, c.value))).join('')}</div>`).join('')}</div>`;
    },
    examples: (b) => b.items.map((x) => `<div class="d-example"${x.id ? ` id="${x.id}"` : ''}><h3>${esc(x.title)}</h3>${x.text ? `<p>${rich(x.text)}</p>` : ''}${demo(x.preview ?? x.code)}${code({ label: x.label ?? 'HTML', lang: x.lang, text: x.code })}</div>`).join(''),
    geometry: (b) => {
      const n = geometry++, s = b.scale, c0 = b.contexts[0], known = b.lengths.some((l) => l.values), heads = ['Length', ...(b.lengths.some((l) => l.how) ? ['How it is made'] : []), ...b.contexts.map((c) => esc(c.label))];
      const data = { root: b.root, parts: b.parts ?? [], axis: b.axis ?? 'x', scale: s, contexts: b.contexts, lengths: b.lengths.map((l) => ({ name: l.name, measure: l.measure, values: l.values })) };
      const show = (l, c) => { const v = at(l.values, c.id, s?.default); return `<span data-docs-length="${esc(l.name)}" data-context="${c.id}">${v === undefined ? '' : num(v)}</span>`; };
      return `${b.text ? `<p>${rich(b.text)}</p>` : ''}<div data-docs-geometry="${n}"><div data-docs-live hidden><div class="d-options">${b.contexts.length > 1 ? k.select({ id: `docs-context-${n}`, label: b.contextLabel ?? 'Show', options: b.contexts.map((c) => ({ value: c.id, label: c.label })), value: c0.id, attrs: { 'data-docs-context': true } }) : ''}${s ? k.range({ id: `docs-scale-${n}`, label: s.label, min: s.min, max: s.max, step: s.step, value: s.default, unit: s.unit, attrs: { 'data-docs-scale': true } }) : ''}</div><div class="d-drawing" data-docs-drawing role="img" aria-label="Dimensioned drawing"></div></div>${k.table({ head: heads, rows: b.lengths.map((l) => [`${esc(l.name)}${l.token ? `<br><code>${esc(l.token)}</code>` : ''}`, ...(heads[1] === 'How it is made' ? [rich(l.how ?? '')] : []), ...b.contexts.map((c) => show(l, c))]) })}<p class="d-quiet">${known ? (b.lengths.some((l) => l.measured) ? `Values are px, measured in ${esc(b.engine ?? 'a browser')}.` : 'Values are px, worked out from the kit’s own formulas.') : 'Values are px, measured here as the page draws them.'}</p><script type="application/json">${JSON.stringify(data).replace(/</g, '\\u003c')}</script></div>`;
    },
    usage: (b) => `<div class="d-usage">${b.use?.length ? `<div data-tone="do"><h3>Use</h3><ul>${b.use.map((x) => `<li>${rich(x)}</li>`).join('')}</ul></div>` : ''}${b.avoid?.length ? `<div data-tone="dont"><h3>Avoid</h3><ul>${b.avoid.map((x) => `<li>${rich(x)}</li>`).join('')}</ul></div>` : ''}</div>`,
    pairs: (b) => b.items.map((x) => `<div class="d-pair"><p><strong>${esc(x.title)}.</strong> ${rich(x.why ?? '')}</p><div><div data-tone="dont"><h3>Don’t</h3>${x.show ? demo(`<div inert>${x.bad}</div>`) : ''}${code({ label: 'HTML', text: x.bad })}</div><div data-tone="do"><h3>Do</h3>${x.show ? demo(`<div inert>${x.good}</div>`) : ''}${code({ label: 'HTML', text: x.good })}</div></div></div>`).join(''),
    rows: (b) => `<dl class="d-rows">${b.items.map((x) => `<div><dt><code>${esc(x.name)}</code>${(x.meta ?? []).map((m) => `<span>${rich(m)}</span>`).join('')}</dt><dd>${[x.text].flat().filter(Boolean).map((t) => `<p>${rich(t)}</p>`).join('')}</dd></div>`).join('')}</dl>`,
    table: (b) => k.table({ head: b.columns.map(esc), rows: b.rows.map((row) => row.map(rich)) }),
    links: (b) => `<ul class="d-links">${b.items.map((x) => `<li>${x.preview ? `<div inert>${x.preview}</div>` : ''}<div><a href="${esc(x.href)}">${esc(x.label)}</a>${x.text ? `<p>${rich(x.text)}</p>` : ''}</div></li>`).join('')}</ul>`,
    details: (b) => k.details({ summary: b.summary, body: b.blocks.map(run).join('') }),
  };
  const run = (b) => block[b.type](b);
  const toc = r.sections.map((s) => `<a data-docs-spy href="#${s.id}">${esc(s.title)}</a>`).join('');
  const nav = (r.nav ?? []).map((g) => `<section><h2>${esc(g.group)}</h2>${g.items.map((i) => (i.current ? `<a href="#top" aria-current="page">${esc(i.label)}</a><div class="d-toc" role="group" aria-label="On this page">${toc}</div>` : `<a href="${esc(i.href)}">${esc(i.label)}</a>`)).join('')}</section>`).join('');
  const data = { options: options.map((o) => ({ id: o.id, default: base[o.id] })), forms: forms.map((f) => ({ id: f.id, label: f.label, note: rich(f.note ?? ''), missing: f.missing ?? '' })), theme: k.theme,
    // A preview that is the first form's own code is stored once.
    renderings: Object.fromEntries(Object.entries(r.renderings ?? {}).map(([key, x]) => [key, x.preview === x.code[forms[0].id] ? { code: x.code } : x])) };
  const md = `${r.page.id}.md`, home = r.kit.home;
  return `<!doctype html>
<html lang="${r.page.lang ?? 'en'}"${attr(k.rootAttrs)}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(r.page.title)} · ${esc(r.kit.name)}</title>
<meta name="description" content="${esc(r.page.summary)}">
<link rel="alternate" type="text/markdown" href="${md}">
${r.kit.llms ? `<link rel="describedby" type="text/markdown" href="${esc(r.kit.llms)}">\n` : ''}${k.head}
<style>
${files.css}
${k.css}</style>
</head>
<body class="${esc(k.bodyClass)}">
<a class="d-skip" href="#top">Skip to content</a>
<header class="d-header"><div class="d-bar">${home ? `<a class="d-brand" href="${esc(home)}">${esc(r.kit.name)}</a>` : `<span class="d-brand">${esc(r.kit.name)}</span>`}<nav aria-label="Site">${(r.site ?? []).map((l) => `<a href="${esc(l.href)}"${l.current ? ' aria-current="true"' : ''}>${esc(l.label)}</a>`).join('')}</nav><span class="d-end"><span>${esc(r.kit.version)}</span>${k.button({ label: 'Theme', attrs: { 'data-docs-theme': true, 'data-docs-live': true, hidden: true, 'aria-label': 'Theme: switch between light and dark' } })}</span></div>
<details class="d-here"><summary><span>On this page</span> <strong data-docs-here>${esc(r.sections[0].title)}</strong></summary><nav aria-label="On this page">${toc}</nav></details></header>
<div class="d-page${nav ? '' : ' d-no-rail'}">
${nav ? `<nav class="d-rail" aria-label="${esc(r.page.kind ? `${r.page.kind}s` : 'Pages')}">${nav}</nav>` : `<nav class="d-rail" aria-label="On this page">${toc}</nav>`}
<main id="top" tabindex="-1">
<header class="d-head">${r.page.group ? `<p class="d-quiet">${esc(r.page.group)}</p>` : ''}<h1>${esc(r.page.title)}</h1><p>${rich(r.page.summary)}</p><p class="d-meta">${[r.page.status, r.page.since && `Since ${r.page.since}`].filter(Boolean).map(k.badge).join('')}<a href="${md}">Markdown</a>${(r.links ?? []).map((l) => `<a href="${esc(l.href)}">${esc(l.label)}</a>`).join('')}</p></header>
${r.sections.map((s) => `<section class="d-section" id="${s.id}" aria-labelledby="${s.id}-title">${(s.aliases ?? []).map((a) => `<span class="d-alias" id="${a}"></span>`).join('')}<h2 id="${s.id}-title">${esc(s.title)}</h2><div class="d-body">${s.blocks.map(run).join('\n')}</div></section>`).join('\n')}
${r.next ? `<nav class="d-next" aria-label="Next page"><a href="${esc(r.next.href)}"><span>Next</span>${esc(r.next.label)}</a></nav>` : ''}</main>
</div>
<script type="application/json" id="docs-data">${JSON.stringify(data).replace(/</g, '\\u003c')}</script>
${k.scripts}
<script type="module">
${files.js}</script>
</body>
</html>
`;
}
