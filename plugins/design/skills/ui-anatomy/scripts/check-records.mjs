#!/usr/bin/env node
import './node-version.mjs';
// Proves the parts record: the format, the comparison of two records and the arguments of both commands need no browser;
// with a project that has Playwright it also proves the comparison with a page, the first record from a page, and that
// each record in examples/ passes on its page and fails with one part missing or moved.
//
//   node scripts/check-records.mjs [<project-with-playwright> [chromium,firefox,webkit]]
//
// The default is Chromium. No network. Exit 0: every case gave exactly the expected result. 1: not so. 2: no Playwright
// or no browser.
import { spawnSync } from 'node:child_process'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { CannotRun, address, launch, playwrightFrom } from './page-check.mjs'
import { comparePage, compareRecords, draft, mapProblems, openValues, partsOnPage, problems, renamed, selectorsFor } from './parts-record.mjs'
import { partsOn } from './parts-page.mjs'

const HERE = dirname(fileURLToPath(import.meta.url)), example = (name) => join(HERE, '..', 'examples', name)
const read = (file) => JSON.parse(readFileSync(file, 'utf8'))
/** what a command printed; an empty answer when that is no JSON, so that the case fails by its name */
const printed = ({ stdout }) => { try { return JSON.parse(stdout) } catch { return { differences: [], parts: {} } } }
let ran = 0, bad = 0
function expect(name, got, want) {
  ran++
  if (JSON.stringify(got) === JSON.stringify(want)) return
  bad++
  console.log(`BAD  ${name}\n       got  ${JSON.stringify(got)}\n       want ${JSON.stringify(want)}`)
}

/** a part and a record that ask for as little as the format allows */
const part = (element, more) => ({ element, owner: 'page', role: null, name: 'none', content: 'none', ...more })
const record = (parts, more) => ({ focus: null, label: null, form: null, ...more, parts: { root: part('div', { content: 'any' }), ...parts } })
const own = { owner: 'component' }, empty = { root: part('div') }

// ---- the examples: [name, has states, has a map, breaks: [what, script that breaks the open page, first difference]] ----
const drop = (selector) => `document.querySelectorAll('${selector}').forEach((el) => el.remove())`
const move = (selector, to) => `document.querySelector('${to}').append(document.querySelector('${selector}'))`
const at = (name) => `[data-part=${name}]`
const EXAMPLES = [
  ['combobox', true, false, [
    ['no label', drop(at('label')), 'label (page) count: missing'],
    ['no input', drop(at('input')), 'input (page) count: missing'],
    ['no popup', drop(at('popup')), 'popup (page) count: missing'],
    ['no option', drop(at('option')), 'option (page) count: missing'],
    ['the input in the label', move(at('input'), at('label')), 'input (page) in: inside label'],
    ['the popup before the input', `document.querySelector('${at('input')}').before(document.querySelector('${at('popup')}'))`, 'popup (page) at: something comes after it'],
    ['an option outside the popup', move(at('option'), at('root')), 'popup (page) at: something comes after it'],
  ]],
  ['combobox-textarea', true, false, [
    ['no label', drop(at('label')), 'label (page) count: missing'],
    ['no text area', drop(at('input')), 'input (page) count: missing'],
    ['no popup', drop(at('popup')), 'popup (component) count: missing'],
    ['no option', drop(at('option')), 'option (component) count: missing'],
    ['the popup in the label', move(at('popup'), at('label')), 'popup (component) in: inside label'],
  ]],
  ['grid', false, false, [
    ['no caption', drop(at('caption')), 'caption (page) count: missing'],
    ['no head', drop(at('head')), 'head (page) count: missing'],
    ['no head row', drop(at('head-row')), 'head-row (page) count: missing'],
    ['no column', drop(at('column')), 'column (page) count: missing'],
    ['no body', drop(at('body')), 'body (page) count: missing'],
    ['a row without cells', drop(`${at('row')}:last-child > *`), 'cell (page) count: missing'],
    ['a row in the head', move(at('row'), at('head')), 'row (page) in: inside head'],
  ]],
  ['tree', false, false, [
    ['no item', drop(at('item')), 'item (page) count: missing'],
    ['an item without a label', drop(`#index`), 'label (page) count: missing'],
    ['an empty group', drop(`${at('group')} > *`), 'item (page) count: missing'],
    ['a group outside its item', move(at('group'), at('root')), 'group (page) in: inside root'],
    ['a label outside its item', move('#readme', at('root')), 'label (page) in: inside root'],
  ]],
  ['menu', true, true, [
    ['no trigger', drop('.menu-button'), 'trigger (page) count: missing'],
    ['no popup', drop('.menu-list'), 'popup (page) count: missing'],
    ['a set without choices', drop('.menu-choice'), 'choice (page) count: missing'],
    ['no mark', `document.querySelector('style').remove()`, 'mark (component) count: missing'],
    ['a choice outside its set', move('.menu-choice', '.menu-list'), 'choice (page) in: inside popup'],
    ['the trigger after the popup', move('.menu-button', '.menu-box'), 'trigger (page) at: something comes before it'],
  ]],
  ['field', true, false, [
    ['no label', drop(at('label')), 'label (page) count: missing'],
    ['no control', drop(at('control')), 'control (page) count: missing'],
    ['no error', drop(at('error')), 'error (component) count: missing'],
    ['no hint', drop(at('hint')), 'hint (page) count: missing'],
    ['the control in the label', move(at('control'), at('label')), 'control (page) in: inside label'],
  ]],
  ['pad', false, false, [
    ['no caption', drop(at('caption')), 'caption (page) count: missing'],
    ['no plane', drop(at('plane')), 'plane (page) count: missing'],
    ['no thumb', drop(at('thumb')), 'thumb (component) count: missing'],
    ['no x', drop(at('x')), 'x (page) count: missing'],
    ['no y', drop(at('y')), 'y (page) count: missing'],
    ['no label for x', drop(at('x-label')), 'x-label (page) count: missing'],
    ['no label for y', drop(at('y-label')), 'y-label (page) count: missing'],
    ['the thumb outside the plane', move(at('thumb'), at('root')), 'thumb (component) in: inside root'],
  ]],
]

