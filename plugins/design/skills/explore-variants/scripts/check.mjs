#!/usr/bin/env node
import './node-version.mjs';
// The skill's own check: does the feedback module do what SKILL.md says?
//
//   node scripts/check.mjs <project-with-playwright> [chromium,webkit]
//
// The project path only supplies Playwright (or playwright-core) and its browsers. Each check runs twice per engine:
// against assets/feedback.js and feedback.css as they are, where it must pass, and against a copy with one behaviour
// removed by a text edit, where it must fail (the negative control). An edit whose pattern no longer matches is
// reported BAD, so a control can never silently remove nothing. A control may edit the fixture page instead of the
// module (the shared-controls check hard-codes one variant), or swap how the shared-controls check looks (`look`). Input is real clicks and keys; the JSON is read from
// the module's own preview. The last check runs scripts/inline.mjs twice on a copy of the fixture; it has no control.
//
//   node scripts/check.mjs <project-with-playwright> --page <page.html>
//
// runs only the shared-controls check on a built page, in Chromium: it lists each variant of the current round that
// looks the same for every value of a shared control, and exits 1 when there is one.
import { createRequire } from 'node:module'
import { execFileSync } from 'node:child_process'
import { mkdtempSync, readFileSync, writeFileSync, rmSync } from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const args = process.argv.slice(2)
if (!args[0]) { console.log('usage: node scripts/check.mjs <project-with-playwright> [chromium,webkit]'); process.exit(2) }
const pageAt = args.indexOf('--page'), pageFile = pageAt > 0 ? args.splice(pageAt, 2)[1] : null
const req = createRequire(path.join(path.resolve(args[0]), 'package.json'))
let pw; try { pw = req('playwright') } catch (e) { pw = req('playwright-core') }
const engines = (args[1] || 'chromium,webkit').split(',')
const CSS = readFileSync(path.join(here, '../assets/feedback.css'), 'utf8')
const JS = readFileSync(path.join(here, '../assets/feedback.js'), 'utf8')
const SRC = readFileSync(path.join(here, 'check.page.html'), 'utf8')
const TEMPLATE = readFileSync(path.join(here, '../assets/template.html'), 'utf8')
const tmp = mkdtempSync(path.join(os.tmpdir(), 'explore-check-'))

const edit = (text, from, to) => { if (!text.includes(from)) throw new Error(`negative control: the module no longer holds ${JSON.stringify(from)}`); return text.replace(from, to) }
let n = 0
const html = ({ src = SRC, page = (s) => s, js = (s) => s, css = (s) => s } = {}) => page(src).replace('/*@feedback.css*/', () => css(CSS)).replace('/*@feedback.js*/', () => js(JS))
const build = (o) => {
  const f = path.join(tmp, `p${n++}.html`)
  writeFileSync(f, html(o))
  return 'file://' + f
}
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b)
const json = async (p) => JSON.parse(await p.locator('.fb-json textarea').inputValue())
const verdict = (p, id, v) => p.locator(`section[data-variant="${id}"] input[name="fb-${id}-verdict"][value="${v}"]`).click()
const offered = (p, id) => p.evaluate((i) => [...document.querySelectorAll(`input[name="fb-${i}-works"]`)].map((x) => x.value), id)
const shown = (p, sel) => p.evaluate((s) => document.querySelector(s).getClientRects().length > 0, sel)
const by = (j) => Object.fromEntries(j.variants.map((v) => [v.id, v]))
// the dialog's close event is queued after Escape, so wait for its effect instead of reading at once
const until = (p, fn) => p.waitForFunction(fn, null, { timeout: 2000 }).then(() => true, () => false)
const card = (p, name) => p.locator(`dialog.fb-cmp .fb-cmp-card[aria-label="${name}"] textarea`)
// Issue #113: every variant of the current round reads every shared control. Each control is set to each of its
// values (each button of a group, a range's min and max, each option, a checkbox both ways) by real input, then put
// back. A variant whose stage looks the same for every value is listed as "<variant> ignores <control>", unless the
// variant or a wrapper around it names that control in data-fb-ignores. LOOK is what a reader can see of a stage
// (issue #411): the text and its place, and each drawn element's size, place and paint, measured from the stage's own
// corner, so a page that moves or scrolls changes nothing. An attribute counts only when something drawn shows it. A
// colour counts only where text, a border or a shape uses it. Runs in the page; returns strings and numbers.
const LOOK = (stage, absolute) => {
  const out = [], SHAPE = ['d', 'points', 'x', 'y', 'x1', 'y1', 'x2', 'y2', 'cx', 'cy', 'r', 'rx', 'ry', 'width', 'height', 'viewBox', 'offset', 'href', 'xlink:href']
  const clearColor = (v) => v.replace(/rgba\([^)]*, 0\)/g, 'clear')
  const paint = (c, text) => {
    const add = (...ps) => { for (const k of ps) out.push(k + ':' + clearColor(c.getPropertyValue(k))) }
    add('background-color', 'background-image', 'box-shadow', 'opacity', 'filter', 'backdrop-filter', 'mix-blend-mode', 'clip-path', 'mask-image')
    if (c.backgroundImage !== 'none') add('background-size', 'background-position', 'background-repeat')
    for (const side of ['top', 'right', 'bottom', 'left']) if (parseFloat(c.getPropertyValue(`border-${side}-width`))) add(`border-${side}-width`, `border-${side}-style`, `border-${side}-color`)
    if (c.backgroundColor !== 'rgba(0, 0, 0, 0)' || c.backgroundImage !== 'none' || c.borderTopWidth !== '0px' || c.boxShadow !== 'none') add('border-radius')
    if (c.outlineStyle !== 'none' && parseFloat(c.outlineWidth)) add('outline-style', 'outline-width', 'outline-color', 'outline-offset')
    if (c.animationName !== 'none') add('animation-name', 'animation-duration', 'animation-play-state')
    // a turn, a skew or a flip; a move shows in the places below
    if (c.transform !== 'none') { const m = new DOMMatrix(c.transform); out.push('turn', ...[m.a, m.b, m.c, m.d].map((n) => n * 100)) }
    out.push(c.rotate || '', c.scale || '')
    if (text) { add('color', '-webkit-text-fill-color', 'font-family', 'font-size', 'font-weight', 'font-style', 'text-transform', 'text-shadow')
      if (c.textDecorationLine !== 'none') add('text-decoration-line', 'text-decoration-style', 'text-decoration-color') }
  }
  const walk = (e, at) => {
    const c = getComputedStyle(e), tag = e.tagName.toLowerCase(), flat = c.display === 'contents'
    if (tag === 'stop') { out.push(e.getAttribute('offset') || '', c.stopColor, c.stopOpacity); return }
    if (c.display === 'none' || c.opacity === '0') return
    const drawn = !flat && c.visibility === 'visible', place = (b) => out.push(b.left - at.left, b.top - at.top, b.width, b.height)
    const words = [...e.childNodes].filter((t) => t.nodeType === 3 && t.data.trim())
    if (drawn) {
      const field = /^(input|textarea|select)$/.test(tag)
      out.push('<' + tag + '>'); place(e.getBoundingClientRect()); paint(c, words.length > 0 || field)
      if (field) out.push(e.type === 'checkbox' || e.type === 'radio' ? String(e.checked) : e.value || e.placeholder || '')
      if (e.currentSrc) out.push(e.currentSrc)
      if (tag === 'canvas') try { out.push(e.toDataURL()) } catch (x) { /* a canvas the page may not read */ }
      if (tag === 'progress' || tag === 'meter') out.push(String(e.value))
      if (e.namespaceURI === 'http://www.w3.org/2000/svg') { for (const k of SHAPE) if (e.hasAttribute(k)) out.push(k + '=' + e.getAttribute(k))
        out.push(c.fill, c.fillOpacity); if (c.stroke !== 'none') out.push(c.stroke, c.strokeWidth, c.strokeDasharray, c.strokeDashoffset, c.strokeOpacity) }
      for (const which of ['::before', '::after']) { const q = getComputedStyle(e, which)
        if (q.display !== 'none' && !/^(none|normal)$/.test(q.content)) { out.push(which, q.content, q.width, q.height, q.left, q.top, q.transform); paint(q, q.content !== '""') } }
    }
    if (c.visibility === 'visible') for (const t of words) { out.push(t.data.replace(/\s+/g, ' ').trim()); if (flat) paint(c, true)
      const range = document.createRange(); range.selectNodeContents(t); place(range.getBoundingClientRect()) }
    if (tag === 'iframe') { let inner = null; try { inner = e.contentDocument && e.contentDocument.body } catch (x) { /* another origin */ }
      if (inner) walk(inner, { left: 0, top: 0 }); else out.push(e.src) }
    for (const k of [...(e.shadowRoot ? e.shadowRoot.children : []), ...e.children]) walk(k, at)
  }
  walk(stage, absolute ? { left: 0, top: 0 } : stage.getBoundingClientRect())
  return out
}
// the two ways of looking that were wrong, kept as controls: serialized markup with sizes, and places on the screen
const MARKUP = (st) => [[st, ...st.querySelectorAll('*')].slice(0, 600).map((e) => { const b = e.getBoundingClientRect(); return b.width.toFixed(1) + 'x' + b.height.toFixed(1) }).join() + st.outerHTML]
const ON_SCREEN = `(stage) => (${LOOK})(stage, true)`
const differ = (a, b) => a.length !== b.length || a.some((x, i) => typeof x === 'number' && typeof b[i] === 'number' ? Math.abs(x - b[i]) > 0.25 : x !== b[i])
const stress = async (p, look = LOOK) => {
  const frames = () => p.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, 0)))))
  // settled: every transition and finite animation at its end, an endless one held at its start
  const settle = async () => { await frames()
    await p.evaluate(() => { for (const a of document.getAnimations()) try { if (a.effect.getComputedTiming().endTime === Infinity) { a.pause(); a.currentTime = 0 } else a.finish() } catch (e) { /* cannot be finished */ } })
    await frames() }
  // the page back at its top, so a part held to the window (sticky, fixed) stands in one place
  const snap = () => p.evaluate(`(() => { const look = ${look}
    const root = document.querySelector('[data-explore]'), cur = Number(root.dataset.round || 1), out = {}
    window.scrollTo({ left: 0, top: 0, behavior: 'instant' })
    for (const s of root.querySelectorAll('section[data-variant]')) {
      const r = s.closest('[data-round]'); if (r && Number(r.dataset.round) < cur) continue
      out[s.dataset.variant] = look(s.querySelector('.stage') || s)
    }
    return out })()`)
  const ignores = () => p.evaluate(() => Object.fromEntries([...document.querySelectorAll('section[data-variant]')].map((s) => {
    const names = []; for (let e = s.closest('[data-fb-ignores]'); e; e = e.parentElement && e.parentElement.closest('[data-fb-ignores]')) names.push(...e.dataset.fbIgnores.split(/[\s,]+/))
    return [s.dataset.variant, names] })))
  const all = p.locator('[data-fb-control], [data-fb-control-group]')
  const controls = await all.evaluateAll((cs) => cs.map((c) => c.hasAttribute('data-fb-control-group')
    ? { name: c.dataset.fbControlGroup, group: [...c.querySelectorAll('button')].findIndex((b) => b.getAttribute('aria-pressed') === 'true'), n: c.querySelectorAll('button').length }
    : { name: c.dataset.fbControl || c.id, tag: c.tagName, type: c.type, min: c.min, max: c.max, value: c.value, checked: c.checked, options: c.tagName === 'SELECT' ? [...c.options].map((o) => o.value) : [] }))
  const skip = new Set(Object.entries(await ignores()).flatMap(([v, ns]) => ns.map((n) => v + ' ' + n)))
  const flagged = [], unstepped = []
  for (const [i, c] of controls.entries()) {
    const el = all.nth(i), steps = []
    if (c.group != null) { for (let k = 0; k < c.n; k++) steps.push(() => el.locator('button').nth(k).click()); if (c.group >= 0) steps.push(() => el.locator('button').nth(c.group).click()) }
    else if (c.tag === 'SELECT') { for (const o of c.options) steps.push(() => el.selectOption(o)); steps.push(() => el.selectOption(c.value)) }
    else if (c.type === 'checkbox') { steps.push(() => el.setChecked(!c.checked), () => el.setChecked(c.checked)) }
    else if (c.type === 'range' || (c.type === 'number' && c.min && c.max)) { for (const v of [c.min || '0', c.max || '100', c.value]) steps.push(() => el.fill(v)) }
    else { unstepped.push(c.name); continue }
    const seen = {}
    for (const step of steps) { await step(); await settle(); for (const [v, now] of Object.entries(await snap())) { const was = (seen[v] ||= { first: now, changed: false }); was.changed ||= differ(was.first, now) } }
    for (const [v, was] of Object.entries(seen)) if (!was.changed && !skip.has(v + ' ' + c.name)) flagged.push(`${v} ignores ${c.name}`)
  }
  return { flagged: flagged.sort(), unstepped }
}
// Issue #307: two reviews on one origin. A page of one variant under the title "Review"; `name` labels the variant,
// `round` and `extra` (more markup in its stage) make a later round or a revised variant under the same id.
const REVIEW = ({ name, round = 1, extra = '', attrs = '' }) => `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Review</title><style>/*@feedback.css*/</style></head><body>
<main data-explore data-question="Which one?" data-round="${round}" data-aspects="Clear,Calm"${attrs}><section data-variant="a"><h2>${name}</h2><div class="stage"><b>${name}</b>${extra}</div></section></main>
<script>/*@feedback.js*/</script></body></html>`
const SITE = 'http://review.test/'
// state of one variant as the reader sees it: the checked verdict, the Notes field, and the JSON's entry
const seen = async (p) => ({ radio: await p.evaluate(() => document.querySelector('input[name="fb-a-verdict"]:checked')?.value || null),
  text: await p.locator('section[data-variant="a"] textarea').inputValue(), json: (await json(p)).variants[0], held: await p.locator('.fb-held').count() })
