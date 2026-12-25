#!/usr/bin/env node
// Generated copy of plugins/design/skills/ui-anatomy/scripts/compare-record.mjs. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
// Compares a parts record with a rendered page, or with another record, and names the first differing part and its owner.
//
//   node scripts/compare-record.mjs <record.json> <project-with-playwright> <url|file.html> [--map <map.json>]
//                                   [--states <file.json>] [--engine chromium|firefox|webkit] [--timeout <ms>] [--json]
//   node scripts/compare-record.mjs <record.json> <other-record.json> [--map <map.json>] [--json]
//
// The map gives a project's own names and selectors; between two records it renames the parts of the second.
// Format, map and states: references/parts-record.md and references/page-check.md.
// Exit 0: no difference. 1: a difference, a state that did not open or never held, or a value still marked "?".
// 2: a wrong argument, record or map, no browser, or a page that did not load.
import { parseArgs } from 'node:util'
import { CannotRun } from './page-check.mjs'
import { comparePage, compareRecords, openValues, partsOnPage, renamed, selectorsFor } from './parts-record.mjs'
import { checkedMap, checkedRecord, lookAt, readJson } from './parts-page.mjs'

const USAGE = `usage: node scripts/compare-record.mjs <record.json> <project-with-playwright> <url|file.html> [--map <map.json>] [--states <file.json>] [--engine chromium|firefox|webkit] [--timeout <ms>] [--json]
       node scripts/compare-record.mjs <record.json> <other-record.json> [--map <map.json>] [--json]`

const say = (value) => value === undefined ? 'not stated' : JSON.stringify(value)
function print({ differences, failures = [], unseen = [], open }) {
  differences.forEach((found, i) => {
    console.log(`${i ? 'ALSO    ' : 'FIRST   '} ${found.part} (owner: ${found.owner}): ${found.field}`)
    if ('first' in found) console.log(`  first record:  ${say(found.first)}\n  second record: ${say(found.second)}`)
    else console.log(`  element:  ${found.element}\n  is:       ${found.is}\n  expected: ${found.expected}\n  states:   ${found.states.join(', ')}`)
  })
  for (const failure of failures) console.log(`FAILED   ${failure}`)
  for (const value of open) console.log(`OPEN     ${value}: nobody has decided it, so it was not compared`)
  if (unseen.length) console.log(`not on the page, so not checked: ${unseen.join(', ')}`)
  console.log(`${differences.length} difference(s), ${failures.length} failure(s), ${open.length} open value(s)`)
}

try {
  let parsed
  try { parsed = parseArgs({ allowPositionals: true, options: { map: { type: 'string' }, states: { type: 'string' }, engine: { type: 'string', default: 'chromium' }, timeout: { type: 'string', default: '5000' }, json: { type: 'boolean' } } }) } catch (error) { throw new CannotRun(error.message) }
  const { values, positionals: [file, second, page, ...more] } = parsed
  if (!second || more.length) throw new CannotRun('a record is needed, and a project with a page or a second record')
  const record = checkedRecord(file), map = values.map ? checkedMap(readJson(values.map), record) : {}
  let result
  if (page) {
    const { looks, failures } = await lookAt(second, page, { ...values, selectors: () => selectorsFor(partsOnPage(record), map), sources: record.states })
    result = comparePage(record, looks)
    result.failures.unshift(...failures)
    result.open = openValues(record)
  } else {
    const other = checkedRecord(second)
    result = { differences: compareRecords(record, renamed(other, map)), open: [...openValues(record), ...openValues(other)] }
  }
  if (values.json) console.log(JSON.stringify(result, null, 2))
  else print(result)
  process.exitCode = result.differences.length || result.failures?.length || result.open.length ? 1 : 0
} catch (error) {
  if (!(error instanceof CannotRun)) throw error
  console.error(`${error.message}\n${USAGE}`)
  process.exitCode = 2
}
