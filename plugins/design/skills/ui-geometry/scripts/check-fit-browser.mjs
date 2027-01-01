#!/usr/bin/env node
import './node-version.mjs';
// Checks the fit against rendered controls in Chromium: collect.js, observe.js and fit.mjs on local pages.
//   node check-fit-browser.mjs [edges] [radii] [hosts] [compact] [--playwright <project>]   (no name runs all four)
// edges    the label inset from a text edge, plain, leading and trailing icons, LTR and RTL, both orders (I 6, S 20)
// radii    percentages of each element's own box, collector and observer, unequal axes reported
// hosts    a bordered and a borderless host at depth 3, and the opt-in superellipse pairs of equations.md › 5
// compact  the worked compact fit of fit.md: 28/12/16px controls on a fixed 13px grid
// Every case has negative controls: a changed fixture that must be caught. Needs Playwright, which the skill does not
// ship: it is loaded from --playwright, the folder the command runs in, this folder, then NODE_PATH.
// Exit 0 all pass, 1 a check failed, 2 could not run ("cannot check: <reason>"): a missing browser is never a pass.
import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { dirname, join, resolve, sep } from 'node:path'
import { fileURLToPath } from 'node:url'
import { fit } from './fit.mjs'

const HERE = dirname(fileURLToPath(import.meta.url)), TOL = 0.5
const argv = process.argv.slice(2), at = argv.indexOf('--playwright'), project = at < 0 ? undefined : argv.splice(at, 2)[1]
const cannot = (why) => { console.error(`cannot check: ${why}`); process.exit(2) }
if (at >= 0 && !project) cannot('--playwright takes a project folder')

let chromium
for (const folder of [project, process.cwd(), HERE].filter(Boolean)) {
  try { ({ chromium } = createRequire(resolve(folder) + sep)('playwright')); break } catch (e) { if (e.code !== 'MODULE_NOT_FOUND') cannot(`playwright failed to load from ${folder}: ${e.message}`) }
}

const collectJs = readFileSync(join(HERE, 'collect.js'), 'utf8'), observeJs = readFileSync(join(HERE, 'observe.js'), 'utf8')
let browser, failed = 0
const ok = (name, pass, detail = '') => { if (!pass) failed++; console.log(`${pass ? 'ok  ' : 'FAIL'} ${name}${detail && !pass ? `: ${detail}` : ''}`) }
const near = (a, b, tol = 0.02) => typeof a === 'number' && Math.abs(a - b) <= tol
const show = (x) => JSON.stringify(x)

/** Runs fn on a fresh page holding this HTML. */
async function on(html, fn, context = {}) {
  const ctx = await browser.newContext({ viewport: { width: 1000, height: 700 }, ...context }), page = await ctx.newPage()
  try { await page.setContent(`<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"></head>${html}</html>`); return await fn(page) } finally { await ctx.close() }
}
const collect = async (page, spec) => { await page.evaluate(collectJs); return page.evaluate((s) => uiGeometryCollect(s, { source: 'fixture' }), spec) }
const px = (data, id) => data.lengths.find((l) => l.id === id)
const check = (R, start) => R.checks.find((c) => c.name.startsWith(start))

