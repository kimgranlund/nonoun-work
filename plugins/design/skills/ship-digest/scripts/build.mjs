#!/usr/bin/env node
// Build one self-contained ship digest page from a digest JSON (the object `digest.py collect` prints).
//
//   node scripts/build.mjs <digest.json> <page.html>
//
// Checks the JSON against ../references/digest.schema.json and writes the page only when it validates; otherwise
// lists every problem and exits 1. The seven sections and their charts are rendered here, as HTML and inline SVG, so
// the page needs no script to read; ../assets/feedback.js only binds the per-learning form. The page is
// ../assets/template.html with ../assets/digest.css, ../assets/feedback.{css,js} and the form's data inlined.
// Every link on the page is a URL the JSON carries; none is built from parts.
import { readFileSync, realpathSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { validate } from '../../fill-worksheet/scripts/schema.mjs'

const here = path.dirname(fileURLToPath(import.meta.url))
const read = (...p) => readFileSync(path.join(here, '..', ...p), 'utf8')

export const assets = () => ({
  template: read('assets', 'template.html'), css: read('assets', 'digest.css'),
  fbcss: read('assets', 'feedback.css'), fbjs: read('assets', 'feedback.js'),
})
export const SCHEMA = () => JSON.parse(read('references', 'digest.schema.json'))

// The seven sections of the version 1 layout, in order (docs/specs/ship-digest.md, Decisions).
export const SECTIONS = ['numbers', 'clock', 'compare', 'flow', 'releases', 'learned', 'links']
// Where the collector looks for learnings, named on the collapsed line of a period with none.
const LEARNING_SOURCES = 'verifier fails followed by a pass, report.py health signals (rework, retries, stall), issues naming a shipped ticket or release, release reports’ Still UNVERIFIED lines, failed, re-run or slow CI jobs, and dated docs/work/NOTES.md lines'
const BREAK = 12 // tickets drawn to scale; a longer bar is cut with a hatched break and its count
// Learnings: grouped by status, then kind, in these orders; each group shows its first PER_GROUP by number as cards
// (with the form and a clock pin), and the rest are counted and listed one line each in a closed list.
export const STATUSES = ['open', 'mitigated', 'fixed', 'accepted'], KINDS = ['plugin', 'process', 'host', 'repo']
export const PER_GROUP = 3
export function shownLearnings(ls) {
  const by = (l) => STATUSES.indexOf(l.status) * KINDS.length + KINDS.indexOf(l.kind)
  const sorted = [...ls].sort((x, y) => by(x) - by(y) || x.n - y.n), seen = new Map()
  return sorted.filter((l) => { const k = by(l), c = seen.get(k) || 0; seen.set(k, c + 1); return c < PER_GROUP })
}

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
const isUrl = (s) => typeof s === 'string' && /^https?:\/\/\S+$/.test(s)
const a = (url, text) => `<a href="${esc(url)}">${esc(text)}</a>`
const UNKNOWN = '<span class="sd-q">unknown</span>'
const state = (word) => `<span class="sd-state" data-state="${esc(word)}">${esc(word)}</span>`
// A run's result as its word. The collector writes a null conclusion while the run is going.
const ciWord = (ci) => (ci.conclusion === null ? 'still running' : ci.conclusion || 'unknown')
const issueLabel = (url) => { const m = /\/(?:issues|pull)\/(\d+)\/?$/.exec(url); return m ? `#${m[1]}` : 'issue' }
const plural = (n, one, many = one + 's') => `${n} ${n === 1 ? one : many}`
// FNV-1a over what a learning says and whether it is resolved: the revision an answer is saved with. The status is in
// it, so a Ticket it given while a learning was open is confirmed again once it is mitigated, fixed or accepted.
export function revision(l) {
  let h = 0x811c9dc5
  for (const ch of [l.observation, l.evidence, l.at, l.kind, l.status].join('\u0000')) { h ^= ch.codePointAt(0); h = Math.imul(h, 0x01000193) >>> 0 }
  return h.toString(36)
}

// Time: every instant is placed and printed in the period's zone.
const ms = (iso) => (iso ? Date.parse(iso) : NaN)
const offMin = (tz) => { const m = /^([+-])(\d\d):(\d\d)$/.exec(tz); return m ? (m[1] === '-' ? -1 : 1) * (Number(m[2]) * 60 + Number(m[3])) : 0 }
function clockOf(d) {
  const off = offMin(d.period.tz) * 60000
  const local = (t) => new Date(t + off).toISOString()
  return {
    hm: (t) => (Number.isFinite(t) ? local(t).slice(11, 16) : 'unknown'),
    day: (t) => local(t).slice(0, 10),
    dayStart: (date) => Date.parse(`${date}T00:00:00${d.period.tz}`),
  }
}
const dur = (s) => { if (s == null || !Number.isFinite(s)) return 'unknown'; const m = Math.round(s / 60); return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min` }
const money = (x) => `$${x.toFixed(2)}`

function section(key, n, title, body, collapsed) {
  if (collapsed) return `<section class="sd-section sd-collapsed" id="sd-${key}" data-section="${key}" data-collapsed><h2><span class="sd-k">${n}</span>${esc(title)}</h2><p class="sd-empty">${collapsed}</p></section>`
  return `<section class="sd-section" id="sd-${key}" data-section="${key}"><h2><span class="sd-k">${n}</span>${esc(title)}</h2>${body}</section>`
}

export function render(d) {
  const C = clockOf(d)
  // A week's times carry their date, since one time of day can fall on seven days; a day's stay bare.
  const weekly = d.period.kind === 'week' || d.period.start !== d.period.end
  const when = (t) => (weekly && Number.isFinite(t) ? `${C.day(t)} ${C.hm(t)}` : C.hm(t))
  const tk = new Map(d.tickets.map((t) => [t.id, t]))
  const rels = [...d.releases].sort((x, y) => ms(x.tagged_at) - ms(y.tagged_at)) // oldest first
  const plugins = [...new Set(d.tickets.map((t) => t.plugin || 'unknown'))]
    .map((p) => [p, d.tickets.filter((t) => (t.plugin || 'unknown') === p).length]).sort((x, y) => y[1] - x[1] || (x[0] < y[0] ? -1 : 1)).map((x) => x[0])
  const colour = new Map(plugins.map((p, i) => [p, `c${Math.min(i, 7)}`]))
  const where = `tags vX.Y.Z tagged ${d.period.start === d.period.end ? `on ${d.period.start}` : `from ${d.period.start} to ${d.period.end}`}`
  const noReleases = !rels.length && `No release in this period: the collector looked at ${esc(where)}.`
  const legend = `<ul class="sd-legend">${plugins.map((p) => `<li><i class="${colour.get(p)}"></i>${esc(p)}</li>`).join('')}</ul>`

  // 1. Today (or the week) in numbers
  const ticketIds = [...new Set(rels.flatMap((r) => r.tickets))]
  const cover = coverage(d), partial = cover.releases.length > 0
  const unreadIn = rels.filter(cover.contents).map((r) => esc(r.version)).join(', ')
  const partialNote = `Contents unread for ${unreadIn}`
  const withCi = rels.filter((r) => r.ci)
  const green = withCi.filter((r) => r.ci.conclusion === 'success').length
  const costs = ticketIds.map((id) => tk.get(id)).filter(Boolean)
  const known = costs.filter((t) => t.cost.usd != null)
  const usd = known.reduce((s, t) => s + t.cost.usd, 0)
  const estimated = known.some((t) => t.cost.estimated)
  // the wall time counts only runs whose finish is known
  const timed = withCi.filter((r) => r.ci.finished_at), running = withCi.filter((r) => r.ci.conclusion === null).length
  const untimed = withCi.length - timed.length - withCi.filter((r) => r.ci.conclusion === null && !r.ci.finished_at).length
  const wall = timed.reduce((s, r) => s + (ms(r.ci.finished_at) - ms(r.ci.started_at)) / 1000, 0)
  const open = d.learnings.filter((l) => l.status === 'open').length
  const cards = shownLearnings(d.learnings), shownN = new Set(cards.map((l) => l.n))
  const tile = (label, value, note = '') => `<div class="sd-tile"><dt>${label}</dt><dd>${value}${note ? `<small>${note}</small>` : ''}</dd></div>`
  const numbers = `<dl class="sd-tiles">${[
    tile('Releases', rels.length),
    tile('Tickets landed', partial && !ticketIds.length ? 'unknown' : ticketIds.length, partial ? `${ticketIds.length ? 'partial: ' : ''}${partialNote}` : ''),
    tile('CI runs green', `${green} of ${rels.length}`, [running ? `${running} still running` : '', rels.length - withCi.length ? `${rels.length - withCi.length} run unknown` : ''].filter(Boolean).join(', ')),
    tile('Agent cost', known.length || (!ticketIds.length && !partial) ? money(usd) : 'unknown', [estimated ? 'estimated' : known.length ? 'recorded' : '', !ticketIds.length && !partial ? 'no tickets' : '',
      ticketIds.length - known.length ? `${plural(ticketIds.length - known.length, 'ticket')} unknown` : '', partial ? `${known.length ? 'partial: ' : ''}${partialNote}` : ''].filter(Boolean).join(', ')),
    tile('CI wall time', timed.length ? dur(wall) : 'unknown', [timed.length ? `${plural(timed.length, 'run')}, start to finish` : '', running ? `${running} still running` : '', untimed ? `${untimed} finish unknown` : ''].filter(Boolean).join(', ')),
    tile('Open learnings', `${open} of ${d.learnings.length}`),
  ].join('')}</dl>`

  // 2. The day (or the week) on a clock: one row per release, a build bar from its first lane to its tag, the tag, the CI bar.
  let clock = ''
  if (rels.length) {
    const p0 = C.dayStart(d.period.start), p1 = C.dayStart(d.period.end) + 864e5
    const rows = rels.map((r) => {
      const opened = r.tickets.map((id) => ms(tk.get(id)?.lane.opened_at)).filter(Number.isFinite)
      return { r, b0: opened.length ? Math.min(...opened) : NaN, tag: ms(r.tagged_at), c0: r.ci ? ms(r.ci.started_at) : NaN, c1: r.ci ? ms(r.ci.finished_at) : NaN }
    })
    const pts = rows.flatMap((x) => [x.b0, x.tag, x.c0, x.c1]).concat(cards.map((l) => ms(l.at))).filter(Number.isFinite)
    const H = 3600e3
    let t0 = Math.max(p0, Math.floor((Math.min(...pts) - p0) / H) * H + p0), t1 = Math.min(p1, Math.ceil((Math.max(...pts) - p0) / H) * H + p0)
    if (t1 - t0 < 4 * H) t1 = Math.min(p1 + 24 * H, t0 + 4 * H)
    const W = 960, L = 84, R = 70, rowH = 34
    const x = (t) => L + ((Math.min(Math.max(t, t0), t1) - t0) / (t1 - t0)) * (W - L - R)
    const lanes = []
    const placed = [...cards].sort((p, q) => ms(p.at) - ms(q.at)).map((l) => {
      const px = x(ms(l.at)); let lane = lanes.findIndex((end) => px - end >= 22); if (lane < 0) lane = lanes.length
      lanes[lane] = px; return { l, px, lane }
    })
    const pinH = lanes.length ? lanes.length * 24 + 10 : 0
    const step = (t1 - t0) / H > 26 ? 24 * H : (t1 - t0) / H > 12 ? 2 * H : H
    // a week's axis names its dates: at its start (unless a midnight is too close for both labels) and at each midnight
    const mids = []
    for (let t = p0; t <= t1; t += 24 * H) if (t >= t0) mids.push(t)
    const dates = !weekly ? [] : mids.length && x(mids[0]) - x(t0) < 44 ? mids : [t0, ...mids]
    const dy = weekly && step < 24 * H ? 16 : 0, top = 24 + pinH + dy // the times go on a second line under the dates
    const ticks = []
    for (let t = Math.ceil((t0 - p0) / step) * step + p0; t <= t1; t += step) ticks.push(`<line class="sd-axis" x1="${x(t)}" x2="${x(t)}" y1="${top - 6}" y2="${top + rows.length * rowH}"/><text class="sd-q" x="${x(t)}" y="${14 + dy}" text-anchor="middle">${step >= 24 * H ? '' : C.hm(t)}</text>`)
    for (const t of dates) ticks.push(`<text class="sd-date" x="${x(t)}" y="14" text-anchor="middle">${C.day(t).slice(5)}</text>`)
    // pins closer than 22 px stack in lanes, so each number stays readable
    const pins = placed.map(({ l, px, lane }) => `<g class="sd-pin" data-n="${l.n}"><title>Learning ${l.n} at ${when(ms(l.at))}</title><circle cx="${px}" cy="${36 + dy + lane * 24}" r="10"/><text x="${px}" y="${40 + dy + lane * 24}">${l.n}</text></g>`)
    const bars = rows.map((o, i) => {
      const y = top + i * rowH + 6, ci = o.r.ci, word = ci ? ciWord(ci) : 'unknown'
      const cls = word === 'success' ? 'sd-ci-success' : word === 'failure' || word === 'cancelled' ? `sd-ci-${word}` : 'sd-ci-other'
      // no finish time: a mark at the start, never a guessed length
      const c1 = Number.isFinite(o.c1) ? o.c1 : o.c0, span = Number.isFinite(o.c1) ? `CI ${when(o.c0)} to ${when(o.c1)}` : `CI from ${when(o.c0)}${ci?.conclusion === null ? '' : ', finish unknown'}`
      const early = Number.isFinite(o.b0) && o.b0 < t0
      return `<text x="8" y="${y + 15}">${esc(o.r.version)}</text>` +
        (Number.isFinite(o.b0) ? `<g data-kind="build"><title>Build: first lane ${early ? `opened ${C.day(o.b0)} ${C.hm(o.b0)}` : when(o.b0)} to tag ${when(o.tag)}</title><rect class="sd-build" x="${x(o.b0)}" y="${y + 3}" width="${Math.max(2, x(o.tag) - x(o.b0))}" height="16" rx="3"/>${early ? `<text class="sd-q" x="${x(o.b0) + 4}" y="${y + 15}">from ${C.day(o.b0).slice(5)} ${C.hm(o.b0)}</text>` : ''}</g>` : '') +
        `<g data-kind="tag"><title>Tag ${esc(o.r.tag)} at ${when(o.tag)}</title><line class="sd-hatch-line" x1="${x(o.tag)}" x2="${x(o.tag)}" y1="${y}" y2="${y + 22}"/></g>` +
        (ci ? `<g data-kind="ci" data-state="${esc(word)}"><title>${span}, ${esc(word)}</title><rect class="${cls}" x="${x(o.c0)}" y="${y + 3}" width="${Math.max(2, x(c1) - x(o.c0))}" height="16" rx="3"/><text class="sd-q" x="${x(c1) + 4}" y="${y + 15}">${esc(word)}</text></g>` : `<text class="sd-q" x="${x(o.tag) + 6}" y="${y + 15}">CI unknown</text>`)
    })
    const h = top + rows.length * rowH + 8
    clock = `<p class="sd-sub">Times in ${esc(d.period.tz)}${weekly ? `, from ${when(t0)} to ${when(t1)}` : ''}. Per release: a grey build bar from its first ticket lane to its tag, the tag line, then the CI run with its result.${partial ? ` ${partialNote}: a build bar there is missing or may start late.` : ''}${cards.length ? ` Numbered pins are the learnings shown as cards${cards.length < d.learnings.length ? ` (${cards.length} of ${d.learnings.length})` : ''}, at the time of their evidence.` : ''}</p>` +
      `<div class="sd-scroll"><svg viewBox="0 0 ${W} ${h}" role="img" aria-label="The period on a clock: build, tag and CI per release">${ticks.join('')}${pins.join('')}${bars.join('')}</svg></div>`
  }

  // 3. Compared across releases: tickets by plugin (stacked, cut past BREAK) and CI time by job.
  let compare = ''
  if (rels.length > 1) {
    const W = 960, L = 84, rowH = 30, unit = (W - L - 120) / (BREAK + 1)
    const tRows = rels.map((r, i) => {
      const y = 8 + i * rowH, by = plugins.map((p) => [p, r.tickets.filter((id) => (tk.get(id)?.plugin || 'unknown') === p).length]).filter((x) => x[1])
      let at = 0, segs = ''
      for (const [p, c] of by) {
        const from = Math.min(at, BREAK), to = Math.min(at + c, BREAK)
        if (to > from) segs += `<rect class="${colour.get(p)}" x="${L + from * unit}" y="${y}" width="${(to - from) * unit}" height="18"><title>${esc(r.version)}: ${esc(p)} ${c}</title></rect>`
        at += c
      }
      const total = r.tickets.length, cut = total > BREAK
      const end = L + Math.min(total, BREAK) * unit
      return `<text x="8" y="${y + 13}">${esc(r.version)}</text>${segs}` +
        (cut ? `<g data-kind="break"><title>${total} tickets, cut at ${BREAK}</title><rect class="sd-hatch" x="${end}" y="${y}" width="${unit * 0.8}" height="18"/></g>` : '') +
        `<text x="${end + (cut ? unit * 0.8 : 0) + 6}" y="${y + 13}">${cover.contents(r) ? (total ? `${total} (partial${cut ? ', cut' : ''})` : 'unknown') : `${total}${cut ? ' tickets (cut)' : ''}`}</text>`
    })
    const hatch = '<defs><pattern id="sd-hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line class="sd-hatch-line" x1="0" y1="0" x2="0" y2="6"/></pattern></defs>'
    const counts = `<ul class="sd-counts">${rels.map((r) => `<li>${esc(r.version)}: ${plugins.map((p) => [p, r.tickets.filter((id) => (tk.get(id)?.plugin || 'unknown') === p).length]).filter((x) => x[1]).map(([p, c]) => `${esc(p)} ${c}`).concat(cover.contents(r) ? [r.tickets.length ? 'the rest unknown' : 'tickets unknown'] : []).join(', ') || 'no tickets'}</li>`).join('')}</ul>`
    const jobs = [...new Set(withCi.flatMap((r) => r.ci.jobs.map((j) => j.name)))].sort()
    const maxS = Math.max(1, ...withCi.flatMap((r) => r.ci.jobs.map((j) => j.seconds || 0)))
    const jH = 16, jRow = jobs.length * (jH + 4) + 10
    const jRows = rels.map((r, i) => {
      const y = 8 + i * jRow
      return `<text x="8" y="${y + 13}">${esc(r.version)}</text>` + (r.ci ? jobs.map((name, k) => {
        const j = r.ci.jobs.find((x) => x.name === name), yy = y + k * (jH + 4), s = j?.seconds
        return `<g data-kind="job"><rect class="sd-build" x="${L + 90}" y="${yy}" width="${s ? (s / maxS) * (W - L - 230) : 0}" height="${jH}" rx="3"/><text class="sd-q" x="${L}" y="${yy + 12}">${esc(name)}</text><text x="${L + 96 + (s ? (s / maxS) * (W - L - 230) : 0)}" y="${yy + 12}">${s == null ? (j && j.conclusion === null && r.ci.conclusion === null ? 'still running' : 'unknown') : `${s} s`}</text></g>`
      }).join('') : `<text class="sd-q" x="${L}" y="${y + 13}">CI unknown</text>`)
    })
    compare = `<h3 class="sd-sub">Tickets by plugin</h3>${legend}<div class="sd-scroll"><svg viewBox="0 0 ${W} ${16 + rels.length * rowH}" role="img" aria-label="Tickets by plugin per release">${hatch}${tRows.join('')}</svg></div>${counts}` +
      `<p class="sd-sub">Bars are to scale up to ${BREAK} tickets; a longer one ends in a hatched break and its count.</p>` +
      (jobs.length ? `<h3 class="sd-sub">CI time by job</h3><div class="sd-scroll"><svg viewBox="0 0 ${W} ${12 + rels.length * jRow}" role="img" aria-label="CI seconds by job per release">${jRows.join('')}</svg></div>` : '')
  }

  // 4. Where the work went: plugins on the left, releases on the right, band width = tickets.
  let flow = ''
  if (rels.length && ticketIds.length) {
    const W = 960, nodeW = 12, gap = 10, total = ticketIds.length
    const k = Math.max(3, Math.min(8, 360 / total))
    const lefts = plugins.map((p) => [p, ticketIds.filter((id) => (tk.get(id)?.plugin || 'unknown') === p).length]).filter((x) => x[1])
    const H = Math.max(lefts.length, rels.length) * gap + total * k + 20
    let ly = 10; const lpos = new Map(lefts.map(([p, c]) => { const o = [p, { y: ly, c }]; ly += c * k + gap; return o }))
    let ry = 10; const rpos = new Map(rels.map((r) => { const c = r.tickets.length; const o = [r.tag, { y: ry, c }]; ry += c * k + gap; return o }))
    const lx = 150, rx = W - 150
    const lcur = new Map([...lpos].map(([p, o]) => [p, o.y])), rcur = new Map([...rpos].map(([t, o]) => [t, o.y]))
    let bands = ''
    for (const [p] of lefts) for (const r of rels) {
      const c = r.tickets.filter((id) => (tk.get(id)?.plugin || 'unknown') === p).length
      if (!c) continue
      const y0 = lcur.get(p), y1 = rcur.get(r.tag), h = c * k, mx = (lx + rx) / 2
      bands += `<path class="sd-band ${colour.get(p)}" d="M${lx + nodeW},${y0} C${mx},${y0} ${mx},${y1} ${rx},${y1} L${rx},${y1 + h} C${mx},${y1 + h} ${mx},${y0 + h} ${lx + nodeW},${y0 + h} Z"><title>${esc(p)} to ${esc(r.version)}: ${c}</title></path>`
      lcur.set(p, y0 + h); rcur.set(r.tag, y1 + h)
    }
    const lnodes = lefts.map(([p, c]) => { const o = lpos.get(p); return `<rect class="${colour.get(p)}" x="${lx}" y="${o.y}" width="${nodeW}" height="${c * k}"/><text x="${lx - 8}" y="${o.y + (c * k) / 2 + 4}" text-anchor="end">${esc(p)} ${c}</text>` })
    const rnodes = rels.map((r) => { const o = rpos.get(r.tag); return `<rect class="sd-build" x="${rx}" y="${o.y}" width="${nodeW}" height="${Math.max(1, o.c * k)}"/><text x="${rx + nodeW + 8}" y="${o.y + (o.c * k) / 2 + 4}">${esc(r.version)} ${cover.contents(r) ? (o.c ? `${o.c} (partial)` : 'unknown') : o.c}</text>` })
    flow = `<p class="sd-sub">Band width is tickets: each plugin's tickets on the left, the release that shipped them on the right.${partial ? ` Partial: ${partialNote}.` : ''}</p><div class="sd-scroll"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Tickets from plugins to releases">${bands}${lnodes.join('')}${rnodes.join('')}</svg></div>`
  }

  // 5. Every release, newest first: plugins as chips, the first three tickets, the rest opening in place.
  // Known issues as links, then what is missing: `none` is printed only for a list that was read and is empty.
  const issueLinks = (us, unread, none = '') => us.map((u) => (isUrl(u) ? a(u, issueLabel(u)) : esc(u))).concat(unread ? [`<span class="sd-q">${us.length ? 'other ' : ''}issues unknown</span>`] : []).join(' ') || none
  const ticketLine = (id) => {
    const t = tk.get(id)
    if (!t) return `<li class="sd-ticket"><span class="sd-id">${esc(id)}</span><span>${UNKNOWN}</span></li>`
    const cost = t.cost.usd == null ? 'cost unknown' : `${money(t.cost.usd)}${t.cost.estimated ? ' estimated' : ''}`
    return `<li class="sd-ticket"><span class="sd-id">${esc(t.id)}</span><span>${t.title ? esc(t.title) : UNKNOWN}</span>` +
      `<span class="sd-meta"><span>${esc(t.plugin || 'unknown')}</span>${issueLinks(t.issues, cover.issues(id))}<span>${cost}</span></span></li>`
  }
  const releases = `<ul class="sd-releases">${[...rels].reverse().map((r) => {
    const changed = r.plugins.filter((p) => p.changed !== false), same = r.plugins.filter((p) => p.changed === false)
    const top = r.tickets.slice(0, 3), rest = r.tickets.slice(3)
    return `<li class="sd-release" data-release="${esc(r.version)}"><h3>${esc(r.version)} <small>tagged ${when(ms(r.tagged_at))}, ${ticketCount(r.tickets.length, cover.contents(r))}${cover.contents(r) ? ', Contents unread' : ''}</small></h3>` +
      `<ul class="sd-chips">${changed.map((p) => `<li class="sd-chip">${esc(p.name)} ${esc(p.version)}</li>`).join('')}${same.length ? `<li class="sd-chip">unchanged: ${same.map((p) => esc(p.name)).join(', ')}</li>` : ''}</ul>` +
      `<ul class="sd-tickets">${top.map(ticketLine).join('')}</ul>` +
      (rest.length ? `<details class="sd-more"><summary>${plural(rest.length, 'more ticket')}</summary><ul class="sd-tickets">${rest.map(ticketLine).join('')}</ul></details>` : '') + '</li>'
  }).join('')}</ul>`

  // 6. What we learned: grouped by status and kind, PER_GROUP cards each with its form, the rest counted and listed; then the grid.
  let learned = ''
  if (d.learnings.length) {
    const evidence = (l) => `${isUrl(l.evidence) ? a(l.evidence, l.evidence) : `<code>${esc(l.evidence)}</code>`}` +
      (l.public === false ? ' <span class="sd-private" title="a path git ignores: a reader of the repository cannot open it">not public</span>' : '')
    const card = (l) => `<li class="sd-learning" data-n="${l.n}" data-revision="${revision(l)}"><h3><span class="sd-num">${l.n}</span><span class="sd-text">${esc(l.observation)}</span></h3>` +
      `<dl class="sd-facts"><dt>When</dt><dd>${C.hm(ms(l.at))}${weekly || C.day(ms(l.at)) !== d.period.start ? ` on ${C.day(ms(l.at))}` : ''}</dd>` +
      `<dt>Evidence</dt><dd>${evidence(l)} ${state(l.mark)}</dd>` +
      `<dt>Why</dt><dd>${esc(l.mechanism)}</dd><dt>Kind</dt><dd>${esc(l.kind)}</dd><dt>Status</dt><dd>${state(l.status)}</dd>` +
      `<dt>Change</dt><dd>${isUrl(l.change) ? a(l.change, l.change) : esc(l.change)}</dd></dl>` +
      `<form class="fb" aria-label="Learning ${l.n}"><div class="fb-row"><span class="fb-l">Answer</span><div class="fb-set" role="radiogroup" aria-label="Learning ${l.n}: ticket it or not">` +
      `<label class="fb-pill"><input type="radio" name="sd-d-${l.n}" value="ticket"><span>Ticket it</span></label><label class="fb-pill"><input type="radio" name="sd-d-${l.n}" value="not-needed"><span>Not needed</span></label></div></div>` +
      `<div class="fb-row"><label class="fb-l" for="sd-note-${l.n}">Note</label><textarea id="sd-note-${l.n}" rows="2" placeholder="Why, or what the ticket should say"></textarea></div>` +
      `<div class="sd-held" hidden><div class="sd-held-row"><span></span><div><button type="button" class="sd-recover">Recover it</button><button type="button" class="sd-discard">Discard it</button></div></div></div></form></li>`
    const groups = []
    for (const st of STATUSES) for (const k of KINDS) {
      const all = d.learnings.filter((l) => l.status === st && l.kind === k)
      if (all.length) groups.push({ st, k, all, shown: cards.filter((l) => l.status === st && l.kind === k) })
    }
    const left = d.learnings.filter((l) => !shownN.has(l.n)).sort((x, y) => x.n - y.n)
    const cell = (k, s) => { const all = d.learnings.filter((l) => l.kind === k && l.status === s), sh = all.filter((l) => shownN.has(l.n))
      return all.length ? `${all.length}${sh.length ? ` <span class="sd-q">(cards ${sh.map((l) => l.n).join(', ')})</span>` : ''}` : '' }
    const grid = `<div class="sd-grid-wrap"><table class="sd-grid"><caption class="sd-sub">Learnings by kind and status: the count, and the numbers shown as cards</caption><thead><tr><th scope="col">Kind</th>${STATUSES.map((s) => `<th scope="col">${s}</th>`).join('')}</tr></thead><tbody>` +
      KINDS.map((k) => `<tr><th scope="row">${k}</th>${STATUSES.map((s) => `<td>${cell(k, s)}</td>`).join('')}</tr>`).join('') + '</tbody></table></div>'
    const rule = `Grouped by status (open first), then kind (plugin, process, host, repo); each group shows its first ${PER_GROUP} by number as cards.`
    learned = `<p class="sd-sub">${left.length ? `${plural(d.learnings.length, 'learning')}, ${cards.length} shown as cards and <b class="sd-left">${left.length} left out</b>. ${rule} The rest are listed below the cards, without a form. ` : ''}Each learning once, numbered as on the clock. Answer each card with Ticket it or Not needed and a note, then copy the JSON into the chat; filing stays with fleet-retro and review-traces.</p>` +
      groups.filter((g) => g.shown.length).map((g) => `<h3 class="sd-sub sd-group">${esc(g.st)}, ${esc(g.k)}: ${g.all.length}${g.all.length > g.shown.length ? `, ${g.shown.length} shown` : ''}</h3><ol class="sd-learnings">${g.shown.map(card).join('')}</ol>`).join('') +
      (left.length ? `<details class="sd-more sd-left-out"><summary>${plural(left.length, 'more learning')}, not shown as cards</summary><ul class="sd-brief">${left.map((l) => `<li><span class="sd-id">${l.n}</span><span class="sd-text">${esc(l.observation)} <small>${esc(l.status)}, ${esc(l.kind)}, ${esc(l.mark)}: ${evidence(l)}</small></span></li>`).join('')}</ul></details>` : '') +
      grid +
      `<section class="fb-overall" aria-labelledby="sd-fb-h"><h2 id="sd-fb-h">Send the answers</h2><p class="fb-sum" aria-live="polite"></p>` +
      `<div class="fb-actions"><button type="button" class="fb-copy">Copy JSON</button><button type="button" class="fb-clear">Clear</button><span class="fb-status" role="status"></span></div>` +
      `<details class="fb-json"><summary>Preview the JSON</summary><textarea readonly rows="10" aria-label="Answers JSON"></textarea></details></section>`
  }

  // 7. Reports, runs and issues: one row per release, then the period's other links and the fields not read.
  const issuesOf = (r) => [...new Set(r.tickets.flatMap((id) => tk.get(id)?.issues || []))]
  const reportUrls = new Set(rels.map((r) => r.report_url))
  const others = d.links.filter((l) => !reportUrls.has(l.url))
  const links = `<ul class="sd-rows">${[...rels].reverse().map((r) => `<li class="sd-row"><b>${esc(r.version)}</b>` +
    `<span>${r.report_url ? a(r.report_url, 'Release report') : 'report unknown'}</span>` +
    `<span>${r.ci ? `${a(r.ci.url, `CI run ${r.ci.run_id}`)} ${state(ciWord(r.ci))}` : 'CI run unknown'}</span>` +
    `<span>${issueLinks(issuesOf(r), cover.contents(r) || r.tickets.some(cover.issues), 'no issues')}</span></li>`).join('')}</ul>` +
    (others.length ? `<h3 class="sd-sub">Other links of the period</h3><ul class="sd-rows">${others.map((l) => `<li class="sd-row">${isUrl(l.url) ? a(l.url, l.label) : esc(l.label)}<span class="sd-q">${esc(l.kind)}</span></li>`).join('')}</ul>` : '') +
    (d.unknown.length ? `<details class="sd-unknown"><summary>${plural(d.unknown.length, 'field')} the collector could not read</summary><ul>${d.unknown.map((u) => `<li>${esc(u)}</li>`).join('')}</ul></details>` : '')

  const title = `Ship digest: ${d.repo.name}, ${d.period.start === d.period.end ? d.period.start : `${d.period.start} to ${d.period.end}`}`
  const head = `<header class="sd-head"><h1>${esc(title)}</h1><p>${plural(rels.length, 'release')}, ${ticketCount(ticketIds.length, partial)}, ${plural(d.learnings.length, 'learning')}. ${d.repo.url && isUrl(d.repo.url) ? a(d.repo.url, d.repo.name) : esc(d.repo.name)}</p></header>`
  const body = head + [
    section('numbers', 1, weekly ? 'The week in numbers' : 'Today in numbers', numbers),
    section('clock', 2, weekly ? 'The week on a clock' : 'The day on a clock', clock, noReleases),
    section('compare', 3, 'Compared across releases', compare, noReleases || (rels.length === 1 && `One release (${esc(rels[0].version)}): nothing to compare. The collector looked at ${esc(where)}.`)),
    section('flow', 4, 'Where the work went', flow, noReleases || (!ticketIds.length && (partial ? `Tickets unknown: the collector could not read the Contents table of ${unreadIn}.${cover.releases.length < rels.length ? ' The other releases list no tickets.' : ''}`
      : 'No tickets in these releases: the collector read each release report’s Contents table.'))),
    section('releases', 5, 'Every release, newest first', releases, noReleases),
    section('learned', 6, 'What we learned', learned, !d.learnings.length && `No learnings in this period. The collector looked at ${LEARNING_SOURCES}.`),
    section('links', 7, 'Reports, runs and issues', links, !rels.length && !d.links.length && noReleases),
  ].join('\n')
  const page = `${d.repo.name}/${d.period.start}..${d.period.end}`
  return { title, body, data: { page, period: { start: d.period.start, end: d.period.end }, learnings: cards.map((l) => ({ n: l.n, revision: revision(l) })) } }
}