// ---- what is wrong with a record: [what, change, message] ----
const small = () => record({
  a: part('i', { at: 'start', in: 'root', attrs: { title: { value: 'x' } }, relations: { 'aria-controls': { to: 'b' } } }),
  b: part('b', { at: 'after a', count: '1..', when: 's', tree: 'light' }), c: part('::before', { owner: 'component', in: 'a' }),
}, { states: { s: { part: 'a', source: ':hover' } }, tabStops: '0..1' })
const DRAWN = 'c is a pseudo-element: its role is null, its name and content are "none"'
const PROBLEMS = [
  ['nothing', () => {}],
  ['no object', () => [], 'the record is array, not object'],
  ['null', () => null, 'the record is null, not object'],
  ...['focus', 'label', 'form', 'parts'].map((field) => [`no ${field}`, (r) => { delete r[field] }, `the record has no "${field}"`]),
  ['an unknown field', (r) => { r.id = 'x' }, 'the record has the unknown field "id"'],
  ['an unknown field of a state', (r) => { r.states.s.on = 'x' }, 'the record.states.s has the unknown field "on"'],
  ['an unknown field of an attribute', (r) => { r.parts.a.attrs.title.on = 'x' }, 'the record.parts.a.attrs.title has the unknown field "on"'],
  ['an unknown field of a relation', (r) => { r.parts.a.relations['aria-controls'].on = 'x' }, 'the record.parts.a.relations.aria-controls has the unknown field "on"'],
  ['no root', (r) => { delete r.parts.root }, 'the record.parts has no "root"'],
  ...['element', 'owner', 'role', 'name', 'content'].map((field) => [`a part without ${field}`, (r) => { delete r.parts.a[field] }, `the record.parts.a has no "${field}"`]),
  ['an unknown field of a part', (r) => { r.parts.a.note = 'x' }, 'the record.parts.a has the unknown field "note"'],
  ['a part name in capitals', (r) => { r.parts.Icon = part('i') }, 'the name "Icon" in the record.parts is "Icon", which does not match ^[a-z][a-z-]*$'],
  ['an unknown owner', (r) => { r.parts.a.owner = 'framework' }, 'the record.parts.a.owner is "framework", not one of page, component, ?'],
  ['an unknown name source', (r) => { r.parts.a.name = 'author' }, 'the record.parts.a.name is "author", not one of none, content, label, aria-label, aria-labelledby, title, any, ?'],
  ['unknown content', (r) => { r.parts.a.content = 'flow' }, 'the record.parts.a.content is "flow", not one of none, text, static, any, ?'],
  ['an unknown tree', (r) => { r.parts.a.tree = 'dark' }, 'the record.parts.a.tree is "dark", not one of light, shadow'],
  ['an element that is no tag', (r) => { r.parts.a.element = '<i>' }, 'the record.parts.a.element is "<i>", which'],
  ['a role with a space', (r) => { r.parts.a.role = 'none button' }, 'the record.parts.a.role is "none button", which'],
  ['a role that is a number', (r) => { r.parts.a.role = 1 }, 'the record.parts.a.role is number, not string or null'],
  ['a count in words', (r) => { r.parts.a.count = 'many' }, 'the record.parts.a.count is "many", which'],
  ['a place that is none', (r) => { r.parts.a.at = 'middle' }, 'the record.parts.a.at is "middle", which'],
  ['tab stops in words', (r) => { r.tabStops = 'one' }, 'the record.tabStops is "one", which'],
  ['a lazy that is no boolean', (r) => { r.parts.a.lazy = 'yes' }, 'the record.parts.a.lazy is string, not boolean'],
  ...['focus', 'label', 'form'].flatMap((field) => [
    [`a number as ${field}`, (r) => { r[field] = 1 }, `the record.${field} is number, not string or null`],
    [`an empty ${field}`, (r) => { r[field] = '' }, `the record.${field} is "", which does not match`],
  ]),
  ['tab stops as a number', (r) => { r.tabStops = 1 }, 'the record.tabStops is number, not string'],
  ...['element', 'in', 'at', 'count', 'when'].map((field) => [`a number as ${field}`, (r) => { r.parts.a[field] = 1 }, `the record.parts.a.${field} is number, not string`]),
  ['a part around it in capitals', (r) => { r.parts.a.in = 'Root' }, 'the record.parts.a.in is "Root", which does not match'],
  ['two states in one when', (r) => { r.parts.b.when = 's s' }, 'the record.parts.b.when is "s s", which does not match'],
  ['a state name in capitals', (r) => { r.states.Open = r.states.s }, 'the name "Open" in the record.states is "Open", which does not match'],
  ['two parts in one state', (r) => { r.states.s.part = 'a b' }, 'the record.states.s.part is "a b", which does not match'],
  ['a number as the part of a state', (r) => { r.states.s.part = 1 }, 'the record.states.s.part is number, not string'],
  ['a number as the source of a state', (r) => { r.states.s.source = 1 }, 'the record.states.s.source is number, not string'],
  ['a number as the value of an attribute', (r) => { r.parts.a.attrs.title.value = 1 }, 'the record.parts.a.attrs.title.value is number, not string'],
  ['an attribute of the page', (r) => { r.parts.a.attrs.title.owner = 'page' }],
  ['an attribute of an unknown owner', (r) => { r.parts.a.attrs.title.owner = '?' }, 'the record.parts.a.attrs.title.owner is "?", not one of page, component'],
  ['a relation to two parts', (r) => { r.parts.a.relations['aria-controls'].to = 'a b' }, 'the record.parts.a.relations.aria-controls.to is "a b", which does not match'],
  ['a relation in two states', (r) => { r.parts.a.relations['aria-controls'].when = 's s' }, 'the record.parts.a.relations.aria-controls.when is "s s", which does not match'],
  ['a role among the attributes', (r) => { r.parts.a.attrs.role = {} }, 'the name "role" in the record.parts.a.attrs is "role", which'],
  ['an unknown relation', (r) => { r.parts.a.relations['aria-flowto'] = { to: 'b' } }, 'the name "aria-flowto" in the record.parts.a.relations is "aria-flowto", not one of for, aria-labelledby,'],
  ['a relation to nothing', (r) => { r.parts.a.relations.for = {} }, 'the record.parts.a.relations.for has no "to"'],
  ['a state without a source', (r) => { delete r.states.s.source }, 'the record.states.s has no "source"'],
  ['a state without a part', (r) => { delete r.states.s.part }, 'the record.states.s has no "part"'],
  ['focus on no part', (r) => { r.focus = 'x' }, 'focus names "x", which is no part'],
  ['a label for no part', (r) => { r.label = 'a x' }, 'label names "x", which is no part'],
  ['a form value on no part', (r) => { r.form = 'x' }, 'form names "x", which is no part'],
  ['in no part', (r) => { r.parts.a.in = 'root x' }, 'a.in names "x", which is no part'],
  ['after no part', (r) => { r.parts.b.at = 'after x' }, 'b.at names "x", which is no part'],
  ['a relation to no part', (r) => { r.parts.a.relations['aria-controls'].to = 'x' }, 'a.aria-controls names "x", which is no part'],
  ['a state of no part', (r) => { r.states.s.part = 'x' }, 'states.s names "x", which is no part'],
  ['a part in no state', (r) => { r.parts.b.when = 'x' }, 'b.when names "x", which is no state'],
  ['a relation in no state', (r) => { r.parts.a.relations['aria-controls'].when = 'x' }, 'a.aria-controls names "x", which is no state'],
  ['a state where the record has none', (r) => { delete r.states }, 'b.when names "s", which is no state'],
  ['everything open', (r) => { Object.assign(r, { focus: '?', label: '?', form: '?' }); Object.assign(r.parts.a, { owner: '?', role: '?', name: '?', content: '?', in: '?', count: '?', when: '?' }); r.parts.a.relations['aria-controls'].when = '?' }],
  ...[['in', 'a'], ['at', 'start'], ['count', '1'], ['when', 's'], ['lazy', false], ['tree', 'light']].map(([field, value]) => [`a root with ${field}`, (r) => { r.parts.root[field] = value }, `root has "${field}"`]),
  ['a lazy part of the page', (r) => { r.parts.a.lazy = true }, 'a is lazy and owned by the page'],
  ['a part of the page that says it is not lazy', (r) => { r.parts.a.lazy = false }],
  ...[['at', 'start'], ['tree', 'light'], ['attrs', {}], ['relations', {}]].map(([field, value]) => [`a pseudo-element with ${field}`, (r) => { r.parts.c[field] = value }, `c has "${field}"`]),
  ['a pseudo-element with a role', (r) => { r.parts.c.role = 'img' }, DRAWN],
  ['a pseudo-element with a name', (r) => { r.parts.c.name = 'title' }, DRAWN],
  ['a pseudo-element with content', (r) => { r.parts.c.content = 'text' }, DRAWN],
]

// ---- two records: [what, change in the second, differences] ----
const wide = () => record({
  field: part('input', { role: 'combobox', name: 'label', in: 'root', at: 'after icon', attrs: { type: { value: 'text' }, 'aria-expanded': own }, relations: { 'aria-controls': { to: 'icon', when: 'open' } } }),
  icon: part('svg', { ...own, in: 'root' }),
}, { focus: 'field', label: 'field', form: 'field', tabStops: '1', states: { open: { part: 'field', source: '[aria-expanded=true]' } } })
const FIELD = (r) => r.parts.field
const RECORDS = [
  ['the same', () => {}, []],
  ['a part less', (r) => { delete r.parts.icon }, ['icon (component) part: there | missing']],
  ['a part more', (r) => { r.parts.hint = part('p', own) }, ['hint (component) part: missing | there']],
  ['a missing part comes before a field', (r) => { FIELD(r).role = null; delete r.parts.icon }, ['icon (component) part: there | missing', 'field (page) role: combobox | null']],
  ['in the order of the first record', (r) => { r.parts.icon.element = 'i'; FIELD(r).role = null }, ['field (page) role: combobox | null', 'icon (component) element: svg | i']],
  ['the order of the parts', (r) => { r.parts = Object.fromEntries(Object.entries(r.parts).reverse()) }, []],
  ['element', (r) => { FIELD(r).element = 'textarea' }, ['field (page) element: input | textarea']],
  ['owner', (r) => { r.parts.icon.owner = 'page' }, ['icon (component) owner: component | page']],
  ['role', (r) => { FIELD(r).role = null }, ['field (page) role: combobox | null']],
  ['name', (r) => { FIELD(r).name = 'title' }, ['field (page) name: label | title']],
  ['content', (r) => { FIELD(r).content = 'any' }, ['field (page) content: none | any']],
  ['in', (r) => { FIELD(r).in = 'icon' }, ['field (page) in: root | icon']],
  ['at', (r) => { FIELD(r).at = 'end' }, ['field (page) at: after icon | end']],
  ['count', (r) => { FIELD(r).count = '0..1' }, ['field (page) count: 1 | 0..1']],
  ['a count of 1 is the default', (r) => { FIELD(r).count = '1' }, []],
  ['when', (r) => { r.parts.icon.when = 'open' }, ['icon (component) when: undefined | open']],
  ['lazy', (r) => { r.parts.icon.lazy = true }, ['icon (component) lazy: false | true']],
  ['lazy false is the default', (r) => { r.parts.icon.lazy = false }, []],
  ['tree', (r) => { r.parts.icon.tree = 'shadow' }, ['icon (component) tree: undefined | shadow']],
  ['an attribute value', (r) => { FIELD(r).attrs.type.value = 'search' }, ['field (page) attrs.type: text | search']],
  ['an attribute with any value', (r) => { FIELD(r).attrs.type = {} }, ['field (page) attrs.type: text | any value']],
  ['an attribute owner', (r) => { FIELD(r).attrs['aria-expanded'] = { owner: 'page' } }, ['field (component) attrs.aria-expanded.owner: component | page']],
  ['the owner of the part is the default', (r) => { FIELD(r).attrs.type.owner = 'page' }, []],
  ['an attribute less names its own owner', (r) => { delete FIELD(r).attrs['aria-expanded'] }, ['field (component) attrs.aria-expanded: any value | undefined', 'field (component) attrs.aria-expanded.owner: component | undefined']],
  ['an attribute more', (r) => { FIELD(r).attrs.title = own }, ['field (component) attrs.title: undefined | any value', 'field (component) attrs.title.owner: undefined | component']],
  ['a relation target', (r) => { FIELD(r).relations['aria-controls'].to = 'root' }, ['field (page) aria-controls: icon | root']],
  ['a relation state', (r) => { delete FIELD(r).relations['aria-controls'].when }, ['field (page) aria-controls.when: open | undefined']],
  ['focus', (r) => { r.focus = 'icon' }, ['field (page) focus: field | icon']],
  ['label', (r) => { r.label = null }, ['field (page) label: field | null']],
  ['form', (r) => { r.form = 'icon' }, ['field (page) form: field | icon']],
  ['tab stops', (r) => { r.tabStops = '2' }, ['root (page) tabStops: 1 | 2']],
  ['a state less', (r) => { delete r.states }, ['field (page) states.open.part: field | undefined', 'field (page) states.open.source: [aria-expanded=true] | undefined']],
  ['a state more', (r) => { r.states.off = { part: 'icon', source: ':disabled' } }, ['root (page) states.off.part: undefined | icon', 'root (page) states.off.source: undefined | :disabled']],
  ['a state source', (r) => { r.states.open.source = '[open]' }, ['field (page) states.open.source: [aria-expanded=true] | [open]']],
  ['a state part', (r) => { r.states.open.part = 'root' }, ['field (page) states.open.part: field | root']],
  ['open values', (r) => { Object.assign(FIELD(r), { owner: '?', role: '?', count: '?' }); r.focus = '?' }, []],
]
/** several names in one field are a set */
const several = (names, element) => record({ a: part(element), b: part('b'), c: part('i', { in: names }) }, { focus: names })
const line = (found) => `${found.part} (${found.owner}) ${found.field}: ${found.first} | ${found.second}`