// ---- #390: the label inset comes from a side that ends on text
async function edges() {
  const page = (dir, extra = '') => `<style>
    button, input { box-sizing: border-box; display: flex; align-items: center; gap: 6px; height: 32px; margin: 8px; font: 14px system-ui; border: 1px solid; padding: 0 11px; border-radius: 8px }
    .lead { padding-inline-start: 5px } .trail { padding-inline-end: 5px } .icon, .both { padding-inline: 5px }
    svg { width: 20px; height: 20px; flex: none } .sr { position: absolute; width: 1px; height: 1px; overflow: hidden } ${extra}
  </style><body dir="${dir}">
    <button id="plain">Save</button><button id="leading" class="lead"><svg></svg>Save</button><button id="trailing" class="trail"><span>Save</span><svg></svg></button>
    <button id="icon" class="icon"><svg></svg><span class="sr">Save</span></button><button id="both" class="both"><svg></svg>Save<svg></svg></button><input id="field" value="Save">`
  const spec = (ids) => ids.map((id) => ({ id, kind: 'control', selector: `#${id}` }))
  const slots = (R) => check(R, 'every control size keeps the slot')
  for (const dir of ['ltr', 'rtl']) await on(page(dir), async (p) => {
    for (const ids of [['plain', 'leading', 'trailing', 'field'], ['field', 'trailing', 'leading', 'plain'], ['leading', 'plain'], ['trailing', 'plain']]) {
      const D = await collect(p, spec(ids)), R = fit(D), insets = ids.map((id) => px(D, `${id}.label-inset`))
      ok(`edges ${dir} ${ids.join(', ')}: label inset 12 with its 1px border, I 6, S 20, one slot`,
        insets.every((l) => l?.px === 12 && l.border === 1) && near(R.strata.controls.I, 6) && near(R.strata.controls.S, 20) && slots(R).ok, show({ insets: insets.map((l) => l?.px), I: R.strata.controls.I, S: R.strata.controls.S, slot: slots(R)?.detail }))
    }
    const D = await collect(p, spec(['plain', 'icon', 'both']))
    ok(`edges ${dir}: an icon-only control and one with an icon at each end give no label inset, and say so`,
      ['icon', 'both'].every((id) => !px(D, `${id}.label-inset`) && D.limits?.some((l) => l.id === `${id}.label-inset`)), show(D))
    const H = await collect(p, [{ id: 'both', kind: 'control', selector: '#both', edge: 'icon-start' }, ...spec(['plain'])]), R = fit(H)
    ok(`edges ${dir}: a hinted icon edge gives I itself`, px(H, 'both.inset')?.px === 6 && near(R.strata.controls.S, 20) && slots(R).ok, show(H.lengths))
  })
  await on(page('ltr', '#leading { height: 36px }'), async (p) => {
    const c = slots(fit(await collect(p, spec(['plain', 'leading', 'trailing']))))
    ok('edges control: one height moved from 32 to 36 fails the shared slot', c.ok === false && /leading 36 = 24/.test(c.detail), c.detail)
  })
}

// ---- #391: a percentage radius is a share of the element's own border box
async function radii() {
  const one = (w, h, r) => `<style>body { margin: 40px } button { box-sizing: border-box; width: ${w}px; height: ${h}px; padding: 0; border: 1px solid #000; border-radius: ${r}; background: #ccc }</style><body><button>A</button><p>Some text on the page.</p>`
  const read = (w, h, r) => on(one(w, h, r), async (p) => {
    const D = await collect(p, [{ id: 'chip', kind: 'control', selector: 'button' }]); await p.evaluate(observeJs)
    return { D, row: px(D, 'chip.radius'), seen: (await p.evaluate('uiGeometryObserve()')).detail }
  })
  for (const [size, r, want] of [[32, '25%', 8], [48, '25%', 12], [32, '8px', 8], [48, '8px', 8]]) {
    const { row, seen } = await read(size, size, r)
    ok(`radii ${r} on a ${size}px square: ${want}px in the collector and the observer`, row?.px === want && !row.axes && show(seen.radii) === show([want]), show({ row, seen: seen.radii }))
  }
  {
    const { D, row, seen } = await read(64, 32, '25%'), R = fit(D)
    ok('radii 25% on 64 × 32: axes 16 and 8, reported as more than one radius by the collector, the fit and the observer',
      show(row?.axes) === show([16, 8]) && row.px === 8 && D.limits.some((l) => l.id === 'chip.radius' && /16 × 8px/.test(l.why)) && R.notes.some((n) => /16 × 8px/.test(n)) && show(seen.unevenRadii) === show(['16 × 8']), show({ row, limits: D.limits, notes: R.notes, seen }))
    const pill = await read(64, 32, '9999px')
    ok('radii 9999px on 64 × 32 is a 16px pill with equal axes', pill.row?.px === 16 && !pill.row.axes, show(pill.row))
    const odd = await read(32, 32, 'min(50%, 8px)')
    ok('radii in a form that cannot be resolved are reported, never guessed', !odd.row && odd.D.limits?.some((l) => l.id === 'chip.radius') && odd.seen.unreadRadii?.length === 1, show({ row: odd.row, limits: odd.D.limits }))
  }
  const sq = (id, size, r, inner = '') => `<div id="${id}" style="box-sizing:border-box;width:${size}px;height:${size}px;border-radius:${r};background:#ccc">${inner}</div>`
  await on(`<body>${sq('frame', 80, '25%', sq('row', 40, '10%'))}${sq('host', 48, '25%', sq('seg', 32, '25%'))}${sq('card', 200, '10%')}`, async (p) => {
    const D = await collect(p, [{ id: 'f', kind: 'frame', selector: '#frame' }, { id: 'h', kind: 'host', selector: '#host' }, { id: 'c', kind: 'card', selector: '#card' }])
    const got = ['f.frame-radius', 'f.row-radius', 'h.host-radius', 'h.segment-radius', 'c.card-radius'].map((id) => px(D, id)?.px)
    ok('radii of a frame, its row, a host, its segment and a card, each at its own size', show(got) === show([20, 4, 12, 8, 20]), show(got))
  })
}

