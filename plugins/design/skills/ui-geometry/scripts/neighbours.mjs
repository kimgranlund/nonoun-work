import './node-version.mjs';
// Checks a length against its neighbour: named relations between two parts of a page. references/neighbours.md explains it.
//   node neighbours.mjs <url or file.html>... [--pairs <file.json>] [--project <file.json>] [--playwright <folder>] [--wait 500] [--json]
// Without --pairs it reads ui-geometry.neighbours.json in the folder the command runs in. Without that file too it proposes
// pairs from the page, checks nothing and writes nothing. It opens pages, and reads its project file, as conditions.mjs does.
// Exit 0 every pair holds wherever it was there, 1 a fault, a page that was not checked, a pair that was never there or
// proposals only, 2 could not run (prints "cannot try: <reason>").
// neighbours.js reads the lengths in the page. Every limit and every decision is here, so it can be tested without one.
import { readFileSync, existsSync, realpathSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { CONDITIONS, begin, cannot, count, flag, refused, sizes, tryPage } from './conditions.mjs'

const HERE = dirname(fileURLToPath(import.meta.url))
export const PAIRS_FILE = 'ui-geometry.neighbours.json'

// ---- The relations. Each measures two parts and gives how far `off` they are in px, or `why` there is nothing to compare.
const round = (x) => Math.round(x * 100) / 100, px = (x) => `${round(x)}px`
const PLACES = ['top left', 'top right', 'bottom right', 'bottom left']
const edge = (side) => (a, b, { read }) => {
  const at = (p) => (read === 'text' ? p.text?.[side] : p.box[0] + (side === 'right' ? p.box[2] : 0))
  const none = [a, b].find((p) => at(p) === undefined)
  return none ? { why: `${none.element} shows no text` } : { off: Math.abs(at(a) - at(b)), says: `the ${side} edge of the ${read} is at ${px(at(a))} and ${px(at(b))}` }
}
/** The first part is the outer one, or the one that opens the other. */
const corner = (a, b) => {
  const [l, t] = [b.box[0] - a.box[0], b.box[1] - a.box[1]], r = a.box[2] - b.box[2] - l, d = a.box[3] - b.box[3] - t
  if (Math.min(l, t, r, d) < -0.05) { // beside each other: no distance to take off, so the second may only not be rounder
    const [x, y] = [a, b].map((p) => Math.max(...p.corners.flat()))
    return { off: y - x, says: `${b.element} is ${px(y)} round, rounder than the ${px(x)} of ${a.element}` }
  }
  // One inside the other: only a corner that lies within the curve of the outer one has something to fit.
  const near = [[l, t], [r, t], [r, d], [l, d]].flatMap((inset, i) => {
    if (inset.some((v, k) => v >= a.corners[i][k])) return []
    const fits = inset.map((v, k) => a.corners[i][k] - v), off = Math.max(...fits.map((v, k) => Math.abs(b.corners[i][k] - v)))
    const two = (v) => (v[0] === v[1] ? px(v[0]) : `${px(v[0])} by ${px(v[1])}`)
    return [{ off, says: `the ${PLACES[i]} corner of ${b.element} is ${two(b.corners[i])} round and ${two(fits.map(round))} fits: ${two(a.corners[i])} less a distance of ${two(inset.map(round))}` }]
  })
  return near.sort((x, y) => y.off - x.off)[0] ?? { why: `no corner of ${b.element} lies within a corner of ${a.element}` }
}
export const RELATIONS = {
  corner: { tolerance: 0.25, measure: corner },
  'left-edge': { tolerance: 0.5, needs: 'read', measure: edge('left') },
  'right-edge': { tolerance: 0.5, needs: 'read', measure: edge('right') },
  baseline: {
    tolerance: 0.5,
    measure: (a, b) => { const none = [a, b].find((p) => !p.text); return none ? { why: `${none.element} shows no text` } : { off: Math.abs(a.text.baseline - b.text.baseline), says: `the first lines stand at ${px(a.text.baseline)} and ${px(b.text.baseline)}` } },
  },
  'same-height': { tolerance: 0.5, measure: (a, b) => ({ off: Math.abs(a.box[3] - b.box[3]), says: `${px(a.box[3])} and ${px(b.box[3])} high` }) },
  'min-distance': {
    tolerance: 0.1, needs: 'min',
    measure: (a, b, { min }) => { const gap = Math.hypot(...[0, 1].map((k) => Math.max(0, b.box[k] - a.box[k] - a.box[k + 2], a.box[k] - b.box[k] - b.box[k + 2]))); return { off: min - gap, says: `${px(gap)} apart, at least ${px(min)} is asked` } },
  },
  'min-size': {
    tolerance: 0.1, needs: 'min',
    measure: (a, b, { min }) => { const least = (p) => Math.min(p.box[2], p.box[3]), s = least(b) < least(a) ? b : a; return { off: min - least(s), says: `${s.element} is ${px(s.box[2])} by ${px(s.box[3])}, at least ${px(min)} is asked` } },
  },
}
/** What one pair is on the page: 'holds', 'fault' or 'not there', and what was read. */
export function judgePair(pair, [a, b]) {
  const m = a.why || b.why ? { why: a.why ?? b.why } : RELATIONS[pair.relation].measure(a, b, pair)
  return m.why ? { state: 'not there', why: m.why } : { state: round(m.off) > pair.tolerance ? 'fault' : 'holds', off: round(m.off), says: m.says }
}
const called = (p) => `${p.relation} ${p.parts.join(' and ')}`

// ---- The pairs file
/** Reads and checks a pairs file: { tolerance, pairs }. Gives every pair its tolerance. Throws on anything else. */
export function readPairs(text) {
  const file = JSON.parse(text), names = Object.keys(RELATIONS), seen = new Set()
  const keys = (o, allowed, where) => { for (const k of Object.keys(o)) if (!allowed.includes(k)) throw new Error(`${where}: unknown key "${k}"; the keys are ${allowed.join(', ')}`) }
  const known = (name, where) => { if (!names.includes(name)) throw new Error(`${where}: unknown relation "${name}"; the relations are ${names.join(', ')}`) }
  const tolerance = (v, where) => { if (typeof v !== 'number' || v < 0) throw new Error(`${where}: a tolerance is a number of px, 0 or more`); return v }
  keys(file, ['tolerance', 'pairs'], 'the file')
  const own = file.tolerance ?? {}
  for (const [name, v] of Object.entries(own)) { known(name, 'tolerance'); tolerance(v, `tolerance ${name}`) }
  if (!Array.isArray(file.pairs) || !file.pairs.length) throw new Error('pairs must be a list with at least one pair')
  return file.pairs.map((p, i) => {
    const where = `pair ${i + 1}`
    keys(p, ['relation', 'parts', 'read', 'min', 'tolerance'], where); known(p.relation, where)
    if (!Array.isArray(p.parts) || p.parts.length !== 2 || p.parts.some((s) => typeof s !== 'string' || !s.trim())) throw new Error(`${where}: parts must be two selectors`)
    const { needs } = RELATIONS[p.relation]
    for (const k of ['read', 'min']) if (k !== needs && k in p) throw new Error(`${where}: ${p.relation} takes no ${k}`)
    if (needs === 'read' && !['text', 'box'].includes(p.read)) throw new Error(`${where}: ${p.relation} needs read, "text" or "box"`)
    if (needs === 'min' && !(typeof p.min === 'number' && p.min > 0)) throw new Error(`${where}: ${p.relation} needs min, a number of px over 0`)
    if (seen.has(called(p))) throw new Error(`${where}: ${called(p)} is named twice`)
    seen.add(called(p))
    return { ...p, tolerance: tolerance(p.tolerance ?? own[p.relation] ?? RELATIONS[p.relation].tolerance, where) }
  })
}

// ---- One page
const script = () => readFileSync(join(HERE, 'neighbours.js'), 'utf8')
/** Tries the pairs on one page, normal and under every condition of conditions.mjs, which also narrows each fault down. */
export async function tryPairs(open, url, pairs, project, relations = RELATIONS) {
  const read = new Map(), rules = Object.fromEntries(Object.keys(relations).map((relation) => [relation, ({ states }) => states.flatMap((s, pair) => (pairs[pair].relation === relation && s.state === 'fault' ? [{ element: pairs[pair].parts[0], other: pairs[pair].parts[1], detail: s.says, pair }] : []))]))
  const opened = async (...a) => {
    const s = await open(...a); let now
    if (s.run) await s.run(script())
    return { ...s, set: (...what) => { now = what.join(' '); return s.set(...what) }, async read(...b) {
      const r = await s.read(...b), states = (await s.run((p) => uiGeometryNeighbours.read(p), pairs)).map((parts, i) => judgePair(pairs[i], parts))
      read.set(now, states)
      return { ...r, had: { ...r.had, states }, facts: { states, texts: [], controls: [] } }
    } }
  }
  const page = await tryPage(opened, url, { ...project, exceptions: [] }, rules)
  // A milder size without the fault is only fine when the pair was there.
  for (const f of page.findings) f.before = f.fine === null ? null : read.get(`${f.condition} ${f.fine}`)[f.pair].state
  return page
}

// ---- Proposals
const NEAR = 4, MOST = 20 // px within which two parts look meant to be the same, and how many proposals are printed
/** Pairs that the page suggests, those that are off first. `parts` is what neighbours.js reads with page(). */
export function propose(parts) {
  const out = []
  const add = (relation, a, b, within, more = {}) => {
    const pair = { relation, parts: [a.element, b.element], ...more }, s = judgePair({ ...pair, tolerance: RELATIONS[relation].tolerance }, [a, b])
    if (s.off <= within) out.push({ pair, ...s })
  }
  const curved = (p) => p.corners.flat().some((v) => v > 0)
  parts.forEach((p, i) => {
    let up = parts[p.up]
    while (up && !curved(up)) up = parts[up.up]
    if (up && curved(p)) add('corner', up, p, Infinity)
    if (parts[p.opens]) add('corner', p, parts[p.opens], Infinity)
    const next = parts.find((q, k) => k > i && q.up === p.up)
    if (!next) return
    if (next.box[1] >= p.box[1] + p.box[3]) add('left-edge', p, next, NEAR, { read: 'text' })
    else if (next.box[1] + next.box[3] > p.box[1]) {
      add('baseline', p, next, NEAR)
      if (p.control && next.control) add('same-height', p, next, NEAR)
    }
  })
  return out.sort((a, b) => (b.state === 'fault') - (a.state === 'fault'))
}
export async function proposeFor(open, url) {
  const s = await open(url, null)
  try {
    const why = refused(s.arrival)
    if (why) return { page: url, why, proposals: [] }
    await s.run(script())
    return { page: url, why: null, proposals: propose(await s.run(() => uiGeometryNeighbours.page())) }
  } catch (e) { return { page: url, why: String(e.message).split('\n')[0], proposals: [] } } finally { await s.close?.() }
}
export function reportProposals(pages, notes = []) {
  const out = []
  for (const p of pages) {
    const list = p.proposals.slice(0, MOST), rest = p.proposals.length - list.length
    out.push(p.why ? `NOT CHECKED ${p.page}\n  problem    normal: ${p.why}` : `PROPOSED, NOT CHECKED ${p.page}`)
    for (const x of list) out.push(`  proposal   ${called(x.pair)} | ${x.state === 'fault' ? `off now: ${x.says}` : 'holds now'}`)
    if (rest) out.push(`  not shown  ${count(rest, 'more proposal')}; --json gives all`)
    if (list.length) out.push(`  to use some, keep the lines you mean in ${PAIRS_FILE}:`, '  { "pairs": [', list.map((x) => `    ${JSON.stringify(x.pair)}`).join(',\n'), '  ] }')
  }
  out.push(`not proposed: min-distance and min-size, because the page does not say which number you want; right-edge; parts that are not next to each other${notes.map((n) => `; ${n}`).join('')}`)
  out.push(`${count(pages.length, 'page')}: nothing was checked and nothing was written`)
  return out.join('\n')
}

// ---- The report
const NEVER = ['pairs that the pairs file does not name', 'the text inside a field', 'a part that is scaled or turned', 'a corner that the outer part cuts off', 'whether something covers a part', 'two conditions at once', 'a fault that shows only at sizes between two that were read', 'browsers other than Chromium']
/** The pairs that were read and were not there in any reading. Nothing was checked for them. */
export const neverThere = (pages, pairs) => { const reads = pages.flatMap((p) => p.tried.map((t) => t.had.states)); return reads.length ? pairs.filter((_, i) => reads.every((s) => s[i].state === 'not there')) : [] }
export function report(pages, pairs, notes = []) {
  const out = [], tried = (t) => `${t.condition}${t.value === null ? '' : ` ${t.value}${CONDITIONS[t.condition].unit}`}`
  for (const p of pages) {
    const gone = new Map(), of = (t, state) => t.had.states.filter((s) => s.state === state).length
    for (const t of p.tried) t.had.states.forEach((s, i) => { if (s.why) { const k = `${called(pairs[i])} | ${s.why}`; gone.set(k, [...(gone.get(k) ?? []), tried(t)]) } })
    out.push(`${p.problems.length ? 'NOT CHECKED' : p.findings.length ? 'FAULTS' : gone.size ? 'NOT ALL THERE' : 'FINE'} ${p.page}`)
    for (const x of p.problems) out.push(`  problem    ${x.condition}: ${x.why}`)
    for (const t of p.tried) out.push(`  tried      ${tried(t)} | ${sizes(t.condition, t.had)} | ${of(t, 'holds')} hold, ${count(of(t, 'fault'), 'fault')}, ${of(t, 'not there')} not there`)
    for (const f of p.findings) {
      const unit = CONDITIONS[f.condition]?.unit
      out.push(`  fault      ${f.condition} | ${sizes(f.condition, f.had)} | ${called(pairs[f.pair])}: ${f.detail} | tolerance ${px(pairs[f.pair].tolerance)} | ${f.fine === null ? 'fails at the normal size' : `fails from ${f.fails}${unit}, ${f.before === 'holds' ? 'fine' : 'not there'} at ${f.fine}${unit}`}`)
    }
    for (const [k, where] of gone) out.push(`  not there  ${k} | ${where.join(', ')}`)
    for (const n of p.notLooked) out.push(`  not looked ${n}`)
  }
  const never = neverThere(pages, pairs)
  for (const p of never) out.push(`never there, so not checked: ${called(p)}`)
  out.push(`not looked at on any page: ${[...NEVER, ...notes].join('; ')}`)
  out.push(`${count(pages.length, 'page')}, ${count(pairs.length, 'pair')}: ${count(pages.flatMap((p) => p.findings).length, 'fault')}, ${count(pages.filter((p) => p.problems.length).length, 'page')} not checked, ${count(never.length, 'pair')} never there`)
  return out.join('\n')
}

async function main(argv) {
  const file = flag(argv, 'pairs') ?? (existsSync(PAIRS_FILE) ? PAIRS_FILE : null)
  let pairs
  try { pairs = file && readPairs(readFileSync(file, 'utf8')) } catch (e) { cannot(`${file}: ${e.message}`) }
  const { project, targets, browser, open, json, notes } = await begin(argv), pages = []
  for (const t of targets) pages.push(await (pairs ? tryPairs(open, t, pairs, project) : proposeFor(open, t)))
  await browser.close()
  notes.push(file ? `pairs file: ${file}` : `no pairs file (${PAIRS_FILE}) in ${process.cwd()}`)
  if (project.exceptions.length) notes.push(`the ${count(project.exceptions.length, 'exception')} of the project file, which count for conditions.mjs only`)
  if (!pairs) console.log(json ? JSON.stringify({ proposed: pages, notLooked: notes }, null, 1) : reportProposals(pages, notes))
  else console.log(json ? JSON.stringify({ pages, pairs, neverThere: neverThere(pages, pairs), notLooked: [...NEVER, ...notes] }, null, 1) : report(pages, pairs, notes))
  process.exitCode = pages.every((p) => p.fine) && // never so for proposals
    !neverThere(pages, pairs).length ? 0 : 1
}
const isMain = () => { try { return realpathSync(process.argv[1]) === fileURLToPath(import.meta.url) } catch { return false } }
if (isMain()) await main(process.argv.slice(2))
