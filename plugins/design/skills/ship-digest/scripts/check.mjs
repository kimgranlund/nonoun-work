#!/usr/bin/env node
// The skill's own check: does the build and the page do what SKILL.md says?
//
//   node scripts/check.mjs                                     the Node checks only (the design gate's row)
//   node scripts/check.mjs <project-with-playwright> [chromium,webkit]   the Node checks, then the page in each engine
//
// Inputs: assets/sample.digest.json (three releases, four learnings), assets/one-release.digest.json (one release, no
// learnings) and, in a checkout of the repository, sdlc's committed sample plugins/sdlc/scripts/fixtures/
// digest-2026-12-19.json (the real day: eight releases, 76 tickets, 129 learnings), and long-token, the sample with a
// 200-character unbroken token in a learning, a ticket title and a link label, built in memory. Each check with a control runs twice: against
// the skill as it is, where it must hold, and against a copy with one behaviour removed by a text edit, where it must
// fail (the negative control). An edit whose text is no longer there is reported BAD, so a control never removes
// nothing. The project path only supplies Playwright (or playwright-core) and its browsers.
import { createRequire } from 'node:module'
import { execFileSync } from 'node:child_process'
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { validate } from '../../fill-worksheet/scripts/schema.mjs'

const here = path.dirname(fileURLToPath(import.meta.url))
const skill = path.join(here, '..')
const args = process.argv.slice(2)
const load = (f) => JSON.parse(readFileSync(f, 'utf8'))
const INPUTS = { sample: path.join(skill, 'assets/sample.digest.json'), 'one-release': path.join(skill, 'assets/one-release.digest.json') }
const fixture = path.join(skill, '../../../sdlc/scripts/fixtures/digest-2026-12-19.json')
if (existsSync(fixture)) INPUTS.fixture = fixture
const DATA = Object.fromEntries(Object.entries(INPUTS).map(([k, f]) => [k, load(f)]))
const TOKEN = 'plugins/sdlc/scripts/' + 'very-long-unbroken-path-segment_'.repeat(6) + '.py'
DATA['long-token'] = (() => { const d = JSON.parse(JSON.stringify(DATA.sample))
  d.learnings[0].observation = `A learning titled by ${TOKEN} overflowed.`; d.learnings[1].evidence = `.sdlc/runtime/tasks/${TOKEN}:3`
  d.tickets[0].title = TOKEN; d.links.push({ label: TOKEN, url: 'https://example.com/' + TOKEN, kind: 'link' }); return d })()
const FEEDBACK = load(path.join(skill, 'references/feedback.schema.json'))
// The version 1 order (docs/specs/ship-digest.md, Decisions) and the collapsed sections the plan's defaults give.
const ORDER = ['numbers', 'clock', 'compare', 'flow', 'releases', 'learned', 'links']
const COLLAPSED = { sample: [], 'one-release': ['compare', 'learned'], fixture: [], 'long-token': [] }
const tmp = mkdtempSync(path.join(os.tmpdir(), 'ship-digest-check-'))

const edit = (text, from, to) => { if (!text.includes(from)) throw new Error(`negative control: the file no longer holds ${JSON.stringify(from)}`); return text.replace(from, to) }
const clone = (x) => JSON.parse(JSON.stringify(x))
const same = (x, y) => JSON.stringify(x) === JSON.stringify(y)
let bad = 0
const say = (ok, line) => { if (!ok) bad++; console.log(`${ok ? 'ok  ' : 'BAD '} ${line}`) }

// A copy of the skill (and the validator it imports) with edits: { 'scripts/build.mjs': (text) => text, ... }.
let copies = 0
const skillCopy = (edits = {}) => {
  const root = path.join(tmp, `c${copies++}`), dir = path.join(root, 'ship-digest')
  for (const d of ['scripts', 'references', 'assets']) cpSync(path.join(skill, d), path.join(dir, d), { recursive: true })
  mkdirSync(path.join(root, 'fill-worksheet/scripts'), { recursive: true })
  cpSync(path.join(skill, '../fill-worksheet/scripts/schema.mjs'), path.join(root, 'fill-worksheet/scripts/schema.mjs'))
  for (const [file, fn] of Object.entries(edits)) { const f = path.join(dir, file); writeFileSync(f, fn(readFileSync(f, 'utf8'))) }
  return dir
}
const builder = async (dir) => import(pathToFileURL(path.join(dir, 'scripts/build.mjs')))