const clear = async (p) => { await p.locator('.fb-clear').click(); await p.locator('.fb-clear').click() }
const pursue = async (p, note) => { await verdict(p, 'a', 'pursue'); await p.locator('section[data-variant="a"] textarea').fill(note) }
// Issue #410: A is styled by the variant scope the UI recipe recommends and by tokens its section inherits, B by a class
// on its own stage. The "tall" control changes a token on A's section only.
const SCOPED = `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Scoped</title><style>
.btn { height: 32px; padding: 0 12px; border: 0; font: inherit; color: white }
[data-variant="a"] .btn, .app .btn { height: var(--h, 48px); background: blue }
.theme { --round: 7px; color: rgb(250, 250, 250); background: rgb(20, 20, 20); font: 20px/1.5 Georgia; letter-spacing: 1px } .theme .stage { padding: 0 } .note { font-size: 30px; border-radius: var(--round, 0px) }
/*@feedback.css*/</style></head><body>
<main data-explore data-round="1" data-question="Which?"><label for="tall">Tall</label><input id="tall" type="checkbox" data-fb-control="tall">
<div class="theme"><section data-variant="a"><h2>A</h2><div class="stage"><button class="btn">Copy</button><p class="note">Note</p></div></section></div>
<section data-variant="b"><h2>B</h2><div class="stage app"><button class="btn">Copy</button><p class="note">Note</p></div></section></main>
<script>document.getElementById('tall').addEventListener('input', (e) => { const s = document.querySelector('section[data-variant="a"]').style; if (e.target.checked) s.setProperty('--h', '60px'); else s.removeProperty('--h') })
/*@feedback.js*/</script></body></html>`
const scopedLook = (p) => p.evaluate(() => { const pick = (e, ps) => { const c = getComputedStyle(e); return ps.map((x) => c[x]).join(' ') }
  const ground = (e) => { const c = getComputedStyle(e).backgroundColor; return c !== 'rgba(0, 0, 0, 0)' || !e.parentElement ? c : ground(e.parentElement) }
  return Object.fromEntries([...document.querySelectorAll('.stage')].map((st) => [st.classList.contains('app') ? 'b' : 'a',
    pick(st.querySelector('.btn'), ['height', 'backgroundColor']) + ' | ' + pick(st.querySelector('.note'), ['fontFamily', 'lineHeight', 'letterSpacing', 'borderTopLeftRadius', 'color'])
      + (st.classList.contains('app') ? '' : ' on ' + ground(st))])) })
