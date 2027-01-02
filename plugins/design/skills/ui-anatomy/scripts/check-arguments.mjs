#!/usr/bin/env node
import './node-version.mjs';
// What check-page.mjs and check-rules.mjs do before a browser starts, and that each rule has its pages and its row in
// the guide. Needs no Playwright and no browser: `node scripts/check-arguments.mjs`. The rules themselves are proved in a
// real browser by check-rules.mjs.
import { spawnSync } from 'node:child_process'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { RULES } from './page-rules.mjs'

const HERE = dirname(fileURLToPath(import.meta.url)), PAGE = join(HERE, 'fixtures', 'popup-name.pass.html')
const temporary = mkdtempSync(join(tmpdir(), 'ui-anatomy-'))
let bad = 0, ran = 0
const expect = (name, ok, got) => { ran++; if (!ok) { bad++; console.log(`FAIL ${name}: ${got}`) } }
const put = (name, text) => { const file = join(temporary, name); mkdirSync(dirname(file), { recursive: true }); writeFileSync(file, text); return file }
const run = (script, args) => spawnSync(process.execPath, [join(HERE, script), ...args], { encoding: 'utf8', cwd: temporary })
/** exit 2, the reason first, the usage after it, and nothing on stdout */
function refuses(name, args, reason, script = 'check-page.mjs') {
  const { status, stdout, stderr } = run(script, args)
  expect(name, status === 2 && stderr.startsWith(reason) && stderr.includes(`\nusage: node scripts/${script}`) && !stdout, `exit ${status}: ${stderr || stdout}`)
}

