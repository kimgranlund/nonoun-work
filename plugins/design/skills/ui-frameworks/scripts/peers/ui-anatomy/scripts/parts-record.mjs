// Generated copy of plugins/design/skills/ui-anatomy/scripts/parts-record.mjs. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
// A parts record: is it well formed, what differs between two of them, what differs between one and a page, and a first
// one from a page. No browser here: the facts about a page come from page-parts.mjs. The format: references/parts-record.md.
import { readFileSync } from 'node:fs'

const SCHEMA = JSON.parse(readFileSync(new URL('../references/parts-record.schema.json', import.meta.url), 'utf8'))
const OPEN = '?'
const list = (names) => (names ?? '').split(' ').filter((name) => name && name !== OPEN)
const isDrawn = (part) => part.element.startsWith('::')
const typeOf = (value) => value === null ? 'null' : Array.isArray(value) ? 'array' : typeof value

/** The keywords the schema uses, and no others. Every object in it says additionalProperties. */
function validate(value, schema, at) {
  if (schema.$ref) return validate(value, SCHEMA.$defs[schema.$ref.split('/').pop()], at)
  if (schema.type && ![schema.type].flat().includes(typeOf(value))) return [`${at} is ${typeOf(value)}, not ${[schema.type].flat().join(' or ')}`]
  if (schema.enum && !schema.enum.includes(value)) return [`${at} is ${JSON.stringify(value)}, not one of ${schema.enum.join(', ')}`]
  // a null that the type allows reads as "null" here, and every pattern of the format lets that pass
  if (schema.pattern && !new RegExp(schema.pattern).test(value)) return [`${at} is "${value}", which does not match ${schema.pattern}`]
  if (schema.type !== 'object') return []
  const wrong = (schema.required ?? []).filter((key) => !Object.hasOwn(value, key)).map((key) => `${at} has no "${key}"`)
  for (const [key, item] of Object.entries(value)) {
    if (schema.propertyNames) wrong.push(...validate(key, schema.propertyNames, `the name "${key}" in ${at}`))
    const inner = schema.properties?.[key] ?? schema.additionalProperties
    if (inner === false) wrong.push(`${at} has the unknown field "${key}"`)
    else wrong.push(...validate(item, inner, `${at}.${key}`))
  }
  return wrong
}

/** What is wrong with the record itself, as a list of sentences. */
export function problems(record) {
  const wrong = validate(record, SCHEMA, 'the record')
  if (wrong.length) return wrong // the rules below read fields the schema has just refused
  const { parts, states = {} } = record
  const known = (at, names) => { for (const name of names) if (!Object.hasOwn(parts, name)) wrong.push(`${at} names "${name}", which is no part of the record`) }
  const state = (at, when) => { if (when && when !== OPEN && !Object.hasOwn(states, when)) wrong.push(`${at} names "${when}", which is no state of the record`) }
  for (const target of ['focus', 'label', 'form']) known(target, list(record[target]))
  for (const [name, { part }] of Object.entries(states)) known(`states.${name}`, [part])
  for (const [name, part] of Object.entries(parts)) {
    known(`${name}.in`, list(part.in))
    if (part.at?.startsWith('after ')) known(`${name}.at`, [part.at.slice(6)])
    state(`${name}.when`, part.when)
    for (const [relation, { to, when }] of Object.entries(part.relations ?? {})) { known(`${name}.${relation}`, [to]); state(`${name}.${relation}`, when) }
    if (name === 'root') for (const field of ['in', 'at', 'region', 'count', 'when', 'lazy', 'tree']) if (field in part) wrong.push(`root has "${field}": the root is where the component starts, on every page`)
    if (part.lazy && part.owner === 'page') wrong.push(`${name} is lazy and owned by the page: only a component makes a part when it is first needed`)
    if (!isDrawn(part)) continue
    for (const field of ['at', 'region', 'tree', 'attrs', 'relations']) if (field in part) wrong.push(`${name} has "${field}": a pseudo-element has none`)
    if (part.role !== null || part.name !== 'none' || part.content !== 'none') wrong.push(`${name} is a pseudo-element: its role is null, its name and content are "none"`)
  }
  return wrong
}

/** Every value still marked "?", as "part.field". */
export function openValues(record) {
  const found = []
  const walk = (value, at) => { for (const [key, item] of Object.entries(value ?? {})) item === OPEN ? found.push([...at, key].join('.')) : typeof item === 'object' && walk(item, [...at, key]) }
  walk({ focus: record.focus, label: record.label, form: record.form }, [])
  walk(record.parts, [])
  return found
}

