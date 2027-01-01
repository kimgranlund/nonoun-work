#!/usr/bin/env node
import './node-version.mjs';
// The type specimen of the proof on a rendered page (T-1344):
//
//   node scripts/check-type-specimen.mjs <project-with-playwright> [chromium,firefox,webkit]
//
// Builds proofs with proof.mjs and two fonts it makes itself, so the heights of the letters are known, and checks the
// font message, the guides, the sizes and the selected sample. Then every rule reads a broken copy of the same page and
// must report the fault that copy holds. Chromium by default. Exits 2 without Playwright or its browser, 1 on a fault.
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { brokenFont, makeFont } from '../evals/test-font.mjs'

const [project, engines = 'chromium'] = process.argv.slice(2)
if (!project) { console.log('usage: node scripts/check-type-specimen.mjs <project-with-playwright> [chromium,firefox,webkit]'); process.exit(2) }
let playwright
try { playwright = createRequire(path.resolve(project, 'package.json'))('playwright') } catch { console.log('no Playwright in ' + project); process.exit(2) }

const dir = mkdtempSync(path.join(tmpdir(), 'type-specimen-'))
process.on('exit', () => rmSync(dir, { recursive: true, force: true }))
// ascent 0.8 and descent 0.2 of the font size (test-font.mjs), so the text box is as high as the size.
const SMALL = { x: 500, cap: 700, size: 20, lineHeight: 24 }, LARGE = { x: 600, cap: 800, size: 30, lineHeight: 40 }
const SLOT = [24, 24], OTHER = [40, 30], TARGET = [32, 36]
function build(name, { x, cap, size, lineHeight }, font = makeFont({ x, cap })) {
  writeFileSync(path.join(dir, name + '.ttf'), font)
  const icon = (id, d, px) => ({ id, size: px, paths: [{ d, stroke: 2 }] })
  writeFileSync(path.join(dir, name + '.json'), JSON.stringify({
    title: 'Check', icons: [
      { id: 'one', size: 16, drawings: [{ name: 'Small', from: 12, below: 20, paths: [{ d: 'M8 8L24 24', stroke: 2 }] },
        { name: 'Large', from: 20, paths: [{ d: 'M4 4L28 28', stroke: 2 }] }] },
      { id: 'two', size: 16, fallback: 'Wide', drawings: [{ name: 'Wide', sizes: [18, 32], paths: [{ d: 'M8 16H24', stroke: 2 }] }] },
      icon('three', 'M16 8V24', 14)],
    typeSpecimen: {
      font: { family: 'Proof & Test', file: name + '.ttf', weight: 400, size, lineHeight, letterSpacing: 1 },
      rows: [{ label: 'Hox', current: 'one', trial: 'two', neighbour: 'three', slots: [SLOT, OTHER], target: TARGET }]
    }
  }))
  const out = spawnSync(process.execPath, [fileURLToPath(new URL('./proof.mjs', import.meta.url)), path.join(dir, name + '.json')], { encoding: 'utf8' })
  if (out.status !== 0) { console.log('FAIL build ' + name + ': ' + out.stderr); process.exit(1) }
  return out.stdout
}
const good = build('good', SMALL), large = build('large', LARGE), broken = build('broken', SMALL, brokenFont())

// The status text once it has settled, and where it stands.
const settle = page => page.waitForFunction(() => !document.querySelector('.font-status').textContent.includes('was not checked'), null, { timeout: 5000 }).catch(() => {})
const status = page => page.evaluate(() => {
  const s = document.querySelector('.font-status'), r = s.getBoundingClientRect(), row = document.querySelector('.band').getBoundingClientRect()
  return { text: s.textContent, warns: s.classList.contains('warning'), seen: r.height > 0 && r.top >= 0 && r.left >= 0 && r.right <= innerWidth && r.bottom <= row.top && r.bottom <= innerHeight,
    off: document.querySelectorAll('.type input:disabled').length }
})
const near = (a, b, by = 0.6) => Math.abs(a - b) <= by

