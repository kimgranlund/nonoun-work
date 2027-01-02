#!/usr/bin/env node
import './node-version.mjs';
// Checks `derive.mjs --emit css` in headless Chrome: each emitted custom property, read at every whole n from the
// preset's unit.nMin to 24 under standard, ladder, affine, affine-square-dense and affine-editorial, and affine's content and brand space tiers (--space, n
// the tier's own font size), equals derive() px there within 0.01px.
//   node scripts/check-emit-browser.mjs   one line per preset, a FAIL line per property off derive(); exits 1 on any,
//                                          and 0 with "skip: no chrome" when no Chrome is found, so CI without Chrome stays green
//                                          (GEOMETRY_CHROME=<binary> picks one; GEOMETRY_CHROME=none forces the skip)
// Chrome is found as ui-showcase-bento/scripts/check-fixtures.mjs finds it ($GEOMETRY_CHROME, /Applications, then
// Playwright's cache), with no Playwright import. Each property is resolved through a registered <length> (--probe:
// var(--x) on an element with font-size n), so the browser computes every calc(), round(), mod(), max(), min() and
// clamp(); a declaration Chrome cannot parse reads as the probe's initial value and fails.
import { readFileSync, existsSync, mkdtempSync, readdirSync, writeFileSync, rmSync, realpathSync } from 'node:fs'
import { execFileSync, spawnSync } from 'node:child_process'
import { tmpdir, homedir } from 'node:os'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { PRESETS, derive, emit, applySpace } from './derive.mjs'

const TOL = 0.01, SENTINEL = -12345
const here = dirname(fileURLToPath(import.meta.url))

