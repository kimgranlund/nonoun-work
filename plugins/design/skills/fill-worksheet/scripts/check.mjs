#!/usr/bin/env node
import './node-version.mjs';
// The skill's own check: do the build and the page do what SKILL.md says?
//
//   node scripts/check.mjs <project-with-playwright> [chromium,webkit,firefox]   (chromium,webkit without the list)
//
// The project path only supplies Playwright (or playwright-core) and its browsers. Each check with a control runs
// twice: against the skill as it is, where it must hold, and against a copy with one behaviour removed by a text edit,
// where it must fail (the negative control). An edit whose pattern no longer matches is reported BAD, so a control can
// never silently remove nothing. Build checks run once in Node; page checks run in each engine on a page built from
// assets/demo.worksheet.json, with real clicks and keys, and read the JSON the page hands to the clipboard.
// A strict check's control must show what the removed behaviour lets through (`expect`): a false result, a timeout, a
// throw or a page error in a strict control is an invalid control, reported BAD. A defect only some engines have names
// them in `controlIn` (`only` in one of several `controls`), and its control runs in those alone. The field revision cases also rebuild
// their page at the same file URL in the same browser context, so the draft is really there.
import { createRequire } from 'node:module'
import { execFileSync } from 'node:child_process'
import { createServer } from 'node:http'
import { cpSync, existsSync, mkdtempSync, readFileSync, writeFileSync, rmSync } from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { assets, page } from './build.mjs'
import { revisionOf } from './marks.mjs'
import { reconcile } from './reconcile.mjs'
import { validate } from './schema.mjs'

const here = path.dirname(fileURLToPath(import.meta.url))
const skill = path.join(here, '..')
const args = process.argv.slice(2)
if (!args[0]) { console.log('usage: node scripts/check.mjs <project-with-playwright> [chromium,webkit,firefox]'); process.exit(2) }
const req = createRequire(path.join(path.resolve(args[0]), 'package.json'))
let pw; try { pw = req('playwright') } catch (e) { pw = req('playwright-core') }
const engines = (args[1] || 'chromium,webkit').split(',')
const DEMO = JSON.parse(readFileSync(path.join(skill, 'assets/demo.worksheet.json'), 'utf8'))
const FEEDBACK = JSON.parse(readFileSync(path.join(skill, 'schemas/feedback.schema.json'), 'utf8'))
const tmp = mkdtempSync(path.join(os.tmpdir(), 'fill-worksheet-check-'))

const edit = (text, from, to) => { if (!text.includes(from)) throw new Error(`negative control: the file no longer holds ${JSON.stringify(from)}`); return text.replace(from, to) }
const clone = (x) => JSON.parse(JSON.stringify(x))
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b)
let bad = 0
const say = (ok, line) => { if (!ok) bad++; console.log(`${ok ? 'ok  ' : 'BAD '} ${line}`) }

// issues #578 and #579: an interview, two records of two facts and six copy fields; more(spec) edits it
const fieldOf = (s, rec, f) => s.records.find((r) => r.id === rec).fields.find((x) => x.id === f)
const QUESTIONS = ['Year', 'Status', 'Project name', 'Your role', 'Why did you start it?', 'Where did it get stuck?', 'What changed?', 'What would you try next?']
const interview = (more = () => {}) => () => {
  const s = { schema: 1, worksheet: 'interview-probe', round: 1, title: 'Project interviews', dictionaries: clone(DEMO.dictionaries),
    records: ['Harbor', 'Summit'].map((label, i) => ({ id: 'p' + i, label, fields: QUESTIONS.map((q, j) => ({ id: 'q' + j, label: q, kind: j < 2 ? 'fact' : 'copy', ...(j < 2 ? {} : { noSeeds: 'Use your own words.' }) })) })) }
  more(s); return s
}

// issue #580: one record with one field; issue #581: the interview by item, four short fields then four long ones
const single = (more = {}) => interview((s) => { s.records = [{ ...s.records[0], ...more, fields: [s.records[0].fields[0]] }] })
const items = (more = () => {}) => interview((s) => { s.view = 'by-item'
  for (const r of s.records) { r.group = 'Projects'; r.fields.forEach((f, j) => { f.input = j < 4 ? 'short' : 'long' }) }
  more(s) })
const LONG = 'A very long project title about signs, lights and wayfinding for the northern quays and the ferry terminal'
const WRAP_WORD = 'HarborWaterfrontRestorationAndRedevelopment', UNBROKEN = WRAP_WORD.repeat(2)
// a group of one record with one open field and one settled field
const oneMore = (s) => s.records.push({ id: 'solo', label: 'Pier', group: 'Archive', fields: [{ id: 'a', label: 'Year', kind: 'fact' }, { id: 'b', label: 'Status', kind: 'fact', status: 'decided', value: 'archived' }] })

// ---- Build checks, in Node. A control edits a copy of the skill's scripts; the check imports that copy.
let copies = 0
const skillCopy = (edits = {}) => {
  const dir = path.join(tmp, `skill${copies++}`)
  for (const d of ['scripts', 'schemas', 'assets']) cpSync(path.join(skill, d), path.join(dir, d), { recursive: true })
  for (const [file, fn] of Object.entries(edits)) { const f = path.join(dir, file); writeFileSync(f, fn(readFileSync(f, 'utf8'))) }
  return dir
}
const withSeedOnFact = (s) => { s.records[0].fields[0].seeds = [{ id: 'guess', angle: 'What it is', value: '2019–23', basis: ['a guess'] }]; return s }
const BUILD = [
  { name: 'build.mjs refuses a seed on a fact field',
    control: { 'scripts/build.mjs': (t) => edit(t, "if (f.kind === 'fact' && seeds.length) out.push(", 'if (false) out.push(') },
    fn: async (dir) => { const { problems } = await import(pathToFileURL(path.join(dir, 'scripts/build.mjs')))
      return problems(clone(DEMO)).length === 0 && problems(withSeedOnFact(clone(DEMO))).some((p) => /fact field takes no seeds/.test(p)) } },
  { name: 'build.mjs refuses a broken rule (a pattern that does not compile, a rule the spec lacks)',
    control: { 'scripts/build.mjs': (t) => edit(t, "if (r.kind === 'banned-pattern' && !compiles(r.pattern, r.flags))", 'if (false)') },
    fn: async (dir) => { const { problems } = await import(pathToFileURL(path.join(dir, 'scripts/build.mjs')))
      const broken = clone(DEMO); broken.rules.find((r) => r.id === 'no-exclaim').pattern = '(unclosed'
      const unknown = clone(DEMO); unknown.records[0].fields[3].rules.push('no-such-rule')
      return problems(broken).some((p) => /does not compile/.test(p)) && problems(unknown).some((p) => /no-such-rule/.test(p)) } },
  { name: 'schema.mjs refuses feedback that misses a key or adds one, and throws on a keyword it does not know',
    control: { 'scripts/schema.mjs': (t) => edit(t, "for (const k of s.required || []) if (!(k in v)) errors.push(`${at}: missing ${k}`)", '') },
    fn: async (dir) => { const { validate: v } = await import(pathToFileURL(path.join(dir, 'scripts/schema.mjs')))
      const good = { skill: 'fill-worksheet', schema: 1, worksheet: 'w', round: 1, entries: [], overall: { next: null, note: '' }, capturedAt: '2026-12-10T10:00:00.000Z' }
      const missing = clone(good); delete missing.capturedAt
      let threw = false; try { v({ type: 'object', if: {} }, {}) } catch (e) { threw = true }
      return v(FEEDBACK, good).length === 0 && v(FEEDBACK, missing).length > 0 && v(FEEDBACK, { ...good, extra: 1 }).length > 0 && threw } },
  { name: 'the CLI writes the demo as one page equal to page(), and writes nothing for an invalid spec',
    fn: async (dir) => {
      const out = path.join(tmp, 'cli.html'), badSpec = path.join(tmp, 'bad.json'), badOut = path.join(tmp, 'bad.html')
      execFileSync('node', [path.join(dir, 'scripts/build.mjs'), path.join(dir, 'assets/demo.worksheet.json'), out], { stdio: 'ignore' })
      writeFileSync(badSpec, JSON.stringify(withSeedOnFact(clone(DEMO))))
      let refused = false; try { execFileSync('node', [path.join(dir, 'scripts/build.mjs'), badSpec, badOut], { stdio: 'ignore' }) } catch (e) { refused = e.status === 1 }
      return readFileSync(out, 'utf8') === page(DEMO) && refused && !existsSync(badOut) } },
  { name: 'the schema takes a short copy field with a hint and a long fact without seeds, and refuses another size or a hint that is not text',
    expect: 'took a bad size',
    control: { 'schemas/worksheet.schema.json': (t) => edit(t, '"input": { "enum": ["short", "long"],', '"input": { "type": "string",') },
    fn: async (dir) => { const { problems } = await import(pathToFileURL(path.join(dir, 'scripts/build.mjs')))
      const tried = (f, more) => problems(interview((s) => Object.assign(fieldOf(s, 'p0', f), more))())
      if (tried('q2', { input: 'short', placeholder: 'A few words' }).length || tried('q0', { input: 'long' }).length) return 'refused a good field'
      if (!tried('q2', { input: 'tall' }).some((x) => /\.input: must be one of "short", "long"/.test(x))) return 'took a bad size'
      return tried('q0', { placeholder: 2024 }).some((x) => /\.placeholder: expected string/.test(x)) } },
  { name: 'the schema refuses a hint that is not text',
    expect: 'took a number as a hint',
    control: { 'schemas/worksheet.schema.json': (t) => edit(t, '"placeholder": { "type": "string",', '"placeholder": {') },
    fn: async (dir) => { const { problems } = await import(pathToFileURL(path.join(dir, 'scripts/build.mjs')))
      const out = problems(interview((s) => { fieldOf(s, 'p0', 'q0').placeholder = 2024 })())
      return out.length ? out.length === 1 && /\.placeholder: expected string, got number/.test(out[0]) : 'took a number as a hint' } },
  { name: 'the schema takes showKind true or false and refuses it as text',
    expect: 'took text as a boolean',
    control: { 'schemas/worksheet.schema.json': (t) => edit(t, '"showKind": { "type": "boolean",', '"showKind": {') },
    fn: async (dir) => { const { problems } = await import(pathToFileURL(path.join(dir, 'scripts/build.mjs')))
      const tried = (showKind) => problems({ ...interview()(), showKind })
      if (tried(true).length || tried(false).length) return 'refused a boolean'
      return ['true', 'false'].every((v) => tried(v).some((x) => /\$\.showKind: expected boolean, got string/.test(x))) || 'took text as a boolean' } },
  { name: 'the schema takes a record’s flags true or false and refuses it as text',
    expect: 'took text as a boolean',
    control: { 'schemas/worksheet.schema.json': (t) => edit(t, '"flags": { "type": "boolean",', '"flags": {') },
    fn: async (dir) => { const { problems } = await import(pathToFileURL(path.join(dir, 'scripts/build.mjs')))
      const tried = (flags) => problems(single({ flags })())
      if (tried(true).length || tried(false).length) return 'refused a boolean'
      return tried('false').some((x) => /\.flags: expected boolean, got string/.test(x)) || 'took text as a boolean' } },
  { name: 'the schema takes view by-item with record groups, and refuses another view or an empty group',
    expect: 'took another view',
    control: { 'schemas/worksheet.schema.json': (t) => edit(t, '"view": { "enum": ["by-item"],', '"view": {') },
    fn: async (dir) => { const { problems } = await import(pathToFileURL(path.join(dir, 'scripts/build.mjs')))
      if (problems(items()()).length) return 'refused the view'
      if (!problems(items((s) => { s.view = 'cards' })()).some((x) => /\.view: must be one of "by-item"/.test(x))) return 'took another view'
      return ['', ' '].every((g) => problems(items((s) => { s.records[0].group = g })()).some((x) => /\.group: does not match/.test(x))) } },
]
for (const c of BUILD) for (const run of c.control ? ['module', 'control'] : ['module']) {
  let dir
  try { dir = skillCopy(run === 'control' ? c.control : {}) } catch (e) { say(false, `node     control       ${c.name} (${e.message.slice(0, 80)})`); continue }
  let got = false, note = ''
  try { got = await c.fn(dir) } catch (e) { note = ' (' + String(e.message).split('\n')[0].slice(0, 80) + ')' }
  const holds = run === 'module', want = holds || (c.expect || false)
  say(got === want, `node     ${holds ? 'holds        ' : 'control fails'}  ${c.name}${got === want && (holds || !c.expect) ? '' : ` (saw: ${got})` + note}`)
}

// ---- Page checks, in each engine.
const A = assets()
let n = 0
// the page's URL, and rebuild(spec): the same file again, with the same asset edits, from another edit of the demo spec
const build = ({ spec = (s) => s, ...edits } = {}) => {
  const a = { ...A }; for (const [k, fn] of Object.entries(edits)) a[k] = fn(a[k])
  const f = path.join(tmp, `p${n++}.html`)
  const put = (sp) => writeFileSync(f, page(sp(clone(DEMO)), a))
  put(spec)
  return { url: 'file://' + f, rebuild: put }
}
const field = (rec, f) => `fieldset[data-record="${rec}"][data-field="${f}"]`
const choose = (p, rec, f, value) => p.locator(`${field(rec, f)} input[type=radio][value="${value}"]`).check()
const own = async (p, rec, f, text) => { await choose(p, rec, f, 'own'); const i = p.locator(`${field(rec, f)} .fw-input`); await i.click(); await i.pressSequentially(text) }
// the JSON the page writes to the clipboard (the stub in the init script below keeps it)
const copied = async (p) => { await p.locator('.fb-copy').click(); await p.waitForFunction(() => window.__copied.length > 0, null, { timeout: 2000 }); return JSON.parse(await p.evaluate(() => window.__copied.at(-1))) }
const entry = (j, rec, f) => j.entries.find((e) => e.record === rec && e.field === f)
// what one field shows: its checked radio, its own text, its held notice and its revision
const seen = async (p, rec, f) => { const fs = p.locator(field(rec, f))
  return { choice: (await fs.locator('input[type=radio]:checked').evaluateAll((xs) => xs.map((x) => x.value)))[0] || null,
    text: await fs.locator('.fw-input').inputValue(), held: await fs.locator('.fw-held').count(),
    told: (await fs.locator('.fw-held').allTextContents()).join(' '), revision: await fs.getAttribute('data-revision'),
    label: await fs.locator('.fw-label').textContent() } }
const relabel = (rec, f, label, more = {}) => (s) => { Object.assign(fieldOf(s, rec, f), { label }, more); return s }
const preview = (p) => p.locator('.fb-json textarea').inputValue()
const clearAll = async (p) => { await p.locator('.fb-clear').click(); await p.locator('.fb-clear').click() }
const OLD = 'Lights on the quay'
const noted = (p, rec, f, text) => p.locator(`${field(rec, f)} .fw-note input`).fill(text)
const sumOf = (p) => p.locator('.fb-sum').textContent()
// what the preview and the clipboard hold for one field; false when they disagree
const both = async (p, rec, f) => { const j = await copied(p), a = entry(j, rec, f), b = entry(JSON.parse(await preview(p)), rec, f)
  return eq(a, b) && validate(FEEDBACK, j).length === 0 ? a || null : false }
// issue #430: two field ids that joined with "--" to one name; the second id is a parameter
const pairSpec = (second, more = {}) => ({ schema: 1, worksheet: 'listing-' + second, round: 1, title: 'Listing', dictionaries: clone(DEMO.dictionaries), records: [
  { id: 'store--en', label: 'English', fields: [{ id: 'title', label: 'Title', kind: 'fact', dictionaries: ['organisations'], ...more }] },
  { id: 'store', label: 'Store', fields: [{ id: second, label: 'English title', kind: 'fact', dictionaries: ['organisations'], ...more }] },
] })
// issue #431: Status settled as `status`, in the whole demo or alone; its own worksheet id, so no draft is shared
const settledSpec = (status, alone) => (s) => { fieldOf(s, 'harbour-lights', 'status').status = status; s.worksheet = `settled-${status}-${alone ? 'alone' : 'mixed'}`
  if (alone) { s.records = [s.records[0]]; s.records[0].fields = s.records[0].fields.filter((f) => f.id === 'status') } return s }
const TIDE = [{ dictionary: 'organisations', id: 'org-tidewater', text: 'Tidewater Port Authority' }]
// Client holds "Client Ti today" with the caret after "Ti" and the list open on its first match
const midText = async (p) => { await choose(p, 'harbour-lights', 'client', 'own'); const i = p.locator(`${field('harbour-lights', 'client')} .fw-input`)
  await i.fill('Client Ti today'); await i.evaluate((e) => { e.focus(); e.setSelectionRange(9, 9) }); await p.keyboard.press('ArrowDown'); return i }

// issue #593: showKind, two length limits and a long label
const labelled = (make) => make((s) => { s.showKind = true; Object.assign(fieldOf(s, 'p0', 'q0'), { constraints: { maxLength: 20 } }); Object.assign(fieldOf(s, 'p0', 'q2'), { label: LONG, constraints: { maxLength: 40 } }) })
// A field's label against the panel as painted. WebKit can paint a fieldset's background from below its box's top, so
// the top comes from pixels: a column in the right padding, clear of the text and the round corner. A top
// between two pixels paints one blended row, so a distance from it holds within 1.5 px.
const panelOf = async (p, rec, f) => {
  const fs = p.locator(field(rec, f)); await fs.evaluate((e) => window.scrollTo(0, window.scrollY + e.getBoundingClientRect().top - 40))
  const m = await fs.evaluate((e) => { const r = e.getBoundingClientRect(), lg = e.querySelector('legend'), cs = getComputedStyle(e), pad = parseFloat(cs.paddingTop), side = parseFloat(cs.paddingLeft)
    const parts = [...lg.children].flatMap((c) => { const g = document.createRange(); g.selectNodeContents(c); return [c.getBoundingClientRect(), ...g.getClientRects()] })
    const next = lg.nextElementSibling.getBoundingClientRect()
    return { x: Math.round(r.right) - 16, y: Math.floor(r.top) - 8, pad, label: lg.querySelector('.fw-label').getBoundingClientRect().top, gap: next.top - Math.max(...[...lg.children].map((c) => c.getBoundingClientRect().bottom)),
      top: Math.min(...parts.map((q) => q.top)), inside: parts.every((q) => q.left >= r.left + side - 1 && q.right <= r.right - side + 1 && q.bottom <= next.top) } })
  const shot = (await p.screenshot({ clip: { x: m.x, y: m.y, width: 1, height: 60 } })).toString('base64')
  const row = await p.evaluate(async (b64) => { const i = new Image(); i.src = 'data:image/png;base64,' + b64; await i.decode()
    const c = document.createElement('canvas'); c.width = 1; c.height = i.height; const g = c.getContext('2d'); g.drawImage(i, 0, 0)
    const d = g.getImageData(0, 0, 1, i.height).data, at = (y) => d.slice(y * 4, y * 4 + 4).join(), panel = at(i.height - 1)
    let y = i.height - 1; while (y > 0 && at(y - 1) === panel) y--; return y }, shot)
  if (!row) throw new Error('no edge of the panel in the picture')
  const painted = m.y + row
  return { pad: m.pad, gap: m.gap, label: m.label - painted, inside: m.inside && m.top >= painted + m.pad - 1.5 }
}

// issue #428: Years with a constraint the text "2" breaks as `broken`. Blank text is no answer in any place that shows one.
async function blankAnswer(p, broken) {
  const at = ['harbour-lights', 'years'], fs = p.locator(field(...at)), i = fs.locator('.fw-input'), live = fs.locator('.fw-live')
  const state = async () => ({ e: await both(p, ...at), live: await live.getAttribute('data-state'), breaks: await live.getAttribute('data-breaks'), said: await live.textContent(), answered: await fs.getAttribute('data-answered'), sum: await sumOf(p) })
  const pending = (x) => x.e === null && x.live === '' && x.breaks === '' && x.said === '' && x.answered === 'false' && /^Answer the fields above/.test(x.sum)
  await choose(p, ...at, 'own')
  const opened = await state()
  if (opened.e && opened.e.decision === 'own') return 'empty write'
  await i.pressSequentially('2'); const two = await state()
  await i.fill('2024'); const year = await state()
  await i.evaluate((e) => { e.focus(); e.setSelectionRange(4, 4) }); for (let k = 0; k < 4; k++) await i.press('Backspace')
  const cleared = await state()
  await i.fill('    '); const spaces = await state()
  await i.fill(''); await noted(p, ...at, 'not in the contract')
  await p.reload()
  const note = await state()
  await noted(p, ...at, ''); await choose(p, ...at, 'unknown'); const unknown = await state()
  await choose(p, ...at, 'drop'); const drop = await state()
  return [opened, cleared, spaces].every(pending) &&
    two.e.decision === 'own' && two.e.value === '2' && eq(two.e.breaks, [broken]) && two.live === 'fail' && two.breaks === broken && /^1 of 7 open fields answered: 1 written\. 1 break a check\.$/.test(two.sum) &&
    year.e.decision === 'own' && year.e.value === '2024' && eq(year.e.breaks, []) && year.live === 'pass' && year.answered === 'true' &&
    eq(note.e, { record: at[0], field: at[1], revision: note.e.revision, decision: null, value: null, from: null, refs: [], breaks: [], note: 'not in the contract' }) && note.live === '' && note.answered === 'false' && /^0 of 7 open fields answered\.$/.test(note.sum) &&
    unknown.e.decision === 'unknown' && unknown.e.value === null && drop.e.decision === 'drop' && drop.e.value === null
}

