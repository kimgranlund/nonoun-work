// Generated from plugins/brand-design/skills/authoring-voice/scripts/voice.mjs. Do not edit: change that file, then run node plugins/brand-design/skills/authoring-voice/scripts/copy-voice.mjs.
// SHA-256 of the lines below: 302d6ad881c844e91a873bf74e53ad41afca82fa61cbe20613d61bb25b3608c4
// Read a voice.manifest.json and check a text against it, for one named surface. No dependency, and it writes nothing.
// A script finds words, casing, contractions, long sentences and patterns. Everything else is listed for a reader.
import { existsSync, readFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'

export const FILE = 'voice.manifest.json'
export const CASINGS = ['sentence', 'title', 'lower']
// How expressive a headline may be, from least to most.
export const HEADLINES = ['plain', 'descriptive', 'vivid', 'evocative']
// The defaults of an interface checker that a rule card may replace. Accessibility faults are not here: no voice lifts them.
export const REPLACEABLE = ['please', 'article', 'full stop', 'colon', 'case', 'plain word', 'long']

const text = { type: 'string', pattern: '\\S' }
const id = { type: 'string', pattern: '^[a-z][a-z0-9]*(-[a-z0-9]+)*$' }
const texts = { type: 'array', minItems: 1, uniqueItems: true, items: text }
const surfaces = { type: 'array', minItems: 1, uniqueItems: true, items: id }
const list = (items) => ({ type: 'array', items })
const shape = (properties, optional = []) => ({ type: 'object', required: Object.keys(properties).filter((k) => !optional.includes(k)), properties, additionalProperties: false })
const perSurface = (value) => ({ type: 'object', propertyNames: id, additionalProperties: value })
const by = (kind, more = {}) => shape({ by: { const: kind }, ...more })

// The format, as JSON Schema 2020-12. The checks a schema cannot say are in problems().
export const SCHEMA = {
  $schema: 'https://json-schema.org/draft/2020-12/schema',
  title: FILE,
  ...shape({
    format: { const: 1 },
    name: text,
    who: { enum: ['person', 'product'] },
    surfaces: { ...perSurface(shape({ tone: text })), minProperties: 1 },
    casing: perSurface({ enum: CASINGS }),
    contractions: perSurface({ enum: ['use', 'avoid'] }),
    headline: shape({ least: { enum: HEADLINES }, most: { enum: HEADLINES } }),
    rules: list(shape({
      id, rule: text, reason: text, surfaces, do: texts, dont: texts, whyNot: text,
      check: { oneOf: [by('banned', { of: texts }), by('terms', { of: texts }), by('casing'), by('contractions'), by('sentence', { max: { type: 'integer', minimum: 1 } }), by('pattern', { pattern: text }), by('reader', { ask: text })] },
      source: text, replaces: { type: 'array', minItems: 1, uniqueItems: true, items: { enum: REPLACEABLE } },
    }, ['replaces'])),
    terms: list(shape({ write: text, not: { type: 'array', uniqueItems: true, items: text }, meaning: text, surfaces }, ['meaning'])),
    banned: list(shape({ phrase: text, instead: text, surfaces }, ['instead'])),
    examples: list(shape({ surface: id, text, source: text })),
    inferred: list(shape({ field: text, because: text })),
  }, ['headline']),
}

const kind = (v) => (v === null ? 'null' : Array.isArray(v) ? 'array' : Number.isInteger(v) ? 'integer' : typeof v)
const say = (v) => JSON.stringify(v)
// The faults of a value against the parts of JSON Schema used above, each with the field it is in.
export function against(schema, value, field = '') {
  const at = (key) => (typeof key === 'number' ? `${field}[${key}]` : field ? `${field}.${key}` : key), bad = (what) => [{ field: field || FILE, say: what }]
  if ('const' in schema) return value === schema.const ? [] : bad(value === undefined ? 'is missing' : `must be ${say(schema.const)}, not ${say(value)}`)
  if (schema.enum) return schema.enum.includes(value) ? [] : bad(`must be one of ${schema.enum.join(', ')}, not ${say(value)}`)
  if (schema.oneOf) {
    if (kind(value) !== 'object') return bad(`must be an object, not ${kind(value)}`)
    const branch = schema.oneOf.find((s) => s.properties.by.const === value.by)
    return branch ? against(branch, value, field) : [{ field: at('by'), say: `must be one of ${schema.oneOf.map((s) => s.properties.by.const).join(', ')}, not ${say(value.by)}` }]
  }
  if (kind(value) !== schema.type) return bad(`must be ${/^[aio]/.test(schema.type) ? 'an' : 'a'} ${schema.type}, not ${kind(value)}`)
  if (schema.type === 'string') return new RegExp(schema.pattern, 'u').test(value) ? [] : bad(schema === text ? 'is empty' : `${say(value)} is not a name in lower case, such as "no-hype"`)
  if (schema.type === 'integer') return value >= schema.minimum ? [] : bad(`must be ${schema.minimum} or more`)
  if (schema.type === 'array') {
    if (value.length < (schema.minItems ?? 0)) return bad('is empty')
    const twice = schema.uniqueItems ? value.findIndex((v, i) => value.indexOf(v) < i) : -1
    return [...value.flatMap((v, i) => against(schema.items, v, at(i))), ...(twice < 0 ? [] : [{ field: at(twice), say: `repeats ${say(value[twice])}` }])]
  }
  const keys = Object.keys(value), known = schema.properties ?? {}
  return [
    ...(keys.length < (schema.minProperties ?? 0) ? bad('is empty') : []),
    ...(schema.required ?? []).filter((k) => !keys.includes(k)).map((k) => ({ field: at(k), say: 'is missing' })),
    ...keys.flatMap((k) => (Object.hasOwn(known, k) ? against(known[k], value[k], at(k))
      : schema.additionalProperties === false ? [{ field: at(k), say: 'is not a field of this format' }]
        : [...against(schema.propertyNames, k, at(k)), ...against(schema.additionalProperties, value[k], at(k))])),
  ]
}

// Every choice a manifest holds, by the name `inferred` uses for it: "casing.title", "rules.no-hype", "headline".
export const choices = (m) => [
  ...['surfaces', 'casing', 'contractions'].flatMap((k) => Object.keys(m[k]).map((s) => `${k}.${s}`)), ...(m.headline ? ['headline'] : []),
  ...m.rules.map((r) => `rules.${r.id}`), ...m.terms.map((t) => `terms.${t.write}`), ...m.banned.map((b) => `banned.${b.phrase}`),
]

// Every reason to refuse a manifest, each as { field, say }. An empty list means it can be used.
export function problems(m) {
  const found = against(SCHEMA, m)
  if (found.length) return found
  const add = (field, what) => found.push({ field, say: what }), known = (s, field) => { if (!Object.hasOwn(m.surfaces, s)) add(field, `${say(s)} is not one of this voice's surfaces: ${Object.keys(m.surfaces).join(', ')}`) }
  for (const k of ['casing', 'contractions']) for (const s of Object.keys(m[k])) known(s, `${k}.${s}`)
  for (const k of ['rules', 'terms', 'banned']) m[k].forEach((x, i) => x.surfaces.forEach((s, j) => known(s, `${k}[${i}].surfaces[${j}]`)))
  m.examples.forEach((x, i) => known(x.surface, `examples[${i}].surface`))
  for (const [k, key] of [['rules', 'id'], ['terms', 'write'], ['banned', 'phrase']]) m[k].forEach((x, i) => { if (m[k].findIndex((y) => y[key] === x[key]) < i) add(`${k}[${i}].${key}`, `repeats ${say(x[key])}`) })
  if (Object.hasOwn(m.surfaces, 'title') && !m.headline) add('headline', 'is missing, and this voice has titles')
  if (m.headline && HEADLINES.indexOf(m.headline.least) > HEADLINES.indexOf(m.headline.most)) add('headline', `runs from ${m.headline.least} down to ${m.headline.most}`)
  m.rules.forEach(({ check }, i) => {
    const entries = { banned: m.banned.map((b) => b.phrase), terms: m.terms.map((t) => t.write) }[check.by]
    check.of?.forEach((x, j) => { if (!entries.includes(x)) add(`rules[${i}].check.of[${j}]`, `${say(x)} is not listed under ${check.by}`) })
    if (check.by === 'pattern') try { if (new RegExp(check.pattern, 'iu').test('')) add(`rules[${i}].check.pattern`, 'matches an empty text, so it would flag everything') } catch (e) { add(`rules[${i}].check.pattern`, `is not a regular expression: ${e.message}`) }
  })
  const all = choices(m)
  m.inferred.forEach((x, i) => { if (!all.includes(x.field)) add(`inferred[${i}].field`, `${say(x.field)} names no choice in this manifest`) })
  return found
}

export class VoiceError extends Error {}
export function readManifest(path) {
  let m
  try { m = JSON.parse(readFileSync(path, 'utf8')) } catch (e) { throw new VoiceError(`${path}: ${e instanceof SyntaxError ? `is not JSON: ${e.message}` : 'cannot be read'}`) }
  const bad = problems(m)
  if (bad.length) throw new VoiceError(bad.map((x) => `${path}: ${x.field}: ${x.say}`).join('\n'))
  return m
}
// The project's manifest: the nearest one from this folder up to the repository's top. Outside a repository, this folder only.
export function findManifest(from = process.cwd()) {
  const tried = []
  for (let dir = resolve(from); ; dir = dirname(dir)) {
    tried.push(join(dir, FILE))
    if (existsSync(join(dir, '.git'))) return tried.find((p) => existsSync(p)) ?? null
    if (dirname(dir) === dir) return existsSync(tried[0]) ? tried[0] : null
  }
}

// Curly and straight apostrophes match each other, and a phrase may break over a line. Each form must be listed: no stemming.
const fold = (s) => s.replace(/[\u2018\u2019]/g, "'").replace(/\u00A0/g, ' ')
const W = '[\\p{L}\\p{N}]', START = `(?<!${W}|${W}')`, END = `(?!${W}|'(?!s(?!${W}))\\p{L})`
const hits = (t, source) => [...t.matchAll(new RegExp(source, 'giu'))].filter((m) => m[0]).map((m) => ({ at: m.index, end: m.index + m[0].length, found: m[0] }))
const find = (t, phrase) => {
  const p = fold(phrase).trim(), body = p.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&').replace(/\s+/g, '\\s+')
  return hits(t, (/^[\p{L}\p{N}]/u.test(p) ? START : '') + body + (/[\p{L}\p{N}]$/u.test(p) ? END : ''))
}

const SHORT = `${START}(?:\\p{L}+n't|(?:I|you|he|she|it|we|they|who|that|there|here|what|where|how|when)'(?:m|re|ve|ll|d|s)|let's|\\p{L}+'(?:re|ve|ll))${END}`
const FULL = `${START}(?:(?:do|does|did|is|are|was|were|has|have|had|would|should|could|will|can) not|cannot|(?:I am|(?:you|we|they) are|(?:he|she|it) is|(?:I|you|we|they) will)(?=\\s+\\p{L}))${END}`
export const contractionHits = (t, choice) => hits(fold(t), choice === 'avoid' ? SHORT : FULL)

// Title case keeps these small inside a title. Styles differ on the second list, so either form passes.
const SMALL = new Set('a an the and but or nor for of in on to at by as'.split(' ')), EITHER = new Set('from with into over than via per vs'.split(' '))
// The words of a title or a label that break its casing. `free` says whether a word stands outside the product's own terms.
export function casingHits(source, style, free = () => true) {
  const t = fold(source), words = hits(t, "[\\p{L}\\p{N}][\\p{L}\\p{N}']*"), last = words.at(-1)
  const starts = (w) => w.at === 0 || /([.!?:]["')\]]*\s+|\n\s*|^\s+|["(\[\u201C])$/u.test(t.slice(Math.max(0, w.at - 20), w.at)), capital = (w) => /^\p{Lu}/u.test(w.found), odd = (w) => /^\p{Ll}+\p{Lu}/u.test(w.found)
  if (style === 'lower') return words.filter((w) => free(w) && /\p{Lu}/u.test(w.found) && !/^(I('.*)?|[\p{Lu}\p{N}]{2,}s?)$/u.test(w.found) && !odd(w))
  if (style === 'title') return words.filter((w) => free(w) && /^\p{L}/u.test(w.found) && !odd(w) && (w === last || starts(w) ? !capital(w) : t[w.at - 1] !== '-' && !EITHER.has(w.found.toLowerCase()) && SMALL.has(w.found.toLowerCase()) === capital(w)))
  if (t === t.toUpperCase() && words.some((w) => free(w) && /^\p{Lu}{6,}$/u.test(w.found))) return words.filter(free)
  return words.filter((w, i) => free(w) && (i === 0 ? /^\p{Ll}/u.test(w.found) && !odd(w) : !starts(w) && /^\p{Lu}\p{Ll}/u.test(w.found)))
}

// A sentence ends at . ! or ? and a space, at a blank line, or before a list item. A single line break is only a wrap.
const BREAK = /(?<=(?<!\b(?:e\.g|i\.e|vs|etc|approx|Dr|Mr|Ms))[.!?]["')\]\u201D]*)\s+|\n\s*\n|(?<=^#{1,6} .*)\n|\n(?=\s*(?:[-*+>|]|\d+[.)])\s)/gmu
const longSentences = (t, max) => {
  const out = [], cut = (at, end) => { const s = t.slice(at, end), n = s.split(/\s+/).filter((w) => /[\p{L}\p{N}]/u.test(w)).length; if (n > max) out.push({ at, end, found: `${s.trim().split(/\s+/).slice(0, 5).join(' ')} ...`, n }) }
  let from = 0
  for (const m of t.matchAll(BREAK)) { cut(from, m.index); from = m.index + m[0].length }
  cut(from, t.length)
  return out
}

// The faults of a text on one surface, in reading order: { by, rules, found, at, say, write }. Only what names that surface
// is used. `rules` holds the cards that explain the fault, and `inferred` says that nobody confirmed the choice behind it.
// A product's own term is never a fault of the voice. Spelled as the manifest spells it, its casing stands anywhere, also at
// the start of a line. In any other casing it is judged as ordinary text.
export function checkText(m, surface, source) {
  if (!Object.hasOwn(m.surfaces, surface)) throw new VoiceError(`${say(surface)} is not one of this voice's surfaces: ${Object.keys(m.surfaces).join(', ')}`)
  const here = (x) => x.surfaces.includes(surface), t = fold(source), cards = m.rules.filter(here), terms = m.terms.filter(here), out = [], open = new Set(m.inferred.map((x) => x.field))
  const flat = (s) => fold(s).trim().replace(/\s+/g, ' '), alike = (a, b) => flat(a).toLowerCase() === flat(b).toLowerCase()
  const names = terms.flatMap((x) => find(t, x.write).map((h) => ({ ...h, exact: flat(h.found) === flat(x.write) })))
  const free = (h) => !names.some((n) => n.at <= h.at && h.end <= n.end), cased = (h) => !names.some((n) => n.exact && n.at <= h.at && h.end <= n.end)
  const add = (kind, key, h, what, write) => {
    const rules = cards.filter((r) => r.check.by === kind && (r.check.of?.includes(key) ?? true)).map((r) => r.id)
    out.push({ by: kind, rules, found: h.found, at: h.at, say: what, inferred: open.has(`${kind}.${key}`) || (rules.length > 0 && rules.every((r) => open.has(`rules.${r}`))), ...(write && { write }) })
  }
  for (const x of terms) {
    for (const v of x.not) if (!alike(v, x.write)) for (const h of find(t, v).filter(free)) add('terms', x.write, h, `write "${x.write}"`, x.write)
    // Its own words in another casing: a fault when the term has capitals to lose, or lists another casing under `not`.
    if (/\p{Lu}/u.test(x.write) || x.not.some((v) => alike(v, x.write))) for (const h of find(t, x.write).filter(cased)) add('terms', x.write, h, `write "${x.write}"`, x.write)
  }
  for (const x of m.banned.filter(here)) for (const h of find(t, x.phrase).filter(free)) add('banned', x.phrase, h, x.instead ? `write "${x.instead}"` : 'this voice never says it', x.instead)
  if (m.casing[surface]) { const [first, ...more] = casingHits(t, m.casing[surface], cased); if (first) add('casing', surface, { ...first, found: [first, ...more].map((w) => w.found).join(', ') }, `use ${m.casing[surface]} case, or list a name under terms`) }
  if (m.contractions[surface]) for (const h of contractionHits(t, m.contractions[surface]).filter(free)) add('contractions', surface, h, m.contractions[surface] === 'avoid' ? 'write it in full' : 'use the contraction')
  for (const { id: card, rule, check } of cards) {
    const own = check.by === 'sentence' ? longSentences(t, check.max).map((h) => [h, `a sentence holds ${h.n} words, over ${check.max}`]) : check.by === 'pattern' ? hits(t, check.pattern).filter(free).map((h) => [h, rule]) : []
    for (const [h, what] of own) out.push({ by: check.by, rules: [card], found: h.found, at: h.at, say: what, inferred: open.has(`rules.${card}`) })
  }
  return out.sort((a, b) => a.at - b.at)
}

// What no script can judge on this surface, as questions for a person.
export const forReader = (m, surface) => [
  { rule: 'tone', ask: `Does it read like this: ${m.surfaces[surface].tone}` },
  ...(surface === 'title' ? [{ rule: 'headline', ask: m.headline.least === m.headline.most ? `Is it ${m.headline.least}?` : `Is it at least ${m.headline.least} and at most ${m.headline.most}?` }] : []),
  ...m.rules.filter((r) => r.check.by === 'reader' && r.surfaces.includes(surface)).map((r) => ({ rule: r.id, ask: r.check.ask })),
]
