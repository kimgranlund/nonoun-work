#!/usr/bin/env node
import './node-version.mjs';
// The skill's own check: does the build and the page do what SKILL.md says?
//
//   node scripts/check.mjs                                     the Node checks only (the design gate's row)
//   node scripts/check.mjs [--input <digest.json>] <project-with-playwright> [chromium,webkit]   the Node checks, then the page in each engine
//
//   node scripts/check.mjs --fixture-only --input <digest.json> <project-with-playwright> [chromium,webkit]
//     Only the browser cases that take the supplied digest. The ordinary run covers the constructed inputs.
//
// Inputs: assets/sample.digest.json (three releases, four learnings), assets/one-release.digest.json (one release, no
// learnings), with --input <digest.json> one more digest (the design gate's @digest-day row passes sdlc's plugins/sdlc/scripts/fixtures/
// digest-2026-12-19.json, the real day: eight releases, 76 tickets, 129 learnings), and long-token, the sample with a
// token of 200 Xs (no hyphen, slash or other place a browser may break it) in a learning, a ticket title and a link
// label, built in memory. Its wrapping is checked by itself in each theme, so the optional fixture never decides it. More inputs are made in memory beside the checks. Each check with a control runs twice: against
// the skill as it is, where it must hold, and against a copy with one behaviour removed by a text edit, where it must
// fail (the negative control). An edit whose text is no longer there is reported BAD, so a control never removes
// nothing. The project path only supplies Playwright (or playwright-core) and its browsers.
import { createRequire } from 'node:module'
import { execFileSync, spawnSync } from 'node:child_process'
import { cpSync, existsSync, linkSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { validate } from './schema.mjs'

const here = path.dirname(fileURLToPath(import.meta.url))
const skill = path.join(here, '..')
const args = process.argv.slice(2)
const inputAt = args.indexOf('--input'), input = inputAt < 0 ? null : args.splice(inputAt, 2)[1]
if (inputAt >= 0 && !input) { console.error('--input takes a digest JSON'); process.exit(2) }
const fixtureOnly = args[0] === '--fixture-only'
if (fixtureOnly) {
  args.shift()
  if (!input || !args[0]) { console.error('--fixture-only needs --input and a Playwright project'); process.exit(2) }
}
const load = (f) => JSON.parse(readFileSync(f, 'utf8'))
const INPUTS = { sample: path.join(skill, 'assets/sample.digest.json'), 'one-release': path.join(skill, 'assets/one-release.digest.json') }
if (input) INPUTS.fixture = path.resolve(input)
const DATA = Object.fromEntries(Object.entries(INPUTS).map(([k, f]) => [k, load(f)]))
const TOKEN = 'X'.repeat(200)
DATA['long-token'] = (() => { const d = JSON.parse(JSON.stringify(DATA.sample))
  d.learnings[0].observation = `A learning titled by ${TOKEN} overflowed.`; d.learnings[1].evidence = `.sdlc/runtime/tasks/${TOKEN}:3`
  d.tickets[0].title = TOKEN; d.links.push({ label: TOKEN, url: 'https://example.com/' + TOKEN, kind: 'link' }); return d })()
const FEEDBACK = load(path.join(skill, 'references/feedback.schema.json'))
// The sections (docs/specs/ship-digest.md, Decisions).
const ORDER = ['last', 'open', 'trend', 'recent', 'more']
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
  for (const d of ['scripts', 'references', 'assets', 'SKILL.md']) cpSync(path.join(skill, d), path.join(dir, d), { recursive: true })
  for (const [file, fn] of Object.entries(edits)) { const f = path.join(dir, file); writeFileSync(f, fn(readFileSync(f, 'utf8'))) }
  return dir
}
const builder = async (dir) => import(pathToFileURL(path.join(dir, 'scripts/build.mjs')))

