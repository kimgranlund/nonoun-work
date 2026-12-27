#!/usr/bin/env node
// Build one self-contained worksheet page from a spec.
//
//   node scripts/build.mjs <worksheet.json> <page.html>
//
// Checks the spec against ../schemas/worksheet.schema.json and the rules a schema cannot say (below), and writes the
// page only when there is no problem; otherwise lists every problem and exits 1. The page is ../assets/template.html
// with the spec, ../assets/worksheet.{css,js}, ../assets/feedback.{css,js} and marks.mjs inlined: it loads nothing else.
import { readFileSync, realpathSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { validate } from './schema.mjs'

const here = path.dirname(fileURLToPath(import.meta.url))
const read = (...p) => readFileSync(path.join(here, '..', ...p), 'utf8')

export const assets = () => ({
  template: read('assets', 'template.html'),
  css: read('assets', 'worksheet.css'), js: read('assets', 'worksheet.js'),
  fbcss: read('assets', 'feedback.css'), fbjs: read('assets', 'feedback.js'),
  marks: read('scripts', 'marks.mjs'),
})

const compiles = (pattern, flags = '') => { try { new RegExp(pattern, flags); return true } catch (e) { return false } }
const repeats = (ids) => ids.filter((x, i) => ids.indexOf(x) !== i)

// Every problem with the spec, as readable lines; [] when it can be built.
export function problems(spec) {
  const out = validate(JSON.parse(read('schemas', 'worksheet.schema.json')), spec)
  if (out.length) return out // the rules below assume the shape is right
  const rules = new Map((spec.rules || []).map((r) => [r.id, r]))
  const dicts = spec.dictionaries || {}
  for (const id of repeats((spec.rules || []).map((r) => r.id))) out.push(`rules: the id ${id} repeats`)
  for (const r of spec.rules || []) {
    if (r.kind === 'banned-pattern' && !compiles(r.pattern, r.flags)) out.push(`rule ${r.id}: the pattern ${r.pattern} does not compile`)
    if (r.kind === 'length' && r.min == null && r.max == null) out.push(`rule ${r.id}: a length rule needs min or max`)
  }
  for (const [name, d] of Object.entries(dicts)) for (const id of repeats(d.entries.map((e) => e.id))) out.push(`dictionary ${name}: the id ${id} repeats`)
  for (const id of repeats(spec.records.map((r) => r.id))) out.push(`records: the id ${id} repeats`)
  for (const rec of spec.records) {
    for (const id of repeats(rec.fields.map((f) => f.id))) out.push(`record ${rec.id}: the field id ${id} repeats`)
    for (const f of rec.fields) {
      const at = `${rec.id}/${f.id}`
      const seeds = f.seeds || []
      if (f.kind === 'fact' && seeds.length) out.push(`${at}: a fact field takes no seeds; the agent never drafts a fact`)
      if (f.kind === 'fact' && f.noSeeds) out.push(`${at}: noSeeds belongs to copy fields`)
      if (f.kind === 'copy' && !seeds.length && !f.noSeeds) out.push(`${at}: a copy field with no seeds says why in noSeeds`)
      if (f.kind === 'copy' && seeds.length && f.noSeeds) out.push(`${at}: seeds and noSeeds together`)
      for (const a of repeats(seeds.map((s) => s.angle.toLowerCase()))) out.push(`${at}: seeds differ in kind; two share the angle "${a}"`)
      for (const id of repeats([...(f.candidates || []), ...seeds].map((o) => o.id))) out.push(`${at}: the option id ${id} repeats`)
      for (const id of f.rules || []) if (!rules.has(id)) out.push(`${at}: names the rule ${id}, which the spec does not list`)
      for (const name of f.dictionaries || []) if (!dicts[name]) out.push(`${at}: names the dictionary ${name}, which the spec does not list`)
      for (const o of [...(f.candidates || []), ...seeds]) for (const r of o.refs || []) {
        if (!dicts[r.dictionary] || !dicts[r.dictionary].entries.some((e) => e.id === r.id)) out.push(`${at}: option ${o.id} refers to ${r.dictionary}/${r.id}, which no dictionary holds`)
      }
      if (f.constraints && f.constraints.pattern && !compiles(f.constraints.pattern, 'u')) out.push(`${at}: the constraint pattern ${f.constraints.pattern} does not compile`)
      if (f.status === 'decided' && f.value == null) out.push(`${at}: a decided field carries its value`)
    }
  }
  return out
}

const html = (t) => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')

// The page for a spec. `a` is assets() or a copy with edits (scripts/check.mjs builds its negative controls this way).
export function page(spec, a = assets()) {
  const fill = {
    '<!--@title-->': html(spec.title),
    // Every "<" in the spec is escaped, so no text in it can close the script element that carries it.
    '/*@spec*/': JSON.stringify(spec).replace(/</g, '\\u003c'),
    '/*@worksheet.css*/': a.css.trim(), '/*@feedback.css*/': a.fbcss.trim(),
    // the module's functions as window.fwMarks, for the page's plain scripts
    '/*@marks.mjs*/': `window.fwMarks = (() => {\n${a.marks.trim().replace(/^export /gm, '')}\nreturn { optionsOf, revisionOf, fingerprintOf };\n})();`,
    '/*@feedback.js*/': a.fbjs.trim(), '/*@worksheet.js*/': a.js.trim(),
  }
  for (const m of Object.keys(fill)) if (a.template.split(m).length !== 2) throw new Error(`template.html must hold the marker ${m} once`)
  // one pass, so a marker's text inside the spec or an asset is never filled in turn
  return a.template.replace(/<!--@title-->|\/\*@(?:spec|worksheet\.css|feedback\.css|marks\.mjs|feedback\.js|worksheet\.js)\*\//g, (m) => fill[m])
}

// run as a command, also through a symlinked path (Node reports this module by its real path)
if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [src, dest] = process.argv.slice(2)
  if (!src || !dest) { console.error('usage: node scripts/build.mjs <worksheet.json> <page.html>'); process.exit(2) }
  let spec
  try { spec = JSON.parse(readFileSync(src, 'utf8')) } catch (e) { console.error(`${src}: ${e.message}`); process.exit(1) }
  const bad = problems(spec)
  if (bad.length) { for (const line of bad) console.error(line); console.error(`${bad.length} problem(s); no page written`); process.exit(1) }
  writeFileSync(dest, page(spec))
  const fields = spec.records.reduce((n, r) => n + r.fields.length, 0)
  console.log(`built ${dest}: ${spec.records.length} records, ${fields} fields, round ${spec.round}`)
}
