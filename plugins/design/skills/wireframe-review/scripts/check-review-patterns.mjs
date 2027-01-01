#!/usr/bin/env node
import './node-version.mjs';
// Renders the four review-pattern families in headless Chrome (no Playwright): each family's markup is the first
// ```html fence under its "## <family>" heading in references/review-patterns.md, styled by the stylesheets
// references/style/contract.json lists (the foundation, then assets/wireframe.css), in a same-origin iframe 390px
// and 1100px wide. At each width it asserts that nothing overflows the frame and that the family's owned classes
// take effect (comparison columns side by side, then stacked; interval fills placed by their inline percentages;
// allocation parts in grid fields; kbd caps one line and at least square, in a wrapping group).
//   node scripts/check-review-patterns.mjs   one "ok" or "FAIL" line per family and width; exits 1 on any FAIL,
//                                             and 0 with "skip: no chrome" when no Chrome is found
//                                             (GEOMETRY_CHROME=<binary> picks one; GEOMETRY_CHROME=none forces the skip)
//   node scripts/check-review-patterns.mjs <scratch> [chromium,firefox,webkit]
//                                             the same page and asserts through Playwright from a scratch project
//                                             (node_modules/playwright or playwright-core and its browsers), one line
//                                             per engine, family and width; exits 1 on any FAIL, 2 without Playwright
// Chrome is found by findChrome() and run with chromeFlags() (--no-sandbox under CI), both in the generated lib/chrome.mjs.
// The no-argument mode is the one scripts/check-design.sh runs; scripts/check-design-browser.sh runs the Playwright one.
import { readFileSync, writeFileSync, mkdtempSync, rmSync, realpathSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { createRequire } from 'node:module'
import { tmpdir } from 'node:os'
import { join, dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromeFlags, findChrome } from './lib/chrome.mjs'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
export const FAMILIES = ['evidence-comparison', 'interval-timeline', 'allocation', 'kbd']
export const WIDTHS = [390, 1100]

/** { family: markup } from the guide; a family with no heading, no html fence or an empty one maps to ''. */
export function fixtures(guide = readFileSync(join(root, 'references/review-patterns.md'), 'utf8')) {
  const out = {}
  for (const family of FAMILIES) {
    const section = guide.split(/^## /m).find((s) => s.split('\n', 1)[0].trim() === family) ?? ''
    out[family] = (section.match(/^```html\n([\s\S]*?)^```/m)?.[1] ?? '').trim()
  }
  return out
}

function styles() {
  const contract = join(root, 'references/style/contract.json')
  return JSON.parse(readFileSync(contract, 'utf8')).styles.map((f) => readFileSync(resolve(dirname(contract), f), 'utf8')).join('\n')
}

// Runs inside the parent page: one iframe per family and width, then the asserts, then a <pre> with the faults.
function probe() {
  const { css, fixtures, widths } = DATA, out = {}
  const frames = []
  for (const [family, markup] of Object.entries(fixtures)) for (const width of widths) {
    const f = document.createElement('iframe')
    f.style.cssText = `border:0;display:block;inline-size:${width}px;block-size:1200px`
    f.srcdoc = `<!doctype html><html lang="en" data-tier="product" data-scale="md" data-size="md" data-radius="round"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>${css}</style></head><body><main class="reading-flow__root" id="fixture">${markup}</main><div id="probe"></div></body></html>`
    frames.push(new Promise((ok) => f.addEventListener('load', () => ok({ family, width, f }), { once: true })))
    document.body.append(f)
  }
  const near = (a, b, tol = 1) => Math.abs(a - b) <= tol
  Promise.all(frames).then((loaded) => {
    for (const { family, width, f } of loaded) {
      const w = f.contentWindow, d = w.document, fix = d.getElementById('fixture'), faults = []
      const cs = (e) => w.getComputedStyle(e), rect = (e) => e.getBoundingClientRect()
      const px = (expr) => { const p = d.getElementById('probe'); p.style.cssText = `position:absolute;inline-size:${expr}`; return p.getBoundingClientRect().width }
      const color = (expr) => { const p = d.getElementById('probe'); p.style.cssText = `color:${expr}`; return cs(p).color }
      const all = (sel) => [...fix.querySelectorAll(sel)]
      if (w.innerWidth !== width) faults.push(`frame is ${w.innerWidth}px wide, not ${width}px`)
      const icon = px('var(--g-icon)')
      if (!(icon > 0)) faults.push('--g-icon does not resolve: the stylesheets did not load')
      if (!fix.children.length) faults.push('no markup: the guide has no html fence for this family')
      if (d.documentElement.scrollWidth > w.innerWidth + 1) faults.push(`page scrolls sideways: scrollWidth ${d.documentElement.scrollWidth}px in ${w.innerWidth}px`)
      for (const e of fix.querySelectorAll('*')) {
        const r = rect(e)
        if (r.width && (r.left < -1 || r.right > w.innerWidth + 1)) faults.push(`${e.tagName.toLowerCase()}.${e.className || '-'} spans ${Math.round(r.left)} to ${Math.round(r.right)}px, outside 0 to ${w.innerWidth}px`)
      }
      if (family === 'evidence-comparison') {
        const grid = fix.querySelector('.comparison__grid'), cols = grid ? [...grid.children] : []
        if (cols.length < 2) faults.push(`comparison__grid has ${cols.length} records, wants 2`)
        else {
          const [a, b] = cols.map(rect), wide = cs(grid).gridTemplateColumns.split(' ').length
          if (width >= 1100 && !(wide === 2 && near(a.top, b.top) && b.left > a.right)) faults.push(`records not side by side (${wide} tracks)`)
          if (width < 1100 && !(wide === 1 && b.top >= a.bottom && near(a.left, b.left))) faults.push(`records not stacked (${wide} tracks)`)
        }
        for (const badge of all('.comparison__root .badge__root')) if (rect(badge).width >= rect(badge.parentElement).width - 1) faults.push('a badge stretches to its cell; wants fit-content')
      }
      if (family === 'interval-timeline') {
        const opts = all('.interval__option')
        if (!opts.length) faults.push('no interval__option')
        const ink = color('var(--ui-ink)')
        for (const o of opts) {
          const track = o.querySelector('.interval__track'), fill = track?.querySelector('.interval__fill')
          if (!track || !fill) { faults.push(`${o.dataset.intervalId}: no track or fill`); continue }
          if (cs(o).display !== 'grid') faults.push(`${o.dataset.intervalId}: interval__option is ${cs(o).display}, not grid`)
          const t = rect(track), r = rect(fill), start = parseFloat(fill.style.insetInlineStart), size = parseFloat(fill.style.inlineSize)
          if (!(t.height > 0) || !near(t.width, rect(o).width - parseFloat(cs(o).paddingLeft) - parseFloat(cs(o).paddingRight) - parseFloat(cs(o).borderLeftWidth) - parseFloat(cs(o).borderRightWidth))) faults.push(`${o.dataset.intervalId}: track ${Math.round(t.width)}x${Math.round(t.height)}px does not span the option`)
          if (cs(fill).position !== 'absolute' || !near(r.left - t.left, start / 100 * t.width) || !near(r.width, size / 100 * t.width) || !(r.height > 0))
            faults.push(`${o.dataset.intervalId}: fill at ${Math.round(r.left - t.left)}px, ${Math.round(r.width)}x${Math.round(r.height)}px (${cs(fill).position}); wants ${Math.round(start / 100 * t.width)}px, ${Math.round(size / 100 * t.width)}px wide on a ${Math.round(t.width)}px track`)
          if (o.dataset.uncertain === 'true' && cs(fill).borderTopStyle !== 'dashed') faults.push(`${o.dataset.intervalId}: uncertain fill is ${cs(fill).borderTopStyle}, not dashed`)
          if (o.getAttribute('aria-pressed') === 'true' && cs(o).borderTopColor !== ink) faults.push(`${o.dataset.intervalId}: pressed border ${cs(o).borderTopColor}, not --ui-ink ${ink}`)
        }
      }
      if (family === 'allocation') {
        const set = fix.querySelector('fieldset.allocation__root'), fields = all('.allocation__root .field__root')
        if (!set || !set.querySelector(':scope > legend')) faults.push('no fieldset.allocation__root with a legend')
        if (!fields.length) faults.push('no field__root parts')
        for (const field of fields) {
          const input = field.querySelector('input'), label = input && d.querySelector(`label[for="${input.id}"]`)
          if (cs(field).display !== 'grid') faults.push(`field__root is ${cs(field).display}, not grid`)
          if (!input || input.type !== 'number' || input.min !== '0' || input.step !== '1' || !label) faults.push(`part ${input?.id ?? '?'}: wants a labelled input[type=number][min=0][step=1]`)
          else if (!(rect(input).top >= rect(label).bottom - 1)) faults.push(`part ${input.id}: input not below its label`)
        }
        if (!fix.querySelector('.allocation__root [role=status]')?.textContent.trim()) faults.push('no role=status total line')
      }
      if (family === 'kbd') {
        const caps = all('kbd.kbd__root'), groups = all('.kbd-group__root')
        if (!caps.length || !groups.length) faults.push(`${caps.length} kbd__root caps and ${groups.length} kbd-group__root groups; wants both`)
        for (const k of caps) {
          const r = rect(k), s = cs(k)
          // A cap inside kbd-group__root is a flex item, so its inline-flex computes to flex (blockified).
          if (!['inline-flex', 'flex'].includes(s.display) || s.whiteSpace !== 'nowrap' || !s.fontFamily.includes('Plex Mono')) faults.push(`"${k.textContent}": display ${s.display}, white-space ${s.whiteSpace}, font ${s.fontFamily}`)
          if (!near(r.height, icon) || r.width < r.height - 0.5) faults.push(`"${k.textContent}": ${r.width.toFixed(1)}x${r.height.toFixed(1)}px; wants one line ${icon}px high and at least square`)
        }
        for (const g of groups) if (cs(g).display !== 'inline-flex' || cs(g).flexWrap !== 'wrap') faults.push(`kbd-group__root is ${cs(g).display} ${cs(g).flexWrap}, not inline-flex wrap`)
      }
      ;(out[family] ??= {})[width] = faults
    }
    const pre = document.createElement('pre'); pre.id = 'review-result'; pre.textContent = JSON.stringify(out); document.body.append(pre)
  })
}

/** The parent page every mode loads: the data, then probe(), which appends <pre id="review-result">. */
function page(markup, css) {
  const data = JSON.stringify({ css, fixtures: markup, widths: WIDTHS }).replace(/</g, '\\u003c')
  return `<!doctype html><html><meta charset="utf-8"><body><script>const DATA = ${data};(${probe.toString()})()</script></body></html>`
}

/** Renders the fixtures in Chrome and returns { family: { width: [fault lines] } }. */
export function render(chrome, markup = fixtures(), css = styles()) {
  const dir = mkdtempSync(join(tmpdir(), 'review-patterns-')), file = join(dir, 'page.html')
  try {
    writeFileSync(file, page(markup, css))
    let r, m
    for (let attempt = 0; attempt < 2 && !m; attempt++) {
      // A dump that holds a result is final; only a timeout or an empty dump gets the one retry.
      r = spawnSync(chrome, ['--headless=new', ...chromeFlags(), '--disable-gpu', '--dump-dom', '--virtual-time-budget=5000', '--window-size=1400,1000', 'file://' + file],
        { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 120000, maxBuffer: 64 << 20 })
      m = (r.stdout ?? '').match(/<pre id="review-result">([\s\S]*?)<\/pre>/)
    }
    if (!m) throw new Error(`no result in the page (chrome exit ${r.status}${r.error ? `, ${r.error.message}` : ''}): ${(r.stderr ?? '').trim().split('\n').slice(-3).join(' | ')}`)
    return JSON.parse(m[1].replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&'))
  } finally { rmSync(dir, { recursive: true, force: true }) }
}

/** Renders the fixtures in one Playwright engine and returns { family: { width: [fault lines] } }. */
export async function renderPlaywright(pw, engine, markup = fixtures(), css = styles()) {
  const dir = mkdtempSync(join(tmpdir(), 'review-patterns-')), file = join(dir, 'page.html')
  const browser = await pw[engine].launch()
  try {
    writeFileSync(file, page(markup, css))
    const tab = await browser.newPage({ viewport: { width: 1400, height: 1000 } })
    await tab.goto('file://' + file)
    const pre = await tab.waitForSelector('#review-result', { state: 'attached', timeout: 60000 })
    return JSON.parse(await pre.textContent())
  } finally { await browser.close(); rmSync(dir, { recursive: true, force: true }) }
}

/** Prints one line per family and width (and its first faults); returns the fault count. */
function print(got, label = '') {
  let bad = 0
  for (const family of FAMILIES) for (const width of WIDTHS) {
    const f = got[family]?.[width] ?? ['no result for this family and width']
    bad += f.length
    console.log(`${f.length ? 'FAIL' : 'ok  '} ${label}${family} at ${width}px: ${f.length ? `${f.length} fault(s)` : 'no overflow, owned classes take effect'}`)
    for (const line of f.slice(0, 10)) console.log(`FAIL   ${line}`)
  }
  return bad
}

const isMain = () => { try { return realpathSync(process.argv[1]) === fileURLToPath(import.meta.url) } catch { return false } }
if (isMain()) {
  const [scratch, list] = process.argv.slice(2)
  if (scratch) {
    let pw
    try { const req = createRequire(join(resolve(scratch), 'package.json')); try { pw = req('playwright') } catch { pw = req('playwright-core') } }
    catch { console.log(`usage: node scripts/check-review-patterns.mjs [<scratch-with-playwright> [chromium,firefox,webkit]]; no Playwright in ${scratch}`); process.exit(2) }
    let bad = 0
    for (const engine of (list || 'chromium,firefox,webkit').split(',')) {
      try { bad += print(await renderPlaywright(pw, engine), `${engine} `) }
      catch (e) { bad++; console.log(`FAIL ${engine}: ${e.message.split('\n')[0]}`) }
    }
    process.exit(bad ? 1 : 0)
  }
  const chrome = findChrome()
  if (!chrome) { console.log('skip: no chrome (set GEOMETRY_CHROME to a Chrome or Chromium binary)'); process.exit(0) }
  process.exit(print(render(chrome)) ? 1 : 0)
}
