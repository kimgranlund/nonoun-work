import './node-version.mjs';
// Computes every size again from the project's written rule. references/rule.md explains it.
//   node rule.mjs <lengths.json> [--rule <file.json>] [--json]
// Without --rule it reads ui-geometry.rule.json in the folder the command runs in. Without that file too it proposes a rule
// from the sizes, checks nothing and writes nothing.
// Exit 0 every size follows or is accepted, 1 a size differs or has no rule, or a proposal only, 2 could not run
// (prints "cannot try: <reason>").
// A formula is read by the parser below. Nothing in either file is ever run as code.
import { readFileSync, existsSync, realpathSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { cannot, count, flag } from './conditions.mjs'
import { linkedInputs, linkedGeometry } from './derive.mjs'
import { fitUnit } from './fit.mjs'

export const RULE_FILE = 'ui-geometry.rule.json'
export const TOLERANCE = 0.03 // px: browsers place lengths on steps of 1/64px and the collector keeps two decimals
const tidy = (x) => Math.abs(x) > Number.MAX_VALUE / 1e6 ? x : Math.round(x * 1e6) / 1e6 // 1.1 * 15 is 16.5, not 16.500000000000004
const near = (a, b) => tidy(Math.abs(a - b)) <= TOLERANCE

// ---- Formulas
const CALLS = { min: Math.min, max: Math.max }
/** Reads a formula of numbers, the given names, + - * / ( ), min and max. Gives a function of the names' values; throws on anything else. */
export function readFormula(text, names) {
  if (typeof text !== 'string') throw new Error(`a formula is a text, not ${JSON.stringify(text)}`)
  const tokens = text.match(/\d+(\.\d+)?|\w+|\S/g) ?? []
  let at = 0
  const refuse = () => { throw new Error(`"${text}" is not allowed at ${at < tokens.length ? `"${tokens[at]}"` : 'its end'}; a formula has numbers, ${names.join(', ')}, + - * / ( ), min( , ) and max( , )`) }
  const take = (t) => { if (tokens[at] !== t) refuse(); at++ }
  const chain = (part, ops) => () => {
    let left = part()
    while (Object.hasOwn(ops, tokens[at])) { const op = ops[tokens[at++]], a = left, b = part(); left = (v) => op(a(v), b(v)) }
    return left
  }
  const factor = () => {
    const t = tokens[at]
    if (/^\d/.test(t)) {
      const number = Number(t)
      if (!Number.isFinite(number)) refuse()
      at++
      return () => number
    }
    if (names.includes(t)) { at++; return (v) => v[t] }
    if (t === '-') { at++; const a = factor(); return (v) => -a(v) }
    if (t === '(') { at++; const a = sum(); take(')'); return a }
    if (!Object.hasOwn(CALLS, t)) refuse()
    at++; take('(')
    const list = [sum()]
    while (tokens[at] === ',') { at++; list.push(sum()) }
    take(')')
    return (v) => CALLS[t](...list.map((a) => a(v)))
  }
  const product = chain(factor, { '*': (a, b) => a * b, '/': (a, b) => a / b })
  const sum = chain(product, { '+': (a, b) => a + b, '-': (a, b) => a - b })
  const read = sum()
  if (at < tokens.length) refuse()
  return read
}

// ---- The two files
const WAYS = { nearest: Math.round, up: Math.ceil, down: Math.floor }
const rounded = (x, r) => (r === 'none' ? x : WAYS[r.way](tidy(x / r.to)) * r.to)
const isObject = (o) => Object(o) === o && !Array.isArray(o)
const isText = (s) => typeof s === 'string' && s.trim()
const keys = (o, allowed, where) => {
  if (!isObject(o)) throw new Error(`${where} must be an object with ${allowed.join(', ')}`)
  for (const k of Object.keys(o)) if (!allowed.includes(k)) throw new Error(`${where}: unknown key "${k}"; the keys are ${allowed.join(', ')}`)
}
const readRound = (r) => {
  if (r === 'none') return r
  if (!(Number.isFinite(r?.to) && r.to > 0) || !Object.hasOwn(WAYS, r.way)) throw new Error('round must be "none" or { "to": a number of px over 0, "way": "nearest", "up" or "down" }')
  keys(r, ['to', 'way'], 'round')
  return r
}
/** One formula with its rounding: the text of the formula, or { formula, round } where it rounds in its own way. */
const readPart = (part, names, round, where) => {
  const own = isObject(part) ? part : { formula: part }
  try {
    keys(own, ['formula', 'round'], 'a formula')
    return { formula: own.formula, round: readRound(own.round ?? round), of: readFormula(own.formula, names) }
  } catch (e) { throw new Error(`${where}: ${e.message}`) }
}
/** Reads and checks a rule: { unit, round, roles, accepted }. Throws on anything else. */
export function readRule(text) {
  const file = JSON.parse(text)
  if (file?.profile === 'linked') {
    keys(file, ['profile', 'linked'], 'the linked rule')
    const linked = linkedInputs(file.linked)
    const roles = new Map(Object.keys(linkedGeometry(linked)).map((role) => [role, {
      formula: 'linked.' + role, round: 'none',
      of: ({ n, local }) => linkedGeometry({ ...linked, ...local, bodyPx: n })[role],
    }]))
    return { profile: 'linked', linked, unit: readPart('n / 4', ['n'], 'none', 'unit'), roles, accepted: [] }
  }
  keys(file, ['unit', 'round', 'roles', 'accepted'], 'the rule')
  const { unit, roles, accepted = [] } = file, round = readRound(file.round)
  if (!isObject(roles)) throw new Error('roles must be an object with a formula per role')
  if (!Array.isArray(accepted)) throw new Error('accepted must be a list')
  accepted.forEach((a, i) => {
    const where = `accepted ${i + 1}`
    keys(a, ['id', 'px', 'reason'], where)
    if (!isText(a.id) || !Number.isFinite(a.px) || !isText(a.reason)) throw new Error(`${where}: needs the id of a size, its px and a reason`)
  })
  return {
    unit: readPart(unit, ['n'], 'none', 'unit'), accepted,
    roles: new Map(Object.entries(roles).map(([name, part]) => [name, readPart(part, ['n', 'u'], round, `role "${name}"`)])),
  }
}
/** Reads the sizes in the shape of lengths.json (references/fit.md), giving each its n. Throws when there is nothing to check. */
export function readSizes(text) {
  const file = JSON.parse(text)
  if (!Array.isArray(file?.lengths) || !file.lengths.length) throw new Error('lengths must be a list with at least one size')
  if (typeof file.n === 'number' && !Number.isFinite(file.n)) throw new Error('file n must be finite')
  return file.lengths.map((l, i) => {
    const s = { id: l?.id, role: l?.role, px: l?.px, n: l?.n ?? l?.linked?.bodyPx ?? file.n }
    if (l?.linked !== undefined) { linkedInputs(l.linked); s.linked = l.linked }
    if (!isText(s.id) || !Number.isFinite(s.px)) throw new Error(`size ${i + 1}: needs an id and px, a number`)
    if (!(Number.isFinite(s.n) && s.n > 0)) throw new Error(`${s.id}: needs n, the font size it belongs to in px, on the size or on the file`)
    return s
  })
}
/** What the collector left out and did not find; both lists may be absent. Throws when one is there and is no list. */
function readNotes(text) {
  const { limits = [], missing = [] } = JSON.parse(text)
  for (const [name, list] of Object.entries({ limits, missing })) if (!Array.isArray(list)) throw new Error(`${name} must be a list`)
  if (!limits.every((l) => isText(l?.id) && isText(l.why))) throw new Error('limits: each needs an id and a why')
  if (!missing.every(isText)) throw new Error('missing: each must be the id of a size')
  return { limits, missing }
}

// ---- The check
/** Every size with its state: 'follows', 'differs', 'accepted' or 'no rule'. */
export function check(rule, sizes) {
  const used = new Set()
  const out = sizes.map((s) => {
    const part = rule.roles.get(s.role), said = { ...s, state: 'no rule' }
    if (part) {
      const u = tidy(rounded(rule.unit.of({ n: s.n }), rule.unit.round))
      if (!Number.isFinite(u)) throw new Error(`role "${s.role}": unit formula "${rule.unit.formula}" gives no finite number at n ${s.n}`)
      if (u <= 0) throw new Error(`the unit gives no size over 0 at n ${s.n}`)
      const exact = part.of({ n: s.n, u, local: s.linked }), gives = tidy(rounded(exact, part.round))
      if (!Number.isFinite(exact) || !Number.isFinite(gives)) throw new Error(`role "${s.role}": formula "${part.formula}" gives no finite number at n ${s.n}`)
      Object.assign(said, { u, gives, exact: tidy(exact) })
      said.state = near(s.px, said.gives) ? 'follows' : 'differs'
    }
    if (said.state === 'follows') return said
    const a = rule.accepted.find((x) => x.id === s.id && near(x.px, s.px))
    if (!a) return said
    used.add(a)
    return { ...said, state: 'accepted', reason: a.reason }
  })
  return { ...(rule.profile ? { profile: rule.profile } : {}), sizes: out, unused: rule.accepted.filter((a) => !used.has(a)), idle: [...rule.roles.keys()].filter((name) => !sizes.some((s) => s.role === name)) }
}

const NEVER = ['whether a size is large enough to read or to press: a size can follow the rule and still be too small', 'whether the rule itself is a good one', 'sizes that are not in the list of sizes', 'a size next to its neighbour (neighbours.mjs)', 'the page when it is narrow, low or has large text (conditions.mjs)']
const written = (part) => `${part.formula}, ${part.round === 'none' ? 'not rounded' : `rounded ${part.round.way === 'nearest' ? 'to the nearest' : part.round.way + ' to a'} multiple of ${part.round.to}px`}`
const looked = (notes) => `not looked at: ${[...NEVER, ...notes].join('; ')}`
const without = (s) => (s.role === undefined ? 'it has no role' : `the rule has no role "${s.role}"`)
export function report(rule, { sizes, unused, idle }, name, notes = []) {
  const of = (state) => sizes.filter((s) => s.state === state), out = [`${of('differs').length || of('no rule').length ? 'NOT ALL FOLLOW' : 'ALL FOLLOW OR ARE ACCEPTED'} ${name}`]
  const both = (s) => (s.gives === undefined ? `${s.px}px, ${without(s)}` : `${s.px}px, the rule gives ${s.gives}px${s.exact === s.gives ? '' : ` (${s.exact}px before rounding)`}`)
  const by = (s) => `${s.role} at n ${s.n}, u ${s.u}: ${written(rule.roles.get(s.role))}`
  for (const s of of('follows')) out.push(`  follows    ${s.id} | ${s.px}px | ${by(s)}`)
  for (const s of of('differs')) out.push(`  differs    ${s.id} | ${both(s)} | ${by(s)}`)
  for (const s of of('accepted')) out.push(`  accepted   ${s.id} | ${both(s)} | reason: ${s.reason}`)
  for (const s of of('no rule')) out.push(`  no rule    ${s.id} | ${both(s)}`)
  for (const a of unused) out.push(`  not needed accepted ${a.id} at ${a.px}px: no size in the list needs it`)
  for (const name of idle) out.push(`  not used   role "${name}": no size in the list has it, so its formula was not checked`)
  out.push(looked(notes))
  out.push(`${count(sizes.length, 'size')}: ${of('follows').length} follow, ${of('differs').length} differ, ${of('accepted').length} accepted, ${of('no rule').length} without a rule`)
  return out.join('\n')
}

// ---- A proposal
/** Formulas to try for one role, the simplest first. With more than one free number to choose, it must explain at least so many `sizes`, or sizes at so many font sizes (`scopes`). */
function candidates(sizes, u) {
  const out = [], whole = (to) => ({ to, way: 'nearest' })
  for (const { px } of sizes) if (Number.isInteger(px / u * 2)) out.push({ part: `${px / u} * u` })
  for (const { px } of sizes) out.push({ part: `${px}`, sizes: 2 })
  for (const [round, scopes] of [['none', 2], [whole(1), 3], [whole(4), 3]]) {
    for (const step of [0.5, 0.25, 0.1, 0.05]) for (let a = step; a <= 4; a = tidy(a + step)) out.push({ part: { formula: `${a} * n`, round }, scopes })
  }
  for (const p of sizes) for (const q of sizes) if (q.n > p.n) {
    const a = tidy((q.px - p.px) / (q.n - p.n)), b = tidy(p.px - a * p.n)
    out.push({ part: `${a} * n ${b < 0 ? '-' : '+'} ${Math.abs(b)}`, scopes: 3 })
  }
  return out
}
/** A rule that explains as many of the sizes as it can, as the text of a rule file would hold it. */
export function propose(sizes) {
  const u = fitUnit(sizes, { tol: TOLERANCE }).q, rule = { unit: `${u}`, round: 'none', roles: {} }, groups = new Map()
  for (const s of sizes) groups.set(s.role, [...(groups.get(s.role) ?? []), s])
  for (const [role, own] of groups) {
    let best = 0
    for (const c of candidates(own, u)) {
      const held = check(readRule(JSON.stringify({ ...rule, roles: { [role]: c.part } })), own).sizes.filter((s) => s.state === 'follows')
      if (held.length <= best || held.length < c.sizes || new Set(held.map((s) => s.n)).size < c.scopes) continue
      best = held.length
      rule.roles[role] = c.part
    }
  }
  return rule
}
const follow = (sizes) => sizes.filter((s) => s.state === 'follows').length

export function reportProposal(file, { sizes }, name, notes) {
  const rule = readRule(JSON.stringify(file)), out = [`PROPOSED, NOT CHECKED ${name}`]
  out.push(`  proposal   unit u: ${file.unit}px`)
  for (const [role, part] of rule.roles) { const own = sizes.filter((s) => s.role === role); out.push(`  proposal   ${role}: ${written(part)} | explains ${follow(own)} of ${count(own.length, 'size')}`) }
  for (const s of sizes) if (s.state !== 'follows') out.push(`  no rule    ${s.id} | ${s.px}px | ${s.role === undefined ? 'it has no role' : s.gives === undefined ? `no formula found for ${s.role}` : `the proposal gives ${s.gives}px`}`)
  out.push(`  to use it, ask which formulas are meant and keep those in ${RULE_FILE}:`, JSON.stringify(file, null, 2))
  out.push(looked(notes))
  out.push(`the proposal explains ${follow(sizes)} of ${count(sizes.length, 'size')}: nothing was checked and nothing was written`)
  return out.join('\n')
}

function main(argv) {
  const file = flag(argv, 'rule') ?? (existsSync(RULE_FILE) ? RULE_FILE : null)
  const json = argv.includes('--json'), given = argv.filter((a) => a !== '--json'), stray = given.find((a) => a.startsWith('--'))
  if (stray) cannot(`unknown option ${stray}`)
  if (given.length !== 1) cannot('give one file with sizes, in the shape of lengths.json')
  const from = (path, read) => { try { return read(readFileSync(path)) } catch (e) { return cannot(`${path}: ${e.message}`) } }
  const sizes = from(given[0], readSizes), { limits, missing } = from(given[0], readNotes)
  const notes = [...limits.map((l) => `${l.id}, which the collector left out: ${l.why}`), ...missing.map((id) => `${id}, which the collector did not find`)], notLooked = [...NEVER, ...notes]
  if (!file) {
    const proposed = propose(sizes), result = check(readRule(JSON.stringify(proposed)), sizes)
    console.log(json ? JSON.stringify({ proposed, explained: follow(result.sizes), sizes: result.sizes, notLooked }, null, 1) : reportProposal(proposed, result, `${given[0]}, no rule file (${RULE_FILE}) in ${process.cwd()}`, notes))
    process.exitCode = 1
    return
  }
  const [rule, result] = from(file, (text) => { const r = readRule(text); return [r, check(r, sizes)] })
  console.log(json ? JSON.stringify({ rule: file, ...result, notLooked }, null, 1) : report(rule, result, `${given[0]} by ${file}`, notes))
  process.exitCode = result.sizes.every((s) => ['follows', 'accepted'].includes(s.state)) ? 0 : 1
}
if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) main(process.argv.slice(2))
