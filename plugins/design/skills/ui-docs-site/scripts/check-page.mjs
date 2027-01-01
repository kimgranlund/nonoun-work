#!/usr/bin/env node
import './node-version.mjs';
// Opens a built docs page and holds it to its record.
//   node check-page.mjs page.html --record record.json [--serve https://cdn/kit@1/=folder …] [--open] [--measure measured.json] [--self-test]
// --serve answers an address from a folder; --open lets every other request through; --measure writes the lengths the drawing read, for a kit with no formulas; --measured holds the page to that file;
// --self-test breaks the page on purpose and expects each break to be caught.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { flags, launch, mapsOf, serve } from './lib/browser.mjs';
import { blocksOf, combinations, defaults, keyOf, withMeasured } from './lib/record.mjs';
const o = flags(process.argv.slice(2), ['serve', 'ignore'], ['open', 'self-test']), file = resolve(o._[0] ?? ''), HOME = 'https://docs.test/';
if (!o._[0] || !o.record) { console.error('usage: node check-page.mjs page.html --record record.json [--serve address=folder …] [--ignore pattern …] [--open] [--measure file | --measured file] [--widths 1440,390] [--self-test]'); process.exit(2); }
const record = JSON.parse(readFileSync(o.record, 'utf8')), folder = dirname(file), options = record.options ?? [], forms = record.forms ?? [], original = readFileSync(file, 'utf8');
const WIDTHS = (o.widths ?? '1920,1440,1200,1000,390,320').split(',').map(Number), ignore = (o.ignore ?? []).map((x) => new RegExp(x));
if (o.measured) withMeasured(record, JSON.parse(readFileSync(o.measured, 'utf8'))); // hold the drawing to the lengths measured before
const browser = await launch(), engine = `Chromium ${browser.version()}`;