// ---- a project's own names ----
const MAP = {
  type: 'object', additionalProperties: false,
  properties: {
    root: { type: 'string' },
    parts: { type: 'object', additionalProperties: { type: 'object', additionalProperties: false, properties: { name: { type: 'string' }, selector: { type: 'string' } } } },
  },
}
/** What is wrong with a map; `record` when its parts must be those of a record. */
export function mapProblems(map, record) {
  const wrong = validate(map, MAP, 'the map')
  if (!wrong.length && record) for (const name of Object.keys(map.parts ?? {})) if (!Object.hasOwn(record.parts, name)) wrong.push(`the map names "${name}", which is no part of the record`)
  return wrong
}

/** Where each of these parts is on the page: the selector of the map, else data-part with the project's name for it. */
export function selectorsFor(names, map = {}) {
  const at = (name) => map.parts?.[name]?.selector ?? `[data-part=${JSON.stringify(map.parts?.[name]?.name ?? name)}]`
  return { ...Object.fromEntries(names.map((name) => [name, at(name)])), root: map.root ?? at('root') }
}
export const partsOnPage = (record) => Object.keys(record.parts).filter((name) => !isDrawn(record.parts[name]))

/** The record with the names of the map's parts instead of the project's own. */
export function renamed(record, map = {}) {
  const names = new Map(Object.entries(map.parts ?? {}).map(([ours, { name }]) => [name, ours]))
  const one = (name) => names.get(name) ?? name
  const each = (value) => value?.split(' ').map(one).join(' ')
  const change = (object, how) => object && Object.fromEntries(Object.entries(object).map(how))
  return {
    ...record,
    focus: record.focus && each(record.focus), label: record.label && each(record.label), form: record.form && each(record.form),
    states: change(record.states, ([name, state]) => [name, { ...state, part: one(state.part) }]),
    parts: change(record.parts, ([name, part]) => [one(name), {
      ...part, in: each(part.in), at: each(part.at),
      relations: change(part.relations, ([relation, to]) => [relation, { ...to, to: one(to.to) }]),
    }]),
  }
}

// ---- two records ----
const FIELDS = ['in', 'at', 'region', 'count', 'when', 'lazy', 'tree', 'element', 'owner', 'role', 'name', 'content']
/** A record's part as one flat list of comparable values. */
function flat(part) {
  const sorted = (names) => names?.split(' ').sort().join(' ')
  const out = Object.fromEntries(FIELDS.map((field) => [field, part[field]]))
  Object.assign(out, { in: sorted(part.in), element: sorted(part.element), count: part.count ?? '1', lazy: part.lazy ?? false })
  for (const [name, { value, owner }] of Object.entries(part.attrs ?? {})) Object.assign(out, { [`attrs.${name}`]: value ?? 'any value', [`attrs.${name}.owner`]: owner ?? part.owner })
  for (const [name, { to, when }] of Object.entries(part.relations ?? {})) Object.assign(out, { [name]: to, [`${name}.when`]: when })
  return out
}
const ownerOf = (part, field) => (field.startsWith('attrs.') && part.attrs?.[field.split('.')[1]]?.owner) || part.owner

/**
 * What differs between two records: parts that only one has, then fields, in the order of the first record. A value that is
 * open on either side is no difference. Each: { part, owner, field, first, second }.
 */
export function compareRecords(first, second) {
  const found = []
  const add = (part, owner, field, a, b) => { if (a !== b && a !== OPEN && b !== OPEN) found.push({ part, owner, field, first: a, second: b }) }
  for (const [name, part] of Object.entries(first.parts)) if (!second.parts[name]) add(name, part.owner, 'part', 'there', 'missing')
  for (const [name, part] of Object.entries(second.parts)) if (!first.parts[name]) add(name, part.owner, 'part', 'missing', 'there')
  for (const [name, part] of Object.entries(first.parts)) {
    if (!second.parts[name]) continue
    const a = flat(part), b = flat(second.parts[name])
    for (const field of new Set([...Object.keys(a), ...Object.keys(b)])) add(name, ownerOf(field in a ? part : second.parts[name], field), field, a[field], b[field])
  }
  const sorted = (names) => names && names.split(' ').sort().join(' ')
  const about = (name) => first.parts[name] ? [name, first.parts[name].owner] : ['root', first.parts.root.owner]
  for (const target of ['focus', 'label', 'form']) add(...about(list(first[target])[0]), target, sorted(first[target]), sorted(second[target]))
  add(...about('root'), 'tabStops', first.tabStops, second.tabStops)
  for (const name of new Set([...Object.keys(first.states ?? {}), ...Object.keys(second.states ?? {})])) {
    const a = first.states?.[name], b = second.states?.[name]
    for (const field of ['part', 'source']) add(...about(a?.part), `states.${name}.${field}`, a?.[field], b?.[field])
  }
  return found
}