const GUIDES = { baseline: 'Baseline (solid)', 'x-height': 'x-height (dashed)', 'cap-height': 'Cap height (dotted)', slot: 'Slot (solid box)', target: 'Target (dashed box)' }
// Which guides are painted in the first row.
const painted = page => page.evaluate(() => {
  const row = document.querySelector('.beside'), out = []
  for (const name of ['baseline', 'x-height', 'cap-height']) if (row.querySelector('i.' + name).getBoundingClientRect().width > 0) out.push(name)
  for (const name of ['slot', 'target']) if (getComputedStyle(row.querySelector('.' + name)).outlineStyle !== 'none') out.push(name)
  return out.join()
})

async function linesMatch(page, { x, cap, size, lineHeight }) {
  const f = []
  await settle(page)
  for (const name of ['baseline', 'x-height', 'cap-height']) await page.check('#guide-' + name)
  const cells = await page.evaluate(() => [...document.querySelectorAll('.beside .cell')].map(cell => ({
    top: cell.querySelector('.text').getBoundingClientRect().top,
    base: cell.querySelector('i.baseline').getBoundingClientRect().top,
    x: cell.querySelector('i.x-height').getBoundingClientRect().bottom,
    cap: cell.querySelector('i.cap-height').getBoundingClientRect().bottom
  })))
  if (await page.evaluate(() => document.documentElement.scrollWidth > innerWidth)) f.push('the lines leave their cells')
  if (cells.length !== 6) f.push('expected six cells, light and dark')
  for (const c of cells) {
    const base = c.top + (lineHeight - size) / 2 + size * 0.8
    if (!near(c.base, base)) f.push(`baseline at ${c.base}, letters stand on ${base}`)
    if (!near(c.x, base - size * x / 1000)) f.push(`x-height at ${c.x}, letters reach ${base - size * x / 1000}`)
    if (!near(c.cap, base - size * cap / 1000)) f.push(`cap height at ${c.cap}, letters reach ${base - size * cap / 1000}`)
  }
  return f
}