// issue #578: six lines for an answer, and what a field's editor is
const SIX = ['It began on the quay.', 'Nobody could read the signs.', '', 'We drew three of them again.', 'The night shift tried them.', 'Then the port asked for more.'].join('\n')
const editor = (p, rec, f) => p.locator(`${field(rec, f)} .fw-input`)
const shape = (p, rec, f) => editor(p, rec, f).evaluate((e) => ({ tag: e.tagName, rows: e.rows || 0, hint: e.placeholder, spell: e.spellcheck, name: e.getAttribute('aria-label'), height: e.clientHeight, need: e.scrollHeight }))
const sized = (f, more) => (s) => Object.assign(fieldOf(s, 'p0', f), more)
// the whole text in the editor, the draft's preview and the clipboard: true, or what went wrong
const whole = async (p, rec, f, text, decision) => {
  if (await editor(p, rec, f).inputValue() !== text) return 'line breaks lost'
  const e = await both(p, rec, f)
  return !!e && e.value === text && e.decision === decision
}
const frames = (p) => p.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(r)))))

// T-1378: one field in its places; the text each place shows, what it says, and the frames of its templates
const inPlace = (places, templates, more = {}) => () => ({ schema: 1, worksheet: 'places-probe', round: 1, title: 'Places', templates, records: [{ id: 'r', label: 'Card', fields: [{ id: 'q', label: 'Heading', kind: 'copy', noSeeds: 'Write it.', places, ...more }] }] })
const allowing = (list, label = 'State') => interview((s) => { s.records = [{ ...s.records[0], fields: [{ ...s.records[0].fields[0], label, constraints: { enum: list } }] }] })
const shownIn = (p) => p.evaluate(() => [...document.querySelectorAll('.fw-place-view')].map((v) => { const f = v.querySelector('iframe'); return (f ? [...f.contentDocument.getElementsByTagName('p')].find((e) => e.hasAttribute('data-value')) : v.firstChild).textContent }))
// templates whose data-value is no element in the frame: set apart, plain text, dropped by the parser, inside an attribute
const NO_SLOT = ['<template><p data-value></p></template>', '<textarea><p data-value></p></textarea>', '<title><p data-value></p></title>', '<div><td data-value></td></div>', '<p title="<b data-value>">x</p>']
const BROKEN = (t) => edit(t, 'function look(t) {', "function look(t) { throw new Error('planted');")
// T-1379: three assumptions and a fact; more(spec) edits them
const assumed = (more = () => {}) => () => { const s = { schema: 1, worksheet: 'assumed-probe', round: 1, title: 'Is this right?', showKind: true, records: [{ id: 'r', label: 'Shop', fields: [
  ...['Guests', 'Returns', 'News'].map((label, i) => ({ id: 'a' + i, label, kind: 'assumption', says: `${label} are as they are.`, sure: ['low', 'medium', 'high'][i], source: `Screen ${i}`, alternatives: [{ id: 'less', value: `Fewer ${label}.` }, { id: 'more', value: `More ${label}.` }] })),
  { id: 'year', label: 'Year', kind: 'fact' }] }] }; more(s); return s }
const toldIn = (p) => p.locator('.fw-place-said').allTextContents()
const framed = async (p) => { await p.waitForFunction(() => [...document.querySelectorAll('.fw-place-frame')].every((f) => f.contentDocument && f.contentDocument.getElementsByTagName('p').length), null, { timeout: 4000 }); await frames(p) }
const write = async (p, text) => { await choose(p, 'r', 'q', 'own'); await editor(p, 'r', 'q').fill(text); await frames(p) }
const ranNothing = async (p) => { await write(p, 'Lights'); await p.waitForTimeout(400); return await p.evaluate(() => window.__ran === undefined) || 'a script ran' }
// The outside: what a template asks for and gets. A browser also reports a request that a policy stopped, so only a hit counts.
const HITS = [], outside = createServer((q, r) => { HITS.push(q.url); r.end() })
await new Promise((r) => outside.listen(0, '127.0.0.1', r))
const OUT = `http://127.0.0.1:${outside.address().port}`
// A type of one glyph, a box two em wide, for each ASCII character: at 10 px every character is 20 px wide in every engine.
const WIDE = "@font-face { font-family: W; src: url(data:font/ttf;base64,AAEAAAAKAIAAAwAgT1MvMl4TYHUAAACsAAAAYGNtYXAAXwGeAAABDAAAAOpnbHlmA74PFAAAAfgAAAAiaGVhZGYeQ6EAAAIcAAAANmhoZWEKKgfTAAACVAAAACRobXR4D6AAAAAAAngAAAAIbG9jYQARAAAAAAKAAAAABm1heHAABAAFAAACiAAAACBuYW1lAEcQkwAAAqgAAAA4cG9zdAADAAAAAALgAAAAIAAEB9ABkAAFAAACigJYAAAASwKKAlgAAAFeADIA+gAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAABOT05FAEAAIAB+AyD/OAAAAyAAyAAAAAEAAAAAAfQCvAAAACAAAQAAAAEAAwABAAAADAAEAN4AAAAEAAQAAQAAAH7//wAAACD//wAAAAEABAAAAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQAAAAEAAAAABwgCvAADAAABAQEBAAAAAAcIAAAAAAK8AAD9RAAAAAEAAAABAADgqPtRXw889QADA+gAAAAAAAAAAAAAAAAAAAAAAAAAAAcIArwAAAAIAAIAAAAAAAAAAQAAAyD/OAAAB9AAAADIBwgAAQAAAAAAAAAAAAAAAAAAAAIH0AAAB9AAAAAAAAAAEQAAAAEAAAACAAQAAQAAAAAAAQAAAAAAAAAAAAAAAAAAAAAAAAAEADYAAwABBAkAAQACAAAAAwABBAkAAgACAAAAAwABBAkABAACAAAAAwABBAkABgACAAAAVwADAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA) } p { font: 10px/12px W; margin: 0 } "
// label, the template's styles, what the place says of "Lights on it now", its width and its lines; at 160 px the text takes three lines
const LOST = (text) => `Cut off: “${text}” does not show in full.`
const FITS = [
  ['dots', 'p { white-space: nowrap; overflow: hidden; text-overflow: ellipsis }', LOST('on it now'), 160, 1],
  ['clamp', 'p { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden }', LOST('now'), 160, 2],
  ['fixed', '.c { height: 24px; overflow: hidden }', LOST('now'), 160, 2],
  ['edge', 'p { white-space: nowrap }', LOST('on it now'), 160, 1],
  ['left', 'p { white-space: nowrap; direction: rtl }', LOST('Lights on'), 160, 1],
  ['top', '.c { height: 24px; overflow: hidden; display: flex; align-items: flex-end } p { width: 160px }', LOST('Lights'), 160, 2],
  ['above', 'p { margin-top: -12px }', LOST('Lights'), 160, 3],
  ['below', 'p { margin-top: 588px }', LOST('on it now'), 160, 3],
  ['none', 'p { display: none }', LOST('Lights on it now'), 160, 3],
  ['open', '', 'Too long for this place. Lines: 3 of 2.', 160, 2],
  ['half', '.c { width: 319.5px; overflow: hidden } p { white-space: nowrap }', 'Fits. Lines: 1 of 1.', 330, 1],
  ['halfleft', '.c { width: 319.5px; overflow: hidden; direction: rtl } p { white-space: nowrap }', 'Fits. Lines: 1 of 1.', 330, 1],
  ['tight', '.c { height: 24px; overflow: hidden } p { line-height: 8px }', 'Fits. Lines: 3 of 3.', 160, 3],
  ['sideways', '.c { height: 10px; overflow-x: clip }', 'Fits. Lines: 3 of 3.', 160, 3],
  ['down', '.c { width: 100px; overflow-y: clip } p { white-space: nowrap }', 'Fits. Lines: 1 of 1.', 330, 1],
]