// ---- #389, #392: a host is checked from its outer edge, by the shape its corners have
async function hosts() {
  const render = ({ border = '1px solid #000', pad = 2, R = 8, r = 5, seg = 26, K, bg = '#fff', css = '' }) => on(`<style>
    button, #tabs { box-sizing: border-box; height: 32px; font: 14px system-ui } button { border: 1px solid; padding: 0 11px; border-radius: 8px }
    #tabs { width: 180px; border: ${border}; padding: ${pad}px; border-radius: ${R}px; background: ${bg}; ${css} } #tabs div { height: ${seg}px; border-radius: ${r}px; background: #ccc }
    ${K ? `#tabs, #tabs div { corner-shape: superellipse(${K}) }` : ''}</style><body><button>Save</button><div id="tabs"><div>One</div></div>`, async (p) => {
    const D = await collect(p, [{ id: 'plain', kind: 'control', selector: 'button' }, { id: 'tabs', kind: 'host', selector: '#tabs' }]), F = fit(D)
    return { D, fills: check(F, 'segments fill the host'), corner: check(F, 'concentric segments'), border: px(D, 'tabs.host-depth') }
  })
  const none = { border: '0', pad: 3 }, soft = { R: 16, K: 1.75 }
  const both = (x) => x.fills.ok === true && x.corner.ok === true
  for (const [name, o] of [['1px border and 2px padding', {}], ['no border and 3px padding', none], ['1px border, K 1.75, 16/11.85', { ...soft, r: 11.85 }], ['no border, K 1.75, 16/11.28', { ...soft, ...none, r: 11.28 }],
    ['a border painted as one with the track, K 1.75, 16/11.28', { ...soft, border: '1px solid transparent', bg: '#eee', r: 11.28 }]]) {
    const x = await render(o); ok(`hosts ${name}: depth 3, the 26px segment fills and its corner fits`, x.border.px === 3 && both(x), show(x))
  }
  for (const [name, o, bad] of [['a 22px segment', { seg: 22 }, 'fills'], ['a 22px segment without a border', { ...none, seg: 22 }, 'fills'], ['a round 8/6', { r: 6 }, 'corner'], ['the round correction 13 on the bordered superellipse', { ...soft, r: 13 }, 'corner'], ['the round correction 13 on the continuous one', { ...soft, ...none, r: 13 }, 'corner']]) {
    const x = await render(o); ok(`hosts control: ${name} fails`, x[bad].ok === false, show(x[bad]))
  }
  for (const [name, o, why] of [['a half-clear border', { ...soft, r: 11.85, border: '1px solid rgb(0 0 0 / .3)' }, /paint/], ['K 2', { ...soft, K: 2, r: 11 }, /K = 2/], ['a floor that binds', { ...soft, pad: 5, seg: 20, r: 8 }, /floor/]]) {
    const x = await render(o); ok(`hosts ${name} asks for visual review`, x.corner.ok === null && why.test(x.corner.review), show(x.corner))
  }
}