// name: [page, checks, [[what the broken copy does, from, to, the fault it must raise], ...], context options]
const CASES = {
  'captions identify the drawing and size coverage at 320 px': [good, async page => {
    await page.setViewportSize({ width: 320, height: 900 })
    return page.evaluate(() => {
      const cells = [...document.querySelectorAll('.row p.cell')], faults = []
      if (!cells[0]?.textContent.includes('Small (from 12 px, below 20 px)')) faults.push('missing range')
      if (!cells[1]?.textContent.includes('Wide (exactly 18, 32 px)') || !cells[1]?.textContent.includes('outside every range')) faults.push('missing fallback')
      if (cells.some(c => c.scrollWidth > c.clientWidth || c.getBoundingClientRect().right > innerWidth)) faults.push('caption clipped')
      return faults
    })
  }, [['loses the range', 'Small (from 12 px, below 20 px)', 'Small', 'missing range'],
    ['loses the fallback', 'outside every range', 'within range', 'missing fallback'],
    ['keeps one line', '.type{margin', '.row p.cell{white-space:nowrap}.type{margin', 'caption clipped']]],
  'a font that loads is named and used': [good, async page => {
    const f = []
    await settle(page)
    const s = await status(page)
    if (!s.text.startsWith('Font loaded: Proof & Test, weight 400, 20/24 px, letter spacing 1 px')) f.push('no loaded message: ' + s.text)
    if (s.warns) f.push('the loaded message looks like a warning')
    if (s.off) f.push(s.off + ' guides stay off after the font loaded')
    // Every letter of the test font is 0.6 of the size wide; the letter spacing adds 1 px to each.
    const width = await page.evaluate(() => { const r = document.createRange(), t = document.querySelector('.text').lastChild; r.setStart(t, 0); r.setEnd(t, 3); return r.getBoundingClientRect().width })
    if (!near(width, 3 * 13)) f.push('three letters are ' + width + ' px wide, not in the named font and spacing')
    return f
  }, [['never frees the guides', 'input.disabled = false', '0', 'guides stay off'],
    ['keeps the warning look', "status.classList.remove('warning')", '0', 'looks like a warning'],
    ['never reports', 'status.textContent = status.dataset.loaded', '0', 'no loaded message'],
    ['sets the text in another font', '.type{margin', '.text{font-family:serif!important}.type{margin', 'not in the named font'],
    ['drops the letter spacing', 'letter-spacing:1px}', '}', 'not in the named font and spacing']]],
  'a font that does not load is reported at the row': [broken, async page => {
    const f = []
    await settle(page)
    const s = await status(page)
    if (!s.text.startsWith('The font Proof & Test did not load.')) f.push('no failure message: ' + s.text)
    if (!s.warns) f.push('the failure does not look like a warning')
    if (!s.seen) f.push('the message is not above the row in the first view')
    if (s.off !== 3) f.push('type guides can be switched on for another font')
    return f
  }, [['does not wait for the font', 'await face.load()', '0', 'no failure message'],
    ['stays silent on failure', 'status.textContent = status.dataset.failed', '0', 'no failure message'],
    ['hides the message', '.font-status.warning{', '.font-status.warning{display:none;', 'not above the row'],
    ['moves below the row', '.font-status.warning{', '.font-status.warning{position:relative;top:420px;', 'not above the row'],
    ['moves above the window', '.font-status.warning{', '.font-status.warning{position:relative;top:-100vh;', 'not above the row'],
    ['starts without the warning look', 'class="font-status warning"', 'class="font-status"', 'does not look like a warning'],
    ['leaves the type guides on', / disabled>/g, '>', 'can be switched on']]],
  'without a script the font counts as not checked': [good, async page => {
    const s = await status(page), f = []
    if (!s.text.startsWith('The font Proof & Test was not checked')) f.push('no message: ' + s.text)
    if (!s.warns || !s.seen) f.push('the message is not a warning above the row')
    if (s.off !== 3) f.push('type guides can be switched on without a script')
    return f
  }, [['says nothing', 'was not checked', 'is fine', 'no message'],
    ['shows it unmarked', 'class="font-status warning"', 'class="font-status"', 'not a warning'],
    ['hides it', '.font-status.warning{', '.font-status.warning{display:none;', 'above the row'],
    ['leaves the type guides on', / disabled>/g, '>', 'can be switched on']], { javaScriptEnabled: false }],
  'five guides switch by keyboard and by pointer, and start off': [good, async page => {
    // Safari on a Mac reaches a checkbox with Option and Tab unless the reader changed that setting.
    const f = [], tab = page.context().browser().browserType().name() === 'webkit' ? 'Alt+Tab' : 'Tab'
    await settle(page)
    const first = await painted(page)
    if (first) f.push('on at first: ' + first)
    for (const [name, label] of Object.entries(GUIDES)) {
      for (const way of ['pointer', 'keyboard']) {
        const flip = async () => {
          if (way === 'pointer') return page.getByText(label, { exact: true }).click()
          await page.evaluate(() => { const h = document.querySelector('h1'); h.tabIndex = -1; h.focus() })
          for (let i = 0; i < 12 && await page.evaluate(() => document.activeElement.id) !== 'guide-' + name; i++) await page.keyboard.press(tab)
          if (await page.evaluate(() => document.activeElement.id) !== 'guide-' + name) f.push(name + ' cannot be reached by keyboard')
          else await page.keyboard.press('Space')
        }
        await flip()
        if (await painted(page) !== name) f.push(`${name} by ${way} shows "${await painted(page)}"`)
        await flip()
        if (await painted(page) !== '') f.push(`${name} by ${way} stays on`)
      }
    }
    return f
  }, [['starts with a guide', 'id="guide-slot"', 'id="guide-slot" checked', 'on at first: slot'],
    ['loses the baseline', '#guide-baseline:checked', '#x', 'baseline by pointer shows ""'],
    ['loses the x-height', '#guide-x-height:checked', '#x', 'x-height by pointer shows ""'],
    ['loses the cap height', '#guide-cap-height:checked', '#x', 'cap-height by pointer shows ""'],
    ['loses the slot', '#guide-slot:checked', '#x', 'slot by pointer shows ""'],
    ['loses the target', '#guide-target:checked', '#x', 'target by pointer shows ""'],
    ['takes a guide out of the tab order', 'id="guide-target"', 'id="guide-target" tabindex="-1"', 'target cannot be reached by keyboard'],
    ['cannot switch a guide off', 'type="checkbox" id="guide-slot"', 'type="radio" id="guide-slot"', 'slot by pointer stays on'],
    ['cuts a label off its box', 'for="guide-target"', 'for="x"', 'target by pointer shows ""']]],
  'the lines stand on the letters of a small text': [good, page => linesMatch(page, SMALL),
    [['draws the baseline lower', '.mark{display:inline-block', '.mark{top:3px;display:inline-block', 'baseline at'],
      ['has no dark row', 'band beside dark', 'band x dark', 'expected six cells'],
      ['lets the lines run out of a cell', 'overflow:clip', 'overflow:visible', 'leave their cells']]],
  'the lines follow another font and size': [large, page => linesMatch(page, LARGE),
    [['has a fixed x-height', "pen.measureText('x').actualBoundingBoxAscent", '10', 'x-height at'],
      ['has a fixed cap height', "pen.measureText('H').actualBoundingBoxAscent", '14', 'cap height at'],
      ['measures at one size', 'css.fontSize', "'20px'", 'x-height at'],
      ['measures another font', 'css.fontFamily', "'serif'", 'x-height at']]],
  'icons, slots and targets keep their CSS size on the same pixel at every width': [good, async page => {
    const f = []
    for (const width of [1280, 1111, 700, 390]) {
      await page.setViewportSize({ width, height: 900 })
      const bad = await page.evaluate(([SLOT, OTHER, TARGET]) => {
        const out = [], is = (el, [w, h], what) => { const r = el.getBoundingClientRect(); if (r.width !== w || r.height !== h) out.push(`${what} is ${r.width} × ${r.height}`) }
        for (const cell of document.querySelectorAll('.beside .cell')) {
          is(cell.querySelector('.slot'), SLOT, 'slot'); is(cell.querySelector('.target'), TARGET, 'target')
          const mid = el => { const r = el.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2] }
          if (Math.abs(mid(cell.querySelector('.text'))[1] - mid(cell.querySelector('.target'))[1]) > 0.6) out.push('text and target do not share a middle')
          for (const box of cell.querySelectorAll('.slot, .target')) if (mid(box).some((v, i) => Math.abs(v - mid(box.querySelector('svg'))[i]) > 0.6)) out.push('an icon is off the middle of its box')
          const at = cell.querySelector('svg').getBoundingClientRect().x
          if (Math.abs(at - Math.round(at)) > 0.01) out.push('an icon starts at ' + at)
        }
        for (const svg of document.querySelectorAll('.type svg')) is(svg, svg.innerHTML.includes('M16 8V24') ? [14, 14] : [16, 16], 'icon')
        for (const band of document.querySelectorAll('.same-drawing')) {
          const [a, b] = band.querySelectorAll('.slot'); is(a, SLOT, 'first slot'); is(b, OTHER, 'second slot')
          if (getComputedStyle(a).backgroundColor === 'rgba(0, 0, 0, 0)') out.push('a slot cannot be seen')
          if (a.innerHTML !== b.innerHTML) out.push('two slots hold two drawings')
        }
        if (document.documentElement.scrollWidth > innerWidth) out.push('the page scrolls sideways')
        const end = document.querySelector('.type').getBoundingClientRect().bottom
        if (document.querySelector('.large').getBoundingClientRect().top < end) out.push('an enlargement stands before the row')
        return out
      }, [SLOT, OTHER, TARGET])
      f.push(...bad.map(b => `${width}: ${b}`))
    }
    return f
  }, [['scales the icons', '.type{margin', '.type svg{width:20px}.type{margin', 'icon is'],
    ['squeezes the slot', 'place-items:center;flex:none', 'place-items:center;min-width:0;flex:0 9 20px', ' slot is'],
    ['shrinks the target', /class="target" style="width:32px/g, 'class="target" style="width:30px', 'target is'],
    ['gives the first slot another size', /(same-drawing.*?)width:24px;height:24px/s, '$1width:26px;height:24px', 'first slot is'],
    ['gives the second slot another size', 'width:40px;height:30px', 'width:38px;height:30px', 'second slot is'],
    ['starts a cell on a part of a pixel', 'width:round(down,100%,24px);background:var(--bg)', 'width:99.9%;background:var(--bg)', 'an icon starts at'],
    ['swaps the drawing in the second slot', /(One drawing, two slots.*?<div class="slot".*?<div class="slot".*?)M8 16H24/s, '$1M8 17H24', 'two slots hold'],
    ['does not centre the icon', 'place-items:center;flex:none', 'flex:none', 'off the middle'],
    ['does not centre the text', 'align-items:center;gap', 'align-items:start;gap', 'do not share a middle'],
    ['hides the slots', '.slots .slot{', '.x{', 'a slot cannot be seen'],
    ['stays three columns on a phone', '{.band{grid-template-columns:1fr}}', '{.band{grid-template-columns:repeat(3,300px)}}', 'scrolls sideways'],
    ['puts an enlargement first', '.type{margin', 'body{display:flex;flex-direction:column}main{order:-1}.type{margin', 'before the row']]],
  'the selected sample reverses foreground and surface in light and dark': [good, async page => page.evaluate(() => {
    const f = [], bands = [...document.querySelectorAll('.sample')], seen = []
    for (const band of bands) for (const cell of band.children) {
      const [rest, on] = cell.querySelectorAll('.surface'), paint = el => getComputedStyle(el)
      const plain = paint(band).backgroundColor, ink = paint(rest).color
      if (paint(on).color !== plain || paint(on).backgroundColor !== ink) f.push(`selected is ${paint(on).color} on ${paint(on).backgroundColor}, at rest ${ink} on ${plain}`)
      if (paint(band).printColorAdjust !== 'exact' && paint(band).webkitPrintColorAdjust !== 'exact') f.push('a printer may drop the surface')
      if (rest.innerHTML !== on.innerHTML) f.push('the selected drawing differs')
      seen.push(plain)
    }
    if (new Set(seen).size !== 2 || seen.length !== 6) f.push('expected three samples each in light and dark')
    return f
  }), [['keeps the surface', '.selected{color:var(--bg);background:var(--fg)}', '.selected{color:var(--bg)}', 'selected is'],
    ['keeps the ink', '.selected{color:var(--bg);background:var(--fg)}', '.selected{background:var(--fg)}', 'selected is'],
    ['prints without surfaces', 'color:var(--fg);print-color-adjust:exact', 'color:var(--fg)', 'may drop the surface'],
    ['has no dark sample', /band sample dark/g, 'band sample light', 'in light and dark'],
    ['changes the selected drawing', /(surface selected.*?)M8 8L24 24/s, '$1M8 9L24 24', 'drawing differs']]]
}

