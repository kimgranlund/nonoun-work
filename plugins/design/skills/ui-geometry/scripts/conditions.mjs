import './node-version.mjs';
// Tries pages under difficult conditions and names the smallest case that fails. references/conditions.md explains it.
//   node conditions.mjs <url or file.html>... [--project <file.json>] [--playwright <folder>] [--wait 500] [--json]
// Without --project it reads ui-geometry.conditions.json in the folder the command runs in, when there is one.
// Needs Playwright, which the skill does not ship: it is loaded from --playwright, the folder the command runs in, then
// NODE_PATH. Exit 0 every page was tried and has no fault, 1 a fault, a page that was not checked or a size
// the page did not take, 2 could not run (prints "cannot try: <reason>").
// conditions.js reads the lengths in the page. Every limit and every decision is here, so it can be tested without one.
import { readFileSync, existsSync, realpathSync } from 'node:fs'
import { createRequire } from 'node:module'
import { dirname, join, resolve, sep } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
export const PROJECT_FILE = 'ui-geometry.conditions.json'
export const NORMAL = { width: 1280, height: 800 }
// Values run from mild to hard; `start` is the normal page, and a container starts at the width it has there.
export const CONDITIONS = {
  'narrow-window': { start: NORMAL.width, values: [768, 480, 320], unit: 'px' },
  'narrow-container': { start: null, values: [640, 320], unit: 'px' },
  'large-text': { start: 100, values: [150, 200], unit: ' %' },
  'long-labels': { start: 100, values: [200], unit: ' %' },
  'low-window': { start: NORMAL.height, values: [480, 320], unit: 'px' },
}
const harder = (name, value, start) => (CONDITIONS[name].unit === 'px' ? value < start : value > start)

// ---- What counts as a fault. Each rule reads the facts of conditions.js; `before` is what the normal page showed.
const TOUCH = 24 // px, the target size and spacing of WCAG 2.2, 2.5.8
const cross = (a, b, by) => Math.min(a[0] + a[2], b[0] + b[2]) - Math.max(a[0], b[0]) > by && Math.min(a[1] + a[3], b[1] + b[3]) - Math.max(a[1], b[1]) > by
const holds = (a, b) => a[0] <= b[0] && a[1] <= b[1] && a[0] + a[2] >= b[0] + b[2] && a[1] + a[3] >= b[1] + b[3]
const small = (a) => a[2] < TOUCH || a[3] < TOUCH
const middle = (a) => [a[0] + a[2] / 2, a[1] + a[3] / 2]
const away = ([x, y], b) => Math.hypot(Math.max(b[0] - x, 0, x - b[0] - b[2]), Math.max(b[1] - y, 0, y - b[1] - b[3]))
const near = (a, b) => small(a) && away(middle(a), b) < TOUCH / 2 - 0.02
const overlap = (a, b) => !(a.inText && b.inText) && a.rects.some((p) => b.rects.some((q) => cross(p, q, 1)))
const meet = (a, b) => a.touch && b.touch && !a.inText && !b.inText && (near(a.touch, b.touch) || near(b.touch, a.touch) || (small(a.touch) && Math.hypot(...middle(a.touch).map((v, i) => v - middle(b.touch)[i])) < TOUCH - 0.02) || cross(a.touch, b.touch, 1))
// Two controls that can get in each other's way: in one layer, neither inside the other, and no button set in a field.
const pairs = (controls) => controls.flatMap((a, i) => controls.slice(i + 1).filter((b) => a.layer === b.layer && !a.inside.includes(b.element) && !b.inside.includes(a.element) && !(a.field && holds(a.box, b.box)) && !(b.field && holds(b.box, a.box))).map((b) => [a, b]))
const called = (c) => `${c.element}${c.name ? ` "${c.name}"` : ''}`