// ---- #383: compact controls, fitted on their own unit, on a page grid that does not move
const H = 28, F = 12, L = 16, T = (H - F) / 2, GAP = 4, SLOT = H - 2 * GAP, GLYPH = 11, ROOT = 13
const caret = '<span class="slot" data-slot aria-hidden="true"><svg data-glyph viewBox="0 0 11 11"><path d="M2 4l3.5 3.5L9 4" fill="none" stroke="#000"/></svg></span>'
const select = (options, extra = '') => `<span class="select" data-ctl="select" ${extra}><select aria-label="Mode">${options.map((o) => `<option>${o}</option>`).join('')}</select>${caret}</span>`
const compactPage = ({ b = 1, dir = 'ltr', inset = GAP, css = '' } = {}) => `<style>
  /* The page: a 13px root owns the grid, in rem. */
  html { font-size: ${ROOT}px } body { margin: 0; color: #000; background: #fff }
  .rack { display: grid; grid-template-columns: repeat(3, 12rem); grid-auto-rows: 4rem; gap: 1rem; padding: 1rem; inline-size: max-content }
  .cell { display: flex; align-items: center; min-inline-size: 0 }
  /* The controls: their own px, none of them in rem. T is the text inset from the outer edge, the border inside it. */
  .rack { --h: ${H}px; --t: ${T}px; --gap: ${GAP}px; --slot: ${SLOT}px; --b: ${b}px; --caret-inset: ${inset}px; font: ${F}px/${L}px system-ui }
  .rack :is(button, input, select) { font: inherit; color: inherit; letter-spacing: inherit; margin: 0; box-sizing: border-box; border-radius: 6px }
  .text, .icon, .field, .select > select { block-size: var(--h); border: var(--b) solid #888; background: #fff; box-sizing: border-box }
  .text { padding: 0 calc(var(--t) - var(--b)) } .text span { display: block }
  .icon { inline-size: var(--h); padding: 0; display: grid; place-items: center }
  .field { display: flex; align-items: center; gap: var(--gap); inline-size: 100%; border-radius: 6px; padding-inline: calc(var(--t) - var(--b)) }
  .field:has(> .slot) { padding-inline-end: calc(var(--caret-inset) - var(--b)) }
  .field > input { flex: 1; min-inline-size: 0; block-size: ${L}px; padding: 0; border: 0; outline-offset: 0 }
  .field > span { flex: none; white-space: nowrap } .rule { inline-size: 1px; block-size: ${L}px; background: #888 }
  .slot { inline-size: var(--slot); block-size: var(--slot); display: grid; place-items: center; flex: none }
  .slot svg { inline-size: ${GLYPH}px; block-size: ${GLYPH}px; display: block }
  .select { position: relative; display: block; inline-size: 100% }
  .select > select { appearance: none; inline-size: 100%; padding-block: 0; padding-inline: calc(var(--t) - var(--b)) calc(var(--caret-inset) + var(--slot) + var(--gap) - var(--b)) }
  .select > .slot { position: absolute; inset-block-start: calc((var(--h) - var(--slot)) / 2); inset-inline-end: var(--caret-inset); pointer-events: none }
  ${css}</style><body dir="${dir}"><div class="rack">
  <div class="cell"><button class="text" data-ctl="text button"><span data-content>Save</span></button></div>
  <div class="cell"><button class="icon" data-ctl="icon button" aria-label="Add">${caret}</button></div>
  <div class="cell"><div class="field" data-ctl="inline label"><span data-content>Rate</span><i class="rule" data-rule></i><input aria-label="Rate" value="440"></div></div>
  <div class="cell"><div class="field" data-ctl="prefix"><span data-content>Hz</span><input aria-label="Pitch" value="880"></div></div>
  <div class="cell"><div class="field" data-ctl="trailing unit"><input data-content aria-label="Delay" value="12"><span class="slot" data-slot>ms</span></div></div>
  <div class="cell">${select(['Sine', 'Saw', 'Square'])}</div></div>`

