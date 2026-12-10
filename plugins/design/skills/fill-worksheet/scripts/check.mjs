#!/usr/bin/env node
// The skill's own check: do the build and the page do what SKILL.md says?
//
//   node scripts/check.mjs <project-with-playwright> [chromium,webkit]
//
// The project path only supplies Playwright (or playwright-core) and its browsers. Each check with a control runs
// twice: against the skill as it is, where it must hold, and against a copy with one behaviour removed by a text edit,
// where it must fail (the negative control). An edit whose pattern no longer matches is reported BAD, so a control can
// never silently remove nothing. Build checks run once in Node; page checks run in each engine on a page built from
// assets/demo.worksheet.json, with real clicks and keys, and read the JSON the page hands to the clipboard.
import { createRequire } from 'node:module'
import { execFileSync } from 'node:child_process'
import { cpSync, existsSync, mkdtempSync, readFileSync, writeFileSync, rmSync } from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { assets, page } from './build.mjs'
import { validate } from './schema.mjs'

const here = path.dirname(fileURLToPath(import.meta.url))
const skill = path.join(here, '..')
const args = process.argv.slice(2)
if (!args[0]) { console.log('usage: node scripts/check.mjs <project-with-playwright> [chromium,webkit]'); process.exit(2) }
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
]
for (const c of BUILD) for (const run of c.control ? ['module', 'control'] : ['module']) {
  let dir
  try { dir = skillCopy(run === 'control' ? c.control : {}) } catch (e) { say(false, `node     control       ${c.name} (${e.message.slice(0, 80)})`); continue }
  let got = false, note = ''
  try { got = await c.fn(dir) } catch (e) { note = ' (' + String(e.message).split('\n')[0].slice(0, 80) + ')' }
  const want = run === 'module'
  say(got === want, `node     ${want ? 'holds        ' : 'control fails'}  ${c.name}${got === want ? '' : note}`)
}

// ---- Page checks, in each engine.
const A = assets()
let n = 0
const build = ({ spec = (s) => s, ...edits } = {}) => {
  const a = { ...A }; for (const [k, fn] of Object.entries(edits)) a[k] = fn(a[k])
  const f = path.join(tmp, `p${n++}.html`)
  writeFileSync(f, page(spec(clone(DEMO)), a))
  return 'file://' + f
}
const field = (rec, f) => `fieldset[data-record="${rec}"][data-field="${f}"]`
const choose = (p, rec, f, value) => p.locator(`${field(rec, f)} input[type=radio][value="${value}"]`).check()
const own = async (p, rec, f, text) => { await choose(p, rec, f, 'own'); const i = p.locator(`${field(rec, f)} .fw-input`); await i.click(); await i.pressSequentially(text) }
// the JSON the page writes to the clipboard (the stub in the init script below keeps it)
const copied = async (p) => { await p.locator('.fb-copy').click(); await p.waitForFunction(() => window.__copied.length > 0, null, { timeout: 2000 }); return JSON.parse(await p.evaluate(() => window.__copied.at(-1))) }
const entry = (j, rec, f) => j.entries.find((e) => e.record === rec && e.field === f)

// name, the spec or asset edits the check needs, what the control removes, and fn(page, ctx) -> true when it holds
const CHECKS = [
  { name: 'the built page makes no request beyond itself',
    control: { template: (t) => edit(t, '</head>', '<link rel="stylesheet" href="https://example.invalid/x.css"></head>') },
    fn: async (p, c) => (await p.locator('fieldset.fw-field').count()) === 8 && c.requests.length === 0 && c.errors.length === 0 },
  { name: 'a fact field shows its candidates, Write my own, Don’t know yet and Drop, and no seed (even one the spec carries)',
    spec: withSeedOnFact,
    control: { js: (t) => edit(t, "(f.kind === 'copy' ? f.seeds || [] : [])", '(f.seeds || [])') },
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
        eq(entry(j, 'harbour-lights', 'years'), { record: 'harbour-lights', field: 'years', decision: 'approve', value: '2019–22', from: 'contract', refs: [], breaks: [], note: '' }) &&
        entry(j, 'harbour-lights', 'client').decision === 'unknown' && entry(j, 'fjord-archive', 'years').note === 'no record of the dates' &&
        eq(entry(j, 'fjord-archive', '*'), { record: 'fjord-archive', field: '*', decision: 'merge', note: 'merge into harbour-lights' }) && j.entries.length === 4 } },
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
]

for (const name of engines) {
  const browser = await pw[name].launch()
  for (const c of CHECKS) for (const run of c.control ? ['module', 'control'] : ['module']) {
    let url
    try { url = build({ ...(c.spec ? { spec: c.spec } : {}), ...(run === 'control' ? c.control : {}) }) } catch (e) { say(false, `${name.padEnd(8)} control       ${c.name} (${e.message.slice(0, 80)})`); continue }
    const ctx = await browser.newContext(), p = await ctx.newPage(), cx = { errors: [], requests: [] }
    // a stub clipboard in every engine (WebKit has none on file://): it keeps what the page writes, or refuses
    await ctx.addInitScript((refuse) => { window.__copied = []
      Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: (t) => (refuse ? Promise.reject(new Error('refused')) : (window.__copied.push(t), Promise.resolve())) } }) }, !!c.refuse)
    await ctx.route(/^https?:/, (r) => r.abort())
    p.on('pageerror', (e) => cx.errors.push(String(e)))
    p.on('request', (r) => { if (r.url() !== url && !r.url().startsWith('data:')) cx.requests.push(r.url()) })
    let got = false, note = ''
    try { await p.goto(url); got = await Promise.race([c.fn(p, cx), new Promise((r) => setTimeout(() => r(false), 10000))]) } catch (e) { note = ' (' + String(e.message).split('\n')[0].slice(0, 80) + ')' }
    if (cx.errors.length && run === 'module') note += ' (page error: ' + cx.errors[0].slice(0, 80) + ')'
    await ctx.close()
    const want = run === 'module'
    say(got === want, `${name.padEnd(8)} ${want ? 'holds        ' : 'control fails'}  ${c.name}${got === want ? '' : note}`)
  }
  await browser.close()
}
rmSync(tmp, { recursive: true, force: true })
console.log(bad ? `${bad} unexpected` : 'fill-worksheet check passed')
process.exit(bad ? 1 : 0)