// ---- the arguments of the commands ----
const temporary = mkdtempSync(join(tmpdir(), 'ui-anatomy-'))
const put = (name, value) => { const file = join(temporary, name); mkdirSync(dirname(file), { recursive: true }); writeFileSync(file, typeof value === 'string' ? value : JSON.stringify(value)); return file }
const run = (script, ...args) => { const { status, stdout, stderr } = spawnSync(process.execPath, [join(HERE, script), ...args], { encoding: 'utf8', cwd: temporary }); return { status, stdout, stderr } }

function withoutBrowser() {
  for (const [name, hasStates, hasMap, breaks] of EXAMPLES) {
    expect(`examples/${name}.json is well formed and decided`, [problems(read(example(`${name}.json`))), openValues(read(example(`${name}.json`)))], [[], []])
    expect(`examples/${name}: its files`, ['.html', '.states.json', '.map.json'].map((end) => existsSync(example(name + end))), [true, hasStates, hasMap])
    expect(`examples/${name} has a page with a part missing and one with a part moved`, [breaks.some(([, , found]) => found.endsWith('missing')), breaks.some(([, , found]) => / (in|at): /.test(found))], [true, true])
  }
  for (const [what, change, message] of PROBLEMS) {
    const changed = small(), instead = change(changed), wrong = problems(instead === undefined ? changed : instead)
    expect(`record: ${what}`, message ? wrong.length === 1 && wrong[0].startsWith(message) || wrong : wrong, message ? true : [])
  }
  const all = small()
  Object.assign(all, { focus: '?', form: '?' }); all.parts.a.owner = '?'; all.parts.a.relations['aria-controls'].when = '?'; all.parts.label = part('i', { name: '?' }); all.label = '?'
  expect('the open values of a record', openValues(all), ['focus', 'label', 'form', 'a.owner', 'a.relations.aria-controls.when', 'label.name'])
  for (const [what, change, found] of RECORDS) { const second = wide(); change(second); expect(`two records: ${what}`, compareRecords(wide(), second).map(line), found) }
  expect('two records: several names in another order', compareRecords(several('a b', 'i b'), several('b a', 'b i')), [])
  expect('two records: an open value in the first', compareRecords({ ...wide(), focus: '?' }, wide()), [])

  for (const [what, against] of PAGES) expect(`the record of a small page is well formed: ${what}`, problems(against), [])

  // A map: what may be in it, where it says the parts are, and the names it gives the parts of another record.
  for (const [what, map, wrong] of [
    ['whole', { root: 'x', parts: { a: { name: 'A 1', selector: 'i' } } }, []],
    ['null', null, ['the map is null, not object']],
    ['an unknown field', { part: {} }, ['the map has the unknown field "part"']],
    ['an unknown field of a part', { parts: { a: { css: 'i' } } }, ['the map.parts.a has the unknown field "css"']],
    ['a selector that is none', { root: 1 }, ['the map.root is number, not string']],
    ['a name that is none', { parts: { a: { name: 1 } } }, ['the map.parts.a.name is number, not string']],
    ['a part selector that is none', { parts: { a: { selector: 1 } } }, ['the map.parts.a.selector is number, not string']],
    ['a part that is only a selector', { parts: { a: 'i' } }, ['the map.parts.a is string, not object']],
    ['a list of parts', { parts: ['a'] }, ['the map.parts is array, not object']],
    ['a part the record has not', { parts: { x: {} } }, ['the map names "x", which is no part of the record']],
  ]) expect(`map: ${what}`, mapProblems(map, small()), wrong)
  expect('map: a root and no parts', mapProblems({ root: 'x' }, small()), [])
  expect('map: without a record any part will do', mapProblems({ parts: { x: {} } }), [])
  expect('map: selectors', selectorsFor(['root', 'a', 'b', 'c'], { parts: { b: { name: 'B "1"' }, c: { name: 'x', selector: '.c' } } }), { root: '[data-part="root"]', a: '[data-part="a"]', b: '[data-part="B \\"1\\""]', c: '.c' })
  expect('map: the selector of the root', [selectorsFor(['root'], { root: 'x-a' }), selectorsFor([], { parts: { root: { name: 'box' } } })], [{ root: 'x-a' }, { root: '[data-part="box"]' }])
  const theirs = JSON.parse(JSON.stringify(wide()).replaceAll('"field"', '"entry"').replaceAll('icon', 'glyph'))
  expect('map: names of another record', [compareRecords(wide(), theirs).length > 0, compareRecords(wide(), renamed(theirs, { parts: { field: { name: 'entry' }, icon: { name: 'glyph' }, root: { selector: 'x' } } }))], [true, []])
  expect('map: a record without the optional fields', renamed(record({ a: part('i') }), { parts: { b: { name: 'a' } } }), record({ b: part('i') }))
  expect('map: without one the record keeps its names', compareRecords(wide(), renamed(wide())), [])
  expect('map: several names', renamed(several('a b', 'i'), { parts: { x: { name: 'a' } } }).parts.c.in, 'x b')

  // The commands, as far as they get without a browser.
  put('stub/package.json', '{}')
  put('stub/node_modules/playwright/index.js', "module.exports = { chromium: { launch: async () => { throw new Error('nothing here') } } }")
  const good = put('good.json', small()), other = put('other.json', record({})), stub = join(temporary, 'stub'), page = example('combobox.html')
  const refuses = (script, name, args, reason) => { const { status, stdout, stderr } = run(script, ...args); expect(`${script}: ${name}`, status === 2 && !stdout && stderr.startsWith(reason) && stderr.includes(`\nusage: node scripts/${script}`) || { status, stdout, stderr }, true) }
  const compare = (...rest) => refuses('compare-record.mjs', ...rest), first = (...rest) => refuses('draft-record.mjs', ...rest)
  compare('no argument', [], 'a record is needed')
  compare('a record alone', [good], 'a record is needed')
  compare('a fourth argument', [good, stub, page, 'x'], 'a record is needed')
  compare('an unknown option', [good, other, '--maps', 'x'], "Unknown option '--maps'")
  compare('no such record', [join(temporary, 'gone.json'), other], `${join(temporary, 'gone.json')}: ENOENT`)
  compare('a record that is no JSON', [put('text.json', 'x'), other], `${join(temporary, 'text.json')}: `)
  compare('a broken record', [put('broken.json', {}), other], `${join(temporary, 'broken.json')}: the record has no "focus"`)
  compare('a broken second record', [good, put('broken.json', {})], `${join(temporary, 'broken.json')}: the record has no "focus"`)
  compare('a broken map', [good, other, '--map', put('map.json', { parts: { x: {} } })], 'map: the map names "x"')
  compare('no browser', [good, stub, page], 'no chromium to run: nothing here')
  compare('no such page', [good, stub, 'gone.html'], 'no file gone.html')
  compare('a timeout of 0', [good, stub, page, '--timeout', '0'], '--timeout "0" is no number')
  compare('broken states', [good, stub, page, '--states', put('states.json', '{}')], 'states: the file holds no list')
  first('no page', [stub], 'a project with Playwright and a page are needed')
  first('a third argument', [stub, page, 'x'], 'a project with Playwright and a page are needed')
  first('an unknown option', [stub, page, '--json'], "Unknown option '--json'")
  first('a broken map', [stub, page, '--map', put('map.json', { x: 1 })], 'map: the map has the unknown field "x"')
  first('no browser', [stub, page], 'no chromium to run: nothing here')
  first('another engine', [stub, page, '--engine', 'opera'], 'no engine "opera"')

  const same = run('compare-record.mjs', good, good)
  expect('command: two equal records', [same.status, same.stdout], [0, '0 difference(s), 0 failure(s), 0 open value(s)\n'])
  const differ = run('compare-record.mjs', put('one.json', record({ a: part('i', own), b: part('b') })), put('two.json', record({ a: part('u'), b: part('b', { at: 'end' }) })))
  expect('command: two records that differ', [differ.status, differ.stdout], [1, 'FIRST    a (owner: component): element\n  first record:  "i"\n  second record: "u"\nALSO     a (owner: component): owner\n  first record:  "component"\n  second record: "page"\nALSO     b (owner: page): at\n  first record:  not stated\n  second record: "end"\n3 difference(s), 0 failure(s), 0 open value(s)\n'])
  const undecided = run('compare-record.mjs', good, put('open.json', { ...small(), focus: '?' })), turned = run('compare-record.mjs', put('open.json', { ...small(), focus: '?' }), good)
  expect('command: an open value in either record', [undecided, turned].map(({ status, stdout }) => [status, stdout.split('\n')[0]]), Array(2).fill([1, 'OPEN     focus: nobody has decided it, so it was not compared']))
  const json = run('compare-record.mjs', good, other, '--json')
  expect('command: two records as JSON', [json.status, printed(json).differences[0]], [1, { part: 'a', owner: 'page', field: 'part', first: 'there', second: 'missing' }])
  const named = run('compare-record.mjs', put('ours.json', record({ a: part('i') })), put('theirs.json', record({ b: part('i') })), '--map', put('map.json', { parts: { a: { name: 'b' } } }))
  expect('command: a map between two records', named.status, 0)

  // The guide: every field of the format has a row, and its map and record are read as they stand.
  const guide = readFileSync(join(HERE, '..', 'references', 'parts-record.md'), 'utf8')
  for (const field of ['focus', 'label', 'form', 'tabStops', 'states', 'element', 'owner', 'role', 'name', 'content', 'in', 'at', 'count', 'when', 'lazy', 'tree', 'attrs', 'relations']) expect(`the guide has a row for ${field}`, guide.includes(`\n| \`${field}\` |`), true)
  const blocks = [...guide.matchAll(/```json\n([\s\S]*?)```/g)].map(([, text]) => JSON.parse(text))
  expect('the record and the map in the guide', [blocks.length, problems(blocks[0]), mapProblems(blocks[1], blocks[0])], [2, [], []])
}

