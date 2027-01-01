#!/usr/bin/env node
import './node-version.mjs';
// Runs the in-page checker (check.js) on fixture pages in headless Chromium: a passing sheet and its broken copies (CASES),
// a one-button tile restyled per case (TILE_CASES), and one specimen's slot changed per case (SLOT_CASES).
// Each broken case must fail on its own error; the passing sheet must pass with every axis combination checked.
//   node scripts/check-fixtures.mjs        prints one line per case and exits 1 on a wrong verdict, 0 with "skipped" when no Chromium is found
// Chromium: $BENTO_CHROME, else Google Chrome, Chrome Canary or Chromium in /Applications, else Playwright's cache.
import { existsSync, mkdtempSync, mkdirSync, writeFileSync, readdirSync, readFileSync, realpathSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { tmpdir, homedir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { merge, pack } from './lib.mjs'
import { render } from './scaffold.mjs'

export function findChrome() {
  const fixed = [process.env.BENTO_CHROME,
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser']
  for (const p of fixed) if (p && existsSync(p)) return p
  for (const cache of [join(homedir(), 'Library/Caches/ms-playwright'), join(homedir(), '.cache/ms-playwright')]) {
    if (!existsSync(cache)) continue
    for (const d of readdirSync(cache).filter((d) => d.startsWith('chromium_headless_shell-')).sort().reverse())
      for (const sub of readdirSync(join(cache, d))) {
        const p = join(cache, d, sub, 'chrome-headless-shell')
        if (existsSync(p)) return p
      }
  }
  return null
}

// A small sheet: two groups, three specimens and 40 axis combinations (more than the old default cap of 24).
const SPEC = {
  id: 'fixture', owns: ['lengths'], title: 'Fixture', canvas: { width: 640, height: 420 },
  chrome: { margin: 16, gutter: 12, pad: 16, radius: 12, texture: 'grid' },
  groups: [
    { id: 'g1', label: 'One', specimens: [{ id: 'a', label: 'A' }, { id: 'b', label: 'B' }] },
    { id: 'g2', label: 'Two', specimens: [{ id: 'c', label: 'C' }] },
  ],
  axes: [
    { name: 'material', attr: 'data-material', values: ['x', 'y', 'z', 'u', 'v'], captions: { y: 'Y caption', z: 'Z caption' } },   // x has none: the bar must not change height
    { name: 'k', attr: 'data-k', values: ['p', 'q'] },
  ],
}
const STYLE = '.box { display: inline-block; width: 80px; height: 32px; background: #ccc }\n'
const PART = (id) => `<span class="box" data-part="${id}">${id}</span>`

export const CASES = [
  { name: 'pass', expect: null },
  { name: 'scaled', expect: /^scaled: a /, style: '[data-specimen="a"] .box { transform: scale(.5) }' },
  { name: 'overflow', expect: /^overflow: g1 needs \d+px more width/, fragments: { a: '<span class="box" data-part="a" style="width: 2000px">a</span>' } },
  { name: 'padding', expect: /^clipped: g2 › c leaves the tile's content box/, style: '[data-group="g2"] { position: relative }',
    fragments: { c: PART('c') + '<span data-part="c-pad" style="position: absolute; right: 4px; bottom: 4px; width: 8px; height: 8px; background: #c00"></span>' } },
  { name: 'label', expect: /^label: specimen:b has no \[data-label\] text/, mutate: (h) => h.replace('data-label>B</figcaption>', 'data-label></figcaption>') },
  { name: 'moves', expect: /^invariance: \d+ boxes differ/, style: ':root[data-material="y"] [data-part="a"] { width: 90px }' },
]

// ---- one page, many cases: each case starts from a fresh copy of the canvas in light mode, changes it, and is checked as draft and final ----
// want(r) returns null when the verdict is right, else what is wrong. r: { draft, final, keys, mode, box }, box being [width, height] of the button.
const has = (xs, re) => xs.some((x) => re.test(x))
const lists = (r) => `draft ${JSON.stringify([...r.draft.errors, ...r.draft.warnings])}, final ${JSON.stringify(r.final.errors)}`

// The single tile of #408 and #409: one 120 × 32 button, light and dark.
const tileSpec = (invariant) => ({ canvas: { width: 400, height: 160 }, groups: [{ id: 'g', specimens: [{ id: 'a' }] }],
  axes: [{ name: 'mode', attr: 'data-mode', values: ['light', 'dark'], invariant }] })
const TILE = (marker) => `<div data-group="g"><div data-label>Controls</div><div data-specimen="a"><div data-label>Button</div><div data-slot><button ${marker}>Copy</button></div></div></div>`
const PART_A = 'part:a/front'
const scaledBy = (re) => (r) => !has(r.final.errors, re) ? `expected ${re}, got ${lists(r)}` : r.mode !== 'light' ? `the mode was left at ${r.mode}` : null
const tilePasses = (r) => !r.final.ok ? lists(r) : r.mode !== 'light' ? `the mode was left at ${r.mode}`
  : r.box.join() !== '120,32' ? `the button measures ${r.box.join(' × ')}` : r.keys.filter((k) => k.startsWith(PART_A)).length !== 1 ? `keys ${r.keys}` : null
const faceMoves = (r) => r.keys.join() !== `group:g,specimen:a,${PART_A}` ? `keys ${r.keys}`
  : !has(r.final.errors, /^invariance: .*part:a\/front/) ? `expected an invariance error naming ${PART_A}, got ${lists(r)}` : null
const DARK_MOVE = '[data-mode=dark] button { position: relative; left: 8px }'
export const TILE_CASES = [
  { name: 'unscaled', want: tilePasses },
  { name: 'scaleY', css: 'button { transform: scaleY(.5) }', want: scaledBy(/^scaled: a is drawn at 1× across and 0\.5× down/) },
  { name: 'scaleX', css: 'button { transform: scaleX(.5) }', want: scaledBy(/^scaled: a is drawn at 0\.5× across and 1× down/) },
  { name: 'scale: 1 .5', css: 'button { scale: 1 .5 }', want: scaledBy(/^scaled: a is drawn at 1× across and 0\.5× down/) },
  { name: 'scale: .5 1', css: 'button { scale: .5 1 }', want: scaledBy(/^scaled: a is drawn at 0\.5× across and 1× down/) },
  { name: 'transform behind scale: 1', css: 'button { scale: 1; transform: scaleY(.5) }', want: scaledBy(/^scaled: a /) },
  { name: '3D transform', css: 'button { transform: rotateY(10deg) scaleY(.5) }', want: scaledBy(/^scaled: a /) },
  { name: 'zoom', css: 'button { zoom: .5 }', want: scaledBy(/^scaled: a is drawn at 0\.5×;/) },
  { name: 'dark-only transform', invariant: false, css: '[data-mode=dark] button { transform: scale(.5) }', want: scaledBy(/^scaled \[mode=dark\]: a /) },
  { name: 'dark-only scale: 1 .5', invariant: false, css: '[data-mode=dark] button { scale: 1 .5 }', want: scaledBy(/^scaled \[mode=dark\]: a /) },
  { name: 'rotation', css: 'button { transform: rotate(8deg) }', want: (r) => has(r.final.errors, /^(scaled|invariance)/) ? lists(r) : null },
  { name: 'data-part moves', css: DARK_MOVE, want: faceMoves },
  { name: 'data-face moves', marker: 'data-face="front"', css: DARK_MOVE, want: faceMoves },
  { name: 'both markers move', marker: 'data-part="front" data-face="front"', css: DARK_MOVE, want: faceMoves },
  { name: 'static face', marker: 'data-face="front"', want: tilePasses },
  { name: 'face colour only', marker: 'data-face="front"', css: '[data-mode=dark] button { background: #234; color: #fff }', want: tilePasses },
]

// The slot of specimen a on the clean sheet. js runs in the page with (sp, slot), a's specimen and its slot.
const unfilled = (re) => (r) => !has(r.draft.warnings, re) || has(r.draft.errors, /^slot:/) ? `expected a draft warning ${re}, got ${lists(r)}`
  : r.final.ok || !has(r.final.errors, re) ? `expected a final error ${re}, got ${lists(r)}` : null
const filled = (r) => !r.final.ok || has(r.draft.warnings, /^slot:/) ? lists(r) : null
const EMPTY = /^slot: a is unfilled/
const NESTED = '<div data-specimen="n"><div data-label>N</div><div data-slot><span class="box">n</span></div></div>'
export const SLOT_CASES = [
  { name: 'slot missing', js: 'slot.remove()', want: unfilled(/^slot: a has no \[data-slot\]/) },
  { name: 'slot doubled', js: 'slot.after(slot.cloneNode(true))', want: unfilled(/^slot: a has 2 \[data-slot\]/) },
  { name: 'slot of whitespace', js: 'slot.innerHTML = " \\n&nbsp; "', want: unfilled(EMPTY) },
  { name: 'slot of a comment', js: 'slot.innerHTML = "<!-- absent -->"', want: unfilled(EMPTY) },
  { name: 'slot of bare markup', js: 'slot.innerHTML = "<style>.x{}</style><div><span></span></div><svg><defs></defs></svg><not-mounted></not-mounted>"', want: unfilled(EMPTY) },
  { name: 'slot hidden', js: 'slot.firstElementChild.style.display = "none"', want: unfilled(EMPTY) },
  { name: 'caption in the slot', js: 'slot.replaceChildren(sp.querySelector("[data-label]"))', want: unfilled(EMPTY) },
  { name: 'slot moved next door', js: 'document.querySelector("[data-specimen=b]").append(slot)',
    want: (r) => unfilled(/^slot: a has no /)(r) ?? unfilled(/^slot: b has 2 /)(r) },
  { name: 'nested in the slot', js: `slot.innerHTML = '${NESTED}'`, want: (r) => unfilled(EMPTY)(r) ?? (has(r.final.errors, /^slot: n /) ? lists(r) : null) },
  { name: 'nested without a slot', js: `slot.outerHTML = '${NESTED}'`, want: unfilled(/^slot: a has no /) },
  { name: 'text only', js: 'slot.textContent = "Aa"', want: filled },
  { name: 'SVG only', js: 'slot.innerHTML = "<svg width=24 height=24><path d=\'M2 2h20v20z\'/></svg>"', want: filled },
  { name: 'painted box only', js: 'slot.innerHTML = "<div style=\'width:40px;height:8px;background:#393\'></div>"', want: filled },
  { name: 'mounted at runtime', js: `if (!customElements.get("x-meter")) customElements.define("x-meter", class extends HTMLElement {
      connectedCallback() { this.attachShadow({ mode: "open" }).innerHTML = "<span>40 %</span>" } }); slot.replaceChildren(document.createElement("x-meter"))`, want: filled },
  { name: "a kit's own data-slot", js: 'slot.innerHTML = "<span data-slot=icon>i</span><span data-slot=label>Save</span>"', want: filled },
  { name: 'explained empty state', js: 'slot.innerHTML = "<p data-empty>Off: set badge to true</p>"', want: filled },
  { name: 'unexplained empty state', js: 'slot.innerHTML = "<p data-empty></p>"',
    want: (r) => r.final.ok || !has(r.draft.errors, /^empty state: a /) || !has(r.final.errors, /^empty state: a /) ? lists(r) : null },
]

const batchScript = (cases) => `<script>document.fonts.ready.then(() => {
  const canvas = document.querySelector('[data-bento]'), clean = canvas.innerHTML, root = document.documentElement
  const style = document.head.appendChild(document.createElement('style'))
  const out = ${JSON.stringify(cases.map(({ css, js, html, spec }) => ({ css, js, html, spec }))).replace(/</g, '\\u003c')}.map((c) => {
    canvas.innerHTML = c.html ?? clean; style.textContent = c.css ?? ''
    const sp = canvas.querySelector('[data-specimen="a"]')
    if (c.js) new Function('sp', 'slot', c.js)(sp, sp.querySelector('[data-slot]'))
    const b = canvas.querySelector('button')?.getBoundingClientRect(), opts = c.spec ? { spec: c.spec } : {}
    return { draft: uiBentoCheck(opts), final: uiBentoCheck({ ...opts, final: true }), keys: uiBentoRects().map(([k]) => k), mode: root.getAttribute('data-mode'), box: b && [b.width, b.height] }
  })
  canvas.innerHTML = clean
  const p = document.createElement('pre'); p.id = 'bento-result'; p.textContent = JSON.stringify(out); document.body.append(p) })</script>`

const RESULT = `<script>document.fonts.ready.then(() => { const r = uiBentoCheck({ final: true }); const p = document.createElement('pre');
p.id = 'bento-result'; p.textContent = JSON.stringify(r); document.body.append(p) })</script>`
const unescape = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, '&')

// One headless Chrome run. The page sets #bento-result once fonts are ready and the check has run, so that marker is
// the ready signal. Under load Chrome can exit non-zero after it printed a complete dump, so the exit status is not
// read: the dump decides. A timeout and an empty dump are the two Chrome-side failures; both are worth one retry.
// Chrome's sandbox cannot start as root or on a hosted CI runner (ubuntu-24.04 restricts unprivileged user namespaces), so
// there --no-sandbox and a disk-backed /dev/shm are added; the page is a local fixture file this script just wrote.
export function chromeFlags() {
  const ci = !!process.env.CI || process.env.BENTO_NO_SANDBOX === '1' || process.getuid?.() === 0
  return ci ? ['--no-sandbox', '--disable-dev-shm-usage'] : []
}

export function chromeDump(chrome, file) {
  const r = spawnSync(chrome, ['--headless=new', ...chromeFlags(), '--disable-gpu', '--dump-dom', '--virtual-time-budget=3000', '--window-size=900,700', 'file://' + file],
    { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], timeout: 60000, maxBuffer: 64 * 1024 * 1024 })
  return { dom: r.stdout ?? '', timedOut: r.error?.code === 'ETIMEDOUT' || r.signal === 'SIGKILL' }
}

// Retry once, and only when Chrome timed out or printed nothing. A dump that holds a verdict, pass or fail, is final
// on the first attempt, so a broken fixture never gets a second chance. The retry is named in the case's line.
export function dumpDom(run) {
  let r = run()
  if (!r.timedOut && r.dom.trim()) return { dom: r.dom, retried: '' }
  const first = r.timedOut ? 'Chrome timed out' : 'Chrome printed an empty dump'
  r = run()
  if (!r.timedOut && r.dom.trim()) return { dom: r.dom, retried: ` (retried once: ${first})` }
  return { dom: null, retried: ` (first: ${first})` }
}

function readResult(chrome, file) {
  const { dom, retried } = dumpDom(() => chromeDump(chrome, file))
  if (dom === null) return { why: 'no dump from Chrome after the one retry' + retried }
  const m = dom.match(/<pre id="bento-result">([\s\S]*?)<\/pre>/)
  return m ? { r: JSON.parse(unescape(m[1])), retried } : { why: 'no result in the page' + retried }
}

// edit(html) changes every rendered page before it loads: bento.test.mjs disables one check with it, to see its cases fail.
export function runFixtures(chrome = findChrome(), { edit = (h) => h } = {}) {
  if (!chrome) return null
  const dir = mkdtempSync(join(tmpdir(), 'bento-fixtures-'))
  const spec = merge([{ ...structuredClone(SPEC), dir }])
  const p = pack(spec)
  const HEAD = '<!doctype html>\n<html lang="en" data-mode="light"><meta charset="utf-8">\n'
  const page = (name, html) => { const file = join(dir, name + '.html'); writeFileSync(file, edit(html)); return readResult(chrome, file) }
  const parts = (name, c = {}) => {
    const sp = join(dir, name); mkdirSync(sp)
    for (const id of ['a', 'b', 'c']) writeFileSync(join(sp, id + '.html'), c.fragments?.[id] ?? PART(id))
    writeFileSync(join(sp, 'style.css'), STYLE + (c.style ?? ''))
    return { specimens: sp, style: join(sp, 'style.css') }
  }
  const sheets = CASES.map((c) => {
    const html = HEAD + render(spec, p, parts(c.name, c)) + RESULT
    const { r, why, retried } = page(c.name, c.mutate ? c.mutate(html) : html)
    if (!r) return { name: c.name, pass: false, why }
    if (!c.expect) {
      const sampled = r.warnings.find((w) => w.startsWith('axes: checked'))
      return { name: c.name, pass: r.ok && !sampled, why: (r.ok ? sampled ?? 'ok, every combination checked' : r.errors[0]) + retried }
    }
    const hit = r.errors.find((e) => c.expect.test(e))
    return { name: c.name, pass: !r.ok && !!hit, why: (hit ?? `expected ${c.expect}, got ${r.errors[0] ?? 'no error'}`) + retried }
  })
  const batch = (name, html, cases) => {
    const { r, why, retried } = page(name, HEAD + html + batchScript(cases))
    return cases.map((c, i) => {
      if (!r) return { name: c.name, pass: false, why }
      const wrong = c.want(r[i])
      return { name: c.name, pass: !wrong, why: (wrong ?? r[i].final.errors[0] ?? 'ok') + retried }
    })
  }
  const checker = readFileSync(fileURLToPath(new URL('./check.js', import.meta.url)), 'utf8')
  const tile = batch('tile', `<style>[data-bento], [data-group] { width: 400px; height: 160px } button { display: block; width: 120px; height: 32px; transform-origin: 0 0 }</style>
<div data-bento></div><script>${checker}</script>`,
    TILE_CASES.map((c) => ({ ...c, html: TILE(c.marker ?? 'data-part="front"'), spec: tileSpec(c.invariant ?? true) })))
  const slots = batch('slots', render(spec, p, parts('slots')), SLOT_CASES)
  return [...sheets, ...tile, ...slots, blankFile()]

  // A fragment file that holds only a comment, through the scaffold's command line: counted as unfilled and reported as one.
  function blankFile() {
    const name = 'blank fragment file', { specimens, style } = parts('blank', { fragments: { a: '<!-- absent -->\n' } })
    const src = join(dir, 'fixture.json'), out = join(dir, 'blank-page.html'); writeFileSync(src, JSON.stringify(SPEC))
    const run = spawnSync(process.execPath, [fileURLToPath(new URL('./scaffold.mjs', import.meta.url)), src, '--specimens', specimens, '--style', style, '--standalone', '--out', out], { encoding: 'utf8' })
    if (run.status !== 0) return { name, pass: false, why: `scaffold exits ${run.status}: ${run.stderr}` }
    const count = run.stdout.match(/\d+ specimens \(\d+ filled\)/)?.[0]
    if (count !== '3 specimens (2 filled)') return { name, pass: false, why: `the scaffold reports ${count}` }
    const { r, why, retried } = page('blank-check', readFileSync(out, 'utf8') + batchScript([{}]))
    if (!r) return { name, pass: false, why }
    const wrong = unfilled(/^placeholder: 1 specimen slots are unfilled \(a\)/)(r[0])
    return { name, pass: !wrong, why: (wrong ?? `${count}; ${r[0].final.errors[0]}`) + retried }
  }
}

const isMain = () => { try { return realpathSync(process.argv[1]) === fileURLToPath(import.meta.url) } catch { return false } }
if (isMain()) {
  const res = runFixtures()
  if (!res) { console.log('skipped: no Chromium found (set BENTO_CHROME)'); process.exit(0) }
  for (const r of res) console.log(`${r.pass ? 'ok  ' : 'FAIL'} ${r.name.padEnd(25)} ${r.why}`)
  const bad = res.filter((r) => !r.pass).length
  console.log(bad ? `${bad} of ${res.length} fixture cases wrong` : `${res.length} of ${res.length} fixture cases right`)
  process.exit(bad ? 1 : 0)
}
