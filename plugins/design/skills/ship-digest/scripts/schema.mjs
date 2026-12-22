// Generated copy of plugins/design/skills/fill-worksheet/scripts/schema.mjs. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
// A small JSON Schema validator for the two schemas in ../schemas, with no dependencies.
// It implements only the keywords those schemas use and throws on any other, so a schema keyword it does not know
// can never pass silently: type, enum, const, required, properties, additionalProperties, items, minItems, maxItems,
// uniqueItems, minLength, maxLength, pattern, minimum, oneOf and $ref (to #/$defs/<name>). Annotations are skipped.
//
//   import { validate } from './schema.mjs'
//   validate(schema, value) -> [] when valid, else a list of "path: problem" strings
const ANNOTATIONS = new Set(['$schema', '$id', '$defs', '$comment', 'title', 'description', 'examples'])
const KNOWN = new Set(['type', 'enum', 'const', 'required', 'properties', 'additionalProperties', 'items', 'minItems',
  'maxItems', 'uniqueItems', 'minLength', 'maxLength', 'pattern', 'minimum', 'oneOf', '$ref'])

const typeOf = (v) => (v === null ? 'null' : Array.isArray(v) ? 'array' : typeof v)
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b)
const isType = (v, t) => (t === 'integer' ? Number.isInteger(v) : t === 'number' ? typeof v === 'number' && Number.isFinite(v) : typeOf(v) === t)

export function validate(schema, value) {
  const errors = []
  walk(schema, value, '$', schema, errors)
  return errors
}

function walk(s, v, at, top, errors) {
  if (s === true) return
  if (s === false) { errors.push(`${at}: not allowed`); return }
  for (const k of Object.keys(s)) if (!KNOWN.has(k) && !ANNOTATIONS.has(k)) throw new Error(`schema.mjs does not implement the keyword ${k} (at ${at})`)
  if (s.$ref) {
    const m = /^#\/\$defs\/([^/]+)$/.exec(s.$ref)
    if (!m || !top.$defs || !(m[1] in top.$defs)) throw new Error(`schema.mjs cannot resolve $ref ${s.$ref}`)
    walk(top.$defs[m[1]], v, at, top, errors)
  }
  if (s.type) {
    const types = [].concat(s.type)
    if (!types.some((t) => isType(v, t))) { errors.push(`${at}: expected ${types.join(' or ')}, got ${typeOf(v)}`); return }
  }
  if ('const' in s && !same(s.const, v)) errors.push(`${at}: must be ${JSON.stringify(s.const)}`)
  if (s.enum && !s.enum.some((e) => same(e, v))) errors.push(`${at}: must be one of ${s.enum.map((e) => JSON.stringify(e)).join(', ')}`)
  if (typeof v === 'string') {
    const n = [...v].length
    if (s.minLength != null && n < s.minLength) errors.push(`${at}: shorter than ${s.minLength}`)
    if (s.maxLength != null && n > s.maxLength) errors.push(`${at}: longer than ${s.maxLength}`)
    if (s.pattern != null && !new RegExp(s.pattern, 'u').test(v)) errors.push(`${at}: does not match ${s.pattern}`)
  }
  if (typeof v === 'number' && s.minimum != null && v < s.minimum) errors.push(`${at}: below ${s.minimum}`)
  if (Array.isArray(v)) {
    if (s.minItems != null && v.length < s.minItems) errors.push(`${at}: fewer than ${s.minItems} items`)
    if (s.maxItems != null && v.length > s.maxItems) errors.push(`${at}: more than ${s.maxItems} items`)
    if (s.uniqueItems && new Set(v.map((x) => JSON.stringify(x))).size !== v.length) errors.push(`${at}: items repeat`)
    if (s.items) v.forEach((x, i) => walk(s.items, x, `${at}[${i}]`, top, errors))
  }
  if (typeOf(v) === 'object') {
    for (const k of s.required || []) if (!(k in v)) errors.push(`${at}: missing ${k}`)
    const props = s.properties || {}
    for (const [k, x] of Object.entries(v)) {
      if (k in props) walk(props[k], x, `${at}.${k}`, top, errors)
      else if (s.additionalProperties === false) errors.push(`${at}: unknown key ${k}`)
      else if (typeOf(s.additionalProperties) === 'object') walk(s.additionalProperties, x, `${at}.${k}`, top, errors)
    }
  }
  if (s.oneOf) {
    const results = s.oneOf.map((o) => { const e = []; walk(o, v, at, top, e); return e })
    const ok = results.filter((e) => e.length === 0).length
    if (ok !== 1) {
      // name the closest branch's problems, so the message says what to fix
      const near = results.reduce((a, b) => (b.length < a.length ? b : a))
      errors.push(ok === 0 ? `${at}: matches none of its forms (${near.slice(0, 3).join('; ')})` : `${at}: matches more than one form`)
    }
  }
}