// ---- small pages: [what, record, html, differences, { map, states, failures, unseen }] ----
const root = (html, attributes = '') => `<div data-part="root" ${attributes}>${html}</div>`
const i = '<i data-part="a"></i>', b = '<b data-part="b"></b>'
const element = (name, body, form = false) => `<script>customElements.define('${name}', class extends HTMLElement { static formAssociated = ${form}; #i = this.attachInternals(); connectedCallback() { const i = this.#i; ${body} } })</script>`
const shadow = (html, mode = 'open', more = '') => `<script>document.querySelector('[data-part=root]').attachShadow({ mode: '${mode}'${more} }).innerHTML = '${html}'</script>`
const on = { states: { s: { part: 'root', source: '.on' } } }
const NEVER = 'state s: ".on" on root held in no look; open it with --states'
/** one part `a` made of this html, with these demands */
const one = (what, demands, html, found, more) => [what, record({ a: part('*', demands) }, more?.top), root(html), found.map((text) => `a (page) ${text}`), more]
const named = (what, name, html, found = []) => one(`name: ${what}`, { role: '?', content: '?', name }, html, found, { top: { focus: '?', label: '?', form: '?' } })
const holds = (what, content, html, found = []) => one(`content: ${what}`, { content }, `<div data-part="a">${html}</div>`, found)
const target = (field, what, value, html, found, parts = { a: part('*', { role: '?', name: '?', content: '?' }) }) => [`${field}: ${what}`, record(parts, { focus: '?', label: '?', form: '?', [field]: value }), root(html), found]
const TWO = { a: part('*', { name: '?', content: '?' }), b: part('*', { name: '?', content: '?' }) }
const related = (what, relation, html, found = [], to = { to: 'b' }, more = {}) => [`relation: ${what}`, record({ a: part('*', { name: '?', content: '?', relations: { [relation]: to } }), b: part('b', { name: '?', content: 'any' }) }, { focus: '?', label: '?', ...more.top }), root(html), found.map((text) => `a (page) ${relation}: ${text}`), more]
const B = '<b data-part="b" id="b">x</b>'