// Issue #411: `theme` toggles a class on the container. `css` is the page's CSS for it, `variants` maps an id to its
// button's attributes, `on` is more for the handler to do; `attrs` goes on the container and `more` after the variants.
const THEME = ({ css, variants, on = '', attrs = '', more = '', own = {} }) => `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Theme</title><style>.btn { color: white; background: navy }
${css}
/*@feedback.css*/</style></head><body><main data-explore data-round="2" data-question="Which?"${attrs}>
<input type="checkbox" data-fb-control="theme" oninput="const on = this.checked, main = this.parentNode; main.classList.toggle('dark', on);${on}">
${Object.entries(variants).map(([id, a]) => `<section data-variant="${id}"${own[id] || ''}><h2>${id}</h2><div class="stage"><button class="btn" ${a}>Copy</button></div></section>`).join('\n')}${more}</main>
<script>/*@feedback.js*/</script></body></html>`
const ISSUE_411 = { css: '.dark #one { color: orange; transform: translateX(24px) }', variants: { a: 'id="one"', b: 'id="two"' }, on: "document.querySelector('#two').dataset.theme = on" }
// Issue #418: guide holds A, B and M, app holds C, both picking one; X and Y are a moment whose wrapper allows several.
const LOCKUPS = ({ rev = 1, verdicts = '' } = {}) => { const sec = (id, m, rv = 1) => `<section data-variant="${id}" data-moment="${m}" data-revision="${rv}"><h2>${id.toUpperCase()}</h2><div class="stage">${id}</div></section>`
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Lockups</title><style>/*@feedback.css*/</style></head><body>
<main data-explore data-exploration="lockups" data-round="1" data-question="Which lockup?" data-aspects="Layout,Color" data-pick="one"${verdicts}>${sec('a', 'guide', rev)}${sec('b', 'guide')}${sec('m', 'guide')}${sec('c', 'app')}<div data-pick="many">${sec('x', 'free')}${sec('y', 'free')}</div></main>
<script>/*@feedback.js*/</script></body></html>` }
// every verdict as the page's radios, the JSON and (with Compare opened on each moment) the cards show it
const votes = async (p) => { const ids = ['a', 'b', 'm', 'c', 'x', 'y'], j = by(await json(p))
  const radios = await p.evaluate((is) => is.map((i) => document.querySelector(`input[name="fb-${i}-verdict"]:checked`)?.value || null), ids)
  const cards = {}
  await p.locator('.fb-cmp-open').click()
  for (const m of ['guide', 'app', 'free']) { await p.locator('.fb-cmp-moment').selectOption(m)
    Object.assign(cards, await p.evaluate((is) => Object.fromEntries(is.filter((i) => document.querySelector(`input[name="cmp-${i}-verdict"]`).closest('.fb-cmp-card').getClientRects().length)
      .map((i) => [i, document.querySelector(`input[name="cmp-${i}-verdict"]:checked`)?.value || null])), ids)) }
  await p.keyboard.press('Escape'); await until(p, () => !document.querySelector('.fb-cmp-hold'))
  return { json: ids.map((i) => j[i].verdict), radios, cards: ids.map((i) => cards[i]), all: j } }
const agree = (v, want) => eq(v.json, want) && eq(v.radios, want) && eq(v.cards, want)
// the issue's sequence up to the held answer: A and C win, M takes the middle verdict, both free variants win, A is
// revised, B wins. FIRST, MID and LAST are the page's verdict keys.
const heldSequence = async (p, site, [first, mid], verdicts) => {
  site.put('lockups.html', LOCKUPS({ verdicts })); await p.goto(SITE + 'lockups.html')
  for (const [id, v] of [['m', mid], ['a', first], ['c', first], ['x', first], ['y', first]]) await verdict(p, id, v)
  await p.locator('section[data-variant="a"] textarea').fill('A note'); await p.locator('#fb-a-works-layout').click()
  await p.locator('section[data-variant="b"] textarea').fill('B note'); await p.locator('#fb-b-doesnt-color').click()
  site.put('lockups.html', LOCKUPS({ verdicts, rev: 2 })); await p.reload(); await verdict(p, 'b', first) }
const applied = async (p, site, keys, verdicts) => { const [first, mid, last] = keys, want = [first, last, mid, first, first, first]
  await heldSequence(p, site, keys, verdicts); await p.locator('.fb-held-apply').click()
  const now = await votes(p); await p.reload(); const later = await votes(p)
  const kept = ({ all: { a, b } }) => a.revision === '2' && b.revision === '1' && a.note === 'A note' && eq(a.works, ['Layout']) && b.note === 'B note' && eq(b.doesnt, ['Color'])
  return agree(now, want) && agree(later, want) && kept(now) && kept(later) && await p.locator('.fb-held').count() === 0 }
const BYPASS = (s) => edit(s, 'judge(s, judged(e)); // Apply', 'state.variants[id].verdict = e.verdict || null;')
const HARDCODE = (s) => edit(s, ".dataset.size = size", ".dataset.size = sec.dataset.variant === 't-b' ? 'Medium' : size")
const OWN = (s) => s.replace('data-round="2"', 'data-round="2" data-verdicts="keep:Keep,revert:Go back"')
// as built (issue #115): unwrap the fixture's templates; LEAK makes the page's helper the bare class, UNMARKED drops the bundle's mark
const BUILT = (s) => edit(s, '<template data-built-fixture>', '').replaceAll('<template data-built-fixture>', '').replaceAll('</template>', '')
const LEAK = (s) => edit(BUILT(s), '[data-variant="t-a"] .icon {', '.icon {')
const UNMARKED = (s) => edit(BUILT(s), '<style data-fb-system>', '<style>')
const builtCheck = (p, want, text) => p.waitForFunction(([w, t]) => { const e = document.querySelector('section[data-variant="t-b"] [data-fb-built]'), n = document.querySelector('section[data-variant="t-b"] .fb-built-check')
  return !!e && e.dataset.fbBuiltCheck === w && (t ? !!n && n.getClientRects().length > 0 && n.textContent.includes(t) : !n && Number(e.dataset.fbBuiltMeasured) > 0) }, [want, text], { timeout: 2000 }).then(() => true, () => false)

// Issue #605: a page with a Width select to mirror, one long option in it, and a select of the variant's own in a stage.
const SELECTS = (s) => edit(edit(s, '<div class="control">', '<label for="device">Width</label><select id="device" data-fb-control="device"><option>390 px</option><option>768 px</option><option>A very long preview width, longer than a narrow header has room for</option></select><div class="control">'),
  '<span class="ink">A</span></div>', '<span class="ink">A</span><select class="own"><option>One</option></select></div>')
const LONG = 'A very long preview width, longer than a narrow header has room for'
// each header select as drawn: its box, its caret's place from the trailing edge, and whether a press on the caret reaches it
const carets = (p, dir, inset) => p.evaluate(([dir, inset]) => {
  const head = document.querySelector('.fb-cmp-head'); head.dir = dir
  if (inset) head.style.setProperty('--fb-caret-inset', inset + 'px'); else head.style.removeProperty('--fb-caret-inset')
  return { fits: head.scrollWidth <= head.clientWidth && document.querySelector('dialog.fb-cmp').scrollWidth <= document.querySelector('dialog.fb-cmp').clientWidth,
    rows: new Set([...head.querySelectorAll('select')].map((s) => s.getBoundingClientRect().top)).size,
    selects: [...head.querySelectorAll('select')].map((s) => {
      const i = s.nextElementSibling, c = getComputedStyle(s), a = s.getBoundingClientRect(), b = i ? i.getBoundingClientRect() : a, x = b.x + b.width / 2, y = b.y + b.height / 2
      return { height: a.height, slot: b.width, top: b.top - a.top, centre: Math.round((dir === 'rtl' ? x - a.left : a.right - x) * 10) / 10,
        start: parseFloat(c.paddingInlineStart), end: parseFloat(c.paddingInlineEnd), radius: c.borderTopLeftRadius, type: c.fontSize, hit: document.elementFromPoint(x, y) === s, labelled: s.labels.length === 1, hidden: !!i && i.getAttribute('aria-hidden') === 'true' }
    }) }
}, [dir, inset])
const caretsAt = (r, inset) => r.fits && r.selects.length === 4 && r.selects.every((s) => s.height === 28 && s.slot === 18 && s.top === 5 && s.centre === inset + 9 && s.start === 10 && s.end === inset + 23)

// Issue #649: a "Device" select the page hides (`how` is its attribute) between the page's visible Width and Zoom selects.
const HIDDEN = (how) => (s) => edit(SELECTS(s), '<div class="control">', `<label for="kind">Device</label><select id="kind" data-fb-control="kind" ${how}><option>Phone</option><option>Tablet</option></select><label for="zoom">Zoom</label><select id="zoom" data-fb-control="zoom"><option>100%</option></select><div class="control">`)
const HOWS = ['hidden', 'style="display:none"']
const hide = (p, how, off) => p.evaluate(([how, off]) => { const s = document.querySelector('#kind'); if (how === 'hidden') s.hidden = off; else s.style.display = off ? 'none' : '' }, [how, off])
const shut = async (p) => { await p.keyboard.press('Escape'); await until(p, () => !document.querySelector('dialog.fb-cmp').open && !document.querySelector('.fb-cmp-hold')) }
// The Device mirrors in the header: how many, the boxes each draws (its text included), how far the other header parts
// move when they are taken out of the page for a moment, and the one mirror's own measures.
const mirrors = (p) => p.evaluate(() => {
  const tools = document.querySelector('.fb-cmp-tools'), all = [...tools.querySelectorAll('.fb-cmp-controls > label')].filter((l) => l.textContent.startsWith('Device '))
  const boxes = (e) => { const r = document.createRange(); r.selectNodeContents(e); return [e, ...e.querySelectorAll('*')].reduce((n, x) => n + x.getClientRects().length, 0) + r.getClientRects().length }
  const rest = [...tools.querySelectorAll('*')].filter((e) => !e.matches('.fb-cmp-controls') && !all.some((l) => l.contains(e)))
  const places = () => [tools, ...rest].map((e) => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.width, b.height].join() })
  const before = places(), next = all.map((l) => l.nextSibling), parent = all[0] && all[0].parentNode
  const drawn = all.reduce((n, l) => n + boxes(l), 0)
  all.forEach((l) => l.remove()); const after = places(); all.forEach((l, i) => parent.insertBefore(l, next[i]))
  const s = all[0] && all[0].querySelector('select'), svg = s && s.nextElementSibling, a = s && s.getBoundingClientRect(), b = svg && svg.getBoundingClientRect()
  return { count: all.length, drawn, moved: before.filter((x, i) => x !== after[i]).length, selects: all[0] ? all[0].querySelectorAll('select').length : 0, carets: all[0] ? all[0].querySelectorAll('svg').length : 0,
    labelled: !!s && s.labels.length === 1 && s.labels[0] === all[0], value: s && s.value, height: a && a.height, centre: b && a.right - b.left - b.width / 2, end: s && getComputedStyle(s).paddingInlineEnd }
})
// the mirror as it was before #649: the copy keeps what it was cloned with, and its label always shows
const UNSYNCED = (s) => edit(s, 'const sync = () => {', 'const sync = () => { return;')
const gone = (m) => m.count === 1 && m.drawn === 0 && m.moved === 0
const whole = (m, value) => m.count === 1 && m.drawn > 0 && m.selects === 1 && m.carets === 1 && m.labelled && m.value === value && m.height === 28 && m.centre === 14 && m.end === '28px'
// the labels of the header selects the keyboard reaches, from Verdict on
const tabbed = async (p) => { await p.locator('.fb-cmp-verdict').focus(); const names = []
  for (let i = 0; i < 8; i++) { await p.keyboard.press('Tab'); names.push(await p.evaluate(() => { const e = document.activeElement; return e.matches('.fb-cmp-controls select') ? e.labels[0].firstChild.data.trim() : null })) }
  return names.filter(Boolean) }
// hidden at load, shown and reopened, then hidden and shown again with Compare open, then hidden and reopened
const cycle = (how) => async (p, errors) => { const open = () => p.locator('.fb-cmp-open').click(), copy = p.locator('dialog.fb-cmp').getByLabel('Device', { exact: false }).and(p.locator('select'))
  await p.evaluate(() => { window.heard = []; for (const t of ['input', 'change']) document.querySelector('#kind').addEventListener(t, (e) => window.heard.push(t + ' ' + e.target.value)) })
  await open(); const first = await mirrors(p); await shut(p)
  await hide(p, how, false); await open(); const shown = await mirrors(p); if (!whole(shown, 'Phone')) return false
  await copy.selectOption('Tablet', { timeout: 2000 })
  const heard = await p.evaluate(() => window.heard.splice(0)), page = await p.locator('#kind').inputValue(), out = (await json(p)).controls.kind
  await hide(p, how, true); const live = await mirrors(p)
  await hide(p, how, false); const again = await mirrors(p)
  await p.evaluate(() => { const s = document.querySelector('#kind'); s.value = 'Phone'; s.dispatchEvent(new Event('input', { bubbles: true })) }); const pulled = await mirrors(p)
  await shut(p); await hide(p, how, true); await open(); const last = await mirrors(p); await shut(p)
  await hide(p, how, false); await open(); const end = await mirrors(p)
  return errors.length === 0 && gone(first) && eq(heard, ['input Tablet', 'change Tablet']) && page === 'Tablet' && out === 'Tablet'
    && gone(live) && whole(again, 'Tablet') && whole(pulled, 'Phone') && gone(last) && whole(end, 'Phone') }

// Issue #653: the same for a range, a number, a checkbox, a select inside a wrapper and a button group, each hidden
// by `how`: an attribute, an inline style, or a class (display: none, or visibility: hidden).
const KINDS = (how) => (s) => edit(edit(s, '</style>', '.gone{display:none}.unseen{visibility:hidden}</style>'), '<div class="control">', `<label for="amp">Amp</label><input id="amp" type="range" min="0" max="10" value="5" data-fb-control="amp" ${how}><label for="num">Num</label><input id="num" type="number" value="1" data-fb-control="num" ${how}><label for="chk">Chk</label><input id="chk" type="checkbox" data-fb-control="chk" ${how}><div id="box" ${how}><label for="inner">Inner</label><select id="inner" data-fb-control="inner"><option>One</option><option>Two</option></select></div><div id="grp" data-fb-control-group="mode" ${how}><button type="button" aria-pressed="true">Day</button><button type="button" aria-pressed="false">Night</button></div><div class="control">`)
const WAYS = ['hidden', 'style="display:none"', 'class="gone"', 'class="unseen"']
const flip = (p, how, off) => p.evaluate(([how, off]) => { for (const e of document.querySelectorAll('#amp, #num, #chk, #box, #grp')) {
  if (how === 'hidden') e.hidden = off; else if (how.startsWith('style')) e.style.display = off ? 'none' : ''; else e.classList.toggle(how.slice(7, -1), off) } }, [how, off])
const FIVE = ['Amp', 'Num', 'Chk', 'Inner', 'mode']
// the five copies in the header: their names, the boxes they draw, how far the rest of the header moves without them
const copies = (p) => p.evaluate((five) => {
  const tools = document.querySelector('.fb-cmp-tools'), host = tools.querySelector('.fb-cmp-controls')
  const name = (e) => e.getAttribute('aria-label') || e.firstChild.textContent.trim()
  const all = [...host.children].filter((e) => five.includes(name(e)))
  const rest = [...tools.querySelectorAll('*')].filter((e) => e !== host && !all.some((l) => l.contains(e)))
  const places = () => [tools, ...rest].map((e) => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.width, b.height].join() })
  const boxes = (e) => { const r = document.createRange(); r.selectNodeContents(e); return [e, ...e.querySelectorAll('*')].reduce((n, x) => n + x.getClientRects().length, 0) + r.getClientRects().length }
  const before = places(), drawn = all.reduce((n, l) => n + boxes(l), 0), each = all.map((l) => l.getClientRects().length > 0), next = all.map((l) => l.nextSibling)
  all.forEach((l) => l.remove()); const after = places()
  for (let i = all.length - 1; i >= 0; i--) host.insertBefore(all[i], next[i])
  const value = (l) => { const f = l.querySelector('input, select'); return f ? (f.type === 'checkbox' ? f.checked : f.value) : l.querySelector('[aria-pressed="true"]')?.textContent }
  return { names: all.map(name), drawn, each, moved: before.filter((x, i) => x !== after[i]).length, values: all.map(value) }
}, FIVE)
const nothing = (m) => eq(m.names, FIVE) && m.drawn === 0 && m.moved === 0
const each = (m, values) => eq(m.names, FIVE) && m.each.every(Boolean) && eq(m.values, values)
// which of the five the keyboard reaches, from Verdict on (WebKit tabs to every control with Alt held)
const reached = async (p) => { const key = p.context().browser().browserType().name() === 'webkit' ? 'Alt+Tab' : 'Tab', names = []
  await p.locator('.fb-cmp-verdict').focus()
  for (let i = 0; i < 12; i++) { await p.keyboard.press(key); names.push(await p.evaluate(() => { const w = document.activeElement.closest('.fb-cmp-controls > *'); return w && (w.getAttribute('aria-label') || w.firstChild.textContent.trim()) })) }
  return FIVE.filter((x) => names.includes(x)) }
const unseen = (how) => async (p, errors) => { const open = () => p.locator('.fb-cmp-open').click()
  for (const width of [1500, 390]) { await p.setViewportSize({ width, height: 900 }); await open()
    const m = await copies(p), stops = await reached(p); await shut(p); if (!nothing(m) || stops.length) return false }
  // the same measures see all five once the page shows them
  await flip(p, how, false); await open(); const m = await copies(p), stops = await reached(p)
  return errors.length === 0 && eq(m.names, FIVE) && m.each.every(Boolean) && m.moved > 0 && eq(stops, FIVE) }
// hidden at load; shown and reopened; each copy used once; hidden and shown with Compare open, then across reopening
const worked = (how) => async (p, errors) => { const open = () => p.locator('.fb-cmp-open').click(), d = p.locator('dialog.fb-cmp')
  await p.evaluate(() => { window.heard = []
    for (const c of document.querySelectorAll('#amp, #num, #chk, #inner')) for (const t of ['input', 'change']) c.addEventListener(t, () => window.heard.push(`${t} ${c.id} ${c.type === 'checkbox' ? c.checked : c.value}`))
    const bs = document.querySelectorAll('#grp button'); bs.forEach((b) => b.addEventListener('click', () => { window.heard.push('click ' + b.textContent); bs.forEach((x) => x.setAttribute('aria-pressed', String(x === b))) })) })
  await open(); if (!nothing(await copies(p))) return false; await shut(p)
  await flip(p, how, false); await open(); if (!each(await copies(p), ['5', '1', false, 'One', 'Day'])) return false
  const copy = (name, sel) => d.locator('.fb-cmp-controls > label', { hasText: new RegExp('^' + name) }).locator(sel), at = { timeout: 2000 }
  await copy('Amp', 'input').fill('7', at); await copy('Num', 'input').fill('4', at); await copy('Chk', 'input').check(at); await copy('Inner', 'select').selectOption('Two', at)
  await d.locator('.fb-cmp-group[aria-label="mode"] button', { hasText: 'Night' }).click(at)
  // the module reads a group a task after its click
  if (!await until(p, () => JSON.parse(document.querySelector('.fb-json textarea').value).controls.mode === 'Night')) return false
  const heard = await p.evaluate(() => window.heard), out = (await json(p)).controls
  if (!eq(heard, ['input amp 7', 'change amp 7', 'input num 4', 'change num 4', 'input chk true', 'change chk true', 'input inner Two', 'change inner Two', 'click Night'])) return false
  if (!eq(['amp', 'num', 'chk', 'inner', 'mode'].map((k) => out[k]), ['7', '4', true, 'Two', 'Night'])) return false
  const set = ['7', '4', true, 'Two', 'Night']
  await flip(p, how, true); if (!nothing(await copies(p))) return false
  await flip(p, how, false); if (!each(await copies(p), set)) return false
  await shut(p); await flip(p, how, true); await open(); if (!nothing(await copies(p))) return false; await shut(p)
  await flip(p, how, false); await open(); if (!each(await copies(p), set)) return false
  // one hidden button takes its copy only
  await p.evaluate(() => { document.querySelector('#grp button').hidden = true })
  const day = await d.locator('.fb-cmp-group[aria-label="mode"] button', { hasText: 'Day' }).isVisible(), night = await d.locator('.fb-cmp-group[aria-label="mode"] button', { hasText: 'Night' }).isVisible()
  return errors.length === 0 && !day && night }
// a shared control inside a stage: hidden by its place in the page, never by the card that holds the stage
const STAGED = (s) => edit(s, '<span class="ink">A</span></div>', '<span class="ink">A</span><label for="own">Own</label><input id="own" type="checkbox" data-fb-control="own"></div>')
const staged = async (p, errors) => { await p.locator('.fb-cmp-open').click()
  const own = () => p.evaluate(() => { const l = [...document.querySelectorAll('.fb-cmp-controls > label')].filter((x) => x.textContent.startsWith('Own')); return l.length === 1 && l[0].getClientRects().length > 0 })
  const card = (off) => p.evaluate((o) => { document.querySelector('.fb-cmp-card[aria-label="Meter A"]').hidden = o }, off)
  const wrapper = (off) => p.evaluate((o) => { document.querySelector('section[data-variant="m-a"]').parentElement.hidden = o }, off)
  const first = await own(); await card(true); const carded = await own(); await card(false)
  await wrapper(true); const paged = await own(); await wrapper(false); const back = await own()
  return errors.length === 0 && first && carded && !paged && back }

// name, what the control removes, and fn(page, errors) -> true when the behaviour is there
const CHECKS = [
  { name: 'Compare selects (issue #605): 28px high, text at 10px, caret centre and end padding move together with one inset, level with Fit to width',
    page: SELECTS, control: { css: (s) => edit(s, 'padding-inline-end: calc(var(--fb-caret-inset, var(--fb-inset)) + var(--fb-slot) + var(--fb-inset))', 'padding-inline-end: 28px') },
    fn: async (p) => { await p.setViewportSize({ width: 1500, height: 900 }); await p.locator('.fb-cmp-open').click()
      const at5 = await carets(p, 'ltr'), at8 = await carets(p, 'ltr', 8)
      const level = await p.evaluate(() => { const b = document.querySelector('.fb-cmp-fit'), c = getComputedStyle(b), r = b.getBoundingClientRect(), v = document.querySelector('.fb-cmp-verdict').getBoundingClientRect()
        return r.height === 28 && r.top === v.top && c.paddingInlineStart === '10px' && c.paddingInlineEnd === '10px' })
      return caretsAt(at5, 5) && caretsAt(at8, 8) && level && at5.selects.every((s) => s.radius === '8px' && s.type === '13px') } },
  { name: 'Compare selects: at 390px short and long values clear the caret in both directions, and the header wraps without overflow',
    page: SELECTS, control: { css: (s) => edit(s, 'inset-inline-end: var(--fb-caret-inset, var(--fb-inset))', 'right: var(--fb-caret-inset, var(--fb-inset))') },
    fn: async (p) => { await p.setViewportSize({ width: 390, height: 844 }); await p.locator('.fb-cmp-open').click()
      for (const value of ['390 px', LONG]) { await p.locator('.fb-cmp-controls select').selectOption(value)
        for (const dir of ['ltr', 'rtl']) for (const inset of [5, 8]) { const r = await carets(p, dir, inset); if (!caretsAt(r, inset) || r.rows < 2) return false } }
      return true } },
  { name: 'Compare selects: the caret passes presses to its labelled select; focus, disabled, filters, the mirrored value, Escape and one forced-colours indicator hold',
    page: SELECTS, control: { css: (s) => edit(s, 'position: absolute; pointer-events: none;', 'position: absolute; pointer-events: auto;') },
    fn: async (p, errors) => { await p.locator('.fb-cmp-open').focus(); await p.keyboard.press('Enter')
      const d = p.locator('dialog.fb-cmp'), width = d.getByLabel('Width').and(d.locator('select')), r = await carets(p, 'ltr')
      if (!r.selects.every((s) => s.hit && s.labelled && s.hidden)) return false
      await width.selectOption('768 px')
      const mirrored = await p.locator('#device').inputValue() === '768 px'
      await d.locator('.fb-cmp-round').selectOption('1'); await d.locator('.fb-cmp-moment').selectOption('tally')
      const filtered = await p.evaluate(() => [...document.querySelectorAll('.fb-cmp-card:not([hidden])')].map((c) => c.getAttribute('aria-label')))
      await width.focus()
      const ring = await width.evaluate((s) => s === document.activeElement && getComputedStyle(s).outlineStyle === 'solid')
      await width.evaluate((s) => { s.disabled = true })
      const off = await width.isDisabled() && await width.evaluate((s) => getComputedStyle(s.nextElementSibling).opacity) === '0.5'
      await width.evaluate((s) => { s.disabled = false })
      const looks = () => width.evaluate((s) => [getComputedStyle(s).appearance, getComputedStyle(s.nextElementSibling).display !== 'none', matchMedia('(forced-colors: active)').matches])
      const [look, caret] = await looks(); await p.emulateMedia({ forcedColors: 'active' }); const [flook, fcaret, forced] = await looks()
      await p.keyboard.press('Escape')
      const back = await until(p, () => !document.querySelector('dialog.fb-cmp').open && document.activeElement === document.querySelector('.fb-cmp-open'))
      return errors.length === 0 && mirrored && eq(filtered, ['Old A']) && ring && off && look === 'none' && caret && (!forced || (flook !== 'none' && !fcaret)) && back && (await json(p)).controls.device === '768 px' } },
  { name: 'Compare selects: the page’s own select and one inside a variant keep the browser’s look and place, and opening Compare leaves the JSON alone',
    page: SELECTS, control: { js: (s) => edit(s, "dlg.querySelectorAll('.fb-cmp-tools select')", "document.querySelectorAll('select')") },
    fn: async (p) => { const answers = async () => { const { capturedAt, ...j } = await json(p); return j }, before = await answers()
      const own = () => p.evaluate(() => { const look = (s) => { const c = getComputedStyle(s); return [c.appearance, c.paddingInlineStart, c.paddingInlineEnd, c.height].join() }
        const plain = document.body.appendChild(document.createElement('select')), device = document.querySelector('#device'), mine = document.querySelector('select.own')
        plain.innerHTML = '<option>One</option>'; const want = look(plain); plain.remove()
        return look(device) === want && look(mine) === want && device.parentNode.tagName === 'MAIN' && mine.parentNode.className === 'stage' && !document.querySelector('main .fb-cmp-select, .fb-cmp-body .fb-cmp-select') })
      const page = await own(); await p.locator('.fb-cmp-open').click(); const open = await own()
      const drawn = await p.locator('.fb-cmp-tools .fb-cmp-select').count()
      await p.keyboard.press('Escape'); await until(p, () => !document.querySelector('.fb-cmp-hold'))
      return page && open && drawn === 4 && await own() && eq(before, await answers()) } },
  { name: 'Compare selects: a visible one keeps its caret in its slot',
    page: SELECTS, control: { js: (s) => edit(s, 'sel.replaceWith(box); box.prepend(sel);', "sel.replaceWith(box); box.prepend(sel); box.querySelector('svg').remove();") },
    fn: async (p) => { await p.locator('.fb-cmp-open').click(); return caretsAt(await carets(p, 'ltr'), 5) } },
  ...HOWS.flatMap((how) => [
    { name: `Compare selects (issue #649): one the page hides with ${how} leaves no label, slot, caret, gap or tab stop, wide or at 390px`,
      page: HIDDEN(how), control: { js: UNSYNCED },
      fn: async (p, errors) => { for (const width of [1500, 390]) { await p.setViewportSize({ width, height: 900 }); await p.locator('.fb-cmp-open').click()
          const m = await mirrors(p), stops = await tabbed(p); await shut(p); if (!gone(m) || !eq(stops, ['Width', 'Zoom'])) return false }
        return errors.length === 0 } },
    { name: `Compare selects: shown and hidden again with ${how}, open or reopened, it is one labelled select with one caret that updates the page once`,
      page: HIDDEN(how), control: { js: (s) => edit(s, 'veil(wrap, off(c));', 'if (off(c)) veil(wrap, true);') }, fn: cycle(how) },
    { name: `Compare selects: the same with ${how}, against a second listener on the copy`,
      page: HIDDEN(how), control: { js: (s) => edit(s, "k.addEventListener('input', () => drive(", "k.addEventListener('input', () => c.dispatchEvent(new Event('input', { bubbles: true }))); k.addEventListener('input', () => drive(") }, fn: cycle(how) },
    { name: `Compare selects: the same with ${how}, against a mirror that is not told while Compare is open`,
      page: HIDDEN(how), control: { js: (s) => edit(s, 'watch.observe(', 'void (') }, fn: cycle(how) },
  ]),
  ...WAYS.flatMap((how) => [
    { name: `Compare controls (issue #653): a range, number, checkbox, wrapped select and button group hidden with ${how} leave no box, spacing or tab stop`,
      page: KINDS(how), control: { js: (s) => edit(s, 'const off = (el) => {', 'const off = (el) => { return false;') }, fn: unseen(how) },
    { name: `Compare controls: shown, used and hidden again with ${how}, open or reopened, each is one working copy that updates the page once`,
      page: KINDS(how), control: { js: (s) => edit(s, 'watch.observe(', 'void (') }, fn: worked(how) },
    { name: `Compare controls: the same with ${how}, against a second listener on each copy and a second press of a group button`,
      page: KINDS(how), control: { js: (s) => edit(edit(s, "k.addEventListener('input', () => drive(", "k.addEventListener('input', () => c.dispatchEvent(new Event('input', { bubbles: true }))); k.addEventListener('input', () => drive("), 'drive(() => b.click())', 'drive(() => { b.click(); b.click(); })') }, fn: worked(how) },
  ]),
  { name: 'Compare controls: one inside a stage follows its place in the page, not the card that holds its stage',
    page: STAGED, control: { js: (s) => edit(s, 'c ? c.hold.parentElement : e.parentElement', 'e.parentElement') }, fn: staged },
  { name: 'two reviews titled alike on one origin (issue #307): neither shows or exports the other’s draft, and clearing one keeps the other',
    control: { js: (s) => edit(s, "const KEY = 'explore-variants:' + ID + ':' + ROUND;", 'const KEY = OLD_KEY;') },
    fn: async (p, errors, site) => {
      site.put('panel.html', REVIEW({ name: 'Panel' })); site.put('toolbar.html', REVIEW({ name: 'Toolbar' }))
      await p.goto(SITE + 'panel.html'); await pursue(p, 'Keep the blue panel'); await p.reload()
      const panel = await seen(p)
      const t = await site.ctx.newPage(); await t.goto(SITE + 'toolbar.html')
      const toolbar = await seen(t), ids = [(await json(p)).explorationId, (await json(t)).explorationId]
      await verdict(t, 'a', 'drop'); await clear(t); await t.reload()
      const cleared = await seen(t); await p.reload(); const kept = await seen(p)
      const fine = (x, v, n) => x.radio === v && x.text === n && x.json.verdict === v && x.json.note === n && x.held === 0
      return errors.length === 0 && fine(panel, 'pursue', 'Keep the blue panel') && panel.json.name === 'Panel'
        && fine(toolbar, null, '') && toolbar.json.name === 'Toolbar' && fine(cleared, null, '') && fine(kept, 'pursue', 'Keep the blue panel')
        && !!ids[0] && !!ids[1] && ids[0] !== ids[1] && typeof panel.json.revision === 'string' && panel.json.revision.length > 0 } },
  { name: 'an unchanged exploration restores its draft, and each round keeps its own',
    control: { js: (s) => edit(s, "const KEY = 'explore-variants:' + ID + ':' + ROUND;", "const KEY = 'explore-variants:' + ID;") },
    fn: async (p, errors, site) => {
      site.put('panel.html', REVIEW({ name: 'Panel' })); await p.goto(SITE + 'panel.html'); await pursue(p, 'Round one note'); await p.reload()
      const one = await seen(p)
      site.put('panel.html', REVIEW({ name: 'Panel', round: 2 })); await p.reload(); const two = await seen(p)
      site.put('panel.html', REVIEW({ name: 'Panel' })); await p.reload(); const back = await seen(p)
      return one.radio === 'pursue' && one.text === 'Round one note' && two.radio === null && two.text === '' && two.json.verdict === null && two.held === 0
        && back.radio === 'pursue' && back.json.note === 'Round one note' && back.held === 0 } },
  { name: 'a revised variant under a reused id: its saved answer is held and shown, applied only on Apply, dropped on Discard',
    control: { js: (s) => edit(s, 'if (e && (e.revision !== revOf[id] || gone(e, id).length))', 'if (false)') },
    fn: async (p, errors, site) => {
      const at = ' data-exploration="review-panel"'
      site.put('panel.html', REVIEW({ name: 'Panel', attrs: at })); await p.goto(SITE + 'panel.html'); await pursue(p, 'Keep the blue panel'); await p.reload()
      const same = await seen(p), sid = (await json(p)).explorationId
      site.put('panel.html', REVIEW({ name: 'Panel', attrs: at, extra: '<i>now with a border</i>' })); await p.reload()
      const revised = await seen(p), told = await p.locator('section[data-variant="a"] .fb-held').textContent()
      await p.locator('.fb-held-apply').click(); const applied = await seen(p); await p.reload(); const kept = await seen(p)
      site.put('panel.html', REVIEW({ name: 'Panel', attrs: at, extra: '<i>and a shadow</i>' })); await p.reload(); const again = await seen(p)
      await p.locator('.fb-held-discard').click(); await p.reload(); const dropped = await seen(p)
      return errors.length === 0 && same.radio === 'pursue' && same.held === 0 && sid === 'review-panel'
        && revised.radio === null && revised.text === '' && revised.json.verdict === null && revised.held === 1 && /Pursue/.test(told) && /Keep the blue panel/.test(told)
        && revised.json.revision !== same.json.revision
        && applied.radio === 'pursue' && applied.text === 'Keep the blue panel' && applied.json.verdict === 'pursue' && applied.held === 0 && applied.json.revision === revised.json.revision
        && kept.radio === 'pursue' && kept.held === 0 && again.held === 1 && again.radio === null && dropped.held === 0 && dropped.radio === null && dropped.json.note === '' } },
  { name: 'a draft saved before #307 (title and round only) is held for the reader, never applied, and left in place',
    control: { js: (s) => edit(s, 'legacy = KEY !== OLD_KEY && JSON.parse', 'legacy = false && JSON.parse') },
    fn: async (p, errors, site) => {
      site.put('panel.html', REVIEW({ name: 'Panel' })); await p.goto(SITE + 'panel.html')
      await p.evaluate(() => localStorage.setItem('explore-variants:Review:1', JSON.stringify({ variants: { a: { verdict: 'pursue', works: [], doesnt: [], note: 'from another page' } }, overall: {} })))
      await p.reload(); const before = await seen(p), told = await p.locator('.fb-held').textContent()
      await p.locator('.fb-held-discard').click(); await p.reload(); const after = await seen(p)
      await clear(p); await p.reload(); const cleared = await seen(p)
      const left = await p.evaluate(() => localStorage.getItem('explore-variants:Review:1') !== null)
      return before.radio === null && before.json.verdict === null && before.held === 1 && /from another page/.test(told) && after.held === 0 && after.radio === null && cleared.held === 0 && left } },
  { name: 'the module runs after a page script that ends without a semicolon',
    control: { js: (s) => edit(s, '\n;(function () {', '\n(function () {') },
    fn: async (p, errors) => errors.length === 0 && await p.locator('section[data-variant="m-a"] form.fb').count() === 1 },
  { name: 'aspects: a wrapper’s list wins over the container’s',
    control: { js: (s) => edit(s, "s.closest('[data-aspects]')", 'null') },
    fn: async (p) => eq(await offered(p, 'm-a'), ['Lit', 'Narrow']) && eq(await offered(p, 't-a'), ['Fits', 'Reads']) },
  { name: 'the JSON lists each variant’s offered aspects',
    control: { js: (s) => edit(s, ', offered: aspectsOf(s)', '') },
    fn: async (p) => { const j = by(await json(p)); return eq(j['m-a'].offered, ['Lit', 'Narrow']) && eq(j['t-b'].offered, ['Fits', 'Reads']) } },
  { name: 'rounds: the page opens on the current round, and All rounds shows the earlier one',
    control: { css: (s) => edit(s, '.fb-this-round [data-fb-older] { display: none !important; }', '') },
    fn: async (p) => { const before = [await shown(p, 'section[data-variant="old-a"]'), await shown(p, '#old-table'), await shown(p, 'section[data-variant="t-a"]')]
      await p.locator('.fb-rounds input[value="all"]').click()
      return eq(before, [false, false, true]) && await shown(p, 'section[data-variant="old-a"]') && (await json(p)).variants.length === 6 } },
  { name: 'the JSON names the skill',
    control: { js: (s) => edit(s, "skill: 'explore-variants'", "skill: 'ui-explore-variants'") },
    fn: async (p) => (await json(p)).skill === 'explore-variants' },
  { name: 'Send feedback shows while the page shows the current round',
    control: { js: (s) => edit(s, 'root.appendChild(box);', 'sections[sections.length - 1].parentNode.appendChild(box);') },
    fn: async (p) => await shown(p, '.fb-overall') },
  { name: 'verdicts: a page’s own verdicts are offered, exported and summarised',
    page: OWN, control: { js: (s) => edit(s, "root.dataset.verdicts || ''", "''") },
    fn: async (p) => { const labels = await p.evaluate(() => [...document.querySelectorAll('section[data-variant="t-a"] input[name="fb-t-a-verdict"]')].map((i) => i.value + ':' + i.nextElementSibling.textContent))
      if (!eq(labels, ['keep:Keep', 'revert:Go back'])) return false
      await verdict(p, 't-a', 'keep'); const j = await json(p)
      return by(j)['t-a'].verdict === 'keep' && eq(j.verdicts, ['keep', 'revert']) && /Keep: Tally A\. Go back: none\./.test(await p.locator('.fb-sum').textContent()) } },
  { name: 'verdicts: a page that names none gets the default three and no verdicts key',
    fn: async (p) => { await verdict(p, 't-a', 'parts'); const j = await json(p)
      return by(j)['t-a'].verdict === 'parts' && !('verdicts' in j) && /Pursue: none\. Keep parts: Tally A\. Drop: none\./.test(await p.locator('.fb-sum').textContent()) } },
  { name: 'pick one: the first verdict moves the moment’s other variants to the last, and leaves a middle verdict',
    control: { js: (s) => edit(s, "h.dataset.pick === 'one'", 'false') },
    fn: async (p) => { await verdict(p, 'm-a', 'pursue'); let j = by(await json(p))
      const first = [j['m-a'].verdict, j['m-b'].verdict, j['m-c'].verdict]
      const radio = await p.evaluate(() => document.querySelector('input[name="fb-m-b-verdict"]:checked')?.value)
      await verdict(p, 'm-c', 'parts'); await verdict(p, 'm-b', 'pursue'); j = by(await json(p))
      return eq(first, ['pursue', 'drop', 'drop']) && radio === 'drop' && eq([j['m-a'].verdict, j['m-b'].verdict, j['m-c'].verdict], ['drop', 'pursue', 'parts']) } },
  { name: 'pick one: a moment without it is left alone',
    fn: async (p) => { await verdict(p, 't-a', 'pursue'); return by(await json(p))['t-b'].verdict === null } },
  { name: 'the draft survives a reload',
    control: { js: (s) => edit(s, 'localStorage.setItem(KEY, JSON.stringify(state))', 'void 0') },
    fn: async (p) => { await verdict(p, 't-b', 'drop'); await p.reload(); return by(await json(p))['t-b'].verdict === 'drop' } },
  { name: 'Compare: copied controls redraw the cards when the page redraws through the section',
    control: { js: (s) => edit(s, 'for (const c of held) unmount(c);', '') },
    fn: async (p, errors) => { await p.locator('.fb-cmp-open').click()
      const d = p.locator('dialog.fb-cmp')
      await d.locator('.fb-cmp-group button', { hasText: 'Dark' }).click()
      await d.locator('.fb-cmp-controls input[type=range]').fill('3')
      const cards = await p.evaluate(() => [...document.querySelectorAll('dialog.fb-cmp .fb-cmp-card:not([hidden]) .fb-cmp-body .ink')].map((e) => e.textContent))
      await p.keyboard.press('Escape')
      const back = await until(p, () => [...document.querySelectorAll('section[data-variant]')].every((s) => s.querySelector(':scope > .stage .ink')?.textContent === 'Dark 3'))
      const j = await json(p)
      return errors.length === 0 && eq(cards, ['Dark 3', 'Dark 3', 'Dark 3']) && back && j.controls.ground === 'Dark' && j.controls.width === '3' } },
  { name: 'Compare: Close is an X icon at the trailing end of the title row, and Escape returns focus',
    control: { css: (s) => edit(s, '.fb-cmp-head { display: grid;', '.fb-cmp-head { display: block;') },
    fn: async (p) => { await p.setViewportSize({ width: 640, height: 800 })
      await p.locator('.fb-cmp-open').focus(); await p.keyboard.press('Enter')
      const d = p.locator('dialog.fb-cmp'), close = d.getByRole('button', { name: 'Close', exact: true })
      if (await close.count() !== 1) return false
      const r = await close.evaluate((b) => { const dlg = b.closest('dialog'), c = b.getBoundingClientRect(), t = dlg.querySelector('h2').getBoundingClientRect(), e = dlg.getBoundingClientRect()
        return { open: dlg.open, svg: !!b.querySelector('svg'), text: b.textContent.trim(), row: c.top < t.bottom && c.bottom > t.top, after: c.left > t.right, edge: e.right - c.right, focused: document.activeElement === b } })
      await p.keyboard.press('Escape')
      const back = await until(p, () => !document.querySelector('dialog.fb-cmp').open && document.activeElement === document.querySelector('.fb-cmp-open'))
      return r.open && r.svg && r.text === '' && r.row && r.after && r.edge <= 24 && !r.focused && back } },
  { name: 'Notes: one field directly under each stage, shared with the Compare card, kept in the draft',
    control: { js: (s) => edit(s, 'if (stage) stage.after(nb); else f.appendChild(nb);', 'f.appendChild(nb);') },
    fn: async (p) => { const placed = await p.evaluate(() => [...document.querySelectorAll('section[data-variant]')].every((s) => {
        const t = s.querySelectorAll('textarea'), n = s.querySelector('.stage').nextElementSibling
        return t.length === 1 && !!n && (n === t[0] || (n.contains(t[0]) && !n.querySelector('input, select, button'))) }))
      if (!placed) return false
      await p.locator('.fb-cmp-open').click()
      if (await card(p, 'Meter A').count() !== 1) return false
      await card(p, 'Meter A').fill('from card')
      const pageA = await p.locator('section[data-variant="m-a"] textarea').inputValue()
      await p.keyboard.press('Escape'); await until(p, () => !document.querySelector('.fb-cmp-hold'))
      await p.locator('section[data-variant="m-b"] textarea').fill('from page')
      await p.locator('.fb-cmp-open').click()
      const cardB = await card(p, 'Meter B').inputValue()
      await p.keyboard.press('Escape'); await until(p, () => !document.querySelector('.fb-cmp-hold'))
      const j = by(await json(p))
      await p.reload()
      const k = by(await json(p)), kept = await p.locator('section[data-variant="m-a"] textarea').inputValue()
      return pageA === 'from card' && cardB === 'from page' && j['m-a'].note === 'from card' && j['m-b'].note === 'from page' && k['m-a'].note === 'from card' && kept === 'from card' } },
  { name: 'Compare: a copied button group mirrors a page that sets aria-pressed after its click returns',
    control: { js: (s) => edit(s, 'setTimeout(() => { pulls.forEach((p) => p()); fit(); }, 0);', '') },
    fn: async (p) => { await p.locator('.fb-cmp-open').click()
      const d = p.locator('dialog.fb-cmp')
      await d.locator('.fb-cmp-group[aria-label="side"] button', { hasText: 'Right' }).click()
      const same = () => { const page = [...document.querySelectorAll('[data-fb-control-group="side"] button')].map((b) => b.getAttribute('aria-pressed')),
          copy = [...document.querySelectorAll('dialog.fb-cmp .fb-cmp-group[aria-label="side"] button')].map((b) => b.getAttribute('aria-pressed'))
        return page.join() === 'false,true' && copy.join() === page.join() }
      return await until(p, same) } },
  { name: 'pick one: applying a held answer (issue #418) moves the current winner to the last verdict, on the page, in Compare, in the JSON and after a reload',
    control: { js: BYPASS },
    fn: async (p, errors, site) => await applied(p, site, ['pursue', 'parts', 'drop'], '') && errors.length === 0 },
  { name: 'pick one: applying a held answer does the same with the page’s own verdict keys',
    control: { js: BYPASS },
    fn: async (p, errors, site) => await applied(p, site, ['go', 'mix', 'stop'], ' data-verdicts="go:Go,mix:Mix,stop:Stop"') && errors.length === 0 },
  { name: 'pick one: discarding a held answer leaves the current winner',
    control: { js: (s) => edit(s, "n.querySelector('.fb-held-discard').addEventListener('click', done)", "n.querySelector('.fb-held-discard').addEventListener('click', () => n.querySelector('.fb-held-apply').click())") },
    fn: async (p, errors, site) => { await heldSequence(p, site, ['pursue', 'parts'], ''); await p.locator('.fb-held-discard').click()
      const want = [null, 'pursue', 'parts', 'pursue', 'pursue', 'pursue'], was = await votes(p); await p.reload()
      // B's vote found A unjudged, so A already holds the last verdict; Discard changes nothing
      want[0] = 'drop'; const now = await votes(p)
      return agree(was, want) && agree(now, want) && now.all.a.note === '' && now.all.b.note === 'B note' } },
  { name: 'pick one: a verdict given in Compare moves the other cards at once',
    control: { js: (s) => edit(s, 'if (cardVerdict[id]) cardVerdict[id](v.verdict);', '') },
    fn: async (p, errors, site) => { site.put('lockups.html', LOCKUPS()); await p.goto(SITE + 'lockups.html'); await verdict(p, 'a', 'pursue')
      await p.locator('.fb-cmp-open').click(); await p.locator('.fb-cmp-card[aria-label="B"] input[value="pursue"]').click()
      const open = await p.evaluate(() => ['a', 'b'].map((i) => document.querySelector(`input[name="cmp-${i}-verdict"]:checked`)?.value))
      await p.keyboard.press('Escape'); await until(p, () => !document.querySelector('.fb-cmp-hold'))
      return eq(open, ['drop', 'pursue']) && agree(await votes(p), ['drop', 'pursue', 'drop', null, null, null]) } },
  { name: 'Compare: a stage keeps its variant’s scoped CSS and inherited tokens and type (issue #410), through a copied control, Escape and reopening',
    src: SCOPED, control: { js: (s) => edit(s, 'c.scope.dataset.variant = c.id;', '') },
    fn: async (p, errors) => { const count = () => p.evaluate(() => document.querySelectorAll('section[data-variant]').length + ' ' + document.querySelectorAll('div[data-variant]').length)
      const open = () => p.locator('.fb-cmp-open').click(), shut = async () => { await p.keyboard.press('Escape'); await until(p, () => !document.querySelector('.fb-cmp-hold')) }
      const page = await scopedLook(p); await open(); const first = await scopedLook(p), n = await count()
      const cards = await p.evaluate(() => document.querySelectorAll('dialog.fb-cmp .fb-cmp-body .stage').length)
      const tall = p.locator('dialog.fb-cmp .fb-cmp-controls input'); await tall.click(); const changed = await scopedLook(p)
      await shut(); const back = await scopedLook(p), left = await count(); await open(); const again = await scopedLook(p)
      await tall.click(); const undone = await scopedLook(p); await shut(); const end = await scopedLook(p)
      return errors.length === 0 && /^48px rgb\(0, 0, 255\) \| Georgia 45px 1px 7px rgb\(250, 250, 250\) on rgb\(20, 20, 20\)$/.test(page.a) && /^48px rgb\(0, 0, 255\) \| /.test(page.b) && page.b.endsWith(' 0px rgb(0, 0, 0)')
        && eq(first, page) && cards === 2 && n === '2 2' && left === '2 0' && changed.a === page.a.replace('48px', '60px') && changed.b === page.b
        && eq(back, changed) && eq(again, changed) && eq(undone, page) && eq(end, page) && (await json(p)).variants.length === 2 } },
  { name: 'as built: a prototype helper scoped to its variant leaves the as-built specimen alone, and the check ran',
    page: BUILT, control: { js: (s) => edit(s, "el.dataset.fbBuiltCheck = moved.length ? 'changed' : 'ok';", '') },
    fn: async (p) => await builtCheck(p, 'ok') && await p.evaluate(() => document.querySelector('section[data-variant="t-b"] [data-fb-built] i').getBoundingClientRect().width) === 32 },
  { name: 'as built: a bare-class helper in the system’s layer (issue #115) is flagged under its variant',
    page: LEAK, control: { js: (s) => edit(s, 'off.forEach((sh) => { sh.disabled = true; });', '') },
    fn: async (p) => await builtCheck(p, 'changed', 'i.size-8.icon is 20×20, 32×32 from the system alone') },
  { name: 'as built: with no stylesheet marked as the system’s bundle, the specimen is unchecked, never passed',
    page: UNMARKED, fn: async (p) => await builtCheck(p, 'unchecked', 'not checked') },
  { name: 'shared controls: every variant of the current round changes with every control it does not say it ignores',
    control: { page: HARDCODE },
    fn: async (p) => (await stress(p)).flagged.length === 0 },
  { name: 'shared controls: a variant that hard-codes the size is the one variant listed',
    page: HARDCODE,
    fn: async (p) => eq((await stress(p)).flagged, ['t-b ignores size']) },
  { name: 'shared controls: a theme that only CSS applies counts, an attribute nothing draws does not (issue #411)',
    src: THEME(ISSUE_411), control: { look: MARKUP },
    fn: async (p, errors, site, run) => eq((await stress(p, run.look)).flagged, ['b ignores theme']) },
  { name: 'shared controls: naming the control on the unresponsive variant clears the list, naming it on the other does not',
    src: THEME({ ...ISSUE_411, own: { b: ' data-fb-ignores="theme"' } }), control: { page: (s) => edit(edit(s, ' data-fb-ignores="theme"', ''), 'data-variant="a"', 'data-variant="a" data-fb-ignores="theme"') },
    fn: async (p) => (await stress(p)).flagged.length === 0 },
  { name: 'shared controls: paint alone and movement in the stage alone count; a still stage, an unused attribute, a colour nothing uses and a page that moves do not',
    src: THEME({ css: '.dark { transform: translate(40px, 30.5px); color: red } .dark #paint { background: orange } .dark #move { transform: translateX(24px) } .dark #pseudo::before { content: "on" }',
      variants: { attr: 'id="attr"', move: 'id="move"', paint: 'id="paint"', pseudo: 'id="pseudo"', still: '' }, on: "document.querySelector('#attr').dataset.theme = on",
      more: '<section data-variant="old" data-round="1"><h2>old</h2><div class="stage">old</div></section>' }),
    control: { look: ON_SCREEN },
    fn: async (p, errors, site, run) => eq((await stress(p, run.look)).flagged, ['attr ignores theme', 'still ignores theme']) },
  { name: 'template: the page is wide for specimens, prose and facts keep a reading measure, a stage takes the page width',
    src: TEMPLATE, control: { page: (s) => edit(s, '.page { max-width: min(1280px, 100%);', '.page { max-width: 780px;') },
    fn: async (p) => { await p.setViewportSize({ width: 1500, height: 900 })
      const r = await p.evaluate(() => { const w = (s) => document.querySelector(s).getBoundingClientRect().width, page = w('.page')
        return { page, stage: w('.stage'), lede: w('.lede'), fact: w('.facts span'), fb: parseFloat(getComputedStyle(document.querySelector('.facts span')).fontSize) } })
      return r.page >= 1200 && r.page <= 1280 && Math.abs(r.stage - (r.page)) < 1 && r.lede < r.page * 0.8 && r.fact <= 66 * r.fb } },
  { name: 'template: the recommendation is closed until the reader opens it',
    src: TEMPLATE, control: { page: (s) => edit(s, '<details class="reading">', '<details class="reading" open>') },
    fn: async (p) => { const pick = p.getByText('YOUR RECOMMENDATION AS A SENTENCE'), before = await pick.isVisible()
      await p.locator('.reading summary').click()
      return !before && await pick.isVisible() } },
]