// ---- a record and a page ----
const LEVELS = ['none', 'text', 'static', 'any']
const range = (text) => { const [min, max = min] = text.split('..'); return [Number(min), max === '' ? Infinity : Number(max)] }
const within = (n, text) => { const [min, max] = range(text); return n >= min && n <= max }

/** What differs in one instance of the component: first which parts are there and where, then what each carries. */
function compareRoot(record, seen) {
  const place = [], carry = []
  const holds = (when) => !when || seen.states[when]
  const of = (name) => seen.parts.filter((el) => el.names.includes(name))
  const add = (into, part, field, el, is, expected) => into.push({ part, owner: ownerOf(record.parts[part], field), field, element: el.path, is, expected })
  const said = (names) => names.join(' or ')
  for (const [name, part] of Object.entries(record.parts)) {
    const found = of(name), parents = list(part.in)
    const inside = (el) => seen.parts[el.parent]?.names ?? []
    for (const el of found) if (parents.length && !inside(el).some((n) => parents.includes(n))) add(place, name, 'in', el, `inside ${inside(el).join(' and ')}`, `inside ${said(parents)}`)
    const count = part.count ?? '1', decided = count !== OPEN && part.when !== OPEN
    const wanted = holds(part.when) ? count : '0'
    for (const holder of parents.length ? parents.flatMap(of) : of('root')) {
      const n = isDrawn(part) ? Number(holder.pseudo[part.element]) : found.filter((el) => !parents.length || seen.parts[el.parent] === holder).length
      if (decided && !within(n, wanted) && !(part.lazy && n === 0)) add(place, name, 'count', holder, `${n === 0 ? 'missing' : `${n} there`}`, `${wanted}${part.when ? ` ${holds(part.when) ? 'while' : 'while not'} ${part.when}` : ''}`)
    }
    for (const el of found) {
      // Logical order is the same in RTL. An absent optional predecessor must not
      // hide a main part that has moved past the end region.
      if (part.region) {
        const order = ['start', 'main', 'end']
        const later = el.before.flat().find((key) => order.indexOf(record.parts[key]?.region) > order.indexOf(part.region))
        if (later) add(place, name, 'region', el, `after ${later}`, `in ${part.region} before ${record.parts[later].region}`)
      }
      const edge = (side, at) => side.every((names) => names.some((n) => record.parts[n].at === at))
      if (part.at === 'start' && !edge(el.before, 'start')) add(place, name, 'at', el, 'something comes before it', 'at the start')
      if (part.at === 'end' && !edge(el.behind, 'end')) add(place, name, 'at', el, 'something comes after it', 'at the end')
      const previous = part.at?.startsWith('after ') && part.at.slice(6)
      if (previous && of(previous).some((other) => other.parent === el.parent && seen.parts.indexOf(other) > seen.parts.indexOf(el))) add(place, name, 'at', el, `before ${previous}`, part.at)
      if (part.tree && el.tree !== part.tree) add(place, name, 'tree', el, el.tree, part.tree)

      if (part.element !== '*' && !part.element.split(' ').includes(el.tag)) add(carry, name, 'element', el, el.tag, said(part.element.split(' ')))
      if (part.role !== OPEN && el.role !== part.role) add(carry, name, 'role', el, el.role ?? 'none given', part.role ?? 'none given')
      if (part.name === 'any' ? el.name === 'none' : part.name !== OPEN && el.name !== part.name) add(carry, name, 'name', el, `named by ${el.name}`, `named by ${part.name}`)
      if (part.content !== OPEN && LEVELS.indexOf(el.content) > LEVELS.indexOf(part.content)) add(carry, name, 'content', el, `holds ${el.what}`, { none: 'nothing but parts', text: 'text and parts', static: 'nothing to operate but parts' }[part.content])
      for (const [attribute, { value }] of Object.entries(part.attrs ?? {})) {
        const is = el.attrs[attribute]
        if (is === undefined || (value !== undefined && is !== value)) add(carry, name, `attrs.${attribute}`, el, is === undefined ? 'missing' : `"${is}"`, value === undefined ? 'any value' : `"${value}"`)
      }
      for (const [relation, { to, when }] of Object.entries(part.relations ?? {})) {
        const is = el.relations[relation]
        if (when === OPEN || !holds(when)) continue
        if (!is) add(carry, name, relation, el, 'missing', `to ${to}`)
        else if (is.missing.length) add(carry, name, relation, el, `names ${is.missing.map((id) => `"${id}"`).join(', ')}, which does not exist`, `to ${to}`)
        else if (!is.to.some((names) => names.includes(to))) add(carry, name, relation, el, `to ${is.to.map((names) => names.join(' and ') || 'something that is no part').join(', ') || 'nothing'}`, `to ${to}`)
      }
    }
  }

  // The component as a whole: focus, label, form value.
  const target = (field, can, cannot, does, doing) => {
    if (record[field] === OPEN) return
    const names = list(record[field])
    for (const name of names) for (const el of of(name)) if (!el[can]) add(carry, name, field, el, cannot, `${field} on ${name}`)
    if (does) for (const el of seen.parts) if (el[does] && !el.names.some((n) => names.includes(n))) add(carry, el.names[0], field, el, doing, names.length ? `${field} on ${said(names)}` : `no part for ${field}`)
  }
  target('focus', 'focusable', 'cannot take focus', record.focus === null && 'stop', 'is a tab stop')
  target('label', 'labelable', 'cannot be labelled', 'labelled', 'a label points to it')
  target('form', 'field', 'cannot submit a value', 'sends', 'submits a value')
  if (record.tabStops && !within(seen.stops, record.tabStops)) add(carry, 'root', 'tabStops', of('root')[0], `${seen.stops} tab stops`, record.tabStops)
  return [...place, ...carry]
}