export function findChrome() {
  if (process.env.GEOMETRY_CHROME === 'none') return null
  const fixed = [process.env.GEOMETRY_CHROME,
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser']
  for (const p of fixed) if (p && existsSync(p)) return p
  for (const cache of [process.env.PLAYWRIGHT_BROWSERS_PATH, join(homedir(), 'Library/Caches/ms-playwright'), join(homedir(), '.cache/ms-playwright')]) {
    if (!cache) continue
    if (!existsSync(cache)) continue
    for (const d of readdirSync(cache).filter((d) => d.startsWith('chromium_headless_shell-')).sort().reverse())
      for (const sub of readdirSync(join(cache, d))) {
        const p = join(cache, d, sub, 'chrome-headless-shell')
        if (existsSync(p)) return p
      }
  }
  return null
}

// Chrome's sandbox cannot start as root or on a hosted CI runner, so there --no-sandbox and a disk-backed /dev/shm are
// added, as ui-showcase-bento/scripts/check-fixtures.mjs does; the page is a local file this script just wrote.
export function chromeFlags() {
  const ci = !!process.env.CI || process.getuid?.() === 0
  return ci ? ['--no-sandbox', '--disable-dev-shm-usage'] : []
}

/** The declarations `derive.mjs --emit css --preset <name>` prints: [[--name, value]]. */
export function emitted(name, space) {
  const out = execFileSync(process.execPath, [join(here, 'derive.mjs'), '--emit', 'css', '--preset', name, ...(space ? ['--space', space] : [])], { encoding: 'utf8' })
  return [...out.matchAll(/^\s+(--[\w-]+): (.+?); \/\*/gm)].map((m) => [m[1], m[2]])
}

/** One page: per preset and n, an element with font-size n that resolves each property through --probe. */
function page(sets) {
  const style = sets.map((s) => s.css ?? `.${s.key} {\n${s.decls.map(([k, v]) => `  ${k}: ${v};`).join('\n')}\n}`).join('\n')
  const data = sets.map((s) => ({ key: s.key, ns: s.ns, names: s.decls.map(([k]) => k) }))
  return `<!doctype html><html><meta charset="utf-8"><style>
@property --probe { syntax: "<length>"; inherits: false; initial-value: ${SENTINEL}px; }
${style}
</style><body><div id="host"></div><script>
const data = ${JSON.stringify(data)}, out = {}, host = document.getElementById('host')
for (const s of data) {
  out[s.key] = {}
  for (const n of s.ns) {
    const scope = document.createElement('div'); scope.className = s.key; scope.style.fontSize = n + 'px'
    const probe = document.createElement('div'); scope.append(probe); host.append(scope)
    const row = out[s.key][n] = {}
    probe.style.fontSize = s.key.startsWith('linked-') ? '9px' : 'inherit'
    for (const name of s.names) { probe.style.setProperty('--probe', 'var(' + name + ')'); row[name] = parseFloat(getComputedStyle(probe).getPropertyValue('--probe')) }
    scope.remove()
  }
}
const pre = document.createElement('pre'); pre.id = 'emit-result'; pre.textContent = JSON.stringify(out); document.body.append(pre)
</script></body></html>`
}

/** Resolves each set in Chrome and returns { key: [fault lines] }; a fault names the property, n, browser and derive() px. */
export function check(chrome, sets) {
  const dir = mkdtempSync(join(tmpdir(), 'geometry-emit-')), file = join(dir, 'emit.html')
  try {
    writeFileSync(file, page(sets))
    // Chrome can exit non-zero after it has printed the page (a teardown crash), so the verdict is the result element.
    const r = spawnSync(chrome, [...chromeFlags(), '--headless=new', '--disable-gpu', '--dump-dom', '--virtual-time-budget=5000', 'file://' + file],
      { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 120000, maxBuffer: 64 << 20 })
    const m = (r.stdout ?? '').match(/<pre id="emit-result">([\s\S]*?)<\/pre>/)
    if (!m) throw new Error(`no result in the page (chrome exit ${r.status}${r.error ? `, ${r.error.message}` : ''}): ${(r.stderr ?? '').trim().split('\n').slice(-3).join(' | ')}`)
    const got = JSON.parse(m[1].replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&'))
    const faults = {}
    for (const s of sets) {
      const ids = new Map(emit(s.options ?? { preset: s.preset }).map((e) => [e.name, e.alias ?? e.id]))
      faults[s.key] = []
      for (const n of s.ns) {
        const px = s.expected ? new Map(Object.entries(s.expected).map(([k, v]) => ['linked.' + k, v])) : new Map(derive({ preset: s.preset, n }).map((r) => [r.id, r.px]))
        for (const [name, value] of s.decls) {
          const id = ids.get(name), want = px.get(id), v = got[s.key][n][name]
          if (want === undefined) { faults[s.key].push(`${name} at n ${n}: no derive() row`); continue }
          if (!(Math.abs(v - want) <= TOL)) faults[s.key].push(`${name} at n ${n}: browser ${v === SENTINEL ? 'cannot parse it' : `${v}px`}, derive() ${want}px (${value})`)
        }
      }
    }
    return faults
  } finally { rmSync(dir, { recursive: true, force: true }) }
}

/** A name is a preset, or preset-tier for one of its space tiers: that tier's lines, read at n as its own font size. */
export const sets = (names = ['standard', 'ladder', 'affine', 'affine-content', 'affine-brand', 'affine-square-dense', 'affine-editorial']) => names.map((key) => {
  const cut = key.lastIndexOf('-'), [name, space] = key in PRESETS ? [key] : [key.slice(0, cut), key.slice(cut + 1)], preset = space ? applySpace(PRESETS[name], space) : PRESETS[name], ns = []
  for (let n = preset.unit.nMin; n <= 24; n++) ns.push(n)
  return { key, preset, ns, decls: emitted(name, space) }
})

// Real scoped CLI output. A differently sized descendant must still read the local body size.
export function linkedSets() {
  const { cases } = JSON.parse(readFileSync(join(here, '../references/linked-spacing-cases.json'), 'utf8'))
  return cases.map(({ id, inputs, expectedPx }) => {
    const key = 'linked-' + id, options = { profile: 'linked', linked: inputs, scope: 'F' }
    const css = execFileSync(process.execPath, [join(here, 'derive.mjs'), '--preset', 'linked', '--linked', JSON.stringify(inputs),
      '--emit', 'css', '--scope', 'F', '--scope-selector', '.' + key], { encoding: 'utf8' })
    return { key, options, css, ns: [inputs.bodyPx], expected: expectedPx, decls: emit(options).map((r) => [r.name, r.css]) }
  })
}

const isMain = () => { try { return realpathSync(process.argv[1]) === fileURLToPath(import.meta.url) } catch { return false } }
if (isMain()) {
  const chrome = findChrome()
  if (!chrome) { console.log('skip: no chrome (set GEOMETRY_CHROME to a Chrome or Chromium binary)'); process.exit(0) }
  const S = [...sets(), ...linkedSets()], faults = check(chrome, S)
  let bad = 0
  for (const s of S) {
    const f = faults[s.key]; bad += f.length
    console.log(`${f.length ? 'FAIL' : 'ok  '} ${s.key}: ${s.decls.length} properties at n ${s.ns[0]} to ${s.ns.at(-1)}${f.length ? `, ${f.length} off derive() by more than ${TOL}px` : `, each within ${TOL}px of derive()`}`)
    for (const line of f.slice(0, 20)) console.log(`FAIL   ${line}`)
    if (f.length > 20) console.log(`FAIL   and ${f.length - 20} more`)
  }
  process.exit(bad ? 1 : 0)
}