export const RULES = {
  'sideways scrolling': ({ sideways: s }) => {
    if (!s.can || s.width - s.room < 1) return []
    const out = s.out.length ? s.out : [{ element: s.root, by: s.width - s.room }]
    return out.map((o) => ({ element: o.element, detail: `${o.element} sticks out ${o.by}px` }))
  },
  'clipped text': ({ texts }, before) => texts.filter((t) => (t.seen ? t.x > 1 || t.y > t.size / 4 : before?.texts.has(t.element)))
    .map((t) => ({ element: t.element, detail: `${t.element} ${t.seen ? `loses ${t.x > 1 ? `${t.x}px of a line` : `${t.y}px of its height`}` : 'is gone'}, cut by ${t.by}${t.ellipsis ? ', with an ellipsis' : ''}` })),
  'overlapping controls': ({ controls }) => pairs(controls).filter(([a, b]) => overlap(a, b))
    .map(([a, b]) => ({ element: a.element, other: b.element, detail: `${called(a)} and ${called(b)}` })),
  'control out of reach': ({ controls }, before) => controls.filter((c) => !c.reached && before?.controls.has(c.element))
    .map((c) => ({ element: c.element, detail: `${called(c)} is outside ${c.by}, and no scrolling brings it back` })),
  'touch areas that meet': ({ controls }) => pairs(controls).filter(([a, b]) => !overlap(a, b) && meet(a, b))
    .map(([a, b]) => ({ element: a.element, other: b.element, detail: `${called(a)} and ${called(b)}` })),
}

/** Every fault in one reading, by a key that stays the same while the size changes. */
export function judge(facts, before, rules = RULES) {
  const out = new Map()
  for (const [finding, rule] of Object.entries(rules)) for (const f of rule(facts, before)) out.set([finding, f.element, f.other].join('|'), { finding, ...f })
  return out
}

// ---- What the page must be before it is judged
/** Why this is not the page that was asked for, or null. A login address counts only when the page moved there itself. */
export function refused(a) {
  const LOGIN = /(?<![a-z])(log-?in|sign-?in|log-?on|sign-?on|sso|oauth2?|authorize)(?![a-z])/i, SAYS = /^(log ?in|sign ?in|log ?on|sign ?on)\b/i
  if (a.error) return `did not open: ${a.error}`
  if (a.status === 401 || a.status === 403) return `needs a login: it answered ${a.status}`
  if (a.status >= 400) return `did not open: it answered ${a.status}`
  if (a.password) return 'shows a login: it has a password field'
  if (!LOGIN.test(a.asked) && LOGIN.test(a.url)) return `shows a login: it moved to ${a.url}`
  if (SAYS.test(a.title) || SAYS.test(a.h1)) return `shows a login: it is called "${SAYS.test(a.title) ? a.title : a.h1}"`
  if (!a.content) return 'is empty: no text and no control'
  return null
}

/** Each size that was asked for and is not what the page has. */
export function differs(asked, had) {
  const out = []
  for (const k of ['width', 'height', 'container']) if (Math.abs(asked[k] - had[k]) > 0.5) out.push(`${k} asked ${asked[k]}px, the page has ${had[k]}px`)
  for (const s of new Set(had.scale ?? [0])) if (Math.abs(asked.scale - s) > 1) out.push(`text asked ${asked.scale} %, the page has text at ${s} %`)
  if (asked.labels !== undefined && asked.labels !== had.labels) out.push(`labels asked ${asked.labels} characters, the page has ${had.labels}`)
  return out
}

// ---- The project's own list
/** Reads and checks a project file: { pages, container, off, add, exceptions }, all optional. Throws on anything else. */
export function readProject(text) {
  const p = JSON.parse(text), names = Object.keys(CONDITIONS)
  const known = (name, where, also = []) => { if (![...names, ...also].includes(name)) throw new Error(`${where} names the condition "${name}"; the conditions are ${[...names, ...also].join(', ')}`) }
  for (const k of Object.keys(p)) if (!['pages', 'container', 'off', 'add', 'exceptions'].includes(k)) throw new Error(`unknown key "${k}"; the keys are pages, container, off, add, exceptions`)
  const out = { pages: [], container: null, off: [], add: {}, exceptions: [], ...p }
  for (const k of ['pages', 'off', 'exceptions']) if (!Array.isArray(out[k])) throw new Error(`${k} must be a list`)
  for (const name of out.off) known(name, 'off')
  for (const [name, values] of Object.entries(out.add)) {
    known(name, 'add')
    const { start, unit } = CONDITIONS[name]
    for (const v of values) if (!Number.isInteger(v) || v < 1 || !harder(name, v, start ?? Infinity)) throw new Error(`add ${name}: ${v} must be a whole number${start ? ` ${unit === 'px' ? 'under' : 'over'} ${start}` : ' over 0'}`)
  }
  for (const e of out.exceptions) {
    for (const k of ['element', 'condition', 'reason']) if (typeof e[k] !== 'string' || !e[k].trim()) throw new Error(`an exception needs an element, a condition and a reason; ${JSON.stringify(e)} has no ${k}`)
    known(e.condition, 'an exception', ['normal'])
  }
  return out
}
/** The values to try, mild to hard: ours unless the condition is off, and the project's own. */
export const valuesOf = (name, project) => [...new Set([...(project.off.includes(name) ? [] : CONDITIONS[name].values), ...(project.add[name] ?? [])])].sort((a, b) => (CONDITIONS[name].unit === 'px' ? b - a : a - b))