try {
  // Projects: without Playwright, and with one that has no browser.
  put('empty/package.json', '{}')
  put('stub/package.json', '{}')
  put('stub/node_modules/playwright/index.js', "const launch = async () => { throw new Error('Executable does not exist\\nmore') }\nmodule.exports = { chromium: { launch }, firefox: { launch }, webkit: { launch } }")
  put('core/package.json', '{}')
  put('core/node_modules/playwright-core/index.js', "module.exports = { chromium: { launch: async () => { throw new Error('core was found') } } }")
  const empty = join(temporary, 'empty'), stub = join(temporary, 'stub'), core = join(temporary, 'core')

  refuses('no argument', [], 'a project with Playwright and a page are needed')
  refuses('no page', [stub], 'a project with Playwright and a page are needed')
  refuses('a third argument', [stub, PAGE, 'x'], 'a project with Playwright and a page are needed')
  refuses('an unknown option', [stub, PAGE, '--rule', 'x'], "Unknown option '--rule'")
  refuses('no Playwright', [empty, PAGE], `no Playwright in ${empty}`)
  refuses('no browser', [stub, PAGE], 'no chromium to run: Executable does not exist\nusage')
  refuses('no browser in another engine', [stub, PAGE, '--engine', 'webkit'], 'no webkit to run: Executable does not exist')
  refuses('playwright-core will do', [core, PAGE], 'no chromium to run: core was found')
  refuses('an unknown engine', [stub, PAGE, '--engine', 'opera'], 'no engine "opera"')
  refuses('no such file', [stub, 'gone.html'], 'no file gone.html')
  refuses('the address of a file will do', [stub, pathToFileURL(PAGE).href], 'no chromium to run')
  refuses('an unknown rule', [stub, PAGE, '--rules', 'popup-name,popup'], 'no rule "popup"')
  refuses('a timeout that is no number', [stub, PAGE, '--timeout', 'x'], '--timeout "x" is no number')
  refuses('a timeout of 0, which means no limit', [stub, PAGE, '--timeout', '0'], '--timeout "0" is no number')
  refuses('the proof without a project', [], 'a project with Playwright is needed', 'check-rules.mjs')
  refuses('the proof without a browser', [stub], 'no chromium to run', 'check-rules.mjs')

  // States: each fault alone, and a whole list that gets as far as the browser.
  const good = { name: 'open', do: [{ click: '#a' }], shows: '#b', redraw: { group: '#b', focus: '#c', do: [{ eval: 'draw()' }] } }
  let n = 0
  const states = (name, value, reason) => refuses(`states: ${name}`, [stub, PAGE, '--states', put(`states-${n++}.json`, typeof value === 'string' ? value : JSON.stringify(value))], reason)
  states('whole', [good], 'no chromium to run')
  states('all six steps', [{ ...good, do: [{ click: 'a' }, { focus: 'a' }, { press: 'a' }, { fill: 'a', text: 'b' }, { eval: 'a' }, { wait: 'a' }] }], 'no chromium to run')
  states('no JSON', '[', 'states: ')
  states('no list', good, 'states: the file holds no list')
  states('no name', [{ ...good, name: undefined }], 'states: a state has no "name"')
  states('no shows', [{ ...good, shows: undefined }], 'states: "open" needs "shows"')
  states('an unknown key', [{ ...good, show: 1 }], 'states: "open" has the unknown key "show"')
  states('no steps', [{ ...good, do: undefined }], 'states: "open" needs "do"')
  states('an unknown step', [{ ...good, do: [{ hover: '#a' }] }], 'states: a step of "open" has the unknown key "hover"')
  states('two steps in one', [{ ...good, do: [{ click: '#a', press: 'b' }] }], 'states: a step of "open" needs exactly one of click, focus, press, fill, eval, wait')
  states('a step without a string', [{ ...good, do: [{ click: 1 }] }], 'states: a step of "open" needs exactly one of')
  states('a redraw without a group', [{ ...good, redraw: { ...good.redraw, group: undefined } }], 'states: the redraw of "open" needs "group"')
  states('a redraw without focus', [{ ...good, redraw: { ...good.redraw, focus: undefined } }], 'states: the redraw of "open" needs "focus"')
  states('a redraw with an unknown key', [{ ...good, redraw: { ...good.redraw, by: 1 } }], 'states: the redraw of "open" has the unknown key "by"')
  states('a redraw without steps', [{ ...good, redraw: { ...good.redraw, do: undefined } }], 'states: the redraw of "open" needs "do"')

  // Each rule has a page that must pass, one that must fail, both used by the proof, and a row in the guide.
  const NAMES = ['half-combobox', 'relation-target', 'double-role', 'popup-name', 'label-target', 'nested-interactive', 'tab-stops', 'focus-redraw']
  expect('the rules are these eight', Object.keys(RULES).join() === NAMES.join(), Object.keys(RULES).join())
  const guide = readFileSync(join(HERE, '..', 'references', 'page-check.md'), 'utf8'), proof = readFileSync(join(HERE, 'check-rules.mjs'), 'utf8')
  for (const name of NAMES) {
    for (const kind of ['pass', 'fail']) expect(`${name}.${kind}.html is there`, existsSync(join(HERE, 'fixtures', `${name}.${kind}.html`)), 'no such file')
    expect(`${name} has a row in the guide`, guide.includes(`\n| \`${name}\` |`), 'no row')
  }
  for (const file of readdirSync(join(HERE, 'fixtures'))) expect(`${file} is used`, proof.includes(`['${file}', '`), 'not in check-rules.mjs')
  // The form example must select the label rule alone and reach browser launch.
  const skill = readFileSync(join(HERE, '..', 'SKILL.md'), 'utf8')
  const labels = skill.match(/`--rules ([^\s`]+)`/)?.[1]
  expect('label rule in the skill', labels === 'label-target', labels)
  refuses('select the label rule', [stub, PAGE, '--rules', labels ?? ''], 'no chromium to run')
  // The states in the guide are read as they stand.
  const example = guide.match(/```json\n([\s\S]*?)```/)?.[1] ?? ''
  states('the example in the guide', example, 'no chromium to run')
} finally { rmSync(temporary, { recursive: true, force: true }) }
console.log(`check-arguments: ${ran} cases, ${bad} bad`)
process.exit(bad ? 1 : 0)
