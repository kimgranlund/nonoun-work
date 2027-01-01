#!/usr/bin/env node
import './node-version.mjs';
// Reports structural mistakes on a rendered page: half-built patterns, relations that lead nowhere, doubled roles,
// popups without a name, labels tied to nothing, nested controls, extra tab stops, focus lost in a redraw.
//
//   node scripts/check-page.mjs <project-with-playwright> <url|file.html> [--states <file.json>] [--rules <a,b>]
//                               [--engine chromium|firefox|webkit] [--timeout <ms>] [--json]
//
// The project only supplies Playwright and its browsers. The page is looked at as loaded, then once per state in the
// file, each time on a fresh load. Rules, states and limits: references/page-check.md.
// Exit 0: every rule looked at something and found nothing wrong (questions may remain). 1: a finding, a state that did
// not open, or a rule or selector that found no element. 2: a wrong argument, no browser, or a page that did not load.
import { readFileSync } from 'node:fs'
import { parseArgs } from 'node:util'
import { CannotRun, address, checkPage, checkStates, launch, playwrightFrom, ruleNames } from './page-check.mjs'

const USAGE = 'usage: node scripts/check-page.mjs <project-with-playwright> <url|file.html> [--states <file.json>] [--rules <a,b>] [--engine chromium|firefox|webkit] [--timeout <ms>] [--json]'

function readStates(file) {
  try { return JSON.parse(readFileSync(file, 'utf8')) } catch (error) { throw new CannotRun(`states: ${error.message}`) }
}

function print(url, engine, { looked, failures, counts, findings, leftOut }) {
  console.log(`${url} in ${engine}`)
  console.log(`states looked at: ${looked.join(', ')}`)
  for (const { kind, rule, element, html, is, expected, source, states } of findings) {
    console.log(`\n${kind === 'question' ? 'QUESTION' : 'FINDING '} ${rule}: ${element}`)
    console.log(`  element:  ${html}\n  is:       ${is}\n  ${kind === 'question' ? 'decide:  ' : 'expected:'} ${expected}\n  source:   ${source}\n  states:   ${states.join(', ')}`)
  }
  console.log('')
  for (const failure of failures) console.log(`FAILED   ${failure}`)
  for (const [rule, n] of Object.entries(counts)) if (n && !findings.some((found) => found.rule === rule)) console.log(`ok       ${rule}: ${n} looked at`)
  if (leftOut.length) console.log(`left out by --rules: ${leftOut.join(', ')}`)
}

let browser
try {
  let parsed
  try { parsed = parseArgs({ allowPositionals: true, options: { states: { type: 'string' }, rules: { type: 'string' }, engine: { type: 'string', default: 'chromium' }, timeout: { type: 'string', default: '5000' }, json: { type: 'boolean' } } }) } catch (error) { throw new CannotRun(error.message) }
  const { values, positionals } = parsed
  if (positionals.length !== 2) throw new CannotRun('a project with Playwright and a page are needed')
  if (!(Number(values.timeout) > 0)) throw new CannotRun(`--timeout "${values.timeout}" is no number of milliseconds`)
  const options = { url: address(positionals[1]), timeout: Number(values.timeout) }
  if (values.states) options.states = checkStates(readStates(values.states))
  if (values.rules) options.rules = ruleNames(values.rules)
  browser = await launch(playwrightFrom(positionals[0]), values.engine)
  const result = await checkPage(browser, options), engine = `${values.engine} ${browser.version()}`
  if (values.json) console.log(JSON.stringify({ url: options.url, engine, ...result }, null, 2))
  else print(options.url, engine, result)
  const findings = result.findings.filter((found) => found.kind === 'finding').length
  if (!values.json) console.log(`${findings} finding(s), ${result.findings.length - findings} question(s), ${result.failures.length} failure(s)`)
  process.exitCode = findings || result.failures.length ? 1 : 0
} catch (error) {
  if (!(error instanceof CannotRun)) throw error
  console.error(`${error.message}\n${USAGE}`)
  process.exitCode = 2
} finally { await browser?.close() }
