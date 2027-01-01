#!/usr/bin/env node
import './node-version.mjs';
// Build one self-contained ship digest page from a digest JSON (the object `digest.py collect` prints).
//
//   node scripts/build.mjs <digest.json> <page.html>
//
// Checks the JSON against ../references/digest.schema.json and writes the page only when it validates; otherwise
// lists every problem and exits 1. The five sections and their charts are rendered here, as HTML and inline SVG, so
// the page needs no script to read; ../assets/feedback.js binds the answers and ../assets/page.js opens an address. The
// page is ../assets/template.html with ../assets/digest.css, ../assets/feedback.{css,js}, ../assets/page.js and the
// form's data inlined. Every link that leaves the page is a URL the JSON carries; none is built from parts.
import { readFileSync, realpathSync, statSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { validate } from './schema.mjs'

const here = path.dirname(fileURLToPath(import.meta.url))
const read = (...p) => readFileSync(path.join(here, '..', ...p), 'utf8')

export const assets = () => ({
  template: read('assets', 'template.html'), css: read('assets', 'digest.css'),
  fbcss: read('assets', 'feedback.css'), fbjs: read('assets', 'feedback.js'), pagejs: read('assets', 'page.js'),
})
export const SCHEMA = () => JSON.parse(read('references', 'digest.schema.json'))

// The sections, in order (docs/specs/ship-digest.md, Decisions).
export const SECTIONS = ['last', 'open', 'trend', 'recent', 'more']
// Where the collector looks for learnings, named on the collapsed line of a digest with none.
const LEARNING_SOURCES = 'verifier fails followed by a pass, report.py health signals (rework, retries, stall), issues naming a shipped ticket or release, release reports’ Still UNVERIFIED lines, failed, re-run or slow CI jobs, and dated docs/work/NOTES.md lines'
// How many are in view before the rest opens on a click: releases with a row, open learnings, changes of a release.
export const RECENT = 10, OPEN_SHOWN = 10, CHANGES_SHOWN = 8
// The words of the page (SKILL.md, The words). The JSON keeps its own values.
export const MARKS = { checked: 'confirmed', unverified: 'not confirmed' }
export const STATUSES = { open: 'open', mitigated: 'partly fixed', fixed: 'fixed', accepted: 'no action needed' }
const NO_COST = 'cost not recorded', NO_CHECK = 'no independent check'

// Every problem with the digest, as readable lines; [] when it can be built.
export function problems(d) {
  const out = validate(SCHEMA(), d)
  if (out.length) return out
  const ns = d.learnings.map((l) => l.n)
  for (const n of ns.filter((x, i) => ns.indexOf(x) !== i)) out.push(`learnings: the number ${n} repeats`)
  const ids = d.tickets.map((t) => t.id)
  for (const id of ids.filter((x, i) => ids.indexOf(x) !== i)) out.push(`tickets: the id ${id} repeats`)
  for (const r of d.releases) for (const id of new Set(r.tickets.filter((x, i) => r.tickets.indexOf(x) !== i))) out.push(`releases[${r.tag}].tickets: the id ${id} repeats`)
  return out
}

// What the collector could not read of the tickets and their issues, from unknown[]. An empty list there means
// "not read", not "none", so every count or claim made from these lists asks here first.
export function coverage(d) {
  const unread = new Set(d.unknown), ids = new Set(d.tickets.map((t) => t.id))
  const contents = (r) => unread.has(`releases[${r.tag}].tickets`)
  const issues = (id) => unread.has(`tickets[${id}].issues`) || !ids.has(id)
  return { contents, issues, releases: d.releases.filter(contents) }
}
// A ticket count as words. `partial` says some Contents table behind it was not read.
const ticketCount = (n, partial) => (!partial ? plural(n, 'ticket') : n ? `${plural(n, 'known ticket')} (partial)` : 'tickets unknown')

const esc = (t) => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
const isUrl = (s) => /^https?:\/\/\S+$/.test(s)
const a = (url, text) => `<a href="${esc(url)}">${esc(text)}</a>`
const plural = (n, one, many = one + 's') => `${n} ${n === 1 ? one : many}`
const issueLabel = (url) => { const m = /\/(?:issues|pull)\/(\d+)\/?$/.exec(url); return m ? `#${m[1]}` : 'issue' }
// The Markdown a report line holds: code, bold and links. A link that is no URL (a path beside the report) stays text.
const code = (t) => t.split(/(`[^`]+`)/).map((p, i) => (i % 2 ? `<code>${esc(p.slice(1, -1))}</code>` : esc(p.replace(/\*\*([^*]+)\*\*/g, '$1')))).join('')
const LINK = /\[([^\]]+)\]\(([^()\s]+)\)/
const md = (t) => String(t).split(/(\[[^\]]+\]\([^()\s]+\))/).map((p, i) => { if (!(i % 2)) return code(p)
  const [, text, url] = LINK.exec(p); return isUrl(url) ? `<a href="${esc(url)}">${code(text)}</a>` : code(text) }).join('')

// ---- Results. kind is passed, bad, mixed, waiting or other; only passed counts as passed, only bad reaches the headline.
const CI = { success: ['passed', 'passed'], failure: ['bad', 'failed'], timed_out: ['bad', 'timed out'], startup_failure: ['bad', 'failed to start'], cancelled: ['bad', 'cancelled'],
  action_required: ['waiting', 'waiting for approval'] }
// A run's or a job's conclusion. The collector writes null while a run is going; a word not listed is shown as it is.
const ciResult = (c) => { const [kind, word] = c === null ? ['waiting', 'still running'] : CI[c.toLowerCase()] || ['other', c || 'unknown']; return { kind, word } }
// A check's result as a report writes it, which is prose: "27 checks, 0 failed", "PASS", "red twice, then passed alone".
// A result that says both is mixed, and one that says neither is shown as reported: neither is counted as passed.
export function outcome(text) {
  // A code span may be the entire verdict. Ignore inline examples in prose as before.
  const verdict = /^`+([^`]+)`+$/.exec(String(text).trim())
  const t = verdict ? verdict[1] : String(text).replace(/`[^`]*`/g, ' ').replace(/\]\([^)]*\)/g, ' ')
  if (/^\W*(?:pending|running|in progress|waiting|not finished)\b/i.test(t)) return { kind: 'waiting', word: 'not finished' }
  if (/^\W*(?:not (?:yet )?(?:run|tested|checked|verified)|unverified|skipped)\b/i.test(t)) return { kind: 'other', word: 'not run' }
  const FAIL = '(?:fail(?:s|ed|ing|ures?)?|errors?|red|broken|crash(?:ed)?|timed out|cancelled)'
  const clean = t.replace(new RegExp(`\\b(?:0|no|none|zero|without|never|nothing)\\s+(?:\\w+\\s+)?${FAIL}\\b|\\b${FAIL}\\s*[:=]\\s*0\\b`, 'gi'), ' ok ')
  const not = /\b(?:not|never|did ?n[o’']t)\s+(?:ok|pass(?:ed)?|green|succeed(?:ed)?|success(?:ful)?|verified)\b/i
  const bad = new RegExp(`\\b${FAIL}\\b|\\bexit(?:ed)? (?:code )?[1-9]|[✗❌]`, 'i').test(clean) || not.test(clean)
  const good = /\b(?:pass(?:e[sd])?|ok|success(?:ful)?|green|verified)\b|[✓✅]/i.test(clean.replace(new RegExp(not, 'gi'), ' '))
  const short = [...clean.matchAll(/\b(\d+)\s*(?:of|\/)\s*(\d+)\b/g)].some((m) => Number(m[1]) < Number(m[2]))
  // a failure that a later run settled, or one seen on purpose to prove a check, is not this release's failure
  const settled = /\bbefore and (?:0|zero) after\b|\bthen (?:pass|ok|green)|\bpass(?:ed)? (?:on|after)\b/i.test(clean), proof = /\b(?:observed|reverted|controls?)\b/i.test(clean)
  if (bad && !settled && (new RegExp(`^\\W*${FAIL}\\b`, 'i').test(clean) || (!good && !proof))) return { kind: 'bad', word: 'failed' }
  if (bad || (good && short)) return { kind: 'mixed', word: 'mixed result' }
  return good ? { kind: 'passed', word: 'passed' } : { kind: 'other', word: 'as reported' }
}
// The report's own row about the release CI: the same run the digest reads from GitHub.
const RELEASE_CI = /^\W*release ci\b/i
// Who checked a change: the verifier cell of its Contents row, null when the row has none.
const UNREAD = 'this row of the report has too few or too many cells'
function independent(check) {
  if (check === UNREAD) return { unread: true, word: 'Contents row not readable' }
  if (check === null) return { word: 'independent check not recorded' }
  if (/^\W*(?:(?:none|no (?:independent )?(?:check|verifier|review)|n\/a|not checked)\b.*)?$/is.test(check)) return { word: NO_CHECK }
  const { kind, word } = outcome(check), bad = kind === 'bad'
  return { bad, word: bad || kind === 'passed' ? `independent check ${word}` : `check, as reported: ${check}` }
}

// ---- Names that stay the same when the period, the numbers or a file's lines change.
const fnv = (parts, h = 0x811c9dc5) => { for (const ch of parts.join('\u0000')) { h ^= ch.codePointAt(0); h = Math.imul(h, 0x01000193) >>> 0 } return h.toString(36) }
// Where a learning's evidence is, without the line: a file grows above it. For two kinds the collector points at the first
// hit in its period, so the place moves with the first day: a line that later release reports repeat, and the job that
// takes over half of its runs. The first is named by its text alone, the second by its job.
const source = (l) => /^CI job (.+) took over half the run in /.exec(l.observation)?.[1] ?? l.evidence.replace(/:\d+(?:-\d+)?$/, '').replace(/[^/]*-release-[\d-]+\.md$/, 'release')
// What names it beside its source. A URL names one run or issue, and the counts the collector writes about it grow with
// the period ("in 3 of 4 runs", "(follows v1.0.62)"), so they are left out; many learnings share one file, so there the text counts whole.
const stem = (l) => (isUrl(l.evidence) ? l.observation.replace(/\([^()]*\)/g, ' ').replace(/\d+/g, '#').replace(/\s+/g, ' ').trim() : l.observation)
const slugOf = (t) => t.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') || 'x'
const oldest = (ls) => [...ls].sort((x, y) => ms(x.at) - ms(y.at) || x.n - y.n)
const unique = (list, name) => { const seen = new Set(); return new Map(list.map((x) => { const base = name(x); let id = base
  for (let i = 2; seen.has(id); i++) id = `${base}-${i}`
  seen.add(id); return [x, id] })) }
// Learning -> its id; its address is `learning-<id>`. Two with one name: the older keeps it, the next gets -2.
export const learningIds = (d) => unique(oldest(d.learnings), (l) => { const parts = [source(l), stem(l)]; return fnv(parts) + fnv(parts, 0x1234567) })
// Release -> its address.
export const releaseIds = (d) => unique(byTag(d), (r) => `release-${slugOf(r.version)}`)
const byTag = (d) => [...d.releases].sort((x, y) => ms(x.tagged_at) - ms(y.tagged_at)) // oldest first
// What an answer is saved for: another wording, kind or status asks for it again; a count that grew does not.
export const revision = (l) => fnv([stem(l), l.kind, l.status])
// The revision pages before T-1399 saved, for each status the learning may have had then.
export const oldRevisions = (l) => Object.keys(STATUSES).map((status) => fnv([l.observation, l.evidence, l.at, l.kind, status]))

// Time: every instant is placed and printed in the period's zone.
const ms = (iso) => Date.parse(iso) // NaN for null
function clockOf(d) {
  const off = Date.parse('2000-01-01T00:00:00Z') - Date.parse(`2000-01-01T00:00:00${d.period.tz}`)
  const local = (t) => new Date(t + off).toISOString()
  return {
    hm: (t) => local(t).slice(11, 16),
    day: (t) => local(t).slice(0, 10),
    dayStart: (date) => Date.parse(`${date}T00:00:00${d.period.tz}`),
  }
}
const dur = (s) => { if (s < 60) return `${Math.round(s)} s`; const m = Math.round(s / 60); return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min` }
const money = (x) => (x > 0 && x < 0.005 ? 'under $0.01' : `$${x.toFixed(2)}`)
const list = (xs, n = 3) => xs.slice(0, n).join(', ') + (xs.length > n ? ` and ${xs.length - n} more` : '')

const section = (key, title, body) => `<section class="sd-section" id="sd-${key}" data-section="${key}"><h2>${title}</h2>${body}</section>`
const none = (text) => `<p class="sd-none">${text}</p>`
const state = ({ kind, word }) => `<span class="sd-state" data-state="${kind}">${esc(word)}</span>`
const more = (summary, body, cls = '') => `<details class="sd-more${cls}"><summary>${summary}</summary>${body}</details>`

export function render(d) {
  const C = clockOf(d)
  // Times over more than one day carry their date; a day's stay bare.
  const weekly = d.period.kind === 'week' || d.period.start !== d.period.end
  const when = (t) => (weekly ? `${C.day(t)} ${C.hm(t)}` : C.hm(t))
  const tk = new Map(d.tickets.map((t) => [t.id, t]))
  const rels = byTag(d), newest = rels.at(-1)
  const relId = releaseIds(d), learnId = learningIds(d)
  const pluginOf = (id) => tk.get(id)?.plugin || 'unknown'
  const ticketIds = [...new Set(rels.flatMap((r) => r.tickets))]
  const plugins = [...new Set(ticketIds.map(pluginOf))].map((p) => [p, ticketIds.filter((id) => pluginOf(id) === p).length])
    .sort((x, y) => y[1] - x[1] || (x[0] < y[0] ? -1 : 1)).map((x) => x[0])
  const colour = new Map(plugins.map((p, i) => [p, `c${Math.min(i, 7)}`]))
  const cover = coverage(d), partial = cover.releases.length > 0
  const where = `tags vX.Y.Z tagged ${d.period.start === d.period.end ? `on ${d.period.start}` : `from ${d.period.start} to ${d.period.end}`}`

  // ---- What one release says about itself.
  // Known issues as links, then what is missing.
  const issueLinks = (us, unread) => us.map((u) => (isUrl(u) ? a(u, issueLabel(u)) : esc(u))).concat(unread ? [`<span class="sd-q">${us.length ? 'other ' : ''}issues unknown</span>`] : []).join(' ')
  // A release's checks: its CI run and the jobs in it, then the local checks. The report's own row about the release CI
  // repeats the run, and still says PENDING where the report was not touched again, so it counts only when it says more.
  const checksOf = (r) => {
    const jobs = r.ci ? r.ci.jobs.map((j) => ({ name: j.name, seconds: j.seconds, ...ciResult(r.ci.conclusion === null || j.conclusion !== null ? j.conclusion : '') })) : []
    const local = r.local_checks.map((c) => ({ name: c.name, text: c.result, ...outcome(c.result) }))
      .filter((c) => !(r.ci && RELEASE_CI.test(c.name) && (c.kind === 'passed' || c.kind === 'waiting')))
    return { ci: r.ci && ciResult(r.ci.conclusion), jobs, local }
  }
  const changesOf = (r) => {
    const rows = (r.changes || []).map((c) => ({ text: c.text, ids: c.tickets, who: independent(c.check) })), told = new Set(rows.flatMap((c) => c.ids))
    return rows.concat(r.tickets.filter((id) => !told.has(id)).map((id) => ({ text: tk.get(id)?.title || 'title unknown', ids: [id] })))
  }
  const ciSpan = (r) => { const s = r.ci && r.ci.conclusion !== null ? (ms(r.ci.finished_at) - ms(r.ci.started_at)) / 1000 : NaN; return s >= 0 ? s : NaN }
  const plain = (t) => t.replace(/`/g, '')
  // One line per release: every failed check by name, or what passed. A passed CI is never called more than that.
  const headline = (r) => {
    const { ci, jobs, local } = checksOf(r), badJobs = jobs.filter((j) => j.kind === 'bad').map((j) => j.name)
    const failed = [...(ci?.kind === 'bad' ? [`release CI ${ci.word}${badJobs.length ? ` in ${list(badJobs)}` : ''}`] : badJobs.length ? [`CI job ${list(badJobs)} failed`] : []),
      ...local.filter((c) => c.kind === 'bad' && !((ci?.kind === 'bad' || badJobs.length) && RELEASE_CI.test(c.name))).map((c) => `${plain(c.name)} failed`),
      ...changesOf(r).filter((c) => c.who?.bad).map((c) => `independent check of ${c.ids.join(', ') || plain(c.text)} failed`)]
    const unread = [
      ...changesOf(r).filter((c) => c.who?.unread).map((c) => `Contents row for ${c.ids.join(', ') || plain(c.text)} not readable`),
      ...local.filter((c) => c.text === UNREAD).map((c) => `Verification row for ${plain(c.name)} not readable`),
    ]
    if (unread.length) return [...failed, ...unread].join('; ')
    if (failed.length) return failed.slice(0, 3).join('; ') + (failed.length > 3 ? ` and ${failed.length - 3} more failed` : '')
    // Each result by its own word, the passed ones first: "5 of 6 passed" would read as if the sixth had failed.
    const words = local.map((c) => c.word).sort((x, y) => (y === 'passed') - (x === 'passed')), told = [...new Set(words)].map((w, i) => { const n = words.filter((x) => x === w).length
      return `${i ? `${n} more` : plural(n, 'local check')} ${w === 'mixed result' ? 'with a mixed result' : w}` })
    return `release CI ${ci ? ci.word : 'unknown'}, ${told.join(', ') || 'no local check recorded'}`
  }
  const lines = (xs, tag, empty = 'None listed in the release report.') => (xs == null ? none('Not recorded for this release.') : xs.length ? `<${tag}>${xs.map((x) => `<li>${md(x)}</li>`).join('')}</${tag}>` : none(empty))
  const costText = (t) => (t.cost.usd == null ? NO_COST : `${money(t.cost.usd)}${t.cost.estimated ? ' estimated' : ''}`)
  const changeLine = (c) => `<li class="sd-change"><span>${md(c.text)}</span><span class="sd-meta">${[...c.ids.map((id) => { const t = tk.get(id)
    return `<span>${esc(id)}</span>${t ? `<span>${esc(pluginOf(id))}</span>` : ''}${issueLinks(t?.issues || [], cover.issues(id))}<span>${t ? costText(t) : NO_COST}</span>` }), c.who ? `<span>${md(c.who.word)}</span>` : ''].join('')}</span></li>`
  const releaseBody = (r, H) => {
    const { ci, jobs, local } = checksOf(r), rows = changesOf(r), h = (t) => `<${H} class="sd-part">${t}</${H}>`, span = ciSpan(r)
    const changed = r.plugins.filter((p) => p.changed !== false), same = r.plugins.filter((p) => p.changed === false)
    const seconds = (s) => (s == null ? '' : `, ${dur(s)}`)
    return `<div class="sd-body">${h('Checks')}<ul class="sd-checks"><li>${ci ? `${state(ci)} <span>${a(r.ci.url, 'Release CI')}${Number.isFinite(span) ? `, ${dur(span)} from start to end` : ''}</span>` : '<span>Release CI unknown.</span>'}</li>` +
      jobs.map((j) => `<li>${state(j)} <span>CI job ${esc(j.name)}${seconds(j.seconds)}</span></li>`).join('') +
      local.map((c) => `<li>${state(c)} <span>${md(c.name)}: ${md(c.text)}</span></li>`).join('') + `</ul>${local.length ? '' : none('No local check recorded.')}` +
      h('What to do') + lines(r.upgrade_notes, 'ol', 'Nothing to do, says the release report.') + h('Not tested yet') + lines(r.not_tested, 'ul') + h('Known limits') + lines(r.known_limits, 'ul') +
      h('What changed') + (r.plugins.length ? `<ul class="sd-chips">${changed.map((p) => `<li class="sd-chip">${esc(p.name)} ${esc(p.version)}</li>`).join('')}${same.length ? `<li class="sd-chip">unchanged: ${same.map((p) => esc(p.name)).join(', ')}</li>` : ''}</ul>` : '') +
      (rows.length ? `<ul class="sd-changes">${rows.slice(0, CHANGES_SHOWN).map(changeLine).join('')}</ul>` : none(cover.contents(r) ? 'Tickets unknown: the Contents table of this release was not read.' : 'No ticket in this release.')) +
      (rows.length > CHANGES_SHOWN ? more(plural(rows.length - CHANGES_SHOWN, 'more change'), `<ul class="sd-changes">${rows.slice(CHANGES_SHOWN).map(changeLine).join('')}</ul>`) : '') +
      (rows.length && !r.changes?.length ? none('Who checked these changes is not recorded in this digest.') : '') +
      `<p class="sd-sub">${r.report_url ? a(r.report_url, 'Release report') : 'Release report unknown.'}</p></div>`
  }
  const facts = (r) => `tagged ${when(ms(r.tagged_at))}, ${ticketCount(r.tickets.length, cover.contents(r))}`

  // 1. The newest release.
  const before = rels.slice(-3, -1).reverse()
  const last = !newest ? `<section class="sd-section" id="sd-last" data-section="last"><h2>No release in this period</h2>${none(`The collector looked at ${esc(where)}.`)}</section>`
    : `<section class="sd-section" id="sd-last" data-section="last"><article class="sd-entry" id="${relId.get(newest)}" tabindex="-1"><h2>${esc(newest.version)}: ${esc(headline(newest))}</h2>` +
      `<p class="sd-sub">The newest release, ${facts(newest)}. A passed check says that its tests passed. It does not say that the release was tried in use.</p>${releaseBody(newest, 'h3')}</article>` +
      `<h3 class="sd-part">The two releases before</h3>${before.length ? `<ul class="sd-before">${before.map((r) => `<li><a href="#${relId.get(r)}">${esc(r.version)}</a>: ${esc(headline(r))}, ${facts(r)}</li>`).join('')}</ul>` : ''}${before.length < 2 ? none(before.length ? 'No other release before it on this page.' : 'No release before it on this page.') : ''}</section>`

  // 2. The open learnings, newest first, whatever their date; then the block that copies the answers.
  const evidence = (l) => `${isUrl(l.evidence) ? a(l.evidence, l.evidence) : `<code>${esc(l.evidence)}</code>`} (${MARKS[l.mark]})` +
    (l.public === false ? ' <span class="sd-private" title="a path git ignores: a reader of the repository cannot open it">not public</span>' : '')
  const newestFirst = oldest(d.learnings).reverse()
  const open = newestFirst.filter((l) => l.status === 'open'), others = newestFirst.filter((l) => l.status !== 'open')
  const ageOf = (l) => { const day = C.day(ms(l.at)), n = Math.round((Date.parse(d.period.end) - Date.parse(day)) / 864e5); return n > 0 ? `${plural(n, 'day')}, since ${day}` : `new, since ${day}` }
  const change = (l) => (isUrl(l.change) ? a(l.change, l.change) : esc(l.change))
  const nextOf = (l) => (l.next ? md(l.next) : l.change !== 'none' ? `${change(l)} is named for it.` : 'Not recorded.')
  const cause = (l) => (l.mechanism === 'not diagnosed' ? 'Not diagnosed.' : md(l.mechanism))
  const card = (l) => { const id = learnId.get(l), at = `learning-${id}`
    const pill = (value, text) => `<label class="fb-pill"><input type="radio" name="d-${id}" value="${value}"${value ? '' : ' checked'}><span>${text}</span></label>`
    return `<li class="sd-entry sd-learning" id="${at}" tabindex="-1" data-id="${id}"><h3 id="h-${id}">${md(l.observation)}</h3>` +
      `<dl class="sd-facts"><dt>Cause</dt><dd>${cause(l)}</dd><dt>Next step</dt><dd>${nextOf(l)}</dd><dt>Age</dt><dd>${ageOf(l)}</dd><dt>Evidence</dt><dd>${evidence(l)} <a class="sd-at" href="#${at}">Address</a></dd></dl>` +
      `<form class="fb" aria-labelledby="h-${id}"><div class="fb-row"><span class="fb-l">Answer</span><div class="fb-set" role="radiogroup" aria-labelledby="h-${id}">${pill('ticket', 'Ask for a ticket')}${pill('not-needed', 'No action needed')}${pill('', 'No answer yet')}</div></div>` +
      `<div class="fb-row"><label class="fb-l" for="note-${id}">Note</label><textarea id="note-${id}" rows="1" placeholder="Why, or what the ticket should say"></textarea></div>` +
      `<div class="sd-held" hidden><div class="sd-held-row"><span></span><div><button type="button" class="sd-recover">Recover it</button><button type="button" class="sd-discard">Discard it</button></div></div></div></form></li>` }
  const cards = (ls) => `<ol class="sd-learnings">${ls.map(card).join('')}</ol>`
  const learned = section('open', `Open learnings: ${open.length}`,
    (open.length ? `<p class="sd-sub">Newest first. Ages count to ${d.period.end}, the last day of this page. Answer in place; your answers stay in this browser.</p>${cards(open.slice(0, OPEN_SHOWN))}` +
      (open.length > OPEN_SHOWN ? more(plural(open.length - OPEN_SHOWN, 'older open learning'), cards(open.slice(OPEN_SHOWN))) : '')
      : none(d.learnings.length ? 'Every learning in this digest is settled.' : `No learning in this digest. The collector looked at ${LEARNING_SOURCES}.`)) +
    // answers saved for a learning that is not open here; feedback.js fills it and shows it only when there is one
    `<details class="sd-more sd-aside" hidden><summary></summary><ul><li class="sd-held-row"><span></span><div><button type="button" class="sd-discard">Discard it</button></div></li></ul></details>` +
    (open.length ? `<section class="fb-overall" aria-labelledby="sd-fb-h"><h3 id="sd-fb-h">Send the answers</h3><p class="fb-sum" aria-live="polite"></p>` +
      `<div class="fb-actions"><button type="button" class="fb-copy">Copy the answers</button><button type="button" class="fb-clear">Clear</button><span class="fb-status" role="status"></span></div>` +
      `<details class="fb-json"><summary>Preview the JSON</summary><textarea readonly rows="10" aria-label="Answers JSON"></textarea></details></section>` : ''))

  // 3. The trend: every release a column, oldest left, each measure on one scale from 0. No bar is cut.
  const costOf = (r) => {
    const known = r.tickets.map((id) => tk.get(id)).filter((t) => t && t.cost.usd != null)
    if (!known.length) return { gap: r.tickets.length ? NO_COST : cover.contents(r) ? 'tickets unknown' : 'no ticket' }
    const value = known.reduce((s, t) => s + t.cost.usd, 0) / known.length
    return { value, text: `${money(value)} per ticket${known.some((t) => t.cost.estimated) ? ', estimated' : ''}${known.length < r.tickets.length ? `, recorded for ${known.length} of ${r.tickets.length}` : ''}` }
  }
  const ciOf = (r) => { const value = ciSpan(r); return Number.isFinite(value) ? { value, text: dur(value) } : { gap: !r.ci ? 'CI unknown' : r.ci.conclusion === null ? 'still running' : 'start or end not recorded' } }
  const split = (r) => plugins.map((p) => [p, r.tickets.filter((id) => pluginOf(id) === p).length]).filter((x) => x[1])
  const shipped = (r) => (cover.contents(r) && !r.tickets.length ? { gap: 'tickets unknown' } : { value: r.tickets.length, text: ticketCount(r.tickets.length, cover.contents(r)) + (r.tickets.length ? ` (${split(r).map(([p, c]) => `${p} ${c}`).join(', ')})` : ''), parts: split(r) })
  const gapsOf = (cols) => [...new Set(cols.filter((c) => c.gap).map((c) => c.gap))].map((g) => `${g[0].toUpperCase()}${g.slice(1)}: ${cols.filter((c) => c.gap === g).map((c) => esc(c.r.version)).join(', ')}.`).join(' ')
  const chart = (key, title, fn, top, lead) => {
    const cols = rels.map((r) => ({ r, ...fn(r) })), max = Math.max(0, ...cols.map((c) => c.value || 0)), gaps = gapsOf(cols)
    const pct = (v) => (max ? Math.round((v / max) * 1e4) / 100 : 0)
    return `<div class="sd-chart" data-chart="${key}"><h3 class="sd-part">${title}</h3><p class="sd-sub">${lead(cols.filter((c) => !c.gap))}${gaps ? ` Gaps, not counted as zero: ${gaps}` : ''}</p>` +
      (cols.some((c) => !c.gap) ? `<div class="sd-plot" style="max-width:${rels.length * 64}px"><span class="sd-max">${top(max)}</span><div class="sd-cols" role="img" aria-label="${title} per release, oldest first; the numbers are in the list below">` +
        cols.map((c) => `<span class="sd-col${c.gap ? ' sd-gap' : ''}" title="${esc(`${c.r.version}: ${c.gap || c.text}`)}">${c.gap ? '' : (c.parts || [[null, c.value]]).map(([p, v]) => `<i${p === null ? '' : ` class="${colour.get(p)}"`} style="height:${pct(v)}%"></i>`).join('')}</span>`).join('') +
        `</div><span class="sd-ends"><span>${esc(rels[0].version)}</span>${rels.length > 1 ? `<span>${esc(newest.version)}</span>` : ''}</span></div>` : '') + '</div>'
  }
  const priced = ticketIds.map((id) => tk.get(id)).filter((t) => t && t.cost.usd != null)
  const mean = (xs) => xs.reduce((s, x) => s + x, 0) / xs.length
  const trend = section('trend', 'The trend', !rels.length ? none('No release to draw.')
    : `<p class="sd-sub">${rels.length === 1 ? 'One release, so there is nothing to compare yet.' : `All ${rels.length} releases, oldest on the left, each chart on one scale from 0.`}</p>` +
      chart('cost', 'Cost per ticket', costOf, money, (cs) => (cs.length ? `On average ${money(mean(priced.map((t) => t.cost.usd)))} over ${plural(priced.length, 'ticket')} with a recorded cost${priced.some((t) => t.cost.estimated) ? ', partly estimated' : ''}.` : '')) +
      chart('ci', 'Release CI from start to end', ciOf, dur, (cs) => (cs.length ? `On average ${dur(mean(cs.map((c) => c.value)))} over ${plural(cs.length, 'finished run')}.` : '')) +
      chart('tickets', 'Tickets by plugin', shipped, (m) => plural(m, 'ticket'), () => (partial && !ticketIds.length ? '' : `${ticketCount(ticketIds.length, partial)} in all.`)) +
      (plugins.length ? `<ul class="sd-legend">${plugins.map((p) => `<li><i class="${colour.get(p)}"></i>${esc(p)}</li>`).join('')}</ul>` : '') +
      more('The numbers of every release', `<ul class="sd-numbers">${[...rels].reverse().map((r) => { const [c, i, t] = [costOf(r), ciOf(r), shipped(r)]
        return `<li><a href="#${relId.get(r)}">${esc(r.version)}</a>: ${esc(c.gap || c.text)}; release CI ${esc(i.gap || i.text)}; ${esc(t.gap || t.text)}</li>` }).join('')}</ul>`))

  // 4. The last releases on one time axis, a row each; a row opens its release.
  let recent = none('No release to list.')
  if (rels.length) {
    const ten = rels.slice(-RECENT)
    const rows = ten.map((r) => { const opened = r.tickets.map((id) => ms(tk.get(id)?.lane.opened_at)).filter(Number.isFinite), tag = ms(r.tagged_at)
      return { r, tag, b0: opened.length ? Math.min(tag, ...opened) : NaN, c0: r.ci ? ms(r.ci.started_at) : NaN, c1: r.ci && r.ci.conclusion !== null ? ms(r.ci.finished_at) : NaN } })
    const H = 3600e3, floor = Math.min(C.dayStart(d.period.start), ...rows.map((x) => x.tag)), midnight = C.dayStart(d.period.start)
    const pts = rows.flatMap((x) => [x.b0, x.tag, x.c0, x.c1]).filter(Number.isFinite)
    const t0 = Math.max(floor, Math.min(...pts)), t1 = Math.max(t0 + H, ...pts)
    const x = (t) => Math.round(((Math.min(Math.max(t, t0), t1) - t0) / (t1 - t0)) * 1e4) / 100
    // at most three steps, so four labels fit 390 px; from a day on they fall on midnights
    const step = [1, 2, 3, 6, 12].map((h) => h * H).find((s) => (t1 - t0) / s <= 3) || Math.ceil((t1 - t0) / (72 * H)) * 24 * H
    const ticks = []
    for (let t = Math.ceil((t0 - midnight) / step) * step + midnight; t <= t1; t += step) ticks.push(t)
    const tick = (t) => { const p = x(t); return `<span class="sd-tick" style="left:${p}%"><span style="transform:translateX(${p < 14 ? 0 : p > 86 ? -100 : -50}%)">${step >= 24 * H ? C.day(t).slice(5) : weekly ? `${C.day(t).slice(5)} ${C.hm(t)}` : C.hm(t)}</span></span>` }
    const bar = (cls, from, to) => `<i class="${cls}" style="left:${x(from)}%;width:${Math.round((x(to) - x(from)) * 100) / 100}%"></i>`
    const row = (o, i) => { const { ci } = checksOf(o.r), early = o.b0 < t0, span = ciSpan(o.r), id = relId.get(o.r), isNewest = o.r === newest
      const said = `${facts(o.r)}, release CI ${ci ? ci.word : 'unknown'}${Number.isFinite(span) ? ` after ${dur(span)}` : ''}${Number.isFinite(o.b0) ? `, first ticket opened ${early ? `${C.day(o.b0)} ${C.hm(o.b0)}, before this axis` : when(o.b0)}` : ''}`
      const inner = `<span class="sd-said">${isNewest ? `<a href="#${id}">${esc(o.r.version)}</a>` : `<b>${esc(o.r.version)}</b>`} ${esc(said)}</span>` +
        `<span class="sd-time" aria-hidden="true">${Number.isFinite(o.b0) ? bar('sd-build', o.b0, o.tag) : ''}${Number.isFinite(o.c0) ? bar(`sd-ci sd-${ci.kind}`, o.c0, Number.isFinite(o.c1) ? o.c1 : o.c0) : ''}<i class="sd-tag" style="left:${x(o.tag)}%"></i></span>`
      return `<li class="sd-rec">${isNewest ? `<div class="sd-rec-row">${inner}</div>` : `<details class="sd-entry" id="${id}" tabindex="-1"><summary class="sd-rec-row">${inner}</summary>${releaseBody(o.r, 'h3')}</details>`}</li>` }
    recent = `<p class="sd-sub">Times in ${esc(d.period.tz)}. Grey: from the first ticket to the tag. The upright line: the tag. Then the release CI. A row opens its release.</p>` +
      `<ol class="sd-recs">${[...rows].reverse().map(row).join('')}</ol><div class="sd-axis" aria-hidden="true">${ticks.map(tick).join('')}</div>`
  }

  // 5. Everything else, closed: older releases, the settled learnings, the flow from plugins to releases, the links.
  const older = rels.slice(0, -RECENT).reverse()
  let flow = ''
  if (ticketIds.length) {
    const W = 960, nodeW = 12, gap = 10, total = ticketIds.length
    const k = Math.max(3, Math.min(8, 360 / total))
    const lefts = plugins.map((p) => [p, ticketIds.filter((id) => pluginOf(id) === p).length])
    const H = Math.max(lefts.length, rels.length) * gap + total * k + 20
    let ly = 10; const lpos = new Map(lefts.map(([p, c]) => { const o = [p, { y: ly }]; ly += c * k + gap; return o }))
    let ry = 10; const rpos = new Map(rels.map((r) => { const c = r.tickets.length; const o = [r.tag, { y: ry, c }]; ry += c * k + gap; return o }))
    const lx = 150, rx = W - 150
    const lcur = new Map([...lpos].map(([p, o]) => [p, o.y])), rcur = new Map([...rpos].map(([t, o]) => [t, o.y]))
    let bands = ''
    for (const [p] of lefts) for (const r of rels) {
      const c = r.tickets.filter((id) => pluginOf(id) === p).length
      if (!c) continue
      const y0 = lcur.get(p), y1 = rcur.get(r.tag), h = c * k, mx = (lx + rx) / 2
      bands += `<path class="sd-band ${colour.get(p)}" d="M${lx + nodeW},${y0} C${mx},${y0} ${mx},${y1} ${rx},${y1} L${rx},${y1 + h} C${mx},${y1 + h} ${mx},${y0 + h} ${lx + nodeW},${y0 + h} Z"><title>${esc(p)} to ${esc(r.version)}: ${c}</title></path>`
      lcur.set(p, y0 + h); rcur.set(r.tag, y1 + h)
    }
    const lnodes = lefts.map(([p, c]) => { const o = lpos.get(p); return `<rect class="${colour.get(p)}" x="${lx}" y="${o.y}" width="${nodeW}" height="${c * k}"/><text x="${lx - 8}" y="${o.y + (c * k) / 2 + 4}" text-anchor="end">${esc(p)} ${c}</text>` })
    const rnodes = rels.map((r) => { const o = rpos.get(r.tag); return `<rect class="sd-build" x="${rx}" y="${o.y}" width="${nodeW}" height="${Math.max(1, o.c * k)}"/><text x="${rx + nodeW + 8}" y="${o.y + (o.c * k) / 2 + 4}">${esc(r.version)} ${cover.contents(r) ? (o.c ? `${o.c} (partial)` : 'unknown') : o.c}</text>` })
    flow = `<p class="sd-sub">Band width is tickets: each plugin's tickets on the left, the release that shipped them on the right.${partial ? ` Partial: Contents unread for ${cover.releases.map((r) => esc(r.version)).join(', ')}.` : ''}</p><div class="sd-scroll"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Tickets from plugins to releases">${bands}${lnodes.join('')}${rnodes.join('')}</svg></div>`
  }

  const settled = Object.keys(STATUSES).map((s) => [s, others.filter((l) => l.status === s)]).filter((x) => x[1].length)
  const reportUrls = new Set(rels.map((r) => r.report_url)), links = d.links.filter((l) => !reportUrls.has(l.url))
  const rest = [
    older.length ? more(plural(older.length, 'older release'), `<ul class="sd-older">${older.map((r) => `<li><details class="sd-entry" id="${relId.get(r)}" tabindex="-1"><summary><b>${esc(r.version)}</b> ${esc(headline(r))}, ${facts(r)}</summary>${releaseBody(r, 'h3')}</details></li>`).join('')}</ul>`) : '',
    settled.length ? more(plural(others.length, 'other learning'), settled.map(([s, ls]) => `<h3 class="sd-part">${STATUSES[s][0].toUpperCase()}${STATUSES[s].slice(1)}: ${ls.length}</h3><ul class="sd-settled">${ls.map((l) => { const at = `learning-${learnId.get(l)}`
      return `<li class="sd-entry" id="${at}" tabindex="-1">${md(l.observation)} <small>${C.day(ms(l.at))}, ${STATUSES[l.status]}${l.change === 'none' ? '' : ` by ${change(l)}`}. Cause: ${cause(l)} Evidence: ${evidence(l)} <a class="sd-at" href="#${at}">Address</a></small></li>` }).join('')}</ul>`).join('')) : '',
    flow && more('The flow from plugins to releases', flow, ' sd-flow'),
    links.length ? more(plural(links.length, 'other link'), `<ul class="sd-links">${links.map((l) => `<li>${isUrl(l.url) ? a(l.url, l.label) : esc(l.label)}</li>`).join('')}</ul>`) : '',
    d.unknown.length ? more(`${plural(d.unknown.length, 'field')} the collector could not read`, `<ul class="sd-unknown">${d.unknown.map((u) => `<li>${esc(u)}</li>`).join('')}</ul>`) : '',
  ].join('')

  const title = `What shipped: ${d.repo.name}, ${d.period.start === d.period.end ? d.period.start : `${d.period.start} to ${d.period.end}`}`
  const head = `<header class="sd-head"><h1>${esc(title)}</h1><p>${plural(rels.length, 'release')}, ${ticketCount(ticketIds.length, partial)}, ${plural(d.learnings.length, 'learning')}. ${isUrl(d.repo.url) ? a(d.repo.url, d.repo.name) : esc(d.repo.name)}</p></header>`
  const body = [head, last, learned, trend, section('recent', older.length ? `The last ${RECENT} releases` : 'The releases', recent), section('more', 'More', rest || none('Nothing else in this digest.'))].join('\n')
  return { title, body, data: { page: `${d.repo.name}/${d.period.start}..${d.period.end}`, repo: d.repo.name, period: { start: d.period.start, end: d.period.end },
    learnings: d.learnings.map((l) => ({ id: learnId.get(l), n: l.n, revision: revision(l), old: oldRevisions(l), source: l.evidence, at: l.at, words: l.observation, status: STATUSES[l.status] })) } }
}

// The page for a digest. `as` is assets() or a copy with edits (scripts/check.mjs builds its negative controls this way).
export function page(d, as = assets()) {
  const r = render(d)
  const fill = {
    '<!--@title-->': esc(r.title), '<!--@body-->': r.body,
    // Every "<" in the data is escaped, so no text in it can close the script element that carries it.
    '/*@data*/': JSON.stringify(r.data).replace(/</g, '\\u003c'),
    '/*@digest.css*/': as.css, '/*@feedback.css*/': as.fbcss, '/*@feedback.js*/': as.fbjs, '/*@page.js*/': as.pagejs,
  }
  for (const m of Object.keys(fill)) if (as.template.split(m).length !== 2) throw new Error(`template.html must hold the marker ${m} once`)
  return as.template.replace(/<!--@[a-z]+-->|\/\*@[a-z.]+\*\//g, (m) => fill[m])
}

// run as a command, also through a symlinked path (Node reports this module by its real path)
if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [src, dest] = process.argv.slice(2)
  if (!dest) { console.error('usage: node scripts/build.mjs <digest.json> <page.html>'); process.exit(2) }
  let d
  try { d = JSON.parse(readFileSync(src, 'utf8')) } catch (e) { console.error(`${src}: ${e.message}`); process.exit(1) }
  const bad = problems(d)
  if (bad.some((line) => line.includes(': unknown key '))) {
    console.error('The design plugin may be older than this file. Update the design plugin through your plugin manager to at least the version printed by digest.py collect, then rebuild.')
  }
  if (bad.length) { for (const line of bad) console.error(line); console.error(`${bad.length} problem(s); no page written`); process.exit(1) }
  // stat follows symlinks; device and inode also catch hard links.
  const target = statSync(dest, { bigint: true, throwIfNoEntry: false })
  if (target) {
    const input = statSync(src, { bigint: true })
    if (target.dev === input.dev && target.ino === input.ino) {
      console.error(`Cannot write ${dest} over input ${src}`)
      process.exit(1)
    }
  }
  writeFileSync(dest, page(d))
  console.log(`built ${dest}: ${plural(d.releases.length, 'release')}, ${ticketCount(d.tickets.length, coverage(d).releases.length > 0)}, ${plural(d.learnings.length, 'learning')}`)
}
