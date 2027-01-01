#!/usr/bin/env node
import './node-version.mjs';
// Writes a first parts record from a rendered page, to standard output. It looks at the page as loaded and then at one
// named state after another. What a page cannot say, such as who owns a part, is "?" in the record.
//
//   node scripts/draft-record.mjs <project-with-playwright> <url|file.html> [--map <map.json>] [--states <file.json>]
//                                 [--engine chromium|firefox|webkit] [--timeout <ms>]
//
// Parts are what the map names, or without parts in a map every element with data-part. Format: references/parts-record.md.
// Exit 0: a record. 1: a state did not open, and there is no record. 2: a wrong argument, no browser, or no page.
import { parseArgs } from 'node:util'
import { CannotRun } from './page-check.mjs'
import { draft, openValues, problems, selectorsFor } from './parts-record.mjs'
import { checkedMap, lookAt, readJson } from './parts-page.mjs'

const USAGE = 'usage: node scripts/draft-record.mjs <project-with-playwright> <url|file.html> [--map <map.json>] [--states <file.json>] [--engine chromium|firefox|webkit] [--timeout <ms>]'

try {
  let parsed
  try { parsed = parseArgs({ allowPositionals: true, options: { map: { type: 'string' }, states: { type: 'string' }, engine: { type: 'string', default: 'chromium' }, timeout: { type: 'string', default: '5000' } } }) } catch (error) { throw new CannotRun(error.message) }
  const { values, positionals } = parsed
  if (positionals.length !== 2) throw new CannotRun('a project with Playwright and a page are needed')
  const map = values.map ? checkedMap(readJson(values.map)) : {}, mapped = Object.keys(map.parts ?? {})
  const { looks, failures } = await lookAt(...positionals, { ...values, selectors: (marked) => selectorsFor(mapped.length ? mapped : marked, map) })
  if (failures.length) {
    for (const failure of failures) console.error(`FAILED   ${failure}`)
    process.exitCode = 1
  } else {
    const record = draft(looks), wrong = problems(record)
    if (wrong.length) throw new CannotRun(`the names on this page do not make a record; give each part a name in a map: ${wrong[0]}`)
    console.log(JSON.stringify(record, null, 2))
    console.error(`looked at: ${looks.map((look) => look.state).join(', ')}\nto decide: ${openValues(record).join(', ')}`)
  }
} catch (error) {
  if (!(error instanceof CannotRun)) throw error
  console.error(`${error.message}\n${USAGE}`)
  process.exitCode = 2
}