const PAGES = [
  // Which parts are there: count, when, lazy
  ['count: missing', record({ a: part('i') }), root(''), ['a (page) count: missing -> 1']],
  ['count: one by default', record({ a: part('i') }), root(i), []],
  ['count: two where one belongs', record({ a: part('i', own) }), root(i + i), ['a (component) count: 2 there -> 1']],
  ['count: exactly two', record({ a: part('i', { count: '2' }) }), root(i + i), []],
  ['count: at least one', record({ a: part('i', { count: '1..' }) }), root(i + i + i), []],
  ['count: at least one, none there', record({ a: part('i', { count: '1..' }) }), root(''), ['a (page) count: missing -> 1..']],
  ['count: one at most, none there', record({ a: part('i', { count: '0..1' }) }), root(''), [], { unseen: ['a'] }],
  ['count: one at most, two there', record({ a: part('i', { count: '0..1' }) }), root(i + i), ['a (page) count: 2 there -> 0..1']],
  ['count: open, none there', record({ a: part('i', { count: '?' }) }), root(''), [], { unseen: ['a'] }],
  ['count: open, two there', record({ a: part('i', { count: '?' }) }), root(i + i), []],
  ['count: in each part around it', record({ b: part('b', { count: '2' }), a: part('i', { in: 'b' }) }), root(`<b data-part="b">${i}</b><b data-part="b" id="empty"></b>`), ['a (page) count: missing -> 1'], { element: '#empty' }],
  ['count: in the whole root without in', record({ b: part('b', { count: '2' }), a: part('i', { count: '2' }) }), root(`<b data-part="b">${i}</b><b data-part="b">${i}</b>`), []],
  ['count: nothing about a part in one that is missing', record({ b: part('b'), a: part('i', { in: 'b' }) }), root(''), ['b (page) count: missing -> 1'], { unseen: ['a'] }],
  ['when: held and there', record({ a: part('i', { when: 's' }) }, on), root(i, 'class="on"'), []],
  ['when: held and missing', record({ a: part('i', { when: 's' }) }, on), root('', 'class="on"'), ['a (page) count: missing -> 1 while s']],
  ['when: not held and there', record({ a: part('i', { when: 's' }) }, on), root(i), ['a (page) count: 1 there -> 0 while not s'], { failures: [NEVER] }],
  ['when: not held and missing', record({ a: part('i', { when: 's' }) }, on), root(''), [], { failures: [NEVER], unseen: ['a'] }],
  ['when: open, and missing', record({ a: part('i', { when: '?' }) }), root(''), [], { unseen: ['a'] }],
  ['when: open, and there', record({ a: part('i', { when: '?' }) }), root(i), []],
  ['lazy: not made yet', record({ a: part('i', { ...own, lazy: true }) }), root(''), [], { unseen: ['a'] }],
  ['lazy: made twice', record({ a: part('i', { ...own, lazy: true }) }), root(i + i), ['a (component) count: 2 there -> 1']],
  // Pseudo-elements
  ...['::before', '::after'].map((which) => [`${which}: drawn`, record({ a: part(which) }), `<style>[data-part]${which} { content: 'x' }</style>${root('')}`, []]),
  ...['::before', '::after'].map((which) => [`${which}: not drawn`, record({ a: part(which) }), root(''), ['a (page) count: missing -> 1']]),
  ['::before: not displayed', record({ a: part('::before') }), `<style>[data-part]::before { content: 'x'; display: none }</style>${root('')}`, ['a (page) count: missing -> 1']],
  ['::before: of the part it is in', record({ b: part('b'), a: part('::before', { in: 'b' }) }), `<style>[data-part=root]::before { content: 'x' }</style>${root(b)}`, ['a (page) count: missing -> 1']],
  ['::before: drawn where it does not belong', record({ a: part('::before', { when: 's' }) }, on), `<style>[data-part]::before { content: 'x' }</style>${root('')}`, ['a (page) count: 1 there -> 0 while not s'], { failures: [NEVER] }],
  // Where a part is: in, at, tree
  ['in: outside', record({ b: part('b'), a: part('i', { in: 'b', count: '0..1' }) }), root(b + i), ['a (page) in: inside root -> inside b']],
  ['in: the nearest part counts', record({ b: part('b'), c: part('u', { in: 'b' }), a: part('i', { in: 'b', count: '0..1' }) }), root(`<b data-part="b"><u data-part="c">${i}</u></b>`), ['a (page) in: inside c -> inside b']],
  ['in: an element that is no part does not count', record({ b: part('b', { content: 'any' }), a: part('i', { in: 'b' }) }), root(`<b data-part="b"><u>${i}</u></b>`), []],
  ['in: one of two', record({ b: part('b'), c: part('u'), a: part('i', { in: 'b c', count: '0..1' }) }), root(`${b}<u data-part="c">${i}</u>`), []],
  ['in: none of two', record({ b: part('b'), c: part('u'), a: part('i', { in: 'b c', count: '0..1' }) }), root(`${b}<u data-part="c"></u>${i}`), ['a (page) in: inside root -> inside b or c']],
  ['in: open', record({ b: part('b'), a: part('i', { in: '?' }) }), root(`<b data-part="b">${i}</b>`), []],
  ['in: one element that is two parts', record({ b: part('b'), c: part('b'), a: part('i', { in: 'root', count: '0..1' }) }), root(`<b class="both">${i}</b>`), ['a (page) in: inside b and c -> inside root'], { map: { parts: { b: { selector: '.both' }, c: { selector: '.both' } } } }],
  ['at start: an element before it', record({ b: part('b'), a: part('i', { at: 'start' }) }), root(b + i), ['a (page) at: something comes before it -> at the start']],
  ['at start: text before it', record({ a: part('i', { at: 'start' }) }), root(`x${i}`), ['a (page) at: something comes before it -> at the start']],
  ['at start: space and a comment before it, a part behind it', record({ b: part('b'), a: part('i', { at: 'start' }) }), root(` <!-- x --> ${i}${b}`), []],
  ['at start: two parts', record({ b: part('b', { at: 'start' }), a: part('i', { at: 'start' }) }), root(b + i), []],
  ['at end: an element behind it', record({ b: part('b'), a: part('i', { at: 'end' }) }), root(i + b), ['a (page) at: something comes after it -> at the end']],
  ['at end: two parts, and one before them', record({ b: part('b', { at: 'end' }), a: part('i', { at: 'end' }), c: part('u') }), root(`<u data-part="c"></u>${i}${b}`), []],
  ['after: before it', record({ b: part('b'), a: part('i', { at: 'after b' }) }), root(i + b), ['a (page) at: before b -> after b']],
  ['after: behind it', record({ b: part('b'), a: part('i', { at: 'after b' }) }), root(b + i), []],
  ['after: another part around it', record({ b: part('b', { count: '2' }), c: part('u', { count: '2' }), a: part('i', { at: 'after b', count: '2' }) }), root(`<u data-part="c">${b}${i}</u><u data-part="c">${b}${i}</u>`), []],
  ['tree: light where shadow belongs', record({ a: part('i', { tree: 'shadow' }) }), root(i), ['a (page) tree: light -> shadow']],
  ['tree: shadow where light belongs', record({ a: part('i', { tree: 'light' }) }), root('') + shadow(i), ['a (page) tree: shadow -> light']],
  ['tree: a closed shadow tree', record({ a: part('i', { tree: 'shadow' }) }), root('') + shadow(i, 'closed'), []],
  ['tree: a root in a shadow tree and its part', record({ a: part('i', { tree: 'light' }) }), `<div id="h"></div><script>document.querySelector('#h').attachShadow({ mode: 'open' }).innerHTML = '${root(i)}'</script>`, []],
  // What a part is: element and role
  ['element: another', record({ a: part('u') }), root(i), ['a (page) element: i -> u']],
  ['element: none of two', record({ a: part('u b') }), root(i), ['a (page) element: i -> u or b']],
  ['element: one of two', record({ a: part('u i') }), root(i), []],
  ['element: any', record({ a: part('*') }), root(i), []],
  one('role: another', { role: 'img' }, '<i data-part="a" role="list"></i>', ['role: list -> img']),
  one('role: none given', { role: 'img' }, i, ['role: none given -> img']),
  one('role: one given where none belongs', {}, '<i data-part="a" role="list"></i>', ['role: list -> none given']),
  one('role: the native one is not a given one', { name: 'content', content: 'text' }, '<button data-part="a" tabindex="-1">x</button>', []),
  one('role: open', { role: '?' }, '<i data-part="a" role="list"></i>', []),
  one('role: through ElementInternals', { role: 'list' }, '<x-a data-part="a"></x-a>', [], { after: element('x-a', "i.role = 'list'") }),
  // Where the name comes from
  named('aria-labelledby', 'aria-labelledby', '<p id="n">x</p><i data-part="a" aria-labelledby="n" aria-label="y"></i>'),
  named('aria-labelledby that names nothing falls through', 'aria-label', '<i data-part="a" aria-labelledby="gone" aria-label="y"></i>'),
  named('aria-label before a label', 'aria-label', '<label for="f">x</label><input id="f" data-part="a" aria-label="y">'),
  named('an empty aria-label is none', 'none', '<i data-part="a" aria-label=" "></i>'),
  named('a label before the title', 'label', '<label for="f">x</label><input id="f" data-part="a" title="y">'),
  named('a caption', 'label', '<table data-part="a"><caption>x</caption></table>'),
  named('content before the title', 'content', '<button data-part="a" title="y">x</button>'),
  named('the picture in a button', 'content', '<button data-part="a"><img alt="x"></button>'),
  named('an empty button', 'title', '<button data-part="a" title="y"></button>'),
  named('nothing', 'none', '<i data-part="a">x</i>'),
  named('a role that takes no name from its content', 'none', '<button data-part="a" role="group">x</button>'),
  named('any', 'any', '<i data-part="a" title="y"></i>'),
  named('any, and there is none', 'any', '<i data-part="a">x</i>', ['name: named by none -> named by any']),
  named('another', 'label', '<i data-part="a" aria-label="y"></i>', ['name: named by aria-label -> named by label']),
  named('open', '?', '<i data-part="a" aria-label="y"></i>'),
  ...['button', 'cell', 'checkbox', 'columnheader', 'gridcell', 'heading', 'link', 'menuitem', 'menuitemcheckbox', 'menuitemradio', 'option', 'radio', 'row', 'rowheader', 'switch', 'tab', 'tooltip', 'treeitem'].map((role) => named(`role ${role} takes it from its content`, 'content', `<i data-part="a" role="${role}">x</i>`)),
  ...['<a href="?" data-part="a">x</a>', '<button data-part="a">x</button>', ...[1, 2, 3, 4, 5, 6].map((n) => `<h${n} data-part="a">x</h${n}>`), '<select><option data-part="a">x</option></select>', '<details><summary data-part="a">x</summary></details>', '<table><tr><td data-part="a">x</table>', '<table><tr><th data-part="a">x</table>', '<table><tr data-part="a"><td>x</table>'].map((html) => named(`${html} takes it from its content`, 'content', html)),
  named('an anchor without href does not', 'none', '<a data-part="a">x</a>'),
  // What a part may hold
  holds('nothing', 'none', ' <!-- x --> '),
  holds('text where nothing belongs', 'none', ' some text ', ['content: holds "some text" -> nothing but parts']),
  holds('a long text is cut', 'none', 'y'.repeat(60), [`content: holds "${'y'.repeat(40)}" -> nothing but parts`]),
  holds('an element where nothing belongs', 'none', '<u></u>', ['content: holds <u> -> nothing but parts']),
  holds('an element where text belongs', 'text', 'x<u></u>', ['content: holds <u> -> text and parts']),
  holds('text where text belongs', 'text', 'x'),
  holds('elements where they belong', 'static', '<u>x</u>'),
  holds('a control where it does not belong', 'static', '<u>x</u><s><input></s><button></button>', ['content: holds <input> -> nothing to operate but parts']),
  holds('a tree item to operate', 'static', '<u role="treeitem"></u>', ['content: holds <u role="treeitem"> -> nothing to operate but parts']),
  holds('a control where anything goes', 'any', '<button></button>'),
  holds('open', '?', '<button></button>'),
  ...['script', 'style', 'template'].map((name) => holds(`a ${name} is no content`, 'none', `<${name}> </${name}>`)),
  ['content: a part inside and what it holds', record({ a: part('div'), b: part('b', { content: 'any' }) }), root('<div data-part="a"><b data-part="b">x<input></b></div>'), []],
  ['content: in a shadow tree', record(empty), root('') + shadow('<u></u>'), ['root (page) content: holds <u> -> nothing but parts']],
  ['content: of a shadow host', record(empty), root('<u></u>') + shadow(''), ['root (page) content: holds <u> -> nothing but parts']],
  ['content: a slot is none, its fallback is', record(empty), root('') + shadow('<slot>x</slot>'), ['root (page) content: holds "x" -> nothing but parts']],
  // Attributes, with their own owner
  one('attrs: missing', { attrs: { title: {} } }, i, ['attrs.title: missing -> any value']),
  one('attrs: any value', { name: 'title', attrs: { title: {} } }, '<i data-part="a" title="x"></i>', []),
  one('attrs: an empty value is one', { attrs: { hidden: { value: '' } } }, '<i data-part="a" hidden></i>', []),
  one('attrs: another value', { attrs: { lang: { value: 'en' } } }, '<i data-part="a" lang="pt"></i>', ['attrs.lang: "pt" -> "en"']),
  one('attrs: the value', { attrs: { lang: { value: 'en' } } }, '<i data-part="a" lang="en"></i>', []),
  ['attrs: missing, by its own owner', record({ a: part('i', { attrs: { tabindex: { value: '0', owner: 'component' } } }) }), root(i), ['a (component) attrs.tabindex: missing -> "0"']],
  // Relations
  ...['aria-labelledby', 'aria-describedby', 'aria-controls', 'aria-owns', 'aria-activedescendant', 'aria-errormessage'].flatMap((name) => [
    related(`${name} to the part`, name, `<i data-part="a" ${name}="b"></i>${B}`),
    related(`${name} to another element`, name, `<i data-part="a" ${name}="x"></i>${B}<u id="x"></u>`, ['to something that is no part -> to b']),
    related(`${name} to nothing that exists`, name, `<i data-part="a" ${name}="gone"></i>${B}`, ['names "gone", which does not exist -> to b']),
    related(`${name} is missing`, name, i + B, ['missing -> to b']),
  ]),
  related('to several, one of them the part', 'aria-describedby', `<i data-part="a" aria-describedby="r b"></i><b data-part="b" id="b"><u id="r"></u></b>`),
  related('to another part', 'aria-controls', `<i data-part="a" id="a" aria-controls="a"></i>${B}`, ['to a -> to b']),
  related('by element reference', 'aria-errormessage', i + B + "<script>document.querySelector('[data-part=a]').ariaErrorMessageElements = [document.querySelector('#b')]</script>"),
  related('empty', 'aria-controls', `<i data-part="a" aria-controls=""></i>${B}`, ['to nothing -> to b']),
  related('for', 'for', `<label data-part="a" for="b"></label>${B}`),
  related('for that is missing', 'for', `<label data-part="a"></label>${B}`, ['missing -> to b']),
  related('for that names nothing', 'for', `<label data-part="a" for="gone"></label>${B}`, ['names "gone", which does not exist -> to b']),
  related('a label around its control', 'for', '<label data-part="a"><input class="c"></label>', [], { to: 'b' }, { map: { parts: { b: { selector: '.c' } } }, top: { focus: '?' }, element: 'input' }),
  related('not needed in this state', 'aria-controls', i + B, [], { to: 'b', when: 's' }, { top: on, failures: [NEVER] }),
  related('needed in this state', 'aria-controls', `<i data-part="a"></i>${B}`, ['missing -> to b'], { to: 'b', when: 's' }, { top: { states: { s: { part: 'b', source: 'b' } } } }),
  related('open when', 'aria-controls', i + B, [], { to: 'b', when: '?' }),
  // Focus
  target('focus', 'an element that cannot take it', 'a', i, ['a (page) focus: cannot take focus -> focus on a']),
  target('focus', 'tabindex -1', 'a', '<i data-part="a" tabindex="-1"></i>', []),
  target('focus', 'a control', 'a', '<input data-part="a">', []),
  target('focus', 'an anchor without href', 'a', '<a data-part="a">x</a>', ['a (page) focus: cannot take focus -> focus on a']),
  target('focus', 'an editable element', 'a', '<p data-part="a" contenteditable>x</p>', []),
  target('focus', 'an element in an editable one', 'a', '<div contenteditable><p data-part="a">x</p></div>', ['a (page) focus: cannot take focus -> focus on a']),
  [...target('focus', 'a root that hands it on', 'root', '', [], {}).slice(0, 2), root('') + shadow('<input>', 'open', ', delegatesFocus: true'), []],
  target('focus', 'one of two that cannot take it', 'a b', `<i data-part="a" tabindex="0"></i>${b}`, ['b (page) focus: cannot take focus -> focus on b'], TWO),
  target('focus', 'a tab stop where none belongs', null, '<i data-part="a" tabindex="0"></i>', ['a (page) focus: is a tab stop -> no part for focus']),
  target('focus', 'no tab stop where none belongs', null, '<i data-part="a" tabindex="-1"></i>', []),
  target('focus', 'another tab stop besides it', 'a', '<i data-part="a" tabindex="0"></i><b data-part="b" tabindex="0"></b>', [], TWO),
  target('focus', 'open', '?', '<i data-part="a" tabindex="0"></i>', []),
  // Label
  target('label', 'a control', 'a', '<input data-part="a">', []),
  target('label', 'an element that cannot be labelled', 'a', i, ['a (page) label: cannot be labelled -> label on a']),
  target('label', 'a hidden input', 'a', '<input type="hidden" data-part="a">', ['a (page) label: cannot be labelled -> label on a']),
  [...target('label', 'a form-associated element', 'a', '<x-a data-part="a"></x-a>', []), { after: element('x-a', '', true) }],
  [...target('label', 'an element that is not form-associated', 'a', '<x-a data-part="a"></x-a>', ['a (page) label: cannot be labelled -> label on a']), { after: element('x-a', '') }],
  target('label', 'on another part', 'a', '<input data-part="a"><label for="b">x</label><b data-part="b" id="b"></b>', ['b (page) label: a label points to it -> label on a'], TWO),
  target('label', 'on a part where none belongs', null, '<label><input data-part="a"></label>', ['a (page) label: a label points to it -> no part for label']),
  target('label', 'on something that is no part', null, `<label for="x">x</label><input id="x">${i}`, []),
  target('label', 'open', '?', '<label><input data-part="a"></label>', []),
  // Form value
  ...['<input data-part="a">', '<select data-part="a"></select>', '<textarea data-part="a"></textarea>', '<button data-part="a"></button>'].map((html) => target('form', html, 'a', html, [])),
  [...target('form', 'a form-associated element', 'a', '<x-a data-part="a"></x-a>', []), { after: element('x-a', '', true) }],
  target('form', 'an element that submits nothing', 'a', i, ['a (page) form: cannot submit a value -> form on a']),
  target('form', 'a second one', 'a', '<input data-part="a" name="a"><input data-part="b" name="b">', ['b (page) form: submits a value -> form on a'], TWO),
  target('form', 'one where none belongs', null, '<input data-part="a" name="a">', ['a (page) form: submits a value -> no part for form']),
  target('form', 'a control without a name', null, '<input data-part="a">', []),
  target('form', 'a name on an element that is no field', null, '<i data-part="a" name="x"></i>', []),
  ...['<button data-part="a" name="x"></button>', '<button data-part="a" type="button" name="x"></button>', '<input data-part="a" type="reset" name="x">', '<input data-part="a" type="image" alt="" name="x">'].map((html) => target('form', `${html} is no value`, null, html, [])),
  target('form', 'open', '?', '<input data-part="a" name="a">', []),
  // Tab stops
  ['tab stops: two where one belongs', record({}, { tabStops: '1', focus: '?' }), root('', 'tabindex="0"').replace('></div>', '><input></div>'), ['root (page) tabStops: 2 tab stops -> 1']],
  ['tab stops: not what is hidden, outside, or in a nested one', record({ a: part('div', { content: 'any' }) }, { tabStops: '0' }), `${root(`<div data-part="a"><input hidden></div>`)}<input>`, []],
  ['tab stops: radios of one name, and an editable element', record({ a: part('div', { content: 'any' }) }, { tabStops: '2' }), root('<div data-part="a"><input type="radio" name="r"><input type="radio" name="r"><p contenteditable>x</p></div>'), []],
  ['tab stops: a range', record({ a: part('div', { content: 'any' }) }, { tabStops: '0..1' }), root('<div data-part="a"><input></div>'), []],
  // A component inside its own kind, states, order
  ['nested: each has its own parts', record({ a: part('i'), c: part('u', { content: 'any', count: '0..1' }) }, { tabStops: '0..1' }), root(`${i}<u data-part="c"><div data-part="root" id="inner"></div></u>`), ['a (page) count: missing -> 1'], { element: '#inner' }],
  ['nested: the inner one does not lend its parts', record({ a: part('i'), c: part('u', { count: '0..1' }) }), root(`<u data-part="c">${root(i)}</u>`, 'id="outer"'), ['a (page) count: missing -> 1', 'c (page) content: holds <div data-part="root"> -> nothing but parts'], { element: '#outer' }],
  ['nested: tab stops', record({ c: part('u', { content: 'any', count: '0..1' }) }, { tabStops: '0..1', focus: '?' }), root(`<u data-part="c" tabindex="0"><div data-part="root" tabindex="0"></div></u>`), []],
  ['nested: the inner one is content', record({ c: part('u', { content: 'text', count: '0..1' }) }), root(`<u data-part="c"><div data-part="root" id="inner"></div></u>`), ['c (page) content: holds <div data-part="root" id="inner"> -> text and parts']],
  ['state: its source on another part', record({ a: part('i', { attrs: { class: {} } }) }, on), root('<i data-part="a" class="on"></i>'), [], { failures: [NEVER] }],
  ['state: a source that is no selector', record({}, { states: { s: { part: 'root', source: '[' } } }), root(''), [], { failures: ['state "as loaded": ', 'state s: "[" on root held in no look; open it with --states'] }],
  ['state: held in a later look', record({ a: part('i', { when: 's' }) }, on), `x${root('')}`, [], { states: [{ name: 'open', do: [{ eval: `const r = document.querySelector('[data-part=root]'); r.className = 'on'; r.innerHTML = '${i}'` }], shows: 'body' }] }],
  ['no root', record({}), '<p>x</p>', [], { failures: ['state "as loaded": no element matches the root, [data-part="root"]'] }],
  ['missing and moved parts come first', record({ a: part('u'), b: part('b') }), root(i), ['b (page) count: missing -> 1', 'a (page) element: i -> u']],
]