// name, the spec or asset edits the check needs, what the control removes, and fn(page, ctx) -> true when it holds
const CHECKS = [
  { name: 'the built page makes no request beyond itself',
    control: { template: (t) => edit(t, '</head>', '<link rel="stylesheet" href="https://example.invalid/x.css"></head>') },
    fn: async (p, c) => (await p.locator('fieldset.fw-field').count()) === 8 && c.requests.length === 0 && c.errors.length === 0 },
  { name: 'a fact field shows its candidates, Write my own, Don’t know yet and Drop, and no seed (even one the spec carries)',
    spec: withSeedOnFact,
    control: { marks: (t) => edit(t, "(f.kind === 'copy' ? f.seeds || [] : [])", '(f.seeds || [])') },
    fn: async (p) => { const values = await p.locator(`${field('harbour-lights', 'years')} input[type=radio]`).evaluateAll((xs) => xs.map((x) => x.value))
      return eq(values, ['opt:contract', 'opt:old-site', 'own', 'unknown', 'drop']) && await p.locator(`${field('harbour-lights', 'years')} .fw-seed`).count() === 0 &&
        await p.locator(`${field('harbour-lights', 'descriptor')} .fw-seed .fw-draft`).count() === 3 } },
  { name: 'a rule failure shows on typed text, live, and clears when the text passes',
    control: { js: (t) => edit(t, "const hit = res.filter(([, re]) => re.test(v))", 'const hit = res.filter(() => false)') },
    fn: async (p) => { await own(p, 'harbour-lights', 'heading', 'A world-class harbour')
      const live = p.locator(`${field('harbour-lights', 'heading')} .fw-live`)
      const failing = [await live.getAttribute('data-state'), await live.getAttribute('data-breaks'), await live.textContent()]
      await p.locator(`${field('harbour-lights', 'heading')} .fw-input`).fill('Lights for a working harbour')
      return failing[0] === 'fail' && failing[1] === 'no-hype' && /hype word.*world-class/i.test(failing[2]) && await live.getAttribute('data-state') === 'pass' } },
  { name: 'the seeds are checked too: the draft with a hype word shows it',
    control: { js: (t) => edit(t, 'showCheck(c, breaks(o.value, f), false)', 'showCheck(c, [], false)') },
    fn: async (p) => { const states = await p.locator(`${field('harbour-lights', 'descriptor')} .fw-seed .fw-check`).evaluateAll((xs) => xs.map((x) => x.dataset.state + ':' + x.dataset.breaks))
      return eq(states, ['pass:', 'pass:', 'fail:no-hype']) } },
  { name: 'an autocomplete pick returns its id, and the JSON carries it',
    control: { js: (t) => edit(t, 's.refs.push({ dictionary: it.dictionary, id: it.id, text: it.text })', 'void 0') },
    fn: async (p) => { await own(p, 'fjord-archive', 'role', 'Design r')
      const opts = await p.locator(`${field('fjord-archive', 'role')} [role=option]`).allTextContents()
      await p.keyboard.press('ArrowDown'); await p.keyboard.press('Enter')
      const e = entry(await copied(p), 'fjord-archive', 'role')
      return opts.length === 1 && /^Design researcher/.test(opts[0]) && e.value === 'Design researcher' && e.decision === 'own' &&
        eq(e.refs, [{ dictionary: 'roles', id: 'r-design-research', text: 'Design researcher' }]) } },
  { name: 'a first mention is prompted for its text, and Add it puts it in',
    control: { js: (t) => edit(t, 'x.first.hidden = !due.length;', 'x.first.hidden = true;') },
    fn: async (p) => { await own(p, 'harbour-lights', 'descriptor', 'Signs for Tide')
      await p.locator(`${field('harbour-lights', 'descriptor')} [role=option]`).first().click()
      const first = p.locator(`${field('harbour-lights', 'descriptor')} .fw-first`)
      if (!await first.isVisible() || !/operator of the northern quays/.test(await first.textContent())) return false
      await first.getByRole('button', { name: 'Add it' }).click()
      const e = entry(await copied(p), 'harbour-lights', 'descriptor')
      return e.value === 'Signs for Tidewater Port Authority, the operator of the northern quays' && e.refs[0].id === 'org-tidewater' && !await first.isVisible() } },
  { name: 'Edit keeps the origin: the entry is an edit from the seed',
    control: { js: (t) => edit(t, "s.choice = 'own'; s.from = o.id;", "s.choice = 'own'; s.from = null;") },
    fn: async (p) => { await p.locator(`${field('fjord-archive', 'descriptor')} .fw-seed[data-opt="changed"] .fw-edit`).click()
      await p.keyboard.press('End'); await p.keyboard.type(' for the Trust')
      const e = entry(await copied(p), 'fjord-archive', 'descriptor')
      return e.decision === 'edit' && e.from === 'changed' && e.value === 'Put forty years of boxed letters online in one season for the Trust' &&
        /Edited from the draft/.test(await p.locator(`${field('fjord-archive', 'descriptor')} .fw-origin`).textContent()) } },
  { name: 'the copied JSON validates against schemas/feedback.schema.json and holds every kind of answer',
    control: { fbjs: (t) => edit(t, 'capturedAt: new Date().toISOString(),', 'captured: new Date().toISOString(),') },
    fn: async (p) => {
      await choose(p, 'harbour-lights', 'years', 'opt:contract')
      await choose(p, 'harbour-lights', 'client', 'unknown')
      await choose(p, 'fjord-archive', 'years', 'drop')
      await p.locator(`${field('fjord-archive', 'years')} .fw-note input`).fill('no record of the dates')
      await p.locator('section.fw-record[data-record="fjord-archive"] .fw-flag input[value="merge"]').check()
      await p.locator('section.fw-record[data-record="fjord-archive"] .fw-flag-note').fill('merge into harbour-lights')
      await p.locator('.fb-overall input[value="draft"]').check()
      const j = await copied(p), errs = validate(FEEDBACK, j)
      return errs.length === 0 && j.skill === 'fill-worksheet' && j.worksheet === 'demo-studio-projects' && j.round === 1 && j.overall.next === 'draft' &&
        eq(entry(j, 'harbour-lights', 'years'), { record: 'harbour-lights', field: 'years', revision: revisionOf(fieldOf(DEMO, 'harbour-lights', 'years')), decision: 'approve', value: '2019–22', from: 'contract', refs: [], breaks: [], note: '' }) &&
        entry(j, 'harbour-lights', 'client').decision === 'unknown' && entry(j, 'fjord-archive', 'years').note === 'no record of the dates' &&
        eq(entry(j, 'fjord-archive', '*'), { record: 'fjord-archive', field: '*', decision: 'merge', note: 'merge into harbour-lights' }) && j.entries.length === 4 } },
  ...[['revision', { js: (t) => edit(t, 'revision: REV.get(keyOf(rec, f)), decision', 'decision') }], ['fingerprint', { fbjs: (t) => edit(t, 'p.fingerprint = window.fwMarks.fingerprintOf(p);', '') }]].map(([what, control]) => (
  { name: `the copied JSON carries a ${what}: reconcile reads it as whole, with every field entry at the revision the page shows`, strict: true, expect: 'no ' + what, control,
    fn: async (p) => {
      await choose(p, 'harbour-lights', 'years', 'opt:contract'); await own(p, 'fjord-archive', 'role', 'Lead')
      await noted(p, 'harbour-lights', 'client', 'ask Ines'); await p.locator('.fb-overall input[value="apply"]').check()
      const j = await copied(p), out = reconcile(DEMO, j)
      if (j.entries.some((e) => !e.revision)) return 'no revision'
      if (!j.fingerprint) return 'no fingerprint'
      const shown = await p.locator('fieldset').evaluateAll((xs) => Object.fromEntries(xs.map((x) => [x.dataset.record + '/' + x.dataset.field, x.dataset.revision])))
      return out.paste.state === 'whole' && j.entries.length === 3 && j.entries.every((e) => e.revision === shown[e.record + '/' + e.field]) &&
        eq(out.apply.map((e) => e.field), ['years']) && out.disputes.length === 0 && out.authored.every((a) => a.held === null) } })),
  { name: 'where the clipboard is refused, the JSON is shown and selected',
    refuse: true,
    control: { fbjs: (t) => edit(t, 'const fallback = () => { details.open = true; out.focus(); out.select();', 'const fallback = () => {') },
    fn: async (p) => { await p.locator('.fb-copy').click()
      const ok = await p.waitForFunction(() => { const t = document.querySelector('.fb-json textarea'); return t.closest('details').open && document.activeElement === t && t.selectionEnd - t.selectionStart === t.value.length && t.value.length > 0 }, null, { timeout: 2000 }).then(() => true, () => false)
      return ok && /refused/.test(await p.locator('.fb-status').textContent()) } },
  { name: 'decided fields stay hidden until asked for',
    control: { css: (t) => edit(t, '.fw-open-only [data-fw-decided] { display: none !important; }', '') },
    fn: async (p) => { const status = p.locator(field('harbour-lights', 'status')), before = await status.isVisible()
      await p.getByLabel('Show decided fields (1)').check()
      return !before && await status.isVisible() && /Decided: archived/.test(await status.textContent()) } },
  { name: 'the draft survives a reload',
    control: { fbjs: (t) => edit(t, 'localStorage.setItem(key, JSON.stringify(draft))', 'void 0') },
    fn: async (p) => { await choose(p, 'harbour-lights', 'years', 'opt:old-site'); await own(p, 'harbour-lights', 'heading', 'Lights on the quay')
      await p.reload()
      const j = await copied(p)
      return entry(j, 'harbour-lights', 'years').from === 'old-site' && entry(j, 'harbour-lights', 'heading').value === 'Lights on the quay' &&
        await p.locator(`${field('harbour-lights', 'heading')} .fw-input`).inputValue() === 'Lights on the quay' } },
  { name: 'a relabelled field under the same id holds its saved answer (not shown, counted, previewed or copied), its neighbour restores, Recover brings it back',
    strict: true, expect: 'leaked',
    control: { js: (t) => edit(t, 'const same = s.revision === REV.get(k);', 'const same = true;') },
    fn: async (p, cx) => {
      await choose(p, 'harbour-lights', 'years', 'opt:contract'); await own(p, 'harbour-lights', 'heading', OLD)
      await p.reload()
      const y0 = await seen(p, 'harbour-lights', 'years'), h0 = await seen(p, 'harbour-lights', 'heading')
      if (y0.choice !== 'opt:contract' || h0.choice !== 'own' || h0.text !== OLD || h0.held !== 0) return 'unchanged reload lost the answers'
      await cx.rebuild(relabel('harbour-lights', 'heading', 'Heading on the harbour page'))
      const h = await seen(p, 'harbour-lights', 'heading'), y = await seen(p, 'harbour-lights', 'years'), j = await copied(p), pv = await preview(p)
      if (h.label !== 'Heading on the harbour page') return 'not rebuilt'
      if (h.choice === 'own' || h.text === OLD || entry(j, 'harbour-lights', 'heading') || pv.includes(OLD)) return 'leaked'
      const sum = await p.locator('.fb-sum').textContent()
      const held = h.held === 1 && /changed since/.test(h.told) && h.told.includes(OLD) && h.choice === null && h.revision !== h0.revision &&
        y.choice === 'opt:contract' && y.held === 0 && y.revision === y0.revision && entry(j, 'harbour-lights', 'years').from === 'contract' &&
        j.entries.length === 1 && validate(FEEDBACK, j).length === 0 && /^1 of 7 open fields answered: 1 approved\.$/.test(sum)
      await p.reload()
      const again = await seen(p, 'harbour-lights', 'heading'), j2 = await copied(p)
      await p.locator(`${field('harbour-lights', 'heading')} .fw-held-recover`).click()
      const focused = await p.evaluate(() => !!document.activeElement.closest('fieldset[data-field="heading"]'))
      const back = await seen(p, 'harbour-lights', 'heading'), j3 = await copied(p)
      await p.reload()
      const kept = await seen(p, 'harbour-lights', 'heading')
      return held && again.held === 1 && !entry(j2, 'harbour-lights', 'heading') &&
        back.choice === 'own' && back.text === OLD && back.held === 0 && entry(j3, 'harbour-lights', 'heading').value === OLD && focused &&
        kept.choice === 'own' && kept.held === 0 } },
  { name: 'a changed option text under the same id and an unbumped revision is held, Recover asks for a fresh choice, and an Edit from it loses its origin',
    strict: true, expect: 'leaked',
    spec: (s) => { fieldOf(s, 'harbour-lights', 'years').revision = 'years-1'; fieldOf(s, 'harbour-lights', 'client').revision = 'client-1'; return s },
    control: { js: (t) => edit(t, 'if (same && kept(s, f)) {', 'if (same) {') },
    fn: async (p, cx) => {
      await choose(p, 'harbour-lights', 'years', 'opt:contract')
      await p.locator(`${field('harbour-lights', 'client')} .fw-cand[data-opt="invoice"] .fw-edit`).click(); await p.keyboard.press('End'); await p.keyboard.type(' (TPA)')
      await p.reload()
      if ((await seen(p, 'harbour-lights', 'years')).choice !== 'opt:contract') return 'unchanged reload lost the answer'
      const c0 = entry(await copied(p), 'harbour-lights', 'client')
      await cx.rebuild((s) => { const f = fieldOf(s, 'harbour-lights', 'years'); f.revision = 'years-1'; f.candidates[0].value = '2019–23'
        const c = fieldOf(s, 'harbour-lights', 'client'); c.revision = 'client-1'; c.candidates[0].value = 'Tidewater Port Authority Ltd'; return s })
      const y = await seen(p, 'harbour-lights', 'years'), j = await copied(p), c = entry(j, 'harbour-lights', 'client')
      const origin = await p.locator(`${field('harbour-lights', 'client')} .fw-origin`).isVisible()
      if (!(await p.locator(field('harbour-lights', 'years')).textContent()).includes('2019–23')) return 'not rebuilt'
      if (y.choice === 'opt:contract' || entry(j, 'harbour-lights', 'years')) return 'leaked'
      const held = y.held === 1 && y.told.includes('2019–22') && y.revision === 'years-1' && j.entries.length === 1 &&
        c0.decision === 'edit' && c0.from === 'invoice' && c.decision === 'own' && c.from === null && c.value === 'Tidewater Port Authority (TPA)' && !origin
      await p.locator(`${field('harbour-lights', 'years')} .fw-held-recover`).click()
      const r = await seen(p, 'harbour-lights', 'years'), j2 = await copied(p)
      const told = await p.locator(`${field('harbour-lights', 'years')} .fw-held-done`).textContent()
      await choose(p, 'harbour-lights', 'years', 'own')
      const e = entry(await copied(p), 'harbour-lights', 'years')
      return held && r.choice === null && r.held === 0 && r.text === '2019–22' && !entry(j2, 'harbour-lights', 'years') && /choose again/.test(told) &&
        e.decision === 'own' && e.value === '2019–22' && eq(e.breaks, []) } },
  { name: 'an explicit revision wins over the label: kept through a relabel, held when bumped, and Discard drops it for good',
    strict: true, expect: 'held',
    control: { marks: (t) => edit(t, 'revisionOf = (f) => f.revision ||', 'revisionOf = (f) =>') },
    fn: async (p, cx) => {
      await choose(p, 'fjord-archive', 'role', 'opt:profile'); await p.reload()
      await cx.rebuild(relabel('fjord-archive', 'role', 'The studio’s role on it'))
      const r = await seen(p, 'fjord-archive', 'role')
      if (r.label !== 'The studio’s role on it') return 'not rebuilt'
      if (r.held === 1) return 'held'
      await cx.rebuild(relabel('fjord-archive', 'role', 'The studio’s role on it', { revision: 'role-2' }))
      const b = await seen(p, 'fjord-archive', 'role'), j = await copied(p)
      await p.locator(`${field('fjord-archive', 'role')} .fw-held-discard`).focus(); await p.keyboard.press('Enter')
      const d = await seen(p, 'fjord-archive', 'role'); await p.reload()
      const after = await seen(p, 'fjord-archive', 'role'), j2 = await copied(p)
      return r.choice === 'opt:profile' && r.revision === 'role-1' && b.held === 1 && b.choice === null && b.revision === 'role-2' && /Design lead/.test(b.told) &&
        !entry(j, 'fjord-archive', 'role') && d.held === 0 && d.choice === null && after.held === 0 && after.choice === null && j2.entries.length === 0 } },
  { name: 'a draft saved before revisions is held per field, never applied; record flags and the overall block stay',
    strict: true, expect: 'leaked',
    control: { js: (t) => edit(t, 'const same = s.revision === REV.get(k);', 'const same = true;') },
    fn: async (p) => {
      await p.evaluate(() => localStorage.setItem('fill-worksheet:demo-studio-projects:1', JSON.stringify({
        fields: { 'harbour-lights/years': { choice: 'opt:contract', from: null, text: '', refs: [], note: '' },
          'harbour-lights/client': { choice: 'unknown', from: null, text: '', refs: [], note: 'ask the client' },
          'harbour-lights/heading': { choice: null, from: null, text: '', refs: [], note: '' } },
        records: { 'fjord-archive': { flag: 'merge', note: 'into harbour-lights' } }, overall: { next: 'ask', note: 'an older note' } })))
      await p.reload()
      const y = await seen(p, 'harbour-lights', 'years'), c = await seen(p, 'harbour-lights', 'client'), h = await seen(p, 'harbour-lights', 'heading'), j = await copied(p)
      if (y.choice || c.choice || entry(j, 'harbour-lights', 'years') || entry(j, 'harbour-lights', 'client')) return 'leaked'
      const held = y.held === 1 && /before fields had revisions/.test(y.told) && /id contract/.test(y.told) && c.held === 1 && /Don’t know yet/.test(c.told) &&
        /ask the client/.test(c.told) && h.held === 0 && j.entries.length === 1 && eq(entry(j, 'fjord-archive', '*'), { record: 'fjord-archive', field: '*', decision: 'merge', note: 'into harbour-lights' }) &&
        eq(j.overall, { next: 'ask', note: 'an older note' })
      await p.locator(`${field('harbour-lights', 'years')} .fw-held-recover`).click()
      const r = await seen(p, 'harbour-lights', 'years'), told = await p.locator(`${field('harbour-lights', 'years')} .fw-held-done`).textContent()
      await p.reload()
      const c2 = await seen(p, 'harbour-lights', 'client'), y2 = await seen(p, 'harbour-lights', 'years')
      return held && r.choice === null && r.held === 0 && /choose again/.test(told) && c2.held === 1 && y2.held === 0 && y2.choice === null } },
  { name: 'rounds keep their own drafts and held answers, and Clear empties only this round’s',
    strict: true, expect: 'leaked',
    control: { js: (t) => edit(t, "key: 'fill-worksheet:' + spec.worksheet + ':' + spec.round,", "key: 'fill-worksheet:' + spec.worksheet,") },
    fn: async (p, cx) => {
      const round = (r, more = (s) => s) => (s) => { s.round = r; return more(s) }
      await choose(p, 'harbour-lights', 'years', 'opt:contract'); await own(p, 'harbour-lights', 'heading', OLD)
      await cx.rebuild(round(2))
      if (!/round 2/.test(await p.locator('.fw-kicker').textContent())) return 'not rebuilt'
      const two = await seen(p, 'harbour-lights', 'years'), twoH = await seen(p, 'harbour-lights', 'heading')
      if (two.choice || twoH.choice || twoH.text === OLD) return 'leaked'
      await choose(p, 'harbour-lights', 'years', 'opt:old-site')
      await cx.rebuild(round(1, relabel('harbour-lights', 'heading', 'Heading on the harbour page')))
      const one = await seen(p, 'harbour-lights', 'years'), oneH = await seen(p, 'harbour-lights', 'heading')
      await clearAll(p)
      const cleared = await p.locator('.fw-held').count(), cy = await seen(p, 'harbour-lights', 'years'), cj = await copied(p)
      await p.reload()
      const still = await p.locator('.fw-held').count(), sy = await seen(p, 'harbour-lights', 'years')
      await cx.rebuild(round(2))
      const back = await seen(p, 'harbour-lights', 'years')
      return two.held === 0 && one.choice === 'opt:contract' && oneH.held === 1 && cleared === 0 && cy.choice === null && cj.entries.length === 0 &&
        still === 0 && sy.choice === null && back.choice === 'opt:old-site' && back.held === 0 } },
  { name: 'a blank custom answer stays pending (pattern): no decision, pass message or progress; a note alone copies with a null decision',
    strict: true, expect: 'empty write',
    control: { js: (t) => edit(t, "s.choice === 'own' && !blank(s)", "s.choice === 'own'") },
    fn: (p) => blankAnswer(p, 'constraint:pattern') },
  { name: 'a blank custom answer stays pending (minimum length): no decision, pass message or progress; a note alone copies with a null decision',
    strict: true, expect: 'empty write',
    spec: (s) => { fieldOf(s, 'harbour-lights', 'years').constraints = { minLength: 4 }; return s },
    control: { js: (t) => edit(t, "s.choice === 'own' && !blank(s)", "s.choice === 'own'") },
    fn: (p) => blankAnswer(p, 'constraint:minLength') },
  { name: 'a dictionary pick replaces only the text it matched, by Enter after the caret moved or a click after the selection changed',
    strict: true, expect: 'corrupted',
    control: { js: (t) => edit(t, 'const { start, end } = match;', 'const end = input.selectionStart, start = end - (match.end - match.start);') },
    fn: async (p) => {
      const want = 'Client Tidewater Port Authority today', got = async () => { const e = await both(p, 'harbour-lights', 'client'); return e && { value: e.value, refs: e.refs } }
      let i = await midText(p); await p.keyboard.press('ArrowLeft'); await p.keyboard.press('Enter')
      if (await i.inputValue() !== want) return 'corrupted'
      const byEnter = await got()
      await clearAll(p); i = await midText(p); await i.evaluate((e) => e.setSelectionRange(0, 3))
      await p.locator(`${field('harbour-lights', 'client')} [role=option]`).first().click()
      const byClick = await got()
      await clearAll(p); await midText(p); await p.keyboard.press('Enter')
      const still = await got()
      await clearAll(p); await own(p, 'harbour-lights', 'client', 'Client Ti'); await p.keyboard.press('ArrowDown'); await p.keyboard.press('ArrowLeft'); await p.keyboard.press('Enter')
      const atEnd = await got()
      await clearAll(p); i = await midText(p); await p.keyboard.press('ArrowLeft'); await p.keyboard.press('Escape')
      const escaped = await got(), closed = await p.locator(`${field('harbour-lights', 'client')} [role=listbox]`).isHidden()
      return [byEnter, byClick, still].every((x) => eq(x, { value: want, refs: TIDE })) && eq(atEnd, { value: 'Client Tidewater Port Authority', refs: TIDE }) &&
        eq(escaped, { value: 'Client Ti today', refs: [] }) && closed } },
  { name: 'a suggestion found for text that has since changed closes and writes nothing',
    strict: true, expect: 'stale write',
    control: { js: (t) => edit(t, 'if (input.value !== match.value) return close();', '') },
    fn: async (p) => { const i = await midText(p); await i.evaluate((e) => { e.value = 'Another client' }); await p.keyboard.press('Enter')
      if (await i.inputValue() !== 'Another client') return 'stale write'
      const e = await both(p, 'harbour-lights', 'client')
      return eq(e.refs, []) && await p.locator(`${field('harbour-lights', 'client')} [role=listbox]`).isHidden() } },
  ...['en--title', 'en-title'].map((second) => (
  { name: `store--en/title and store/${second} keep separate radio groups, editor, listbox and option ids, through a reload`,
    strict: true, expect: 'shared', spec: () => pairSpec(second),
    // the old join; en-title never collided under it, so its control drops the record from the name
    control: { js: (t) => edit(t, "name = 'fw-field-' + key;", second === 'en--title' ? "name = 'fw-' + rec.id + '--' + f.id;" : "name = 'fw-field';") },
    fn: async (p) => {
      const A1 = ['store--en', 'title'], B1 = ['store', second], picks = async () => [(await seen(p, ...A1)).choice, (await seen(p, ...B1)).choice]
      const ids = (sel) => p.locator(sel).evaluateAll((xs) => xs.map((x) => x.id))
      await choose(p, ...A1, 'unknown'); await choose(p, ...B1, 'unknown')
      if (!eq(await picks(), ['unknown', 'unknown'])) return 'shared'
      await p.reload()
      const back = await picks(), pairs = (await copied(p)).entries.map((e) => [e.record, e.field, e.decision])
      await p.locator(`${field(...A1)} input[value="unknown"]`).focus(); await p.keyboard.press('ArrowDown')
      const moved = await picks(), pairs2 = (await copied(p)).entries.map((e) => [e.record, e.field, e.decision])
      const editors = await ids('.fw-input'), lists = await ids('[role=listbox]'), options = []
      let wired = true
      for (const f of [A1, B1]) { await own(p, ...f, 'Ti'); options.push(...await ids(`${field(...f)} [role=option]`)); await p.keyboard.press('ArrowDown')
        wired = wired && await p.locator(`${field(...f)} .fw-input`).evaluate((e) => { const l = document.getElementById(e.getAttribute('aria-controls')), o = document.getElementById(e.getAttribute('aria-activedescendant'))
          return !!l && !!o && l.contains(o) && l.closest('fieldset') === e.closest('fieldset') }) }
      const all = [...editors, ...lists, ...options], live = await ids('[id]')
      return eq(back, ['unknown', 'unknown']) && eq(pairs, [[...A1, 'unknown'], [...B1, 'unknown']]) && eq(moved, ['drop', 'unknown']) &&
        eq(pairs2, [[...A1, 'drop'], [...B1, 'unknown']]) && editors.length === 2 && lists.length === 2 && options.length >= 2 && all.every(Boolean) &&
        new Set(all).size === all.length && new Set(live).size === live.length && wired } })),
  ...['decided', 'dropped'].flatMap((status) => [false, true].map((alone) => (
  { name: `an answer to a ${status} field (${alone ? 'the only field' : 'in the demo'}) is named apart from open progress, shown, hidden and reloaded`,
    strict: true, expect: 'overcounted', spec: settledSpec(status, alone),
    control: { js: (t) => edit(t, 'const fe = answered.filter((e) => OPEN.has(e.record + \'/\' + e.field));', 'const fe = answered;') },
    fn: async (p) => {
      const show = p.getByLabel('Show decided fields (1)'), total = alone ? 0 : 7
      const want = `0 of ${total} open fields answered. Settled fields with a new answer: Harbour Lights, Status (dropped).`
      await show.check(); await choose(p, 'harbour-lights', 'status', 'drop')
      const shown = await sumOf(p)
      if (shown.startsWith('1 of')) return 'overcounted'
      await show.uncheck()
      const hidden = await sumOf(p), gone = !await p.locator(field('harbour-lights', 'status')).isVisible(), e = await both(p, 'harbour-lights', 'status')
      await p.reload()
      const again = await sumOf(p), e2 = await both(p, 'harbour-lights', 'status')
      if (![shown, hidden, again].every((x) => x === want) || !gone || !eq(e, e2) || e.decision !== 'drop') return `said: ${shown} | ${hidden} | ${again}`
      if (alone) return true
      await noted(p, 'harbour-lights', 'heading', 'ask first')
      await p.locator('section.fw-record[data-record="fjord-archive"] .fw-flag input[value="merge"]').check()
      const extra = await sumOf(p)
      await choose(p, 'harbour-lights', 'years', 'opt:contract')
      const one = await sumOf(p)
      return extra === want + ' 1 record flagged.' && one === want.replace('0 of 7 open fields answered.', '1 of 7 open fields answered: 1 approved.') + ' 1 record flagged.' } }))),
  { name: 'input sets the editor apart from the kind: short copy and long fact, and the two defaults as before',
    strict: true, expect: 'wrong editor',
    spec: interview((s) => { sized('q2', { input: 'short', placeholder: 'A few words' })(s); sized('q0', { input: 'long' })(s) }),
    control: { js: (t) => edit(t, 'const size = f.input || (', 'const size = (') },
    fn: async (p) => {
      for (const f of ['q0', 'q1', 'q2', 'q3']) await choose(p, 'p0', f, 'own')
      const [fact, fact0, copy, copy0] = [await shape(p, 'p0', 'q0'), await shape(p, 'p0', 'q1'), await shape(p, 'p0', 'q2'), await shape(p, 'p0', 'q3')]
      if (copy.tag !== 'INPUT' || fact.tag !== 'TEXTAREA' || fact.rows !== 4) return 'wrong editor'
      const values = await p.locator(`${field('p0', 'q0')} input[type=radio]`).evaluateAll((xs) => xs.map((x) => x.value))
      return copy.hint === 'A few words' && copy.spell && !fact.spell && fact.hint === '' && copy.height < 40 &&
        eq(values, ['own', 'unknown', 'drop']) && fact0.tag === 'INPUT' && !fact0.spell && copy0.tag === 'TEXTAREA' && copy0.rows === 2 && copy0.spell &&
        copy.name === 'Project name: your text' && await p.locator(`${field('p0', 'q2')} .fw-label`).isVisible() } },
  ...[['q4', 'long', 'own copy'], ['q0', undefined, 'a default fact']].map(([f, after, what]) => (
  { name: `six lines in a long field survive a reload, then a rebuild as ${after ? 'short' : 'the default'} (${what}), whole in the editor, preview and clipboard`,
    strict: true, expect: 'line breaks lost',
    spec: interview(sized(f, { input: 'long' })),
    control: { js: (t) => edit(t, "const area = size !== 'short' || /[\\r\\n]/.test(text);", "const area = size !== 'short';") },
    fn: async (p, cx) => {
      await choose(p, 'p0', f, 'own'); await editor(p, 'p0', f).fill(SIX)
      const typed = await whole(p, 'p0', f, SIX, 'own'); await p.reload()
      const back = await whole(p, 'p0', f, SIX, 'own')
      if (typed !== true || back !== true) return 'long field lost the text'
      await cx.rebuild(interview(after ? sized(f, { input: 'short' }) : () => {}))
      const kept = await whole(p, 'p0', f, SIX, 'own'), e = await shape(p, 'p0', f)
      if (kept !== true) return kept
      await editor(p, 'p0', f).press('End'); await editor(p, 'p0', f).press('ControlOrMeta+End'); await p.keyboard.type(' More.')
      const more = await whole(p, 'p0', f, SIX + ' More.', 'own')
      await editor(p, 'p0', f).fill('One line'); await p.reload()
      return more === true && e.tag === 'TEXTAREA' && e.need <= e.height && (await shape(p, 'p0', f)).tag === 'INPUT' && await whole(p, 'p0', f, 'One line', 'own') === true } })),
  { name: 'Edit on an option with line breaks keeps them in a short field, and the next one-line Edit takes one line again',
    strict: true, expect: 'line breaks lost',
    spec: interview(sized('q2', { input: 'short', candidates: [{ id: 'many', value: SIX, source: 'Interview notes' }, { id: 'one', value: 'Harbour signs', source: 'Contract' }] })),
    control: { js: (t) => edit(t, "const area = size !== 'short' || /[\\r\\n]/.test(text);", "const area = size !== 'short';") },
    fn: async (p) => {
      const start = (o) => p.locator(`${field('p0', 'q2')} [data-opt="${o}"] .fw-edit`).click()
      await start('many')
      const many = await whole(p, 'p0', 'q2', SIX, 'edit'); if (many !== true) return many
      await editor(p, 'p0', 'q2').focus(); await p.keyboard.type(' More.') // copying took the focus
      const typed = await whole(p, 'p0', 'q2', SIX + ' More.', 'edit'), e = await shape(p, 'p0', 'q2')
      await start('one'); await p.keyboard.type(' again')
      return typed === true && e.need <= e.height && (await shape(p, 'p0', 'q2')).tag === 'INPUT' && await whole(p, 'p0', 'q2', 'Harbour signs again', 'edit') === true } },
  { name: 'a held answer with line breaks is recovered whole into a field that is short now',
    strict: true, expect: 'line breaks lost',
    spec: interview(sized('q4', { input: 'long' })),
    control: { js: (t) => edit(t, "const area = size !== 'short' || /[\\r\\n]/.test(text);", "const area = size !== 'short';") },
    fn: async (p, cx) => {
      await choose(p, 'p0', 'q4', 'own'); await editor(p, 'p0', 'q4').fill(SIX)
      await cx.rebuild(interview(sized('q4', { input: 'short', label: 'What made you start?' })))
      if ((await seen(p, 'p0', 'q4')).held !== 1 || await both(p, 'p0', 'q4') !== null) return 'not held'
      await p.locator(`${field('p0', 'q4')} .fw-held-recover`).click()
      const got = await whole(p, 'p0', 'q4', SIX, 'own'); if (got !== true) return got
      const e = await shape(p, 'p0', 'q4'); await p.reload()
      return e.need <= e.height && await whole(p, 'p0', 'q4', SIX, 'own') === true } },
  { name: 'a long answer is as tall as its text: typed, reloaded, shown again, in a narrow window, edited, completed, recovered and in a decided field; the default stays two rows',
    strict: true, expect: 'clipped',
    spec: interview((s) => { sized('q4', { input: 'long', dictionaries: ['organisations'], candidates: [{ id: 'many', value: SIX, source: 'Interview notes' }] })(s)
      sized('q5', { input: 'long', status: 'decided', value: 'At the gate' })(s) }),
    control: { js: (t) => edit(t, "i.style.height = i.scrollHeight + 'px';", '') },
    fn: async (p, cx) => {
      const at = ['p0', 'q4'], fits = async (f = 'q4') => { await frames(p); const e = await shape(p, 'p0', f); return e.height > 0 && e.need <= e.height }
      await choose(p, ...at, 'own'); const empty = (await shape(p, ...at)).height
      await editor(p, ...at).fill(SIX)
      if (!await fits()) return 'clipped'
      const tall = (await shape(p, ...at)).height, wrong = []
      const step = async (what, f) => { if (!await fits(f)) wrong.push(what) }
      await p.reload(); await step('reloaded')
      await choose(p, ...at, 'unknown'); await choose(p, ...at, 'own'); await step('shown again')
      await editor(p, ...at).fill(SIX + '\n' + SIX.replaceAll('\n', ' ')); await p.setViewportSize({ width: 340, height: 700 }); await step('narrow')
      const narrow = (await shape(p, ...at)).height; await p.setViewportSize({ width: 1280, height: 720 }); await step('wide')
      if ((await shape(p, ...at)).height >= narrow) wrong.push('did not shrink with the window')
      await p.locator(`${field(...at)} .fw-edit`).click(); await step('edited')
      // Firefox rounds a scrollHeight between two pixels (six lines need 144.5) by where the box stands, and the line that names the origin moves it
      const slack = p.context().browser().browserType().name() === 'firefox' ? 1 : 0
      if (Math.abs((await shape(p, ...at)).height - tall) > slack) wrong.push('edited height')
      await editor(p, ...at).fill(''); if ((await shape(p, ...at)).height !== empty) wrong.push('did not shrink')
      await editor(p, ...at).fill('a\nb\nc\nd\n' + 'word '.repeat(16)); await editor(p, ...at).pressSequentially('Tide'); await p.keyboard.press('ArrowDown'); await p.keyboard.press('Enter'); await step('completed')
      await p.getByLabel('Show decided fields (1)').check(); await choose(p, 'p0', 'q5', 'own'); await editor(p, 'p0', 'q5').fill(SIX); await step('decided', 'q5')
      await p.reload(); await p.getByLabel('Show decided fields (1)').check(); await step('decided, shown after a reload', 'q5')
      await editor(p, ...at).fill(SIX)
      await cx.rebuild(interview(sized('q4', { input: 'long', label: 'What made you start?' }))); await p.locator(`${field(...at)} .fw-held-recover`).click(); await step('recovered')
      await choose(p, 'p0', 'q6', 'own'); await editor(p, 'p0', 'q6').fill(SIX); const plain = await shape(p, 'p0', 'q6')
      if (plain.rows !== 2 || plain.need <= plain.height) wrong.push('the default grew')
      return wrong.length ? wrong.join(', ') : true } },
  { name: 'in a long field Enter starts a line, picks only an active suggestion, and a blank answer stays pending',
    strict: true, expect: 'Enter swallowed',
    spec: interview(sized('q4', { input: 'long', dictionaries: ['organisations'] })),
    control: { js: (t) => edit(t, "else if (e.key === 'Enter' && active >= 0) { e.preventDefault(); pick(active); }", "else if (e.key === 'Enter') { e.preventDefault(); if (active >= 0) pick(active); }") },
    fn: async (p) => {
      const at = ['p0', 'q4'], i = editor(p, ...at), list = p.locator(`${field(...at)} [role=listbox]`)
      await own(p, ...at, 'For Tide'); if (!await list.isVisible()) return 'no suggestion'
      await p.keyboard.press('Enter'); const plain = await i.inputValue()
      if (plain !== 'For Tide\n') return plain === 'For Tide' ? 'Enter swallowed' : 'Enter picked'
      const closed = await list.isHidden()
      await i.pressSequentially('Tide'); await p.keyboard.press('ArrowDown'); await p.keyboard.press('Enter')
      const e = await both(p, ...at)
      await i.fill(''); await p.keyboard.press('Enter'); await p.keyboard.press('Enter')
      const blank = await both(p, ...at), text = await i.inputValue(), answered = await p.locator(field(...at)).getAttribute('data-answered')
      return closed && e.value === 'For Tide\nTidewater Port Authority' && eq(e.refs, TIDE) && text === '\n\n' && blank === null && answered === 'false' && /^Answer the fields above/.test(await sumOf(p)) } },
  { name: 'a legend shows no kind by default or with showKind false, and Fact or Copy with it true',
    strict: true, expect: 'unexpected label text', spec: interview(),
    control: { js: (t) => edit(t, "if (spec.showKind) lg.append(", 'lg.append(') },
    fn: async (p, cx) => {
      const said = () => p.locator('section[data-record="p0"] fieldset').evaluateAll((xs) => xs.slice(1, 3).map((x) => [x.dataset.kind, x.querySelector('legend').textContent]))
      const plain = [['fact', 'Status'], ['copy', 'Project name']]
      if (!eq(await said(), plain)) return 'unexpected label text'
      await cx.rebuild(interview((s) => { s.showKind = false })); const off = await said()
      await cx.rebuild(interview((s) => { s.showKind = true })); const on = await said()
      return eq(off, plain) && eq(on, [['fact', 'StatusFact'], ['copy', 'Project nameCopy']]) && await p.locator('.fw-kind').first().isVisible() } },
  // issue #593: WebKit laid the floated legend of a grid fieldset out over the panel's edge, and painted the panel lower
  ...[['in the old grid layout (WebKit)', 'label above the painted panel', (t) => edit(t, 'display: block; }', 'display: grid; gap: 8px; }'), ['webkit']],
    ['moved up by 8 px', 'label nearer the panel’s edge than the padding', (t) => edit(t, '.fw-legend { float: left;', '.fw-legend { margin-top: -8px; float: left;')],
  ].map(([how, expect, css, controlIn]) => ({
    name: `a field’s label and badges sit inside its painted panel, under the full top padding, and name the group, flat and by item at 1440 and 390 px; control: ${how}`,
    strict: true, expect, spec: labelled(interview), control: { css }, controlIn,
    fn: async (p, cx) => {
      for (const make of [interview, items]) { await cx.rebuild(labelled(make))
        for (const width of [1440, 390]) { await p.setViewportSize({ width, height: 900 })
          for (const [f, name] of [['q0', 'Year Fact ≤ 20'], ['q1', 'Status Fact'], ['q2', LONG + ' Copy ≤ 40']]) {
            const at = `${f}, ${make === items ? 'by item' : 'flat'}, ${width} px`, m = await panelOf(p, 'p0', f)
            if (m.label < 0) return 'label above the painted panel'
            if (m.label < m.pad - 1.5) return 'label nearer the panel’s edge than the padding'
            if (m.label > m.pad + 1.5) return `label ${m.label} px inside the panel, not ${m.pad}`
            if (!m.inside) return `text or badge outside the padding: ${at}`
            if (Math.abs(m.gap - 8) > 1) return `${m.gap} px under the label: ${at}`
            if (await p.getByRole('group', { name, exact: true }).and(p.locator(field('p0', f))).count() !== 1) return `wrong group name: ${at}`
          } } }
      return true } })),
  { name: 'a legend shows the smallest length limit that applies, a field’s or a rule’s, once, and none without a maximum; a longer answer still says what it breaks',
    strict: true, expect: '≤ 160 instead of ≤ 80',
    spec: interview((s) => { s.rules = [{ id: 'line', kind: 'length', max: 80, message: 'Keep it short' }, { id: 'some', kind: 'length', min: 3, message: 'Say more' }, { id: 'page', kind: 'length', max: 400, message: 'Too long' }]
      sized('q2', { constraints: { maxLength: 160 } })(s); sized('q3', { rules: ['line'] })(s); sized('q4', { constraints: { maxLength: 160 }, rules: ['page', 'line'] })(s)
      sized('q5', { constraints: { minLength: 2 }, rules: ['some'] })(s); sized('q0', { constraints: { maxLength: 160 }, rules: ['page'] })(s) }),
    control: { js: (t) => edit(t, "if (r && r.kind === 'length') max.push(r.max);", '') },
    fn: async (p) => {
      const limit = async (f) => (await p.locator(`${field('p0', f)} legend .fw-limit`).allTextContents()).join('|')
      const two = await limit('q4'); if (two !== '≤ 80') return `${two} instead of ≤ 80`
      const rest = [await limit('q2'), await limit('q3'), await limit('q5'), await limit('q6'), await limit('q0')]
      await choose(p, 'p0', 'q4', 'own'); await editor(p, 'p0', 'q4').fill('x'.repeat(161))
      const e = await both(p, 'p0', 'q4')
      return eq(rest, ['≤ 160', '≤ 80', '', '', '≤ 160']) && await p.locator(`${field('p0', 'q4')} .fw-limit`).isVisible() &&
        e.value.length === 161 && eq(e.breaks, ['line', 'constraint:maxLength']) } },
  { name: 'showKind, input and placeholder change no revision, draft or copied answer',
    strict: true, expect: 'held', spec: interview(),
    control: { marks: (t) => edit(t, 'JSON.stringify([f.kind, f.label, ', 'JSON.stringify([f.kind, f.label, f.input, ') },
    fn: async (p, cx) => {
      await choose(p, 'p0', 'q0', 'own'); await editor(p, 'p0', 'q0').fill('2024'); await choose(p, 'p0', 'q1', 'unknown')
      await choose(p, 'p0', 'q4', 'own'); await editor(p, 'p0', 'q4').fill(SIX); await noted(p, 'p1', 'q2', 'ask')
      const all = async () => { const j = await copied(p); delete j.capturedAt; return { j, revs: await p.locator('fieldset').evaluateAll((xs) => xs.map((x) => x.dataset.revision)), draft: await p.evaluate(() => localStorage.getItem('fill-worksheet:interview-probe:1')) } }
      const before = await all()
      for (const showKind of [true, false]) {
        await cx.rebuild(interview((s) => { s.showKind = showKind; sized('q0', { input: 'short', placeholder: 'YYYY' })(s); sized('q4', { input: showKind ? 'long' : 'short' })(s) }))
        if (await p.locator('.fw-held').count()) return 'held'
        if (!eq(await all(), before)) return 'changed'
      }
      return before.j.entries.length === 4 && validate(FEEDBACK, { ...before.j, capturedAt: '2026-12-10T10:00:00.000Z' }).length === 0 } },
  { name: 'flags false shows no whole-record controls and no empty disclosure, with or without an about line; omitted and true keep merge and drop working',
    strict: true, expect: 'controls shown', spec: single({ flags: false }),
    control: { js: (t) => edit(t, 'if (takesFlags(rec)) head.append(flagsOf(rec));', 'if (true) head.append(flagsOf(rec));') },
    fn: async (p, cx) => {
      const head = () => p.locator('.fw-record-head').evaluate((h) => [...h.children].map((x) => x.tagName + (x.className && '.' + x.className) + ':' + x.textContent))
      const controls = () => p.locator('.fw-record').evaluate((r) => r.querySelectorAll('.fw-flag, .fw-flag-note, input[name$="--*"], details, .fw-held').length)
      if (await controls()) return 'controls shown'
      const bare = await head()
      await own(p, 'p0', 'q0', '2024'); const e = await both(p, 'p0', 'q0')
      await cx.rebuild(single({ flags: false, about: 'A quay in the north.' }))
      const about = await head(), seenAbout = await p.locator('.fw-about').isVisible(), none = await controls()
      if (!eq(bare, ['H2:Harbor']) || !eq(about, ['H2:Harbor', 'P.fw-about:A quay in the north.']) || !seenAbout || none || e.value !== '2024') return 'wrong header'
      for (const more of [{}, { flags: true }]) {
        await cx.rebuild(single(more))
        for (const flag of ['merge', 'drop']) {
          await p.locator(`.fw-flag input[value="${flag}"]`).check(); await p.locator('.fw-flag-note').fill('why ' + flag)
          if (!eq(await both(p, 'p0', '*'), { record: 'p0', field: '*', decision: flag, note: 'why ' + flag })) return `${flag} lost`
        }
      }
      return true } },
  { name: 'feedback saved on a whole record is not copied while flags is false, is named on the record, and comes back with flags on; the field note stays',
    strict: true, expect: 'leaked', spec: interview(),
    control: { js: (t) => edit(t, 'const r = takesFlags(rec) ? fb.draft.records[rec.id] : null;', 'const r = fb.draft.records[rec.id];') },
    fn: async (p, cx) => {
      const sec = p.locator('section[data-record="p0"]'), star = { record: 'p0', field: '*', decision: 'merge', note: 'into Summit' }
      await sec.locator('.fw-flag input[value="merge"]').check(); await sec.locator('.fw-flag-note').fill('into Summit'); await noted(p, 'p0', 'q2', 'ask first')
      if (!eq(await both(p, 'p0', '*'), star)) return 'not saved'
      await cx.rebuild(interview((s) => { s.records[0].flags = false })); await p.reload()
      const j = await copied(p), pv = JSON.parse(await preview(p))
      if (entry(j, 'p0', '*') || entry(pv, 'p0', '*')) return 'leaked'
      const kept = await sec.locator('.fw-flag-kept').textContent(), other = await p.locator('section[data-record="p1"] .fw-flag').count()
      const fine = j.entries.length === 1 && pv.entries.length === 1 && entry(j, 'p0', 'q2').note === 'ask first' && entry(pv, 'p0', 'q2').note === 'ask first' && !/flagged/.test(await sumOf(p)) &&
        /not copied: merge into another; note “into Summit”/.test(kept) && other === 1 && await sec.locator('.fw-flag').count() === 0
      await choose(p, 'p0', 'q0', 'unknown') // a save while the controls are off keeps the draft
      await cx.rebuild(interview())
      return fine && eq(await both(p, 'p0', '*'), star) && await sec.locator('.fw-flag input[value="merge"]').isChecked() && await sec.locator('.fw-flag-note').inputValue() === 'into Summit' } },
  // issues #584 and #593: a source with Windows or lone CR line endings. Each case runs its steps on an LF spec, then on
  // the same spec with CRLF, then with lone CR, so a control has to pass on LF and show its symptom on CRLF, or pass on
  // both and show it on lone CR (the result then starts with "lone CR: ").
  ...(() => {
    const NAME = 'Harbor\nHill', SHEET = { '\n': 'endings-lf', '\r\n': 'endings-crlf', '\r': 'endings-cr' }, TOO_LONG = ['constraint:maxLength']
    const spec = (sep) => () => ({ schema: 1, worksheet: SHEET[sep], title: 'Line endings', round: 1,
      dictionaries: { d: { label: 'Names', entries: [{ id: 'h', text: 'Harbor' + sep + 'Hill', aliases: ['Port' + sep + 'Side'], firstMention: 'old' + sep + 'port' }] } },
      records: [{ id: 'one', label: 'Project', fields: [
        { id: 'name', kind: 'copy', label: 'Name', input: 'short', noSeeds: 'No drafts', constraints: { maxLength: 11 }, candidates: [{ id: 'm', value: 'Harbor' + sep + 'Hill', source: 'Example', refs: [{ dictionary: 'd', id: 'h' }] }] },
        { id: 'place', kind: 'fact', label: 'Place', input: 'short', dictionaries: ['d'] },
        { id: 'story', kind: 'fact', label: 'Story', input: 'long', dictionaries: ['d'] }] }] })
    const each = (run) => async (p, cx) => { const plain = await run(p, '\n'); if (plain !== true) return 'LF: ' + plain
      await cx.rebuild(spec('\r\n')); const crlf = await run(p, '\r\n'); if (crlf !== true) return crlf
      await cx.rebuild(spec('\r')); const cr = await run(p, '\r'); return cr === true || 'lone CR: ' + cr }
    const startEdit = (p) => p.locator(`${field('one', 'name')} .fw-edit`).click()
    // real keys at the end of the text; copying took the focus
    const atEnd = async (p, ...keys) => { await editor(p, 'one', 'name').evaluate((e) => { e.focus(); e.setSelectionRange(e.value.length, e.value.length) }); for (const k of keys) await p.keyboard.press(k) }
    const refs = (sep) => [{ dictionary: 'd', id: 'h', text: 'Harbor' + sep + 'Hill' }]
    return [
      { name: 'CRLF editor: Edit on an 11-character two-line name passes its limit as LF does, fails with an x, passes after Backspace, a reload, and from an older draft restored or recovered',
        strict: true, expect: 'at most 11 characters (12 now) on an untouched Edit', spec: spec('\n'),
        control: { js: (t) => edit(t, 's.text = lf(o.value); s.refs = refsOf(o);', 's.text = o.value; s.refs = refsOf(o);') },
        fn: each(async (p, sep) => {
          const live = p.locator(`${field('one', 'name')} .fw-live`)
          const is = async (text, breaks) => { const e = await both(p, 'one', 'name')
            return !!e && e.value === text && eq(e.breaks, breaks) && await editor(p, 'one', 'name').inputValue() === text && await live.getAttribute('data-state') === (breaks.length ? 'fail' : 'pass') && await live.getAttribute('data-breaks') === breaks.join(' ') }
          await startEdit(p)
          const first = await both(p, 'one', 'name')
          if (eq(first.breaks, TOO_LONG) && await live.textContent() === 'Breaks: At most 11 characters (12 now)' && await editor(p, 'one', 'name').inputValue() === NAME) return 'at most 11 characters (12 now) on an untouched Edit'
          if (!await is(NAME, [])) return 'wrong at first'
          await atEnd(p, 'x'); if (!await is(NAME + 'x', TOO_LONG)) return 'wrong with x'
          await atEnd(p, 'Backspace'); if (!await is(NAME, [])) return 'wrong after Backspace'
          await p.reload(); if (!await is(NAME, [])) return 'wrong after a reload'
          // the draft an earlier page saved: the source's own line ending in the text, then also for another revision
          const saved = (more) => p.evaluate(([w, text, m]) => { const k = `fill-worksheet:${w}:1`, d = JSON.parse(localStorage.getItem(k))
            Object.assign(d.fields['one/name'], { text }, m); localStorage.setItem(k, JSON.stringify(d)) }, [SHEET[sep], 'Harbor' + sep + 'Hill', more])
          await saved({}); await p.reload(); if (!await is(NAME, [])) return 'wrong from an older draft'
          await saved({ revision: 'earlier' }); await p.reload(); if ((await seen(p, 'one', 'name')).held !== 1) return 'not held'
          await p.locator(`${field('one', 'name')} .fw-held-recover`).click()
          return await is(NAME, []) || 'wrong once recovered' }) },
      { name: 'CRLF refs: an Edit keeps its origin and dictionary id while the whole name is there, through typing, a reload and Add it, and drops the id with Hill; Approve copies the exact source value',
        strict: true, expect: 'reference lost with the whole name there', spec: spec('\n'),
        control: { js: (t) => edit(t, 'holds(value, r.text)', 'value.includes(r.text)') },
        fn: each(async (p, sep) => {
          const is = async (text, want) => { const e = await both(p, 'one', 'name')
            if (!e || e.value !== text || e.decision !== 'edit' || e.from !== 'm') return 'wrong edit'
            return eq(e.refs, want) || (want.length && !e.refs.length ? 'reference lost with the whole name there' : 'wrong refs') }
          await startEdit(p)
          for (const [text, step] of [[NAME, () => {}], [NAME + 'x', () => atEnd(p, 'x')], [NAME, () => atEnd(p, 'Backspace')], [NAME, () => p.reload()]]) { await step(); const got = await is(text, refs(sep)); if (got !== true) return got }
          const add = p.locator(`${field('one', 'name')} .fw-first-add`)
          await add.click(); const added = await is(NAME + ', old\nport', refs(sep)); if (added !== true) return added
          if (await add.count()) return 'still asks for the first mention'
          await startEdit(p); await atEnd(p, 'Backspace', 'Backspace', 'Backspace', 'Backspace')
          const cut = await is('Harbor\n', []); if (cut !== true) return cut
          await choose(p, 'one', 'name', 'opt:m'); const e = await both(p, 'one', 'name')
          return !!e && e.decision === 'approve' && e.value === 'Harbor' + sep + 'Hill' && e.from === 'm' && eq(e.refs, refs(sep)) || 'wrong approval' }) },
      { name: 'CRLF completion: a two-line name picked after Ha in Ha+tail leaves the focus in the textarea with the caret before +tail, and X lands there with the reference kept',
        strict: true, expect: 'caret at 12, X after the +', spec: spec('\n'),
        control: { js: (t) => edit(t, 'at = start + name.length;', 'at = start + it.text.length;') },
        fn: each(async (p, sep) => {
          await own(p, 'one', 'place', 'Ha+tail'); await editor(p, 'one', 'place').evaluate((e) => e.setSelectionRange(2, 2))
          await p.keyboard.press('ArrowDown'); await p.keyboard.press('Enter')
          const at = await editor(p, 'one', 'place').evaluate((e) => ({ tag: e.tagName, focus: document.activeElement === e, start: e.selectionStart, end: e.selectionEnd }))
          await p.keyboard.type('X'); const e = await both(p, 'one', 'place')
          if (at.start === 12 && e.value === NAME + '+Xtail') return 'caret at 12, X after the +'
          return eq(at, { tag: 'TEXTAREA', focus: true, start: 11, end: 11 }) && e.value === NAME + 'X+tail' && e.decision === 'own' && eq(e.refs, refs(sep)) || `wrong: ${JSON.stringify([at, e.value, e.refs])}` }) },
      { name: 'multiline completion: a name or alias typed through its line break is offered from the first character after Enter, and picking it replaces the whole typed prefix once',
        strict: true, expect: 'typed prefix kept before the name', spec: spec('\n'),
        control: { js: (t) => edit(t, '[e.text, ...(e.aliases || [])].map(lf)', '[e.text, ...(e.aliases || [])]') },
        fn: each(async (p, sep) => {
          const input = editor(p, 'one', 'story'), options = p.locator(`${field('one', 'story')} [role=option]`)
          await choose(p, 'one', 'story', 'own')
          for (const [word, next] of [['Harbor', 'H'], ['Port', 'S']]) {
            await input.fill(''); await input.pressSequentially(word); await p.keyboard.press('Enter'); await p.keyboard.type(next)
            const offered = await options.locator('span:first-child').allTextContents()
            await p.keyboard.type('i'); await p.keyboard.press('ArrowDown'); await p.keyboard.press('Enter')
            const e = await both(p, 'one', 'story'), shown = await input.inputValue()
            if (e.value === word + '\n' + NAME && shown === e.value) return 'typed prefix kept before the name'
            if (e.value !== NAME || shown !== NAME) return `wrong text: ${JSON.stringify([shown, e.value])}`
            if (!eq(offered, ['Harbor' + sep + 'Hill'])) return `after ${word}, Enter, ${next}: ${JSON.stringify(offered)}`
            if (e.decision !== 'own' || !eq(e.refs, refs(sep))) return 'reference lost or changed'
          }
          return true }) },
      { name: 'lone CR: Edit and Add it copy LF alone, and approving the same candidate copies its own line ending and reference',
        strict: true, expect: 'lone CR: CR in the edited JSON', spec: spec('\n'),
        control: { js: (t) => edit(t, "t.replace(/\\r\\n?/g, '\\n')", "t.replace(/\\r\\n/g, '\\n')") },
        fn: each(async (p, sep) => {
          const is = async (text) => { const e = await both(p, 'one', 'name')
            if (/\r/.test(e.value)) return 'CR in the edited JSON'
            return e.value === text && e.decision === 'edit' && e.from === 'm' && eq(e.refs, refs(sep)) || `wrong edit: ${JSON.stringify(e)}` }
          await startEdit(p); const edited = await is(NAME); if (edited !== true) return edited
          await p.locator(`${field('one', 'name')} .fw-first-add`).click(); const added = await is(NAME + ', old\nport'); if (added !== true) return added
          await choose(p, 'one', 'name', 'opt:m'); const e = await both(p, 'one', 'name')
          return e.decision === 'approve' && e.value === 'Harbor' + sep + 'Hill' && e.from === 'm' && eq(e.refs, refs(sep)) || 'wrong approval' }) },
    ]
  })(),
  { name: 'by-item at 1440 px: the index takes at most a quarter, the panel is wider than 860 px, three short fields share a row and a long one spans it; at 360 px one column without a sideways scroll',
    strict: true, expect: 'panel not wider than 860', spec: items(),
    control: { css: (t) => edit(t, '.fw-by-item { max-width: 1400px; }', '.fw-by-item { max-width: 860px; }') },
    fn: async (p) => {
      const box = (sel) => p.locator(sel).evaluate((e) => { const r = e.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, b: r.bottom } })
      const fields = () => p.locator('section[data-record="p0"] fieldset').evaluateAll((xs) => xs.map((x) => { const r = x.getBoundingClientRect(); return { x: Math.round(r.left), y: Math.round(r.top), w: r.width } }))
      await p.setViewportSize({ width: 1440, height: 900 })
      const page = await box('.fw-page'), nav = await box('.fw-index'), panel = await box('.fw-records'), wide = await fields()
      if (panel.w <= 860) return 'panel not wider than 860'
      if (nav.w > page.w / 4 || nav.x + nav.w > panel.x) return 'index too wide'
      const row = wide.filter((f) => f.y === wide[0].y).length
      if (row < 2 || row > 3 || !wide.slice(4).every((f) => Math.abs(f.w - panel.w) < 1)) return 'wrong rows'
      await p.setViewportSize({ width: 360, height: 800 })
      const small = await fields(), under = (await box('.fw-records')).y >= (await box('.fw-index')).b
      const over = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth)
      return under && over <= 0 && new Set(small.map((f) => f.x)).size === 1 && new Set(small.map((f) => f.y)).size === 8 } },
  { name: 'by-item: keys choose an item, a cut title shows whole on hover and focus, a long answer keeps its height, settled items follow Show decided, and Recover stays on the item with focus in its field',
    strict: true, expect: 'lost the item', spec: items((s) => { s.records[1].label = LONG }),
    control: { js: (t) => edit(t, 'show(shown); FIELDS', 'show(null); FIELDS') },
    fn: async (p, cx) => {
      const b = (id) => p.locator(`.fw-index-item[data-record="${id}"]`), tip = p.locator('.fw-index-item[data-record="p1"] .fw-index-tip')
      const now = async () => [await p.locator('.fw-index-item[aria-current="true"]').evaluateAll((xs) => xs.map((x) => x.dataset.record)), await p.locator('section.fw-record').evaluateAll((xs) => xs.filter((x) => x.offsetWidth).map((x) => x.dataset.record))]
      const on = async (id) => eq(await now(), [[id], [id]])
      await p.setViewportSize({ width: 1440, height: 900 })
      if (!await on('p0')) return 'no first item'
      const named = await p.getByRole('button', { name: LONG + ' 0 of 8 answered', exact: true }).count()
      const before = await tip.isVisible(); await b('p1').hover(); const hovered = await tip.isVisible(), full = await tip.textContent()
      await p.keyboard.press('Escape'); const escaped = await tip.isHidden(); await p.mouse.move(0, 0)
      await b('p1').focus(); const focused = await tip.isVisible(); await b('p0').focus(); const left = await tip.isHidden()
      if (named !== 1 || before || !hovered || full !== LONG || !escaped || !focused || !left) return 'title cut'
      await b('p1').focus(); await p.keyboard.press('Enter'); const enter = await on('p1')
      await b('p0').focus(); await p.keyboard.press('Space'); const space = await on('p0')
      await b('p1').focus(); await p.keyboard.press('Enter')
      if (!enter || !space || !await b('p1').evaluate((e) => e === document.activeElement)) return 'keys do not choose'
      await choose(p, 'p1', 'q4', 'own'); await editor(p, 'p1', 'q4').fill(SIX); await p.reload()
      await b('p1').click(); await frames(p); const tall = await shape(p, 'p1', 'q4')
      if (!tall.height || tall.need > tall.height) return 'long answer clipped'
      await cx.rebuild(items((s) => { s.records[1].label = LONG; fieldOf(s, 'p1', 'q4').label = 'What made you start?' }))
      await p.setViewportSize({ width: 360, height: 800 })
      const whole = await b('p1').locator('.fw-index-title').evaluate((e) => e.scrollHeight <= e.clientHeight + 1)
      await b('p1').click(); await p.locator(`${field('p1', 'q4')} .fw-held-recover`).click()
      if (!await on('p1')) return 'lost the item'
      const inField = await p.evaluate(() => !!document.activeElement.closest('fieldset[data-record="p1"][data-field="q4"]'))
      const back = await both(p, 'p1', 'q4')
      await cx.rebuild(items((s) => { s.records.unshift({ id: 'done', label: 'Pier', group: 'Projects', fields: [{ id: 'a', label: 'Year', kind: 'fact', status: 'decided', value: '2020' }] }) }))
      const skipped = await on('p0') && await b('done').isHidden(), show = p.getByLabel('Show decided fields (1)')
      await show.check(); const stays = await on('p0'); await b('done').click(); const chosen = await on('done') && /Decided/.test(await b('done').textContent())
      await show.uncheck(); const moved = await on('p0')
      return whole && inField && back.value === SIX && skipped && stays && chosen && moved } },
  // issue #583: the full title of a cut index button stays readable near the window's edge and through a scroll
  ...(() => {
    const listed = (n, at, label = LONG) => (s) => { s.view = 'by-item'; s.records = Array.from({ length: n }, (_, i) => ({ id: 'p' + i, label: i === at ? label : 'Harbor ' + i, group: 'Projects',
      fields: Array.from({ length: 8 }, (_, j) => ({ id: 'q' + j, label: 'Question ' + j, kind: 'fact', input: j < 4 ? 'short' : 'long' })) })) }
    const button = (p, id) => p.locator(`.fw-index-item[data-record="${id}"]`)
    // what a reader sees of a button's full title once the layout is still: 'shown', or the first thing wrong
    const seen = async (p, id, label = LONG) => { await frames(p); return button(p, id).evaluate((b, full) => {
      const tip = b.querySelector('.fw-index-tip'), cut = b.querySelector('.fw-index-title')
      if (cut.scrollHeight <= cut.clientHeight + 1) return 'not cut'
      if (!tip.getClientRects().length) return 'hidden'
      if (tip.textContent !== full) return 'other text'
      const all = document.createRange(), box = tip.getBoundingClientRect(); all.selectNodeContents(tip)
      const W = document.documentElement.clientWidth, H = document.documentElement.clientHeight
      const lines = [...all.getClientRects()].filter((r) => r.width > 0 && r.height > 0), tall = (r) => r.top >= 0 && r.bottom <= H
      if (!lines.length) return 'no text'
      if (lines.some((r) => r.left < box.left || r.right > box.right || r.top < box.top || r.bottom > box.bottom)) return 'text outside its box'
      if (lines.some((r) => r.left < 0 || r.right > W)) return 'clipped at the side'
      if (!tall(lines.at(-1))) return 'last line clipped'
      if (!lines.every(tall)) return 'a line clipped'
      if (!lines.every((r) => tip.contains(document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2)))) return 'a line covered'
      return box.top >= 0 && box.left >= 0 && box.bottom <= H && box.right <= W ? 'shown' : 'tip outside the window'
    }, label) }
    const linesOf = (p, id) => button(p, id).locator('.fw-index-tip').evaluate((tip) => { const all = document.createRange(); all.selectNodeContents(tip)
      return new Set([...all.getClientRects()].filter((r) => r.width > 0).map((r) => Math.round(r.top))).size })
    const topOf = (p, id) => button(p, id).evaluate((b) => b.getBoundingClientRect().top)
    const chosen = (p) => p.locator('.fw-index-item[aria-current="true"]').evaluateAll((xs) => xs.map((x) => x.dataset.record).join())
    const focused = (p) => p.evaluate(() => document.activeElement.dataset.record)
    // scrolls the index and then the window by real scrolls; false when the button did not move or left the window
    const scrolled = async (p, id, by) => { const start = await topOf(p, id)
      await p.locator('.fw-index').evaluate((n, y) => n.scrollBy(0, y), by); await frames(p); const inner = await topOf(p, id)
      await p.evaluate((y) => window.scrollBy(0, y), by); await frames(p); const end = await topOf(p, id)
      return inner !== start && end >= 0 && end < 900 }
    return [
      { name: 'index title at viewport edge: item 15 of 18 at 1440 × 768 shows every line of its title on hover and, apart from it, on focus; Escape hides it and moves neither the focus nor the selection',
        strict: true, expect: 'last line clipped on hover and on focus', spec: interview(listed(18, 14)),
        control: { js: (t) => edit(t, 'Math.max(EDGE, Math.min(r.top, H - EDGE - box.height))', 'r.top') },
        fn: async (p) => {
          await p.setViewportSize({ width: 1440, height: 768 })
          await button(p, 'p14').hover(); const hover = await seen(p, 'p14')
          await p.mouse.move(0, 0); if (await seen(p, 'p14') !== 'hidden') return 'open after the pointer left'
          await button(p, 'p14').focus(); const focus = await seen(p, 'p14')
          if (await p.evaluate(() => scrollY)) return 'the page scrolled'
          if (hover === focus && hover !== 'shown') return `${hover} on hover and on focus`
          if (hover !== 'shown' || focus !== 'shown') return `${hover} on hover, ${focus} on focus`
          await p.keyboard.press('Escape'); if (await seen(p, 'p14') !== 'hidden') return 'open after Escape'
          return await focused(p) === 'p14' && await chosen(p) === 'p0' ? true : 'Escape moved the focus or the selection' } },
      { name: 'index title after keyboard scroll: Tab from item 18 of 30 to 19 at 1440 × 900 keeps the focus and the whole title in view, through a further scroll too; it leaves with its button, and once dismissed it stays hidden',
        strict: true, expect: 'title hidden after a scroll', spec: interview(listed(30, 18)),
        control: { js: (t) => edit(t, 'const onScroll = placeTips;', 'const onScroll = closeTips;') },
        fn: async (p) => {
          const tab = p.context().browser().browserType().name() === 'webkit' ? 'Alt+Tab' : 'Tab', index = p.locator('.fw-index')
          await p.setViewportSize({ width: 1440, height: 900 })
          await button(p, 'p17').focus(); await frames(p); await p.keyboard.press(tab)
          const first = await seen(p, 'p18')
          if (await focused(p) !== 'p18') return 'Tab did not reach item 19'
          if (first !== 'shown') return first === 'hidden' ? 'title hidden after a scroll' : first
          if (!await scrolled(p, 'p18', 60)) return 'no further scroll'
          const further = await seen(p, 'p18')
          if (further !== 'shown') return further === 'hidden' ? 'title hidden after a scroll' : further + ' after a further scroll'
          const apart = await button(p, 'p18').evaluate((b) => Math.abs(b.getBoundingClientRect().top - b.querySelector('.fw-index-tip').getBoundingClientRect().top))
          if (apart > 1) return 'title left behind by its button'
          // out of the index's view and back in a lower window, with the focus still there
          await p.setViewportSize({ width: 1440, height: 600 })
          const y = await index.evaluate((n) => { const at = n.scrollTop; n.scrollTop = 0; return at }); await p.evaluate(() => scrollTo(0, 0))
          const away = await seen(p, 'p18'), out = await topOf(p, 'p18') >= await index.evaluate((n) => Math.min(innerHeight, n.getBoundingClientRect().bottom))
          if (!out) return 'the button never left the view'
          if (away !== 'hidden') return 'title without its button'
          await p.setViewportSize({ width: 1440, height: 900 })
          await index.evaluate((n, at) => { n.scrollTop = at }, y); if (await seen(p, 'p18') !== 'shown') return 'title did not come back with its button'
          await p.keyboard.press('Escape'); if (await seen(p, 'p18') !== 'hidden') return 'open after Escape'
          if (!await scrolled(p, 'p18', -20)) return 'no scroll after Escape'
          if (await seen(p, 'p18') !== 'hidden') return 'reopened after Escape'
          return await focused(p) === 'p18' && await chosen(p) === 'p0' ? true : 'the focus or the selection moved' } },
      // issue #593: a resize, the window's side edge, and a title that is one long word
      { name: 'index title after a resize: item 15 of 18 open at 1440 × 900 shows every line at 1440 × 768 with no scroll or new focus; once dismissed, a resize leaves it closed',
        strict: true, expect: 'last line clipped', spec: interview(listed(18, 14)),
        control: { js: (t) => edit(t, "window.addEventListener('resize', placeTips);", '') },
        fn: async (p) => {
          await p.setViewportSize({ width: 1440, height: 900 })
          await button(p, 'p14').focus(); if (await seen(p, 'p14') !== 'shown') return 'not open before the resize'
          await p.setViewportSize({ width: 1440, height: 768 })
          const after = await seen(p, 'p14'); if (after !== 'shown') return after
          if (await focused(p) !== 'p14' || await chosen(p) !== 'p0') return 'the focus or the selection moved'
          await p.keyboard.press('Escape'); await p.setViewportSize({ width: 1440, height: 820 })
          if (await seen(p, 'p14') !== 'hidden') return 'reopened by a resize'
          return await focused(p) === 'p14' && await chosen(p) === 'p0' || 'Escape moved the focus or the selection' } },
      { name: 'index title in a window made narrow: an open title hides while its button shows it whole, and comes back when the button cuts it off again',
        strict: true, expect: 'a second title beside a whole one', spec: interview(listed(18, 4)),
        control: { js: (t) => edit(t, 'tip.hidden = !cutOff(b) || ', 'tip.hidden = ') },
        fn: async (p) => {
          await p.setViewportSize({ width: 1440, height: 900 })
          await button(p, 'p4').focus(); if (await seen(p, 'p4') !== 'shown') return 'not open before the resize'
          await p.setViewportSize({ width: 700, height: 900 }); if (await seen(p, 'p4') !== 'not cut') return 'still cut'
          if (await button(p, 'p4').locator('.fw-index-tip').isVisible()) return 'a second title beside a whole one'
          await p.setViewportSize({ width: 1440, height: 900 }); return await seen(p, 'p4') === 'shown' || 'did not come back' } },
      { name: 'index title at the side edge: with the index on the right at 960 × 900 the whole title stays inside the window',
        strict: true, expect: 'clipped at the side', spec: interview(listed(18, 14)),
        control: { js: (t) => edit(t, 'Math.max(EDGE, Math.min(r.right, W - EDGE - box.width))', 'r.right') },
        fn: async (p) => {
          await p.setViewportSize({ width: 960, height: 900 })
          await p.addStyleTag({ content: '.fw-layout { direction: rtl } .fw-layout > * { direction: ltr }' })
          await button(p, 'p14').focus(); const got = await seen(p, 'p14')
          if (!await button(p, 'p14').evaluate((b) => b.getBoundingClientRect().right + b.querySelector('.fw-index-tip').getBoundingClientRect().width > document.documentElement.clientWidth)) return 'the fixture has room beside the button'
          return got === 'shown' || got } },
      { name: 'index title of one long word at 800 × 900: its exact text wraps to several lines, each inside the box and the window',
        strict: true, expect: 'text outside its box', spec: interview(listed(18, 14, UNBROKEN)),
        control: { css: (t) => edit(t, ' overflow-wrap: break-word; }', ' }') },
        fn: async (p) => {
          await p.setViewportSize({ width: 800, height: 900 })
          await button(p, 'p14').focus(); const got = await seen(p, 'p14', UNBROKEN); if (got !== 'shown') return got
          return await linesOf(p, 'p14') > 1 || 'one line' } },
    ]
  })(),
  { name: 'by-item progress counts answers to open fields per record and group, through a reload: no blank, note, held or settled answer and no record flag; the demo stays flat',
    strict: true, expect: 'overstated', spec: items(oneMore),
    control: { js: (t) => edit(t, 'showProgress(fe);', 'showProgress(p.entries);') },
    fn: async (p, cx) => {
      const counts = () => p.locator('.fw-index').evaluate((n) => [...n.querySelectorAll('.fw-index-group-label, .fw-index-item')].map((x) => x.firstChild.textContent + ' ' + x.querySelector('.fw-count').firstChild.textContent))
      const is = async (h, s, g, c, r) => eq(await counts(), [`Projects ${g}/16`, `Harbor ${h}/8`, `Summit ${s}/8`, `Archive ${c}/1`, `Pier ${r}/1`])
      const pick = (id) => p.locator(`.fw-index-item[data-record="${id}"]`).click()
      if (!await is(0, 0, 0, 0, 0)) return 'wrong empty counts'
      await own(p, 'p0', 'q0', '2024'); await pick('p1'); await own(p, 'p1', 'q2', 'Signs'); await p.reload()
      const j = await copied(p)
      if (!await is(1, 1, 2, 0, 0) || j.entries.filter((e) => e.decision).length !== 2 || j.entries.length !== 2) return 'wrong counts'
      await noted(p, 'p0', 'q1', 'ask'); await choose(p, 'p0', 'q3', 'own')
      await p.locator('section[data-record="p0"] .fw-flag input[value="merge"]').check()
      await p.getByLabel('Show decided fields (1)').check(); await pick('solo'); await choose(p, 'solo', 'b', 'drop')
      if (!await is(1, 1, 2, 0, 0)) return 'overstated'
      await cx.rebuild(items((s) => { oneMore(s); fieldOf(s, 'p1', 'q2').label = 'Its name' }))
      const held = await is(1, 0, 1, 0, 0); await pick('p1'); await p.locator('.fw-held-recover').click(); const back = await is(1, 1, 2, 0, 0)
      await pick('solo'); await choose(p, 'solo', 'a', 'unknown')
      const done = await is(1, 1, 2, 1, 1) && await p.locator('.fw-index-item[data-record="solo"]').isVisible() && await p.locator(field('solo', 'a')).isVisible()
      await clearAll(p); const cleared = await is(0, 0, 0, 0, 0)
      if (!held || !back || !done || !cleared) return `held ${held}, recovered ${back}, completed ${done}, cleared ${cleared}`
      await cx.rebuild((s) => s)
      return await p.locator('.fw-index, .fw-layout').count() === 0 && await p.locator('section.fw-record:visible').count() === DEMO.records.length && await p.locator('.fw-page').evaluate((e) => e.offsetWidth) === 860 } },
  // issue #581 (T-1247): the selected record's heading wraps an unbroken word at 360 px
  { name: 'by-item at 360 px: a selected record whose title is one long word shows it whole across lines, and the document stays within the viewport',
    strict: true, expect: 'selected heading overflow', spec: items((s) => { s.records[1].label = WRAP_WORD }),
    control: { css: (t) => edit(t, '.fw-by-item .fw-record-head { overflow-wrap: anywhere; }', '.fw-by-item .fw-record-head { overflow-wrap: normal; }') },
    fn: async (p, cx) => {
      await p.setViewportSize({ width: 360, height: 800 })
      await p.locator('.fw-index-item[data-record="p1"]').click()
      const head = (word) => p.locator('section[data-record="p1"] .fw-record-head').evaluate((hd, w) => {
        const h2 = hd.querySelector('h2'), box = hd.getBoundingClientRect(), rg = document.createRange(); rg.selectNodeContents(h2)
        const lines = [...rg.getClientRects()].filter((r) => r.width > 0)
        return { text: h2.textContent, shown: h2.offsetWidth > 0 && h2.getClientRects().length > 0, lines: lines.length,
          inside: lines.every((r) => r.left >= box.left - 0.5 && r.right <= box.right + 0.5 && r.left >= 0 && r.right <= innerWidth + 0.5),
          over: document.documentElement.scrollWidth - innerWidth, box: box.right <= innerWidth + 0.5 && box.left >= 0 } }, word)
      const long = await head()
      if (long.over > 0 || !long.inside || !long.box) return 'selected heading overflow'
      if (long.text !== WRAP_WORD || !long.shown || long.lines < 2) return 'heading not whole: ' + JSON.stringify(long)
      await cx.rebuild(items((s) => { s.records[1].label = WRAP_SPACED }))
      await p.locator('.fw-index-item[data-record="p1"]').click()
      const spaced = await head()
      return spaced.over <= 0 && spaced.inside && spaced.text === WRAP_SPACED && long.over <= 0 } },
  // ---- T-1378: a value in its places, allowed values as choices, and Next unanswered
  { name: 'one value in two places: both change while the reader approves, types or edits, come back on reload, and are empty with no value; the cut one names the text it loses',
    strict: true,
    controls: [
      { expect: 'the places stand still', js: (t) => edit(t, 'if (x.places) x.places.show(', 'if (false) x.places.show(') },
      { expect: 'wrong before any answer', places: (t) => edit(t, '        body.append(inside);\n        watch();', '        body.append(inside);') },
      { expect: 'wrong before any answer', places: (t) => edit(t, "if (!value) return say('', 'No value to show yet.');", '') },
      { expect: 'a place is not named', places: (t) => edit(t, '`${place.label} (${place.width} px wide)`', 'place.label') },
      { expect: 'does not say what it did not look at', places: (t) => edit(t, 'Not looked at: the project’s real page. ', '') },
      { expect: 'not in its colour', places: (t) => edit(t, 'said.dataset.state = state; ', '') },
      { expect: 'not in its colour', css: (t) => edit(t, '.fw-place-said[data-state="pass"] { color: var(--pass); }', '') },
      { expect: 'not in its colour', css: (t) => edit(t, '.fw-place-said[data-state="fail"] { color: var(--fail); font-weight: 500; }', '') },
    ],
    fn: async (p, cx) => {
      const at = ['harbour-lights', 'descriptor'], is = async (text) => eq(await shownIn(p), [text, text])
      await framed(p); if (cx.errors.splice(0).length) return 'the page broke'
      if (!await is('') || !eq(await toldIn(p), Array(2).fill('No value to show yet.'))) return 'wrong before any answer'
      await choose(p, ...at, 'opt:what')
      const seed = 'Signs, maps and lights for the working quays of Bergvik'
      if (!await is(seed)) return 'the places stand still'
      const [page, card] = await toldIn(p)
      if (page !== 'Fits. Lines: 2 of 2.' || !/^Cut off: “.*Bergvik” does not show in full\.$/.test(card)) return `said ${page} ${card}`
      if (!eq(await p.locator('.fw-place figcaption').allTextContents(), ['Project page on a phone, under the title (320 px wide)', 'Card in the project list (160 px wide)'])) return 'a place is not named'
      if (!/^Not looked at: the project’s real page\./.test(await p.locator('.fw-places-note').textContent())) return 'does not say what it did not look at'
      if (!eq(await p.locator('.fw-place-said').evaluateAll((xs) => xs.map((x) => getComputedStyle(x).color)), ['rgb(31, 122, 74)', 'rgb(180, 35, 27)'])) return 'not in its colour'
      await p.reload(); await framed(p); if (!await is(seed)) return 'not shown after a reload'
      await p.locator(`${field(...at)} [data-opt="who"] .fw-edit`).click(); if (!await is('Lets night-shift crews find their berth without asking')) return 'an edit is not shown'
      await editor(p, ...at).fill(''); await editor(p, ...at).pressSequentially('Quay'); if (!await is('Quay')) return 'typing is not shown'
      await choose(p, ...at, 'unknown'); return await is('') || 'a value after Don’t know yet' } },
  { name: 'a decided field shows its value in its places, and an open one with an old value shows none',
    strict: true, spec: () => { const s = inPlace([{ label: 'Card', width: 300, lines: 1 }], {}, { status: 'decided', value: 'Quay lights' })(); s.records[0].fields.push({ ...s.records[0].fields[0], id: 'o', status: 'open' }); return s },
    controls: [
      { expect: 'the decided value is missing', js: (t) => edit(t, "f.status === 'decided' ? f.value : null", 'null') },
      { expect: 'a note takes the decided value away', js: (t) => edit(t, 'x.places.show(e && e.decision ? e.value', 'x.places.show(e ? e.value') },
      { expect: 'an old value in an open field', js: (t) => edit(t, "f.status === 'decided' ? f.value : null", 'f.value') },
    ],
    fn: async (p) => { await p.getByLabel(/Show decided/).check(); const [d, o] = await shownIn(p)
      if (d !== 'Quay lights') return 'the decided value is missing'; if (o !== '') return 'an old value in an open field'
      await noted(p, 'r', 'q', 'sure?'); await p.reload(); await p.getByLabel(/Show decided/).check(); return (await shownIn(p))[0] === 'Quay lights' || 'a note takes the decided value away' } },
  { name: 'a plain frame has the place’s width and lines, says whether the text fits, and names the lines and the long word it cuts off',
    strict: true, spec: inPlace([{ label: 'a', width: 160, lines: 1 }, { label: 'b', width: 160, lines: 2 }, { label: 'c', width: 600, lines: 1 }]),
    controls: [
      { expect: 'the cut text is not named', places: (t) => edit(t, 'if (cut) say(', 'if (false) say(') },
      { expect: 'the cut text is not named', css: (t) => edit(t, 'height: calc(var(--lines) * 22px); overflow: hidden;', 'height: calc(var(--lines) * 22px);') },
      { expect: 'the cut text is not named', places: (t) => edit(t, ' && r.bottom <= c.bottom + r.height / 4', '') },
      { expect: 'the long word is not named', places: (t) => edit(t, ' && r.right <= c.right + 1', '') },
      { expect: 'wrong size', places: (t) => edit(t, "box.style.width = place.width + 'px'; ", '') },
      { expect: 'wrong size', places: (t) => edit(t, "box.style.setProperty('--lines', place.lines);", '') },
      { expect: 'said again', places: (t) => edit(t, 'if (said.textContent !== text) ', '') },
    ],
    fn: async (p) => {
      const sizes = await p.locator('.fw-place-plain').evaluateAll((xs) => xs.map((x) => [x.offsetWidth, x.offsetHeight]))
      if (!eq(sizes, [[160, 22], [160, 44], [600, 22]])) return 'wrong size'
      await write(p, 'Lights'); if (!eq(await toldIn(p), ['Fits. Lines: 1 of 1.', 'Fits. Lines: 1 of 2.', 'Fits. Lines: 1 of 1.'])) return 'short text does not fit'
      await p.evaluate(() => { window.__said = 0; const m = new MutationObserver((x) => { window.__said += x.length }); for (const s of document.querySelectorAll('.fw-place-said')) m.observe(s, { childList: true }) })
      await write(p, 'Light'); if (await p.evaluate(() => window.__said)) return 'said again'
      await write(p, 'Lights on the quay for the late night shift crews of the port')
      const [a, b, c] = await toldIn(p), cut = /^Cut off: “(?!Lights).+ of the port” does not show in full\.$/
      if (!cut.test(a) || !cut.test(b) || c !== 'Fits. Lines: 1 of 1.') return 'the cut text is not named'
      await write(p, 'Hafenlichterfestbeleuchtungsanlage'); if ((await toldIn(p))[1] !== 'Cut off: “Hafenlichterfestbeleuchtungsanlage” does not show in full.') return 'the long word is not named'
      await write(p, '  '); return (await toldIn(p))[0] === 'No value to show yet.' || 'blank text is no value' } },
  { name: 'a template says what its own styles cut off: an ellipsis, a clamp, a fixed height, each edge, a hidden text; a tight line and one direction of overflow are not cut',
    strict: true, spec: inPlace(FITS.map(([label, , , width, lines]) => ({ label, width, lines, template: label })), Object.fromEntries(FITS.map(([name, css]) => [name, { html: '<div class="c"><p data-value></p></div>', css: WIDE + css }]))),
    controls: [
      { expect: 'wrong in clamp', places: (t) => edit(t, "frame.style.width = place.width + 'px';", '') },
      { expect: 'wrong in dots', places: (t) => edit(t, "style-src \\'unsafe-inline\\'; ", '') },
      { expect: 'wrong in dots', places: (t) => edit(t, '; font-src data:', '') },
      { expect: 'the frame is not as tall as its text', places: (t) => edit(t, "if (frame) frame.style.height = Math.min(TALL, boxOf(t.top.parentNode).height) + 'px';", '') },
      { expect: 'the page has a margin', places: (t) => edit(t, 'body { margin: 0 }', '') },
      { expect: 'the ellipsis is gone', places: (t) => edit(t, 'if (t.plain) t.plain.disabled = true;', '') },
      ...[['dots', '* { text-overflow: clip !important }', '', ['webkit']], ['edge', 'right: place.width', 'right: Infinity'], ['left', 'r.left >= c.left - 1 && ', ''], ['top', ' && r.top >= c.top - r.height / 4', ''],
        ['above', 'top: 0, bottom: TALL', 'top: -Infinity, bottom: TALL'], ['below', 'top: 0, bottom: TALL', 'top: 0, bottom: Infinity'], ['none', '!all.length || ', ''], ['open', 'lines > place.lines', 'false'],
        ['half', 'r.right <= c.right + 1', 'r.right <= c.right'], ['tight', 'c.bottom + r.height / 4', 'c.bottom'], ['tight', 'c.top - r.height / 4', 'c.top'], ['tight', 'r.top + r.height / 2 > bottom', 'r.top > bottom'],
        ['sideways', "y = s.overflowY !== 'visible'", 'y = x'], ['down', "x = s.overflowX !== 'visible'", "x = s.overflowY !== 'visible'"], ['halfleft', 'r.left >= c.left - 1', 'r.left >= c.left'],
        ['clamp', "y = s.overflowY !== 'visible'", 'y = false']].map(([at, from, to, only]) => ({ expect: 'wrong in ' + at, only, places: (t) => edit(t, from, to) })),
    ],
    fn: async (p) => {
      await framed(p); await write(p, 'Lights on it now'); await p.waitForTimeout(300)
      const told = await toldIn(p), first = FITS.findIndex(([, , want], i) => told[i] !== want)
      const drawn = await p.evaluate(() => [...document.querySelectorAll('.fw-place-frame')].map((f) => getComputedStyle(f.contentDocument.querySelector('[data-value]')).textOverflow))
      if (first >= 0) return 'wrong in ' + FITS[first][0]
      if (drawn[0] !== 'ellipsis') return 'the ellipsis is gone'
      const [height, left] = await p.locator('.fw-place-frame').nth(FITS.findIndex(([x]) => x === 'open')).evaluate((f) => [f.offsetHeight, f.contentDocument.querySelector('p').getBoundingClientRect().left])
      return left !== 0 ? 'the page has a margin' : height === 36 || 'the frame is not as tall as its text' } },
  { name: 'a template’s own type that arrives after the text is measured too',
    strict: true, spec: inPlace([{ label: 'a', width: 100, lines: 1, template: 't' }], { t: { html: '<p data-value></p>', css: WIDE + 'p { min-height: 12px }' } }), // the same height with and without the text, so nothing else measures again
    controls: [{ expect: 'measured in another type', only: ['chromium'], places: (t) => edit(t, "if (fonts && fonts.status === 'loading') fonts.ready.then(draw);", '') }],
    fn: async (p) => { await framed(p); await write(p, 'Lights'); await p.waitForTimeout(300); return (await toldIn(p))[0] === LOST('Lights') || 'measured in another type' } },
  { name: 'a wide place scrolls inside its field at 390 px, a template stands on white in the dark theme, and both are named for a screen reader',
    strict: true, spec: inPlace([{ label: 'Banner', width: 900, lines: 1 }, { label: 'Card', width: 160, lines: 1, template: 't' }], { t: { html: '<img src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"><p data-value></p>' } }),
    controls: [
      { expect: 'its own image is missing', places: (t) => edit(t, 'img-src data:; ', '') },
      { expect: 'the words run out of the field', css: (t) => edit(t, 'color: var(--muted); overflow-wrap: anywhere; }\n.fw-place-said[data-state="pass"]', 'color: var(--muted); }\n.fw-place-said[data-state="pass"]') },
      { expect: 'the page scrolls sideways', css: (t) => edit(t, '.fw-place-view { overflow-x: auto;', '.fw-place-view {') },
      { expect: 'not on white', css: (t) => edit(t, 'background: #fff; ', '') },
      { expect: 'the group has no name', places: (t) => edit(t, "node.setAttribute('aria-label', 'Where it appears');", '') },
      { expect: 'the group has no name', places: (t) => edit(t, "node.setAttribute('role', 'group');", '') },
      { expect: 'the frame has no name', places: (t) => edit(t, 'frame.title = place.label; ', '') },
      { expect: 'the words are not announced', places: (t) => edit(t, "said.setAttribute('aria-live', 'polite');", '') },
      { expect: 'the text is read twice', places: (t) => edit(t, "box.setAttribute('aria-hidden', 'true'); ", '') },
    ],
    fn: async (p) => { await p.setViewportSize({ width: 390, height: 800 }); await p.emulateMedia({ colorScheme: 'dark' }); await framed(p)
      if (await p.evaluate(() => document.documentElement.scrollWidth > innerWidth)) return 'the page scrolls sideways'
      if (await p.locator('.fw-place-frame').evaluate((e) => getComputedStyle(e).backgroundColor) !== 'rgb(255, 255, 255)') return 'not on white'
      if (await p.getByRole('group', { name: 'Where it appears' }).count() !== 1) return 'the group has no name'
      if (await p.locator('.fw-place-frame').getAttribute('title') !== 'Card') return 'the frame has no name'
      if (await p.locator('.fw-place-said[aria-live="polite"]').count() !== 2) return 'the words are not announced'
      if (await p.locator('.fw-place-plain').getAttribute('aria-hidden') !== 'true') return 'the text is read twice'
      if (await p.evaluate(() => document.querySelector('.fw-place-frame').contentDocument.images[0].getBoundingClientRect().width) !== 1) return 'its own image is missing'
      await write(p, UNBROKEN); return await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth) || 'the words run out of the field' } },
  { name: 'a project template runs no script',
    strict: true, spec: inPlace([{ label: 'a', width: 300, lines: 1, template: 't' }], { t: { html: '<script>parent.__ran = 1</script><img src="data:image/png,no" onerror="parent.__ran = 1"><svg onload="parent.__ran = 1"></svg><details open ontoggle="parent.__ran = 1">x</details><a href="javascript:parent.__ran = 1">x</a><p data-value></p>' } }),
    // both the sandbox and the policy stop a script: the control takes both away, and the two cases below hold with one of them
    controls: [{ expect: 'a script ran', places: (t) => edit(t, "const parts = el('template'); parts.innerHTML = template.html;", "const parts = { content: document.createRange().createContextualFragment(template.html) };") }, { expect: 'a script ran', places: (t) => edit(edit(t, "'allow-same-origin'", "'allow-same-origin allow-scripts'"), "default-src \\'none\\'; ", '') }],
    fn: ranNothing },
  ...[['the policy', "'allow-same-origin'", "'allow-same-origin allow-scripts'"], ['the sandbox', "default-src \\'none\\'; ", '']].map(([left, from, to]) => (
    { name: `a project template runs no script with only ${left} in its way`, strict: true, places: (t) => edit(t, from, to),
      spec: inPlace([{ label: 'a', width: 300, lines: 1, template: 't' }], { t: { html: '<img src="data:image/png,no" onerror="parent.__ran = 1"><svg onload="parent.__ran = 1"></svg><p data-value></p>' } }), fn: ranNothing })),
  { name: 'a project template loads nothing, also after a click on its link and with a refresh',
    strict: true, spec: inPlace([{ label: 'a', width: 300, lines: 1, template: 't' }], { t: {
      html: `<a href="${OUT}/link" style="display:block;height:60px">x</a><meta http-equiv="refresh" content="0;url=${OUT}/refresh"><link rel="stylesheet" href="${OUT}/a.css"><img src="${OUT}/a.png" srcset="${OUT}/b.png 2x"><video src="${OUT}/a.mp4" poster="${OUT}/c.png" autoplay></video><iframe src="${OUT}/frame"></iframe><object data="${OUT}/o"></object><embed src="${OUT}/e"><svg><image href="${OUT}/d.png" width="9" height="9"/></svg><style>@import "${OUT}/b.css";</style><p data-value></p>`,
      css: `@import url(${OUT}/c.css); @font-face { font-family: X; src: url(${OUT}/x.woff2) } p { font-family: X; background: url(${OUT}/bg.png) }` } }),
    controls: [
      { expect: 'it loaded something', places: (t) => edit(t, "default-src \\'none\\'; ", '') },
      { expect: 'it loaded something', places: (t) => edit(t, "'allow-same-origin'", "'allow-same-origin allow-scripts'") },
      { expect: 'the link was followed', places: (t) => edit(t, 'frame.inert = true; ', '') },
    ],
    fn: async (p, cx) => { await p.route(OUT + '/**', (r) => r.continue()); HITS.length = 0; await p.reload({ waitUntil: 'domcontentloaded' })
      await write(p, 'Lights'); await p.waitForTimeout(400)
      cx.errors.length = 0; if (HITS.length) return 'it loaded something'
      const b = await p.locator('.fw-place-frame').boundingBox(); await p.mouse.click(b.x + 20, b.y + 20); await p.waitForTimeout(300); cx.errors.length = 0 // the control's page may no longer look into its frame
      return HITS.length ? 'the link was followed' : true } },
  { name: 'a project template changes nothing around it: its styles, its height, a field that wants the focus and names that hide a method leave the worksheet and its answers as they are',
    strict: true, spec: inPlace([{ label: 'a', width: 300, lines: 1, template: 't' }], { t: { html: '<p data-value></p>', css: 'body { height: 700px }' } }),
    controls: [
      { expect: 'the worksheet changed', places: (t) => edit(t, "own.textContent = template.css;", "document.head.append(el('style', '', template.css));") },
      { expect: 'the worksheet changed', places: (t) => edit(t, 'Math.min(TALL, boxOf(t.top.parentNode).height)', 'boxOf(t.top.parentNode).height') },
      { expect: 'the template broke the page', places: (t) => edit(t, 'Element.prototype.getBoundingClientRect.call(e)', 'e.getBoundingClientRect()') },
    ],
    fn: async (p, cx) => {
      const around = async () => { await framed(p); if (!await p.locator('.fw-page').isVisible()) return ''
        await write(p, 'Lights'); await p.waitForTimeout(200); await p.evaluate(() => window.scrollTo(0, 0))
        return p.evaluate(() => JSON.stringify([document.activeElement.className, document.documentElement.scrollHeight, ...[...document.querySelectorAll('body, body *')].filter((e) => !e.closest('.fw-place, script, .fb-json')).map((e) => { const r = e.getBoundingClientRect(), c = getComputedStyle(e)
          return [e.className, r.x, r.y, r.width, r.height, c.color, c.backgroundColor, c.display, c.position] })])) }
      const before = await around()
      await cx.rebuild(inPlace([{ label: 'a', width: 300, lines: 1, template: 't' }], { t: {
        html: '<style>body { background: red }</style><img name="querySelector"><img name="body"><img name="createRange"><img name="fonts"><form><input name="parentNode"><input name="getBoundingClientRect"><input name="style" autofocus><p data-value></p></form><div style="position: fixed; inset: 0; z-index: 99999; background: red"></div>',
        css: 'body { height: 100000px } :root { --bg: red; --ink: red } * { color: red !important } .fw-field, .fw-page { display: none !important }' } }))
      const after = await around()
      if (cx.errors.splice(0).length || /could not be measured/.test((await toldIn(p))[0])) return 'the template broke the page'
      if (after !== before) return 'the worksheet changed'
      return (await both(p, 'r', 'q')).value === 'Lights' && eq(await shownIn(p), ['Lights']) || 'the answer is lost' } },
  { name: 'a form with fields named like browser methods shows each edit in the preview',
    strict: true, checkConsole: true, spec: inPlace([{ label: 'Card', width: 300, lines: 1, template: 't' }], { t: {
      html: '<form data-value><input name="replaceChildren"><input name="append"><input name="remove"><input name="submit"></form>' } }),
    controls: [{ expect: 'a field hid replaceChildren', places: (t) => edit(t, 'Element.prototype.replaceChildren.call(slot, text)', 'slot.replaceChildren(text)') }],
    fn: async (p, cx) => {
      await own(p, 'r', 'q', 'Light')
      const shown = () => p.locator('.fw-place-frame').evaluate((f) => f.contentDocument.querySelector('form')?.textContent)
      if (cx.errors.length === 1 && cx.errors[0].includes('replaceChildren')) { cx.errors.pop(); return 'a field hid replaceChildren' }
      if (await shown() !== 'Light') return 'missing first edit'
      await editor(p, 'r', 'q').press('s')
      return await shown() === 'Lights' || 'missing second edit' } },
  { name: 'a template with no element for the text says so, breaks nothing, and the answer is kept on reload',
    strict: true, spec: inPlace(NO_SLOT.map((html, i) => ({ label: 'a' + i, width: 300, lines: 1, template: 't' + i })), Object.fromEntries(NO_SLOT.map((html, i) => ['t' + i, { html }]))),
    controls: [
      { expect: 'the page broke', places: (t) => edit(t, 'if (slot) Element.prototype.replaceChildren', 'Element.prototype.replaceChildren') },
      { expect: 'wrong words', places: (t) => edit(t, "if (!t.text.isConnected) return say('', 'This template has no element for the text, so nothing is shown or measured here.');", '') },
    ],
    fn: async (p, cx) => { const wrong = async () => (await toldIn(p)).some((x) => x !== 'This template has no element for the text, so nothing is shown or measured here.')
      await frames(p); if (cx.errors.length) { cx.errors = []; return 'the page broke' }
      if (await wrong()) return 'wrong words'
      await write(p, 'Signs'); if (await wrong()) return 'wrong words'
      await p.reload(); await frames(p); if (await wrong()) return 'wrong words'
      return await editor(p, 'r', 'q').inputValue() === 'Signs' || 'the answer is lost' } },
  { name: 'an error in a place is said there, and the answer is copied and kept on reload',
    strict: true, places: BROKEN, spec: inPlace([{ label: 'a', width: 300, lines: 1 }, { label: 'b', width: 300, lines: 1, template: 't' }], { t: { html: '<p data-value></p>' } }),
    controls: [{ expect: 'the answer is lost', places: (t) => edit(BROKEN(t), /try { measure\(\); } catch \(e\) {.*} };/.exec(t)[0], 'measure(); };') },
      { expect: 'the error is not said', places: (t) => edit(BROKEN(t), /catch \(e\) {.*} };/.exec(t)[0], 'catch (e) {} };') }],
    fn: async (p, cx) => {
      await write(p, 'Signs'); const told = await toldIn(p), copy = entry(await copied(p), 'r', 'q'); await p.reload(); await frames(p)
      cx.errors = cx.errors.filter((e) => !/planted/.test(e))
      if (await editor(p, 'r', 'q').inputValue() !== 'Signs' || copy.value !== 'Signs') return 'the answer is lost'
      return told.every((x) => x === 'This place could not be measured (planted). The answer is kept.') || 'the error is not said' } },
  { name: 'where the host lets the page see no frame of its own, a template place says so',
    strict: true, spec: inPlace([{ label: 'a', width: 300, lines: 1, template: 't' }], { t: { html: '<p data-value></p>' } }),
    controls: [{ expect: 'nothing is said', places: (t) => edit(t, 'if (!doc) return say(', 'if (!doc) return void (') }, { expect: 'other words after an answer', places: (t) => edit(t, 'if (!t) return;', '') }],
    fn: async (p, cx) => { const html = readFileSync(fileURLToPath(p.url()), 'utf8')
      await p.evaluate((h) => { const f = document.createElement('iframe'); f.setAttribute('sandbox', 'allow-scripts'); f.id = 'host'; f.srcdoc = h; document.body.replaceChildren(f) }, html)
      await p.waitForTimeout(500); cx.errors = cx.errors.filter((e) => !/Sandbox access violation/.test(e)) // WebKit reports the look itself
      const host = p.frameLocator('#host'), said = async () => await host.locator('.fw-place-said').textContent() === 'This template cannot be shown here: open the worksheet in a browser window of its own.'
      if (!await said()) return 'nothing is said'
      await host.locator('input[value="own"]').check(); await host.locator('.fw-input').fill('Signs')
      return await said() || 'other words after an answer' } },
  { name: 'by item: a place in a record that is not shown is not called cut off, and is measured when the record shows',
    strict: true, spec: items((s) => { fieldOf(s, 'p1', 'q2').places = [{ label: 'a', width: 300, lines: 1 }] }),
    controls: [
      { expect: 'not measured when it shows', places: (t) => edit(t, 'text, []);\n      watch();', 'text, []);') },
      { expect: 'called cut off while hidden', places: (t) => edit(t, 'if (!view.offsetWidth) return;', '') },
    ],
    fn: async (p) => { const go = (id) => p.locator(`.fw-index-item[data-record="${id}"]`).click()
      await go('p1'); await own(p, 'p1', 'q2', 'Signs'); await p.reload(); await frames(p)
      if (/^Cut off/.test((await toldIn(p))[0])) return 'called cut off while hidden'
      await go('p1'); await frames(p); return (await toldIn(p))[0] === 'Fits. Lines: 1 of 1.' || 'not measured when it shows' } },
  { name: 'allowed values are choices by pointer and keyboard beside the project’s suggestion, none is chosen in advance, and one that is chosen is copied, shown in its place and kept on reload',
    strict: true, spec: (s) => { const f = fieldOf(s, 'harbour-lights', 'status'); f.status = 'open'; delete f.value; f.places = [{ label: 'a', width: 300, lines: 1 }]; delete fieldOf(s, 'harbour-lights', 'descriptor').places; return s },
    controls: [
      { expect: 'not offered', js: (t) => edit(t, '...(allowed.length ? [also] : []), ', '') },
      { expect: 'not offered', js: (t) => edit(t, ' && !optsOf(f).some((o) => o.value === v)', '') },
      { expect: 'chosen in advance', js: (t) => edit(t, 'i.checked = i.value === s.choice;', "i.checked = i.value === (s.choice || 'opt:tracker');") },
      { expect: 'not copied', js: (t) => edit(t, "if (picked(s) !== null) { value = picked(s); decision = 'own'; } else ", '') },
      { expect: 'wrong heading', js: (t) => edit(t, "list.length ? 'Other allowed values' : 'Allowed values'", "'Allowed values'") },
    ],
    fn: async (p) => { const at = ['harbour-lights', 'status'], fs = p.locator(field(...at)), radios = fs.locator('input[type=radio]')
      if (!eq(await radios.evaluateAll((xs) => xs.map((x) => x.value)), ['opt:tracker', 'value:live', 'value:paused', 'own', 'unknown', 'drop'])) return 'not offered'
      if (await radios.evaluateAll((xs) => xs.some((x) => x.checked)) || (await copied(p)).entries.length) return 'chosen in advance'
      if (await fs.locator('.fw-allowed-l').textContent() !== 'Other allowed values') return 'wrong heading'
      await fs.getByText('paused', { exact: true }).click()
      const e = await both(p, ...at); if (!e || e.decision !== 'own' || e.value !== 'paused' || e.from !== null || e.breaks.length) return 'not copied'
      if (!eq(await shownIn(p), ['paused']) || await fs.locator('.fw-editor').isVisible() || await p.locator('.fw-next-left').textContent() !== '7 left') return 'not shown as an answer'
      await radios.nth(2).focus(); await p.keyboard.press('ArrowUp'); if ((await both(p, ...at)).value !== 'live') return 'not chosen by key'
      await p.reload(); return (await seen(p, ...at)).choice === 'value:live' && (await both(p, ...at)).value === 'live' || 'lost on reload' } },
  { name: 'allowed values without a suggestion: each once, no blank one',
    strict: true, spec: single(),
    controls: [
      { expect: 'offered twice', js: (t) => edit(t, '[...new Set((f.constraints || {}).enum)]', '[...((f.constraints || {}).enum || [])]') },
      { expect: 'a blank choice', js: (t) => edit(t, 'v.trim() && ', '') },
      { expect: 'wrong heading', js: (t) => edit(t, "list.length ? 'Other allowed values' : 'Allowed values'", "'Other allowed values'") },
    ],
    fn: async (p, cx) => { await cx.rebuild(interview((s) => { s.records = [{ ...s.records[0], fields: [{ ...s.records[0].fields[0], constraints: { enum: ['live', '', 'live', ' ', 'paused'] } }] }] }))
      const got = await p.locator('.fw-allowed .fw-choice').allTextContents()
      if (got.filter((x) => x === 'live').length > 1) return 'offered twice'
      if (got.some((x) => !x.trim())) return 'a blank choice'
      return await p.locator('.fw-allowed-l').textContent() === 'Allowed values' && eq(got, ['live', 'paused']) || 'wrong heading' } },
  { name: 'a chosen allowed value that is no longer offered, or whose field changed, is held, says what was chosen and comes back only while it is offered',
    strict: true, spec: allowing(['live', 'paused']),
    controls: [
      { expect: 'kept a value that is gone', js: (t) => edit(t, 'picked(s) !== null ? allowedOf(f).includes(picked(s)) : ', '') },
      { expect: 'does not say what was chosen', js: (t) => edit(t, 'else if (picked(h) !== null) out.push(`chose “${picked(h)}”`);', '') },
      { expect: 'brought back a value that is gone', js: (t) => edit(t, 'if (allowedOf(x.f).includes(picked(h))) s.choice', 'if (true) s.choice') },
      { expect: 'not recovered', js: (t) => edit(t, 'if (allowedOf(x.f).includes(picked(h))) s.choice = h.choice;\n      else {', '{') },
    ],
    fn: async (p, cx) => { const at = ['p0', 'q0']
      await choose(p, ...at, 'value:paused'); await cx.rebuild(allowing(['live', 'archived']))
      let x = await seen(p, ...at); if (x.held !== 1 || x.choice || (await copied(p)).entries.length) return 'kept a value that is gone'
      if (!x.told.includes('chose “paused”')) return 'does not say what was chosen'
      await p.locator('.fw-held-recover').click(); x = await seen(p, ...at)
      if (x.choice || x.text !== 'paused' || !/no longer offered/.test(await p.locator('.fw-held-done').textContent())) return 'brought back a value that is gone'
      await choose(p, ...at, 'value:live'); await cx.rebuild(allowing(['live', 'archived'], 'State now')); await p.locator('.fw-held-recover').click()
      return ((await both(p, ...at)) || {}).value === 'live' && (await seen(p, ...at)).choice === 'value:live' || 'not recovered' } },
  { name: 'Next unanswered goes to the next open field with no answer after the last one used, round to the first, marks it, and says how many are left',
    strict: true,
    controls: [
      { expect: 'wrong count', js: (t) => edit(t, 'left.textContent = `${OPEN.size - fe.length} left`;', '') },
      { expect: 'stopped at a decided field', js: (t) => edit(t, '.filter((x) => isOpen(x.f) && !(entryOf(', '.filter((x) => !(entryOf(') },
      { expect: 'stopped at an answered field', js: (t) => edit(t, ' && !(entryOf(x.rec, x.f) || {}).decision)', ')') },
      { expect: 'passed a field with only a note', js: (t) => edit(t, '(entryOf(x.rec, x.f) || {}).decision)', 'entryOf(x.rec, x.f))') },
      { expect: 'did not go round', js: (t) => edit(t, '[...list.slice(from), ...list.slice(0, from)]', 'list.slice(from)') },
      { expect: 'wrong second field', js: (t) => edit(t, "records.addEventListener('focusin', visit); ", '') },
      { expect: 'not from the field last chosen in', js: (t) => edit(t, "records.addEventListener('change', visit);", '') },
      { expect: 'the words for a screen reader show', js: (t) => edit(t, "went = el('span', 'fw-sr')", "went = el('span')") },
      { expect: 'said nothing', js: (t) => edit(t, "went.setAttribute('role', 'status');", '') },
      { expect: 'not in view', js: (t) => edit(t, " fs.scrollIntoView({ block: 'start' });", '') },
      { expect: 'not in view', css: (t) => edit(t, '.fw-field { scroll-margin-top: 16px; }', '') },
      { expect: 'not marked', js: (t) => edit(t, "fs.dataset.fwHere = '';", '') },
      { expect: 'not marked', css: (t) => edit(t, '.fw-field[data-fw-here]:focus-within { outline: 2px solid var(--focus); outline-offset: 2px; }', '') },
      { expect: 'two fields marked', js: (t) => edit(t, "x.removeAttribute('data-fw-here')", 'x') },
      { expect: 'the focus is not on the choice', js: (t) => edit(t, "(fs.querySelector('input:checked') || fs.querySelector('input')).focus", "fs.querySelector('input').focus") },
      { expect: 'wrong words for one', js: (t) => edit(t, "field${open.length > 1 ? 's' : ''} left", 'fields left') },
      { expect: 'the page broke at the end', js: (t) => edit(t, 'if (fs) at = ', 'at = ') },
      { expect: 'the page broke at the end', js: (t) => edit(t, "if (!to) { went.textContent = 'No open field is left.'; return; }", '') },
    ],
    fn: async (p, cx) => {
      const next = () => p.getByRole('button', { name: 'Next unanswered' }).click(), left = () => p.locator('.fw-next-left').textContent()
      const at = () => p.evaluate(() => { const f = document.activeElement.closest('.fw-field'); return f ? f.dataset.record[0] + '/' + f.dataset.field : null })
      const H = 'harbour-lights', F = 'fjord-archive'
      await p.setViewportSize({ width: 800, height: 700 }); await p.getByLabel(/Show decided/).check()
      if (await left() !== '7 left') return 'wrong count'
      await p.locator('.fw-flag input').first().focus() // a control in no field
      await next(); if (await at() !== 'h/years') return 'wrong first field'
      const said = await p.getByRole('status').filter({ hasText: '7 open fields left. Now at Harbour Lights, Years.' }).count()
      const top = await p.locator(field(H, 'years')).evaluate((e) => e.getBoundingClientRect().top); if (Math.abs(top - 16) > 1) return 'not in view'
      if (await p.locator('.fw-field:focus-within').evaluate((e) => getComputedStyle(e).outlineStyle) !== 'solid') return 'not marked'
      await next(); if (await at() !== 'h/client') return 'wrong second field'
      if (await p.locator('[data-fw-here]').count() !== 1) return 'two fields marked'
      await next(); const third = await at(); if (third === 'h/status') return 'stopped at a decided field'; if (third !== 'h/descriptor') return 'wrong third field'
      if (said !== 1) return 'said nothing'
      if (await p.locator('.fw-next [role=status]').evaluate((e) => e.offsetWidth) !== 1) return 'the words for a screen reader show'
      await choose(p, F, 'years', 'unknown'); if (await left() !== '6 left') return 'wrong count'
      await p.locator(`${field(H, 'client')} .fw-note input`).focus(); await next(); if (await at() !== 'h/descriptor') return 'not from the field last used'
      await noted(p, H, 'heading', 'ask Ines'); await p.locator(`${field(H, 'descriptor')} .fw-note input`).focus(); await next(); if (await at() !== 'h/heading') return 'passed a field with only a note'
      await next(); const after = await at(); if (after === 'f/years') return 'stopped at an answered field'; if (after !== 'f/role') return 'wrong field after an answered one'
      await next(); await next(); if (await at() !== 'h/years') return 'did not go round'
      // Safari gives a clicked radio no focus: only the change says where the reader is
      await p.locator(`${field(F, 'role')} input[value="opt:profile"]`).evaluate((i) => { i.checked = true; i.dispatchEvent(new Event('change', { bubbles: true })) })
      await next(); if (await at() !== 'f/descriptor') return 'not from the field last chosen in'
      await choose(p, H, 'client', 'own')
      for (const [r, f] of [[H, 'years'], [H, 'descriptor'], [H, 'heading'], [F, 'descriptor']]) await choose(p, r, f, 'drop')
      await next(); if (await at() !== 'h/client') return 'wrong last field'
      if (await p.evaluate(() => document.activeElement.value) !== 'own') return 'the focus is not on the choice'
      if (await p.getByRole('status').filter({ hasText: '1 open field left. Now at Harbour Lights, Client.' }).count() !== 1) return 'wrong words for one'
      await choose(p, H, 'client', 'drop'); await next()
      if (cx.errors.splice(0).length) return 'the page broke at the end'
      return await left() === '0 left' && await p.getByRole('status').filter({ hasText: 'No open field is left.' }).count() === 1 || 'nothing said at the end' } },
  { name: 'by item, Next unanswered follows the order of the index, shows the record it goes to and starts from the record that is shown',
    strict: true, spec: () => ({ schema: 1, worksheet: 'next-probe', round: 1, title: 'Next', view: 'by-item', records: [['a', 'One'], ['b', 'Two'], ['c', 'One']].map(([id, group]) => ({ id, label: 'Item ' + id, group, fields: [1, 2].map((n) => ({ id: 'q' + n, label: 'Q' + n, kind: 'fact' })) })) }),
    controls: [
      { expect: 'not in the order of the index', js: (t) => edit(t, 'byItem ? indexOrder().flatMap(([, recs]) => recs) : spec.records;', 'spec.records;') },
      { expect: 'the record is not shown', js: (t) => edit(t, 'show(to.rec.id);', '') },
      { expect: 'not from the record shown', js: (t) => edit(t, 'const from = byItem && (here < 0 || list[here].rec.id !== shown) ?', 'const from = false ?') },
      { expect: 'not from the record shown', js: (t) => edit(t, '(here < 0 || list[here].rec.id !== shown)', 'here < 0') },
      { expect: 'not from the record shown', js: (t) => edit(t, '(here < 0 || list[here].rec.id !== shown)', '(here >= 0 && list[here].rec.id !== shown)') },
      { expect: 'stays in the record', js: (t) => edit(t, '(here < 0 || list[here].rec.id !== shown)', 'true') },
    ],
    fn: async (p) => {
      const next = () => p.locator('.fw-next-b').click(), at = () => p.evaluate(() => { const f = document.activeElement.closest('.fw-field'); return f ? f.dataset.record + f.dataset.field : null })
      const go = (id) => p.locator(`.fw-index-item[data-record="${id}"]`).click()
      await go('b'); await next(); if (await at() !== 'bq1') return 'not from the record shown'
      await go('a'); await next(); if (await at() !== 'aq1') return 'not from the record shown'
      await next(); if (await at() !== 'aq2') return 'stays in the record'
      await next(); if (await p.locator('section.fw-record:visible').getAttribute('data-record') === 'a') return 'the record is not shown'
      return await at() === 'cq1' || 'not in the order of the index' } },
  { name: 'on one page, Next unanswered follows the page, also when its records have groups',
    strict: true, spec: () => ({ schema: 1, worksheet: 'next-probe', round: 1, title: 'Next', records: [['a', 'One'], ['b', 'Two'], ['c', 'One']].map(([id, group]) => ({ id, label: 'Item ' + id, group, fields: [{ id: 'q', label: 'Q', kind: 'fact' }] })) }),
    controls: [{ expect: 'not in the order of the page', js: (t) => edit(t, 'byItem ? indexOrder().flatMap(([, recs]) => recs) : spec.records;', 'indexOrder().flatMap(([, recs]) => recs);') }],
    fn: async (p) => {
      const went = []; for (let i = 0; i < 3; i++) { await p.locator('.fw-next-b').click(); went.push(await p.evaluate(() => document.activeElement.closest('.fw-field').dataset.record)) }
      return went.join('') === 'abc' || 'not in the order of the page' } },
  { name: 'the Next unanswered bar takes no room, keeps clear of the matches list and never hides what has the focus',
    strict: true, spec: (s) => { delete fieldOf(s, 'harbour-lights', 'descriptor').places; return s },
    controls: [
      { expect: 'it hides the focus', only: ['chromium', 'firefox'], css: (t) => edit(t, 'scroll-margin-bottom: 64px;', '') },
      { expect: 'the bar covers the matches', css: (t) => edit(t, '.fw-next { position: fixed; z-index: 4;', '.fw-next { position: fixed; z-index: 5;') },
      { expect: 'the form covers the bar', css: (t) => edit(t, '.fw-next { position: fixed; z-index: 4;', '.fw-next { position: fixed;') },
      { expect: 'not in the corner', css: (t) => edit(t, 'z-index: 4; bottom: 16px;', 'z-index: 4;') },
      { expect: 'not in the corner', css: (t) => edit(t, ' right: max(16px, env(safe-area-inset-right, 0px));', '') },
      { expect: 'it moves the page', css: (t) => edit(t, '.fw-next { position: fixed;', '.fw-next { position: static;') },
    ],
    fn: async (p) => { await p.setViewportSize({ width: 700, height: 500 })
      const tall = () => p.evaluate(() => document.documentElement.scrollHeight), before = await tall()
      await p.evaluate(() => { document.querySelector('.fw-next').style.display = 'none' })
      if (await tall() !== before) return 'it moves the page'
      await p.evaluate(() => { document.querySelector('.fw-next').style.display = '' })
      if (!eq(await p.locator('.fw-next').evaluate((e) => { const r = e.getBoundingClientRect(); return [Math.round(document.documentElement.clientWidth - r.right), Math.round(innerHeight - r.bottom)] }), [16, 16])) return 'not in the corner'
      const [list, bar] = await p.evaluate(() => ['.fw-list', '.fw-next'].map((s) => Number(getComputedStyle(document.querySelector(s)).zIndex)))
      if (!(bar > 0)) return 'the form covers the bar'
      if (list <= bar) return 'the bar covers the matches'
      return await p.evaluate(() => { window.scrollTo(0, 0); const bar = document.querySelector('.fw-next').getBoundingClientRect()
        for (const e of document.querySelectorAll('.fw-records :is(input, button, textarea)')) { if (!e.offsetWidth) continue; e.focus(); const r = e.getBoundingClientRect()
          if (r.left >= bar.left && r.right <= bar.right && r.top >= bar.top && r.bottom <= bar.bottom) return 'it hides the focus' }
        return true }) } },
  { name: 'a worksheet without places and allowed values has nothing new but the Next unanswered bar',
    strict: true, spec: interview(),
    controls: [{ expect: 'something else is new', js: (t) => edit(t, '...(allowed.length ? [also] : []), ', 'also, ') }, { expect: 'something else is new', js: (t) => edit(t, 'if (f.places) {', 'if (f.places || (f.places = [])) {') }],
    fn: async (p) => await p.locator('.fw-next').count() === 1 && await p.locator('.fw-allowed, .fw-places, iframe').count() === 0 || 'something else is new' },
  { name: 'an assumption shows its sentence, how sure the agent is and where it shows; nothing is chosen, Keep is one click, and the count of kept ones shows while the alternatives are closed',
    strict: true, spec: assumed(),
    controls: [
      { expect: 'wrong words', js: (t) => edit(t, "el('p', 'fw-says', f.says)", "el('p', 'fw-says')") },
      { expect: 'wrong words', js: (t) => edit(t, "el('span', 'fw-sure', 'How sure the agent is: ' + f.sure), ", '') },
      { expect: 'wrong words', js: (t) => edit(t, ", el('span', 'fw-src', 'Seen in: ' + f.source)", '') },
      { expect: 'wrong kind', js: (t) => edit(t, "{ fact: 'Fact', copy: 'Copy', assumption: 'Assumption' }[f.kind]", "f.kind === 'fact' ? 'Fact' : 'Copy'") },
      { expect: 'wrong choices', js: (t) => edit(t, 'if (isGuess(f)) assumption(); else fs.append(', 'fs.append(') },
      { expect: 'wrong choices', js: (t) => edit(t, 'list.slice(1).map(', 'list.map(') },
      { expect: 'wrong choices', js: (t) => edit(t, 'for (const o of isGuess(f) ? [] : list) {', 'for (const o of list) {') },
      { expect: 'chosen in advance', js: (t) => edit(t, 'i.checked = i.value === s.choice;', "i.checked = i.value === (s.choice || 'opt:says');") },
      { expect: 'the alternatives are open', js: (t) => edit(t, 'if (x.open) x.open(s);', '') },
      { expect: 'the alternatives are open', css: (t) => edit(t, '.fw-alts[hidden], .fw-reason[hidden] { display: none; }', '') },
      { expect: 'the alternatives are open', css: (t) => edit(t, '.fw-alts[hidden], ', '') },
      { expect: 'the alternatives are open', js: (t) => edit(t, "(c.startsWith('opt:') && c !== 'opt:says')", "c.startsWith('opt:')") },
      { expect: 'the reason is open', css: (t) => edit(t, ', .fw-reason[hidden]', '') },
      { expect: 'the reason is open', js: (t) => edit(t, "reasonL.hidden = c !== 'wrong';", '') },
      { expect: 'wrong count', js: (t) => edit(t, 'if (GUESSES) left.textContent += `, ${count(KEPT)} of ${GUESSES} kept`;', '') },
      { expect: 'wrong count', js: (t) => edit(t, 'filter((f) => isOpen(f) && isGuess(f))', 'filter((f) => isOpen(f))') },
      { expect: 'not kept', js: (t) => edit(t, 'const guess = isGuess(f) && guessOf(f, s);', 'const guess = false;') },
      { expect: 'wrong summary', js: (t) => edit(t, "[KEPT, 'kept']", "[KEPT, 'approved']") },
    ],
    fn: async (p) => { const fs = p.locator(field('r', 'a0')), radios = fs.locator('input[type=radio]')
      if (await fs.locator('.fw-opts').innerText().then((x) => x.replace(/\s+/g, ' ').trim()) !== 'Guests are as they are. How sure the agent is: low Seen in: Screen 0') {
        if (await fs.locator('.fw-says').count() !== 1) return 'wrong choices'
        if (await fs.locator('.fw-opt').count()) return 'wrong choices'
        return 'wrong words' }
      if (await fs.locator('.fw-kind').textContent() !== 'Assumption') return 'wrong kind'
      if (!eq(await radios.evaluateAll((xs) => xs.map((x) => x.value)), ['opt:says', 'opt:less', 'opt:more', 'own', 'wrong', 'unknown'])) return 'wrong choices'
      if (await p.locator('input[type=radio]:checked:not([name="fw-r--*"])').count() || (await copied(p)).entries.length) return 'chosen in advance'
      const shut = async () => !await fs.locator('.fw-alts').isVisible() && await p.locator('.fw-alts:visible').count() === 0
      if (!await shut()) return 'the alternatives are open'
      if (await p.locator('.fw-reason:visible').count()) return 'the reason is open'
      const left = () => p.locator('.fw-next-left').textContent()
      if (await left() !== '4 left, 0 of 3 kept') return 'wrong count'
      await fs.getByText('Keep', { exact: true }).click()
      const e = await both(p, 'r', 'a0'); if (!e || e.decision !== 'confirmed from a guess' || e.value !== 'Guests are as they are.' || e.from !== 'says' || 'reason' in e) return 'not kept'
      await p.locator(field('r', 'a2')).getByText('Keep', { exact: true }).click()
      if (!await shut()) return 'the alternatives are open'
      if (await left() !== '2 left, 2 of 3 kept') return 'wrong count'
      return await sumOf(p) === '2 of 4 open fields answered: 2 kept.' || 'wrong summary' } },
  { name: 'Change opens the alternatives and a free text, Wrong question asks why, and each is copied as its own answer and comes back on reload',
    strict: true, spec: assumed(),
    controls: [
      { expect: 'Change does not open', js: (t) => edit(t, 'opened = alts.hidden; x.sync();', 'opened = alts.hidden;') },
      { expect: 'Change does not open', js: (t) => edit(t, '!(opened || ', '!(') },
      { expect: 'Change does not close', js: (t) => edit(t, 'opened = alts.hidden;', 'opened = true;') },
      { expect: 'not said to be open', js: (t) => edit(t, "change.setAttribute('aria-expanded', !alts.hidden);", '') },
      { expect: 'not tied to its list', js: (t) => edit(t, "change.setAttribute('aria-controls', alts.id);", '') },
      { expect: 'not tied to its list', js: (t) => edit(t, "alts.id = name + '-alternatives'; ", '') },
      { expect: 'the answer is hidden', js: (t) => edit(t, " || (c.startsWith('opt:') && c !== 'opt:says')", '') },
      { expect: 'the own text is hidden', js: (t) => edit(t, "c === 'own' || ", '') },
      { expect: 'one line for the text', js: (t) => edit(t, "(f.kind === 'fact' ? 'short' : 'copy')", "(f.kind === 'copy' ? 'copy' : 'short')") },
      { expect: 'no spelling check', js: (t) => edit(t, "input.spellcheck = f.kind !== 'fact';", "input.spellcheck = f.kind === 'copy';") },
      { expect: 'an answer without a reason', marks: (t) => edit(t, " && (s.reason || '').trim()", '') },
      { expect: 'the reason is not copied', js: (t) => edit(t, ', ...(guess && guess.reason ? { reason: guess.reason } : {})', '') },
      { expect: 'the reason is not copied', js: (t) => edit(t, 'stateOf(key).reason = reason.value; changed(x);', '') },
      { expect: 'the reason is gone', js: (t) => edit(t, 'stateOf(key).reason = reason.value; changed(x);', 'stateOf(key).reason = reason.value;') },
      { expect: 'wrong summary', js: (t) => edit(t, "[CHANGED, 'changed'], ", "[CHANGED, 'written'], ") },
      { expect: 'wrong summary', js: (t) => edit(t, "'with a wrong question'", "'changed'") },
      { expect: 'the reason is gone', js: (t) => edit(t, "reason.value = stateOf(key).reason || '';", '') },
      { expect: 'the reason is not empty', js: (t) => edit(t, "reason.value = stateOf(key).reason || '';", 'reason.value = stateOf(key).reason;') },
      { expect: 'open for a wrong question', js: (t) => edit(t, "c.startsWith('opt:') && c", 'c && c') },
      { expect: 'open after Keep', js: (t) => edit(t, '(!c && s.text)', 's.text') },
      { expect: 'the reason has no name', js: (t) => edit(t, "el('span', 'fw-note-l', 'Reason'), reason)", 'reason)') },
      { expect: 'no hint', js: (t) => edit(t, "reason.placeholder = 'Why, or what to ask instead'; ", '') },
      { expect: 'no note', js: (t) => edit(t, '    fs.append(noteL);\n', '') },
    ],
    fn: async (p) => { const at = (i) => p.locator(field('r', 'a' + i)), change = (i) => at(i).getByRole('button', { name: 'Change' }), alts = (i) => at(i).locator('.fw-alts')
      await change(0).click(); if (!await alts(0).isVisible()) return 'Change does not open'
      if (await change(0).getAttribute('aria-expanded') !== 'true') return 'not said to be open'
      if (await change(0).getAttribute('aria-controls') !== await alts(0).getAttribute('id')) return 'not tied to its list'
      await change(0).click(); if (await alts(0).isVisible()) return 'Change does not close'
      await change(0).click(); await at(0).getByText('More Guests.', { exact: true }).click(); await change(0).click(); if (!await alts(0).isVisible()) return 'the answer is hidden'
      const picked = await both(p, 'r', 'a0'); if (!picked || !eq([picked.decision, picked.value, picked.from], ['changed', 'More Guests.', 'more'])) return 'not changed'
      await change(1).click(); await at(1).getByText('Write my own', { exact: true }).click(); await change(1).click(); if (!await alts(1).isVisible()) return 'the own text is hidden'
      const text = at(1).locator('.fw-input'), kind = await text.evaluate((e) => [e.tagName, e.spellcheck]); if (kind[0] !== 'TEXTAREA') return 'one line for the text'
      if (!kind[1]) return 'no spelling check'
      if (await both(p, 'r', 'a1') !== null) return 'an answer without a text'
      await text.fill('None at all.'); const wrote = await both(p, 'r', 'a1'); if (!wrote || !eq([wrote.decision, wrote.value, wrote.from], ['changed', 'None at all.', null])) return 'not changed'
      await at(2).getByText('Wrong question', { exact: true }).click(); if (await both(p, 'r', 'a2') !== null) return 'an answer without a reason'
      if (await alts(2).isVisible()) return 'open for a wrong question'
      const why = at(2).locator('.fw-reason input'); if (await at(2).getByRole('textbox', { name: 'Reason' }).count() !== 1) return 'the reason has no name'
      if (!await why.getAttribute('placeholder')) return 'no hint'
      if (await why.inputValue()) return 'the reason is not empty'
      await why.fill('We send none.'); const wrong = await both(p, 'r', 'a2'); if (!wrong || !eq([wrong.decision, wrong.value, wrong.from, wrong.reason], ['wrong question', null, null, 'We send none.'])) return 'the reason is not copied'
      if (await sumOf(p) !== '3 of 4 open fields answered: 2 changed, 1 with a wrong question.') return 'wrong summary'
      if (!await at(2).locator('.fw-note:not(.fw-reason) input').count()) return 'no note'
      await p.reload(); const [a, b, c] = [await seen(p, 'r', 'a0'), await seen(p, 'r', 'a1'), await seen(p, 'r', 'a2')]
      if (!eq([a.choice, b.choice, b.text, c.choice], ['opt:more', 'own', 'None at all.', 'wrong']) || !await alts(0).isVisible()) return 'lost on reload'
      if (await why.inputValue() !== 'We send none.' || !await why.isVisible()) return 'the reason is gone'
      const j = await copied(p), out = reconcile(assumed()(), j); if (out.paste.state !== 'whole' || !eq(out.authored.map((x) => x.why), ['work', 'work', 'question'])) return 'reconcile reads it otherwise'
      await at(1).getByText('Keep', { exact: true }).click(); return !await alts(1).isVisible() || 'open after Keep' } },
  { name: 'Copy names each unanswered Wrong question and leads back to its reason without losing other answers',
    strict: true, spec: assumed(),
    controls: [
      { expect: 'missing notice', js: (t) => edit(t, '    showUnsent();', '') },
      { expect: 'wrong focus', js: (t) => edit(t, 'x.reason.focus();', '') },
    ],
    fn: async (p) => {
      await choose(p, 'r', 'a0', 'opt:says')
      for (const f of ['a1', 'a2']) await choose(p, 'r', f, 'wrong')
      const why = p.locator(field('r', 'a2') + ' .fw-reason input')
      await why.fill('   ')
      const j = await copied(p), notice = p.locator('.fw-unsent'), buttons = notice.getByRole('button')
      if (!await notice.isVisible() || !(await notice.innerText()).includes('not copied') ||
          !eq(await buttons.allTextContents(), ['Shop, Returns', 'Shop, News'])) return 'missing notice'
      if (j.entries.length !== 1 || !entry(j, 'r', 'a0') || !eq(reconcile(assumed()(), j).ready, j.entries)) return 'wrong answers'
      await buttons.last().click()
      if (!await why.evaluate((e) => e === document.activeElement)) return 'wrong focus'
      await why.fill('No news')
      if (!eq(await buttons.allTextContents(), ['Shop, Returns'])) return 'stale notice'
      await choose(p, 'r', 'a1', 'opt:says')
      return !await notice.isVisible() || 'notice still visible'
    } },
  { name: 'a held assumption with a note, a missing reason or no knowledge says so and is recovered as it was; a fact keeps its drop, and the old text of an option that is called says',
    strict: true, spec: assumed((s) => { s.records[0].fields[3].candidates = [{ id: 'says', value: '2020', source: 'Footer' }] }),
    controls: [
      { expect: 'wrong words for a note', js: (t) => edit(t, "else if (h.choice === 'wrong') out.push", 'else out.push') },
      { expect: 'wrong words for no reason', js: (t) => edit(t, "“${h.reason || ''}”", '“${h.reason}”') },
      { expect: 'a note is an answer', js: (t) => edit(t, 'else if (h.choice) told =', 'else told =') },
      { expect: 'not known is lost', js: (t) => edit(t, "h.choice === 'unknown' || h.choice === (isGuess", 'h.choice === (isGuess') },
      { expect: 'the old text of the fact is lost', js: (t) => edit(t, "isGuess(x.f) && h.choice === 'opt:says'", "h.choice === 'opt:says'") },
      { expect: 'the drop is lost', js: (t) => edit(t, "(isGuess(x.f) ? 'wrong' : 'drop')", "'wrong'") },
    ],
    fn: async (p, cx) => { const said = async (f) => (await seen(p, 'r', f)).told, get = (f) => p.locator(`${field('r', f)} .fw-held-recover`).click()
      const next = (n) => assumed((s) => { s.records[0].fields.forEach((f) => { f.label += ' ' + n }); s.records[0].fields[3].candidates = [{ id: 'says', value: '2021', source: 'Footer' }] })
      await p.locator(`${field('r', 'a0')} .fw-note:not(.fw-reason) input`).fill('ask Ines'); await choose(p, 'r', 'a1', 'unknown'); await choose(p, 'r', 'a2', 'wrong'); await choose(p, 'r', 'year', 'opt:says'); await cx.rebuild(next(1))
      if (!(await said('a0')).includes('not applied: note “ask Ines”.')) return 'wrong words for a note'
      if (!(await said('a2')).includes('Wrong question: “”.')) return 'wrong words for no reason'
      await get('a0'); if (await p.locator(`${field('r', 'a0')} .fw-held-done`).textContent() !== 'Recovered.') return 'a note is an answer'
      await get('a1'); if ((await seen(p, 'r', 'a1')).choice !== 'unknown') return 'not known is lost'
      await get('year'); if ((await seen(p, 'r', 'year')).text !== '2020') return 'the old text of the fact is lost'
      await choose(p, 'r', 'year', 'drop'); await cx.rebuild(next(2)); await get('year')
      return ((await both(p, 'r', 'year')) || {}).decision === 'drop' || 'the drop is lost' } },
  { name: 'a kept, changed or wrongly asked assumption that was reworded is held, says what the answer was, and Recover asks again or brings the reason back; an answer of another kind does not come back',
    strict: true, spec: assumed(),
    controls: [
      { expect: 'does not say why', js: (t) => edit(t, "else if (h.choice === 'wrong') out.push(`Wrong question: “${h.reason || ''}”`);", '') },
      { expect: 'the old sentence became a change', js: (t) => edit(t, "isGuess(x.f) && h.choice === 'opt:says' ? '' : ", '') },
      { expect: 'the old alternative is lost', js: (t) => edit(t, "isGuess(x.f) && h.choice === 'opt:says' ? ''", "isGuess(x.f) ? ''") },
      { expect: 'the old text is hidden', js: (t) => edit(t, ' || (!c && s.text)', '') },
      { expect: 'the reason does not come back', js: (t) => edit(t, ' s.reason = h.reason;', '') },
      { expect: 'the reason does not come back', js: (t) => edit(t, "(isGuess(x.f) ? 'wrong' : 'drop')", "'drop'") },
      { expect: 'a drop came back', js: (t) => edit(t, "h.choice === (isGuess(x.f) ? 'wrong' : 'drop')", "['wrong', 'drop'].includes(h.choice)") },
      { expect: 'says it is recovered', js: (t) => edit(t, "else if (h.choice) told = 'This field no longer takes that answer: choose again.';", '') },
    ],
    fn: async (p, cx) => { const at = (i) => p.locator(field('r', 'a' + i)), get = (f) => p.locator(`${field('r', f)} .fw-held-recover`).click()
      await choose(p, 'r', 'a0', 'opt:says'); await at(1).getByRole('button', { name: 'Change' }).click(); await choose(p, 'r', 'a1', 'opt:more')
      await choose(p, 'r', 'a2', 'wrong'); await at(2).locator('.fw-reason input').fill('We send none.'); await choose(p, 'r', 'year', 'drop')
      await cx.rebuild(assumed((s) => { const [a, b, c, y] = s.records[0].fields; a.says = 'Guests are new.'; b.alternatives[1].value = 'Many more Returns.'; c.label = 'Newsletter'
        Object.assign(y, { kind: 'assumption', says: 'The year shows.', sure: 'low', source: 'Footer', alternatives: [{ id: 'no', value: 'No year.' }] }) }))
      if (await p.locator('.fw-held').count() !== 4 || (await copied(p)).entries.length) return 'not held'
      if (!(await seen(p, 'r', 'a2')).told.includes('Wrong question: “We send none.”')) return 'does not say why'
      await get('a0'); const a = await seen(p, 'r', 'a0'); if (a.choice || a.text) return 'the old sentence became a change'
      await get('a1'); const b = await seen(p, 'r', 'a1'); if (b.choice || b.text !== 'More Returns.') return 'the old alternative is lost'
      if (!await at(1).locator('.fw-alts').isVisible()) return 'the old text is hidden'
      await get('a2'); if ((await both(p, 'r', 'a2') || {}).reason !== 'We send none.') return 'the reason does not come back'
      await get('year'); if (await both(p, 'r', 'year') !== null) return 'a drop came back'
      return await p.locator(`${field('r', 'year')} .fw-held-done`).textContent() === 'This field no longer takes that answer: choose again.' || 'says it is recovered' } },
  { name: 'a settled assumption is not counted as kept, and a new answer to it is named by its word',
    strict: true, spec: assumed((s) => Object.assign(s.records[0].fields[0], { status: 'decided', value: 'Guests are as they are.' })),
    controls: [{ expect: 'wrong count', js: (t) => edit(t, 'filter((f) => isOpen(f) && isGuess(f))', 'filter((f) => isGuess(f))') }],
    fn: async (p) => { await p.getByLabel(/Show decided/).check(); await choose(p, 'r', 'a0', 'opt:says')
      if (await p.locator('.fw-next-left').textContent() !== '3 left, 0 of 2 kept') return 'wrong count'
      return await sumOf(p) === '0 of 3 open fields answered. Settled fields with a new answer: Shop, Guests (kept).' || 'wrong words' } },
]
const WRAP_SPACED = 'Harbor Waterfront Restoration And Redevelopment'