// Every string in the JSON: the only URLs a link on the page may carry.
const strings = (x, out = new Set()) => { if (typeof x === 'string') out.add(x); else if (x && typeof x === 'object') for (const v of Object.values(x)) strings(v, out); return out }
const hrefs = (html) => [...html.matchAll(/<a\b[^>]*\bhref="([^"]*)"/g)].map((m) => m[1].replace(/&amp;/g, '&').replace(/&quot;/g, '"'))
const sectionsOf = (html) => [...html.matchAll(/<section class="sd-section[^"]*" id="sd-\w+" data-section="(\w+)"/g)].map((m) => m[1])
const collapsedOf = (html) => [...html.matchAll(/data-section="(\w+)" data-collapsed/g)].map((m) => m[1])
// Every element that carries a state colour holds the state's word as its own text.
function statesOf(page) {
  const html = page.slice(page.indexOf('<body>'), page.indexOf('<script', page.indexOf('<body>')))
  const all = (html.match(/data-state="/g) || []).length
  const spans = [...html.matchAll(/<span class="sd-state" data-state="([^"]*)">([^<]*)<\/span>/g)]
  const gs = [...html.matchAll(/<g data-kind="ci" data-state="([^"]*)">(.*?)<\/g>/g)]
  const wordless = [...spans.filter((m) => m[1] !== m[2]), ...gs.filter((m) => !m[2].includes(`>${m[1]}</text>`))]
  return { all, matched: spans.length + gs.length, wordless: wordless.length }
}

// ---- Node checks. A control edits a copy of the skill; the check imports that copy.
const NODE = [
  { name: 'every input validates against references/digest.schema.json; a learning without evidence or with an unknown status does not',
    control: { 'references/digest.schema.json': (t) => edit(t, '"required": ["n", "at", "observation", "evidence",', '"required": ["n", "at", "observation",').replace('"enum": ["open", "mitigated", "fixed", "accepted"]', '"type": "string"') },
    fn: async (dir) => { const { problems } = await builder(dir)
      const noEvidence = clone(DATA.sample); delete noEvidence.learnings[0].evidence
      const badStatus = clone(DATA.sample); badStatus.learnings[1].status = 'done'
      return Object.values(DATA).every((d) => problems(d).length === 0) && problems(noEvidence).length > 0 && problems(badStatus).length > 0 } },
  { name: 'each page holds the seven sections in the version 1 order',
    control: { 'scripts/build.mjs': (t) => edit(t, "section('numbers', 1, 'Today in numbers', numbers),", '') },
    fn: async (dir) => { const { page } = await builder(dir)
      return Object.values(DATA).every((d) => JSON.stringify(sectionsOf(page(d))) === JSON.stringify(ORDER)) } },
  { name: 'every link on each page is a URL the input JSON carries',
    control: { 'scripts/build.mjs': (t) => edit(t, 'a(u, issueLabel(u))', "a(u + '#x', issueLabel(u))") },
    fn: async (dir) => { const { page } = await builder(dir)
      return Object.values(DATA).every((d) => { const ok = strings(d), hs = hrefs(page(d)); return hs.length > 0 && hs.every((h) => ok.has(h)) }) } },
  { name: 'sections with nothing to show collapse to one line: no learnings, and one release (nothing to compare)',
    control: { 'scripts/build.mjs': (t) => edit(t, "(rels.length === 1 && `One release", "(false && `One release") },
    fn: async (dir) => { const { page } = await builder(dir)
      return Object.entries(DATA).every(([k, d]) => JSON.stringify(collapsedOf(page(d))) === JSON.stringify(COLLAPSED[k])) &&
        /No learnings in this period\. The collector looked at verifier fails/.test(page(DATA['one-release'])) } },
  { name: 'every state shown in colour also reads as its word (checked, unverified, the status, the CI result)',
    control: { 'scripts/build.mjs': (t) => edit(t, '">${esc(word)}</span>`', '"></span>`') },
    fn: async (dir) => { const { page } = await builder(dir)
      return Object.values(DATA).every((d) => { const s = statesOf(page(d)); return s.all > 0 && s.matched === s.all && s.wordless === 0 }) } },
  { name: 'learnings are capped: at most PER_GROUP cards per status and kind, pins and form data match the cards, and the page says how many it left out',
    control: { 'scripts/build.mjs': (t) => edit(t, 'return c < PER_GROUP', 'return true') },
    fn: async (dir) => { const { page, render, PER_GROUP } = await builder(dir)
      const many = clone(DATA.sample)
      for (let i = 0; i < 40; i++) many.learnings.push({ ...clone(DATA.sample.learnings[0]), n: 5 + i, observation: `repeat ${i}` })
      return [many, ...(DATA.fixture ? [DATA.fixture] : [])].every((d) => {
        const html = page(d), cards = [...html.matchAll(/<li class="sd-learning" data-n="(\d+)"/g)].map((m) => Number(m[1]))
        const pins = [...html.matchAll(/<g class="sd-pin" data-n="(\d+)"/g)].map((m) => Number(m[1]))
        const groups = new Map(); for (const n of cards) { const l = d.learnings.find((x) => x.n === n), k = l.status + l.kind; groups.set(k, (groups.get(k) || 0) + 1) }
        const left = d.learnings.length - cards.length, data = render(d).data.learnings.map((l) => l.n)
        return left > 0 && [...groups.values()].every((c) => c <= PER_GROUP) && html.includes(`${left} left out`) &&
          html.includes(`${left} more learning${left === 1 ? '' : 's'}, not shown as cards`) && same(pins.sort(), [...cards].sort()) && same(data.sort(), [...cards].sort())
      }) } },
  { name: 'a learning whose evidence is a git-ignored path (public false) is marked not public',
    control: { 'scripts/build.mjs': (t) => edit(t, ">not public</span>'", ">'") },
    fn: async (dir) => { const { page } = await builder(dir)
      const d = clone(DATA.sample); d.learnings[1].public = false
      const html = page(d), cardOf = (n) => { const i = html.indexOf(`<li class="sd-learning" data-n="${n}"`); return i < 0 ? '' : html.slice(i, html.indexOf('</li>', i)) }
      return /not public/.test(cardOf(2)) && !/not public/.test(cardOf(1)) } },
  { name: 'the CLI writes the page equal to page(), and writes nothing for an input that does not validate',
    fn: async (dir) => { const { page } = await builder(dir)
      const out = path.join(tmp, 'cli.html'), badIn = path.join(tmp, 'bad.json'), badOut = path.join(tmp, 'bad.html')
      execFileSync('node', [path.join(dir, 'scripts/build.mjs'), INPUTS.sample, out], { stdio: 'ignore' })
      const b = clone(DATA.sample); b.learnings[0].mark = 'maybe'; writeFileSync(badIn, JSON.stringify(b))
      let refused = false; try { execFileSync('node', [path.join(dir, 'scripts/build.mjs'), badIn, badOut], { stdio: 'ignore' }) } catch (e) { refused = e.status === 1 }
      return readFileSync(out, 'utf8') === page(DATA.sample) && refused && !existsSync(badOut) } },
]
for (const c of NODE) for (const run of c.control ? ['module', 'control'] : ['module']) {
  let dir
  try { dir = skillCopy(run === 'control' ? c.control : {}) } catch (e) { say(false, `node     control        ${c.name} (${e.message.slice(0, 80)})`); continue }
  let got = false, note = ''
  try { got = await c.fn(dir) } catch (e) { note = ' (' + String(e.message).split('\n')[0].slice(0, 80) + ')' }
  const want = run === 'module'
  say(got === want, `node     ${want ? 'holds        ' : 'control fails'}  ${c.name}${got === want ? '' : note}`)
}
if (!existsSync(fixture)) console.log(`skip fixture: ${fixture} is not here (outside a checkout of the repository)`)

if (!args[0]) {
  console.log('skip browser: pass a project with Playwright (node scripts/check.mjs <scratch>) to check the page in Chromium and WebKit')
} else {
  const req = createRequire(path.join(path.resolve(args[0]), 'package.json'))
  let pw; try { pw = req('playwright') } catch (e) { pw = req('playwright-core') }
  const engines = (args[1] || 'chromium,webkit').split(',')
  // A page per input in a skill copy with the control's edits; rebuild(d) rewrites the same file for a reload.
  let n = 0
  const build = async (edits, input) => {
    const dir = skillCopy(edits || {}), { page } = await builder(dir), f = path.join(tmp, `p${n++}.html`)
    const put = (d) => writeFileSync(f, page(d)); put(clone(DATA[input]))
    return { url: 'file://' + f, rebuild: put }
  }
  const copied = async (p) => { await p.locator('.fb-copy').click(); await p.waitForFunction(() => window.__copied.length > 0, null, { timeout: 2000 }); return JSON.parse(await p.evaluate(() => window.__copied.at(-1))) }
  const card = (k) => `li.sd-learning[data-n="${k}"]`
  const answer = async (p, k, decision, note) => { if (decision) await p.locator(`${card(k)} input[value="${decision}"]`).check(); if (note != null) await p.locator(`${card(k)} textarea`).fill(note) }
  const shown = (p, k) => p.evaluate((sel) => { const c = document.querySelector(sel); return { d: (c.querySelector('input:checked') || {}).value || null, note: c.querySelector('textarea').value, held: !c.querySelector('.sd-held').hidden } }, card(k))
  const short = (j) => j.entries.map((e) => [e.n, e.decision, e.note])
  const inputs = Object.keys(DATA)

  // name, the inputs, viewport widths, colour schemes, the control's edits, fn(page, ctx, input) -> true when it holds
  const CHECKS = [
    { name: 'no script error and no request beyond the page, light and dark', widths: [1100], schemes: ['light', 'dark'],
      control: { 'assets/feedback.js': (t) => edit(t, ';(function () {', ';(function () { null.x;') },
      fn: async (p, cx) => (await p.locator('section.sd-section').count()) === 7 && cx.errors.length === 0 && cx.requests.length === 0 },
    { name: 'no sideways overflow at 390 px, light and dark, every details open (the wide diagrams scroll inside their box)', widths: [390], schemes: ['light', 'dark'],
      control: { 'assets/digest.css': (t) => edit(t, '.sd-scroll { overflow-x: auto;', '.sd-scroll { overflow-x: visible;') },
      fn: async (p) => p.evaluate(() => { document.querySelectorAll('details').forEach((x) => { x.open = true })
        return document.documentElement.scrollWidth <= innerWidth && document.body.scrollWidth <= innerWidth }) },
    { name: 'a long unbroken token (a learning title, a ticket title, a link label) wraps at 390 px instead of widening the page', only: ['long-token', ...(DATA.fixture ? ['fixture'] : [])], widths: [390], schemes: ['light', 'dark'],
      control: { 'assets/digest.css': (t) => edit(t, 'min-width: 0; overflow-wrap: anywhere; }', 'min-width: 0; }') },
      fn: async (p) => p.evaluate(() => { document.querySelectorAll('details').forEach((x) => { x.open = true })
        return document.documentElement.scrollWidth <= innerWidth && document.body.scrollWidth <= innerWidth }) },
    { name: 'every link on the page is in the input JSON', widths: [1100], schemes: ['light'],
      control: { 'assets/template.html': (t) => edit(t, '<main class="sd-page">', '<main class="sd-page"><a href="https://example.invalid/">x</a>') },
      fn: async (p, cx, input) => { const ok = strings(DATA[input]), hs = await p.locator('a[href]').evaluateAll((as) => as.map((a) => a.getAttribute('href')))
        return hs.length > 0 && hs.every((h) => ok.has(h)) } },
    { name: 'each state reads without colour: every coloured state element holds its word, visible', widths: [390], schemes: ['dark'],
      control: { 'scripts/build.mjs': (t) => edit(t, '">${esc(word)}</span>`', '"></span>`') },
      fn: async (p) => p.evaluate(() => { const els = [...document.querySelectorAll('[data-state]')]
        return els.length > 0 && els.every((e) => e.textContent.includes(e.dataset.state) && (e instanceof SVGElement || e.getBoundingClientRect().width > 0)) }) },
    { name: 'the form round-trips: answers survive a reload through the draft, Copy JSON carries them and validates, Clear empties both', only: ['sample'],
      control: { 'assets/feedback.js': (t) => edit(t, 'localStorage.setItem(key, JSON.stringify(draft))', 'void 0') },
      fn: async (p) => {
        await answer(p, 1, 'ticket', 'add a per-engine time to the report'); await answer(p, 3, 'not-needed'); await answer(p, 4, null, 'only a note')
        await p.reload()
        const one = await shown(p, 1), three = await shown(p, 3), j = await copied(p)
        const want = [[1, 'ticket', 'add a per-engine time to the report'], [3, 'not-needed', ''], [4, null, 'only a note']]
        const revs = await p.locator('li.sd-learning').evaluateAll((cs) => Object.fromEntries(cs.map((c) => [c.dataset.n, c.dataset.revision])))
        const okCopy = validate(FEEDBACK, j).length === 0 && same(short(j), want) && j.skill === 'ship-digest' && j.page === 'nonoun-work/2026-12-19..2026-12-19' &&
          j.entries.every((e) => e.revision === revs[e.n])
        await p.locator('.fb-clear').click(); await p.locator('.fb-clear').click()
        const cleared = await copied(p); await p.reload(); const after = await copied(p)
        return one.d === 'ticket' && one.note === 'add a per-engine time to the report' && three.d === 'not-needed' && okCopy && cleared.entries.length === 0 && after.entries.length === 0 } },
    { name: 'an answer saved for an earlier wording of its learning is held (not shown or copied) and Recover brings it back', only: ['sample'],
      control: { 'assets/feedback.js': (t) => edit(t, 'if (rev.get(n) === a.revision)', 'if (true)') },
      fn: async (p, cx) => {
        await answer(p, 1, 'ticket', 'old note'); await answer(p, 2, 'not-needed')
        const d = clone(DATA.sample); d.learnings[0].observation = 'The design-browser job took most of the 1.0.62 run.'
        await cx.rebuild(d)
        const one = await shown(p, 1), two = await shown(p, 2), j = await copied(p)
        const told = await p.locator(`${card(1)} .sd-held span`).textContent()
        if (one.d || !one.held || !same(short(j), [[2, 'not-needed', '']])) return false
        await p.locator(`${card(1)} .sd-recover`).click()
        const r = await shown(p, 1), j2 = await copied(p), rev = await p.locator(card(1)).getAttribute('data-revision')
        return two.d === 'not-needed' && /Ticket it, note "old note"/.test(told) && r.d === 'ticket' && !r.held && j2.entries[0].revision === rev && j2.entries[0].note === 'old note' } },
    { name: 'where the clipboard is refused, the JSON is shown and selected', only: ['sample'], refuse: true,
      control: { 'assets/feedback.js': (t) => edit(t, 'const fallback = () => { details.open = true; out.focus(); out.select();', 'const fallback = () => {') },
      fn: async (p) => { await p.locator('.fb-copy').click()
        const ok = await p.waitForFunction(() => { const t = document.querySelector('.fb-json textarea'); return t.closest('details').open && document.activeElement === t && t.selectionEnd - t.selectionStart === t.value.length && t.value.length > 0 }, null, { timeout: 2000 }).then(() => true, () => false)
        return ok && /refused/.test(await p.locator('.fb-status').textContent()) } },
  ]

  for (const name of engines) {
    const browser = await pw[name].launch()
    for (const c of CHECKS) for (const run of c.control ? ['module', 'control'] : ['module']) {
      const results = []
      for (const input of c.only || inputs) for (const width of c.widths || [1100]) for (const scheme of c.schemes || ['light']) {
        let built
        try { built = await build(run === 'control' ? c.control : null, input) } catch (e) { results.push(`control (${e.message.slice(0, 80)})`); continue }
        const ctx = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: scheme }), p = await ctx.newPage()
        const cx = { errors: [], requests: [], rebuild: async (d) => { built.rebuild(d); await p.reload() } }
        await ctx.addInitScript((refuse) => { window.__copied = []
          Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: (t) => (refuse ? Promise.reject(new Error('refused')) : (window.__copied.push(t), Promise.resolve())) } }) }, !!c.refuse)
        await ctx.route(/^https?:/, (r) => r.abort())
        p.on('pageerror', (e) => cx.errors.push(String(e)))
        p.on('console', (m) => { if (m.type() === 'error') cx.errors.push(m.text()) })
        p.on('request', (r) => { if (r.url() !== built.url && !r.url().startsWith('data:')) cx.requests.push(r.url()) })
        let got = false
        try { await p.goto(built.url); got = await Promise.race([c.fn(p, cx, input), new Promise((r) => setTimeout(() => r(false), 15000))]) } catch (e) { got = false }
        if (cx.errors.length) got = false
        await ctx.close()
        if (got !== true) results.push(`${input} ${width}px ${scheme}${cx.errors.length ? ` (${cx.errors[0].slice(0, 60)})` : ''}`)
      }
      const held = results.length === 0, want = run === 'module'
      say(held === want, `${name.padEnd(8)} ${want ? 'holds        ' : 'control fails'}  ${c.name}${held === want || !want ? '' : `: ${results.join('; ')}`}`)
    }
    await browser.close()
  }
}
rmSync(tmp, { recursive: true, force: true })
console.log(bad ? `${bad} unexpected` : 'ship-digest check passed')
process.exit(bad ? 1 : 0)
