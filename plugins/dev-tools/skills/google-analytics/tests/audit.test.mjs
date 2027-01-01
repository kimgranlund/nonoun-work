import assert from 'node:assert/strict'
import { spawn, spawnSync } from 'node:child_process'
import { mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:http'
import os from 'node:os'
import path from 'node:path'
import test from 'node:test'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { audit, blank, readFolder, readSite } from '../scripts/audit.mjs'
import { checkPlan, nameProblem } from '../scripts/plan.mjs'

const here = path.dirname(fileURLToPath(import.meta.url))
const script = path.join(here, '../scripts/audit.mjs')
const example = path.join(here, '../examples/site')
const goodPlan = () => JSON.parse(readFileSync(path.join(example, 'plan.json'), 'utf8'))

const read = (files) => ({ files: Object.entries(files).map(([rel, text]) => ({ rel, text })), left: [] })
const report = (files, plan) => audit(read(files), plan).text
const section = (text, title) => text.split(`## ${title}`)[1].split('\n## ')[0].trim()
const event = (text, name) => { const from = text.indexOf(`- \`${name}\``); return from < 0 ? null : text.slice(from).split(/\n- |\n\n/)[0] }
const js = (code, plan) => report({ 'a.js': code }, plan)
const cli = (...args) => spawnSync(process.execPath, [script, ...args], { encoding: 'utf8' })

test('tags: each kind of ID, and what loads them', () => {
  const tags = section(report({ 'index.html': `<script async src="https://www.googletagmanager.com/gtag/js?id=G-ABCDEF1234"></script>
<script>gtm('GTM-ABC123'); old('UA-12345-1'); ads('AW-123456789'); tag('GT-ABC1234')</script><script src="https://www.googletagmanager.com/gtm.js"></script>` }), 'Tags')
  for (const part of ['`G-ABCDEF1234` index.html:1: a GA4 stream', '`GTM-ABC123` index.html:2: a Tag Manager container', '`UA-12345-1` index.html:2: the old Analytics',
    '`AW-123456789` index.html:2: Google Ads', '`GT-ABC1234` index.html:2: a Google tag', 'loads gtag/js index.html:1', 'loads gtm.js index.html:2']) assert.ok(tags.includes(part), part)
  assert.equal(section(report({ 'a.tsx': 'let a = <GoogleAnalytics gaId={id} />\nlet b = <GoogleTagManager gtmId={id} />' }), 'Tags'), '- component GoogleAnalytics a.tsx:1: loads a tag\n- component GoogleTagManager a.tsx:2: loads a tag')
  assert.equal(section(js('let a = 1'), 'Tags'), '- none in 1 pages and scripts')
})

test('a comment is not code, in a page or a script', () => {
  const text = report({ 'index.html': `<!-- G-AAAAAAAA11 --><!-- <button>Accept</button> --><script>// gtag('event', 'alpha')
/* gtag('event', 'beta') G-BBBBBBBB22 */</script>`, 'b.js': "// gtag('event','gamma')\nlet u = 'https://x.y'; gtag('event', 'four')" })
  assert.doesNotMatch(text, /AAAAAAAA11|BBBBBBBB22|Accept|alpha|beta|gamma/)
  assert.match(section(text, 'Events'), /^- `four` b\.js:2/)
})

test('consent: the commands with their values, and the controls', () => {
  const text = section(report({ 'index.html': `<script>gtag('consent', 'default', {analytics_storage: 'denied'}); gtag('set', {cookie_path: '/a/'}); gtag('config', 'G-ABCDEF1234')</script>
<button>Accept</button><button>Allow all</button><button>I agree</button><button>Agree</button><button>Decline</button><button>Reject</button><button>Deny</button><button>Refuse</button>
<a class="cookie-link">x1</a><input name="consent"><label>Analytics</label><summary>Tracking</summary><button data-opt-out>x2</button><button>Buy</button>` }), 'Consent')
  for (const part of ["'consent', 'default', {analytics_storage: 'denied'}", "'set', {cookie_path: '/a/'}", "'config', 'G-ABCDEF1234'", '>Accept', '>Allow all', '>Agree', '>Decline',
    '>Reject', '>Deny', '>Refuse', 'cookie-link', 'name="consent"', '>Analytics', '>Tracking', 'data-opt-out']) assert.ok(text.includes(part), part)
  assert.doesNotMatch(text, /Buy|I agree|null/)
  assert.equal(section(js('for (;a<b.consent;) {} x<a.length;'), 'Consent'), '- no consent command and no control in the markup')
})

test('events: every way to send one, with its parameters', () => {
  const text = js(`gtag('event', 'plain', { a: 1, 'b-c': 2, d, ...e })
window.gtag?.("event", "optional", values)
sendGAEvent('event', 'next_js', { value: 1 })
logEvent(analytics, 'firebase', { f: 1 })
dataLayer.push({ event: 'pushed', g: 1 })
dataLayer.push({ 'event': 'quoted' }); dataLayer.push({ ecommerce: null }); gtag('get', 'x', 'client_id'); gtag('event'); gtag(); dataLayer.push(); dataLayer.push(more)
sendGAEvent('other', 'not_this')
gtag('event', 'nested', { a: [1, 2], b: f(1, 2), c: { d: 1, e: 2 }, [k]: 3, g, })`)
  assert.match(event(text, 'plain'), /a\.js:1[\s\S]*parameters: a, b-c, d, \.\.\.e$/)
  assert.match(event(text, 'optional'), /a\.js:2[\s\S]*parameters: \? \(values\)/)
  assert.match(event(text, 'next_js'), /a\.js:3[\s\S]*parameters: value/)
  assert.match(event(text, 'firebase'), /a\.js:4[\s\S]*parameters: f/)
  assert.match(event(text, 'pushed'), /a\.js:5 \(pushed for Tag Manager\)[\s\S]*parameters: g/)
  assert.match(event(text, 'quoted'), /a\.js:6[\s\S]*parameters: none/)
  assert.match(event(text, 'nested'), /parameters: a, b, c, \? \(\[k\]: 3\), g$/)
  assert.doesNotMatch(event(text, 'plain'), /Tag Manager/)
  assert.equal(text.match(/^- /gm).length - 4, 7) // the four lines of the other sections
  assert.equal(section(js('gtag()'), 'Events'), '- none')
})

test('events: a function around the call is followed, in every form, across files', () => {
  const text = report({
    'lib.ts': `export function one(name: string, params: P = {}): void { gtag('event', name, params) }
export const two = (name: string) => gtag('event', name, { app: 'web' })
export const three = async (kind, name) => { one(name, { kind }) }
export const four = name => gtag('event', name)
export const box = { five(name) { gtag('event', name) }, six: function (name) { gtag('event', name) } }`,
    'app.js': "one('n1', { a: 1 }); two('n2'); three('k', 'n3'); four('n4'); box.five('n5'); box.six('n6')" })
  assert.match(event(text, 'n1'), /app\.js:1[\s\S]*parameters: a$/)
  assert.match(event(text, 'n2'), /parameters: app$/)
  assert.match(event(text, 'n3'), /parameters: kind$/)
  for (const name of ['n4', 'n5', 'n6']) assert.match(event(text, name), /parameters: none$/)
  assert.doesNotMatch(text, /worked out/)
  const near = js("function outer(name) { function inner(name) { gtag('event', name) } inner('x1') } outer('zz'); const $t = (n) => gtag('event', n); $t('dollar')")
  assert.ok(event(near, 'x1') && event(near, 'dollar'))
  assert.equal(event(near, 'zz'), null)
})

test('events: a name that the code works out is listed as such', () => {
  const text = js("gtag('event', NAMES.a)\ngtag('event', `tab_${id}`)\ngtag('event', `fixed`)\ndataLayer.push({ event: kind })")
  for (const part of ['NAMES.a a.js:1', '`tab_${id}` a.js:2', 'kind a.js:4']) assert.ok(text.includes(`a name worked out by the code: ${part}`), part)
  assert.ok(event(text, 'fixed'))
})

test('triggers: listeners, handlers, markup, and functions that others call', () => {
  const text = report({
    'a.js': `const go = () => gtag('event', 'named')
box.addEventListener('change', go)
document.querySelector('#a, #b').addEventListener('click', () => { gtag('event', 'listened') })
list?.on('open', function () { gtag('event', 'on_open') }); player.once('play', () => gtag('event', 'on_once'))
button.onclick = () => gtag('event', 'assigned')
function start() { gtag('event', 'twice') }
start(); button.onfocus = () => start()
gtag('event', 'at_once')
function lost() { gtag('event', 'orphan') }
function loop() { gtag('event', 'looped'); loop() }`,
    'b.jsx': "const App = () => <p>Don't<button onClick={() => gtag('event', 'jsx')}>x</button></p>",
    'c.svelte': "<button on:click={() => gtag('event', 'svelte')}>It's</button>",
    'd.html': `<button onclick="gtag('event', 'attribute')">a > b</button><a href="x" onclick="gtag(&quot;event&quot;, &quot;entity&quot;)">x</a><a onclick="gtag(&#39;event&#39;, &#39;numeric&#39;)">x</a>`,
    'e.vue': `<template><button @click="gtag('event', 'vue')">x</button><a v-on:click="run">x</a></template><script>function run() { gtag('event', 'vue_named') }</script>`,
  })
  const expect = {
    named: 'change on box (a.js:2)', listened: "click on document.querySelector('#a, #b') (a.js:3)", on_open: 'open on list (a.js:4)', on_once: 'play on player (a.js:4)',
    assigned: 'click on button (a.js:5)', twice: 'when the script runs (a.js:7); focus on button (a.js:7)', at_once: 'when the script runs (a.js:8)',
    orphan: 'inside lost(), and no call of it was found', jsx: 'click in the markup (b.jsx:1)', svelte: 'click in the markup (c.svelte:1)',
    attribute: 'click on <button> (d.html:1)', entity: 'click on <a> (d.html:1)', numeric: 'click on <a> (d.html:1)', vue: 'click on <button> (e.vue:1)', vue_named: 'click on <a> (e.vue:1)',
  }
  for (const [name, say] of Object.entries(expect)) assert.equal(event(text, name)?.match(/trigger: (.*)/)[1], say, name)
  assert.match(event(text, 'looped'), /inside loop\(\), and no call/)
})

const trigger = (text, name) => event(text, name)?.match(/trigger: (.*)/)[1]

test('triggers: the nearest cause wins, and what only looks like one does not count', () => {
  const text = report({
    'a.js': `import q from './q.js'
q.onclick = go
import { go } from './b.js'
export { go }
export default go
box.addEventListener('load', () => { function open() { gtag('event', 'inner') } b.onclick = () => open() })
api.send = () => gtag('event', 'property'); r.onclick = () => api.send()
const onbuy = () => gtag('event', 'named_on'); s.addEventListener('focus', onbuy)
t.addEventListener(kind, () => gtag('event', 'computed'))
function one() { } gtag('event', 'after_block')
const $two = () => gtag('event', 'dollar'); u.onclick = $two
if (x) { gtag('event', 'k1') } for (const x of y) { gtag('event', 'k2') } while (x) { gtag('event', 'k3') } switch (x) { case 1: gtag('event', 'k4') } try { f() } catch (e) { gtag('event', 'k5') }
const three = e => gtag('event', 'single')
gtag('event', 'free')
const four = e => { gtag('event', 'single_block') }; v.onclick = () => four()
const five = () => ok
  ? gtag('event', 'long')
  : null
w.onclick = () => five()
const six = () => h(1, gtag('event', 'in_arguments'))
x1.onclick = () => six()
const seven = () => h(1); gtag('event', 'after_semicolon')
const eight = () => 1 +
  gtag('event', 'continued')
document.querySelector('#z').onclick = eight`,
    'd.js': "{ }\nconst nine = () => gtag('event', 'block_first')\ny.onclick = nine",
    'b.js': "export function go() { gtag('event', 'elsewhere') }",
    'c.html': `<script>gtag('event', 'early')</script><button onclick="gtag('event', 'late')">x</button>`,
  })
  for (const [name, say] of Object.entries({
    elsewhere: 'click on q (a.js:2)', inner: 'click on b (a.js:6)', property: 'click on r (a.js:7)', named_on: 'focus on s (a.js:8)', computed: '? on t (a.js:9)',
    after_block: 'when the script runs (a.js:10)', dollar: 'click on u (a.js:11)', k1: 'when the script runs (a.js:12)', k2: 'when the script runs (a.js:12)', k3: 'when the script runs (a.js:12)',
    k4: 'when the script runs (a.js:12)', k5: 'when the script runs (a.js:12)', single: 'inside three(), and no call of it was found', free: 'when the script runs (a.js:14)', single_block: 'click on v (a.js:15)',
    long: 'click on w (a.js:19)', in_arguments: 'click on x1 (a.js:21)', after_semicolon: 'when the script runs (a.js:22)', continued: "click on document.querySelector('#z') (a.js:25)", block_first: 'click on y (d.js:3)', early: 'when the script runs (c.html:1)', late: 'click on <button> (c.html:1)',
  })) assert.equal(trigger(text, name), say, name)
})

test('a page written in capitals, and attributes with a > in them', () => {
  const text = report({ 'index.html': `<SCRIPT TYPE="Application/JSON">gtag('event', 'data')</SCRIPT><SCRIPT SRC="https://cdn.example/x.js"></SCRIPT><SCRIPT>gtag('event', 'script')</SCRIPT><BUTTON ONCLICK="gtag('event', 'press')">ACCEPT</BUTTON>
<a title='a > b' onclick="gtag('event', 'quoted')">x</a><script type="text/x-template">gtag('event', 'template')</script><script type="text/html">gtag('event', 'markup')</script>` })
  assert.ok(event(text, 'script') && event(text, 'press') && event(text, 'quoted') && text.includes('>ACCEPT') && text.includes('https://cdn.example/x.js'))
  for (const name of ['data', 'template', 'markup']) assert.equal(event(text, name), null, name)
})

test('triggers: a function of the same name in another file is not its caller', () => {
  const text = report({ 'a.js': "function go() { gtag('event', 'mine') }", 'b.js': 'function go() {}\nother.onclick = () => go()' })
  assert.match(event(text, 'mine'), /inside go\(\), and no call/)
})

test('conditions: the nearest if, with and without braces', () => {
  const text = js(`function f(a) {
  if (a === 1) gtag('event', 'bare')
  else if (a === ')') { gtag('event', 'braced') }
  gtag('event', 'free')
  go(1)
  gtag('event', 'after_call')
}
if (top) { gtag('event', 'top') }
if (a &&
    b) gtag('event', 'wide')
if ('012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789') gtag('event', 'long')
if (outer) { x.onclick = () => { gtag('event', 'inner') } }`)
  assert.match(event(text, 'bare'), /only if: a === 1/)
  assert.match(event(text, 'braced'), /only if: a === '\)'/)
  assert.doesNotMatch(event(text, 'free'), /only if/)
  assert.doesNotMatch(event(text, 'inner'), /only if/)
  assert.doesNotMatch(event(text, 'after_call'), /only if/)
  assert.match(event(text, 'top'), /only if: top$/m)
  assert.match(event(text, 'wide'), /only if: a && b$/m)
  assert.match(event(text, 'long'), /only if: '[0-9]{109}…$/m)
})

test('the reader blanks comments and the inside of strings, and nothing else', () => {
  for (const [code, bare, plain = code] of [
    ["a('b(', \"c'\", 1)", "a('  ', \"  \", 1)"],
    ["a('it\\'s') + b", "a('     ') + b"],
    ['a // b\nc', 'a     \nc', 'a     \nc'], ['a /* b\n * c */ d', 'a     \n        d', 'a     \n        d'], ['a // b', 'a     ', 'a     '], ['a /* b', 'a     ', 'a     '],
    ["'open", "'    "], ["'a[' + (b)", "'  ' + (b)"], ['x = /[a/(]/ + (b)', 'x = /     / + (b)'],
    ["'open\nb('c')", "'    \nb(' ')"],
    ['`a(${b}c(` + d', '`  ${b   ` + d'], ['`a\\`(` + b', '`    ` + b'], ['`open (', '`      '], ['`${ { a: { b: 1 } } }(` + c', '`${ { a: { b: 1 } }   ` + c'], ['`a\n(`', '` \n `'],
    ['x = /[/)]\\/(/g + (1)', 'x = /       /g + (1)'], ['/(/.test(a)', '/ /.test(a)'], ['a / b / (c)', 'a / b / (c)'], ["'a' / 2 / (b)", "' ' / 2 / (b)"], ['`a` / 2 / (b)', '` ` / 2 / (b)'],
    ['`${a}` / 2 / (b)', '`${a ` / 2 / (b)'], ['f(/(/)', 'f(/ /)'], ['a) } b', 'a) } b'], ['if (a) { } }', 'if (a) { } }'],
    ["<p>Don't (a)</p> 'b('", "<p>Don't (a)</p> '  '"],
  ]) assert.deepEqual(blank(code), { bare, plain }, code)
  for (const word of ['return', 'case', 'typeof', 'in', 'of', 'else', 'void', 'delete', 'throw', 'new', 'default', 'from', 'import', 'await', 'yield', 'instanceof'])
    assert.equal(blank(`${word}'a('`).bare, `${word}'  '`, word)
  assert.equal(blank("a long way before: return x; don't (").bare, "a long way before: return x; don't (")
})

test('code that is cut off or out of balance is still read', () => {
  assert.ok(event(js("}) ] gtag('event', 'stray')"), 'stray'))
  assert.equal(event(js("gtag('event', 'cut'"), 'cut'), null)
  assert.ok(event(js("function f(a { x = (b\ngtag('event', 'open')"), 'open'))
})

test('strings, templates and patterns do not confuse the reader', () => {
  const text = js("const re = /['\"(]/g, half = 4 / 2, cls = /[/']/\nconst s = 'it\\'s (', t = `a ${ `b ${f({ x: 1 })}` } (`\nif (typeof'x' && s in'(')return'('\nconst d = `${g()}'`\nq.onclick = () => gtag('event', 'after')")
  assert.match(event(text, 'after'), /a\.js:5[\s\S]*click on q/)
})

test('only scripts count in a page, and data is not a script', () => {
  const text = report({ 'index.html': "<p>gtag('event', 'prose')</p><script type=\"application/ld+json\">gtag('event', 'data')</script><script type=module>gtag('event', 'module')</script>" })
  assert.equal(event(text, 'prose'), null)
  assert.equal(event(text, 'data'), null)
  assert.ok(event(text, 'module'))
})

test("the project's own records and tests are named, and do not count as events", () => {
  const text = report({ 'docs/plan.md': 'our gtag events', 'notes.md': 'Google Analytics', 'x.yml': 'GA4', 'y.json': '"googletagmanager"', 'z.txt': 'g/collect', 'other.md': 'nothing',
    'tests/a.js': "gtag('event', 'in_test')", 'src/b.spec.ts': "gtag('event', 'in_spec')", 'test/d.js': 'gtag', 'app/tests/e.js': 'gtag', 'app/__tests__/f.js': 'gtag', 'e2e/g.js': 'gtag', 'spec/h.js': 'gtag', 'specs/i.js': 'gtag', 'fixtures/j.js': 'gtag', 'src/k.test.js': 'gtag', 'src/c.js': "gtag('event', 'real')" })
  const own = section(text, "The project's own records, to read first")
  for (const name of ['docs/plan.md', 'notes.md', 'x.yml', 'y.json', 'z.txt', 'tests/a.js', 'src/b.spec.ts', 'test/d.js', 'app/tests/e.js', 'app/__tests__/f.js', 'e2e/g.js', 'spec/h.js', 'specs/i.js', 'fixtures/j.js', 'src/k.test.js']) assert.ok(own.includes(`- ${name}`), name)
  assert.doesNotMatch(own, /other\.md|c\.js/)
  assert.deepEqual([event(text, 'in_test'), event(text, 'in_spec')], [null, null])
  assert.ok(event(text, 'real'))
})

test('what was not looked at: packages, foreign scripts, the login', () => {
  assert.doesNotMatch(section(report({ 'data.json': '{"gtag-thing": "1.0"}' }), 'Not looked at'), /gtag-thing/)
  assert.match(section(report({ 'web/package.json': '{"gtag-thing": "1.0"}' }), 'Not looked at'), /the package gtag-thing \(web\/package\.json\)/)
  const left = section(report({ 'package.json': '{"dependencies":{"react-ga4":"^2.0.0","vue-gtag":"3","@vercel/analytics":"1.0","@next/third-parties":"15.0","react-gtm-module":"2","react":"19.0.0"}}',
    'index.html': '<script src="https://cdn.other.example/cmp.js"></script><script src="//b.example/x.js"></script><script src="own.js"></script>' }), 'Not looked at')
  for (const part of ['react-ga4', 'vue-gtag', '@vercel/analytics', '@next/third-parties', 'react-gtm-module', 'https://cdn.other.example/cmp.js (index.html:1)', '//b.example/x.js', 'behind a login, so unverified: the property']) assert.ok(left.includes(part), part)
  assert.doesNotMatch(left, /package react |own\.js/)
})

test('against the plan: the example site fits its plan', () => {
  const files = { 'index.html': readFileSync(path.join(example, 'index.html'), 'utf8'), 'analytics.js': readFileSync(path.join(example, 'analytics.js'), 'utf8') }
  assert.deepEqual(audit(read(files), goodPlan()).findings, [])
  assert.equal(section(report(files, goodPlan()), 'Against the plan'), '- nothing')
  const plan = goodPlan()
  plan.questions[0].events.push('page_view')
  assert.ok(section(report(files, plan), 'Questions').startsWith('| Question | Metric | Event | Trigger | Allowed parameters | Decision |\n|---|---|---|---|---|---|\n'))
  assert.ok(section(report(files, plan), 'Questions').includes('| `page_view` | every page | none |'))
  const table = section(report(files, goodPlan()), 'Questions')
  assert.ok(table.includes('| Which size do people want? | size_choose, split by size | `size_choose` | another size is chosen | size | The size chosen most becomes the first one |'))
})

test('against the plan: every gap and duplicate has its line', () => {
  const site = readFileSync(path.join(example, 'analytics.js'), 'utf8')
  const find = (change, planChange = () => {}) => {
    const plan = goodPlan()
    planChange(plan)
    const code = change(site)
    return audit(read({ 'analytics.js': code }), plan).findings.join('\n')
  }
  const same = (s) => s
  assert.match(find((s) => s.replace("track('demo_start')", "track('demo_strat')")), /`demo_strat` is wired but not in the plan \(analytics\.js:49\)\n`demo_start` is planned but not wired/)
  assert.match(find((s) => s.replace("track('demo_start')", "{ track('demo_start'); track('demo_start') }")), /`demo_start` is sent from 2 places, so one action may count twice: analytics\.js:49, analytics\.js:49/)
  assert.match(find((s) => s.replace('{ size: event.target.value }', '{ size: event.target.value, mail: user.mail }')), /^`size_choose` carries `mail`, which the plan does not allow$/)
  assert.match(find((s) => s.replace("track('demo_start')", 'track(kind)')), /analytics\.js:49 works out its event name[^\n]*: kind/)
  assert.match(find((s) => s.replace('G-EXAMPLE123', 'G-OTHER12345')), /the code names G-OTHER12345, the plan G-EXAMPLE123\nthe plan's G-EXAMPLE123 is not in the code/)
  assert.match(find(same, (p) => { p.measurementId = null }), /^the code names G-EXAMPLE123, the plan no ID$/)
  assert.match(find((s) => s.replace("track('demo_start')", "track('demo-start')"), (p) => { p.events[1].name = 'size-choose' }), /`demo-start` must start with a letter[\s\S]*`size-choose` must start with a letter/)
  assert.equal(find((s) => `${s}\nload('GTM-ABC123')`), '')
  assert.match(find(same, (p) => { p.questions.pop() }), /^`guide_open` answers no question$/)
  assert.match(find(same, (p) => { p.questions[0].events.push('demo_end') }), /^"Do visitors try the demo\?" needs `demo_end`, which is not in the plan$/)
  assert.equal(find(same, (p) => { p.questions[0].events.push('page_view') }), '')
  assert.match(find((s) => s.replace("'demo_start'", "'video_start'"), (p) => { p.events[0].name = 'video_start'; p.questions[0].events = ['video_start'] }), /^`video_start` is a name Google uses itself/)
})

test("Google's rules for names", () => {
  for (const name of ['ad_impression', 'app_remove', 'app_store_refund', 'app_store_subscription_cancel', 'app_store_subscription_renew', 'click', 'error', 'file_download', 'first_open',
    'first_visit', 'form_start', 'form_submit', 'in_app_purchase', 'page_view', 'scroll', 'session_start', 'user_engagement', 'view_complete', 'video_progress', 'video_start', 'view_search_results'])
    assert.match(nameProblem(name) ?? '', /a name Google uses itself/, name)
  for (const name of ['1st', '_start', 'demo-start', 'demo start', 'demo.start']) assert.match(nameProblem(name) ?? '', /must start with a letter/, name)
  assert.match(nameProblem('a'.repeat(41)), /longer than 40/)
  for (const name of ['a'.repeat(40), 'demo_start', 'Größe_2']) assert.equal(nameProblem(name), null, name)
})

test('the plan: a missing, a misspelt and a wrong part each have a line', () => {
  assert.deepEqual(checkPlan(goodPlan()), [])
  assert.deepEqual(checkPlan({ ...goodPlan(), consent: null, measurementId: null }), [])
  const wrong = (change) => { const plan = goodPlan(); change(plan); return checkPlan(plan).join('\n') }
  for (const [change, say] of [
    [(p) => { delete p.site }, 'plan: "site"'], [(p) => { p.site = 'https://site.example/app' }, 'plan: "site"'], [(p) => { p.site = 'site.example/' }, 'plan: "site"'],
    [(p) => { p.pages = [] }, 'plan: "pages"'], [(p) => { p.measurementId = 'UA-1' }, 'plan: "measurementId"'], [(p) => { delete p.measurementId }, 'plan: "measurementId"'],
    [(p) => { delete p.consent }, 'plan: "consent"'], [(p) => { p.consent = [] }, 'plan: "consent"'], [(p) => { p.questions = {} }, 'plan: "questions"'], [(p) => { delete p.events }, 'plan: "events"'],
    [(p) => { p.event = [] }, 'plan: "event" is not a key'],
    [(p) => { p.consent.accept = '#yes' }, 'consent: "accept"'], [(p) => { p.consent.decline = [] }, 'consent: "decline"'], [(p) => { delete p.consent.withdraw }, 'consent: "withdraw"'],
    [(p) => { p.consent.cookieDomain = '' }, 'consent: "cookieDomain"'], [(p) => { delete p.consent.cookiePath }, 'consent: "cookiePath"'],
    [(p) => { p.questions[1].question = ' ' }, 'question 2: "question"'], [(p) => { delete p.questions[0].metric }, 'question 1: "metric"'], [(p) => { p.questions[0].events = [] }, 'question 1: "events"'],
    [(p) => { delete p.questions[0].decision }, 'question 1: "decision"'], [(p) => { p.questions[0] = 'why' }, 'question 1: must be an object'],
    [(p) => { delete p.events[0].name }, 'event 1: "name"'], [(p) => { delete p.events[0].trigger }, 'event 1: "trigger"'], [(p) => { delete p.events[0].params }, 'event 1: "params"'],
    [(p) => { p.site = ['https://site.example/'] }, 'plan: "site"'], [(p) => { p.measurementId = ['G-A1'] }, 'plan: "measurementId"'], [(p) => { p.questions[0] = null }, 'question 1: must be an object'],
    [(p) => { p.pages.push('http://[') }, 'the page "http://[" is outside the site'],
    [(p) => { p.events[0].params = ['a', 1] }, 'event 1: "params"'], [(p) => { p.events[0].steps = ['#demo'] }, 'event 1: "steps"'], [(p) => { p.events[0].steps = [] }, 'event 1: "steps"'],
    [(p) => { p.pages.push('https://other.example/') }, 'the page "https://other.example/" is outside the site'], [(p) => { p.pages.push('../') }, 'the page "../" is outside the site'],
    [(p) => { p.events.push(p.events[0]) }, 'the event "demo_start" is listed twice'],
  ]) assert.ok(wrong(change).includes(say), `${change}: ${wrong(change)}`)
  assert.deepEqual(checkPlan([]), ['plan: must be an object'])
  assert.deepEqual(checkPlan({}), ['plan: "site" must be the full address of the site, with a / at the end', 'plan: "pages" must be a list of pages, relative to the site ("./" is the start page)',
    'plan: "measurementId" must be a G- ID, or null when the project has none', 'plan: "consent" must be an object, or null when the site asks nothing', 'plan: "questions" must be a list', 'plan: "events" must be a list'])
  assert.deepEqual(checkPlan({ ...goodPlan(), consent: {}, questions: [{}], events: [{}] }), ['consent: "accept" must be the selectors to press to accept, in order', 'consent: "decline" must be the selectors to press to decline, in order',
    'consent: "withdraw" must be the selectors to press to withdraw later, in order', 'consent: "cookieDomain" must be the domain of the cookies (a leading dot means: every host below it)', 'consent: "cookiePath" must be the path of the cookies',
    'question 1: "question" must be what somebody wants to know', 'question 1: "metric" must be the number that answers it', 'question 1: "events" must be the events behind that number', 'question 1: "decision" must be what changes when the number is high or low',
    'event 1: "name" must be the event name', 'event 1: "trigger" must be what the visitor does', 'event 1: "params" must be the parameters it may carry, [] for none', 'event 1: "steps" must be how to try it: "click <selector>" or "<DOM event> <selector>"'])
})

test('a folder: what is read, what is left, and nothing is written', () => {
  const folder = mkdtempSync(path.join(os.tmpdir(), 'ga-audit-'))
  try {
    for (const dir of ['node_modules', '.git', '.worktrees', 'vendor', 'src']) { mkdirSync(path.join(folder, dir)); writeFileSync(path.join(folder, dir, 'a.js'), `gtag('event', 'from_${dir.replace(/\W/g, '')}')`) }
    writeFileSync(path.join(folder, 'big.js'), ' '.repeat(2_000_001))
    writeFileSync(path.join(folder, 'a.css'), ''); writeFileSync(path.join(folder, 'b.css'), '')
    symlinkSync(path.join(folder, 'src'), path.join(folder, 'link'))
    const first = cli(folder), again = cli(folder)
    assert.equal(first.status, 0, first.stderr)
    assert.equal(first.stdout, again.stdout)
    for (const name of ['p1.html', 'p2.htm', 'p3.vue', 'p4.js', 'p5.mjs', 'p6.cjs', 'p7.jsx', 'p8.ts', 'p9.mts', 'q1.cts', 'q2.tsx', 'q3.svelte', 'q4.astro', 'q5.md', 'q6.json', 'q7.yml', 'q8.yaml', 'q9.txt', 'r1.css', 'LICENSE']) writeFileSync(path.join(folder, 'src', name), 'GA4')
    assert.equal(readFolder(folder).files.map((f) => f.rel).sort().join(), 'src/a.js,src/p1.html,src/p2.htm,src/p3.vue,src/p4.js,src/p5.mjs,src/p6.cjs,src/p7.jsx,src/p8.ts,src/p9.mts,src/q1.cts,src/q2.tsx,src/q3.svelte,src/q4.astro,src/q5.md,src/q6.json,src/q7.yml,src/q8.yaml,src/q9.txt')
    assert.deepEqual(readFolder(folder).left.at(-1).slice(0, 21), 'other kinds of file: ')
    assert.ok(readFolder(folder).left.at(-1).includes('.css (3)') && readFolder(folder).left.at(-1).includes('LICENSE (1)'))
    assert.deepEqual(readFolder(example).left, [])
    assert.match(section(cli(folder).stdout, 'Tags'), /none in 14 pages and scripts/)
    for (const part of ['node_modules/: skipped', '.git/: skipped', '.worktrees/: skipped', 'vendor/: skipped', 'big.js: larger than 2 MB', 'link: a link', '.css (2)', '`from_src`']) assert.ok(first.stdout.includes(part), part)
    assert.doesNotMatch(first.stdout, /from_node_modules|from_git|from_worktrees|from_vendor/)
    const print = (text) => text.match(/fingerprint (\w{12})\)/)[1]
    writeFileSync(path.join(folder, 'src/a.js'), 'changed')
    assert.notEqual(print(cli(folder).stdout), print(first.stdout))
  } finally { rmSync(folder, { recursive: true }) }
})

test('the command: how it ends', () => {
  const folder = mkdtempSync(path.join(os.tmpdir(), 'ga-audit-'))
  try {
    assert.equal(cli(example, path.join(example, 'plan.json')).status, 0)
    const plan = goodPlan(), file = path.join(folder, 'plan.json')
    plan.events[0].name = 'demo_open'
    writeFileSync(file, JSON.stringify(plan))
    const found = cli(example, file)
    assert.equal(found.status, 1)
    assert.match(found.stdout, /FOUND `demo_start` is wired but not in the plan/)
    for (const args of [[], [path.join(folder, 'missing')], [file], [example, path.join(folder, 'missing.json')], [example, file, 'more']]) assert.equal(cli(...args).status, 2, args.join(' '))
    writeFileSync(file, '{')
    const broken = cli(example, file)
    assert.deepEqual([broken.status, broken.stderr.includes(file)], [2, true])
    writeFileSync(file, '{}')
    assert.match(cli(example, file).stderr, /plan: "site" must be/)
    mkdirSync(path.join(folder, 'empty'))
    const empty = cli(path.join(folder, 'empty'))
    assert.deepEqual([empty.status, /nothing to read in .*: it is empty/.test(empty.stderr)], [2, true])
    writeFileSync(path.join(folder, 'empty/a.css'), '')
    assert.match(cli(path.join(folder, 'empty')).stderr, /nothing to read in .*: other kinds of file: \.css \(1\)/)
  } finally { rmSync(folder, { recursive: true }) }
})

test('started through a link to the skill folder it still runs, and an import runs nothing', () => {
  const folder = mkdtempSync(path.join(os.tmpdir(), 'ga-audit-'))
  try {
    symlinkSync(path.dirname(script), path.join(folder, 'linked'))
    assert.equal(spawnSync(process.execPath, [path.join(folder, 'linked/audit.mjs'), '/no/such/folder']).status, 2)
    const imported = spawnSync(process.execPath, ['--input-type=module', '-e', `await import(${JSON.stringify(pathToFileURL(script).href)}); console.log('fine')`], { encoding: 'utf8' })
    assert.deepEqual([imported.status, imported.stdout], [0, 'fine\n'], imported.stderr)
  } finally { rmSync(folder, { recursive: true }) }
})

test('a public address: its own pages and scripts, and nothing else', async () => {
  const asked = []
  const pages = {
    '/app/': '<a href="./">home</a><a href="two.html#part">2</a><a href="two.html?x=1&amp;y=2">2</a><a href="/outside.html">o</a><a href="https://other.example/">x</a><a href="mailto:a@b.c">m</a><a href="http://[">bad</a><a href="file.pdf">p</a><a href="about">a</a><a href="deep/">d</a><A HREF="upper.html">u</A><script src="a.js"></script><script type="module">import "./inline.js"</script>',
    '/app/two.html': '<a href="about">a</a><a href="gone.html">g</a><a href="away.html">w</a><button onclick="gtag(\'event\', \'on_two\')">x</button>', '/app/about': `<button onclick="gtag('event', 'on_about')">x</button>`, '/app/deep/': '<a href="../folder">f</a>', '/app/folder/': '<a href="leaf.html">l</a>', '/app/folder/leaf.html': 'leaf', '/app/upper.html': 'upper',
    '/app/a.js': "import { x } from './b.js'; import('./c.js'); const t = '<a href=\"not-a-page.html\">'", '/app/b.js': "gtag('event', 'deep')", '/app/c.js': '1', '/app/inline.js': '2',
  }
  const server = createServer((request, answer) => {
    asked.push(request.url)
    const at = request.url.split('?')[0]
    if (at === '/app' || at === '/app/folder') return answer.writeHead(301, { location: `${at}/` }).end()
    if (at === '/app/away.html') return answer.writeHead(302, { location: '/outside.html' }).end()
    answer.writeHead(at in pages || at === '/outside.html' ? 200 : 404, { 'content-type': at.endsWith('.js') ? 'text/javascript' : 'text/html' }).end(pages[at] ?? 'outside')
  })
  await new Promise((ready) => server.listen(0, '127.0.0.1', ready))
  const base = `http://127.0.0.1:${server.address().port}`
  try {
    const site = await readSite(`${base}/app/`)
    assert.deepEqual(site.files.map((f) => f.rel).sort(), ['./', 'a.js', 'about', 'b.js', 'c.js', 'deep/', 'folder', 'folder/leaf.html', 'inline.js', 'two.html', 'upper.html'])
    assert.ok(asked.includes('/app/two.html?x=1&y=2'))
    assert.deepEqual(site.left, [`${base}/app/gone.html: 404`, `${base}/app/away.html: leads to ${base}/outside.html`])
    assert.equal(new Set(asked).size, asked.length)
    assert.deepEqual(await readSite(`${base}/app/away.html`), { files: [], left: [`${base}/app/away.html: leads to ${base}/outside.html`] })
    const bare = await readSite(`${base}/app`)
    assert.deepEqual([bare.files.length, bare.left], [11, site.left])
    assert.ok(event(audit(site).text, 'deep') && event(audit(site).text, 'on_two') && event(audit(site).text, 'on_about'))
    const run = await new Promise((done) => { let out = ''; const child = spawn(process.execPath, [script, `${base}/app/`]); child.stdout.on('data', (d) => { out += d }); child.on('close', (status) => done({ status, out })) })
    assert.deepEqual([run.status, run.out.includes('Read 11 files, 11 of them pages or scripts')], [0, true])
    const few = await readSite(`${base}/app/`, 2)
    assert.equal(few.files.length, 2)
    assert.match(few.left.at(-1), /^\d+ more addresses after the first 2 files/)
  } finally { server.closeAllConnections(); await new Promise((done) => server.close(done)) }
  const dead = await readSite(`${base}/app/`)
  assert.equal(dead.files.length, 0)
  // A kept connection that the server has just closed gives UND_ERR_SOCKET on Linux, a new one ECONNREFUSED.
  assert.match(dead.left[0], /\/app\/: fetch failed (ECONN|UND_ERR_SOCKET)/)
})

test('duplicate loads: one finding per stream with both locations, with or without a plan', () => {
  const id = 'G-TEST123456'
  const tag = (value) => `<script src="https://www.googletagmanager.com/gtag/js?id=${value}"></script>`
  const config = (value) => `gtag('config', '${value}')`
  const usual = tag(id) + `<script>${config(id)}</script>`
  const pair = { 'first.html': usual + '\n' + usual, 'second.html': usual }
  for (const plan of [undefined, { ...goodPlan(), measurementId: id }]) {
    const lines = report(pair, plan).split('\n').filter((line) => line.includes('FOUND') && line.includes(id))
    assert.equal(lines.length, 1)
    assert.doesNotMatch(lines[0], /second.html/)
    assert.match(lines[0], /first.html:1.*first.html:2/)
  }
  const found = (files) => audit(read(files)).findings.length
  assert.equal(found({ 'a.html': tag(id) }), 0, 'one loader')
  assert.equal(found({ 'a.html': tag(id) + tag('G-TEST987654') }), 0, 'different loaders')
  assert.equal(found({ 'a.html': tag(id), 'b.js': config(id) }), 0, 'own config')
  assert.equal(found({ 'a.html': tag(id), 'b.js': config(id) + ';' + config('G-TEST987654') }), 0, 'two destinations')
  assert.equal(found({ 'a.html': tag(id) + id + '<!--' + tag(id) + '-->', 'b.js': `// ${config(id)}\nconst text = '${tag(id)}'` }), 0, 'text and comments')
  assert.equal(found({ 'a.js': config(id), 'b.js': config(id) }), 1, 'separate configs')
  assert.equal(found({ 'a.html': tag(id) + tag(id) }), 1, 'two loads on one line')
  assert.equal(found({ 'a.tsx': `<GoogleAnalytics gaId="${id}" />\n<GoogleAnalytics gaId="${id}" />` }), 1)
})

test('duplicate loads: separate pages in a folder and on a site have independent tags', async (t) => {
  const tag = '<script src="https://www.googletagmanager.com/gtag/js?id=G-TEST123456"></script>'
  const usual = tag + `<script>gtag('config', 'G-TEST123456')</script>`
  const pages = { 'first.html': usual, 'second.html': usual + '<p>Two</p>', 'third.html': usual + '<p>Three</p>' }
  assert.deepEqual(audit(read(pages)).findings, [])
  const site = new Map([['/', usual + '<a href="about/">About</a><a href="contact">Contact</a>'],
    ['/about/', pages['second.html']], ['/contact', pages['third.html']]])
  t.mock.method(globalThis, 'fetch', async (url) => ({
    url, ok: true, headers: new Headers({ 'content-type': 'text/html' }), text: async () => site.get(new URL(url).pathname),
  }))
  const readPages = await readSite('https://example.invalid/')
  assert.equal(readPages.files.length, 3)
  assert.deepEqual(audit(readPages).findings, [])
})

test('duplicate loads: link a script only to the pages that load it', () => {
  const tag = '<script src="https://www.googletagmanager.com/gtag/js?id=G-TEST123456"></script>'
  const script = 'const el = document.createElement("script"); el.src = "https://www.googletagmanager.com/gtag/js?id=G-TEST123456"; document.head.append(el)'
  const linked = { 'deep/a.html': tag + '<script src="../tag.js?v=1"></script>', 'tag.js': script }
  assert.deepEqual(audit(read({ ...linked, 'tag.js': script.replace('createElement("script")', 'createElement("img")') })).findings, [])
  assert.match(audit(read(linked)).findings.join(' '), /count twice.*deep\/a.html:1.*tag.js:1/)
  assert.deepEqual(audit(read({ ...linked, 'deep/a.html': '<script src="../tag.js"></script>', 'b.html': tag })).findings, [])
})

test('duplicate loads: layout and page components, and unconnected files', () => {
  const component = '<GoogleAnalytics gaId="G-TEST123456" />'
  assert.match(audit(read({ 'app/layout.tsx': component, 'app/shop/page.tsx': component })).findings.join(' '),
    /count twice.*app\/layout.tsx:1.*app\/shop\/page.tsx:1/)
  const [unknown] = audit(read({ 'x.tsx': component, 'y.tsx': component })).findings
  assert.match(unknown, /cannot tell whether.*run together.*x.tsx:1.*y.tsx:1/)
  assert.doesNotMatch(unknown, /count twice/)
})

test('the two local audit commands in the guide handle spaces and expose three gaps', t => {
  const guide = readFileSync(path.join(here, '../SKILL.md'), 'utf8')
  const commands = guide.match(/node scripts\/audit\.mjs "\$COPY".*/g) ?? []
  assert.equal(commands.length, 2)
  const consent = guide.match(/node scripts\/consent\.mjs .*/)?.[0]
  assert.match(consent, /--from "\$COPY"$/)
  const folder = mkdtempSync(path.join(os.tmpdir(), 'shop trial '))
  t.after(() => rmSync(folder, { recursive: true, force: true }))
  const copy = path.join(folder, 'shop')
  const file = path.join(folder, 'plan.json')
  mkdirSync(copy)
  const names = ['cart_open', 'details_open', 'shipping_open']
  writeFileSync(path.join(copy, 'index.html'), names.map(n => `<button id="${n}">${n}</button>`).join(''))
  const plan = { site: 'https://shop.invalid/', pages: ['./'], measurementId: null, consent: null,
    questions: names.map(n => ({ question: `How often is ${n} used?`, metric: `Share of visits with ${n}`,
      events: [n], decision: 'Proposed: move it up if rare' })),
    events: names.map(name => ({ name, trigger: 'press', params: [], steps: [`click #${name}`] })) }
  writeFileSync(file, JSON.stringify(plan))
  const run = command => {
    const args = command.split(' ').slice(2).map(arg => ({ '"$COPY"': copy, '"$PLAN"': file })[arg])
    assert.ok(args.every(Boolean))
    return cli(...args)
  }
  const before = run(commands[0])
  assert.equal(before.status, 0)
  const compared = run(commands[1])
  assert.equal(compared.status, 1)
  for (const name of names) assert.ok(compared.stdout.includes('`' + name + '` is planned but not wired'))
  assert.equal(run(commands[0]).stdout, before.stdout)
})