// ---- where the first record of an example says less than the one by hand, because its one page shows less ----
const DRAFTS = {
  combobox: [], 'combobox-textarea': [], tree: [], pad: [],
  grid: ['head-row (page) name: any | content', 'row (page) name: any | content', 'cell (page) name: any | content', 'column (page) focus: cell column | column'],
  menu: ['mark (component) part: there | missing', 'check (page) in: popup set | popup'],
  field: ['control (page) element: input select textarea | input'],
}
// ---- first records: [what, html, what the record must hold, "part" or "part.field", more] ----
const FIRST = [
  ['what a page cannot say', root(i), { root: { element: 'div', owner: '?', role: null, name: 'none', content: '?' }, a: { in: 'root', count: '?', element: 'i', owner: '?', role: null, name: 'none', content: '?' } }],
  ['an empty data-part is no part', root(`${i}<i data-part=""></i>`), { 'a.count': '?', '': undefined }],
  ['nothing takes focus, a label or a value', root(i), { focus: null, label: null, form: null, tabStops: '0' }],
  ['a control without label and name', root('<input data-part="a" tabindex="-1">'), { focus: '?', label: '?', form: '?', tabStops: '0' }],
  ['a control with both', root('<label data-part="b"><input data-part="a" name="x"></label>'), { focus: 'a', label: 'a', form: 'a', tabStops: '1' }],
  ['several of them', root('<label data-part="b"><input data-part="a" name="x"></label><label data-part="b"><input data-part="c" name="y"></label>'), { focus: 'a c', label: 'a c', form: 'a c', tabStops: '2' }],
  ['tab stops that vary', root('') + root('<input>') + root('<input><input>'), { tabStops: '0..2' }],
  ['elements, places and roles that vary', root('<b data-part="b"><i data-part="a" role="img" title="x"></i></b><u data-part="a" role="list"></u>'), { a: { in: 'b root', count: '?', element: 'i u', owner: '?', role: '?', name: '?', content: '?' } }],
  ['a part in some instances only', root(i) + root(''), { 'a.when': '?' }],
  ['a part in every instance', root(i) + root(i), { 'a.when': undefined }],
  ['a part in some states only', `x${root('')}`, { 'a.when': '?', 'root.when': undefined }, { states: [{ name: 'open', do: [{ eval: `document.querySelector('[data-part=root]').innerHTML = '${i}'` }] }], marked: ['root', 'a'] }],
  ['a shadow tree', root('') + shadow(i), { 'a.tree': 'shadow', 'root.tree': undefined }],
  ['both trees', root(i) + shadow(i), { 'a.tree': undefined }],
  ['a relation', root(`<i data-part="a" aria-controls="b"></i>${B}`), { 'a.relations': { 'aria-controls': { to: 'b' } }, 'b.relations': undefined }],
  ['one relation of two elements', root(`<i data-part="a" aria-controls="b"></i><i data-part="a" aria-controls="b"></i>${B}`), { 'a.relations': { 'aria-controls': { to: 'b' } } }],
  ['a relation that is not always there', root(`<i data-part="a" aria-controls="b"></i>${i}${B}`), { 'a.relations': { 'aria-controls': { to: 'b', when: '?' } } }],
  ['a relation that sometimes leads nowhere', root(`<i data-part="a" aria-controls="b"></i><i data-part="a" aria-controls="gone"></i>${B}`), { 'a.relations': { 'aria-controls': { to: 'b', when: '?' } } }],
  ['a relation to no part', root('<i data-part="a" aria-controls="x"></i><b id="x"></b>'), { 'a.relations': undefined }],
  ['a relation to several parts', root(`<i data-part="a" aria-describedby="b c"></i>${B}<u data-part="c" id="c"></u>`), { 'a.relations': undefined }],
  ['a relation that leads nowhere', root('<i data-part="a" aria-controls="gone"></i>'), { 'a.relations': undefined }],
]
// ---- a component as a ui-frameworks manifest describes it, with every structural field: role, focus own, tabindex,
// formAssociated, states; parts of kind root, author, element and pseudo, with tag, at, lazy, attrs, when and pseudo ----
const KIT = record({
  root: part('x-button', { role: 'button', name: 'content', content: 'text', attrs: { tabindex: { value: '0', owner: 'component' } } }),
  icon: part('*', { at: 'start', count: '0..1', attrs: { 'aria-hidden': { value: 'true' } } }),
  submit: part('button', { ...own, at: 'end', lazy: true, when: 'submit', attrs: { type: { value: 'submit' }, hidden: { value: '' }, tabindex: { value: '-1' } } }),
  mark: part('::before', own),
}, { focus: 'root', form: 'root', tabStops: '1', states: { disabled: { part: 'root', source: '[aria-disabled=true]' }, submit: { part: 'root', source: '[type=submit]' } } })
const kit = (attributes, submit = '<button data-part="submit" type="submit" hidden tabindex="-1"></button>') => `<style>x-button::before { content: '' }</style><x-button ${attributes}><svg data-part="icon" aria-hidden="true"></svg>Save${submit}</x-button>${element('x-button', "i.role = 'button'; this.tabIndex = 0", true)}`
PAGES.push(
  ['a kit component', KIT, kit('type="submit"') + kit('aria-disabled="true"', '').split('<script>')[0], [], { map: { root: 'x-button' } }],
  ['a kit component, its lazy part not made yet', KIT, kit('type="submit" aria-disabled="true"', ''), [], { map: { root: 'x-button' }, unseen: ['submit'] }],
  ['a kit component, its part there in the wrong state', KIT, kit('aria-disabled="true"') , ['submit (component) count: 1 there -> 0 while not submit'], { map: { root: 'x-button' }, failures: ['state submit: "[type=submit]" on root held in no look; open it with --states'] }],
)
const sentence = (found) => `${found.part} (${found.owner}) ${found.field}: ${found.is} -> ${found.expected}`
const url = (html) => `data:text/html,${encodeURIComponent(`<!doctype html><html lang="en"><meta charset="utf-8"><title>case</title>${html}`)}`

