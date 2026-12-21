#!/usr/bin/env node
// Browser check for paint that vanishes or bleeds after compositing. It renders the worked examples of the references
// (the css block itself, read from the file) in Chromium (edges in Firefox too) at device scale 1 and reads the screenshot's pixels.
//
//   node scripts/check-paint.mjs <project-with-playwright> [layers|edges|mono]      default: every case
//
//   layers  references/lighting.md › Layer slots: each shadow layer toggles alone; then a pair report of functional and
//           relief pairs on the page and in a panel (light, dark, every state), with actual-size crops
//   edges   references/line-and-mono.md › Edges in forced colours: a field and an overlay keep an edge in normal,
//           increased contrast and forced colours, their boxes stay fixed, and Tab shows a separate focus ring; in
//           forced colours the field's edge is CanvasText and the ring Highlight, so each line of the recipe is held
//   mono    references/line-and-mono.md › Inspected artwork: decorative media turns grey, the inspected copy does not
//
// Each case also renders broken variants (the paint the guidance used to allow), which must fail the same assertions, by
// name. The project path only supplies Playwright, its Chromium and, for edges, its Firefox. Functional pairs are held to ui-colors' `apca.ui`,
// read from the sibling skill. Crops and pairs.json go to a fresh temporary folder, printed at the end and kept.
// Exit 0 when every case passes and every broken variant fails, 1 otherwise, 2 for a usage or setup error.
import { createRequire } from 'node:module';
import { existsSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..'), COLORS = resolve(ROOT, '../ui-colors/scripts');
const NAMES = ['layers', 'edges', 'mono'], [pwPath, only, ...rest] = process.argv.slice(2);
const stop = (why) => { console.error(why); process.exit(2); };
if (!pwPath || pwPath.startsWith('-') || rest.length || (only && !NAMES.includes(only))) stop(`usage: node scripts/check-paint.mjs <project-with-playwright> [${NAMES.join('|')}]`);
const req = createRequire(join(resolve(pwPath), 'package.json'));
let chromium;
for (const name of ['playwright', 'playwright-core']) try { chromium ??= req(name).chromium; } catch { /* try the next name */ }
if (!chromium) stop(`no playwright or playwright-core found from ${resolve(pwPath)}`);
if (!existsSync(join(COLORS, 'system/contrast.js'))) stop('needs the ui-colors skill beside this one: its APCA function and apca.ui threshold judge the functional pairs');
const { apcaLc } = await import(pathToFileURL(join(COLORS, 'system/contrast.js')));
const UI = Number(/APCA_DEFAULTS = \{[^}]*?\bui: (\d+)/.exec(readFileSync(join(COLORS, 'system.mjs'), 'utf8'))?.[1]);
if (!UI) stop('ui-colors/scripts/system.mjs no longer states APCA_DEFAULTS.ui');

const OUT = mkdtempSync(join(tmpdir(), 'check-paint-'));
const browser = await chromium.launch({ args: ['--force-color-profile=srgb'] });
const decoder = await browser.newPage();

// ---------------------------------------------------------------- helpers
/** The css block of a reference that holds `marker`: the example a reader copies. */
function recipe(doc, marker) {
  const css = [...readFileSync(join(ROOT, 'references', doc), 'utf8').matchAll(/```css\n([\s\S]*?)```/g)].map((m) => m[1]).find((b) => b.includes(marker));
  if (!css) throw new Error(`references/${doc} has no css example with ${marker}`);
  return css;
}
const edit = (css, from, to) => { const out = css.replace(from, to); if (out === css) throw new Error(`broken variant: the example no longer holds ${from}`); return out; };
async function open(css, body, media = {}, engine = browser) {
  const page = await engine.newPage({ viewport: { width: 640, height: 320 }, deviceScaleFactor: 1 });
  await page.emulateMedia({ colorScheme: 'light', ...media });
  await page.setContent(`<!doctype html><html lang="en"><meta charset="utf-8"><style>*{box-sizing:border-box}body{margin:0}${css}</style>${body}`);
  return page;
}
/** A screenshot as pixels: at(x, y) is [r, g, b] at a page coordinate. `file` keeps the crop. */
async function shoot(page, clip, file) {
  const png = await page.screenshot({ ...(clip ? { clip } : {}), ...(file ? { path: join(OUT, file) } : {}) });
  const { w, h, data } = await decoder.evaluate(async (b64) => {
    const bmp = await createImageBitmap(await (await fetch(`data:image/png;base64,${b64}`)).blob());
    const c = new OffscreenCanvas(bmp.width, bmp.height).getContext('2d'); c.drawImage(bmp, 0, 0);
    return { w: bmp.width, h: bmp.height, data: [...c.getImageData(0, 0, bmp.width, bmp.height).data] };
  }, png.toString('base64'));
  const x0 = clip?.x ?? 0, y0 = clip?.y ?? 0;
  return { w, h, data, at: (x, y) => { const i = ((y - y0) * w + (x - x0)) * 4; return data.slice(i, i + 3); } };
}
const box = (page, sel) => page.locator(sel).evaluate((e) => { const r = e.getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; });
const same = (a, b) => a.every((v, i) => Math.abs(v - b[i]) <= 1);
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const rgb = (c) => `rgb(${c.join(' ')})`;
/** Lc between two painted colours: apcaLc takes L* tones, so each pixel is converted first. */
function lc(a, b) {
  const tone = (c) => { const [r, g, bl] = c.map((v) => ((v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)), y = 0.2126 * r + 0.7152 * g + 0.0722 * bl; return y > 216 / 24389 ? 116 * Math.cbrt(y) - 16 : y * 24389 / 27; };
  return same(a, b) ? 0 : apcaLc(tone(a), tone(b));
}
const layersOf = (v) => (v === 'none' ? [] : v.split(/,(?![^(]*\))/).map((s) => s.trim()));

let failures = 0;
const line = (ok, text) => { if (!ok) failures++; console.log(`${ok ? 'ok  ' : 'FAIL'} ${text}`); };
/** The example must give no finding; a broken variant must give one that matches every named pattern. */
const passes = (label, found) => line(!found.length, `${label}${found.length ? `\n     ${found.join('\n     ')}` : ''}`);
const fails = (label, found, ...wants) => {
  const missing = wants.filter((w) => !found.some((f) => w.test(f)));
  line(!missing.length, `broken: ${label} ${missing.length ? `was not caught (no finding matches ${missing.join(', ')}; got: ${found.join('; ') || 'none'})` : `is caught: ${found.find((f) => wants[0].test(f))}`}`);
};

// ---------------------------------------------------------------- layers (#384)
const SLOTS = ['edge', 'contact', 'cast'];
async function layerFindings(css) {
  const paint = ':root{--colors-paint-bevel-top:rgb(200 0 0);--colors-paint-cast-1:rgb(0 120 0);--colors-paint-cast-2:rgb(0 0 200)} .layered{position:absolute;left:16px;top:16px;width:32px;height:32px;background:#ccc}';
  const page = await open(paint + css, '<div class="layered"></div>'), el = page.locator('.layered'), found = [], clip = { x: 0, y: 0, width: 64, height: 64 };
  const read = async (file) => ({ shadow: await el.evaluate((e) => getComputedStyle(e).boxShadow), box: await box(page, '.layered'), px: (await shoot(page, clip, file)).data });
  // What the pixels must be: the same element with a literal list, painted without the slots.
  const literal = async (list) => { await el.evaluate((e, v) => { e.style.boxShadow = v; }, list); const { px } = await read(); await el.evaluate((e) => { e.style.boxShadow = ''; }); return px; };
  const all = await read(), full = layersOf(all.shadow);
  if (full.length !== 3) found.push(`the example paints ${full.length} layers, not 3`);
  for (const [i, slot] of SLOTS.entries()) {
    await el.evaluate((e, s) => { e.dataset[s] = 'off'; }, slot);
    const got = await read(), list = layersOf(got.shadow), rest = full.filter((_, k) => k !== i);
    if (list.length !== 3 || !eq(list.filter((_, k) => k !== i), rest)) found.push(`${slot} off: the other layers changed, computed box-shadow is ${got.shadow}`);
    if (!eq(got.px, await literal(rest.join(', ')))) found.push(`${slot} off: the pixels are not those of the other two layers alone`);
    if (eq(got.px, all.px)) found.push(`${slot} off: nothing changed`);
    if (!eq(got.box, all.box)) found.push(`${slot} off: the box moved`);
    await el.evaluate((e, s) => { delete e.dataset[s]; }, slot);
  }
  await el.evaluate((e) => { e.dataset.shadows = 'off'; });
  const none = await read();
  if (none.shadow !== 'none' || !eq(none.px, await literal('none')) || !eq(none.box, all.box)) found.push(`all off: expected a whole box-shadow of none, got ${none.shadow}`);
  await page.close();
  return found;
}

// Two generic specimens on two grounds. `mark` pairs carry information and meet apca.ui; `relief` pairs are judged by eye
// from the crop, and flagged only when both sides are the same colour. ui-colors gives disabled pairs no threshold.
const PAINT = {
  light: { page: '#ffffff', panel: '#e4e4e4', track: '#9a9a9a', fill: '#222222', nut: '#b4b4b4', sleeve: '#6e6e6e', hole: '#1c1c1c', plug: '#f2f2f2', live: '#b3261e', trackOff: '#c4c4c4', fillOff: '#a4a4a4', sleeveOff: '#989898', holeOff: '#767676' },
  dark: { page: '#101010', panel: '#262626', track: '#707070', fill: '#f0f0f0', nut: '#4a4a4a', sleeve: '#8a8a8a', hole: '#000000', plug: '#f2f2f2', live: '#ffb4ab', trackOff: '#444444', fillOff: '#666666', sleeveOff: '#646464', holeOff: '#303030' },
};
const PARTS = {
  slider: { width: 96, height: 8, states: ['rest', 'disabled'],
    html: '<div class="track"><div class="fill"></div></div>',
    points: { ground: [80, -4], track: [80, 4], fill: [16, 4] },
    pairs: [['track', 'ground', () => 'mark'], ['fill', 'track', () => 'mark', 'fill/empty']] },
  jack: { width: 32, height: 32, states: ['empty', 'armed', 'connected', 'disabled'],
    html: '<div class="nut"><div class="sleeve"><div class="hole"></div></div></div>',
    points: { ground: [-4, 16], nut: [3, 16], sleeve: [8, 16], hole: [16, 16] },
    pairs: [['nut', 'ground', () => 'relief'], ['sleeve', 'nut', (s) => (s === 'armed' ? 'mark' : 'relief')], ['hole', 'sleeve', (s) => (s === 'connected' ? 'mark' : 'relief')]] },
};
const PART_CSS = `.page,.panel{position:relative;height:64px;padding:16px;display:flex;gap:32px;align-items:center} .page>*,.panel>*{flex:none}
.page{background:var(--page)} .panel{background:var(--panel)}
.track{width:96px;height:8px;background:var(--track)} .fill{width:32px;height:8px;background:var(--fill)}
[data-state=disabled] .track{background:var(--trackOff)} [data-state=disabled] .fill{background:var(--fillOff)}
.nut,.sleeve,.hole{border-radius:50%;display:grid;place-items:center} .nut{width:32px;height:32px;background:var(--nut)}
.sleeve{width:20px;height:20px;background:var(--sleeve)} .hole{width:10px;height:10px;background:var(--hole)}
[data-state=armed] .sleeve{background:var(--live)} [data-state=connected] .hole{background:var(--plug)} [data-state=disabled] .sleeve{background:var(--sleeveOff)} [data-state=disabled] .hole{background:var(--holeOff)}`;
async function pairRows(prefix, parts, change = {}) {
  const rows = [];
  for (const [scheme, base] of Object.entries(PAINT)) {
    const paint = { ...base, ...(change[scheme] || {}) }, vars = Object.entries(paint).map(([k, v]) => `--${k}:${v}`).join(';');
    const specimens = parts.flatMap((part) => PARTS[part].states.map((state) => [part, state]));
    const strip = (g) => `<div class="${g}">${specimens.map(([p, s]) => `<div id="${g}-${p}-${s}" data-state="${s}">${PARTS[p].html}</div>`).join('')}</div>`;
    const page = await open(`:root{color-scheme:${scheme};${vars}}${PART_CSS}`, strip('page') + strip('panel'), { colorScheme: scheme });
    await shoot(page, { x: 0, y: 0, width: 640, height: 128 }, `${prefix}-${scheme}.png`);
    for (const ground of ['page', 'panel']) for (const [part, state] of specimens) {
      const P = PARTS[part], b = await box(page, `#${ground}-${part}-${state}`), file = `${prefix}-${scheme}-${ground}-${part}-${state}.png`;
      if (b.width !== P.width || b.height !== P.height) throw new Error(`the ${part} specimen is ${b.width} × ${b.height}, not at its intended size`);
      const px = await shoot(page, { x: b.x - 8, y: b.y - 8, width: P.width + 16, height: P.height + 16 }, file);
      const at = (n) => px.at(b.x + P.points[n][0], b.y + P.points[n][1]);
      for (const [a, z, kindOf, name] of P.pairs) {
        const kind = kindOf(state), ca = at(a), cz = at(z), value = lc(ca, cz), off = state === 'disabled';
        const verdict = same(ca, cz) ? 'invisible' : kind === 'relief' ? 'judge the crop' : off ? 'no threshold' : value < UI ? 'below apca.ui' : 'ok';
        rows.push({ pair: name || `${a}/${z === 'ground' ? ground : z}`, on: ground, scheme, state, kind, colours: [rgb(ca), rgb(cz)], lc: Math.round(value * 10) / 10, verdict, crop: file });
      }
    }
    await page.close();
  }
  return rows;
}
const flags = (rows) => rows.filter((r) => ['invisible', 'below apca.ui'].includes(r.verdict)).map((r) => `${r.pair} on the ${r.on}, ${r.scheme}, ${r.state}: ${r.colours.join(' against ')} is ${r.verdict} (Lc ${r.lc})`);

async function layers() {
  const css = recipe('lighting.md', '.layered');
  passes('each layer toggles alone, siblings and box unchanged; a whole box-shadow of none is accepted', await layerFindings(css));
  fails('contact slot set to none', await layerFindings(edit(css, /(\[data-contact="off"\] \{ --slot-contact: )[^;]+/, '$1none')), /^contact off: the other layers changed, computed box-shadow is none/, /^contact off: the pixels/);
  const good = await pairRows('pairs', ['slider', 'jack']);
  passes(`${good.length} pairs separate on the page and in the panel, light and dark, in every state`, flags(good));
  for (const r of good) console.log(`     ${[r.pair, `on ${r.on}`, r.scheme, r.state, r.kind, r.colours.join(' / '), `Lc ${r.lc}`, r.verdict].join(' · ')}`);
  const grey = { track: '#888888', panel: '#888888', trackOff: '#888888' }, lost = await pairRows('broken-track', ['slider'], { light: grey, dark: grey }), found = flags(lost);
  fails('a #888 track on a #888 panel', found, ...['light', 'dark'].flatMap((s) => ['rest', 'disabled'].map((st) => new RegExp(`^track/panel on the panel, ${s}, ${st}: .* invisible`))));
  line(!found.some((f) => f.startsWith('track/page')), 'the same track passes on the page: only the panel sample shows the loss');
  const merged = await pairRows('broken-jack', ['jack'], { light: { sleeve: '#1c1c1c', nut: '#1c1c1c' } });
  fails('a jack whose nut, sleeve and hole merge', flags(merged), /^sleeve\/nut on the panel, light, empty/, /^hole\/sleeve on the panel, light, empty/);
  writeFileSync(join(OUT, 'pairs.json'), JSON.stringify({ apcaUi: UI, example: good, brokenTrack: lost, brokenJack: merged }, null, 1));
}

// ---------------------------------------------------------------- edges (#393)
const LEGS = { normal: {}, 'increased contrast': { contrast: 'more' }, 'forced colours': { forcedColors: 'active' } };
const EDGE_PAINT = `:root{--line-strong:#767676;--recessed-face:#fff;--overlay-face:#fff;--overlay-shadow:inset 0 0 0 1px var(--line-strong);--colors-focus-ring:#0b57d0;background:#fff}
@media (prefers-contrast:more){:root{--line-strong:#000}}
.edge-field,.edge-menu{position:absolute!important;left:24px;width:160px;margin:0;padding:0 8px} .edge-field{top:24px;height:32px} .edge-menu{top:80px;height:64px;padding:16px}
.edge-menu button{display:block;width:96px;height:24px;border:0;background:none}
.sys{position:absolute;left:300px;top:24px;width:8px;height:8px} .sys+.sys{left:320px}`;
// Each line of the forced-colours recipe shows in one engine only: Chromium repaints a focused field's border without the
// first and draws the ring in Highlight without the last; Firefox draws that ring in CanvasText without it.
let firefox;
async function edgeFindings(css, name) {
  const found = [], boxes = {};
  const runs = [...Object.entries(LEGS).map(([leg, media]) => [leg, media, browser]), ['forced colours (Firefox)', LEGS['forced colours'], firefox]];
  for (const [leg, media, engine] of runs) {
    const forced = leg.startsWith('forced colours'), file = `edges-${name}-${leg.replace(/[()]/g, '').replace(/ /g, '-')}`;
    const page = await open(EDGE_PAINT + css, '<input class="edge-field" aria-label="Name"><div class="edge-menu"><button>Item</button></div><i class="sys" style="background:CanvasText"></i><i class="sys" style="background:Highlight"></i>', media, engine);
    const on = await page.evaluate(() => ({ contrast: matchMedia('(prefers-contrast: more)').matches, forced: matchMedia('(forced-colors: active)').matches }));
    if (on.forced !== forced || (leg === 'increased contrast' && !on.contrast)) throw new Error(`the browser did not emulate ${leg}`);
    const B = { field: await box(page, '.edge-field'), overlay: await box(page, '.edge-menu') }, item = await box(page, '.edge-menu button');
    boxes[leg] = [B, item];
    const sides = (b) => { const mx = b.x + 40, my = b.y + 8, r = b.x + b.width - 1, d = b.y + b.height - 1; return { left: [[b.x, my], [-1, 0]], right: [[r, my], [1, 0]], top: [[mx, b.y], [0, -1]], bottom: [[mx, d], [0, 1]] }; };
    const edge = (px, part, when) => { for (const [side, [[x, y], [dx, dy]]] of Object.entries(sides(B[part]))) {
      const e = px.at(x, y), inn = px.at(x - 3 * dx, y - 3 * dy), out = px.at(x + dx, y + dy);
      if (lc(e, inn) < UI || lc(e, out) < UI) found.push(`${leg}: the ${part} has no ${side} edge${when} (${rgb(e)} between ${rgb(out)} and ${rgb(inn)})`);
    } };
    const rest = await shoot(page, null, `${file}.png`), text = rest.at(304, 28), highlight = rest.at(324, 28);
    // In forced colours the field's edge is CanvasText and the focus ring Highlight, so focus stays apart from the edge.
    const fieldEdge = (px, when) => { const c = px.at(B.field.x, B.field.y + 8); if (forced && !same(c, text)) found.push(`${leg}: the field's edge${when} is not CanvasText (${rgb(c)}, not ${rgb(text)})`); };
    edge(rest, 'field', ''); edge(rest, 'overlay', ''); fieldEdge(rest, '');
    for (const [part, b] of [['field', B.field], ['overlay', item]]) {   // the first Tab reaches the field, the second the overlay's item
      await page.keyboard.press('Tab');
      const px = await shoot(page, null, `${file}-focus-${part}.png`), y = b.y + 8;
      const ring = px.at(b.x - 3, y), before = rest.at(b.x - 3, y), gap = px.at(b.x - 1, y);
      if (lc(ring, before) < UI || !same(gap, before)) found.push(`${leg}: Tab shows no focus ring outside the ${part === 'field' ? 'field' : 'overlay item'} (${rgb(ring)} on ${rgb(before)})`);
      if (forced && !same(ring, highlight)) found.push(`${leg}: the focus ring of the ${part === 'field' ? 'field' : 'overlay item'} is not Highlight (${rgb(ring)}, not ${rgb(highlight)})`);
      edge(px, 'field', ` while the ${part} has focus`); edge(px, 'overlay', ` while the ${part} has focus`); fieldEdge(px, ` while the ${part} has focus`);
      if (!eq([await box(page, '.edge-field'), await box(page, '.edge-menu')], [B.field, B.overlay])) found.push(`${leg}: focus moved a box`);
    }
    await page.close();
  }
  for (const leg of Object.keys(LEGS)) if (!eq(boxes[leg], boxes.normal)) found.push(`${leg}: a box differs from normal`);
  return { found, boxes };
}
async function edges() {
  firefox = await req('playwright').firefox.launch().catch((e) => stop(`edges needs Playwright's Firefox as well as Chromium: ${e.message.split('\n')[0]}`));
  const css = recipe('line-and-mono.md', '.edge-field'), FORCED = /@media \(forced-colors: active\) \{[\s\S]*?\n\}/;
  const good = await edgeFindings(css, 'example');
  passes('field and overlay keep all four edges, a fixed box and a separate focus ring in normal, increased contrast and forced colours', good.found);
  const shadowOnly = await edgeFindings(edit(edit(css, FORCED, ''), /border: 1px solid var\(--line-strong\);/, 'border: 0; box-shadow: inset 0 0 0 1px var(--line-strong);'), 'shadow-only');
  fails('both edges drawn only as inset shadows', shadowOnly.found, /^forced colours: the field has no left edge \(/, /^forced colours: the overlay has no left edge \(/);
  line(shadowOnly.found.every((f) => f.startsWith('forced colours')), 'the shadow-only edges pass in normal and increased contrast: only the forced-colours sample shows the loss');
  line(eq(Object.values(shadowOnly.boxes).map((b) => b[0]), Object.values(good.boxes).map((b) => b[0])), 'the boxes are the same with and without the fallback');
  for (const [what, part, want] of [
    ["the field's forced border line removed", /\n *\.edge-field \{ border-color: CanvasText; \}/, /^forced colours: the field's edge while the field has focus is not CanvasText/],
    ["the overlay's forced edge line removed", /\n *\.edge-menu::after \{[^}]*\}/, /^forced colours: the overlay has no left edge \(/],
    ['the forced focus outline line removed', /\n *\.edge-field:focus-visible, \.edge-menu :focus-visible \{ outline-color: Highlight; \}/, /^forced colours \(Firefox\): the focus ring of the field is not Highlight/],
  ]) fails(what, (await edgeFindings(edit(css, part, ''), what.replace(/\W+/g, '-'))).found, want);
  fails('the forced-colours block removed', (await edgeFindings(edit(css, FORCED, ''), 'no-block')).found, /^forced colours: the overlay has no left edge \(/);
  const outline = `${edit(edit(css, FORCED, ''), /border: 1px solid var\(--line-strong\);/, 'border: 0; box-shadow: inset 0 0 0 1px var(--line-strong);').replace('.edge-field:focus-visible', '.edge-field:focus-visible:focus-visible')}\n@media (forced-colors: active) { .edge-field, .edge-menu { outline: 1px solid CanvasText; outline-offset: -1px; } }`;
  fails('an outline used as the edge', (await edgeFindings(outline, 'outline')).found, /^forced colours: the field has no left edge while the field has focus/);
}

// ---------------------------------------------------------------- mono (#394)
const MONO_CSS = `:root{--ink:#1a1a1a;--bg:#fff;--line-strong:#0057ff;--solid-face:#b3261e;--media-filter:none} [data-chroma="mono"]{--media-filter:grayscale(1);--solid-face:var(--ink)}
body{padding:16px;display:flex;gap:16px} img{display:block;width:64px;height:64px} .control{width:64px;height:64px;background:var(--solid-face)} .inspector>.guides[hidden]{display:none}`;
const GROUNDS = { white: [255, 255, 255], black: [0, 0, 0] }, RED = [255, 0, 0];
const source = await decoder.evaluate(() => { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'); g.fillStyle = '#f00'; g.fillRect(0, 0, 32, 64); return c.toDataURL(); });
async function monoFindings(css, name, { app = '', exportBytes = 'source' } = {}) {
  const found = [], exports = new Set(), boxes = new Set();
  const page = await open(MONO_CSS + css + app, `<img class="media" src="${source}" alt=""><div class="inspector"><div class="ground"></div><img class="media artwork" src="${source}" alt="Artwork"><div class="guides"></div></div><div class="control"></div>`);
  await page.locator('img').evaluateAll((all) => Promise.all(all.map((i) => i.decode())));
  const deco = await box(page, '.media:not(.artwork)'), art = await box(page, '.artwork'), ctl = await box(page, '.control');
  const grey = (c) => Math.max(...c) - Math.min(...c) <= 1;
  if (!same((await shoot(page)).at(deco.x + 16, deco.y + 32), RED)) found.push('chroma colour: the decorative copy is not red');
  await page.evaluate(() => { document.documentElement.dataset.chroma = 'mono'; });
  for (const [ground, want] of Object.entries(GROUNDS)) for (const bounds of [true, false]) {
    await page.evaluate(([g, b]) => { document.querySelector('.ground').style.background = g; document.querySelector('.guides').hidden = !b; }, [ground, bounds]);
    const px = await shoot(page, null, `mono-${name}-${ground}-bounds-${bounds ? 'on' : 'off'}.png`), where = `${ground} ground, bounds ${bounds ? 'on' : 'off'}`;
    const opaque = px.at(art.x + 16, art.y + 32), clear = px.at(art.x + 48, art.y + 32), guide = px.at(art.x, art.y + 32), copy = px.at(deco.x + 16, deco.y + 32);
    if (!same(opaque, RED)) found.push(`${where}: the inspected red pixel is ${rgb(opaque)}`);
    if (!same(clear, want)) found.push(`${where}: the transparent pixel is ${rgb(clear)}, not the ground`);
    if (same(guide, RED) === bounds) found.push(`${where}: the bounds guide is ${bounds ? 'missing' : 'still drawn'}`);
    if (!grey(copy)) found.push(`${where}: the decorative copy is ${rgb(copy)}, not grey`);
    if (!grey(px.at(ctl.x + 32, ctl.y + 32))) found.push(`${where}: the control is not grey`);
    boxes.add(JSON.stringify(await box(page, '.artwork')));
    // The export is the source's own bytes; the broken form saves the composed preview.
    exports.add(exportBytes === 'source' ? await page.locator('.artwork').evaluate(async (i) => btoa(String.fromCharCode(...new Uint8Array(await (await fetch(i.currentSrc)).arrayBuffer()))))
      : (await page.screenshot({ clip: art })).toString('base64'));
  }
  if (exports.size !== 1 || !exports.has(source.split(',')[1])) found.push(`the export is not the source: ${exports.size} different file(s) across the grounds and bounds`);
  if (boxes.size !== 1) found.push('the artwork moved');
  await page.emulateMedia({ forcedColors: 'active' });
  const forced = await shoot(page, null, `mono-${name}-forced-colours.png`);
  if (!same(forced.at(art.x + 16, art.y + 32), RED)) found.push(`forced colours: the inspected red pixel is ${rgb(forced.at(art.x + 16, art.y + 32))}`);
  if (await page.evaluate(() => [...document.querySelectorAll('body, body *')].some((e) => getComputedStyle(e).forcedColorAdjust !== 'auto'))) found.push("the example overrides the user's forced colours");
  await page.close();
  return found;
}
async function mono() {
  const css = recipe('line-and-mono.md', '.inspector'), unfiltered = /filter: none;/;
  passes('decorative copy and control grey; inspected pixels red, transparent ones the ground, export byte-identical, on white and black with bounds on and off', await monoFindings(css, 'example'));
  fails('the filter on the inspected image, as on all media', await monoFindings(edit(css, unfiltered, ''), 'image-filter'), /^white ground, bounds on: the inspected red pixel/, /^black ground, bounds off: the inspected red pixel/);
  fails('the filter on the parent, with none on the image', await monoFindings(css, 'parent-filter', { app: '[data-chroma="mono"] .inspector{filter:grayscale(1)}' }), /^white ground, bounds on: the inspected red pixel/, /^black ground, bounds off: the inspected red pixel/);
  fails('no filter anywhere', await monoFindings(edit(css, /filter: var\(--media-filter\);/, ''), 'no-filter'), /the decorative copy is rgb\(255 0 0\), not grey/);
  fails('an export of the composed preview', await monoFindings(css, 'composed-export', { exportBytes: 'preview' }), /^the export is not the source: 4 different/);
}

// ---------------------------------------------------------------- run
const CASES = { layers, edges, mono };
console.log(`Chromium ${browser.version()}, device scale 1, apca.ui ${UI}`);
for (const name of only ? [only] : NAMES) {
  console.log(`\n${name}`);
  try { await CASES[name](); } catch (e) { line(false, `${name}: ${e.message}`); }
}
await browser.close();
await firefox?.close();
console.log(`\ncheck-paint ${failures ? `FAILED (${failures})` : 'passed'}; crops${!only || only === 'layers' ? ' and pairs.json' : ''} in ${OUT}`);
process.exit(failures ? 1 : 0);
