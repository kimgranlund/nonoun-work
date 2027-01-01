#!/usr/bin/env node
import './node-version.mjs';
// The digest schema has one home, this skill's references/digest.schema.json (T-1172). sdlc's collector selftest is to
// use (not wired yet: digest.py does not read it) a byte-for-byte copy at plugins/sdlc/scripts/fixtures/digest.schema.json, written by this script. Edit the home, never
// the copy, then run this script.
//
// Usage: node plugins/design/skills/ship-digest/scripts/schema-copy.mjs [--check] [--skills <dir>] [--copy <file>]
//   (no flag)       write the copy from the home
//   --check         change nothing; exit 1 with "drift: ..." when the copy differs from the home by one byte or is
//                   missing. Before it reads the copy it runs its negative control: the same compare on a temporary
//                   file one byte off the home must report drift, or the check exits 1 as broken.
//   --skills <dir>  the skills folder holding the home (default plugins/design/skills; a scratch copy for a control)
//   --copy <file>   the copy to write or check (default plugins/sdlc/scripts/fixtures/digest.schema.json)
import { mkdtempSync, readFileSync, rmSync, writeFileSync, existsSync } from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const args = process.argv.slice(2)
const opt = (name) => { const i = args.indexOf(name); if (i < 0) return null; if (!args[i + 1]) { console.error(`${name} takes a path`); process.exit(2) } return path.resolve(args[i + 1]) }
const check = args.includes('--check')
const skills = opt('--skills') || path.resolve(here, '../..')
const home = path.join(skills, 'ship-digest/references/digest.schema.json')
const copy = opt('--copy') || path.resolve(here, '../../../../sdlc/scripts/fixtures/digest.schema.json')

// true when the copy's bytes equal the home's
const same = (a, b) => existsSync(b) && Buffer.compare(readFileSync(a), readFileSync(b)) === 0

const want = readFileSync(home)
if (!check) { writeFileSync(copy, want); console.log(`wrote: ${path.relative(process.cwd(), copy)}`); process.exit(0) }

// The negative control: a copy that differs by one byte (the last one flipped) must read as drift.
const tmp = mkdtempSync(path.join(os.tmpdir(), 'digest-schema-'))
const off = path.join(tmp, 'off.json')
const bent = Buffer.from(want); bent[bent.length - 1] ^= 1
writeFileSync(off, bent)
const caught = !same(home, off)
rmSync(tmp, { recursive: true, force: true })
if (!caught) { console.error('broken: the compare did not catch a copy one byte off the home'); process.exit(1) }
console.log('ok: control, a copy one byte off the home reads as drift')

if (!same(home, copy)) {
  console.error(`drift: ${copy} differs from ${home}${existsSync(copy) ? '' : ' (missing)'}; run node plugins/design/skills/ship-digest/scripts/schema-copy.mjs`)
  process.exit(1)
}
console.log(`ok: ${path.relative(process.cwd(), copy)} equals the home byte for byte`)