// Where a part sits is independent of what it contains and who submits the value.
const composites = [
  ['icon', 'prefix', 'value', 'suffix', 'trailing-icon'],
  ['prefix', 'value', 'trailing-icon'],
  ['icon', 'value', 'suffix'],
  ['icon', 'trigger', 'value', 'suffix'],
]
let tagMenu
for (const names of composites) {
  const parts = {}, menu = names.includes('trigger')
  const html = names.map((name, i) => {
    const region = i < names.indexOf('value') ? 'start' : name === 'value' ? 'main' : 'end'
    const where = { region, in: 'root', ...(name === 'prefix' && i ? { at: 'after icon' } : {}) }
    if (name === 'value') {
      parts.value = part('input', { ...where, name: 'label' })
      return '<input data-part="value" id="query" name="q" value="query">'
    }
    if (name === 'trigger') {
      parts.trigger = part('button', { ...where, at: 'after icon', name: 'content', content: 'static', attrs: { type: { value: 'button' } } })
      return '<button type="button" data-part="trigger" aria-haspopup="menu" aria-expanded="false">Tag</button>'
    }
    parts[name] = part('span', { ...where, content: 'text' })
    return `<span data-part="${name}"${name.includes('icon') ? ' aria-hidden="true"' : ''}>${name}</span>`
  }).join('')
  const against = record(parts, { focus: menu ? 'trigger value' : 'value', form: 'value', label: 'value', tabStops: menu ? '2' : '1' })
  const field = `<form><label for="query">Search</label>${root(html)}</form>`
  expect(`regions: ${names.join('/')}`, problems(against), [])
  PAGES.push([`regions: ${names.join('/')}`, against, field, []])
  if (menu) tagMenu = field
}
const bands = record({ a: part('i', { region: 'main' }), b: part('b', { region: 'end' }) })
PAGES.push(['an end before main', bands, root(b + i), ['a (page) region: after b -> in main before end']])
expect('region does not name content', problems(record({ a: part('i', { region: 'icon' }) })).length, 1)
expect('a changed band is a record difference', compareRecords(bands, record({ a: part('i', { region: 'start' }), b: bands.parts.b })).map((r) => r.field), ['region'])

async function menuOrder(browser, engine) {
  const page = await browser.newPage()
  try {
    for (const dir of ['ltr', 'rtl']) {
      await page.goto(url(`<div dir="${dir}">${tagMenu}</div>`))
      for (const name of ['trigger', 'value']) {
        await page.keyboard.press(engine === 'webkit' ? 'Alt+Tab' : 'Tab')
        expect(`${engine} ${dir}: Tab to ${name}`, await page.evaluate(() => document.activeElement.dataset.part), name)
      }
      expect(`${engine} ${dir}: external label`, await page.getByRole('textbox', { name: 'Search' }).count(), 1)
      expect(`${engine} ${dir}: only the input submits`, await page.evaluate(() => [...new FormData(document.forms[0])]), [['q', 'query']])
    }
  } finally { await page.close() }
}


