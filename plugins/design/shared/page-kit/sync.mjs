#!/usr/bin/env node
// The shared page kit (T-1169): the feedback code that explore-variants, fill-worksheet and ship-digest (T-1172) use has its home in
// this folder (feedback.css, feedback.js). Each skill ships alone, so each holds a generated copy of the home inside its
// own assets/feedback.css and assets/feedback.js, between a begin line that names this script and an end line. Edit the
// home, never a copy, then run this script.
//
// Usage: node plugins/design/shared/page-kit/sync.mjs [--check] [--skills <dir>]
//   (no flag)       rewrite every generated block from the home
//   --check         change nothing; print "drift: <file>" for a copy that differs from the home and exit 1
//   --skills <dir>  the skills folder to sync or check (default plugins/design/skills; a scratch copy for a control)
// A target without its begin and end lines is an error in both modes (exit 1), never skipped.
import { readFileSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const home = path.dirname(fileURLToPath(import.meta.url))
const args = process.argv.slice(2)
const check = args.includes('--check')
const at = args.indexOf('--skills')
const skills = at >= 0 ? path.resolve(args[at + 1] || '') : path.resolve(home, '../../skills')
if (at >= 0 && !args[at + 1]) { console.error('--skills takes a directory'); process.exit(2) }

const TARGETS = [
  ['feedback.css', 'explore-variants/assets/feedback.css'],
  ['feedback.css', 'fill-worksheet/assets/feedback.css'],
  ['feedback.css', 'ship-digest/assets/feedback.css'],
  ['feedback.js', 'explore-variants/assets/feedback.js'],
  ['feedback.js', 'fill-worksheet/assets/feedback.js'],
  ['feedback.js', 'ship-digest/assets/feedback.js'],
]
const HEADER = (name) => `page-kit:begin ${name}: generated from plugins/design/shared/page-kit/${name} by plugins/design/shared/page-kit/sync.mjs. Do not edit here: edit the home and run the script.`
const marks = (name) => name.endsWith('.css')
  ? [`/* ${HEADER(name)} */`, `/* page-kit:end ${name} */`]
  : [`// ${HEADER(name)}`, `// page-kit:end ${name}`]

let bad = 0
for (const [name, rel] of TARGETS) {
  const file = path.join(skills, rel)
  const text = readFileSync(file, 'utf8')
  const lines = text.split('\n')
  const b = lines.findIndex((l) => l.includes(`page-kit:begin ${name}`))
  const e = lines.findIndex((l, i) => i > b && l.includes(`page-kit:end ${name}`))
  if (b < 0 || e < 0) { console.error(`missing block: ${rel} has no page-kit:begin/end ${name} lines`); bad++; continue }
  const indent = lines[b].match(/^\s*/)[0]
  const [open, close] = marks(name)
  const body = readFileSync(path.join(home, name), 'utf8').replace(/\n+$/, '').split('\n').map((l) => (l ? indent + l : l))
  const want = [...lines.slice(0, b), indent + open, ...body, indent + close, ...lines.slice(e + 1)].join('\n')
  if (want === text) { if (check) console.log(`ok: ${rel}`); continue }
  if (check) { console.error(`drift: ${rel} differs from plugins/design/shared/page-kit/${name}; run node plugins/design/shared/page-kit/sync.mjs`); bad++; continue }
  writeFileSync(file, want)
  console.log(`wrote: ${rel}`)
}
process.exit(bad ? 1 : 0)