/**
 * Compares a record with looks at a page: [{ state, roots: [facts] }]. Returns { differences, failures, unseen }: the
 * first difference is the first differing part; a failure is a state of the record that held in no look; unseen are parts
 * that may be missing and were, so nothing was checked on them.
 */
export function comparePage(record, looks) {
  const differences = new Map()
  for (const { state, roots } of looks) for (const seen of roots) for (const found of compareRoot(record, seen)) {
    const key = JSON.stringify([found.part, found.field, found.element, found.is, found.expected])
    if (!differences.has(key)) differences.set(key, { ...found, states: [] })
    differences.get(key).states.push(state)
  }
  const all = looks.flatMap(({ roots }) => roots)
  const failures = Object.keys(record.states ?? {}).filter((name) => !all.some((seen) => seen.states[name])).map((name) => `state ${name}: "${record.states[name].source}" on ${record.states[name].part} held in no look; open it with --states`)
  const found = [...differences.values()], missing = (name) => found.some(({ part, field }) => part === name && field === 'count')
  const unseen = all.length ? partsOnPage(record).filter((name) => !missing(name) && !all.some((seen) => seen.parts.some((el) => el.names.includes(name)))) : []
  return { differences: found, failures, unseen }
}

/** A first record from looks at a page. What the page cannot say is "?": owner, content, count, when, and answers that vary. */
export function draft(looks) {
  const roots = looks.flatMap((look) => look.roots), all = roots.flatMap((seen) => seen.parts.map((el) => ({ ...el, inside: seen.parts[el.parent]?.names[0] })))
  const uniq = (values) => [...new Set(values)]
  const agreed = (values) => uniq(values).length === 1 ? values[0] : OPEN
  const names = uniq(all.flatMap((el) => el.names)), parts = {}
  for (const name of names) {
    const found = all.filter((el) => el.names.includes(name))
    const part = parts[name] = {}
    if (name !== 'root') {
      Object.assign(part, { in: uniq(found.map((el) => el.inside)).join(' '), count: OPEN })
      if (!roots.every((seen) => seen.parts.some((el) => el.names.includes(name)))) part.when = OPEN
      if (found.every((el) => el.tree === 'shadow')) part.tree = 'shadow'
    }
    Object.assign(part, { element: uniq(found.map((el) => el.tag)).join(' '), owner: OPEN, role: agreed(found.map((el) => el.role)), name: agreed(found.map((el) => el.name)), content: OPEN })
    const relations = {}
    for (const relation of uniq(found.flatMap((el) => Object.keys(el.relations)))) {
      const to = uniq(found.flatMap((el) => el.relations[relation]?.to.map((names) => names[0]) ?? []))
      if (to.length !== 1 || !to[0]) continue // to nothing, to no part, or to several: not one relation of the component
      relations[relation] = { to: to[0], ...!found.every((el) => el.relations[relation]?.to.length) && { when: OPEN } }
    }
    if (Object.keys(relations).length) part.relations = relations
  }
  /** the parts that do it; none if no part could; else open */
  const target = (does, can) => uniq(all.filter((el) => el[does]).map((el) => el.names[0])).join(' ') || (all.some((el) => el[can]) ? OPEN : null)
  const stops = roots.map((seen) => seen.stops), min = Math.min(...stops), max = Math.max(...stops)
  return { focus: target('stop', 'focusable'), label: target('labelled', 'labelable'), form: target('sends', 'field'), tabStops: min === max ? `${min}` : `${min}..${max}`, parts }
}
