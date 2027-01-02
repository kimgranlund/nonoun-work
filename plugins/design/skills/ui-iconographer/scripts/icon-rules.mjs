import './node-version.mjs'
import {readFileSync} from 'node:fs'
import {isDeepStrictEqual} from 'node:util'

const {$defs, properties} = JSON.parse(readFileSync(new URL('../references/icon-constraints.schema.json', import.meta.url)))
export const schema = {
  version: properties.iconography.properties.version.const,
  fields: Object.fromEntries($defs.field.oneOf.map(row => [row.const, row['x-type']])),
  order: ['family', 'style', 'category', 'role', 'icon', 'size', 'state', 'exception'],
  statuses: $defs.rule.properties.status.enum
}
const record = x => x !== null && typeof x === 'object' && !Array.isArray(x)
const label = x => typeof x === 'string' && !!x.trim()
const names = obj => Object.keys(obj).sort()
const matches = (scope, query) => names(scope).every(k => scope[k] === query[k])
const base = 'iconography.'

function checkScope(scope, path, fail) {
  if (!record(scope)) return fail('scope', path)
  let rank = 0
  for (const key of names(scope)) {
    const level = key === 'master' ? 'size' : key
    if (!Object.hasOwn($defs.scope.properties, key) || !(key === 'size'
      ? Number.isFinite(scope.size) && scope.size > 0 : label(scope[key]))) fail('scope', path + '.' + key)
    rank = Math.max(rank, schema.order.indexOf(level))
  }
  return rank
}

function checkValue(type, token, rule, path, fail) {
  const {value, unit, tokenPath} = token
  if (unit !== type.unit) return fail('unit', tokenPath + '.unit')
  const valid = x => type.enum ? type.enum.includes(x) : Number.isFinite(x) &&
    !(x < type.min || x <= type.exclusiveMin) && (!type.integer || Number.isInteger(x))
  const vector = type.list || type.length
  if (vector ? !Array.isArray(value) || (type.length && value.length !== type.length) : Array.isArray(value))
    return fail('shape', tokenPath + '.value')
  const values = vector ? value : [value]
  values.forEach((x, i) => {
    if (!valid(x) || (type.positiveSize && i >= 2 && x <= 0))
      fail('range', tokenPath + '.value' + (vector ? '[' + i + ']' : ''))
  })
  const {range, choices, tolerance} = rule
  if ('range' in rule && (type.enum || !Array.isArray(range) || range.length !== 2 ||
    !range.every(valid) || range[0] > range[1] || values.some(x => x < range[0] || x > range[1])))
    fail('range', path + '.range')
  if ('choices' in rule && ('range' in rule || !Array.isArray(choices) || !choices.every(valid) ||
    choices.length !== new Set(choices).size || values.some(x => !choices.includes(x))))
    fail('choices', path + '.choices')
  if ('tolerance' in rule && (type.enum || !Number.isFinite(tolerance) || tolerance < 0))
    fail('tolerance', path + '.tolerance')
}

function compile(family) {
  const diagnostics = [], rows = []
  const fail = (code, path) => { diagnostics.push({code, path}) }
  if (!record(family) || family.schema !== 1) fail('schema', 'schema')
  if (diagnostics.length || !Object.hasOwn(family, 'iconography')) return {diagnostics, rows}
  const ext = family.iconography
  if (ext?.version !== schema.version) {
    fail('version', base + 'version')
    return {diagnostics, rows}
  }
  const {tokens, rules, categories = {}} = ext
  if (!label(family.revision)) fail('missing', 'revision')
  for (const k of ['source', 'author']) if (!label(ext[k])) fail('missing', base + k)
  for (const k of ['tokens', 'rules', 'categories']) if (k !== 'categories' || k in ext) {
    if (!record(ext[k])) fail('map', base + k)
    else for (const id of names(ext[k])) if (!label(id) || (k === 'categories' && !label(categories[id])))
      fail('name', base + k + '.' + id)
  }
  if (diagnostics.length) return {diagnostics, rows}

  const resolved = new Map(), active = new Set()
  function read(id, path) {
    if (!label(id) || !Object.hasOwn(tokens, id)) return fail('dangling', path)
    if (active.has(id)) return fail('cycle', path)
    if (resolved.has(id)) return resolved.get(id)
    const token = tokens[id], p = base + 'tokens.' + id
    let out
    if (!record(token) || ('value' in token) === ('ref' in token) || ('ref' in token && 'unit' in token))
      fail('token', p)
    else if ('ref' in token) {
      active.add(id)
      out = read(token.ref, p + '.ref')
      active.delete(id)
    } else {
      const {unit, value} = token
      const numbers = Array.isArray(value) && value.length && value.every(Number.isFinite)
      if (!['source', 'keyword', 'deg', 'decimals'].includes(unit)) fail('unit', p + '.unit')
      else if (!(unit === 'keyword' ? label(value) : unit === 'decimals' ? Number.isInteger(value) && value >= 0
        : numbers || (unit === 'source' && Number.isFinite(value)))) fail('value', p + '.value')
      else out = {value, unit, tokenPath: p}
    }
    resolved.set(id, out)
    return out
  }
  for (const id of names(tokens)) read(id, base + 'tokens')
  for (const id of names(rules)) {
    const r = rules[id], path = base + 'rules.' + id
    if (!record(r)) {
      fail('rule', path)
      continue
    }
    const {field, scope, status, exception, enforcement, range, choices, tolerance} = r
    const token = read(r.ref, path + '.ref')
    if (!label(field) || !Object.hasOwn(schema.fields, field)) fail('field', path + '.field')
    else if (token) checkValue(schema.fields[field], token, r, path, fail)
    if (!schema.statuses.includes(status)) fail('status', path + '.status')
    if (!$defs.rule.properties.enforcement.enum.includes(enforcement)) fail('enforcement', path + '.enforcement')
    for (const k of ['reason', 'evidence']) if (!label(r[k])) fail('missing', path + '.' + k)
    for (const k of ['source', 'author']) if (k in r && !label(r[k])) fail('missing', path + '.' + k)
    let rank = checkScope(scope, path + '.scope', fail)
    if (!record(scope)) continue
    if (Object.hasOwn(categories, scope.icon) && scope.category && categories[scope.icon] !== scope.category)
      fail('category', path + '.scope.category')
    if ('exception' in r) {
      rank = schema.order.length - 1
      for (const k of ['owner', 'review', 'proof']) if (!label(exception?.[k])) fail('missing', path + '.exception.' + k)
      const parent = exception?.parent
      if (!label(parent) || !Object.hasOwn(rules, parent)) fail('parent', path + '.exception.parent')
      else {
        const p = rules[parent]
        if (!scope.icon || !record(p) || p.exception || p.field !== field || p.status !== 'approved' ||
          !record(p.scope) || !matches(p.scope, {category: categories[scope.icon], ...scope}))
          fail('stale', path + '.exception.parent')
      }
    }
    rows.push({id, field, scope, rank, level: schema.order[rank], status, exception,
      source: r.source ?? ext.source, path, author: r.author ?? ext.author, revision: family.revision,
      evidence: r.evidence, reason: r.reason, ref: r.ref, enforcement, range, choices, tolerance, ...token})
  }
  return {diagnostics, rows}
}