// Every string in the JSON: the only URLs a link on the page may carry.
const strings = (x, out = new Set()) => { if (typeof x === 'string') out.add(x); else if (x && typeof x === 'object') for (const v of Object.values(x)) strings(v, out); return out }
const hrefs = (html) => [...html.matchAll(/<a\b[^>]*\bhref="([^"]*)"/g)].map((m) => m[1].replace(/&amp;/g, '&').replace(/&quot;/g, '"'))
const sectionsOf = (html) => [...html.matchAll(/<section class="sd-section[^"]*" id="sd-\w+" data-section="(\w+)"/g)].map((m) => m[1])
// The visible text of one section (or of the header): no titles, no tags, single spaces.
const textOf = (html) => html.replace(/<title>[^<]*<\/title>/g, '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim()
const partOf = (html, key) => textOf(key === 'head' ? /<header.*?<\/header>/s.exec(html)[0] : html.slice(html.indexOf(`data-section="${key}"`)).replace(/^[^>]*>/, '').split(/<section class="sd-section|<script/)[0])
  .replace(/ ([.,;)])/g, '$1').replace(/\( /g, '(')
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
const repeated = () => { const d = clone(DATA['one-release']); d.releases[0].tickets.push('T-1161'); return d }

// A digest with every part a newer collector adds: the sample, each key of T-1399 filled on its newest release.
const REPORT = { upgrade_notes: ['Update `sdlc`, then reload.', 'Read [the guide](https://example.com/guide) and [the list](other.md#x).'], not_tested: ['The **live** run.'], known_limits: ['One host only.'],
  changes: [{ tickets: ['T-1163'], text: '`onboard` writes the talk block', check: 'pass 6/6 (second check)' }, { tickets: ['T-1164', 'T-1165'], text: 'two tickets, one row', check: 'none (docs)' },
    { tickets: [], text: 'a change without a ticket', check: 'no independent check; its 14 tests cover it' }, { tickets: [], text: 'a merge', check: 'maintainer merge' }, { tickets: [], text: 'an unread cell', check: null }] }
const reported = () => { const d = clone(DATA.sample); Object.assign(d.releases[2], clone(REPORT)); d.learnings[0].next = 'Run the engines side by side.'; return d }
// The newest release of the sample with other checks: its local results, its CI conclusion and its jobs' conclusions.
const checked = (results, ci = 'success', jobs = ['success', 'success']) => { const d = clone(DATA.sample), r = d.releases[2]
  r.local_checks = results.map((result, i) => ({ name: `\`gate-${i}\``, result, seconds: null, sha: null })); r.ci.conclusion = ci; r.ci.jobs.forEach((j, i) => { j.conclusion = jobs[i] }); return d }
// n releases an hour apart, the newest last, each with the sample's first ticket's lane an hour before its tag.
const grown = (n) => { const d = clone(DATA.sample), base = d.releases[0], at = (h) => new Date(Date.parse('2026-12-19T09:00:00Z') + h * 3600e3).toISOString()
  Object.assign(d.period, { kind: 'week', end: '2026-12-29' }); d.tickets = []; d.releases = Array.from({ length: n }, (_, i) => { const r = clone(base), id = `T-${2000 + i}`
    d.tickets.push({ ...clone(DATA.sample.tickets[0]), id, lane: { opened_at: at(i - 0.5), landed_at: at(i) } })
    return Object.assign(r, { version: `2.0.${i}`, tag: `v2.0.${i}`, tagged_at: at(i), tickets: [id], ci: { ...r.ci, started_at: at(i), finished_at: at(i + 0.2) } }) }); return d }
const learning = (over) => ({ ...clone(DATA.sample.learnings[0]), ...over })
const idsOf = (html) => [...html.matchAll(/\bid="([^"]*)"/g)].map((m) => m[1])
const entriesOf = (html) => [...html.matchAll(/class="sd-entry[^"]*" id="([^"]*)"/g)].map((m) => m[1])
const headOf = (html) => textOf(/<h2>(.*?)<\/h2>/s.exec(html)[1])
const chartOf = (html, key) => { const x = html.slice(html.indexOf(`data-chart="${key}"`)); return x.slice(0, x.search(/<div class="sd-chart"|<ul class="sd-legend"|<details/)) }
const columns = (html, key) => chartOf(html, key).split('<span class="sd-col').slice(1).map((c) => ({ gap: c.startsWith(' sd-gap'), h: [...c.matchAll(/height:([\d.]+)%/g)].map((m) => Number(m[1])), title: /title="([^"]*)"/.exec(c)[1] }))
const cardsOf = (html) => [...html.matchAll(/<li class="sd-entry sd-learning"(.*?)<\/form><\/li>/gs)].map((m) => m[0])
const noScript = (html) => html.slice(html.indexOf('<body>'), html.indexOf('<script', html.indexOf('<body>')))

// ---- Node checks. A control edits a copy of the skill; the check imports that copy.
const B = 'scripts/build.mjs', S = 'references/digest.schema.json'
const cut = (from, to = '', file = B) => ({ [file]: (t) => edit(t, from, to) })
const NODE = [
  { name: 'the guide builds a week with two releases, one recorded price and three unknown fields',
    controls: { command: cut('digest.json page.html', 'digest.json wrong.html', 'SKILL.md'),
      cost: cut("NO_COST = 'cost not recorded'", "NO_COST = '$0.00'") },
    fn: (dir) => {
      const guide = readFileSync(path.join(dir, 'SKILL.md'), 'utf8')
      const command = /^node "\$skill\/scripts\/build.mjs" (.+)$/m.exec(guide)
      if (!command || !guide.includes('assets/week.digest.json')) return false
      const cwd = mkdtempSync(path.join(tmp, 'week-'))
      cpSync(path.join(dir, 'assets/week.digest.json'), path.join(cwd, 'digest.json'))
      const result = spawnSync(process.execPath, [path.join(dir, B), ...command[1].split(' ')], { cwd })
      const file = path.join(cwd, 'page.html')
      if (result.status !== 0 || !existsSync(file)) return false
      const html = readFileSync(file, 'utf8'), trend = partOf(html, 'trend'), more = partOf(html, 'more')
      return partOf(html, 'head').includes('2 releases, 2 tickets') && trend.includes('On average $2.00 over 1 ticket') &&
        trend.includes('1.0.2 : cost not recorded; release CI unknown;') && !trend.includes('$0.00') &&
        more.includes('3 unknown fields') && more.includes('tickets[T-0002].cost.usd')
    } },
  { name: 'unknown collector fields give one update instruction and no page',
    controls: { hint: cut('Update the design plugin', 'Check the file'), age: cut('may be older than this file'),
      method: cut('through your plugin manager'), minimum: cut('version printed by digest.py collect') },
    fn: async (dir) => { const src = path.join(dir, 'future.json'), out = path.join(dir, 'future.html')
      const d = clone(DATA.sample)
      d.extra = true
      d.releases[0].new_field = 1
      writeFileSync(src, JSON.stringify(d))
      const r = spawnSync('node', [path.join(dir, 'scripts/build.mjs'), src, out], { encoding: 'utf8' })
      return r.status === 1 && (r.stderr.match(/Update the design plugin/g) || []).length === 1 && !existsSync(out) &&
        r.stderr.includes('The design plugin may be older than this file') && r.stderr.includes('through your plugin manager') &&
        r.stderr.includes('version printed by digest.py collect') && r.stderr.includes('unknown key extra') && r.stderr.includes('unknown key new_field') } },
  { name: 'every input validates; a learning without evidence or with an unknown status, a wrong type in a new key and a repeated learning number or ticket do not',
    controls: { evidence: cut('"required": ["n", "at", "observation", "evidence",', '"required": ["n", "at", "observation",', S), status: cut('"enum": ["open", "mitigated", "fixed", "accepted"]', '"type": "string"', S),
      numbers: cut('for (const n of ns.filter(', 'for (const n of [].filter('), tickets: cut('for (const id of ids.filter(', 'for (const id of [].filter(') },
    fn: async (dir) => { const { problems } = await builder(dir), broken = (fn) => { const d = reported(); fn(d); return problems(d).length > 0 }
      return Object.values(DATA).every((d) => problems(d).length === 0) && broken((d) => { delete d.learnings[0].evidence }) && broken((d) => { d.learnings[1].status = 'done' }) &&
        broken((d) => { d.releases[2].not_tested = 'x' }) && broken((d) => { d.releases[2].known_limits = [''] }) && broken((d) => { d.releases[2].changes[0].check = 1 }) && broken((d) => { delete d.releases[2].changes[0].text }) &&
        broken((d) => { d.releases[2].changes[0].tickets = ['x'] }) && broken((d) => { d.learnings[0].next = '' }) && broken((d) => { d.learnings[1].n = 1 }) && broken((d) => { d.tickets.push(clone(d.tickets[0])) }) } },
  { name: 'an older digest, without any key of T-1399, still builds (both samples), and one with the keys, or with null in each, builds too',
    controls: { 'a missing key': cut('(xs == null ?', '(xs === null ?'), 'the schema': cut('"lines": { "type": ["array", "null"]', '"lines": { "type": ["array"]', S), 'changes null': cut('(r.changes || [])', 'r.changes') },
    fn: async (dir) => { const { page, problems } = await builder(dir), nul = reported()
      for (const k of Object.keys(REPORT)) nul.releases[2][k] = null
      const old = [DATA.sample, DATA['one-release']]
      return old.every((d) => d.releases.every((r) => Object.keys(REPORT).every((k) => !(k in r)))) && [...old, reported(), nul].every((d) => problems(d).length === 0 && page(d).includes('data-section="more"')) } },
  { name: 'a CI run in progress validates and reads still running, with its finished_at null or already set, and gives no time (#592)',
    controls: { 'the schema': cut('"finished_at": { "$ref": "#/$defs/timeOrNull" }', '"finished_at": { "$ref": "#/$defs/time" }', S), 'no time': cut('Number.isFinite(span) ?', 'true ?') },
    fn: async (dir) => { const { page, problems } = await builder(dir)
      return [null, '2026-12-19T22:20:00Z'].every((end) => { const d = checked(['ok'], null, [null, 'success']); Object.assign(d.releases[2].ci, { finished_at: end }); d.releases[2].ci.jobs[0].seconds = null
        return problems(d).length === 0 && / Checks still running Release CI still running CI job check passed CI job design-browser, /.test(partOf(page(d), 'last')) }) } },
  { name: 'each page holds the five sections in order, the newest release first and the open learnings second',
    controls: { order: cut('[head, last, learned, trend,', '[head, last, trend, learned,') },
    fn: async (dir) => { const { page, SECTIONS } = await builder(dir)
      return same(SECTIONS, ORDER) && [...Object.values(DATA), reported()].every((d) => same(sectionsOf(page(d)), ORDER)) } },
  { name: 'every link that leaves the page is a URL the JSON carries, and every link inside it leads to an entry; no id repeats and every address is letters, digits and hyphens',
    controls: { 'a built link': cut('isUrl(u) ? a(u, issueLabel(u))', "isUrl(u) ? a(u + '#x', issueLabel(u))"), 'an entry with no id': cut('<details class="sd-entry" id="${id}" tabindex="-1">', '<details class="sd-entry" tabindex="-1">'),
      'a path as a link': cut('return isUrl(url) ? `<a', 'return true ? `<a'), 'a raw version': cut("t.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') || 'x'", 't'),
      'two alike': cut('for (let i = 2; seen.has(id); i++)', 'for (let i = 2; false; i++)'), 'no letters': cut("replace(/^-+|-+$/g, '') || 'x'", "replace(/^-+|-+$/g, '')") },
    fn: async (dir) => { const { page } = await builder(dir), odd = clone(DATA.sample)
      odd.releases[0].version = '1.0.64+Build "7"'; odd.releases[1].version = '1-0-64'; odd.releases[2].version = '…'; odd.learnings.push(learning({ n: 9 }))
      return [...Object.values(DATA), reported(), grown(13), odd].every((d) => { const ok = [...strings(d)], html = noScript(page(d)), ids = idsOf(html), hs = hrefs(html), inner = hs.filter((h) => h.startsWith('#')), outer = hs.filter((h) => !h.startsWith('#'))
        return outer.length > 0 && outer.every((h) => /^https?:/.test(h) && ok.some((s) => s === h || s.includes(`](${h})`))) && inner.every((h) => ids.includes(h.slice(1))) && new Set(ids).size === ids.length &&
          same(entriesOf(html).length, d.releases.length + d.learnings.length) && entriesOf(html).every((i) => /^[A-Za-z0-9]+(-[A-Za-z0-9]+)*$/.test(i)) }) } },
  { name: 'the headline names each failed check: the release CI with its job, a job alone, a local check, an independent check; without one it says what passed and never that it worked',
    controls: { ci: cut("...(ci?.kind === 'bad' ?", '...(false ?'), jobs: cut(': badJobs.length ? [`CI job', ': false ? [`CI job'), local: cut("...local.filter((c) => c.kind === 'bad' &&", '...[].filter((c) => c &&'), who: cut("...changesOf(r).filter((c) => c.who?.bad)", '...[].filter((c) => c)'),
      'the job': cut('badJobs.length ? ` in ${list(badJobs)}` : ', 'false ? 1 : '), many: cut('failed.length > 3 ?', 'false ?'), 'no local': cut("told.join(', ') || 'no local check recorded'", "told.join(', ')"), 'the same run': cut("&& RELEASE_CI.test(c.name))).map", '&& false)).map'), 'its run alone': cut("!((ci?.kind === 'bad' || badJobs.length) && RELEASE_CI", '!(RELEASE_CI'), 'its job alone': cut("(ci?.kind === 'bad' || badJobs.length) &&", "ci?.kind === 'bad' &&"), 'passed first': cut(".sort((x, y) => (y === 'passed') - (x === 'passed'))", ''), 'a mixed one': cut("w === 'mixed result' ? 'with a mixed result' : w", 'w'), 'no ci': cut("ci ? ci.word : 'unknown'}, ${told", "ci ? ci.word : 'passed'}, ${told"),
      'a row without a ticket': cut('c.ids.join(\', \') || plain(c.text)', "c.ids.join(', ')"), backticks: cut("t.replace(/`/g, '')", 't') },
    fn: async (dir) => { const { page } = await builder(dir), h = (...x) => headOf(page(checked(...x))), who = reported(), noCi = checked(['PASS'])
      const row = (...x) => { const d = checked(['PASS', '**red**, twice'], ...x); d.releases[2].local_checks[1].name = 'Release CI on the tag'; return headOf(page(d)) }
      who.releases[2].changes[0].check = 'fail 5/6'; who.releases[2].changes[3].check = 'FAIL'; noCi.releases[2].ci = null
      const failing = Object.entries({ failure: 'failed', timed_out: 'timed out', startup_failure: 'failed to start', cancelled: 'cancelled' })
      return failing.every(([c, w]) => h(['PASS'], c) === `1.0.64: release CI ${w}` && h(['PASS'], 'success', ['success', c]) === '1.0.64: CI job design-browser failed') && h(['PASS'], 'failure', ['failure', 'success']) === '1.0.64: release CI failed in check' &&
        row('failure', ['failure', 'success']) === '1.0.64: release CI failed in check' && row('success', ['failure', 'success']) === '1.0.64: CI job check failed' && row() === '1.0.64: Release CI on the tag failed' &&
        h(['PASS', 'FAIL', '27 checks, 2 failed']) === '1.0.64: gate-1 failed; gate-2 failed' && h(['FAIL', 'FAIL', 'FAIL', 'FAIL', 'FAIL']) === '1.0.64: gate-0 failed; gate-1 failed; gate-2 failed and 2 more failed' &&
        h(['PENDING', 'PASS']) === '1.0.64: release CI passed, 1 local check passed, 1 more not finished' && h(['PASS', 'unchanged', 'PASS', '75/76 ok', 'not run', 'as before']) === '1.0.64: release CI passed, 2 local checks passed, 2 more as reported, 1 more with a mixed result, 1 more not run' && h(['unchanged', 'as before']) === '1.0.64: release CI passed, 2 local checks as reported' && h([]) === '1.0.64: release CI passed, no local check recorded' && h(['ok'], null) === '1.0.64: release CI still running, 1 local check passed' &&
        headOf(page(noCi)) === '1.0.64: release CI unknown, 1 local check passed' && headOf(page(who)) === '1.0.64: independent check of T-1163 failed; independent check of a merge failed' &&
        !/\bit work(s|ed)\b/i.test(textOf(noScript(page(DATA.sample)))) && /It does not say that the release was tried in use/.test(partOf(page(DATA.sample), 'last')) } },
  { name: 'a whole verdict in code is a result, and every unreadable row reaches the headline beside failures',
    controls: { literal: cut('verdict ? verdict[1]', 'false ? verdict[1]'), contents: cut('check === UNREAD', 'false'),
      verification: cut('c.text === UNREAD', 'false'), headline: cut('if (unread.length)', 'if (false)') },
    fn: async (dir) => { const { page } = await builder(dir), d = reported(), r = d.releases[2]
      const unread = 'this row of the report has too few or too many cells'
      r.changes = [{ tickets: ['T-1163'], text: 'an open ` tick', check: '`fail`' }]
      if (headOf(page(d)) !== '1.0.64: independent check of T-1163 failed') return false
      r.changes.push({ tickets: ['T-1164'], text: 'too | many | fail', check: unread }, { tickets: [], text: 'docs', check: unread })
      r.local_checks.push({ name: 'gate | malformed', result: unread, seconds: null, sha: null })
      const html = page(d), warnings = 'Contents row for T-1164 not readable; Contents row for docs not readable; Verification row for gate | malformed not readable'
      r.changes.shift()
      return headOf(html) === '1.0.64: independent check of T-1163 failed; ' + warnings && headOf(page(d)) === '1.0.64: ' + warnings &&
        !partOf(html, 'last').includes('independent check not recorded') && partOf(html, 'last').includes('Contents row not readable') } },
  { name: 'a result written as prose counts as passed only when it says nothing else; failed, mixed, not finished, not run and as reported keep apart',
    controls: { pending: cut('/^\\W*(?:pending|running|in progress|waiting|not finished)\\b/i.test(t)', 'false'), 'not run': cut('/^\\W*(?:not (?:yet )?(?:run|tested|checked|verified)|unverified|skipped)\\b/i.test(t)', 'false'), code: cut(".replace(/`[^`]*`/g, ' ')", ''), url: cut(".replace(/\\]\\([^)]*\\)/g, ' ')", ''),
      '0 failed': cut("'gi'), ' ok ')", "'gi'), '$&')"), 'not ok': cut('|| not.test(clean)', ''), 'not passed': cut(".replace(new RegExp(not, 'gi'), ' ')", ''), short: cut('(good && short)', '(good && false)'), settled: cut('bad && !settled &&', 'bad &&'), proof: cut('(!good && !proof)', '(!good)'), start: cut("new RegExp(`^\\\\W*${FAIL}\\\\b`, 'i').test(clean) || ", '') },
    fn: async (dir) => { const { outcome } = await builder(dir), want = {
      passed: ['PASS', 'pass (catalog parity)', '75 jobs ok in 471 s on `dce87822f`', '27 checks, 0 failed, 255 s on `dce87822f`', '46 checks, 0 failed', 'no errors', 'failures: 0', 'verified, 22 files', 'run 5 on `v1`: green', 'success', '28 of 28 checks pass', 'PASS, exit 0', '✓', '`fail` case passed', 'passed, [run 5](https://example.com/failed/run)'],
      failed: ['FAIL', 'failed', '**failed**, [run 5](https://example.com/5): packages passed, 75 of 76 jobs ok', '27 checks, 2 failed, 261 s', '3 errors', 'exit 1', 'timed out', 'cancelled', '❌', 'did not pass', 'not ok', 'crashed', 'broken', 'design gate red'],
      'mixed result': ['51 passed, red there twice, then passed alone', '56 of 57 jobs ok in 5 s', '75/76 ok', '19 pass; one failed once and passed after the fix', 'fail on one layout, then pass after the fix', 'every new case was observed failing with its change reverted', 'PASS; negative controls exit 1'],
      'not finished': ['PENDING', '**pending**', 'running', 'waiting for a runner', 'in progress', 'not finished'], 'not run': ['not run: no design file changed', 'Skipped', 'unverified', 'not tested here', 'not checked', 'not verified', 'not yet run'], 'as reported': ['', 'this row of the report has too few or too many cells', 'unchanged', '14 plugin manifests match this report', 'landed every lane'] }
      return Object.entries(want).every(([w, xs]) => xs.every((x) => outcome(x).word === w || (() => { throw new Error(`${JSON.stringify(x)}: ${outcome(x).word}, not ${w}`) })())) } },
  { name: 'every CI conclusion reads as a word of its own, and one nobody listed is shown, never as passed',
    controls: { table: cut("action_required: ['waiting', 'waiting for approval']", "action_required: ['passed', 'passed']"), running: cut("c === null ? ['waiting', 'still running']", "c === null ? ['waiting', 'unknown']"), listed: cut("['other', c || 'unknown']", "['passed', 'passed']"), empty: cut("c || 'unknown'", 'c'), 'a finished run': cut("j.conclusion !== null ? j.conclusion : ''", "true ? j.conclusion : ''"), case: cut('CI[c.toLowerCase()]', 'CI[c]') },
    fn: async (dir) => { const { page } = await builder(dir), words = { success: 'passed', SUCCESS: 'passed', failure: 'failed', timed_out: 'timed out', startup_failure: 'failed to start', cancelled: 'cancelled', action_required: 'waiting for approval', skipped: 'skipped', neutral: 'neutral', stale: 'stale', odd: 'odd', '': 'unknown' }
      const text = (c, j) => partOf(page(checked([], c, [j, 'success'])), 'last')
      return Object.entries(words).every(([c, w]) => text(c, 'success').includes(` Checks ${w} Release CI,`) && text('success', c).includes(` ${w} CI job check,`)) && text('success', null).includes(' unknown CI job check') && text(null, null).includes('Checks still running Release CI still running CI job check') } },
  { name: 'the newest release shows each part in order with what it holds, a part without data says so in one line, and one that holds nothing says that',
    controls: Object.fromEntries([['What to do', "h('What to do')"], ['Not tested yet', "h('Not tested yet')"], ['Known limits', "h('Known limits')"], ['What changed', "h('What changed')"]].map(([k, x]) => [k, cut(x, "''")]).concat([
      ['missing', cut("none('Not recorded for this release.')", "''")], ['empty', cut(": none(empty))", ": '')")], ['nothing to do', cut("'ol', 'Nothing to do, says the release report.'", "'ol'")], ['no check', cut("none('No local check recorded.')", "''")], ['ci', cut("'<span>Release CI unknown.</span>'", "''")], ['who', cut("none('Who checked these changes is not recorded in this digest.')", "''")],
      ['report', cut("'Release report unknown.'", "''")], ['pending row', cut("&& (c.kind === 'passed' || c.kind === 'waiting')))", '&& false))')], ['a failed row', cut("&& (c.kind === 'passed' || c.kind === 'waiting')))", '))')], ['without a run', cut('!(r.ci && RELEASE_CI', '!(RELEASE_CI')], ['uncovered tickets', cut('r.tickets.filter((id) => !told.has(id))', '[]')], ['rows', cut('(r.changes || [])', '[]')],
      ['bold', cut("p.replace(/\\*\\*([^*]+)\\*\\*/g, '$1')", 'p')], ['code', cut('`<code>${esc(p.slice(1, -1))}</code>`', 'esc(p)')], ['no title', cut("|| 'title unknown'", "|| ''")]])),
    fn: async (dir) => { const { page } = await builder(dir), full = partOf(page(reported()), 'last'), bare = partOf(page(DATA.sample), 'last'), d = reported(), r = d.releases[2]
      Object.assign(r, { upgrade_notes: [], not_tested: [], known_limits: [], local_checks: [], ci: null, report_url: null, changes: [REPORT.changes[0]] })
      const empty = partOf(page(d), 'last'), rowed = (result, ci) => { const x = checked(['ok']); x.releases[2].local_checks.push({ name: 'Release CI on the tag', result, seconds: null, sha: null }); if (!ci) x.releases[2].ci = null; return partOf(page(x), 'last') }
      const untitled = clone(DATA.sample); untitled.tickets.at(-1).title = null
      return /Checks passed Release CI, .*What to do Update sdlc, then reload\. Read the guide and the list\. Not tested yet The live run\. Known limits One host only\. What changed .*onboard writes the talk block T-1163 sdlc #363 \$3\.70 estimated independent check passed two tickets, one row T-1164 .*T-1165 .*no independent check a change without a ticket no independent check a merge check, as reported: maintainer merge an unread cell independent check not recorded Release report The two releases before/.test(full) &&
        page(reported()).includes('<a href="https://example.com/guide">the guide</a>') && page(reported()).includes('<code>onboard</code> writes') && !/Who checked/.test(full) &&
        /What to do Not recorded for this release\. Not tested yet Not recorded for this release\. Known limits Not recorded for this release\. What changed .*feature: sdlc: onboard writes .*\$1\.07 estimated Who checked these changes is not recorded in this digest\. Release report/.test(bare) &&
        /Checks Release CI unknown\. No local check recorded\. What to do Nothing to do, says the release report\. Not tested yet None listed in the release report\. Known limits None listed in the release report\. What changed .*T-1163 .*ship the emoji anchor examples.*reject exit 3.*Release report unknown\./.test(empty) &&
        !/Release CI on the tag/.test(rowed('PENDING', true) + rowed('run 5: green', true)) && /failed Release CI on the tag/.test(rowed('FAILED', true)) && /not finished Release CI on the tag/.test(rowed('PENDING', false)) && /title unknown/.test(partOf(page(untitled), 'last')) } },
  { name: 'one line each for the two releases before the newest, by tag time, with their own result; fewer say so; a release list out of order changes nothing',
    controls: { two: cut('rels.slice(-3, -1)', 'rels.slice(-2, -1)'), order: cut('.sort((x, y) => ms(x.tagged_at) - ms(y.tagged_at)) // oldest first', ''), one: cut("before.length < 2 ? none(before.length ? 'No other release before it on this page.'", "before.length < 1 ? none(before.length ? 'No other release before it on this page.'"), none: cut("'No release before it on this page.'", "''") },
    fn: async (dir) => { const { page } = await builder(dir), mixed = clone(DATA.sample), two = clone(DATA.sample); mixed.releases.reverse(); two.releases.shift(); two.releases[0].ci.conclusion = 'failure'
      const before = (d) => partOf(page(d), 'last').split('The two releases before ')[1]
      return before(DATA.sample) === '1.0.63 : release CI passed, 4 local checks passed, tagged 14:04, 2 tickets 1.0.62 : release CI passed, 4 local checks passed, tagged 12:40, 2 tickets' && page(mixed).split('<script')[0] === page(DATA.sample).split('<script')[0] &&
        before(two) === '1.0.63 : release CI failed, tagged 14:04, 2 tickets No other release before it on this page.' && before(DATA['one-release']) === 'No release before it on this page.' } },
  { name: 'every open learning, whatever its date, has a card with cause, next step, age, evidence and three answers, newest first; ten are in view and the rest open on a click; settled ones have no form',
    controls: { order: cut('oldest(d.learnings).reverse()', 'oldest(d.learnings)'), settled: cut("newestFirst.filter((l) => l.status === 'open')", 'newestFirst'), cap: cut('OPEN_SHOWN = 10', 'OPEN_SHOWN = 99'), rest: cut('cards(open.slice(OPEN_SHOWN))', "''"), age: cut('n > 0 ? `${plural(n', 'n > 1 ? `${plural(n'), next: cut('l.next ? md(l.next) : ', ''), named: cut("l.change !== 'none' ?", 'false ?'),
      cause: cut("l.mechanism === 'not diagnosed' ? 'Not diagnosed.' : ", ''), 'no answer yet': cut("${pill('', 'No answer yet')}", ''), settledline: cut("'Every learning in this digest is settled.'", "''"), looked: cut('No learning in this digest. The collector', 'The collector') },
    fn: async (dir) => { const { page } = await builder(dir), d = reported()
      d.learnings.push(learning({ n: 5, at: '2026-12-10T09:00:00Z', observation: 'an old one', evidence: 'a.md:1', mechanism: 'not diagnosed', change: 'T-1170' }), learning({ n: 6, at: '2026-12-18T09:00:00Z', observation: 'from yesterday', evidence: 'a.md:2', change: 'none' }), learning({ n: 7, at: '2026-12-21T09:00:00Z', observation: 'after the end', evidence: 'a.md:3' }))
      const html = page(d), texts = cardsOf(html).map(textOf), many = clone(DATA.sample); for (let i = 0; i < 12; i++) many.learnings.push(learning({ n: 10 + i, at: `2026-12-0${1 + (i % 9)}T09:00:00Z`, observation: `repeat ${i}` }))
      const big = page(many), closed = big.slice(big.indexOf('3 older open learnings')), pills = /Answer Ask for a ticket No action needed No answer yet Note Recover it Discard it$/, settled = clone(DATA.sample); settled.learnings.shift()
      return texts.length === 4 && /^after the end Cause .* Age new, since 2026-12-21/.test(texts[0]) && /^The design-browser job .* Cause The browser suite runs three engines one after another\. Next step Run the engines side by side\. Age new, since 2026-12-19 Evidence https\S+ \(confirmed\) Address/.test(texts[1]) &&
        /^from yesterday .* Next step Not recorded\. Age 1 day, since 2026-12-18/.test(texts[2]) && /^an old one Cause Not diagnosed\. Next step T-1170 is named for it\. Age 9 days, since 2026-12-10/.test(texts[3]) && texts.every((t) => pills.test(t)) && /Ages count to 2026-12-19/.test(partOf(html, 'open')) &&
        cardsOf(big).length === 13 && cardsOf(closed).length === 3 && /<details class="sd-more"><summary>$/.test(big.slice(0, big.indexOf('3 older open learnings'))) && !cardsOf(html).join().includes('A verifier failed') &&
        /Every learning in this digest is settled/.test(partOf(page(settled), 'open')) && /No learning in this digest\. The collector checks verifier fails/.test(partOf(page(DATA['one-release']), 'open')) } },
  { name: 'the words are the list of SKILL.md: not confirmed, partly fixed, no action needed, cost not recorded, no independent check, not tested yet; the page never says unverified, and what no reader can open is marked not public',
    controls: { mark: cut("unverified: 'not confirmed'", "unverified: 'unverified'"), mitigated: cut("mitigated: 'partly fixed'", "mitigated: 'mitigated'"), accepted: cut("accepted: 'no action needed'", "accepted: 'accepted'"), cost: cut("NO_COST = 'cost not recorded'", "NO_COST = '$0.00'"), check: cut("NO_CHECK = 'no independent check'", "NO_CHECK = 'unverified'"),
      ticket: cut("t.cost.usd == null ? NO_COST : ", "t.cost.usd == null ? 'unknown' : "), public: cut('>not public</span>', '></span>'), 'the skill': { 'SKILL.md': (t) => edit(t, '| partly fixed |', '| mitigated |') } },
    fn: async (dir) => { const { page } = await builder(dir), d = reported(); ['75/76 ok', 'unchanged', 'not run'].forEach((x, i) => { d.releases[2].local_checks[i].result = x }); d.tickets[4].cost = { usd: null, estimated: null, runs: null }; d.learnings[1].public = false; d.learnings[3].observation = 'x'
      const text = textOf(noScript(page(d))), list = readFileSync(path.join(dir, 'SKILL.md'), 'utf8')
      const words = ['not tested yet', 'no independent check', 'independent check not recorded', 'not confirmed', 'partly fixed', 'no action needed', 'cost not recorded', 'mixed result', 'as reported', 'not run']
      return words.every((w) => text.toLowerCase().includes(w) && list.includes(`| ${w} |`)) && !/\bunverified\b|\bmitigated\b|\baccepted\b/i.test(text) && /T-1163 sdlc #363 cost not recorded/.test(text) && text.split('not public').length === 2 && /T-1159 \(not confirmed\) not public/.test(text) } },
  { name: 'a name holds when the period grows at both ends, the numbers move, a file grows above a line, or the counts in a CI learning rise; a line that release reports repeat and a long CI job keep theirs when the period starts earlier and their evidence moves; another text in one file is another name, and the older of two alike keeps it',
    controls: { number: cut('const parts = [source(l), stem(l)]', 'const parts = [source(l), stem(l), String(l.n)]'), line: cut("l.evidence.replace(/:\\d+(?:-\\d+)?$/, '')", 'l.evidence'), counts: cut(".replace(/\\d+/g, '#')", ''), brackets: cut(".replace(/\\([^()]*\\)/g, ' ')", ''), text: cut(".replace(/\\s+/g, ' ').trim() : l.observation)", ".replace(/\\s+/g, ' ').trim() : '')"),
      report: cut(".replace(/[^/]*-release-[\\d-]+\\.md$/, 'release')", ''), job: cut('/^CI job (.+) took over half the run in /.exec(l.observation)?.[1] ?? ', ''), 'job name': cut('.exec(l.observation)?.[1] ??', '.exec(l.observation)?.[0].slice(0, 6) ??'),
      older: cut('unique(oldest(d.learnings),', 'unique(oldest(d.learnings).reverse(),'), digits: cut(': l.observation)', ": l.observation.replace(/\\d+/g, '#'))") },
    fn: async (dir) => { const { learningIds, releaseIds } = await builder(dir), id = (l, d = DATA.sample) => learningIds({ ...d, learnings: [l] }).get(l), url = 'https://example.com/run/1'
      const a = learning({ observation: 'job took over half the run in 3 of 3 runs (10 to 20 s)', evidence: url }), b = learning({ observation: 'job took over half the run in 4 of 4 runs (10 to 25 s, slow)', evidence: url }), n1 = learning({ observation: 'T-1 needs a rerun', evidence: 'NOTES.md:5' })
      const grew = clone(DATA.sample); grew.learnings.unshift(learning({ n: 1, at: '2026-12-01T00:00:00Z', observation: 'earlier' })); grew.learnings.forEach((l, i) => { l.n = i + 1 }); grew.period.start = '2026-12-01'; grew.period.end = '2026-12-30'; grew.releases.push({ ...clone(grew.releases[2]), version: '1.0.65', tag: 'v1.0.65', tagged_at: '2026-12-21T00:00:00Z' })
      const byText = (d) => new Map([...learningIds(d)].map(([l, i]) => [l.observation, i])), was = byText(DATA.sample), now = byText(grew), twin = clone(DATA.sample); twin.learnings.push(learning({ n: 5, at: '2026-12-29T00:00:00Z' }))
      const twins = [...learningIds(twin)].filter(([l]) => l.observation === DATA.sample.learnings[0].observation), rel = (d) => [...releaseIds(d).values()]
      const said = (evidence) => learning({ observation: 'The live run on Windows was not tried.', evidence }), pole = (job, evidence, k) => learning({ observation: `CI job ${job} took over half the run in ${k} of ${k} runs (10 to 20 s), the long pole`, evidence })
      const moved = id(said('docs/reports/2026-12-19-release-1-0-59.md:80')) === id(said('docs/reports/2026-12-28-release-1-0-93.md:41')) && id(said('docs/reports/2026-12-19-release-1-0-59.md:80')) !== id(said('docs/reports/2026-12-19-retro.md:80')) &&
        id(pole('lanes-1', url, 3)) === id(pole('lanes-1', url + '2', 9)) && id(pole('lanes-1', url, 3)) !== id(pole('lanes-2', url, 3))
      return moved && [...was].every(([t, i]) => now.get(t) === i) && new Set(was.values()).size === 4 && id(a) === id(b) && id(n1) === id({ ...n1, evidence: 'NOTES.md:80', n: 7, status: 'fixed', kind: 'host', at: '2027-01-01T00:00:00Z' }) && id(n1) === id({ ...n1, evidence: 'NOTES.md:80-82' }) &&
        id(n1) !== id({ ...n1, observation: 'T-2 needs a rerun' }) && id(n1) !== id({ ...n1, evidence: 'OTHER.md:5' }) && id(a) !== id({ ...a, evidence: url + '2' }) && id(a) !== id({ ...a, observation: 'job failed' }) &&
        twins.length === 2 && twins.find(([l]) => l.n === 1)[1] === was.get(DATA.sample.learnings[0].observation) && twins.find(([l]) => l.n === 5)[1] === was.get(DATA.sample.learnings[0].observation) + '-2' && same(rel(grew).slice(0, 3), ['release-1-0-62', 'release-1-0-63', 'release-1-0-64']) } },
  { name: 'the revision an earlier page saved is known for every status of a learning, so its answers can be offered; the revision now follows the text, the kind and the status alone',
    controls: { old: cut('fnv([l.observation, l.evidence, l.at, l.kind, status])', 'fnv([l.observation, l.at, l.kind, status])'), status: cut('fnv([stem(l), l.kind, l.status])', 'fnv([stem(l), l.kind])'), text: cut('fnv([stem(l), l.kind, l.status])', 'fnv([l.kind, l.status])'), counts: cut('fnv([stem(l), l.kind, l.status])', 'fnv([l.observation, l.kind, l.status])'), kind: cut('fnv([stem(l), l.kind, l.status])', 'fnv([stem(l), l.status])') },
    fn: async (dir) => { const { oldRevisions, revision } = await builder(dir), l = DATA.sample.learnings[0], now = revision(l)
      // the values the page of commit 36251f92e gave the four learnings of the sample
      return DATA.sample.learnings.every((x, i) => oldRevisions(x).includes(['1do30jq', '8bio6c', '3dniq6', '1qp53bl'][i])) && oldRevisions(l)[2] === '1w0gh6o' && revision({ ...l, at: 'x', evidence: l.evidence + '9', n: 9, observation: l.observation.replace('1499', '1600') }) === now && ['observation', 'kind', 'status'].every((k) => revision({ ...l, [k]: 'z' }) !== now) } },
  { name: 'the trend draws every release on one scale from 0 with no bar cut: cost per ticket, release CI from start to end, tickets by plugin',
    controls: { max: cut('Math.round((v / max) * 1e4) / 100', 'Math.min(80, Math.round((v / max) * 1e4) / 100)'), all: cut('const cols = rels.map(', 'const cols = rels.slice(-2).map('), per: cut('cost.usd, 0) / known.length', 'cost.usd, 0)'), split: cut('(c.parts || [[null, c.value]])', '[[null, c.value]]'), scale: cut('max ? Math.round(', 'true ? Math.round('), small: cut("x > 0 && x < 0.005 ? 'under $0.01' : ", ''), seconds: cut('if (s < 60) return `${Math.round(s)} s`; ', '') },
    fn: async (dir) => { const { page } = await builder(dir), d = grown(38); d.releases[0].tickets = Array.from({ length: 49 }, (_, i) => `T-${3000 + i}`); d.tickets.push(...d.releases[0].tickets.map((id, i) => ({ ...clone(d.tickets[0]), id, plugin: i < 30 ? 'sdlc' : 'design', cost: { usd: i ? 1 : 3, estimated: false, runs: 1 } }))); d.releases[1].ci.finished_at = new Date(Date.parse(d.releases[1].ci.started_at) + 36e4).toISOString()
      const html = page(d), [c, i, t] = ['cost', 'ci', 'tickets'].map((k) => columns(html, k)), near = (x, y) => Math.abs(x - y) < 0.02, small = clone(DATA['one-release']), zero = clone(DATA['one-release'])
      small.tickets.forEach((x) => { x.cost.usd = 0.001 }); small.releases[0].ci.finished_at = '2026-12-19T22:04:50Z'; zero.tickets.forEach((x) => { x.cost.usd = 0 })
      const usd = 1.436315, avg = 51 / 49
      return [c, i, t].every((x) => x.length === 38 && x.every((y) => !y.gap)) && near(t[0].h[0], (30 / 49) * 100) && near(t[0].h[1], (19 / 49) * 100) && near(t[5].h[0], (1 / 49) * 100) && t[0].title === '2.0.0: 49 tickets (sdlc 30, design 19)' && c[1].h[0] === 100 && near(c[0].h[0], (avg / usd) * 100) && c[0].title === '2.0.0: $1.04 per ticket' &&
        near(i[1].h[0], 50) && i[0].h[0] === 100 && i[0].title === '2.0.0: 12 min' && /All 38 releases, oldest on the left, each chart on one scale from 0/.test(partOf(html, 'trend')) && (html.match(/<li><a href="#release-2-0-\d+">/g) || []).length === 38 + 2 &&
        /under \$0\.01 per ticket/.test(partOf(page(small), 'trend')) && /release CI 20 s;/.test(partOf(page(small), 'trend')) && !/NaN/.test(page(zero)) && /\$0\.00 per ticket/.test(partOf(page(zero), 'trend')) && !columns(page(zero), 'cost')[0].gap && /One release, so there is nothing to compare yet/.test(partOf(page(zero), 'trend')) } },
  { name: 'a release without a cost is a gap, left out of the average and named; so are one without a ticket, an unread or running CI and an end before its start; a part of the costs says how many',
    controls: { gap: cut('if (!known.length) return { gap:', 'if (!known.length) return { value: 0, text: "", x:'), average: cut('mean(priced.map((t) => t.cost.usd))', 'priced.reduce((s, t) => s + t.cost.usd, 0) / ticketIds.length'), named: cut('gaps ? ` Gaps, not counted as zero: ${gaps}` : ', 'false ? 1 : '), part: cut('known.length < r.tickets.length ?', 'false ?'), none: cut("r.tickets.length ? NO_COST : cover.contents(r) ? 'tickets unknown' : 'no ticket'", 'NO_COST'),
      running: cut('r.ci && r.ci.conclusion !== null ? (ms(', 'r.ci ? (ms('), backwards: cut('return s >= 0 ? s : NaN', 'return s'), 'no ci': cut("!r.ci ? 'CI unknown' : r", 'r'), unread: cut('cover.contents(r) && !r.tickets.length ? { gap:', 'false ? { gap:') },
    fn: async (dir) => { const { page } = await builder(dir), d = grown(7), [r0, r1, r2, r3, r4, r5] = d.releases, none = { usd: null, estimated: null, runs: null }
      d.tickets[0].cost = none; r1.tickets = []; r1.ci = null; r2.ci.conclusion = null; r3.ci.finished_at = '2026-12-01T00:00:00Z'; r4.tickets.push('T-2900'); d.tickets.push({ ...clone(d.tickets[4]), id: 'T-2900', cost: none }); r5.tickets = []; d.unknown.push(`releases[${r5.tag}].tickets`); r0.ci.finished_at = null
      const html = page(d), c = columns(html, 'cost'), text = partOf(html, 'trend'), bare = clone(DATA['one-release']); bare.tickets.forEach((t) => { t.cost = none }); const idle = clone(DATA['one-release']); idle.releases[0].ci = null
      return same(c.map((x) => x.gap), [true, true, false, false, false, true, false]) && c[0].title === '2.0.0: cost not recorded' && c[0].h.length === 0 && /On average \$1\.44 over 4 tickets with a recorded cost, partly estimated\. Gaps, not counted as zero: Cost not recorded: 2\.0\.0\. No ticket: 2\.0\.1\. Tickets unknown: 2\.0\.5\./.test(text) && /\$1\.44 per ticket, estimated, recorded for 1 of 2$/.test(c[4].title) &&
        same(columns(html, 'ci').map((x) => x.gap), [true, true, true, true, false, false, false]) && /On average 12 min over 3 finished runs\. Gaps, not counted as zero: Start or end not recorded: 2\.0\.0, 2\.0\.3\. CI unknown: 2\.0\.1\. Still running: 2\.0\.2\./.test(text) && same(columns(html, 'tickets').map((x) => x.gap), [false, false, false, false, false, true, false]) &&
        !/\$0\.00|NaN/.test(noScript(html)) && /Cost per ticket Gaps, not counted as zero: Cost not recorded: 1\.0\.63\. Release CI/.test(partOf(page(bare), 'trend')) && /Release CI from start to end Gaps, not counted as zero: CI unknown: 1\.0\.63\. Tickets/.test(partOf(page(idle), 'trend')) } },
  { name: 'the last ten releases have one row each on one axis, newest first; older ones, the settled learnings, the flow and the links are closed; a build that began before the period says when',
    controls: { ten: cut('RECENT = 10', 'RECENT = 11'), order: cut('[...rows].reverse().map(row)', 'rows.map(row)'), axis: cut('- t0) / (t1 - t0)) * 1e4', '- t0) / (t1 - t0 + 36e5)) * 1e4'), older: cut("older.length ? more(plural(older.length, 'older release')", "older.length > 99 ? more(plural(older.length, 'older release')"), flow: cut("flow && more('The flow", "false && more('The flow"), settled: cut('settled.length ? more(', 'false ? more('), links: cut('links.length ? more(', 'false ? more('), unread: cut('d.unknown.length ? more(', 'false ? more('),
      early: cut('early ? `${C.day(o.b0)}', 'false ? `${C.day(o.b0)}'), floor: cut('const t0 = Math.max(floor, Math.min(...pts))', 'const t0 = Math.min(...pts)'), ticks: cut('(t1 - t0) / s <= 3', '(t1 - t0) / s <= 9'), days: cut('Math.ceil((t1 - t0) / (72 * H)) * 24 * H', '24 * H'), before: cut('floor = Math.min(C.dayStart(d.period.start), ...rows.map((x) => x.tag))', 'floor = C.dayStart(d.period.start)') },
    fn: async (dir) => { const { page } = await builder(dir), d = grown(13), html = page(d), rec = html.slice(html.indexOf('data-section="recent"'), html.indexOf('data-section="more"')), rest = html.slice(html.indexOf('data-section="more"'), html.indexOf('<script'))
      const rows = [...rec.matchAll(/<li class="sd-rec">(.*?)<span class="sd-time"[^>]*>(.*?)<\/span>/gs)], tags = rows.map((m) => Number(/sd-tag" style="left:([\d.]+)%/.exec(m[2])[1])), ticks = (h) => (h.match(/class="sd-tick"/g) || []).length
      const early = clone(DATA.sample); early.tickets[0].lane.opened_at = '2026-12-10T10:00:00-08:00'; const e = page(early), long = grown(3); long.releases[2].tagged_at = '2027-03-01T00:00:00Z'; const out = clone(DATA.sample); out.releases[0].tagged_at = '2026-12-17T10:00:00-08:00'; out.releases[1].tagged_at = '2026-12-18T10:00:00-08:00'; const o = page(out)
      return rows.length === 10 && same(rows.map((m) => />(2\.0\.\d+)</.exec(m[1])[1]), Array.from({ length: 10 }, (_, i) => `2.0.${12 - i}`)) && tags.every((t, i) => !i || t < tags[i - 1]) && Math.abs((tags[0] - tags[1]) - (tags[8] - tags[9])) < 0.05 && Math.abs(tags[9] - 5.15) < 0.05 && /The last 10 releases/.test(textOf(rec)) &&
        same([...rest.matchAll(/<details class="sd-more[^"]*"><summary>([^<]*)/g)].map((m) => m[1]), ['3 older releases', '3 other learnings', 'The flow from plugins to releases', '3 other links', '15 unknown fields']) && !/<details[^>]* open/.test(noScript(html)) && same([...rest.matchAll(/id="release-([\d-]+)"/g)].map((m) => m[1]), ['2-0-2', '2-0-1', '2-0-0']) &&
        /1\.0\.62 tagged 12:40, 2 tickets, release CI passed after 25 min, first ticket opened 2026-12-10 10:00, before this axis/.test(partOf(e, 'recent')) && /class="sd-build" style="left:0%/.test(e) && /first ticket opened 13:06/.test(partOf(e, 'recent')) && [d, early, long, DATA.sample, DATA['one-release']].every((x) => { const n = ticks(page(x)); return n >= 1 && n <= 4 }) &&
        !/sd-tag" style="left:0%.*sd-tag" style="left:0%/s.test(o) && /Partly fixed: 1 .*Fixed: 1 .*by T-1162.*No action needed: 1/.test(partOf(html, 'more')) } },
  { name: 'text from the JSON never becomes markup: tags, quotes and a closing script stay text in a title, a note, a learning, a link and the data',
    controls: { esc: cut(".replace(/</g, '&lt;')", ''), quotes: cut(".replace(/\"/g, '&quot;')", ''), data: cut(".replace(/</g, '\\\\u003c')", '') },
    fn: async (dir) => { const { page } = await builder(dir), d = reported(), x = '"><img src=x onerror=alert(1)></script><b>'
      d.repo.name = x; d.releases[2].version = x; d.releases[2].upgrade_notes = [x, `\`${x}\``, `[${x}](https://example.com/"onx=1)`]; d.releases[2].changes[0].check = x; d.releases[2].local_checks[0].name = x; d.learnings[0].observation = x; d.learnings[0].evidence = x; d.tickets[0].plugin = x; d.links[3].label = x; d.unknown.push(x)
      const html = page(d); d.learnings[1].observation = '&lt;b&gt; a > b'; if (!page(d).includes('&amp;lt;b&amp;gt; a &gt; b')) return false
      return !/<img|"onx=1/.test(html) && (html.match(/<\/script>/g) || []).length === 2 } },
  { name: 'the words of a failure and of a pass are each known: every one is written out here, alone and turned round',
    controls: { zero: cut('no|none|zero', 'no|none') },
    fn: async (dir) => { const { outcome } = await builder(dir), want = {
      passed: ['no fails', 'none failed', 'zero failures', 'without a failure', 'never failed', 'nothing failed', '0 broken links', 'no crash', 'passes', 'successful', 'all green', 'ok', '✅', 'failed: 0', 'errors = 0'],
      bad: ['fails', 'failing', 'one error', 'a failure', 'crash', 'exited 2', 'exit code 1', '✗', 'red', 'never passed', "didn't pass", 'didn’t pass', 'did not succeed', 'not green', 'not successful', 'not success', 'never green', 'did not pass', 'not succeeded'],
      mixed: ['28 failed cases before and 0 after', '51 passed, 1 failed', '9 passed, 3 of 4 ok', 'red, then ok', 'red, then green', 'red, then passed', 'failed, passed on the second run', 'failed, passed after the fix', 'the case failed with the change reverted', 'the old build failed, as observed', 'the controls failed', 'ok, the live part is not verified'],
      other: ['3 of 4 files', 'landed'], waiting: ['Pending'] }
      return Object.entries(want).every(([k, xs]) => xs.every((x) => outcome(x).kind === k || (() => { throw new Error(`${JSON.stringify(x)}: ${outcome(x).kind}, not ${k}`) })())) && outcome('skipped').kind === 'other' } },
  { name: 'who checked a change reads from the verifier cell as reports write it, and a cell that says no is never a pass',
    controls: { none: cut('/^\\W*(?:(?:none|no (?:', '/^\\W*(?:(?:nope|no (?:'), bad: cut("return { bad, word: bad || kind === 'passed'", "return { bad, word: kind === 'passed'") },
    fn: async (dir) => { const { page } = await builder(dir), said = (check) => { const d = reported(); d.releases[2].changes = [{ tickets: ['T-1163', 'T-1164', 'T-1165'], text: 'x', check }]; return / estimated ([^$]*) Release report The two/.exec(partOf(page(d), 'last'))[1] }
      const want = { 'no independent check': ['none', 'None (docs)', 'no check', 'no verifier', 'no review', 'no independent review', 'n/a', 'not checked', '', ' - '], 'independent check passed': ['pass 6/6 (third check)', 'sonnet, pass', 'no findings, pass'], 'independent check failed': ['fail 5/6'], 'independent check not recorded': [null], 'check, as reported: 5 passed, 1 failed': ['5 passed, 1 failed'] }
      return Object.entries(want).every(([w, xs]) => xs.every((x) => said(x) === w || (() => { throw new Error(`${JSON.stringify(x)}: ${said(x)}`) })())) } },
  { name: 'a digest without a release, a learning or a link says so part by part, names the days it looked at, and draws nothing',
    controls: { days: cut('d.period.start === d.period.end ? `on ', 'true ? `on '), draw: cut("!rels.length ? none('No release to draw.')", 'false ? 1') },
    fn: async (dir) => { const { page, problems } = await builder(dir), d = clone(DATA.sample); Object.assign(d, { releases: [], tickets: [], learnings: [], links: [], unknown: [] }); const day = page(d); d.period.end = '2026-12-20'; const two = page(d)
      return problems(d).length === 0 && partOf(day, 'last') === 'No release in this period The collector checks tags vX.Y.Z tagged on 2026-12-19.' && partOf(two, 'last') === 'No release in this period The collector checks tags vX.Y.Z tagged from 2026-12-19 to 2026-12-20.' &&
        /^What shipped: nonoun-work, 2026-12-19 0 releases, 0 tickets, 0 learnings\./.test(partOf(day, 'head')) && /^What shipped: nonoun-work, 2026-12-19 to 2026-12-20 /.test(partOf(two, 'head')) && partOf(day, 'trend') === 'The trend No release to draw.' && partOf(day, 'recent') === 'The releases No release to list.' && partOf(day, 'more') === 'More Nothing else in this digest.' && same(sectionsOf(day), ORDER) } },
  { name: 'no page holds "undefined", "NaN" or "null", whatever is missing: a job, a time, a title, a repository address, a plugin, a check',
    controls: { seconds: cut("s == null ? '' : `, ${dur(s)}`", '`, ${dur(s)}`'), plugin: cut("tk.get(id)?.plugin || 'unknown'", 'tk.get(id)?.plugin') },
    fn: async (dir) => { const { page } = await builder(dir), d = reported(), r = d.releases[2]
      r.ci.jobs = Array.from({ length: 5 }, (_, i) => ({ name: `j${i}`, seconds: i ? 5400 : null, conclusion: i ? 'failure' : 'success' })); r.ci.conclusion = 'failure'; r.plugins = []; d.releases[1].plugins.forEach((p) => { p.changed = true }); d.releases[0].tickets = ['T-9999']; d.releases[0].ci.finished_at = null; d.repo.url = null; d.links.push({ label: 'no address', url: 'docs/x.md', kind: 'link' })
      d.tickets[4].cost = { usd: 2, estimated: false, runs: 1 }; d.tickets[4].issues = ['https://example.com/x/pull/77', 'https://example.com/other', 'not an address']; delete d.learnings[0].next; d.learnings[0].change = 'https://example.com/fix'; d.learnings[1].evidence = 'https://example.com/run'
      const html = page(d), last = partOf(html, 'last'), text = textOf(noScript(html)), bare = partOf(page(noTickets(false)), 'last')
      return !/undefined|NaN|\bnull\b/.test(noScript(html)) && /^1\.0\.64: release CI failed in j1, j2, j3 and 1 more /.test(last) && /passed CI job j0 failed CI job j1, 1 h 30 min/.test(last) && /What changed onboard writes/.test(last) && !/class="sd-chips"/.test(html.slice(0, html.indexOf('data-section="open"'))) && /T-1163 sdlc #77 issue not an address \$2\.00 independent check passed/.test(last) &&
        /sdlc \d[^:]* rsi \d\S+ bug: code-projects: accept/.test(text) && /title unknown T-9999 issues unknown cost not recorded/.test(text) && /tagged 12:40, 1 ticket, release CI passed, first|tagged 12:40, 1 ticket, release CI passed Checks/.test(text) && /3 releases, 6 tickets, 4 learnings\. nonoun-work$/.test(partOf(html, 'head')) && html.includes('<li>no address</li>') && html.includes('<a href="https://example.com/fix">https://example.com/fix</a> is named for it.') && html.includes('<a href="https://example.com/run">https://example.com/run</a> (not confirmed)') &&
        /class="c\d"><\/i>unknown/.test(html) && !/No local check recorded|Who checked/.test(last) && /No ticket in this release\. Release report/.test(bare) && !/Who checked/.test(bare) && !/ago|unchanged:/.test(last) } },
  { name: 'the axis is labelled at round hours, from a day on at midnights, at most three steps apart from end to end, with the end labels held inside; bars, tag and run sit at their times',
    controls: { steps: cut('[1, 2, 3, 6, 12].map', '[1, 2, 6, 12].map'), hold: cut('p < 14 ? 0 : p > 86 ? -100 : -50', '-50'), run: cut("bar(`sd-ci sd-${ci.kind}`, o.c0, Number.isFinite(o.c1) ? o.c1 : o.c0)", "bar(`sd-ci sd-${ci.kind}`, o.c0, o.c0)") },
    fn: async (dir) => { const { page } = await builder(dir)
      const span = (h, tz = '-08:00') => { const d = grown(2); d.tickets = []; Object.assign(d.period, { tz, start: '2026-12-19' }); d.releases.forEach((r, i) => { Object.assign(r, { tickets: [], ci: null, tagged_at: new Date(Date.parse('2026-12-19T18:00:00Z') + i * h * 3600e3).toISOString() }) }); return page(d) }
      const ticks = (h) => [...h.matchAll(/class="sd-tick" style="left:([\d.]+)%"><span style="transform:translateX\((-?\d+)%\)">([^<]*)/g)].map((m) => `${m[3]}@${m[1]}/${m[2]}`).join(' ')
      const want = { 0: '12-19 10:00@0/0 12-19 11:00@100/-100', 2: '12-19 10:00@0/0 12-19 11:00@50/-50 12-19 12:00@100/-100', 4: '12-19 10:00@0/0 12-19 12:00@50/-50 12-19 14:00@100/-100', 7: '12-19 12:00@28.57/-50 12-19 15:00@71.43/-50', 10: '12-19 12:00@20/-50 12-19 18:00@80/-50',
        20: '12-19 12:00@10/0 12-20 00:00@70/-50', 40: '12-20@35/-50 12-21@95/-100', 100: '12-21@38/-50 12-23@86/-50', 400: '12-25@33.5/-50 12-31@69.5/-50' }
      const plus = span(4, '+05:30'), day = page(DATA.sample), times = (h) => [...h.matchAll(/<span class="sd-time" aria-hidden="true">(.*?)<\/span>/g)].map((m) => m[1]), going = checked([], null), tail = clone(DATA.sample); going.releases[2].ci.finished_at = '2026-12-20T04:00:00Z'; going.releases[2].ci.started_at = '2026-12-20T03:00:00Z'; const half = clone(DATA.sample); half.tickets[0].lane.opened_at = null; tail.tickets.forEach((t) => { t.lane.opened_at = null })
      return Object.entries(want).every(([h, w]) => ticks(span(Number(h))) === w || (() => { throw new Error(`${h} h: ${ticks(span(Number(h)))}`) })()) && ticks(plus) === '12-20 00:00@12.5/0 12-20 02:00@62.5/-50' && /tagged 2026-12-19 23:30,/.test(partOf(plus, 'recent')) && />14:00<\/span><\/span>.*>16:00<\/span>/.test(day) && times(day)[2] === '<i class="sd-build" style="left:0%;width:7.58%"></i><i class="sd-ci sd-passed" style="left:7.61%;width:7.4%"></i><i class="sd-tag" style="left:7.58%"></i>' &&
        times(day)[0] === '<i class="sd-build" style="left:71.18%;width:23.37%"></i><i class="sd-ci sd-passed" style="left:94.57%;width:5.43%"></i><i class="sd-tag" style="left:94.55%"></i>' && times(span(4))[0] === '<i class="sd-tag" style="left:100%"></i>' && /class="sd-ci sd-waiting" style="left:100%;width:0%".*sd-tag" style="left:7\d/.test(times(page(going))[0]) && /sd-build/.test(times(page(half))[2]) &&
        times(page(tail)).every((t) => !/sd-build/.test(t)) && !/first ticket opened/.test(partOf(page(tail), 'recent')) && /<div class="sd-rec-row"><span class="sd-said"><a href="#release-1-0-64">1\.0\.64<\/a>/.test(day) && /<summary class="sd-rec-row"><span class="sd-said"><b>1\.0\.63<\/b>/.test(day) } },
  { name: 'the flow stacks its bands without a gap or an overlap, plugins with most tickets first, equal ones by name, each with one colour in the flow, the trend and the legend',
    controls: { stack: cut('lcur.set(p, y0 + h); rcur.set(r.tag, y1 + h)', 'lcur.set(p, y0 + h)'), order: cut('.sort((x, y) => y[1] - x[1] || (x[0] < y[0] ? -1 : 1))', '') },
    fn: async (dir) => { const { page } = await builder(dir), html = page(DATA.sample), svg = /<div class="sd-scroll">(.*?)<\/div>/s.exec(html)[1], ends = [...svg.matchAll(/<path class="sd-band (c\d)" d="M162,(\d+) .*? 810,(\d+) L810,(\d+) .*? 162,(\d+) Z"><title>([^<]*)/g)].map((m) => m.slice(1).join(' '))
      const legend = (h) => [.../<ul class="sd-legend">(.*?)<\/ul>/s.exec(h)[1].matchAll(/class="(c\d)"><\/i>([^<]*)/g)].map((m) => m.slice(1).join(' ')), many = grown(2); many.tickets = []; many.releases[0].tickets = []; many.releases[1].tickets = []
      const add = (plugin, n) => { for (let i = 0; i < n; i++) { const id = `T-${5000 + many.tickets.length}`; many.tickets.push({ ...clone(DATA.sample.tickets[0]), id, plugin }); many.releases[0].tickets.push(id) } }
      for (const p of ['i', 'h', 'g', 'f', 'e', 'd', 'c', 'b']) add(p, 1); add('z', 2)
      const max = /<span class="sd-ends">(.*?)<\/span><\/div>/s
      return same(ends, ['c0 10 10 18 18 sdlc to 1.0.62: 1', 'c0 18 62 78 34 sdlc to 1.0.64: 2', 'c1 44 18 26 52 code-projects to 1.0.62: 1', 'c1 52 36 44 60 code-projects to 1.0.63: 1', 'c2 70 44 52 78 design to 1.0.63: 1', 'c2 78 78 86 86 design to 1.0.64: 1']) &&
        same([...svg.matchAll(/<rect class="([^"]*)" x="(\d+)" y="(\d+)" width="12" height="(\d+)"/g)].map((m) => m.slice(1).join(' ')), ['c0 150 10 24', 'c1 150 44 16', 'c2 150 70 16', 'sd-build 810 10 16', 'sd-build 810 36 16', 'sd-build 810 62 24']) &&
        same(legend(html), ['c0 sdlc', 'c1 code-projects', 'c2 design']) && same(legend(page(many)), ['c0 z', 'c1 b', 'c2 c', 'c3 d', 'c4 e', 'c5 f', 'c6 g', 'c7 h', 'c7 i']) && chartOf(html, 'tickets').includes('<span class="sd-col" title="1.0.64: 3 tickets (sdlc 2, design 1)"><i class="c0" style="height:66.67%"></i><i class="c2" style="height:33.33%"></i></span>') && chartOf(html, 'cost').includes('per ticket, estimated"><i style="height:') &&
        max.exec(html)[1] === '<span>1.0.62</span><span>1.0.64</span>' && max.exec(page(DATA['one-release']))[1] === '<span>1.0.63</span>' && !/sd-legend/.test(noScript(page(noTickets(false)))) && />2\.0\.0 10<.*>2\.0\.1 0</.test(page(many)) } },
  { name: 'small rules of the text: a cost that is not estimated says so by leaving the word out, tickets beside an unread table stay known, numbers list newest first, capitals and marks leave an address, a bracket or a second learning at one time does not shift a name',
    controls: { estimated: cut("${t.cost.estimated ? ' estimated' : ''}", ' estimated'), first: cut('ms(x.at) - ms(y.at) || x.n - y.n', 'ms(x.at) - ms(y.at)'), bracket: cut(".replace(/\\s+/g, ' ').trim()", '') },
    fn: async (dir) => { const { page, releaseIds, learningIds } = await builder(dir), d = clone(DATA.sample), url = 'https://example.com/run/1', id = (observation) => { const l = learning({ observation, evidence: url }); return learningIds({ ...d, learnings: [l] }).get(l) }
      d.tickets.forEach((t) => { t.cost = { usd: 1, estimated: false, runs: 1 } }); d.unknown.push('releases[v1.0.64].tickets'); d.period.end = '2026-12-19'
      const html = page(d), trend = partOf(html, 'trend'), two = clone(DATA.sample); two.releases[0].version = '1.0.0-RC.1'; two.releases[1].version = '(beta) 2'; two.period.end = '2026-12-20'; two.learnings = [learning({ n: 2, observation: 'second' }), learning({ n: 1, observation: 'first' }), learning({ n: 4, observation: 'twin' }), learning({ n: 3, observation: 'twin' })]
      const names = [...learningIds(two)].map(([l, i]) => [l.n, i]), twin = names.filter(([n]) => n > 2)
      return !/estimated/.test(textOf(noScript(html))) && /On average \$1\.00 over 7 tickets with a recorded cost\. /.test(trend) && /1\.0\.64 : \$1\.00 per ticket; release CI 18 min; 3 known tickets \(partial\) \(sdlc 2, design 1\) 1\.0\.63 : .* 1\.0\.62 : /.test(trend) && !/Gaps/.test(trend) && /1\.0\.64 3 \(partial\)/.test(partOf(html, 'more')) && same([...releaseIds(two).values()], ['release-1-0-0-rc-1', 'release-beta-2', 'release-1-0-64']) &&
        id('job took over half (follows v1)') === id('job took over half') && id('job (10 s) was slow') === id('job was slow') && same(names.map((x) => x[0]), [1, 2, 3, 4]) && twin[1][1] === twin[0][1] + '-2' && same(cardsOf(page(two)).map((c) => /<h3[^>]*>([^<]*)/.exec(c)[1]), ['twin', 'twin', 'second', 'first']) && /tagged 2026-12-19 17:34/.test(partOf(page(two), 'last')) &&
        same([...cardsOf(page(two))[0].matchAll(/type="radio" name="d-[\w-]+" value="([^"]*)"( checked)?/g)].map((m) => [m[1], !!m[2]]), [['ticket', false], ['not-needed', false], ['', true]]) && !/older open learning/.test(page(two)) } },
  { name: 'the page carries the data its script needs for every learning, each asset whole, and refuses a template that lost a marker or holds one twice',
    controls: { words: cut('words: l.observation', "words: ''"), marker: cut('if (as.template.split(m).length !== 2)', 'if (false)') },
    fn: async (dir) => { const { page, assets, revision, oldRevisions, learningIds } = await builder(dir), as = assets(), html = page(DATA.sample), data = JSON.parse(/<script[^>]*id="sd-data"[^>]*>(.*?)<\/script>/s.exec(html)[1]), throws = (t) => { try { page(DATA.sample, { ...as, template: t }); return false } catch (e) { return /marker/.test(e.message) } }
      const ids = learningIds(DATA.sample), words = ['open', 'partly fixed', 'fixed', 'no action needed']
      return same(data, { page: 'nonoun-work/2026-12-19..2026-12-19', repo: 'nonoun-work', period: { start: '2026-12-19', end: '2026-12-19' }, learnings: DATA.sample.learnings.map((l, i) => ({ id: ids.get(l), n: l.n, revision: revision(l), old: oldRevisions(l), source: l.evidence, at: l.at, words: l.observation, status: words[i] })) }) &&
        html.includes('<ul class="sd-chips"><li class="sd-chip">sdlc 1.8.4</li><li class="sd-chip">unchanged: context, design, dev-tools, brand-design, code-projects, rsi</li></ul>') && /no action needed\. Cause/.test(partOf(html, 'more')) && html.includes('docs/specs/ship-digest.md">Ship digest plan</a>') && html.includes('4 learnings. <a href="https://github.com/kimgranlund/nonoun-work">nonoun-work</a>') && html.split('class="fb-copy"').length === 2 &&
        [as.css, as.fbcss, as.fbjs, as.pagejs].every((x) => x.length > 500 && html.includes(x)) && /<title>What shipped: nonoun-work, 2026-12-19<\/title>/.test(html) && !/<!--@|\/\*@/.test(html) &&
        ['<!--@title-->', '<!--@body-->', '/*@data*/', '/*@digest.css*/', '/*@feedback.css*/', '/*@feedback.js*/', '/*@page.js*/'].every((m) => throws(as.template.replace(m, '')) && throws(as.template + m)) } },
  { name: 'the command says how it is used, names a file it cannot read, counts the problems and what it built, also through a link; the module can be imported without a command',
    controls: { usage: cut('if (!dest)', 'if (false)'), import: cut('if (process.argv[1] && realpathSync', 'if (realpathSync') },
    fn: async (dir) => { const cli = path.join(dir, 'scripts/build.mjs'), run = (...a) => { const r = spawnSync('node', a, { encoding: 'utf8' }); return [r.status, r.stdout.trim(), r.stderr.trim()] }, out = path.join(dir, 'o.html'), broken = path.join(dir, 'broken.json'), bare = path.join(dir, 'bare.json'), link = path.join(dir, 'linked.mjs'); writeFileSync(broken, '{'); writeFileSync(bare, '{}'); symlinkSync(cli, link)
      const usage = [2, '', 'usage: node scripts/build.mjs <digest.json> <page.html>'], b = run(cli, broken, out), c = run(cli, bare, out)
      return same(run(cli), usage) && same(run(cli, INPUTS.sample), usage) && b[0] === 1 && b[2].startsWith(`${broken}: `) && b[2].split('\n').length === 1 && c[0] === 1 && /\d+ problem\(s\); no page written$/.test(c[2]) && !existsSync(out) &&
        same(run(link, INPUTS.sample, out), [0, `built ${out}: 3 releases, 7 tickets, 4 learnings`, '']) && existsSync(out) && same(run('--input-type=module', '-e', `await import(${JSON.stringify(pathToFileURL(cli).href)})`), [0, '', '']) } },
  { name: 'the CLI preserves the digest through every output alias and can rebuild a separate page',
    controls: { 'path only': cut('target.dev === input.dev && target.ino === input.ino', 'dest === src') },
    fn: async (dir) => {
      const src = path.join(dir, 'digest.json'), out = path.join(dir, 'page.html')
      const build = (target) => spawnSync(process.execPath, [path.join(dir, B), src, target], { encoding: 'utf8' })
      const before = readFileSync(INPUTS.sample)
      writeFileSync(src, before)
      linkSync(src, src + '.hard')
      symlinkSync(src, src + '.sym')
      for (const target of [src, src + '.hard', src + '.sym', src.replace(dir, dir + '/.')]) {
        const result = build(target)
        if (!readFileSync(src).equals(before) || result.status !== 1 || !result.stderr.includes(src)) return false
      }
      const { page } = await builder(dir)
      return build(out).status === 0 && build(out).status === 0 && readFileSync(out, 'utf8') === page(DATA.sample)
    } },
  { name: 'the CLI writes the page equal to page(), and writes nothing for an input that does not validate',
    fn: async (dir) => { const { page } = await builder(dir)
      const out = path.join(tmp, 'cli.html'), badIn = path.join(tmp, 'bad.json'), badOut = path.join(tmp, 'bad.html')
      execFileSync('node', [path.join(dir, 'scripts/build.mjs'), INPUTS.sample, out], { stdio: 'ignore' })
      const b = clone(DATA.sample); b.learnings[0].mark = 'maybe'; writeFileSync(badIn, JSON.stringify(b))
      let refused = false; try { execFileSync('node', [path.join(dir, 'scripts/build.mjs'), badIn, badOut], { stdio: 'ignore' }) } catch (e) { refused = e.status === 1 }
      return readFileSync(out, 'utf8') === page(DATA.sample) && refused && !existsSync(badOut) } },
  { name: 'unread Contents read as unknown, a read empty table as zero: header, release, trend, rows and flow (#432)',
    controls: { unread: IGNORE_COVERAGE, count: cut("'tickets unknown')", "'0 tickets')"), flow: cut('if (ticketIds.length) {', 'if (true) {') },
    fn: async (dir) => { const { page } = await builder(dir), zero = page(noTickets(false)), un = page(noTickets(true)), mix = page(mixed(true)), read = page(mixed(false))
      return /1 release, 0 tickets,/.test(partOf(zero, 'head')) && /1 release, tickets unknown,/.test(partOf(un, 'head')) && /tagged 14:04, 0 tickets.*No ticket in this release\./.test(partOf(zero, 'last')) && /tagged 14:04, tickets unknown.*Tickets unknown: the Contents table of this release was not read\./.test(partOf(un, 'last')) &&
        columns(zero, 'tickets')[0].gap === false && columns(zero, 'tickets')[0].title === '1.0.63: 0 tickets' && /0 tickets in all\./.test(partOf(zero, 'trend')) && /class="sd-before"|class="fb-copy"/.test(noScript(zero)) === false && /release CI 25 min; tickets unknown/.test(partOf(mix, 'trend')) && columns(un, 'tickets').length === 0 && /Tickets by plugin Gaps, not counted as zero: Tickets unknown: 1\.0\.63\./.test(partOf(un, 'trend')) && !/\b0 tickets/.test(textOf(noScript(un))) && !/The flow/.test(zero + un) &&
        /2 releases, 2 known tickets \(partial\),/.test(partOf(mix, 'head')) && /2 known tickets \(partial\) in all/.test(partOf(mix, 'trend')) && /Partial: Contents unread for 1\.0\.63/.test(partOf(mix, 'more')) && /1\.0\.63 unknown/.test(partOf(mix, 'more')) && /1\.0\.63 0/.test(partOf(read, 'more')) && !/partial|unread|tickets unknown/i.test(textOf(noScript(read))) } },
  { name: 'unread issues alone keep both tickets and say issues unknown; known issue links stay; a ticket the JSON does not describe is unknown, not free (#432)',
    controls: { unread: IGNORE_COVERAGE, ids: cut('|| !ids.has(id)', ''), cost: cut('t ? costText(t) : NO_COST', "t ? costText(t) : ''") },
    fn: async (dir) => { const { page } = await builder(dir), d = clone(DATA['one-release']), some = clone(DATA['one-release']), gone = clone(DATA['one-release'])
      for (const t of d.tickets) { t.issues = []; d.unknown.push(`tickets[${t.id}].issues`) }
      some.unknown.push('tickets[T-1161].issues'); gone.tickets.pop()
      return /T-1161 code-projects issues unknown .*T-1162 design issues unknown/.test(partOf(page(d), 'last')) && /#361 other issues unknown/.test(partOf(page(some), 'last')) && /title unknown T-1162 issues unknown cost not recorded/.test(partOf(page(gone), 'last')) && !/issues unknown/.test(page(DATA['one-release'])) } },
  { name: 'more than one day dates every time in the period zone, over a few hours too; one day stays compact (#433)',
    controls: { when: cut('(weekly ? `${C.day(t)}', '(false ? `${C.day(t)}'), zone: cut('new Date(t + off)', 'new Date(t)'), ticks: cut('weekly ? `${C.day(t).slice(5)} ${C.hm(t)}` : C.hm(t)', 'C.hm(t)'), days: cut("d.period.kind === 'week' || ", '') },
    fn: async (dir) => { const { page } = await builder(dir), late = week(-24); late.releases[0].tagged_at = '2026-12-19T00:01:00Z'; const one = clone(DATA['one-release']); one.period.kind = 'week'
      const has = (d, t) => { const h = page(d); return partOf(h, 'last').includes(`tagged ${t},`) && partOf(h, 'recent').includes(`tagged ${t},`) && /\d\d-\d\d \d\d:00/.test(partOf(h, 'recent')) }
      const day = page(DATA['one-release'])
      return has(week(), '2026-12-19 14:04') && has(week(-24), '2026-12-18 14:04') && has(late, '2026-12-18 16:01') && has(one, '2026-12-19 14:04') && /tagged 14:04, 2 tickets/.test(partOf(day, 'recent')) && !/2026-12-/.test(partOf(day, 'recent')) } },
  { name: 'a ticket listed twice in one release is refused with its tag and id, and no page is written (#441)',
    controls: { twice: cut('for (const r of d.releases) for (const id of new Set(', 'for (const r of []) for (const id of new Set(') },
    fn: async (dir) => { const src = path.join(dir, 'dup.json'), out = path.join(dir, 'dup.html')
      writeFileSync(src, JSON.stringify(repeated()))
      let e = null; try { execFileSync('node', [path.join(dir, 'scripts/build.mjs'), src, out], { stdio: 'pipe' }) } catch (x) { e = x }
      return e?.status === 1 && /v1\.0\.63/.test(e.stderr) && /T-1161/.test(e.stderr) && !existsSync(out) } },
  { name: 'the flow bands and the trend add up to the distinct tickets, also when two releases share one; the changes past eight open on a click (#441)',
    controls: { distinct: cut('const ticketIds = [...new Set(rels.flatMap((r) => r.tickets))]', 'const ticketIds = rels.flatMap((r) => r.tickets)'), eight: cut('rows.slice(CHANGES_SHOWN).map(changeLine)', '[].map(changeLine)'), closed: cut('CHANGES_SHOWN = 8', 'CHANGES_SHOWN = 99') },
    fn: async (dir) => { const { page } = await builder(dir), html = page(DATA.sample), sum = [...html.matchAll(/<title>[^<]* to [^<]*: (\d+)<\/title>/g)].reduce((s, m) => s + Number(m[1]), 0), shared = clone(DATA.sample), big = clone(DATA.sample)
      shared.releases[1].tickets.push('T-1159'); big.releases[2].tickets = Array.from({ length: 11 }, (_, i) => `T-${4000 + i}`)
      const b = page(big), at = b.indexOf('<summary>3 more changes</summary>')
      return sum === 7 && /7 tickets in all/.test(partOf(html, 'trend')) && /3 releases, 7 tickets,/.test(partOf(page(shared), 'head')) && at > 0 && b.indexOf('T-4007') < at && b.indexOf('T-4008') > at && b.indexOf('T-4010') < b.indexOf('The two releases before') } },
]
if (!fixtureOnly) for (const c of NODE) for (const [run, edits] of [['module', {}], ...Object.entries(c.controls || {})]) {
  const want = run === 'module', line = `${c.name}${want ? '' : ` (control: ${run})`}`
  let dir
  try { dir = skillCopy(edits) } catch (e) { say(false, `node     control        ${line} (${e.message.slice(0, 120)})`); continue }
  let got = false, note = ''
  try { got = await c.fn(dir) } catch (e) { note = ' (' + String(e.message).split('\n')[0].slice(0, 80) + ')' }
  say(got === want, `node     ${want ? 'holds        ' : 'control fails'}  ${line}${got === want ? '' : note}`)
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
    const put = (d) => writeFileSync(f, page(d)); put(typeof input === 'string' ? clone(DATA[input]) : input())
    return { url: 'file://' + f, rebuild: put }
  }
  // A learning's card on the page, by the number it has in the digest the page was built from last.
  const card = async (p, k) => { const id = await p.evaluate((k) => JSON.parse(document.getElementById('sd-data').textContent).learnings.find((l) => l.n === k).id, k); return p.locator(`.sd-learning[data-id="${id}"]`) }
  const copied = async (p) => { const n = await p.evaluate(() => window.__copied.length); await p.locator('.fb-copy').click(); await p.waitForFunction((n) => window.__copied.length > n, n, { timeout: 2000 }); return JSON.parse(await p.evaluate(() => window.__copied.at(-1))) }
  const answer = async (p, k, decision, note) => { const c = await card(p, k); if (decision != null) await c.locator(`input[value="${decision}"]`).check(); if (note != null) await c.locator('textarea').fill(note) }
  const shown = async (p, k) => (await card(p, k)).evaluate((c) => [c.querySelector('input:checked').value, c.querySelector('textarea').value])
  const offers = async (p, k) => (await card(p, k)).locator('.sd-held:not([hidden]) .sd-held-row span').allTextContents()
  const press = async (p, k, what, i = 0) => (await card(p, k)).locator(`.sd-${what}`).nth(i).click()
  const status = (p) => p.locator('.fb-status').textContent()
  const asides = (p) => p.locator('.sd-aside:not([hidden]) li span').allTextContents()
  const short = (j) => j.entries.map((e) => [e.n, e.decision, e.note])
  // The preview and, when there is an answer, the copied JSON say these entries; without one the button copies nothing and says so.
  const says = async (p, want) => { const pre = JSON.parse(await p.locator('.fb-json textarea').inputValue()); if (!same(short(pre), want)) return false
    if (want.length) { const j = await copied(p); return same(short(j), want) && validate(FEEDBACK, j).length === 0 && /Nothing is filed yet\.$/.test(await status(p)) }
    const n = await p.evaluate(() => window.__copied.length); await p.locator('.fb-copy').click(); return /^There is nothing to copy/.test(await status(p)) && (await p.evaluate(() => window.__copied.length)) === n }
  // The sample with four open learnings.
  const four = () => { const d = clone(DATA.sample); for (const l of d.learnings) l.status = 'open'; return d }
  const four1 = (over) => { const d = four(); Object.assign(d.learnings[0], over); return d }
  const NEW = 'ship-digest:answers:nonoun-work', OLD = 'ship-digest:nonoun-work/2026-12-19..2026-12-19'
  const stored = (p, k) => p.evaluate((k) => localStorage.getItem(k), k)
  const store = (p, k, v) => p.evaluate(([k, v]) => localStorage.setItem(k, typeof v === 'string' ? v : JSON.stringify(v)), [k, v])
  const J = 'assets/feedback.js', P = 'assets/page.js', C = 'assets/digest.css'
  const inputs = fixtureOnly ? ['fixture'] : [...Object.keys(DATA), reported, () => grown(38)]
  const openAll = (p) => p.evaluate(() => document.querySelectorAll('details').forEach((x) => { x.open = true }))
  const width = (p) => p.evaluate(() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth))

  // name, the inputs (a name in DATA or a function that makes one), viewport widths, colour schemes, the controls' edits, fn(page, ctx) -> true when it holds
  const twins = () => { const d = four()
    d.learnings = [1, 2].map((n) => ({ ...d.learnings[0], n, evidence: 'NOTES.md:' + n }))
    return d }
  const CHECKS = [
    { name: 'identical words with different evidence keep separate answers when either entry disappears', only: [twins],
      controls: { position: cut('if (!x.old && (x.twin', 'if (false && (x.twin', J),
        forget: cut('twin: twin(l)', 'twin: false', J) },
      fn: async (p, cx) => { const one = (i) => { const d = twins(); d.learnings = [{ ...d.learnings[i], n: 1 }]; return d }
        await answer(p, 1, 'ticket', 'first')
        await cx.rebuild(one(1))
        if (!same(await shown(p, 1), ['', '']) || (await asides(p)).length !== 1) return false
        await cx.rebuild(twins()); await answer(p, 2, 'not-needed', 'second')
        for (const [i, decision, note] of [[1, 'not-needed', 'second'], [0, 'ticket', 'first']]) {
          await cx.rebuild(one(i))
          if (!await says(p, [[1, decision, note]]) || (await asides(p)).length !== 1 || (await offers(p, 1)).length) return false
        }
        await cx.rebuild(twins())
        return await says(p, [[1, 'ticket', 'first'], [2, 'not-needed', 'second']]) } },
    { name: 'no script error and no request beyond the page, light and dark', widths: [1100], schemes: ['light', 'dark'],
      controls: { error: cut(';(function () {', ';(function () { null.x;', J), request: cut('<main class="sd-page">', '<main class="sd-page"><img src="https://example.invalid/x.png" alt="">', 'assets/template.html') },
      fn: async (p, cx) => (await p.locator('section.sd-section').count()) === 5 && cx.errors.length === 0 && cx.requests.length === 0 },
    { name: 'at 390 px the page never scrolls sideways, closed or with every part open, and only the opened flow scrolls in its own box; the newest release is in view across its width', widths: [390], schemes: ['light', 'dark'],
      controls: { box: cut('.sd-scroll { overflow-x: auto;', '.sd-scroll { overflow-x: visible;', C), grid: cut('.sd-more { min-width: 0; }', '', C), flow: cut('min-width: 640px;', '', C), other: cut('.sd-cols { display: flex;', '.sd-cols { overflow-x: auto; min-width: 0; } .sd-col { min-width: 40px !important; } .sd-cols { display: flex;', C) },
      fn: async (p) => { const read = () => p.evaluate(() => { const e = document.querySelector('#sd-last .sd-entry').getBoundingClientRect()
        return { w: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth), entry: e.left >= 0 && e.right <= innerWidth && e.width > 300,
          boxes: [...document.querySelectorAll('.sd-page *')].filter((x) => x.checkVisibility() && x.scrollWidth > x.clientWidth + 1 && x.clientWidth && /auto|scroll/.test(getComputedStyle(x).overflowX)).map((x) => x.className), flows: document.querySelectorAll('.sd-flow').length } })
        const closed = await read(); await openAll(p); const open = await read()
        return closed.w <= 390 && closed.entry && closed.boxes.length === 0 && open.w <= 390 && open.entry && same(open.boxes, Array(open.flows).fill('sd-scroll')) } },
    ...['light', 'dark'].map((scheme) => ({ name: `a long unbroken token wraps at 390 px with every part open, ${scheme} (#435)`, only: ['long-token'], widths: [390], schemes: [scheme],
      controls: { wrap: cut('min-width: 0; overflow-wrap: anywhere; }', 'min-width: 0; }', C) }, fn: async (p) => { await openAll(p); return (await width(p)) <= 390 } })),
    { name: 'an address opens each closed part around its release or learning, shows it and moves the focus there: from the address bar, from a link, and again after the reader closed it; an unknown one does nothing', only: [() => { const d = grown(13); for (let i = 0; i < 12; i++) d.learnings.push(learning({ n: 10 + i, observation: `repeat ${i}`, at: `2026-12-1${i % 9}T09:00:00Z` })); return d }], widths: [390],
      controls: { load: cut('  reveal(location.hash);\n})();', '})();', P), hash: cut("window.addEventListener('hashchange', () => reveal(location.hash));", '', P), again: cut('if (link) reveal(link.hash);', '', P), open: cut('x.open = true;', 'x;', P), focus: cut('entry.focus({ preventScroll: true });', '', P), unknown: cut('if (!entry) return;', '', P),
        view: cut("entry.scrollIntoView({ block: 'start' });", 'setTimeout(() => scrollTo(0, 0), 60);', P), tabindex: cut('<details class="sd-entry" id="${relId.get(r)}" tabindex="-1">', '<details class="sd-entry" id="${relId.get(r)}">') },
      fn: async (p, cx) => { const ids = await p.locator('.sd-entry').evaluateAll((xs) => xs.map((x) => x.id)), url = p.url()
        const there = (id) => p.waitForFunction((id) => { const x = document.getElementById(id), r = x.getBoundingClientRect(); let open = true; for (let y = x; y; y = y.parentElement) if (y.tagName === 'DETAILS' && !y.open) open = false
          return open && document.activeElement === x && r.top >= -2 && r.top < innerHeight && r.height > 0 }, id, { timeout: 1500 }).then(async () => { await p.waitForTimeout(80); return p.evaluate((id) => { const r = document.getElementById(id).getBoundingClientRect(); return r.top >= -2 && r.top < innerHeight }, id) }, () => false)
        if (ids.length !== 13 + 16) return false
        const pick = [ids[0], ids.find((i) => i === 'release-2-0-8'), ids.find((i) => i === 'release-2-0-0'), await p.locator('.sd-settled .sd-entry').first().getAttribute('id'), await p.locator('.sd-more .sd-learning').last().getAttribute('id')]
        for (const id of pick) { await p.goto('about:blank'); await p.goto(`${url}#${id}`); if (!await there(id)) return false }
        await p.goto('about:blank'); await p.goto(url)
        for (const id of pick) { await p.evaluate((id) => { location.hash = id }, id); if (!await there(id)) return false } // the address bar on an open page
        await p.goto('about:blank'); await p.goto(url); const link = p.locator('.sd-before a').first(), id = (await link.getAttribute('href')).slice(1)
        for (let i = 0; i < 2; i++) { await link.click(); if (!await there(id)) return false; await p.evaluate((id) => { document.getElementById(id).open = false; document.activeElement.blur() }, id) }
        await p.evaluate(() => { document.addEventListener('click', (e) => e.preventDefault()); scrollTo(0, 0) }) // a host that keeps the address
        await link.click(); if (!await there(id)) return false
        await p.evaluate(() => { location.hash = 'release-9-9-9' }); await p.waitForTimeout(50); return cx.errors.length === 0 } },
    { name: 'every link inside the page leads to an entry it can show', only: fixtureOnly ? inputs : ['sample', reported, () => grown(13)],
      controls: { target: cut('<a href="#${relId.get(r)}">${esc(r.version)}</a>: ${esc(headline(r))}', '<a href="#gone">${esc(r.version)}</a>: ${esc(headline(r))}') },
      fn: async (p) => { const hs = await p.locator('a[href^="#"]').evaluateAll((as) => as.map((a) => [a.hash, !!document.getElementById(a.hash.slice(1))])); return hs.length > 3 && hs.every((h) => h[1]) } },
    { name: 'answers in place survive a reload; No answer yet takes one back; a note alone stays, is not copied and the page says so; the copy names each learning and says that nothing is filed', only: [four],
      controls: { keep: cut('localStorage.setItem(key, JSON.stringify(store))', 'void 0', J), back: cut('else { const now = activeOf(id); if (now) drop(now); }', '', J), note: cut('now.filter((o) => o.x.decision)', 'now', J), told: cut("(notes ? ' ' +", "(false ? ' ' +", J), filed: cut("text + ' Nothing is filed yet.'", 'text', J), stale: cut("      status.textContent = '';\n", '', J), empty: cut('if (draw()) kitCopy', 'if (draw() + 1) kitCopy', J), order: cut('.sort((x, y) => x.n - y.n)', '.sort((x, y) => y.n - x.n)', J) },
      fn: async (p) => { if (!await says(p, []) || !same(await shown(p, 1), ['', ''])) return false
        await answer(p, 3, 'not-needed'); await answer(p, 1, 'ticket', 'time each engine'); await answer(p, 4, null, 'only a note'); await p.reload()
        const want = [[1, 'ticket', 'time each engine'], [3, 'not-needed', '']]
        if (!same(await shown(p, 1), ['ticket', 'time each engine']) || !same(await shown(p, 4), ['', 'only a note']) || !await says(p, want)) return false
        const j = await copied(p), id = await (await card(p, 1)).getAttribute('data-id'); if (j.entries[0].id !== id || j.page !== 'nonoun-work/2026-12-19..2026-12-19' || (await status(p)) !== 'Copied. Paste it in the chat. Nothing is filed yet.') return false
        if ((await p.locator('.fb-sum').textContent()) !== '2 of 4 open learnings answered: 1 ask for a ticket, 1 need no action. 1 note without an answer will not be copied.') return false
        await answer(p, 1, ''); if ((await status(p)) !== '' || !same(await shown(p, 1), ['', 'time each engine']) || !await says(p, [want[1]])) return false
        await answer(p, 3, ''); await answer(p, 1, null, ''); await answer(p, 4, null, ''); await p.reload(); return same(await shown(p, 3), ['', '']) && !/note/.test(await p.locator('.fb-sum').textContent()) && await says(p, []) } },
    { name: 'one copy button, after the last open learning, the closed ones too, and before the trend; a page without an open learning has none', only: [() => { const d = clone(DATA.sample); for (let i = 0; i < 12; i++) d.learnings.push(learning({ n: 10 + i, observation: `repeat ${i}` })); return d }],
      controls: { two: cut("section('more', 'More', rest", "section('more', 'More', '<button class=\"fb-copy\"></button>' + rest"), none: cut("(open.length ? `<section class=\"fb-overall\"", "(true ? `<section class=\"fb-overall\"") },
      fn: async (p, cx) => { const ok = await p.evaluate(() => { const b = [...document.querySelectorAll('.fb-copy')], after = (x, y) => !!(x.compareDocumentPosition(y) & Node.DOCUMENT_POSITION_FOLLOWING), cards = [...document.querySelectorAll('.sd-learning')]
          return b.length === 1 && cards.length === 13 && cards.every((c) => after(c, b[0])) && after(b[0], document.getElementById('sd-trend')) })
        await cx.rebuild(clone(DATA['one-release'])); return ok && (await p.locator('.fb-copy').count()) === 0 && cx.errors.length === 0 } },
    { name: 'the page is built again with one more release, an earlier learning and a longer period: the answers are found, counted once and copied under the new numbers; a page of another day finds them too', only: [four],
      controls: { period: cut("'ship-digest:answers:' + data.repo", "'ship-digest:answers:' + data.page", J), 'neither name nor place': { ...cut('const parts = [source(l), stem(l)]', 'const parts = [source(l), stem(l), String(l.n)]'), ...cut('return like.length === 1 ? like[0] : null;', 'return null;', J) } },
      fn: async (p, cx) => { await answer(p, 1, 'ticket', 'time each engine'); await answer(p, 4, 'not-needed')
        const d = four(), first = learning({ n: 1, at: '2026-12-10T09:00:00Z', observation: 'an earlier one', evidence: 'NOTES.md:1' }); d.learnings.forEach((l) => { l.n++ }); d.learnings.unshift(first); Object.assign(d.period, { kind: 'week', start: '2026-12-10', end: '2026-12-20' })
        d.releases.push({ ...clone(d.releases[2]), version: '1.0.65', tag: 'v1.0.65', tagged_at: '2026-12-20T10:00:00-08:00' }); await cx.rebuild(d)
        if (!same(await shown(p, 2), ['ticket', 'time each engine']) || !same(await shown(p, 1), ['', '']) || (await offers(p, 2)).length || (await asides(p)).length || !await says(p, [[2, 'ticket', 'time each engine'], [5, 'not-needed', '']])) return false
        const other = four(); other.period.start = other.period.end = '2026-12-21'; other.learnings.splice(1); await cx.rebuild(other)
        if (!await says(p, [[1, 'ticket', 'time each engine']]) || !same(await asides(p), ['No action needed, for: Two release reports kept a Still UNVERIFIED line for a check that needs the network. (not on this page)'])) return false
        await cx.rebuild(d); return await says(p, [[2, 'ticket', 'time each engine'], [5, 'not-needed', '']]) } },
    { name: 'answers of the old kind, saved under the dates of any earlier page, are offered and never changed: recovered, discarded, or listed when their learning is not open or not here; another repository, another key and a broken one are left alone', only: [four],
      controls: { read: cut('store.saved.concat(oldAnswers())', 'store.saved', J), revision: cut('l.old.includes(x.revision)', 'l.old.includes(n)', J), done: cut('if (x.old) store.done.push(x.k);', '', J), dates: cut('|| !/^\\d{4}-\\d\\d-\\d\\d\\.\\.\\d{4}-\\d\\d-\\d\\d$/.test(page)', '', J), repo: cut('!name.startsWith(oldKey) || ', '', J), broken: cut('try { got = JSON.parse(localStorage.getItem(name)) || {}; } catch (e) { continue; }', 'got = JSON.parse(localStorage.getItem(name)) || {};', J),
        held: cut('[got.answers, got.held]', '[got.answers]', J), bare: cut('of [].concat(list).filter(Boolean)', 'of list', J), nul: cut('.filter(Boolean)', '', J), empty: cut('(x.decision || x.note) && !store', '!store', J), twice: cut(' && !out.some((o) => o.k === k)', '', J), said: cut("x.old ? 'An answer from an earlier page' : ", '', J) },
      fn: async (p) => { const rev = { 1: '1do30jq', 2: '8bio6c', 3: '3dniq6' } // as the page of commit 36251f92e saved them: 2 when it was mitigated, 3 when it was fixed
        const old = { answers: { 1: { decision: 'ticket', note: 'one', revision: rev[1] }, 2: { decision: null, note: '', revision: rev[2] }, 7: { decision: 'not-needed', note: 'gone', revision: 'nope' }, 4: { decision: 'ticket', note: '', revision: '1qp53bl' }, 8: { decision: null, note: 'only words', revision: '1qp53bl' } }, held: { 2: { decision: 'not-needed', note: 'bare', revision: rev[2] }, 3: [null, { decision: 'ticket', note: 'three', revision: rev[3] }, { decision: 'ticket', note: 'three', revision: rev[3] }], 4: null } }
        for (const day of ['01', '18', '31']) await store(p, `ship-digest:nonoun-work/2026-12-${day}..2026-12-${day}`, day === '18' ? '{broken' : 'null'); await store(p, OLD, old); await store(p, 'ship-digest:nonoun-play/2026-12-19..2026-12-19', { answers: { 1: { decision: 'ticket', note: 'other repo', revision: rev[1] } } }); await store(p, 'ship-digest:nonoun-work/notes', { answers: { 1: { decision: 'ticket', note: 'no dates', revision: rev[1] } } })
        await store(p, 'ship-digest:nonoun-work/2026-12-13..2026-12-19', { answers: { 9: { decision: 'not-needed', note: 'week', revision: rev[1] } } }); await p.reload()
        const one = await offers(p, 1), want = 'An answer from an earlier page waits for you: Ask for a ticket, note "one".'
        if (!same([...one].sort(), [want, 'An answer from an earlier page waits for you: No action needed, note "week".']) || !/note "bare"/.test((await offers(p, 2)).join()) || (await offers(p, 2)).length !== 1 || (await offers(p, 3)).length !== 1 || !await says(p, [])) return false
        if (!same((await offers(p, 4)).sort(), ['An answer from an earlier page waits for you: Ask for a ticket.', 'An answer from an earlier page waits for you: no answer, note "only words".'])) return false
        if (!same(await asides(p), ['No action needed, note "gone", for: learning 7 on the page 2026-12-19..2026-12-19 (not on this page)'])) return false
        await press(p, 1, 'recover', one.indexOf(want)); await press(p, 3, 'discard'); await p.locator('.sd-aside summary').click(); await p.locator('.sd-aside .sd-discard').click(); await p.reload()
        return await says(p, [[1, 'ticket', 'one']]) && (await offers(p, 1)).length === 1 && (await offers(p, 3)).length === 0 && (await asides(p)).length === 0 && (await stored(p, OLD)) === JSON.stringify(old) } },
    { name: 'an answer for an earlier wording waits: it is offered, not counted or copied; recovered it counts for the new wording; when the first wording returns the answer is active again; with a newer one both are offered and none is lost', only: [four],
      controls: { revision: cut('!x.aside && x.revision === l.revision }', '!x.aside }', J), like: cut('return like.length === 1 ? like[0] : null;', 'return null;', J), aside: cut('for (const o of all()) if (o.l === l) o.x.aside = true;', '', J), swap: cut('if (now) now.aside = true; put', 'if (now) drop(now); put', J), update: cut('if (now) { now.decision = decision; now.note = note; return; }', '', J), offered: cut('list.hidden = !held.length;', '', J) },
      fn: async (p, cx) => { const B1 = four1({ observation: 'The design-browser job took most of the 1.0.62 run.' }); await answer(p, 1, 'ticket', 'old note'); await answer(p, 2, 'not-needed'); await cx.rebuild(clone(B1))
        const told = 'An answer saved for an earlier wording of this learning waits for you: Ask for a ticket, note "old note".', two = [2, 'not-needed', '']
        if (!same(await offers(p, 1), [told]) || !same(await shown(p, 1), ['', '']) || !await says(p, [two])) return false
        await cx.rebuild(four()); if ((await offers(p, 1)).length || !await says(p, [[1, 'ticket', 'old note'], two])) return false // the first wording again
        await cx.rebuild(clone(B1)); await answer(p, 1, 'not-needed', 'newer'); await cx.rebuild(four())
        const both = await offers(p, 1); if (both.length !== 2 || !/old note/.test(both[0]) || !/newer/.test(both[1]) || !await says(p, [two])) return false
        await press(p, 1, 'recover', 0); await p.reload(); if (!await says(p, [[1, 'ticket', 'old note'], two]) || (await offers(p, 1)).length !== 1) return false
        await press(p, 1, 'recover'); if (!await says(p, [[1, 'not-needed', 'newer'], two]) || !/^Another answer saved for this learning waits for you: .*old note/.test((await offers(p, 1))[0])) return false
        await answer(p, 1, ''); await answer(p, 1, null, ''); if ((await offers(p, 1)).length !== 1 || !await says(p, [two])) return false // taking it back does not wake the other one
        await press(p, 1, 'discard'); await p.reload(); if ((await offers(p, 1)).length || !await says(p, [two])) return false
        await answer(p, 1, 'ticket'); await cx.rebuild(four1({ kind: 'host' })); return JSON.parse(await stored(p, NEW)).done.length === 0 && (await offers(p, 1)).length === 1 && await says(p, [two]) } }, // the last page: another kind, the same name
    { name: 'an answer whose learning is settled or gone is listed with its words and its state, not copied, and is active again when the learning is open again; two learnings with the same evidence and time share no answer', only: [four],
      controls: { list: cut('aside.hidden = !rest.length;', '', J), state: cut("' (now: ' + l.status + ')'", "''", J), only: cut('like.length === 1 ? like[0] : null', 'like[0] || null', J), kind: cut('l.status])', "'x'])") },
      fn: async (p, cx) => { await answer(p, 1, 'ticket', 'a'); await answer(p, 3, 'not-needed'); await cx.rebuild(four1({ status: 'mitigated' })); const words = DATA.sample.learnings[0].observation
        if (!same(await asides(p), [`Ask for a ticket, note "a", for: ${words} (now: partly fixed)`]) || !await says(p, [[3, 'not-needed', '']]) || (await p.locator('.sd-aside summary').textContent()) !== '1 saved answer for learnings that are not open on this page') return false
        const none = four(); for (const l of none.learnings) l.status = 'fixed'; await cx.rebuild(none); if ((await asides(p)).length !== 2 || cx.errors.length || !/^2 saved answers for/.test(await p.locator('.sd-aside summary').textContent())) return false
        await cx.rebuild(four()); if ((await asides(p)).length || !await says(p, [[1, 'ticket', 'a'], [3, 'not-needed', '']])) return false
        const twins = four1({ observation: 'one reworded' }); twins.learnings.push({ ...clone(twins.learnings[0]), n: 5, observation: 'another at the same place' }); await cx.rebuild(twins)
        if ((await offers(p, 1)).length || (await offers(p, 5)).length) return false
        for (const over of [{ at: '2026-12-19T01:00:00Z' }, { evidence: 'elsewhere.md:1' }]) { await cx.rebuild(four1({ observation: 'one reworded', ...over })); if ((await offers(p, 1)).length || (await asides(p)).length !== 1) return false } // the place alone or the time alone is not enough
        await cx.rebuild(twins); return /\(not on this page\)$/.test((await asides(p))[0]) } },
    { name: 'Clear asks once, then empties the answers and offers of the open learnings here, and leaves those of other learnings', only: [four],
      controls: { all: cut('if (cards.has(o.l?.id)) drop(o.x);', 'drop(o.x);', J), none: cut('if (cards.has(o.l?.id)) drop(o.x);', '', J), said: cut("status.textContent = 'Cleared the answers to the open learnings on this page.';", '', J) },
      fn: async (p, cx) => { await store(p, OLD, { answers: { 4: { decision: 'ticket', note: 'old', revision: '1qp53bl' } } }); await answer(p, 1, 'ticket'); await answer(p, 2, 'not-needed'); await answer(p, 3, 'ticket'); const less = four1({ status: 'fixed' }); less.learnings.splice(2, 1); await cx.rebuild(less)
        if ((await offers(p, 4)).length !== 1 || (await asides(p)).length !== 2) return false
        await p.locator('.fb-clear').click(); if (!await says(p, [[2, 'not-needed', '']])) return false // one press wipes nothing
        await p.locator('.fb-clear').click(); if (!/^Cleared the answers/.test(await status(p)) || !await says(p, [])) return false
        await p.reload(); return (await offers(p, 4)).length === 0 && (await asides(p)).length === 2 && await says(p, []) } },
    { name: 'two pages of one repository open at once keep both answers, and the copy holds what either saved', only: [four],
      controls: { fresh: cut('load(); edit();', 'edit();', J), copy: cut("addEventListener('click', () => {\n    load();", "addEventListener('click', () => {", J) },
      fn: async (p, cx) => { const q = await cx.ctx.newPage(); q.on('pageerror', (e) => cx.errors.push(String(e))); await q.goto(p.url()); await answer(p, 1, 'ticket', 'from p'); await answer(q, 2, 'not-needed'); await answer(q, 1, null, null); await p.locator('.fb-copy').click()
        const j = JSON.parse(await p.evaluate(() => window.__copied.at(-1))); await p.reload(); if (!same(short(j), [[1, 'ticket', 'from p'], [2, 'not-needed', '']]) || !await says(p, [[1, 'ticket', 'from p'], [2, 'not-needed', '']])) return false
        await q.reload(); await answer(p, 2, ''); await answer(q, 2, ''); return await says(q, [[1, 'ticket', 'from p']]) && cx.errors.length === 0 } }, // taken back in both
    { name: 'a browser that keeps nothing still takes and copies answers, and the page says that they are not kept; a stored value that is no list is read as empty', only: [four],
      controls: { said: cut("(kept ? '' :", "(true ? '' :", J), kept: cut('if (!kept) return;', '', J), shape: cut("[].concat(got.saved).filter((x) => typeof x?.id === 'string')", 'got.saved', J) },
      fn: async (p) => { for (const v of ['5', 'null', '{"saved":7,"done":3}', '{"saved":[null,{"id":4}]}', '[]', '{x']) { await store(p, NEW, v); await store(p, OLD, { answers: { 2: { decision: 'ticket', note: 'old', revision: '8bio6c' } } }); await p.reload(); if ((await asides(p)).length || (await offers(p, 2)).length !== 1) return false; await answer(p, 1, 'ticket'); if (!await says(p, [[1, 'ticket', '']])) return false }
        await p.evaluate(() => localStorage.clear()); await p.reload(); await answer(p, 3, 'ticket', 'kept before'); await p.evaluate(() => { Storage.prototype.setItem = () => { throw new Error('full') } }); await answer(p, 1, 'ticket', 'a'); await answer(p, 2, 'not-needed')
        return await says(p, [[1, 'ticket', 'a'], [2, 'not-needed', ''], [3, 'ticket', 'kept before']]) && /does not keep the answers: copy them before you leave\.$/.test(await p.locator('.fb-sum').textContent()) } },
    { name: 'where the clipboard is refused, the JSON is shown and selected, and the page still says that nothing is filed', only: ['sample'], refuse: true,
      controls: { select: cut('const fallback = () => { details.open = true; out.focus(); out.select();', 'const fallback = () => {', J) },
      fn: async (p) => { await answer(p, 1, 'ticket'); await p.locator('.fb-copy').click()
        const ok = await p.waitForFunction(() => { const t = document.querySelector('.fb-json textarea'); return t.closest('details').open && document.activeElement === t && t.selectionEnd - t.selectionStart === t.value.length && t.value.length > 0 }, null, { timeout: 2000 }).then(() => true, () => false)
        return ok && /refused.*Nothing is filed yet\.$/.test(await status(p)) } },
    { name: 'each state reads without colour: every coloured state holds its word, visible, and the three answers can be reached and changed with the keyboard', widths: [390], schemes: ['dark'], only: [reported],
      controls: { word: cut('data-state="${kind}">${esc(word)}</span>', 'data-state="${kind}"></span>'), same: cut('name="d-${id}"', 'name="d-${id}-${value}"') },
      fn: async (p) => { const ok = await p.evaluate(() => { const els = [...document.querySelectorAll('#sd-last [data-state]')]; return els.length > 5 && els.every((e) => /\w/.test(e.textContent) && e.getBoundingClientRect().width > 0) })
        const c = await card(p, 1); await c.locator('input:checked').focus(); await p.keyboard.press('ArrowLeft'); if (!same(await shown(p, 1), ['not-needed', ''])) return false
        await p.keyboard.press('ArrowLeft'); if (!same(await shown(p, 1), ['ticket', ''])) return false; await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowRight'); const url = p.url(); await p.keyboard.press('Enter'); await p.waitForTimeout(50); if (p.url() !== url) return false // Enter must not send the form
        const note = c.locator('textarea'); await note.fill('end'); await note.evaluate((t) => t.setSelectionRange(0, 0)); await p.keyboard.type('ab '); if ((await note.inputValue()) !== 'ab end') return false; await note.fill(''); return ok && same(await shown(p, 1), ['', '']) } },
  ]

  const nameOf = (i) => (typeof i === 'string' ? i : 'made')
  for (const name of engines) {
    const browser = await pw[name].launch()
    const cases = fixtureOnly ? CHECKS.filter((c) => !c.only || c.only.includes('fixture')) : CHECKS
    for (const c of cases) for (const [run, edits] of [['module', null], ...Object.entries(c.controls || {})]) {
      const results = []
      for (const input of c.only || inputs) for (const width of c.widths || [1100]) for (const scheme of c.schemes || ['light']) {
        let built
        try { built = await build(edits, input) } catch (e) { results.push(`BUILD ${e.message.slice(0, 80)}`); continue }
        const ctx = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: scheme }), p = await ctx.newPage()
        const cx = { ctx, errors: [], requests: [], rebuild: async (d) => { built.rebuild(d); await p.reload() } }
        await ctx.addInitScript((refuse) => { window.__copied = []
          Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: (t) => (refuse ? Promise.reject(new Error('refused')) : (window.__copied.push(t), Promise.resolve())) } }) }, !!c.refuse)
        await ctx.route(/^https?:/, (r) => r.abort())
        p.on('pageerror', (e) => cx.errors.push(String(e)))
        p.on('console', (m) => { if (m.type() === 'error') cx.errors.push(m.text()) })
        p.on('request', (r) => { if (r.url().split('#')[0] !== built.url && !/^(data|about):/.test(r.url())) cx.requests.push(r.url()) })
        p.setDefaultTimeout(5000)
        let got = false, why = ''
        try { await p.goto(built.url); got = await Promise.race([c.fn(p, cx, input), new Promise((r) => setTimeout(() => r(false), 30000))]) } catch (e) { why = String(e.message).split('\n')[0].slice(0, 80) }
        if (cx.errors.length) { got = false; why = cx.errors[0].slice(0, 60) }
        await ctx.close()
        if (got !== true) { results.push(`${nameOf(input)} ${width}px ${scheme}${why ? ` (${why})` : ''}`); if (edits) break }
      }
      const held = results.length === 0, broke = results.some((r) => r.startsWith('BUILD')), want = run === 'module'
      say(held === want && !broke, `${name.padEnd(8)} ${want ? 'holds        ' : 'control fails'}  ${c.name}${want ? '' : ` (control: ${run})`}${(held === want && !broke) || (!want && held) ? '' : `: ${results.join('; ')}`}`)
    }
    await browser.close()
  }
}
rmSync(tmp, { recursive: true, force: true })
console.log(bad ? `${bad} unexpected` : 'ship-digest check passed')
process.exit(bad ? 1 : 0)
