#!/usr/bin/env node
// voice.mjs has one home, this folder. ui-content in the design plugin ships a generated copy, so that neither skill
// needs the other. Edit the home, never the copy, then run this script. It is for the repository that holds both skills.
//
// Usage: node scripts/copy-voice.mjs [--check [--and-skill]] [--copy <file>]
//   (no flag)      write the copy from the home, under a header that says so and holds the home's SHA-256
//   --check        change nothing; exit 1 with "drift: ..." when the copy is missing or differs by one byte. It first
//                  runs its negative control: a copy one byte off must read as drift.
//   --and-skill    after a good --check, also run this skill's own check.mjs and exit with its result. The one row of
//                  scripts/check-design.sh uses it, so the gate runs both.
//   --copy <file>  the copy to write or check (default plugins/design/skills/ui-content/scripts/voice.mjs)
import { spawnSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url)), args = process.argv.slice(2), at = args.indexOf('--copy')
if (at >= 0 && !args[at + 1]) { console.error('--copy takes a path'); process.exit(2) }
const copy = at >= 0 ? resolve(args[at + 1]) : join(here, '../../../../design/skills/ui-content/scripts/voice.mjs')
const folder = 'plugins/brand-design/skills/authoring-voice/scripts', home = readFileSync(join(here, 'voice.mjs'), 'utf8')
const want = `// Generated from ${folder}/voice.mjs. Do not edit: change that file, then run node ${folder}/copy-voice.mjs.
// SHA-256 of the lines below: ${createHash('sha256').update(home).digest('hex')}
${home}`
const same = (text) => text === want, shown = relative(process.cwd(), copy)

if (!args.includes('--check')) {
  if (!existsSync(dirname(copy))) { console.error(`${dirname(copy)} is not there: this script needs the repository that holds both skills`); process.exit(2) }
  writeFileSync(copy, want)
  console.log(`wrote: ${shown}`)
} else {
  if (same(want.slice(0, -2) + '\n') || same(want.replace('Do not edit', 'Do  not edit'))) { console.error('broken: the compare did not catch a changed copy'); process.exit(1) }
  console.log('ok: control, a changed copy reads as drift')
  if (!existsSync(copy) || !same(readFileSync(copy, 'utf8'))) { console.error(`drift: ${shown} ${existsSync(copy) ? 'differs from its home' : 'is missing'}; run node ${folder}/copy-voice.mjs`); process.exit(1) }
  console.log(`ok: ${shown} equals its home`)
  if (args.includes('--and-skill')) process.exitCode = spawnSync(process.execPath, [join(here, 'check.mjs')], { stdio: 'inherit' }).status ?? 1
}
