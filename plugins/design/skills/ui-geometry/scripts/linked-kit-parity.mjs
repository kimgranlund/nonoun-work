import './node-version.mjs'
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync, existsSync, realpathSync } from 'node:fs'
import { createRequire } from 'node:module'
import { resolve, join, sep } from 'node:path'
import { parseArgs } from 'node:util'
import { LINKED } from './kit-map.mjs'
import { linkedGeometry } from './derive.mjs'

const digest = data => createHash('sha256').update(data).digest('hex')
const { cases } = JSON.parse(readFileSync(new URL('../references/linked-spacing-cases.json', import.meta.url)))
export const samples = cases.map(c => ({ ...c, tier: 'product' }))
for (const [tier, step] of [['content', 2], ['brand', 4]]) {
  for (const bodyPx of [14, 16, 18]) {
    const inputs = { ...cases[0].inputs, bodyPx }
    samples.push({ id: tier + '-' + bodyPx, inputs, tier, expectedPx: linkedGeometry({ ...inputs, bodyPx: bodyPx + step }) })
  }
}

const boxes = {
  buttonHeight: 'controlHeight', buttonStart: 'iconEnd', buttonGap: 'partGap', buttonEnd: 'textEnd',
  fieldHeight: 'controlHeight', fieldStart: 'iconEnd', fieldGap: 'partGap', fieldEnd: 'textEnd'
}
export function compare(rows, exceptions = {}) {
  const result = { missing: [], known: [], fixed: [], unexpected: [] }
  for (const { id, expectedPx } of samples) {
    const row = rows[id]
    for (const name of [...Object.keys(expectedPx), ...Object.keys(boxes)]) {
      const key = id + '.' + name, want = expectedPx[boxes[name] ?? name], got = row?.[name]
      if (!Number.isFinite(got)) result.missing.push(key)
      else if (Math.abs(got - want) > 0.02) {
        const reason = exceptions[key]
        result[reason ? 'known' : 'unexpected'].push({ key, want, got, reason })
      } else if (exceptions[key]) result.fixed.push(key)
    }
  }
  return result
}

// Resolve calc() on the scope itself. A sentinel distinguishes missing or invalid lengths from zero.
function measure({ samples, map, kit, linked }) {
  const affine = kit === 'affine'
  const rows = {}
  for (const { inputs: x, id, tier } of samples) {
    document.documentElement.style.fontSize = x.bodyPx + 'px'
    const host = document.createElement('div')
    host.style.fontSize = x.bodyPx + 'px'
    const scope = document.createElement(affine && tier !== 'product' ? 'ui-tier' : 'section')
    scope.className = tier === 'product' ? 'scope' : 'tier-' + tier
    scope.setAttribute('tier', tier)
    if (linked) {
      if (!affine) document.documentElement.style.setProperty('--fluid', '0')
      scope.setAttribute(affine ? 'data-profile' : 'data-spacing', 'linked')
      scope.style.cssText = '--control-height-steps:' + x.heightSteps + ';--layout-factor:' + x.layoutFactor +
        ';--control-part-gap-units:' + x.partGapUnits + ';--control-thirds:' + Number(x.textPadding === 'thirds') +
        ';--control-radius-units:' + ({ linked: 1.5, square: 0, pill: 4 })[x.corner] +
        ';' + (affine ? '--control-border:' : '--border-width:') + x.borderPx + 'px'
    }
    const glyph = '<svg width="1.25em" height="1.25em" viewBox="0 0 20 20" aria-hidden="true"><path d="M3 10h14M10 3v14" stroke="currentColor"/></svg>'
    const icon = affine ? '<ui-icon>' + glyph + '</ui-icon>' : glyph
    scope.innerHTML = affine
      ? '<ui-button>' + icon + '<span>Add</span></ui-button><ui-input aria-label="Item">' + icon + '<span data-part="text"></span></ui-input>'
      : '<button>' + icon + '<span>Add</span></button><div class="field">' + icon + '<input class="grow min-w-0 h-full p-0 border-0 bg-transparent fg-neutral-12" aria-label="Item"></div>'
    host.append(scope)
    document.body.replaceChildren(host)
    const row = rows[id] = {}
    if (linked) {
      const style = getComputedStyle(scope)
      for (const [role, token] of Object.entries(map)) {
        const multiplier = !affine && ['labelLine', 'bodyLine'].includes(role)
        scope.style.setProperty('--probe', 'calc(var(--' + token + ')' + (multiplier ? ' * 1em' : '') + ')')
        const value = parseFloat(style.getPropertyValue('--probe'))
        if (value !== -12345) row[role] = value
      }
    }
    const rect = el => el.getBoundingClientRect()
    for (const [type, el] of [['button', scope.firstElementChild], ['field', scope.lastElementChild]]) {
      const style = getComputedStyle(el), outer = rect(el), a = rect(el.querySelector('svg')), b = rect(el.children[1])
      row[type + 'Height'] = outer.height
      row[type + 'Start'] = a.left - outer.left - parseFloat(style.borderLeftWidth)
      row[type + 'Gap'] = b.left - a.right
      row[type + 'End'] = outer.right - b.right - parseFloat(style.borderRightWidth)
      if (!linked && type === 'button') {
        row.labelPx = parseFloat(style.fontSize)
        row.iconBox = a.width
        row.border = parseFloat(style.borderLeftWidth)
        row.radius = parseFloat(style.borderTopLeftRadius)
      }
    }
  }
  return rows
}