/** A step that throws is a finding, not a crash: a broken page must be reported as broken. */
async function run(html, md, how = {}) {
  const bad = new Set(), missing = new Set(), measured = [];
  try { await steps(html, md, how, { bad, missing, measured }); } catch (e) { bad.add(`the check could not go on: ${e.message.split('\n')[0]}`); }
  for (const c of browser.contexts()) await c.close();
  for (const u of missing) if (!ignore.some((re) => re.test(u))) bad.add(`nothing answered for ${u}`);
  return { bad: [...bad], measured };
}
async function steps(html, md, { quick = false }, { bad, missing, measured }) {
  const say = (s) => bad.add(s);
  const open = async (width, scheme = 'light', extra = {}) => {
    const c = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: scheme, reducedMotion: 'reduce', ...extra });
    await c.route('**/*', (r) => (r.request().url().split(/[?#]/)[0] === HOME ? r.fulfill({ body: html, contentType: 'text/html' }) : serve([[HOME, folder], ...mapsOf(o.serve)], { missing, open: o.open })(r)));
    const p = await c.newPage(); p.setDefaultTimeout(5000); p.on('pageerror', (e) => say(`script error: ${e.message.split('\n')[0]}`)); await p.goto(HOME, { waitUntil: 'load' });
    if (extra.javaScriptEnabled !== false) { await p.waitForSelector('html[data-docs-ready]', { timeout: 15000, state: 'attached' }).catch(() => say('the page’s script never finished')); if (record.sections.some((s) => s.blocks.some((b) => b.type === 'geometry'))) await p.waitForSelector('[data-docs-drawing][data-drawn]', { timeout: 15000, state: 'attached' }).catch(() => say('the drawing never appeared')); await p.waitForTimeout(250); }
    return p;
  };
  // Layout and links, at each width.
  for (const [i, width] of (quick ? WIDTHS.slice(1, 5) : WIDTHS).entries()) {
    const p = await open(width, i % 2 ? 'dark' : 'light');
    const wide = await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth); if (wide > 0) say(`${width}px: the page scrolls sideways by ${wide}px`);
    const edge = await p.evaluate(() => Math.round(Math.min(document.querySelector('main h1').getBoundingClientRect().left, innerWidth - document.querySelector('main').getBoundingClientRect().right))); if (edge < 8) say(`${width}px: the page’s content is ${edge}px from the window’s edge`);
    const tight = await p.evaluate(() => [...document.querySelectorAll('.d-body')].some((b) => [...b.children].some((e, i, l) => i && e.getBoundingClientRect().height && l[i - 1].getBoundingClientRect().height && e.getBoundingClientRect().top - l[i - 1].getBoundingClientRect().bottom < 4))); if (tight) say(`${width}px: blocks in a section touch: something removed the page’s spacing`);
    for (const t of await p.evaluate(() => [...document.querySelectorAll('.d-cell, [data-docs-preview]')].filter((e) => [...e.querySelectorAll('*')].some((c) => { const a = c.getBoundingClientRect(), b = e.getBoundingClientRect(); return a.width && getComputedStyle(e).overflowX !== 'visible' && a.right > b.right + 1; })).map((e) => e.innerText.trim().slice(0, 40)))) say(`${width}px: a preview is cut off: ${t}`);
    for (const s of record.sections) for (const id of [s.id, ...(s.aliases ?? [])]) {
      const at = await p.evaluate(async (x) => { location.hash = ''; location.hash = x; for (let y = -1, still = 0, t = 0; still < 3 && t < 100; t++) { await new Promise((r) => setTimeout(r, 25)); still = scrollY === y ? still + 1 : 0; y = scrollY; } // a kit may scroll smoothly
        const e = document.getElementById(x); return e && { top: e.closest('section').getBoundingClientRect().top, head: document.querySelector('.d-header').getBoundingClientRect().bottom, here: document.querySelector('[data-docs-spy][aria-current]')?.hash.slice(1), end: innerHeight + scrollY >= document.documentElement.scrollHeight - 4 }; }, id);
      if (!at) { say(`#${id} is not on the page: links to it break`); continue; } if (at.top < at.head - 1) say(`${width}px: #${id} lands under the header`); if (at.here !== s.id && !at.end) say(`${width}px: at #${id} the page marks #${at.here}`);
    }
    await p.context().close();
  }
  const q0 = await open(1440); const marked = await q0.evaluate(() => { const l = [...document.querySelectorAll('.d-rail [data-docs-spy]')], look = (e) => { const s = getComputedStyle(e); return [s.color, s.fontWeight, s.backgroundColor, s.textDecorationLine, s.boxShadow, s.borderInlineStart].join(); }, now = l.find((e) => e.hasAttribute('aria-current')), rest = l.find((e) => e !== now); return !now || !rest || look(now) !== look(rest); }); if (!marked) say('the current section looks like the others in the list'); await q0.context().close();
  // A preview that looks the same with its content hidden shows a reader nothing.
  const q1 = await open(1440); await q1.addStyleTag({ content: '*,*::before,*::after{transition:none!important;animation:none!important}.d-header{display:none!important}' });
  for (const e of await q1.$$('[data-docs-preview], .d-cell > [inert]')) { const name = await e.evaluate((x) => x.parentElement.querySelector('[data-docs-set]')?.getAttribute('aria-label') ?? 'the example'), box = await e.boundingBox(); if (!box?.width || !box.height) { say(`a preview shows nothing: ${name}`); continue; } const shown = await e.screenshot(); await e.evaluate((x) => { for (const c of x.children) c.style.setProperty('visibility', 'hidden', 'important'); if (!x.children.length) x.textContent = ''; }); if (shown.equals(await e.screenshot())) say(`a preview shows nothing: ${name}`); }
  await q1.context().close();
  const p = await open(1440, 'light', { permissions: ['clipboard-read', 'clipboard-write'] });
  // The page, its Markdown and the record hold the same sections, and nothing private.
  const titles = await p.evaluate(() => [...document.querySelectorAll('main > section[id]')].map((s) => [s.id, s.querySelector('h2').textContent]));
  if (JSON.stringify(titles) !== JSON.stringify(record.sections.map((s) => [s.id, s.title]))) say(`the page’s sections are not the record’s: ${titles.map((t) => t[0]).join(', ')}`);
  for (const s of record.sections) { if (!md.includes(`<a id="${s.id}"></a>`) || !md.includes(`## ${s.title}`)) say(`the Markdown has no section ${s.id}`); }
  const text = await p.evaluate(() => document.body.innerText); for (const re of record.private ?? []) for (const [where, t] of [['page', text], ['Markdown', md]]) { const m = new RegExp(re).exec(t); if (m) say(`private text on the ${where}: ${m[0]}`); }
  const facts = new Set(blocksOf(record).flatMap((b) => (b.type === 'rows' ? b.items.map((x) => x.name) : b.type === 'links' ? b.items.map((x) => x.label) : [])));
  const whole = await p.evaluate(() => document.querySelector('main').textContent); for (const f of facts) { if (!whole.includes(f)) say(`“${f}” is in the record and not on the page`); if (!md.includes(f)) say(`“${f}” is in the record and not in the Markdown`); }
  if (md.length > 100000) say(`the Markdown is ${md.length} characters: over 100,000, some agents cut it off`);
  // An agent given only the page's address must find the Markdown.
  const link = await p.evaluate(() => [document.querySelector('head link[rel=alternate][type="text/markdown"]')?.getAttribute('href'), [...document.querySelectorAll('main a')].map((a) => a.getAttribute('href'))]);
  if (!link[0]) say('the head names no Markdown version'); else { if (!existsSync(join(folder, link[0]))) say(`the Markdown file ${link[0]} is not beside the page`); if (!link[1].includes(link[0])) say('the Markdown version has no visible link'); }
  // Every state of the example, in every form.
  if (await p.$('[data-docs-code]')) for (const { key, set } of combinations(options)) for (const f of forms) {
    const got = await p.evaluate(async ([s, form]) => { for (const [id, v] of Object.entries(s)) { const e = document.querySelector(`[data-docs-option="${id}"]`); if (e.localName.includes('-')) await customElements.whenDefined(e.localName); if (e.value !== v) { e.value = v; e.dispatchEvent(new Event('change', { bubbles: true, composed: true })); } } document.querySelector(`[data-docs-form="${form}"]`)?.click(); const c = document.querySelector('[data-docs-code]'); return { code: c.querySelector('code').textContent, off: c.querySelector('[data-docs-copy]').disabled, shows: JSON.parse(c.dataset.shows) }; }, [set, f.id]);
    const want = record.renderings[key].code[f.id]; if (keyOf(options, got.shows) !== key || got.shows.form !== f.id) say(`the picker can’t reach ${key} in ${f.id}`); if (got.code !== (want ?? f.missing)) say(`${key} in ${f.id} shows other code than the record’s`); if (got.off !== (want === null)) say(`${key} in ${f.id}: Copy is ${got.off ? 'off' : 'on'}`);
  }
  const cells = await p.$$('[data-docs-set]'); if (cells.length) { const c = cells.at(-1), want = JSON.parse(await c.getAttribute('data-docs-set')); await c.focus(); await p.keyboard.press('Enter'); await p.waitForTimeout(80); const got = await p.evaluate(() => JSON.parse(document.querySelector('[data-docs-code]').dataset.shows)); if (keyOf(options, got) !== keyOf(options, want)) say('a cell of the matrix does not load the example'); }
  const copy = await p.$('[data-docs-code] [data-docs-copy]:not([disabled])'); if (copy) { await copy.click(); await p.waitForTimeout(80); const [clip, code] = await p.evaluate(async () => [await navigator.clipboard.readText(), document.querySelector('[data-docs-code] code').textContent]); if (clip !== code) say('Copy does not copy the code shown'); }
  // The drawing is measured from the live component; the table is the record's. They must agree.
  for (const [i, b] of blocksOf(record).filter((x) => x.type === 'geometry').entries()) {
    const points = b.scale ? Array.from({ length: Math.floor((b.scale.max - b.scale.min) / (b.scale.step ?? 1)) + 1 }, (_, k) => b.scale.min + k * (b.scale.step ?? 1)) : [undefined], lengths = {};
    for (const c of b.contexts) for (const s of points) {
      const m = await p.evaluate(async ([n, id, scale]) => { const g = document.querySelector(`[data-docs-geometry="${n}"]`), box = g.querySelector('[data-docs-drawing]'), before = Number(box.dataset.drawn), pick = g.querySelector('[data-docs-context]'), range = g.querySelector('[data-docs-scale]'); if (pick) { if (pick.localName.includes('-')) await customElements.whenDefined(pick.localName); pick.value = id; pick.dispatchEvent(new Event('change', { bubbles: true })); } if (range && scale !== null) { range.value = String(scale); range.dispatchEvent(new Event('input', { bubbles: true })); } for (let t = 0; t < 100 && (Number(box.dataset.drawn) === before || box.dataset.context !== id || (scale !== null && box.dataset.scale !== String(scale))); t++) { if (!pick && !range) g.redraw(); await new Promise((r) => setTimeout(r, 20)); } await new Promise((r) => setTimeout(r, 40)); await g.redraw(); return JSON.parse(box.dataset.measured); }, [i, c.id, s ?? null]);
      for (const l of b.lengths) { const got = m[l.measure], v = l.values?.[c.id], want = v && typeof v === 'object' ? v[s] : v; if (got === undefined && want != null) say(`${l.name} (${c.label}): the drawing found no “${l.measure}”`); else if (want != null && Math.abs(got - want) > (b.tolerance ?? 0.06)) say(`${l.name} (${c.label}${s === undefined ? '' : `, ${s}${b.scale.unit ?? ''}`}): drawn ${got}, record ${want}`); if (s === undefined) (lengths[l.name] ??= {})[c.id] = got ?? null; else ((lengths[l.name] ??= {})[c.id] ??= {})[s] = got ?? null; }
    }
    measured.push(lengths);
  }
  await p.context().close();
  // With scripts off a reader still gets the example, its code and every section.
  const q = await open(1440, 'light', { javaScriptEnabled: false }), still = await q.locator('main').innerText(); await q.context().close();
  if (forms.length && !still.includes(record.renderings[keyOf(options, defaults(options))].code[forms[0].id].split('\n')[0].trim())) say('with scripts off, the first example has no code');
}

const mdFile = file.replace(/\.html$/, '.md'), md = existsSync(mdFile) ? readFileSync(mdFile, 'utf8') : '';
let code = 0;
if (o['self-test']) {
  console.log(`Testing deliberate breaks in ${engine}`);
  const geo = blocksOf(record).find((b) => b.type === 'geometry' && b.lengths.some((l) => l.values)), geoLen = geo?.lengths.find((l) => l.values), old = record.sections.find((s) => s.aliases?.length), row = blocksOf(record).find((b) => b.type === 'rows')?.items[0].name;
  const first = forms.length && record.renderings[keyOf(options, defaults(options))].code[forms[0].id], spec = (h, f) => h.replace(/<script type="application\/json">([\s\S]*?)<\/script><\/div>/, (m, j) => m.replace(j, () => JSON.stringify(f(JSON.parse(j))).replace(/</g, '\\u003c')));
  const breaks = { 'something wider than the screen': (h) => h.replace('<main ', '<div style="width:4000px;height:1px"></div><main '), 'a section renamed': (h) => h.replace(`id="${record.sections[0].id}"`, 'id="renamed"'),
    ...(old && { 'an old link removed': (h) => h.replace(`<span class="d-alias" id="${old.aliases[0]}"></span>`, '') }), ...(first && { 'example code that differs': (h) => h.replace(/(<script type="application\/json" id="docs-data">)([\s\S]*?)(<\/script>)/, (_, a, j, z) => { const d = JSON.parse(j), k = Object.keys(d.renderings)[0]; d.renderings[k].code[forms[0].id] += ' '; return a + JSON.stringify(d).replace(/</g, '\\u003c') + z; }) }),
    ...(geoLen && { 'a length measured from the wrong part': (h) => spec(h, (d) => ({ ...d, contexts: d.contexts.map((c) => ({ ...c, style: `${c.style ?? ''};zoom:1.25` })) })) }), ...(first && { 'a preview with nothing in it': (h) => h.replace('</head>', '<style>[data-docs-preview] > * { display: none !important; }</style></head>') }), ...(record.sections.length > 1 && { 'the current section not shown': (h) => h.replaceAll('a[data-docs-spy][aria-current]', 'a.none').replaceAll('.d-rail a[aria-current]', 'a.none') }), 'no Markdown link in the head': (h) => h.replace(/<link rel="alternate"[^>]*>/, '') };
  // On a page that already has a problem every break would look caught.
  const { bad: before } = await run(original, md, { quick: true }); if (before.length) { console.log(`NOT RUN: the page has ${before.length} problem(s) of its own. Fix these first:\n${before.map((x) => `problem  ${x}`).join('\n')}`); await browser.close(); process.exit(1); }
  for (const [name, change] of Object.entries(breaks)) { const h = change(original); if (h === original) { console.log(`MISSED  ${name}: the break changed nothing`); code = 1; continue; } const { bad } = await run(h, md, { quick: true }); if (!bad.length) code = 1; console.log(`${bad.length ? 'caught ' : 'MISSED '} ${name}${bad.length ? `: ${bad[0]}` : ''}`); }
  if (row) { const { bad } = await run(original, md.replaceAll(row, 'zzz'), { quick: true }); if (!bad.length) code = 1; console.log(`${bad.length ? 'caught ' : 'MISSED '} a fact missing from the Markdown${bad.length ? `: ${bad[0]}` : ''}`); }
} else {
  const { bad, measured } = await run(original, md); if (o.measure) writeFileSync(o.measure, JSON.stringify({ engine, geometry: measured }, null, 1));
  if (bad.length) console.log(`${record.page.id}: ${bad.length} problem(s) (${engine})`);
  console.log(bad.length ? bad.map((x) => `problem  ${x}`).join('\n') : `${record.page.id}: 0 problems at ${WIDTHS.length} widths, ${combinations(options).length * forms.length} code samples, ${measured.length} drawing(s) (${engine})`); code = bad.length ? 1 : 0;
}
await browser.close(); process.exit(code);