/** In the page: how far each control's content, slot and glyph boxes sit from where the fit puts them, in px. */
function measureCompact({ H, L, T, GAP, SLOT, inset }) {
  const rows = [], rtl = document.body.dir === 'rtl'
  for (const el of document.querySelectorAll('[data-ctl]')) {
    const name = el.dataset.ctl, C = el.getBoundingClientRect(), start = (d) => (rtl ? C.right - d : C.left + d), end = (d) => (rtl ? C.left + d : C.right - d)
    const put = (what, axis, got, want) => rows.push({ control: name, what, axis, off: got - want })
    const native = el.querySelector(':scope > select'), content = native ?? el.querySelector('[data-content]')
    put('height', 'y', C.height, H)
    if (content) {
      // The content box, not the ink: the border box less the border and padding the element computes.
      const b = content.getBoundingClientRect(), c = getComputedStyle(content), n = (k) => parseFloat(c[k]) || 0
      const left = b.left + n('borderLeftWidth') + n('paddingLeft'), right = b.right - n('borderRightWidth') - n('paddingRight'), mid = (b.top + n('borderTopWidth') + n('paddingTop') + b.bottom - n('borderBottomWidth') - n('paddingBottom')) / 2
      put('text start', 'x', rtl ? right : left, start(T)); put('line box centre', 'y', mid, C.top + (H - L) / 2 + L / 2)
      if (!native && content.tagName === 'SPAN') put('line box height', 'y', b.height, L)
      if (native) put('text end', 'x', rtl ? left : right, end(inset + SLOT + GAP))
      else if (name === 'text button') put('text end', 'x', rtl ? left : right, end(T))
    }
    const slot = el.querySelector('[data-slot]'), glyph = el.querySelector('[data-glyph]'), mid = (r) => [(r.left + r.right) / 2, (r.top + r.bottom) / 2]
    if (slot) {
      const s = slot.getBoundingClientRect(), [x, y] = mid(s), at = name === 'icon button' ? end(H / 2) : end(inset + SLOT / 2)
      put('slot centre', 'x', x, at); put('slot centre', 'y', y, C.top + H / 2); put('slot width', 'x', s.width, SLOT)
      if (glyph) { const [gx, gy] = mid(glyph.getBoundingClientRect()), what = native ? 'caret centre' : 'glyph centre'; put(what, 'x', gx, at); put(what, 'y', gy, C.top + H / 2) }
    }
    const rule = el.querySelector('[data-rule]'), input = el.querySelector('input')
    if (input && content !== input) {
      const a = content.getBoundingClientRect(), i = input.getBoundingClientRect(), after = (r, d) => (rtl ? r.left - d : r.right + d), from = (r) => (rtl ? r.right : r.left)
      if (rule) { const r = rule.getBoundingClientRect(); put('divider', 'x', from(r), after(a, GAP)); put('value start', 'x', from(i), after(r, GAP)) } else put('value start', 'x', from(i), after(a, GAP))
    }
  }
  // Each cell from the page's start corner, in the reading direction.
  const cells = [...document.querySelectorAll('.cell')].map((c) => { const b = c.getBoundingClientRect(); return [rtl ? document.body.getBoundingClientRect().right - b.right : b.x, b.y, b.width, b.height] })
  return { rows, cells, texts: [...document.querySelectorAll('span[data-content]')].map((e) => e.getBoundingClientRect().width) }
}
/** One line per deviation over the tolerance: the control, what moved, which way and how far. */
const deviations = (rows) => rows.filter((r) => !(Math.abs(r.off) <= TOL)).map((r) => {
  const way = r.what.includes('height') || r.what.includes('width') ? (r.off > 0 ? 'too large' : 'too small') : r.axis === 'x' ? (r.off > 0 ? 'right' : 'left') : r.off > 0 ? 'down' : 'up'
  return `${r.control}: ${r.what} ${Math.round(Math.abs(r.off) * 100) / 100}px ${way}`
})
const offGrid = (cells) => cells.filter((c) => c.some((v) => Math.abs(v / ROOT - Math.round(v / ROOT)) * ROOT > 0.01))
const FONT = '.rack { font-family: "Courier New", monospace; letter-spacing: 1px }'

/** Dark pixels inside a box of the page, read from a screenshot. */
async function ink(page, box) {
  const clip = { x: Math.ceil(box.x), y: Math.ceil(box.y), width: Math.floor(box.width) - 1, height: Math.floor(box.height) - 1 }
  const png = (await page.screenshot({ clip })).toString('base64')
  return page.evaluate(async (b64) => {
    const img = new Image(); img.src = `data:image/png;base64,${b64}`; await img.decode()
    const c = Object.assign(document.createElement('canvas'), { width: img.width, height: img.height }), g = c.getContext('2d'); g.drawImage(img, 0, 0)
    const d = g.getImageData(0, 0, c.width, c.height).data; let n = 0
    for (let i = 0; i < d.length; i += 4) if (d[i] + d[i + 1] + d[i + 2] < 600) n++
    return n
  }, png)
}