// The page for a digest. `as` is assets() or a copy with edits (scripts/check.mjs builds its negative controls this way).
export function page(d, as = assets()) {
  const r = render(d)
  const fill = {
    '<!--@title-->': esc(r.title), '<!--@body-->': r.body,
    // Every "<" in the data is escaped, so no text in it can close the script element that carries it.
    '/*@data*/': JSON.stringify(r.data).replace(/</g, '\\u003c'),
    '/*@digest.css*/': as.css.trim(), '/*@feedback.css*/': as.fbcss.trim(), '/*@feedback.js*/': as.fbjs.trim(),
  }
  for (const m of Object.keys(fill)) if (as.template.split(m).length !== 2) throw new Error(`template.html must hold the marker ${m} once`)
  return as.template.replace(/<!--@(?:title|body)-->|\/\*@(?:data|digest\.css|feedback\.css|feedback\.js)\*\//g, (m) => fill[m])
}

// run as a command, also through a symlinked path (Node reports this module by its real path)
if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [src, dest] = process.argv.slice(2)
  if (!src || !dest) { console.error('usage: node scripts/build.mjs <digest.json> <page.html>'); process.exit(2) }
  let d
  try { d = JSON.parse(readFileSync(src, 'utf8')) } catch (e) { console.error(`${src}: ${e.message}`); process.exit(1) }
  const bad = problems(d)
  if (bad.length) { for (const line of bad) console.error(line); console.error(`${bad.length} problem(s); no page written`); process.exit(1) }
  writeFileSync(dest, page(d))
  console.log(`built ${dest}: ${plural(d.releases.length, 'release')}, ${ticketCount(d.tickets.length, coverage(d).releases.length > 0)}, ${plural(d.learnings.length, 'learning')}`)
}
