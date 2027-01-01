#!/usr/bin/env node
import './node-version.mjs';
// Writes references/affine-kit.json: the length of every geometry token of a published @affine-ui/tokens, resolved in
// headless Chrome at each whole base text size from 10 to 22px in the kit's three space tiers. scripts/kit-parity.test.mjs
// holds the affine preset to it without a browser or the network.
//   npm pack @affine-ui/tokens@<version> --ignore-scripts   (in a scratch folder; then tar xzf the .tgz there)
//   node scripts/kit-fixture.mjs <scratch>/package           writes the fixture from that package's geometry.css
//   node scripts/kit-fixture.mjs <scratch>/package --check   exits 1 when the committed fixture differs from the package
//   node scripts/kit-fixture.mjs <scratch>/package --theme square-dense [--check]   the same under one of the package's
//                                            themes (themes/<id>.css on the root), into references/affine-kit.<id>.json
// The package is read as data: its scripts never run. Chrome is found as check-emit-browser.mjs finds it
// (GEOMETRY_CHROME=<binary> picks one); with none it prints "skip: no chrome" and exits 0.
// Each token is resolved through a registered <length> (--probe: var(--x)), so the browser computes every calc(),
// max() and clamp() at full precision; a token that is not a length (a factor, a keyword) reads as the probe's initial
// value and is left out. A tier scope is the kit's own: `.scope` for product, `ui-tier[tier]` for content and brand,
// inside a block whose font size is the base, so the tier adds its own text step as a page would.
import { readFileSync, writeFileSync, mkdtempSync, rmSync, existsSync, realpathSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { tmpdir } from 'node:os'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { findChrome, chromeFlags } from './check-emit-browser.mjs'

const here = dirname(fileURLToPath(import.meta.url))
export const FIXTURE = join(here, '..', 'references', 'affine-kit.json')
/** The fixture file for a theme of the package, or the base fixture. */
export const fixtureFile = (theme) => (theme ? join(here, '..', 'references', `affine-kit.${theme}.json`) : FIXTURE)
export const BASES = Array.from({ length: 13 }, (_, i) => 10 + i)
export const TIERS = ['product', 'content', 'brand']
const SENTINEL = -12345

/** The page that resolves every custom property `css` declares, per tier and base. */
function page(css, names, theme) {
  return `<!doctype html><html${theme ? ` data-affine-theme="${theme}"` : ''}><meta charset="utf-8"><style>
${css}
@property --probe { syntax: "<length>"; inherits: false; initial-value: ${SENTINEL}px; }
</style><body><div id="host"></div><script>
const names = ${JSON.stringify(names)}, bases = ${JSON.stringify(BASES)}, tiers = ${JSON.stringify(TIERS)}, out = {}, host = document.getElementById('host')
for (const tier of tiers) for (const base of bases) {
  const outer = document.createElement('div'); outer.style.fontSize = base + 'px'
  const scope = document.createElement(tier === 'product' ? 'div' : 'ui-tier')
  if (tier === 'product') scope.className = 'scope'; else scope.setAttribute('tier', tier)
  const probe = document.createElement('div'); scope.append(probe); outer.append(scope); host.append(outer)
  const key = tier + ':' + base, row = out[key] = { F: parseFloat(getComputedStyle(scope).fontSize) }
  for (const name of names) { probe.style.setProperty('--probe', 'var(' + name + ')'); const v = parseFloat(getComputedStyle(probe).getPropertyValue('--probe')); if (v !== ${SENTINEL}) row[name] = v }
  outer.remove()
}
const pre = document.createElement('pre'); pre.id = 'kit-result'; pre.textContent = JSON.stringify(out); document.body.append(pre)
</script></body></html>`
}

/** The fixture for the package folder `pkg`: { package, version, sha256, bases, tiers, tokens: { name: { tier: [px per base] } }, F }. */
export function resolve(chrome, pkg, theme) {
  const meta = JSON.parse(readFileSync(join(pkg, 'package.json'), 'utf8'))
  if (meta.name !== '@affine-ui/tokens') throw new Error(`${pkg} holds ${meta.name}, not @affine-ui/tokens`)
  if (theme !== undefined && !/^[a-z][a-z0-9-]*$/.test(theme)) throw new Error(`--theme is a theme id such as square-dense, not ${theme}`)
  const base = readFileSync(join(pkg, 'geometry.css'), 'utf8'), themeCss = theme ? readFileSync(join(pkg, 'themes', `${theme}.css`), 'utf8') : ''
  const css = base + themeCss
  const names = [...new Set([...css.matchAll(/(--[a-z][a-z0-9-]*)\s*:/g)].map((m) => m[1]))].filter((n) => n !== '--probe')
  const dir = mkdtempSync(join(tmpdir(), 'geometry-kit-')), file = join(dir, 'kit.html')
  try {
    writeFileSync(file, page(css, names, theme))
    const r = spawnSync(chrome, [...chromeFlags(), '--headless=new', '--disable-gpu', '--dump-dom', '--virtual-time-budget=5000', 'file://' + file],
      { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 120000, maxBuffer: 64 << 20 })
    const m = (r.stdout ?? '').match(/<pre id="kit-result">([\s\S]*?)<\/pre>/)
    if (!m) throw new Error(`no result in the page (chrome exit ${r.status}): ${(r.stderr ?? '').trim().split('\n').slice(-3).join(' | ')}`)
    const got = JSON.parse(m[1].replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&'))
    const clean = (x) => Math.round(x * 1e6) / 1e6
    const lengths = names.filter((n) => TIERS.every((t) => BASES.every((b) => typeof got[`${t}:${b}`][n] === 'number')))
    const tokens = Object.fromEntries(lengths.sort().map((n) => [n, Object.fromEntries(TIERS.map((t) => [t, BASES.map((b) => clean(got[`${t}:${b}`][n]))]))]))
    const F = Object.fromEntries(TIERS.map((t) => [t, BASES.map((b) => got[`${t}:${b}`].F)]))
    return { package: meta.name, version: meta.version, file: theme ? `geometry.css + themes/${theme}.css` : 'geometry.css', ...(theme ? { theme } : {}), sha256: createHash('sha256').update(css).digest('hex'), bases: BASES, tiers: TIERS, F, tokens }
  } finally { rmSync(dir, { recursive: true, force: true }) }
}

const isMain = () => { try { return realpathSync(process.argv[1]) === fileURLToPath(import.meta.url) } catch { return false } }
// Separate, explicit opt-in. This mode executes the supplied kit modules in a browser.
if (isMain() && process.argv[2] === '--linked') {
  const { run } = await import('./linked-kit-parity.mjs')
  await run(process.argv.slice(3))
} else if (isMain()) {
  const argv = process.argv.slice(2), pkg = argv[0], flag = argv.includes('--check') ? '--check' : undefined
  const theme = argv.includes('--theme') ? argv[argv.indexOf('--theme') + 1] : undefined, FILE = fixtureFile(theme)
  if (!pkg || !existsSync(join(pkg, 'geometry.css'))) { console.error('usage: node scripts/kit-fixture.mjs <unpacked @affine-ui/tokens folder> [--check]'); process.exit(2) }
  const chrome = findChrome()
  if (!chrome) { console.log('skip: no chrome (set GEOMETRY_CHROME to a Chrome or Chromium binary)'); process.exit(0) }
  const text = JSON.stringify(resolve(chrome, pkg, theme), null, 1) + '\n'
  if (flag === '--check') {
    const same = existsSync(FILE) && readFileSync(FILE, 'utf8') === text
    console.log(same ? 'kit fixture: in step with the package' : 'kit fixture: differs from the package; run without --check to rewrite it')
    process.exit(same ? 0 : 1)
  }
  writeFileSync(FILE, text)
  console.log(`kit fixture: ${Object.keys(JSON.parse(text).tokens).length} tokens at ${BASES[0]} to ${BASES.at(-1)}px in ${TIERS.length} tiers -> references/${FILE.split('/').at(-1)}`)
}