async function withBrowser(browser, engine, project) {
  await menuOrder(browser, engine)
  const look = (against, target, { map, states } = {}) => partsOn(browser, { url: target, states, timeout: 1500 }, () => selectorsFor(partsOnPage(against), map), against.states)
  for (const [what, against, html, found, more = {}] of PAGES) {
    const change = structuredClone(against)
    if (more.element === 'input') change.parts.b.element = 'input'
    // `after`: scripts outside the root, so that they are no content of it
    const { looks, failures } = await look(change, url(html + (more.after ?? '')), more), seen = comparePage(change, looks)
    expect(`${engine} ${what}`, [seen.differences.map(sentence), [...failures.map((failure, n) => failure.slice(0, more.failures?.[n]?.length)), ...seen.failures], seen.unseen], [found, more.failures ?? [], more.unseen ?? []])
    if (more.element?.startsWith('#')) expect(`${engine} ${what}: which element`, seen.differences[0]?.element, more.element)
  }

  for (const [what, html, holds, more = {}] of FIRST) {
    const { looks, failures } = await partsOn(browser, { url: url(html), states: more.states }, (marked) => selectorsFor(more.marked ?? marked))
    const made = draft(looks), get = (path) => made[path] !== undefined ? made[path] : path.split('.').reduce((value, key) => value?.[key], made.parts)
    expect(`${engine} first record: ${what}`, [failures, problems(made), Object.keys(holds).map((path) => [path, get(path)])], [[], [], Object.entries(holds)])
  }

  // The record and the map of the guide, on a page as the guide describes it.
  const [told, where] = [...readFileSync(join(HERE, '..', 'references', 'parts-record.md'), 'utf8').matchAll(/```json\n([\s\S]*?)```/g)].map(([, text]) => JSON.parse(text))
  const box = (invalid, error) => `<div class="email-box"><label data-part="label" for="e">Email</label><input id="e" name="e" aria-invalid="${invalid}" aria-errormessage="m">${error}</div>`
  const inGuide = await look(told, url(box('false', '') + box('true', '<p data-part="message" id="m">Write an address.</p>').replaceAll('"e"', '"f"')), { map: where })
  expect(`${engine} the record and the map of the guide`, [inGuide.failures, comparePage(told, inGuide.looks)], [[], { differences: [], failures: [], unseen: [] }])

  // Each example passes as it is, and fails when its page is broken in the last of its states.
  for (const [name, hasStates, hasMap, breaks] of EXAMPLES) {
    const against = read(example(`${name}.json`)), map = hasMap ? read(example(`${name}.map.json`)) : {}, states = hasStates ? read(example(`${name}.states.json`)) : []
    const page = address(example(`${name}.html`)), whole = await look(against, page, { map, states })
    expect(`${engine} example ${name}`, [whole.looks.length, whole.failures, comparePage(against, whole.looks)], [states.length + 1, [], { differences: [], failures: [], unseen: [] }])
    const last = states.at(-1) ?? { do: [] }
    for (const [what, js, found] of breaks) {
      const { looks, failures } = await look(against, page, { map, states: [{ name: 'broken', do: [...last.do, { eval: js }] }] })
      const first = comparePage(against, looks.slice(1)).differences[0]
      expect(`${engine} example ${name}: ${what}`, [failures, first && `${first.part} (${first.owner}) ${first.field}: ${first.is}`], [[], found])
    }
    // The first record of the page: no difference from the page it was taken from, and none from the one written by hand
    // in the fields both state, but for what this one page shows less of (DRAFTS).
    const { looks } = await partsOn(browser, { url: page, states }, (marked) => selectorsFor(hasMap ? Object.keys(map.parts) : marked, map)), made = draft(looks)
    expect(`${engine} example ${name}: its first record`, [problems(made), comparePage(made, looks).differences], [[], []])
    expect(`${engine} example ${name}: its first record beside the one by hand`, compareRecords(against, made).filter(({ second }) => second !== undefined).map(line), DRAFTS[name])
  }

  // The commands with a browser: exit codes and output.
  const compare = (...args) => run('compare-record.mjs', args[0], project, ...args.slice(1), '--engine', engine), first = (...args) => run('draft-record.mjs', project, ...args, '--engine', engine)
  const menu = [example('menu.json'), example('menu.html')], states = ['--states', example('menu.states.json')], map = ['--map', example('menu.map.json')]
  const passed = compare(...menu, ...states, ...map)
  expect(`${engine} command: a page that agrees`, [passed.status, passed.stdout], [0, '0 difference(s), 0 failure(s), 0 open value(s)\n'])
  const unmapped = compare(...menu, ...states)
  expect(`${engine} command: the same page without its map`, [unmapped.status, unmapped.stdout.split('\n')[0]], [1, 'FAILED   state "as loaded": no element matches the root, [data-part="root"]'])
  const closed = compare(...menu, ...map)
  expect(`${engine} command: a state nobody opened`, [closed.status, closed.stdout.split('\n')[0]], [1, 'FAILED   state open: "[aria-expanded=true]" on trigger held in no look; open it with --states'])
  const small = put('small.json', record({ a: part('u', own), b: part('b'), c: part('i', { count: '0..1' }) }, { label: '?' })), broken = put('small.html', `<!doctype html>x${root(i)}`)
  const again = put('again.json', [{ name: 'again', do: [], shows: 'body' }]), failed = compare(small, broken, '--states', again)
  expect(`${engine} command: a page that differs, in two states`, [failed.status, failed.stdout], [1, `FIRST    b (owner: page): count
  element:  html > body > div
  is:       missing
  expected: 1
  states:   as loaded, again
ALSO     a (owner: component): element
  element:  html > body > div > i
  is:       i
  expected: u
  states:   as loaded, again
OPEN     label: nobody has decided it, so it was not compared
not on the page, so not checked: c
2 difference(s), 0 failure(s), 1 open value(s)
`])
  const undecided = compare(put('open.json', record({ a: part('i', { owner: '?' }) })), broken)
  expect(`${engine} command: an open value alone`, [undecided.status, undecided.stdout.split('\n')[0]], [1, 'OPEN     a.owner: nobody has decided it, so it was not compared'])
  const json = compare(small, broken, '--json')
  expect(`${engine} command: a page as JSON`, [json.status, printed(json).differences[0], printed(json).open], [1, { part: 'b', owner: 'page', field: 'count', element: 'html > body > div', is: 'missing', expected: '1', states: ['as loaded'] }, ['label']])
  const slow = compare(...menu, ...map, '--timeout', '1', ...states)
  expect(`${engine} command: --timeout`, [slow.status, slow.stdout.startsWith('FAILED   state "open": ')], [1, true])
  const made = first(example('menu.html'), ...states, ...map)
  expect(`${engine} command: a first record`, [made.status, Object.keys(printed(made).parts), made.stderr.split('\n')[0], made.stderr.includes('\nto decide: label, form, root.owner, root.content, trigger.count,')], [0, ['root', 'trigger', 'popup', 'item', 'line', 'check', 'set', 'choice'], 'looked at: as loaded, open', true])
  const byMark = first(broken)
  expect(`${engine} command: a first record by data-part`, [byMark.status, Object.keys(printed(byMark).parts)], [0, ['root', 'a']])
  const shut = first(example('menu.html'), ...map, '--states', put('never.json', [{ name: 'never', do: [], shows: '#gone' }]), '--timeout', '100')
  expect(`${engine} command: no first record when a state does not open`, [shut.status, shut.stdout, shut.stderr], [1, '', 'FAILED   state "never": "#gone" finds no visible element\n'])
  const capital = first(put('capital.html', root('<i data-part="menuItem"></i>')))
  expect(`${engine} command: a name that a record cannot hold`, [capital.status, capital.stdout, capital.stderr.startsWith('the names on this page do not make a record; give each part a name in a map: the name "menuItem"')], [2, '', true])
}

try {
  withoutBrowser()
  const [project, engines = 'chromium'] = process.argv.slice(2)
  if (project) {
    const playwright = playwrightFrom(project)
    for (const engine of engines.split(',')) {
      const browser = await launch(playwright, engine), before = bad
      try {
        await withBrowser(browser, engine, project)
        console.log(`${engine} ${browser.version()}: ${bad === before ? 'every case as expected' : `${bad - before} case(s) not as expected`}`)
      } finally { await browser.close() }
    }
  }
  console.log(`check-records: ${ran} cases, ${bad} bad${project ? '' : ' (without a browser)'}`)
  process.exitCode = bad ? 1 : 0
} catch (error) {
  if (!(error instanceof CannotRun)) throw error
  console.error(`${error.message}\nusage: node scripts/check-records.mjs [<project-with-playwright> [chromium,firefox,webkit]]`)
  process.exitCode = 2
} finally { rmSync(temporary, { recursive: true, force: true }) }
