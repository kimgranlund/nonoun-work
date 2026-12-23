#!/usr/bin/env node
// The skill's own check: does the build and the page do what SKILL.md says?
//
//   node scripts/check.mjs                                     the Node checks only (the design gate's row)
//   node scripts/check.mjs [--input <digest.json>] <project-with-playwright> [chromium,webkit]   the Node checks, then the page in each engine
//
// Inputs: assets/sample.digest.json (three releases, four learnings), assets/one-release.digest.json (one release, no
// learnings), with --input <digest.json> one more digest (the design gate's @digest-day row passes sdlc's plugins/sdlc/scripts/fixtures/
// digest-2026-12-19.json, the real day: eight releases, 76 tickets, 129 learnings), and long-token, the sample with a
// token of 200 Xs (no hyphen, slash or other place a browser may break it) in a learning, a ticket title and a link
// label, built in memory. Its wrapping is checked by itself in each theme, so the optional fixture never decides it. Each check with a control runs twice: against
// the skill as it is, where it must hold, and against a copy with one behaviour removed by a text edit, where it must
// fail (the negative control). An edit whose text is no longer there is reported BAD, so a control never removes
// nothing. A browser check with "breaks" says what its control must show instead of only failing. The project path only supplies Playwright (or playwright-core) and its browsers.
import { createRequire } from 'node:module'
import { execFileSync } from 'node:child_process'
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { validate } from './schema.mjs'

const here = path.dirname(fileURLToPath(import.meta.url))
const skill = path.join(here, '..')
const args = process.argv.slice(2)
const inputAt = args.indexOf('--input'), input = inputAt < 0 ? null : args.splice(inputAt, 2)[1]
if (inputAt >= 0 && !input) { console.error('--input takes a digest JSON'); process.exit(2) }
const load = (f) => JSON.parse(readFileSync(f, 'utf8'))
const INPUTS = { sample: path.join(skill, 'assets/sample.digest.json'), 'one-release': path.join(skill, 'assets/one-release.digest.json') }
if (input) INPUTS.fixture = path.resolve(input)
const DATA = Object.fromEntries(Object.entries(INPUTS).map(([k, f]) => [k, load(f)]))
const TOKEN = 'X'.repeat(200)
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