export const validate = family => compile(family).diagnostics

// Two records may have different evidence for exactly the same constraint.
function constraint(row) {
  if (!row) return
  const {value, enforcement, range, choices, tolerance} = row
  return {value, enforcement, range, choices: choices?.slice().sort(), tolerance}
}

export function resolve(family, request) {
  const {diagnostics, rows} = compile(family)
  const values = {}, trace = []
  const result = {values, trace, diagnostics}
  if (diagnostics.length || !family.iconography) return result
  checkScope(request, 'request', (code, path) => diagnostics.push({code, path}))
  if (diagnostics.length) return result
  const categories = family.iconography.categories ?? {}
  const category = Object.hasOwn(categories, request.icon) ? categories[request.icon] : undefined
  if (category && 'category' in request && request.category !== category) {
    diagnostics.push({code:'category', path:'request.category'})
    return result
  }
  const query = {category, ...request}
  for (const field of names(schema.fields)) {
    const candidates = rows.filter(r => r.field === field && matches(r.scope, query))
    const approved = candidates.filter(r => r.status === 'approved')
    const top = Math.max(...approved.map(r => r.rank))
    const best = approved.filter(r => r.rank === top)
    const conflict = best.some(r => !isDeepStrictEqual(constraint(r), constraint(best[0])))
    if (conflict) diagnostics.push({code: 'conflict', field, paths: best.map(r => r.path), referenceRow: family.referenceRow})
    else if (best.length) values[field] = best[0].value
    for (const r of candidates) trace.push({...r, outcome: r.status !== 'approved'
      ? 'ignored' : r.rank < top ? 'lower precedence' : conflict ? 'unresolved' : 'applied'})
  }
  return result
}

// Review prompts only. Repeated observations never participate.
export function recurring(family) {
  const {diagnostics, rows} = compile(family)
  const groups = new Map()
  if (!diagnostics.length) for (const row of rows) {
    if (!row.exception || row.status !== 'approved') continue
    const {parent} = row.exception
    const group = groups.get(parent) ?? {parent, icons: new Set(), paths: []}
    group.icons.add(row.scope.icon)
    group.paths.push(row.path)
    groups.set(parent, group)
  }
  const suggestions = [...groups.values()].filter(g => g.icons.size > 1)
    .map(({parent, paths}) => ({parent, paths, status: 'proposed'}))
  return {suggestions, diagnostics}
}

export function compare(before, after, requests) {
  return requests.flatMap(request => {
    const a = resolve(before, request), b = resolve(after, request)
    if (a.diagnostics.length || b.diagnostics.length)
      return [{request, diagnostics: {before: a.diagnostics, after: b.diagnostics}}]
    const effective = (result, field) => constraint(result.trace.find(r => r.field === field && r.outcome === 'applied'))
    const changes = []
    for (const field of names(schema.fields)) {
      const left = effective(a, field), right = effective(b, field)
      if (isDeepStrictEqual(left, right)) continue
      const change = {field, before: left?.value, after: right?.value}
      if (isDeepStrictEqual(change.before, change.after)) change.constraints = {before: left, after: right}
      changes.push(change)
    }
    return changes.length ? [{request, changes}] : []
  })
}