for (const name of engines) {
  const browser = await pw[name].launch()
  for (const c of CHECKS) for (const removed of [null, ...(c.controls || [c.control && { expect: c.expect, only: c.controlIn, ...c.control }])]) {
    if (removed === undefined || (removed && removed.only && !removed.only.includes(name))) continue
    const run = removed ? 'control' : 'module', { expect, only, ...edits } = removed || {}
    let built
    try { built = build({ ...(c.spec ? { spec: c.spec } : {}), ...(c.places ? { places: c.places } : {}), ...edits }) } catch (e) { say(false, `${name.padEnd(8)} control       ${c.name} (${e.message.slice(0, 80)})`); continue }
    const url = built.url
    const ctx = await browser.newContext(), p = await ctx.newPage()
    const cx = { errors: [], requests: [], rebuild: async (spec) => { built.rebuild(spec); await p.reload() } }
    // a stub clipboard in every engine (WebKit has none on file://): it keeps what the page writes, or refuses
    await ctx.addInitScript((refuse) => { window.__copied = []
      Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: (t) => (refuse ? Promise.reject(new Error('refused')) : (window.__copied.push(t), Promise.resolve())) } }) }, !!c.refuse)
    await ctx.route(/^https?:/, (r) => r.abort())
    p.on('pageerror', (e) => cx.errors.push(String(e)))
    if (c.checkConsole) p.on('console', (m) => { if (m.type() === 'error') cx.errors.push(m.text()) })
    p.on('request', (r) => { if (r.url() !== url && !r.url().startsWith('data:')) cx.requests.push(r.url()) })
    let got = false, note = ''
    try { await p.goto(url); got = await Promise.race([c.fn(p, cx), new Promise((r) => setTimeout(() => r('timed out'), c.strict ? 30000 : 10000))]) } catch (e) { got = 'threw'; note = ' (' + String(e.message).split('\n')[0].slice(0, 80) + ')' }
    if (cx.errors.length && (run === 'module' || c.strict)) note += ' (page error: ' + cx.errors[0].slice(0, 80) + ')'
    await ctx.close()
    if (!c.strict && typeof got !== 'boolean') got = false
    const want = run === 'module' ? true : c.strict ? expect : false
    const ok = got === want && !(c.strict && cx.errors.length)
    say(ok, `${name.padEnd(8)} ${run === 'module' ? 'holds        ' : 'control fails'}  ${c.name}${ok ? (c.strict && run === 'control' ? ` (saw: ${got})` : '') : ` (${run === 'control' ? `wanted: ${want}, ` : ''}saw: ${got})` + note}`)
  }
  await browser.close()
}
rmSync(tmp, { recursive: true, force: true })
console.log(bad ? `${bad} unexpected` : 'fill-worksheet check passed')
process.exit(bad ? 1 : 0)