// A copy of the skill with edits: { 'scripts/build.mjs': (text) => text, ... }.
let copies = 0
const skillCopy = (edits = {}) => {
  const root = path.join(tmp, `c${copies++}`), dir = path.join(root, 'ship-digest')
  for (const d of ['scripts', 'references', 'assets']) cpSync(path.join(skill, d), path.join(dir, d), { recursive: true })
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

// The visible text of one section (or of the header): no titles, no tags, single spaces.
const textOf = (html) => html.replace(/<title>[^<]*<\/title>/g, '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim()
const partOf = (html, key) => textOf(key === 'head' ? /<header.*?<\/header>/s.exec(html)[0] : html.slice(html.indexOf(`data-section="${key}"`)).replace(/^[^>]*>/, '').split(/<section class="sd-section|<script/)[0])
const tileOf = (html, label) => textOf(new RegExp(`<dt>${label}</dt><dd>(.*?)</dd>`).exec(html)[1])
// One release with its Contents read as listing none, or not read.
const noTickets = (unread) => { const d = clone(DATA['one-release']); d.tickets = []; d.releases[0].tickets = []; if (unread) d.unknown.push('releases[v1.0.63].tickets'); return d }
// Two releases: 1.0.63 lists no tickets (read or not), 1.0.64 keeps the two known ones.
const mixed = (unread) => { const d = clone(DATA['one-release']), r = clone(d.releases[0]); r.version = '1.0.64'; r.tag = 'v1.0.64'
  d.releases[0].tickets = []; d.releases.push(r); if (unread) d.unknown.push('releases[v1.0.63].tickets'); return d }
// The one release in the week of Dec 13 to 19, every instant moved by whole hours.
const week = (hours = 0) => { const d = clone(DATA['one-release']), by = (t) => t && new Date(Date.parse(t) + hours * 3600e3).toISOString()
  Object.assign(d.period, { kind: 'week', start: '2026-12-13', end: '2026-12-19' })
  for (const r of d.releases) { r.tagged_at = by(r.tagged_at); r.ci.started_at = by(r.ci.started_at); r.ci.finished_at = by(r.ci.finished_at) }
  for (const t of d.tickets) t.lane = { opened_at: by(t.lane.opened_at), landed_at: by(t.lane.landed_at) }
  return d }
const IGNORE_COVERAGE = { 'scripts/build.mjs': (t) => edit(t, 'const unread = new Set(d.unknown)', 'const unread = new Set()') }
// The sample with the CI run of its newest release still going, as the collector writes it; `only` keeps that release alone.
const going = (only) => { const d = clone(DATA.sample), r = d.releases.at(-1)
  Object.assign(r.ci, { conclusion: null, finished_at: null }); Object.assign(r.ci.jobs.at(-1), { seconds: null, conclusion: null })
  d.unknown.push(`releases[${r.tag}].ci.conclusion`, `releases[${r.tag}].ci.finished_at`)
  if (only) d.releases = [r]
  return d }
const repeated = () => { const d = clone(DATA['one-release']); d.releases[0].tickets.push('T-1161'); return d }

// ---- Node checks. A control edits a copy of the skill; the check imports that copy.
const NODE = [
  { name: 'every input validates against references/digest.schema.json; a learning without evidence or with an unknown status does not',
    control: { 'references/digest.schema.json': (t) => edit(t, '"required": ["n", "at", "observation", "evidence",', '"required": ["n", "at", "observation",').replace('"enum": ["open", "mitigated", "fixed", "accepted"]', '"type": "string"') },
    fn: async (dir) => { const { problems } = await builder(dir)
      const noEvidence = clone(DATA.sample); delete noEvidence.learnings[0].evidence
      const badStatus = clone(DATA.sample); badStatus.learnings[1].status = 'done'
      return Object.values(DATA).every((d) => problems(d).length === 0) && problems(noEvidence).length > 0 && problems(badStatus).length > 0 } },
  { name: 'each page holds the seven sections in the version 1 order',
    control: { 'scripts/build.mjs': (t) => edit(t, "section('numbers', 1, weekly ? 'The week in numbers' : 'Today in numbers', numbers),", '') },
    fn: async (dir) => { const { page } = await builder(dir)
      return Object.values(DATA).every((d) => JSON.stringify(sectionsOf(page(d))) === JSON.stringify(ORDER)) } },
  { name: 'every link on each page is a URL the input JSON carries',
    control: { 'scripts/build.mjs': (t) => edit(t, 'isUrl(u) ? a(u, issueLabel(u))', "isUrl(u) ? a(u + '#x', issueLabel(u))") },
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
  { name: 'unread Contents read as unknown, a read empty table as zero: header, tiles, clock, flow, release and links (#432)',
    control: IGNORE_COVERAGE,
    fn: async (dir) => { const { page } = await builder(dir), zero = page(noTickets(false)), un = page(noTickets(true))
      return /1 release, 0 tickets,/.test(partOf(zero, 'head')) && /1 release, tickets unknown,/.test(partOf(un, 'head')) &&
        tileOf(zero, 'Tickets landed') === '0' && tileOf(un, 'Tickets landed') === 'unknown Contents unread for 1.0.63' &&
        tileOf(zero, 'Agent cost') === '$0.00 no tickets' && tileOf(un, 'Agent cost') === 'unknown Contents unread for 1.0.63' &&
        !/unread/.test(partOf(zero, 'clock')) && /Contents unread for 1\.0\.63: a build bar there is missing/.test(partOf(un, 'clock')) &&
        /the collector read each release report’s Contents table/.test(partOf(zero, 'flow')) && /Tickets unknown: the collector could not read the Contents table of 1\.0\.63\./.test(partOf(un, 'flow')) &&
        /tagged 14:04, 0 tickets/.test(partOf(zero, 'releases')) && /tagged 14:04, tickets unknown, Contents unread/.test(partOf(un, 'releases')) &&
        /no issues/.test(partOf(zero, 'links')) && /issues unknown/.test(partOf(un, 'links')) && !/\b0 tickets|no issues|collector read each/.test(textOf(un)) } },
  { name: 'unread issues alone keep both tickets and say issues unknown, never no issues; known issue links stay (#432)',
    control: IGNORE_COVERAGE,
    fn: async (dir) => { const { page } = await builder(dir), d = clone(DATA['one-release']), some = clone(DATA['one-release'])
      for (const t of d.tickets) { t.issues = []; d.unknown.push(`tickets[${t.id}].issues`) }
      some.tickets[0].issues = []; some.unknown.push('tickets[T-1161].issues')
      const none = clone(DATA['one-release']); for (const t of none.tickets) t.issues = []
      const h = page(d), s = page(some)
      return /1 release, 2 tickets,/.test(partOf(h, 'head')) && tileOf(h, 'Tickets landed') === '2' && /T-1161.*issues unknown.*T-1162.*issues unknown/.test(partOf(h, 'releases')) &&
        /issues unknown/.test(partOf(h, 'links')) && !/no issues/.test(textOf(h)) && /#362 other issues unknown/.test(partOf(s, 'links')) &&
        /no issues/.test(partOf(page(none), 'links')) && !/issues unknown/.test(textOf(page(none))) } },
  { name: 'one unread release beside a read one: both tickets and their links stay, every total is partial (#432)',
    control: IGNORE_COVERAGE,
    fn: async (dir) => { const { page } = await builder(dir), un = page(mixed(true)), read = page(mixed(false))
      return /2 releases, 2 known tickets \(partial\),/.test(partOf(un, 'head')) && tileOf(un, 'Tickets landed') === '2 partial: Contents unread for 1.0.63' &&
        tileOf(un, 'Agent cost') === '$4.13 estimated, partial: Contents unread for 1.0.63' &&
        /1\.0\.63 unknown/.test(partOf(un, 'compare')) && /1\.0\.63: tickets unknown/.test(partOf(un, 'compare')) && /1\.0\.64: code-projects 1, design 1/.test(partOf(un, 'compare')) &&
        /Partial: Contents unread for 1\.0\.63/.test(partOf(un, 'flow')) && /1\.0\.63 unknown/.test(partOf(un, 'flow')) &&
        /1\.0\.64 tagged 14:04, 2 tickets/.test(partOf(un, 'releases')) && /T-1161.*T-1162/.test(partOf(un, 'releases')) &&
        ['361', '362'].every((n) => hrefs(un).filter((u) => u.endsWith(`/issues/${n}`)).length === 2) &&
        /1\.0\.63: no tickets/.test(partOf(read, 'compare')) && /1\.0\.63 0/.test(partOf(read, 'flow')) && !/partial|unread|tickets unknown/i.test(textOf(read)) } },
  ...[['release rows', "tagged ${when(ms(r.tagged_at))}", "tagged ${C.hm(ms(r.tagged_at))}"], ['the clock axis', 'const dates = !weekly ? []', 'const dates = true ? []']].map(([what, from, to]) => ({
    name: `a week dates its release rows and its clock in the period zone, over a few hours too; a day stays compact (control: ${what}) (#433)`,
    control: { 'scripts/build.mjs': (t) => edit(t, from, to) },
    fn: async (dir) => { const { page } = await builder(dir), axis = (html) => [...html.matchAll(/<text class="sd-date"[^>]*>([^<]*)</g)].map((m) => m[1])
      const late = week(-24); late.releases[0].tagged_at = '2026-12-19T00:01:00Z'
      const [a, b, c, day] = [week(), week(-24), late, DATA['one-release']].map((d) => page(d))
      const dated = (html, date, time) => partOf(html, 'releases').includes(`tagged ${date} ${time},`) && same(axis(html), [date.slice(5)]) && partOf(html, 'clock').includes(`from ${date} 13:00`)
      const wide = week(); wide.releases.push({ ...clone(week(-72).releases[0]), version: '1.0.60', tag: 'v1.0.60', tickets: [] })
      return dated(a, '2026-12-19', '14:04') && dated(b, '2026-12-18', '14:04') && dated(c, '2026-12-18', '16:01') &&
        same(axis(page(wide)), ['12-16', '12-17', '12-18', '12-19']) &&
        /The week in numbers.*The week on a clock/.test(textOf(a)) && !/Today in numbers|The day on/.test(textOf(a)) &&
        /Today in numbers.*The day on a clock/.test(textOf(day)) && /1\.0\.63 tagged 14:04, 2 tickets/.test(partOf(day, 'releases')) && axis(day).length === 0 && !/2026-12-/.test(partOf(day, 'clock')) } })),
  ...[['the schema', { 'references/digest.schema.json': (t) => edit(t, '"finished_at": { "$ref": "#/$defs/timeOrNull" }', '"finished_at": { "$ref": "#/$defs/time" }') }],
    ['the word', { 'scripts/build.mjs': (t) => edit(t, "ci.conclusion === null ? 'still running'", "ci.conclusion === null ? 'unknown'") }],
    ['the wall time', { 'scripts/build.mjs': (t) => edit(t, 'timed = done.filter((r) => r.ci.finished_at)', 'timed = withCi') }]].map(([what, control]) => ({
    name: `a CI run in progress validates and builds, and the tiles, clock, jobs and links say it is still running (control: ${what}) (#592)`, control,
    fn: async (dir) => { const { page, problems } = await builder(dir), d = going(), one = going(true), html = page(d), v = d.releases.at(-1).version
      const secs = d.releases.slice(0, -1).reduce((s, r) => s + (Date.parse(r.ci.finished_at) - Date.parse(r.ci.started_at)) / 1000, 0), m = Math.round(secs / 60)
      const wall = m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min`, s = statesOf(html)
      return problems(d).length === 0 && problems(one).length === 0 && s.matched === s.all && s.wordless === 0 && !/NaN/.test(html) && !/NaN/.test(page(one)) &&
        tileOf(html, 'CI runs green') === '2 of 3 1 still running' && tileOf(html, 'CI wall time') === `${wall} 2 runs, start to finish, 1 still running` &&
        tileOf(page(one), 'CI wall time') === 'unknown 1 still running' &&
        new RegExp(`<title>CI from [^<]*, still running</title>`).test(html) && /still running/.test(partOf(html, 'compare')) &&
        new RegExp(`${v.replaceAll('.', '\\.')} Release report CI run \\d+ still running`).test(partOf(html, 'links')) && !/still running/.test(page(DATA.sample)) } })),
  { name: 'a run with no conclusion adds no CI wall time, even with a finish time set, and the tile counts every run once: timed, running or without a finish time (T-1294)',
    control: { 'scripts/build.mjs': (t) => edit(t, 'const done = withCi.filter((r) => r.ci.conclusion !== null)', 'const done = withCi') },
    fn: async (dir) => { const { page, problems } = await builder(dir), d = clone(DATA.sample), [timed, unfinished, running] = d.releases
      unfinished.ci.finished_at = null; running.ci.conclusion = null
      d.unknown.push(`releases[${unfinished.tag}].ci.finished_at`, `releases[${running.tag}].ci.conclusion`)
      const one = clone(d); one.releases = [clone(running)]
      const m = Math.round((Date.parse(timed.ci.finished_at) - Date.parse(timed.ci.started_at)) / 60000)
      return d.releases.length === 3 && !!running.ci.finished_at && m > 0 && m < 60 && problems(d).length === 0 && problems(one).length === 0 &&
        tileOf(page(d), 'CI wall time') === `${m} min 1 run, start to finish, 1 still running, 1 finish unknown` &&
        tileOf(page(one), 'CI wall time') === 'unknown 1 still running' } },
  { name: 'a ticket listed twice in one release is refused with its tag and id, and no page is written (#441)',
    control: { 'scripts/build.mjs': (t) => edit(t, 'for (const r of d.releases) for (const id of new Set(', 'for (const r of []) for (const id of new Set(') },
    fn: async (dir) => { const { page } = await builder(dir), src = path.join(dir, 'dup.json'), out = path.join(dir, 'dup.html')
      writeFileSync(src, JSON.stringify(repeated()))
      let e = null; try { execFileSync('node', [path.join(dir, 'scripts/build.mjs'), src, out], { stdio: 'pipe' }) } catch (x) { e = x }
      const html = page(DATA['one-release'])
      return e?.status === 1 && /v1\.0\.63/.test(e.stderr) && /T-1161/.test(e.stderr) && !existsSync(out) &&
        /1 release, 2 tickets/.test(partOf(html, 'head')) && /, 2 tickets.*T-1161.*T-1162/.test(partOf(html, 'releases')) && tileOf(html, 'Agent cost') === '$4.13 estimated' } },
  { name: 'distinct tickets may share an issue; release rows and flow bands add up to the distinct period totals and cost (#441)',
    control: { 'scripts/build.mjs': (t) => edit(t, 'const ticketIds = [...new Set(rels.flatMap((r) => r.tickets))]', 'const ticketIds = rels.flatMap((r) => r.tickets).slice(1)') },
    fn: async (dir) => { const { page, problems } = await builder(dir), d = clone(DATA.sample)
      d.tickets[1].issues = [...d.tickets[0].issues]
      const html = page(d), total = d.tickets.length, sum = (re, h = html) => [...h.matchAll(re)].reduce((s, m) => s + Number(m[1]), 0)
      const lines = [...html.matchAll(/<li class="sd-ticket"><span class="sd-id">([^<]*)</g)].map((m) => m[1])
      const cost = d.tickets.reduce((s, t) => s + (t.cost.usd || 0), 0), flow = html.slice(html.indexOf('data-section="flow"'), html.indexOf('data-section="releases"'))
      const usd = d.tickets.filter((t) => t.cost.usd != null).length
      return problems(d).length === 0 && total === 7 && tileOf(html, 'Tickets landed') === '7' && sum(/tagged [^,]*, (\d+) tickets?</g) === 7 &&
        sum(/<title>[^<]* to [^<]*: (\d+)<\/title>/g, flow) === 7 && same([...lines].sort(), d.tickets.map((t) => t.id).sort()) &&
        same(lines, [...d.releases].reverse().flatMap((r) => r.tickets)) && tileOf(html, 'Agent cost').startsWith(`$${cost.toFixed(2)}`) &&
        (html.match(/\$\d+\.\d\d(?: estimated)?<\/span><\/span><\/li>/g) || []).length === usd } },
]
for (const c of NODE) for (const run of c.control ? ['module', 'control'] : ['module']) {
  let dir
  try { dir = skillCopy(run === 'control' ? c.control : {}) } catch (e) { say(false, `node     control        ${c.name} (${e.message.slice(0, 80)})`); continue }
  let got = false, note = ''
  try { got = await c.fn(dir) } catch (e) { note = ' (' + String(e.message).split('\n')[0].slice(0, 80) + ')' }
  const want = run === 'module'
  say(got === want, `node     ${want ? 'holds        ' : 'control fails'}  ${c.name}${got === want ? '' : note}`)
}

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

  // The page's width with every details open.
  const widthOpen = (p) => p.evaluate(() => { document.querySelectorAll('details').forEach((x) => { x.open = true })
    return Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) })
  // The held answers a card offers, as their sentences, and the totals line.
  const offers = (p, k) => p.locator(`${card(k)} .sd-held:not([hidden]) .sd-held-row span`).allTextContents()
  const press = (p, k, what, i = 0) => p.locator(`${card(k)} .sd-${what}`).nth(i).click()
  const totals = (p) => p.locator('.fb-sum').textContent()
  // The preview, the totals and the copied JSON all say these entries, one per learning.
  const says = async (p, want) => { const j = await copied(p), pre = JSON.parse(await p.locator('.fb-json textarea').inputValue()), n = (d) => want.filter((e) => e[1] === d).length
    return same(short(j), want) && same(short(pre), want) && new Set(j.entries.map((e) => e.n)).size === want.length && validate(FEEDBACK, j).length === 0 &&
      (await totals(p)) === `${want.length} of 4 learnings answered: ${n('ticket')} to ticket, ${n('not-needed')} not needed.` }
  const reworded = () => { const d = clone(DATA.sample); d.learnings[0].observation = 'The design-browser job took most of the 1.0.62 run.'; return d }
  const fixed = () => { const d = clone(DATA.sample); d.learnings[0].status = 'fixed'; return d }

  // name, the inputs, viewport widths, colour schemes, the control's edits, fn(page, ctx, input) -> true when it holds,
  // breaks(page) -> true when the control shows the failure (without it, the control only has to make fn fail)
  const CHECKS = [
    { name: 'no script error and no request beyond the page, light and dark', widths: [1100], schemes: ['light', 'dark'],
      control: { 'assets/feedback.js': (t) => edit(t, ';(function () {', ';(function () { null.x;') },
      fn: async (p, cx) => (await p.locator('section.sd-section').count()) === 7 && cx.errors.length === 0 && cx.requests.length === 0 },
    { name: 'no sideways overflow at 390 px, light and dark, every details open (the wide diagrams scroll inside their box)', widths: [390], schemes: ['light', 'dark'],
      control: { 'assets/digest.css': (t) => edit(t, '.sd-scroll { overflow-x: auto;', '.sd-scroll { overflow-x: visible;') },
      fn: async (p) => p.evaluate(() => { document.querySelectorAll('details').forEach((x) => { x.open = true })
        return document.documentElement.scrollWidth <= innerWidth && document.body.scrollWidth <= innerWidth }) },
    { name: 'at 390 px every wide diagram scrolls inside its own box', widths: [390], schemes: ['light', 'dark'],
      control: { 'assets/digest.css': (t) => edit(t, 'min-width: 640px;', '') },
      fn: async (p) => p.evaluate(() => { const els = [...document.querySelectorAll('.sd-scroll')]; return els.length > 0 && els.every((e) => e.scrollWidth > e.clientWidth && getComputedStyle(e).overflowX === 'auto') }) },
    // The bundled token by itself, one row per theme: the control must widen the page, not only fail. The fixture is its own row.
    ...[['long-token', 'light'], ['long-token', 'dark'], ...(DATA.fixture ? [['fixture', 'light'], ['fixture', 'dark']] : [])].map(([input, scheme]) => ({
      name: `a long unbroken token wraps at 390 px, and widens the page once wrapping is removed: ${input}, ${scheme} (#435)`, only: [input], widths: [390], schemes: [scheme],
      control: { 'assets/digest.css': (t) => edit(t, 'min-width: 0; overflow-wrap: anywhere; }', 'min-width: 0; }') },
      fn: async (p) => (await widthOpen(p)) <= 390, breaks: async (p) => (await widthOpen(p)) > 390 })),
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
      control: { 'assets/feedback.js': (t) => edit(t, 'active[n].revision === rev.get(n)', 'true') },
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
    { name: 'A to B to A with a save on another learning in between: the first answer is back once, active and copied (#434)', only: ['sample'],
      control: { 'assets/feedback.js': (t) => edit(t, 'if (!live && list.length === 1 && list[0].revision === rev.get(n)) draft.answers[n] = list.pop();', '').replace('if (list.length) draft.held[n] = list;', 'if (list.length && list[0].revision !== rev.get(n)) draft.held[n] = list;') },
      fn: async (p, cx) => {
        await answer(p, 1, 'ticket', 'old note'); await cx.rebuild(reworded())
        if (!(await shown(p, 1)).held || !await says(p, [])) return false
        await answer(p, 2, null, 'unrelated'); await cx.rebuild(clone(DATA.sample))
        const one = await shown(p, 1)
        return one.d === 'ticket' && one.note === 'old note' && !one.held && await says(p, [[1, 'ticket', 'old note'], [2, null, 'unrelated']]) } },
    { name: 'A to B to A with a newer answer on the same learning: both are offered, neither is counted until picked, none is lost (#434)', only: ['sample'],
      control: { 'assets/feedback.js': (t) => edit(t, 'else if (active[n]) hold(list, active[n]);', 'else if (active[n]) list.splice(0, list.length, active[n]);') },
      fn: async (p, cx) => {
        await answer(p, 1, 'ticket', 'old note'); await cx.rebuild(reworded()); await answer(p, 1, 'not-needed', 'newer note'); await answer(p, 2, 'not-needed')
        await cx.rebuild(clone(DATA.sample))
        const both = await offers(p, 1), other = [2, 'not-needed', '']
        if (both.length !== 2 || !/Ticket it, note "old note"/.test(both[0]) || !/Not needed, note "newer note"/.test(both[1]) || !await says(p, [other])) return false
        await press(p, 1, 'recover', 0) // the matching one; the newer stays offered, also over a reload
        await p.reload()
        if (!await says(p, [[1, 'ticket', 'old note'], other]) || (await offers(p, 1)).length !== 1) return false
        await press(p, 1, 'recover') // the newer one instead: they change places
        if (!await says(p, [[1, 'not-needed', 'newer note'], other]) || !/Ticket it, note "old note"/.test((await offers(p, 1))[0])) return false
        await press(p, 1, 'discard'); await p.reload()
        return !(await shown(p, 1)).held && await says(p, [[1, 'not-needed', 'newer note'], other]) } },
    { name: 'a matching active answer beats a held one; Discard and the two-press Clear hold over a reload and a return to A (#434)', only: ['sample'],
      control: { 'assets/feedback.js': (t) => edit(t, 'draft.answers = {}; draft.held = {};', 'draft.answers = {}; save();') },
      fn: async (p, cx) => {
        await answer(p, 1, 'ticket', 'old note'); await cx.rebuild(reworded()); await answer(p, 1, 'not-needed', 'newer note'); await p.reload()
        if ((await shown(p, 1)).d !== 'not-needed' || (await offers(p, 1)).length !== 1 || !await says(p, [[1, 'not-needed', 'newer note']])) return false
        await press(p, 1, 'discard'); await cx.rebuild(clone(DATA.sample))
        const left = await offers(p, 1); if (left.length !== 1 || !/newer note/.test(left[0])) return false
        await press(p, 1, 'discard'); await p.reload(); if ((await shown(p, 1)).held || !await says(p, [])) return false
        await answer(p, 1, 'ticket', 'again'); await cx.rebuild(reworded()); await answer(p, 2, 'ticket')
        await p.locator('.fb-clear').click(); if (!await says(p, [[2, 'ticket', '']])) return false // one press wipes nothing
        await p.locator('.fb-clear').click(); if ((await shown(p, 1)).held || !await says(p, [])) return false
        await cx.rebuild(clone(DATA.sample)); return !(await shown(p, 1)).held && await says(p, []) } },
    { name: 'a draft saved by an earlier version (one bare held answer per learning) is still read (#434)', only: ['sample'],
      control: { 'assets/feedback.js': (t) => edit(t, '[].concat(held[n] || [])', '(Array.isArray(held[n]) ? held[n] : [])') },
      fn: async (p) => {
        const revs = await p.locator('li.sd-learning').evaluateAll((cs) => cs.map((c) => c.dataset.revision))
        await p.evaluate((r) => localStorage.setItem('ship-digest:' + JSON.parse(document.getElementById('sd-data').textContent).page, JSON.stringify({ answers: { 2: { decision: 'ticket', note: 'two', revision: 'old2' } },
          held: { 1: { decision: 'ticket', note: 'one', revision: r }, 3: { decision: 'not-needed', note: 'three', revision: 'old3' } } })), revs[0])
        await p.reload()
        return await says(p, [[1, 'ticket', 'one']]) && /"two"/.test((await offers(p, 2))[0]) && /"three"/.test((await offers(p, 3))[0]) } },
    { name: 'an unchanged rebuild keeps an answer; open to fixed sets it aside with its note, uncounted, until recovered, replaced or discarded (#436)', only: ['sample'],
      control: { 'scripts/build.mjs': (t) => edit(t, 'l.at, l.kind, l.status].join', 'l.at, l.kind].join') },
      fn: async (p, cx) => {
        await answer(p, 1, 'ticket', 'old note'); await cx.rebuild(clone(DATA.sample))
        if ((await shown(p, 1)).held || !await says(p, [[1, 'ticket', 'old note']])) return false
        const aside = async () => { const s = await shown(p, 1), o = await offers(p, 1); return !s.d && !s.note && s.held && o.length === 1 && /wording or status.*Ticket it, note "old note"/.test(o[0]) && await says(p, []) }
        await cx.rebuild(fixed()); if (!await aside()) return false
        await press(p, 1, 'recover'); await p.reload(); if ((await shown(p, 1)).held || !await says(p, [[1, 'ticket', 'old note']])) return false
        await cx.rebuild(clone(DATA.sample)); if (!await aside()) return false // fixed to open is a change too
        await answer(p, 1, 'not-needed', 'done'); if ((await offers(p, 1)).length !== 1 || !await says(p, [[1, 'not-needed', 'done']])) return false
        await press(p, 1, 'discard'); await p.reload()
        return !(await shown(p, 1)).held && await says(p, [[1, 'not-needed', 'done']]) } },
    { name: 'where the clipboard is refused, the JSON is shown and selected', only: ['sample'], refuse: true,
      control: { 'assets/feedback.js': (t) => edit(t, 'const fallback = () => { details.open = true; out.focus(); out.select();', 'const fallback = () => {') },
      fn: async (p) => { await p.locator('.fb-copy').click()
        const ok = await p.waitForFunction(() => { const t = document.querySelector('.fb-json textarea'); return t.closest('details').open && document.activeElement === t && t.selectionEnd - t.selectionStart === t.value.length && t.value.length > 0 }, null, { timeout: 2000 }).then(() => true, () => false)
        return ok && /refused/.test(await p.locator('.fb-status').textContent()) } },
  ]

  for (const name of engines) {
    const browser = await pw[name].launch()
    for (const c of CHECKS) for (const run of c.control ? ['module', 'control'] : ['module']) {
      const results = [], probe = run === 'control' && c.breaks ? c.breaks : c.fn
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
        try { await p.goto(built.url); got = await Promise.race([probe(p, cx, input), new Promise((r) => setTimeout(() => r(false), 15000))]) } catch (e) { got = false }
        if (cx.errors.length) got = false
        await ctx.close()
        if (got !== true) results.push(`${input} ${width}px ${scheme}${cx.errors.length ? ` (${cx.errors[0].slice(0, 60)})` : ''}`)
      }
      const held = results.length === 0, want = run === 'module' || !!c.breaks
      say(held === want, `${name.padEnd(8)} ${run === 'module' ? 'holds        ' : 'control fails'}  ${c.name}${held === want || !want ? '' : `: ${results.join('; ')}`}`)
    }
    await browser.close()
  }
}
rmSync(tmp, { recursive: true, force: true })
console.log(bad ? `${bad} unexpected` : 'ship-digest check passed')
process.exit(bad ? 1 : 0)
