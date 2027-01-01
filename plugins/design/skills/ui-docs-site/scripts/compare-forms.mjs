#!/usr/bin/env node
import './node-version.mjs';
// Proves, or disproves, that several ways to write a component draw the same thing. Never call two forms equal until this has compared them.
//   node compare-forms.mjs forms.json [--serve address=folder …] [--open]
// forms.json: { "head": "<link …>", "base": "utilities", "items": [{ "key": "primary/md", "forms": { "utilities": "<button …>", "recipe": "<button …>" } }], "ignore": ["^transition"] }
// Or take the forms from a record: { "head": "<link …>", "body": "class=\"app\"", "record": "record.json", "base": "utilities", "forms": ["recipe", "html"], "ignore": ["^inset"] }
// Forms whose styles differ are compared as pictures too: a different way to reach the same drawing is not a difference a reader sees.
// Give the head everything any of the forms needs: a missing stylesheet looks like a difference.
// A form is the HTML a browser gets: render a framework's form to HTML first (references/variants-and-geometry.md).
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { flags, launch, mapsOf, serve } from './lib/browser.mjs';
const o = flags(process.argv.slice(2), ['serve'], ['open', 'json']);
if (!o._[0]) { console.error('usage: node compare-forms.mjs forms.json [--serve address=folder …] [--open] [--show 6] [--json]'); process.exit(2); }
const job = JSON.parse(readFileSync(o._[0], 'utf8'));
if (job.record) job.items = Object.entries(JSON.parse(readFileSync(resolve(dirname(o._[0]), job.record), 'utf8')).renderings).map(([key, x]) => ({ key, forms: Object.fromEntries([job.base, ...job.forms].map((f) => [f, x.code[f] ?? null])) })).filter((x) => x.forms[job.base] !== null);
const browser = await launch(), missing = new Set(), result = {};
for (const scheme of ['light', 'dark']) {
  const c = await browser.newContext({ colorScheme: scheme, viewport: { width: 1280, height: 900 } }), URL0 = 'https://docs.test/';
  await c.route('**/*', (r) => (r.request().url() === URL0 ? r.fulfill({ contentType: 'text/html', body: `<!doctype html><html lang="en"><head>${job.head}<style>*,*::before,*::after{transition:none!important;animation:none!important}</style></head><body ${job.body ?? ''}><div id="a"></div></body></html>` }) : serve(mapsOf(o.serve), { missing, open: o.open })(r)));
  const p = await c.newPage(); await p.goto(URL0, { waitUntil: 'load' }); await p.waitForTimeout(300);
  for (const it of job.items) {
    const read = (html) => p.evaluate(async ([h, skip]) => {
      const a = document.getElementById('a'); a.innerHTML = h; for (const e of a.querySelectorAll('*')) if (e.localName.includes('-')) { await Promise.race([customElements.whenDefined(e.localName), new Promise((r) => setTimeout(r, 1000))]); await e.updateComplete; }
      const out = {}, res = skip.map((x) => new RegExp(x)), top = a.firstElementChild, visit = (e, path) => { const s = getComputedStyle(e), b = e.getBoundingClientRect(); for (const k of s) if (!k.startsWith('--') && !res.some((r) => r.test(k))) out[`${path} ${k}`] = s.getPropertyValue(k); out[`${path} box`] = `${b.width.toFixed(2)}×${b.height.toFixed(2)}`; [...e.children].forEach((x, i) => visit(x, `${path}>${i + 1}`)); if (e.shadowRoot) [...e.shadowRoot.children].filter((x) => x.localName !== 'style').forEach((x, i) => visit(x, `${path}>>>${i + 1}`)); };
      visit(top, 'root'); out['root text'] = a.innerText.trim(); out['root name'] = top.getAttribute('aria-label') ?? ''; out['root role'] = top.getAttribute('role') ?? top.localName; return out;
    }, [html, ['^perspective-origin', '^transform-origin', ...(job.ignore ?? [])]]);
    const shot = () => p.screenshot({ clip: { x: 0, y: 0, width: 640, height: 320 } }), base = await read(it.forms[job.base]);
    for (const [name, html] of Object.entries(it.forms)) { if (name === job.base) continue; const r = (result[name] ??= { same: 0, picture: 0, differ: [], none: 0 }); if (html === null) { r.none++; continue; } const got = await read(html), diff = [...new Set([...Object.keys(base), ...Object.keys(got)])].filter((k) => base[k] !== got[k]); if (!diff.length) { r.same++; continue; } const now = await shot(); await read(it.forms[job.base]); if (now.equals(await shot())) { r.picture++; continue; } r.differ.push(`${it.key} (${scheme}): ${diff.slice(0, 4).map((k) => `${k} ${base[k] ?? 'none'} → ${got[k] ?? 'none'}`).join('; ')}${diff.length > 4 ? `; ${diff.length - 4} more` : ''}`); }
  }
  await c.close();
}
await browser.close();
for (const u of missing) console.log(`note     nothing answered for ${u}`);
if (o.json) console.log(JSON.stringify(result, null, 1)); else for (const [name, r] of Object.entries(result)) { console.log(`${name} against ${job.base}: ${r.same} the same in every style, ${r.picture} the same in a picture only, ${r.differ.length} differ${r.none ? `, ${r.none} with no such form` : ''} (at rest, light and dark counted apart)`); for (const d of r.differ.slice(0, Number(o.show ?? 6))) console.log(`  differs  ${d}`); }
process.exit(Object.values(result).some((r) => r.differ.length) ? 1 : 0);