// CSSOM has already discarded invalid queries. Match the width feature itself, not device-width or a height in the same query.
// Both em and rem in media queries use the initial font size (16px in our fresh Chromium context).
export function breakpointWidths(queries) {
  const length = String.raw`(\d*\.?\d+)(px|r?em)`
  const feature = new RegExp(String.raw`\(\s*(?:${length}\s*[<>=]=?\s*)?(?:min-|max-)?width\s*(?:[:<>=]=?\s*${length})?\s*\)`, 'gi')
  const widths = new Set(), minimum = CONDITIONS['narrow-window'].values.at(-1)
  for (const query of queries) for (const match of query.matchAll(feature)) {
    for (const i of [1, 3]) {
      if (!match[i]) continue
      const px = Number(match[i]) * (match[i + 1].toLowerCase() === 'px' ? 1 : 16)
      if (px < minimum || px > NORMAL.width) continue
      // Include equality too: a page can change for just one integer width.
      for (const w of [Math.ceil(px) - 1, Math.floor(px), Math.floor(px) + 1]) if (w >= minimum && w < NORMAL.width) widths.add(w)
    }
  }
  return [...widths].sort((a, b) => b - a)
}

const WIDTH_LIMIT = 32 // reserve as many again for finding the boundary of a fault

// ---- One page
/**
 * Tries one page. `open(url, container, scan)` gives { arrival, box, set(name, value), read(selectors, inBox), close() }: set
 * changes the page and returns the sizes to expect, or null when there is nothing to change; read gives what conditions.js reads.
 */