let failed = 0
for (const engine of engines.split(',')) {
  let browser
  try { browser = await playwright[engine].launch() } catch (error) { console.log('no browser ' + engine + ': ' + error.message.split('\n')[0]); process.exit(2) }
  const run = async (html, check, options = {}) => {
    const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, ...options }), page = await context.newPage(), asked = []
    page.on('request', r => { if (!/^(data:|about:)/.test(r.url())) asked.push('asks for ' + r.url()) })
    page.on('pageerror', e => asked.push('script error ' + e.message))
    await page.setContent(html)
    const faults = await check(page)
    await context.close()
    return [...faults, ...asked]
  }
  for (const [name, [html, check, copies, options]] of Object.entries(CASES)) {
    const faults = await run(html, check, options)
    for (const [what, from, to, want] of copies) {
      const copy = html.replace(from, to)
      if (copy === html) { faults.push('the broken copy that ' + what + ' equals the page'); continue }
      const found = await run(copy, check, options)
      if (!found.some(f => f.includes(want))) faults.push(`the copy that ${what} did not raise "${want}": ${found.join('; ') || 'no fault'}`)
    }
    if (faults.length) failed++
    console.log(`${faults.length ? 'FAIL' : 'ok  '} ${engine}: ${name} (${copies.length} broken copies)`)
    for (const fault of faults) console.log('     ' + fault)
  }
  const loads = await run(good.replace('<main>', '<img alt="" src="http://127.0.0.1:59999/x.png"><main>'), async () => [])
  const listens = loads.some(f => f.startsWith('asks for'))
  if (!listens) failed++
  console.log(`${listens ? 'ok  ' : 'FAIL'} ${engine}: a page that loads a file is noticed; no case above loaded one`)
  const breaks = (await run(good.replace('(async () => {', 'null.x;(async () => {'), async () => [])).some(f => f.startsWith('script error'))
  if (!breaks) failed++
  console.log(`${breaks ? 'ok  ' : 'FAIL'} ${engine}: a script error is noticed; no case above had one`)
  await browser.close()
}
process.exit(failed ? 1 : 0)