async function compact() {
  const args = { H, L, T, GAP, SLOT, inset: GAP }, measure = (p, inset = GAP) => p.evaluate(measureCompact, { ...args, inset })
  for (const b of [0, 1]) for (const dir of ['ltr', 'rtl']) await on(compactPage({ b, dir }), async (p) => {
    const first = await measure(p), name = `compact ${b}px border ${dir}`
    ok(`${name}: six controls within ${TOL}px, the 13px grid in place`, !deviations(first.rows).length && first.rows.length >= 25 && first.cells.length === 6 && !offGrid(first.cells).length, show([deviations(first.rows), first.cells]))
    await p.addStyleTag({ content: FONT })
    const font = await measure(p)
    ok(`${name}: the same after a font change, and no cell moved`, !deviations(font.rows).length && show(font.cells) === show(first.cells) && font.texts.every((w, i) => Math.abs(w - first.texts[i]) > 0.5), show([deviations(font.rows), font.texts, first.texts]))
    await p.evaluate(() => {
      const [a, r, h] = document.querySelectorAll('span[data-content]'); a.textContent = 'Recalibrate'; r.textContent = 'Sample rate'; h.textContent = 'kHz'
      for (const i of document.querySelectorAll('input')) i.value = '123456789012345678901234567890'
      document.querySelector('select').selectedIndex = 2
    })
    const value = await measure(p)
    ok(`${name}: the same after a value change, and no cell moved`, !deviations(value.rows).length && show(value.cells) === show(first.cells) && show(value.texts) !== show(font.texts), show(deviations(value.rows)))
  })

  const native = (p) => p.evaluate(() => {
    const s = document.querySelector('.select > select'), c = getComputedStyle(s), w = s.parentElement.getBoundingClientRect(), g = s.parentElement.querySelector('[data-glyph]').getBoundingClientRect()
    return { start: parseFloat(c.paddingInlineStart), end: parseFloat(c.paddingInlineEnd), caretFromLeft: (g.left + g.right) / 2 - w.left, caretFromRight: w.right - (g.left + g.right) / 2 }
  })
  await on(compactPage(), async (p) => { const n = await native(p); ok('compact select, 1px border: padding 7 and 27, caret centre 14 from the end', near(n.start, 7) && near(n.end, 27) && near(n.caretFromRight, 14, TOL), show(n)) })
  await on(compactPage({ dir: 'rtl', inset: 9 }), async (p) => {
    const n = await native(p), d = deviations((await measure(p, 9)).rows)
    // The trailing unit shares the inset, so its slot moves with the caret's.
    ok('compact RTL, inset 9, 1px border: caret centre 19 from the left, end padding 32', near(n.caretFromLeft, 19, TOL) && near(n.end, 32) && !d.length, show([n, d]))
  })

  // Long text in a narrow select stays out of the slot, read from the pixels with the caret hidden.
  const long = 'A very long oscillator name that never fits', narrow = (css) => compactPage({ css: `.cell:last-child .select { inline-size: 96px } .select [data-glyph] { visibility: hidden } ${css}` })
  const slotInk = (css, value) => on(narrow(css), async (p) => {
    await p.evaluate((v) => { document.querySelector('.select option').textContent = v }, value)
    const box = await p.locator('.select > .slot').boundingBox(), text = await p.evaluate(() => { const b = document.querySelector('.select > select').getBoundingClientRect(); return { x: b.x + 8, y: b.y + 4, width: 60, height: 20 } })
    return { slot: await ink(p, box), text: await ink(p, text), off: deviations((await measure(p)).rows) }
  })
  for (const [name, value] of [['short', 'Sine'], ['long', long]]) { const x = await slotInk('', value); ok(`compact select 96px wide, ${name} option: text drawn, none of it in the slot`, x.slot === 0 && x.text > 0 && !x.off.length, show(x)) }
  { const x = await slotInk('.select > select { padding-inline-end: 7px }', long); ok('compact control: end padding that forgets the slot puts text in it', x.slot > 0 && x.off.some((d) => /^select: text end 20px right/.test(d)), show(x)) }

  // A select inserted after load, sampled in the first frame, before it is painted.
  const mount = (html, css = '', upgrade = '') => on(compactPage({ css }), (p) => p.evaluate(async ({ html, upgrade }) => {
    const cell = document.createElement('div'); cell.className = 'cell'; cell.innerHTML = html
    const look = () => {
      const s = cell.querySelector('select'), marks = [...cell.querySelectorAll('[data-glyph]')].filter((g) => g.checkVisibility({ visibilityProperty: true }) && g.getBoundingClientRect().width > 0)
      return { native: getComputedStyle(s).appearance !== 'none' ? 1 : 0, drawn: marks.length, padEnd: getComputedStyle(s).paddingInlineEnd }
    }
    const frame = () => new Promise((go) => requestAnimationFrame(() => go(look())))
    await frame(); document.querySelector('.rack').append(cell)
    const first = await frame()
    if (upgrade) cell.querySelector('.select').classList.add(upgrade)
    await frame(); return { first, later: await frame() }
  }, { html, upgrade }))
  const single = (x) => x.first.native === 0 && x.first.drawn === 1 && show(x.first) === show(x.later)
  { const x = await mount(select(['Late', 'Later'])); ok('compact select mounted late: one indicator in its first frame, the same one after', single(x), show(x)) }
  { const x = await mount(select(['Late']), '.cell:last-child select { appearance: auto }'); ok('compact control: a native indicator left on shows two', !single(x) && x.first.native + x.first.drawn === 2, show(x)) }
  { const x = await mount(select(['Late']), '.cell:last-child .select:not(.ready) select { appearance: auto } .cell:last-child .select:not(.ready) [data-glyph] { display: none }', 'ready'); ok('compact control: a treatment added after mounting changes between frames', !single(x) && x.first.native === 1 && x.later.drawn === 1, show(x)) }

  // The keyboard stays native. Desktop Chromium on macOS opens the system menu on ArrowDown, which no page can drive, so
  // the value is stepped in Chromium's mobile emulation, where ArrowDown changes the selection on every host.
  const press = (extra, context) => on(compactPage(), async (p) => {
    await p.evaluate((x) => { window.heard = []; for (const t of ['input', 'change']) document.addEventListener(t, (e) => heard.push(t)); if (x) document.addEventListener('keydown', (e) => e.preventDefault()) }, extra)
    await p.focus('.select > select'); await p.keyboard.press('ArrowDown')
    return p.evaluate(() => { const s = document.querySelector('.select > select'); return { value: s.value, heard: heard.join(), open: s.matches(':open'), focused: document.activeElement === s } })
  }, context)
  const stepped = (x) => x.value === 'Saw' && x.heard === 'input,change' && x.focused
  { const x = await press(false, { isMobile: true }); ok('compact select: ArrowDown changes the native selection (mobile emulation: macOS opens a system menu instead)', stepped(x), show(x)) }
  { const x = await press(false); ok('compact select: ArrowDown on this desktop changes the selection or opens the native menu', stepped(x) || x.open, show(x)) }
  { const x = await press(true, { isMobile: true }); ok('compact control: a page that swallows the key leaves the value', !stepped(x) && x.value === 'Sine', show(x)) }

  await on(compactPage({ css: '.select [data-glyph] { translate: 2px }' }), async (p) => {
    const d = deviations((await measure(p)).rows); ok('compact control: a caret moved alone by 2px is reported with its control, direction and size', show(d) === show(['select: caret centre 2px right']), show(d))
  })
  await on(compactPage({ css: `html { font-size: ${F}px }` }), async (p) => { ok('compact control: a grid resized to suit the controls is caught', offGrid((await measure(p)).cells).length > 0) })
  await on(compactPage({ css: '.select > select { padding-inline-start: 8px }' }), async (p) => {
    const d = deviations((await measure(p)).rows); ok('compact control: a border counted twice is reported', show(d) === show(['select: text start 1px right']), show(d))
  })
}

const CASES = { edges, radii, hosts, compact }, names = argv.length ? argv : Object.keys(CASES), stray = names.filter((x) => !(x in CASES))
if (stray.length) cannot(`no case named ${stray.join(', ')} (${Object.keys(CASES).join(', ')})`)
if (!chromium) cannot(`playwright does not resolve from ${[project, process.cwd(), HERE].filter(Boolean).join(', ')}; pass --playwright <a project that has it>, or set NODE_PATH to its node_modules`)
try { browser = await chromium.launch() } catch (e) { cannot(`the browser did not start: ${String(e.message).split('\n')[0]}`) }
console.log(`chromium ${browser.version()}`)
try { for (const x of names) await CASES[x]() } catch (e) { failed++; console.log(`FAIL ${String(e.stack ?? e).split('\n').slice(0, 3).join(' ')}`) } finally { await browser.close() }
console.log(failed ? `${failed} failed` : `all pass (${names.join(', ')})`)
process.exit(failed ? 1 : 0)