export async function tryPage(open, url, project = readProject('{}'), rules) {
  const page = { page: url, tried: [], findings: [], problems: [], notLooked: [] }, selectors = project.exceptions.map((e) => e.element)
  let before = null // what the normal page has: its faults, the text it shows and the controls it can reach
  const settled = new Set() // faults of the normal page that are listed there and not again under each condition
  const under = async (name, values) => {
    let s
    try {
      s = await open(url, project.container, name === 'narrow-window' && !project.off.includes(name))
      const why = refused(s.arrival)
      if (why) { page.problems.push({ condition: name, why }); return }
      if (name === 'narrow-container' && s.box.boxes !== 1) { page.problems.push({ condition: name, why: `the container "${project.container}" names ${s.box.boxes} elements; name one` }); return }
      const inBox = name === 'narrow-container', start = CONDITIONS[name]?.start ?? s.box.width, cache = new Map()
      const probe = async (value) => {
        if (cache.has(value)) return cache.get(value)
        const asked = await s.set(name, value)
        if (!asked) return null
        const r = await s.read(selectors, inBox), off = differs(asked, r.had)
        if (off.length) throw new Error(`the page did not take the size: ${off.join('; ')}`)
        cache.set(value, { ...r, faults: judge(r.facts, before, rules) })
        return cache.get(value)
      }
      const add = (f, r, value, fine) => {
        const at = project.exceptions.findIndex((e, i) => e.condition === name && [f.element, f.other].includes(r.named[i].element))
        page.findings.push({ page: url, condition: name, ...f, fails: value, fine, had: r.had, ...(at < 0 ? {} : { exception: at, reason: project.exceptions[at].reason }) })
        return at < 0
      }
      if (name === 'normal') {
        const r = await probe(null)
        for (const [key, f] of r.faults) if (add(f, r, null, null)) settled.add(key)
        page.tried.push({ condition: name, value: null, had: r.had, faults: r.faults.size, known: 0 })
        r.named.forEach((n, i) => { if (n.count > 1) page.problems.push({ condition: name, why: `the exception "${selectors[i]}" names ${n.count} elements and is not used; name one` }) })
        before = { faults: r.faults, texts: new Set(r.facts.texts.filter((t) => t.seen).map((t) => t.element)), controls: new Set(r.facts.controls.filter((c) => c.reached).map((c) => c.element)) }
        const away = r.facts.controls.length - before.controls.size
        if (away) page.notLooked.push(`controls that are out of reach in the normal page too, such as a skip link or a closed panel: ${away}`)
        if (r.frames) page.notLooked.push(`what is inside frames: ${r.frames}`)
        if (r.shadows) page.notLooked.push(`what is inside shadow roots: ${r.shadows}`)
        return true
      }
      // The start is read with this condition's own rule before anything is called fine there: the container is judged
      // by its own edge, which the normal page was not.
      const first = await probe(start), found = new Set(settled)
      if (!first) { page.notLooked.push(`${name}: the page has nothing to change`); return }
      const tried = (value, r) => { const known = [...r.faults.keys()].filter((k) => settled.has(k)).length; page.tried.push({ condition: name, value, had: r.had, faults: r.faults.size - known, known }) }
      // Every fault that any read has seen and that is not listed yet, at the mildest size read with it. The read before
      // that one is milder and was without it, so only a size that was read without the fault is ever called fine.
      const mildest = () => {
        const reads = [...cache].sort(([a], [b]) => (harder(name, a, b) ? 1 : -1)), out = new Map()
        reads.forEach(([value, r], i) => { for (const [key, f] of r.faults) if (!found.has(key) && !out.has(key)) out.set(key, { f, r, value, fine: i ? reads[i - 1][0] : null }) })
        return out
      }
      const list = () => {
        for (const [key, m] of mildest()) {
          if (m.fine === null && before.faults.has(key) && [...cache.values()].filter((r) => r.faults.has(key)).length === 1) continue // allowed in the normal page, and only there
          found.add(key); add(m.f, m.r, m.value, m.fine)
        }
      }
      if (inBox) tried(start, first)
      list()
      let omitted = [], remaining = Infinity
      if (name === 'narrow-window') {
        const { queries = [], unreadable = [] } = s.box.media ?? {}
        for (const sheet of unreadable) page.notLooked.push(`narrow-window: cannot read style sheet ${sheet}`)
        // Keep defaults and project values ahead of discovered widths, then try the selection mild to hard.
        const defaults = project.off.includes(name) ? [] : CONDITIONS[name].values
        const all = [...new Set([...defaults, ...values, ...breakpointWidths(queries)])]
        values = all.slice(0, WIDTH_LIMIT).sort((a, b) => b - a)
        omitted = all.slice(WIDTH_LIMIT)
        remaining = 2 * WIDTH_LIMIT - values.length
      }
      for (const value of values) {
        if (!harder(name, value, start)) { page.notLooked.push(`${name} at ${value}px: the container is ${start}px wide in the normal page`); continue }
        tried(value, await probe(value))
        // A read in between can show a fault that neither end has. Reserve room for every scheduled width.
        for (;;) {
          const gaps = [...mildest().values()].filter((m) => m.fine !== null && Math.abs(m.value - m.fine) > 1)
          if (!gaps.length) break
          const midpoint = (m) => Math.trunc((m.value + m.fine) / 2)
          if (!remaining) { omitted.push(...gaps.map(midpoint)); break }
          await probe(midpoint(gaps[0]))
          remaining--
        }
        list()
      }
      const skipped = [...new Set(omitted)].filter((w) => !cache.has(w))
      if (skipped.length) page.notLooked.push(`narrow-window: width limit reached, skipped ${skipped.join(', ')} px`)
    } catch (e) { page.problems.push({ condition: name, why: String(e.message).split('\n')[0] }) } finally { await s?.close?.() }
  }
  if (await under('normal')) for (const name of Object.keys(CONDITIONS)) {
    const values = valuesOf(name, project)
    if (values.length) await under(name, values); else page.notLooked.push(`${name}: the project turned it off`)
  }
  page.fine = !page.problems.length && page.findings.every((f) => f.reason)
  return page
}