if (pageFile) {
  const browser = await pw[engines[0]].launch(), p = await browser.newPage()
  await p.goto('file://' + path.resolve(pageFile))
  const { flagged, unstepped } = await stress(p)
  await browser.close()
  for (const f of flagged) console.log(`BAD  ${f}: it looks the same for every value`)
  for (const u of unstepped) console.log(`note ${u} is not a range, select, checkbox or button group; not stepped`)
  console.log(flagged.length ? `${flagged.length} unread: read the control in that variant, or name it in data-fb-ignores and say why on the page` : 'every variant reads every shared control')
  rmSync(tmp, { recursive: true, force: true })
  process.exit(flagged.length ? 1 : 0)
}

let bad = 0
// One WebKit browser stops loading pages after about 100 contexts (measured on macOS, 2026-12-22), so each engine gets a
// fresh browser every 40 runs.
const RUNS_PER_BROWSER = 40
const say = (ok, line) => { if (!ok) bad++; console.log(`${ok ? 'ok  ' : 'BAD '} ${line}`) }
for (const name of engines) {
  let browser = await pw[name].launch(), runs = 0
  for (const c of CHECKS) for (const run of c.control ? ['module', 'control'] : ['module']) {
    let url
    // a control whose edit no longer matches is reported BAD, never counted as failing for the right reason
    try { url = build({ src: c.src, page: c.page, ...(run === 'control' ? c.control : {}) }) } catch (e) { say(false, `${name.padEnd(8)} control      ${c.name} (${e.message.slice(0, 80)})`); continue }
    if (runs++ === RUNS_PER_BROWSER) { await browser.close(); browser = await pw[name].launch(); runs = 1 }
    const ctx = await browser.newContext(), p = await ctx.newPage(), errors = []
    p.on('pageerror', (e) => errors.push(String(e)))
    // a same-origin site for the cases that open several pages in one context: put(name, html) serves html at SITE + name,
    // with this run's module and stylesheet, so a control's edit reaches every page
    const files = new Map(), opts = run === 'control' ? c.control : {}
    const site = { ctx, put: (name, src) => files.set(name, html({ src, js: opts.js, css: opts.css })) }
    await ctx.route(SITE + '**', (r) => { const f = files.get(new URL(r.request().url()).pathname.slice(1)); return f == null ? r.fulfill({ status: 404, body: '' }) : r.fulfill({ status: 200, contentType: 'text/html', body: f }) })
    ctx.on('page', (q) => q.on('pageerror', (e) => errors.push(String(e))))
    let got = false, note = ''
    try { await p.goto(url); got = await Promise.race([c.fn(p, errors, site, opts), new Promise((r) => setTimeout(() => r(false), 8000))]) } catch (e) { note = ' (' + String(e.message).split('\n')[0].slice(0, 80) + ')' }
    await ctx.close()
    const want = run === 'module'
    say(got === want, `${name.padEnd(8)} ${run === 'module' ? 'holds        ' : 'control fails'}  ${c.name}${got === want ? '' : note}`)
  }
  await browser.close()
}
// The inliner: run twice, one fenced copy of each file, and the inlined JS is the asset.
{ const f = path.join(tmp, 'inline.html'); writeFileSync(f, SRC)
  const inline = path.join(here, 'inline.mjs')
  execFileSync('node', [inline, f], { stdio: 'ignore' }); execFileSync('node', [inline, f], { stdio: 'ignore' })
  const html = readFileSync(f, 'utf8')
  say((html.match(/@begin feedback\.js/g) || []).length === 1 && (html.match(/@begin feedback\.css/g) || []).length === 1 && html.includes(`/*@begin feedback.js*/\n${JS.trim()}\n/*@end feedback.js*/`),
    'inline.mjs, run twice, leaves one fenced copy of each file, equal to the asset (no control)') }
rmSync(tmp, { recursive: true, force: true })
console.log(bad ? `${bad} unexpected` : 'explore-variants check passed')
process.exit(bad ? 1 : 0)