async function capture(browser, kit, folder, linked) {
  const affine = kit === 'affine', assets = new Map()
  const asset = path => {
    const file = realpathSync(join(folder, path))
    if (!file.startsWith(realpathSync(folder) + sep)) throw Error('Asset outside package ' + path)
    const bytes = readFileSync(file)
    assets.set(path, digest(bytes))
    return bytes
  }
  const page = await browser.newPage()
  try {
    await page.route('**/*', route => {
      const { origin, pathname } = new URL(route.request().url())
      if (origin === 'https://kit.test' && pathname === '/') return route.fulfill({ contentType: 'text/html', body: '<!doctype html><body></body>' })
      if (affine && origin === 'https://kit.test' && /^\/kit\/[\w./-]+\.js$/.test(pathname)) {
        return route.fulfill({ contentType: 'text/javascript', body: asset(pathname.slice(1)) })
      }
      return route.abort()
    })
    await page.goto('https://kit.test/')
    const parts = ['text-field', 'button', 'input', 'icon']
    const styles = affine ? ['tokens/all.css', ...parts.map(p => 'kit/components/' + p + '/' + p + '.css')] : ['dist/nowind.all.min.css']
    for (const path of styles) await page.addStyleTag({ content: asset(path).toString() })
    await page.addStyleTag({ content: '@property --probe { syntax: "<length>"; inherits: false; initial-value: -12345px; }' })
    if (affine) await page.evaluate(async () => {
      for (const part of ['input', 'button', 'icon']) await import('/kit/components/' + part + '/' + part + '.define.js')
    })
    const rows = await page.evaluate(measure, { samples: linked ? samples : samples.filter(s => s.id === 'standard-14' || s.id === 'standard'), map: LINKED[kit], kit, linked })
    const packages = (affine ? ['kit/', 'tokens/'] : ['']).map(prefix => {
      const { name, version } = JSON.parse(asset(prefix + 'package.json'))
      const files = [...assets].filter(([p]) => p.startsWith(prefix)).sort()
      return { name, version, source: linked ? 'local candidate build' : 'npm ' + name + '@' + version, sha256: digest(JSON.stringify(files)) }
    })
    return { packages, rows, ...(linked ? { comparison: compare(rows) } : {}) }
  } finally { await page.close() }
}

export async function run(args) {
  const { values: v } = parseArgs({ args, options: {
    ...Object.fromEntries(['affine', 'nowind', 'playwright', 'engine', 'write', 'affine-commit', 'nowind-commit'].map(name => [name, { type: 'string' }])),
    released: { type: 'boolean' }
  } })
  const engine = v.engine || 'chromium'
  if (!v.affine || !v.nowind || !['chromium', 'firefox', 'webkit'].includes(engine)) throw Error('Expected --affine <packages> --nowind <core> [--engine chromium|firefox|webkit]')
  for (const flag of ['affine-commit', 'nowind-commit']) {
    if (v[flag] !== undefined && (v.released || !/^[0-9a-f]{40}$/.test(v[flag]))) {
      throw Error(`--${flag} requires a full commit ID for a local candidate build`)
    }
  }
  const require = createRequire(resolve(v.playwright || '.', 'package.json'))
  const skip = () => { console.log('SKIPPED browser coverage for ' + engine); process.exitCode = 3 }
  let driver
  try { driver = require('playwright')[engine] } catch (e) { if (e.code === 'MODULE_NOT_FOUND') return skip(); throw e }
  if (!existsSync(driver.executablePath())) return skip()
  const browser = await driver.launch()
  try {
    const report = { engine, version: browser.version() }
    for (const kit of ['affine', 'nowind']) {
      const data = report[kit] = await capture(browser, kit, v[kit], !v.released)
      const commit = v[kit + '-commit']
      if (commit) for (const pkg of data.packages) pkg.sourceCommit = commit
      const c = data.comparison
      console.log(kit, data.packages.map(p => p.name + '@' + p.version), Object.keys(data.rows).length, 'cases', c ?? 'published defaults')
      if (c && (c.missing.length || c.fixed.length || c.unexpected.length)) process.exitCode = 1
    }
    if (v.write) writeFileSync(v.write, JSON.stringify(report, null, 2) + '\n')
  } finally { await browser.close() }
}