// ---- The report
export const count = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`
const NEVER = ['colours', 'menus, dialogs and panels that are closed when the page opens', 'what an inner scroll area or a fixed bar covers', 'two conditions at once', 'a fault that shows only at sizes between two that were read', 'browsers other than Chromium', 'a login with no password field and no login word, which is not recognised']
export const sizes = (name, had) => `${had.width} × ${had.height}, text ${had.text === null ? 'none' : `${had.text}px`}${name === 'large-text' && had.scale ? ` (${had.scale[0]} %)` : ''}${name === 'narrow-container' ? `, container ${had.container}px` : ''}${name === 'long-labels' ? `, labels ${had.labels} characters` : ''}`
export function report(pages, project, notes = []) {
  const out = [], unit = (name) => CONDITIONS[name].unit
  for (const p of pages) {
    out.push(`${p.fine ? 'FINE' : p.problems.length ? 'NOT CHECKED' : 'FAULTS'} ${p.page}`)
    for (const x of p.problems) out.push(`  problem    ${x.condition}: ${x.why}`)
    for (const t of p.tried) out.push(`  tried      ${t.condition}${t.value === null ? '' : ` ${t.value}${unit(t.condition)}`} | ${sizes(t.condition, t.had)} | ${t.faults ? count(t.faults, 'fault') : 'no fault'}${t.known ? `, and ${t.known} the normal page has too` : ''}`)
    for (const f of p.findings) {
      const from = f.fine === null ? 'fails at the normal size' : `fails ${Math.abs(f.fails - f.fine) > 1 ? 'at' : 'from'} ${f.fails}${unit(f.condition)}, fine at ${f.fine}${unit(f.condition)}`
      out.push(`  ${f.reason ? 'exception ' : 'fault     '} ${f.condition} | ${sizes(f.condition, f.had)} | ${f.finding}: ${f.detail} | ${from}${f.reason ? ` | allowed: ${f.reason}` : ''}`)
    }
    for (const n of p.notLooked) out.push(`  not looked ${n}`)
  }
  const used = new Set(pages.flatMap((p) => p.findings.map((f) => f.exception)))
  project.exceptions.forEach((e, i) => { if (!used.has(i)) out.push(`exception not needed: ${e.element} under ${e.condition} (${e.reason})`) })
  out.push(`not looked at on any page: ${[...NEVER, ...notes].join('; ')}`)
  const all = pages.flatMap((p) => p.findings), open = all.filter((f) => !f.reason).length
  out.push(`${count(pages.length, 'page')}: ${pages.filter((p) => p.fine).length} fine, ${pages.filter((p) => !p.fine && !p.problems.length).length} with faults, ${pages.filter((p) => p.problems.length).length} not checked; ${count(open, 'fault')}, ${count(all.length - open, 'exception')}`)
  return out.join('\n')
}

// ---- The browser
export function findPlaywright(folders) {
  for (const folder of folders) { try { return createRequire(resolve(folder) + sep)('playwright') } catch (e) { if (e.code !== 'MODULE_NOT_FOUND') throw e } }
}
/** The `open` of tryPage on a Playwright browser. Each condition gets the page freshly loaded. */
export const openWith = (browser, wait) => async (url, container, scan) => {
  const context = await browser.newContext({ viewport: NORMAL }), page = await context.newPage(), close = () => context.close()
  try {
    // A failed @import can leave an empty but readable CSSStyleSheet in Chromium.
    const failed = new Set()
    if (scan && page.on) {
      const remember = (request) => {
        if (request.resourceType() === 'stylesheet' && request.frame() === page.mainFrame()) failed.add(request.url())
      }
      page.on('requestfailed', remember)
      page.on('response', (response) => { if (response.status() >= 400) remember(response.request()) })
    }
    const answer = await page.goto(url, { waitUntil: 'load', timeout: 45000 }); await page.waitForTimeout(wait)
    await page.evaluate(readFileSync(join(HERE, 'conditions.js'), 'utf8'))
    const arrival = { asked: url, url: page.url(), status: answer?.status(), ...(await page.evaluate(() => uiGeometryConditions.arrive())) }
    const box = await page.evaluate(([c, scan]) => uiGeometryConditions.prepare(c, scan), [container, scan])
    if (box.media && failed.size) box.media.unreadable = [...new Set([...box.media.unreadable, ...failed])]
    return {
      arrival, box, close,
      async set(name, value) {
        const size = { ...NORMAL, ...(name === 'narrow-window' && { width: value }), ...(name === 'low-window' && { height: value }) }
        await page.setViewportSize(size)
        const more = ['narrow-container', 'large-text', 'long-labels'].includes(name) ? await page.evaluate((a) => uiGeometryConditions.set(...a), [name, value]) : {}
        await page.waitForTimeout(100)
        return more && { ...size, ...more }
      },
      read: (selectors, inBox) => page.evaluate((a) => uiGeometryConditions.read(...a), [selectors, inBox]),
      run: (what, given) => page.evaluate(what, given), // for neighbours.mjs, which reads more on the same page
    }
  } catch (e) { await close(); return { arrival: { error: String(e.message).split('\n')[0] } } }
}

export const cannot = (why) => { console.error(`cannot try: ${why}`); process.exit(2) }
export const flag = (argv, k) => { const i = argv.indexOf(`--${k}`); if (i < 0) return undefined; const v = argv.splice(i, 2)[1]; return v === undefined || v.startsWith('--') ? cannot(`--${k} needs a value`) : v }
/** Reads the options that conditions.mjs and neighbours.mjs share, and starts the browser. Ends with exit 2 when it cannot. */
export async function begin(argv) {
  const file = flag(argv, 'project') ?? (existsSync(PROJECT_FILE) ? PROJECT_FILE : null), folder = flag(argv, 'playwright'), wait = Number(flag(argv, 'wait') ?? 500)
  const json = argv.includes('--json'), given = argv.filter((a) => a !== '--json'), stray = given.find((a) => a.startsWith('--'))
  if (stray) cannot(`unknown option ${stray}`)
  if (!(wait >= 0)) cannot('--wait takes milliseconds')
  let project, playwright, browser
  try { project = readProject(file ? readFileSync(file, 'utf8') : '{}') } catch (e) { cannot(`${file}: ${e.message}`) }
  const targets = (given.length ? given : project.pages).map((t) => (/^[a-z]+:\/\//i.test(t) ? t : existsSync(t) ? pathToFileURL(resolve(t)).href : cannot(`${t} is neither a URL nor a file`)))
  if (!targets.length) cannot('give a URL or an HTML file, or list pages in the project file')
  try { playwright = findPlaywright([folder, process.cwd()].filter(Boolean)) } catch (e) { cannot(`playwright failed to load: ${e.message}`) }
  if (!playwright) cannot(`playwright does not resolve from ${folder ?? process.cwd()}; run this from a project that has it installed, or name one with --playwright`)
  try { browser = await playwright.chromium.launch() } catch (e) { cannot(`the browser did not start: ${String(e.message).split('\n')[0]}`) }
  const notes = [file ? `project file: ${file}` : `no project file (${PROJECT_FILE}) in ${process.cwd()}`, ...(given.length && project.pages.length ? [`the ${project.pages.length} pages of the project file, because pages were given`] : [])]
  return { project, targets, browser, open: openWith(browser, wait), json, notes }
}

async function main(argv) {
  const { project, targets, browser, open, json, notes } = await begin(argv), pages = []
  for (const t of targets) pages.push(await tryPage(open, t, project))
  await browser.close()
  console.log(json ? JSON.stringify({ pages, exceptions: project.exceptions, notLooked: [...NEVER, ...notes] }, null, 1) : report(pages, project, notes))
  process.exitCode = pages.every((p) => p.fine) ? 0 : 1
}
const isMain = () => { try { return realpathSync(process.argv[1]) === fileURLToPath(import.meta.url) } catch { return false } }
if (isMain()) await main(process.argv.slice(2))
