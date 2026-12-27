// node --test conditions.test.mjs
// The rules, the narrowing, the project file, the report and the command run without a browser: on written facts, a page
// that is an object, and a stand-in for Playwright. The last part opens fixtures/conditions/ and small pages in Chromium
// and needs Playwright: NODE_PATH=<project>/node_modules node --test conditions.test.mjs. Without it, it is skipped with
// the reason.
import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, mkdirSync, readFileSync, writeFileSync, rmSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { RULES, judge, refused, differs, readProject, valuesOf, tryPage, report, sizes, findPlaywright, openWith } from './conditions.mjs'

const here = (name) => fileURLToPath(new URL(name, import.meta.url))
// Before the first test: a wait between two tests would end the run and its clean-up too early.
let browser = null, why = 'Playwright does not resolve; set NODE_PATH to the node_modules of a project that has it'
try { const pw = findPlaywright([process.cwd(), here('.')]); if (pw) browser = await pw.chromium.launch() } catch (e) { why = `the browser did not start: ${String(e.message).split('\n')[0]}` }
after(() => browser?.close())
const scratch = mkdtempSync(join(tmpdir(), 'geometry-conditions-'))
after(() => rmSync(scratch, { recursive: true, force: true }))

const control = (element, box, more = {}) => ({ element, name: '', layer: '', inside: [], rects: [box], box, touch: box, reached: true, by: null, field: false, inText: false, ...more })
const line = (more) => ({ element: 'p', size: 16, x: 0, y: 0, seen: true, by: 'main', ellipsis: false, ...more })
const facts = (more = {}) => ({ sideways: { can: true, room: 1280, width: 1280, root: 'html', out: [] }, texts: [], controls: [], ...more })
const found = (f, before) => [...judge(facts(f), before).values()].map((x) => [x.finding, x.element, ...(x.other ? [x.other] : [])].join(' '))

test('the five findings are the five rules', () => {
  assert.deepEqual(Object.keys(RULES), ['sideways scrolling', 'clipped text', 'overlapping controls', 'control out of reach', 'touch areas that meet'])
  assert.deepEqual(found({}), [])
})

test('sideways scrolling: one pixel is enough, a window that cannot scroll has none, and the page is named when no element is', () => {
  const s = (more) => found({ sideways: { can: true, room: 320, width: 321, root: 'html', out: [{ element: 'table', by: 1 }], ...more } })
  assert.deepEqual(s(), ['sideways scrolling table'])
  assert.deepEqual(s({ width: 320 }), [])
  assert.deepEqual(s({ can: false }), [])
  assert.deepEqual(s({ out: [] }), ['sideways scrolling html'])
})

test('clipped text: over 1px of a line or a quarter of its height, and text that is gone only when the normal page showed it', () => {
  const t = (more, before) => found({ texts: [line(more)] }, before)
  assert.deepEqual(t({ x: 1.1 }), ['clipped text p']); assert.deepEqual(t({ x: 1 }), [])
  assert.deepEqual(t({ y: 4.1 }), ['clipped text p']); assert.deepEqual(t({ y: 4 }), [])
  const gone = { x: 90, y: 0, seen: false }
  assert.deepEqual(t(gone, { texts: new Set(['p']), controls: new Set() }), ['clipped text p'])
  assert.deepEqual(t(gone, { texts: new Set(['h1']), controls: new Set() }), []); assert.deepEqual(t(gone), [])
  assert.match([...judge(facts({ texts: [line({ x: 9, ellipsis: true })] })).values()][0].detail, /^p loses 9px of a line, cut by main, with an ellipsis$/)
})

test('overlapping controls: over 1px both ways, in one layer, not nested, not a button in its field, not two links in a sentence', () => {
  const o = (a, b) => found({ controls: [control('a', [0, 0, 100, 40], a), control('b', [98, 0, 100, 40], b)] })
  assert.deepEqual(o(), ['overlapping controls a b'])
  assert.deepEqual(o({}, { rects: [[99, 0, 100, 40]], touch: [101, 0, 100, 40] }), [], 'one pixel across')
  assert.deepEqual(o({}, { rects: [[98, 39, 100, 40]], touch: [98, 40, 100, 40] }), [], 'one pixel down')
  assert.deepEqual(o({ layer: '#bar' }), [])
  assert.deepEqual(o({ inside: ['b'] }), []); assert.deepEqual(o({}, { inside: ['a'] }), [])
  const set = { box: [70, 5, 25, 30], rects: [[70, 5, 25, 30]], touch: [70, 5, 25, 30] }
  assert.deepEqual(o({ field: true }, set), []); assert.deepEqual(o({}, set), ['overlapping controls a b'])
  assert.deepEqual(found({ controls: [control('b', set.box), control('a', [0, 0, 100, 40], { field: true })] }), [], 'the field may come second')
  assert.deepEqual(o({ field: true }), ['overlapping controls a b'], 'half in the field')
  assert.deepEqual(o({ inText: true }, { inText: true }), []); assert.deepEqual(o({ inText: true }), ['overlapping controls a b'])
  assert.deepEqual(o({}, { rects: [[300, 0, 9, 9], [50, 0, 60, 9]], touch: [300, 0, 40, 40] }), ['overlapping controls a b'], 'any of its boxes')
})

test('control out of reach: only a control the normal page could reach', () => {
  const c = [control('a', [0, 900, 40, 40], { reached: false, by: 'the window' })], before = (...names) => ({ texts: new Set(), controls: new Set(names) })
  assert.deepEqual(found({ controls: c }, before('a')), ['control out of reach a'])
  assert.deepEqual(found({ controls: c }, before('b')), []); assert.deepEqual(found({ controls: c }), [])
  assert.deepEqual(found({ controls: [control('a', [0, 0, 40, 40])] }, before('a')), [])
})

test('touch areas that meet: a target under 24px needs 24px to itself, and larger areas may touch but not cross', () => {
  const t = (a, b, more = {}) => found({ controls: [control('a', a, more), control('b', b)] })
  assert.deepEqual(t([0, 0, 20, 20], [23, 0, 20, 20]), ['touch areas that meet a b'], 'middles 23px apart')
  assert.deepEqual(t([0, 0, 20, 20], [24, 0, 20, 20]), [], 'middles 24px apart')
  assert.deepEqual(t([0, 0, 20, 20], [21, 0, 40, 40]), ['touch areas that meet a b'], 'small beside large')
  assert.deepEqual(t([0, 0, 40, 40], [41, 10, 20, 20]), ['touch areas that meet a b'], 'large beside small')
  assert.deepEqual(t([0, 0, 20, 20], [22, 0, 40, 40]), [])
  assert.deepEqual(t([0, 0, 60, 20], [0, 21, 60, 20]), ['touch areas that meet a b'], 'low rows')
  assert.deepEqual(t([0, 0, 20, 60], [21, 0, 20, 60]), ['touch areas that meet a b'], 'narrow columns')
  assert.deepEqual(t([0, 0, 24, 24], [24, 0, 24, 24]), [], 'joined parts'); assert.deepEqual(t([0, 0, 24, 24], [23, 0, 24, 24]), [], 'joined parts that share a border')
  assert.deepEqual(t([0, 0, 40, 40], [48, 0, 40, 40], { touch: [-6, -6, 56, 56] }), ['touch areas that meet a b'], 'an area larger than its box')
  assert.deepEqual(t([0, 0, 20, 20], [21, 0, 20, 20], { inText: true }), []); assert.deepEqual(t([0, 0, 20, 20], [21, 0, 20, 20], { touch: null }), [])
  assert.deepEqual(found({ controls: [control('a', [0, 0, 20, 20]), control('b', [21, 0, 20, 20], { inText: true })] }), [])
  assert.deepEqual(found({ controls: [control('a', [0, 0, 20, 20]), control('b', [21, 0, 20, 20], { touch: null })] }), [])
  assert.deepEqual(t([0, 0, 20, 20], [10, 0, 20, 20]), ['overlapping controls a b'], 'named once')
})

test('a page that did not open or shows a login is refused, and the page that was asked for is not', () => {
  const at = (more) => refused({ asked: 'http://x.test/orders', url: 'http://x.test/orders', status: 200, title: 'Orders', h1: 'Orders', password: false, content: 9, ...more })
  assert.equal(at({}), null)
  assert.equal(at({ error: 'net::ERR_CONNECTION_REFUSED' }), 'did not open: net::ERR_CONNECTION_REFUSED')
  assert.equal(at({ status: 404 }), 'did not open: it answered 404'); assert.equal(at({ status: 400 }), 'did not open: it answered 400')
  assert.equal(at({ status: 401 }), 'needs a login: it answered 401'); assert.equal(at({ status: 403 }), 'needs a login: it answered 403')
  assert.equal(at({ password: true }), 'shows a login: it has a password field')
  for (const word of ['login', 'log-in', 'signin', 'sign-in', 'logon', 'log-on', 'signon', 'sign-on', 'sso', 'oauth', 'oauth2', 'authorize']) assert.equal(at({ url: `http://x.test/${word}?next=/orders` }), `shows a login: it moved to http://x.test/${word}?next=/orders`)
  assert.equal(at({ url: 'http://x.test/en/orders' }), null); assert.equal(at({ url: 'http://x.test/bloginfo' }), null); assert.equal(at({ url: 'http://x.test/loginfo' }), null); assert.equal(at({ url: 'http://x.test/espresso' }), null)
  assert.equal(at({ asked: 'http://x.test/sign-in-help', url: 'http://x.test/sign-in-help/' }), null)
  for (const title of ['Login', 'Log in to X', 'Sign in', 'signin', 'Log on', 'Sign on']) { assert.equal(at({ title }), `shows a login: it is called "${title}"`); assert.equal(at({ h1: title }), `shows a login: it is called "${title}"`) }
  assert.equal(at({ title: 'How to log in' }), null); assert.equal(at({ title: 'Login'.concat('s of today') }), null)
  assert.equal(at({ content: 0 }), 'is empty: no text and no control')
})

test('a size the page did not take is named: width, height, container, text and labels', () => {
  const had = { width: 320, height: 800, container: 640, scale: [200, 200], labels: 84 }
  assert.deepEqual(differs({ width: 320, height: 800, container: 640, scale: 200, labels: 84 }, had), [])
  assert.deepEqual(differs({ width: 320, height: 800 }, { ...had, container: 1, scale: null, labels: 0 }), [], 'only what was asked')
  assert.deepEqual(differs({ width: 321 }, had), ['width asked 321px, the page has 320px'])
  assert.deepEqual(differs({ height: 320 }, had), ['height asked 320px, the page has 800px'])
  assert.deepEqual(differs({ container: 320 }, had), ['container asked 320px, the page has 640px'])
  assert.deepEqual(differs({ scale: 200 }, { ...had, scale: [100, 200] }), ['text asked 200 %, the page has text at 100 %'])
  assert.deepEqual(differs({ scale: 200 }, { ...had, scale: [200, 250] }), ['text asked 200 %, the page has text at 250 %'])
  assert.deepEqual(differs({ scale: 200 }, { ...had, scale: null }), ['text asked 200 %, the page has text at 0 %'])
  assert.deepEqual(differs({ labels: 84 }, { ...had, labels: 80 }), ['labels asked 84 characters, the page has 80'])
})

test('the project file turns conditions off, adds values, and refuses what it cannot mean', () => {
  const none = readProject('{}'), ours = (p) => ['narrow-window', 'narrow-container', 'large-text', 'long-labels', 'low-window'].map((n) => valuesOf(n, p))
  assert.deepEqual(ours(none), [[768, 480, 320], [640, 320], [150, 200], [200], [480, 320]])
  assert.deepEqual(ours(readProject('{"off":["narrow-window","narrow-container","large-text","long-labels","low-window"]}')), [[], [], [], [], []])
  assert.deepEqual(ours(readProject('{"off":["narrow-window"],"add":{"narrow-window":[360],"narrow-container":[400,640],"large-text":[130],"long-labels":[140],"low-window":[256]}}')), [[360], [640, 400, 320], [130, 150, 200], [140, 200], [480, 320, 256]])
  const no = (text, why) => assert.throws(() => readProject(text), why)
  no('{"page":[]}', /unknown key "page"/); no('{"pages":"index.html"}', /pages must be a list/); no('{"off":"low-window"}', /off must be a list/); no('{"exceptions":{}}', /exceptions must be a list/)
  no('{"off":["wide"]}', /off names the condition "wide"/); no('{"off":["normal"]}', /off names the condition "normal"/); no('{"add":{"wide":[1]}}', /add names the condition "wide"/)
  no('{"add":{"narrow-window":[1280]}}', /1280 must be a whole number under 1280/); no('{"add":{"low-window":[800]}}', /under 800/)
  no('{"add":{"large-text":[100]}}', /over 100/); no('{"add":{"long-labels":[90]}}', /over 100/)
  no('{"add":{"narrow-container":[0]}}', /over 0/); no('{"add":{"narrow-container":[320.5]}}', /320.5 must be a whole number/)
  const e = (x) => JSON.stringify({ exceptions: [{ element: '#a', condition: 'low-window', reason: 'printed page', ...x }] })
  assert.equal(readProject(e({})).exceptions.length, 1); assert.equal(readProject(e({ condition: 'normal' })).exceptions.length, 1)
  no(e({ reason: undefined }), /has no reason/); no(e({ reason: ' ' }), /has no reason/); no(e({ element: '' }), /has no element/); no(e({ condition: undefined }), /has no condition/); no(e({ condition: 'any' }), /an exception names the condition "any"/)
})

test('references/conditions.md gives the values that are tried, and its project file is one', () => {
  const md = readFileSync(here('../references/conditions.md'), 'utf8'), example = readProject(md.match(/```json\n([\s\S]*?)```/)[1])
  assert.deepEqual([...md.matchAll(/^\| `([a-z-]+)` \| ([\d, ]+) (px|%) \|/gm)].map((m) => [m[1], m[2].split(', ').map(Number), m[3]]), ['narrow-window', 'narrow-container', 'large-text', 'long-labels', 'low-window'].map((n) => [n, valuesOf(n, readProject('{}')), { 'large-text': '%', 'long-labels': '%' }[n] ?? 'px']))
  assert.deepEqual([valuesOf('narrow-window', example), valuesOf('large-text', example), valuesOf('low-window', example)], [[600, 360], [130, 150, 200], []])
})

// ---- A page that is an object: its faults and sizes are functions of the condition and the value.
const text = (el, value) => ({ texts: [line({ element: el, x: value })] })
const fake = (page = {}) => {
  const log = []
  const open = async (url, container) => {
    if (page.open) { const e = page.open(log); if (e) return { arrival: { error: e } } }
    let now = ['normal', null]
    const s = {
      arrival: { asked: url, url, status: 200, title: '', h1: '', password: false, content: 1 }, box: { boxes: page.boxes ?? 1, width: page.wide ?? 1000 },
      async set(name, value) { now = [name, value]; log.push([name, value]); return page.nothing === name ? null : name === 'narrow-window' ? { width: value } : name === 'low-window' ? { height: value } : name === 'narrow-container' ? { container: value } : {} },
      async read(selectors, inBox) {
        const [name, value] = now, f = page.facts?.(name, value, inBox) ?? {}
        return { had: { width: name === 'narrow-window' ? value + (page.off ?? 0) : 1280, height: name === 'low-window' ? value : 800, text: 16, scale: [100, 100], container: name === 'narrow-container' ? value : 1000, labels: 8 }, facts: facts(f), named: selectors.map((q) => page.named?.(q) ?? { count: 1, element: q }), frames: page.frames ?? 0, shadows: page.shadows ?? 0 }
      },
      close: async () => { log.push('closed') },
    }
    return s
  }
  return { open, log }
}
const run = (page, project = {}) => tryPage(fake(page).open, 'http://x.test/', readProject(JSON.stringify(project)))
const brief = (p) => p.findings.map((f) => `${f.condition} ${f.finding} ${f.element} ${f.fails} ${f.fine}`)

test('the smallest failing size is found by narrowing down, from the last value that passed', async () => {
  const f = fake({ facts: (n, v) => (n === 'narrow-window' && v <= 611 ? text('#a', 9) : n === 'large-text' && v >= 163 ? text('#b', 9) : n === 'low-window' && v <= 480 ? text('#c', 9) : {}) })
  const p = await tryPage(f.open, 'http://x.test/')
  assert.deepEqual(brief(p), ['narrow-window clipped text #a 611 612', 'large-text clipped text #b 163 162', 'low-window clipped text #c 480 481'])
  assert.equal(p.findings[0].page, 'http://x.test/'); assert.equal(p.findings[0].had.width, 611); assert.equal(p.fine, false)
  const widths = f.log.filter(([n]) => n === 'narrow-window').map(([, v]) => v)
  assert.equal(new Set(widths).size, widths.length, 'no size is read twice'); assert.ok(Math.max(...widths) === 768, 'nothing above the last pass')
  assert.equal(f.log.filter((x) => x === 'closed').length, 6)
})

test('a fault of the normal page is listed there once, and one that is allowed there still counts under a condition', async () => {
  const page = { facts: () => text('#a', 9) }, p = await run(page)
  assert.deepEqual(brief(p), ['normal clipped text #a null null'])
  assert.deepEqual(p.tried.map((t) => [t.faults, t.known]), [[1, 0], ...Array(10).fill([0, 1])])
  assert.match(report([p], readProject('{}')), /tried      low-window 320px \| 1280 × 320, text 16px \| no fault, and 1 the normal page has too\n  fault      normal \| 1280 × 800, text 16px \| clipped text: #a .* \| fails at the normal size\n/)
  const gone = () => ({ texts: [line({ element: '#a', x: 9, seen: false })] })
  assert.equal((await run({ facts: gone })).fine, true, 'text that is hidden in the normal page too'); assert.deepEqual(brief(await run({ facts: (n) => (n === 'low-window' ? gone() : text('#a', 0)) })), ['low-window clipped text #a 799 800'])
  const q = await run(page, { off: ['narrow-container', 'large-text', 'long-labels', 'low-window'], exceptions: [{ element: '#a', condition: 'normal', reason: 'a sample' }] })
  assert.deepEqual(brief(q), ['normal clipped text #a null null', 'narrow-window clipped text #a 1280 null'])
  assert.deepEqual(q.findings.map((f) => f.reason), ['a sample', undefined]); assert.equal(q.findings[1].had.width, 1280); assert.equal(q.fine, false)
})

test('an exception covers one element under one condition, stays in the output, and is not used when it names several', async () => {
  const page = { facts: (n) => (n === 'normal' ? {} : { texts: [line({ element: '#a', x: 9 }), line({ element: '#b', x: 9 })] }) }, only = ['narrow-container', 'large-text', 'long-labels']
  const ex = (element, condition = 'low-window') => ({ off: only, exceptions: [{ element, condition, reason: 'a sample' }] })
  const p = await run(page, ex('#a'))
  assert.deepEqual(p.findings.filter((f) => f.reason).map((f) => `${f.condition} ${f.element} ${f.reason}`), ['low-window #a a sample'])
  assert.equal(p.findings.length, 4); assert.equal(p.fine, false)
  const all = await run({ facts: (n) => (n === 'low-window' ? text('#a', 9) : {}) }, ex('#a'))
  assert.equal(all.fine, true); assert.doesNotMatch(report([all], readProject(JSON.stringify(ex('#a')))), /not needed/); assert.match(report([all], readProject(JSON.stringify(ex('#a')))), /exception  low-window \| 1280 × 799, text 16px \| clipped text: #a .* \| allowed: a sample/)
  const many = await run({ ...page, named: () => ({ count: 2, element: null }) }, ex('button'))
  assert.equal(many.findings.filter((f) => f.reason).length, 0); assert.match(many.problems[0].why, /"button" names 2 elements and is not used/)
  const pair = await run({ facts: (n) => (n === 'low-window' ? { controls: [control('#a', [0, 0, 40, 40]), control('#b', [9, 0, 40, 40])] } : {}) }, ex('#b'))
  assert.deepEqual(pair.findings.map((f) => f.reason), ['a sample'], 'either control of a pair')
  assert.match(report([await run({}, ex('#a'))], readProject(JSON.stringify(ex('#a')))), /exception not needed: #a under low-window \(a sample\)/)
})

test('a size the page did not take fails the page, and nothing under that condition is judged', async () => {
  const p = await run({ off: 5, facts: (n) => (n === 'narrow-window' ? text('#a', 9) : {}) })
  assert.deepEqual(p.problems, [{ condition: 'narrow-window', why: 'the page did not take the size: width asked 768px, the page has 773px' }])
  assert.equal(p.fine, false); assert.deepEqual(p.findings, []); assert.ok(p.tried.some((t) => t.condition === 'low-window'), 'the other conditions are still tried')
})

test('a page that did not open is never fine, at the first load and at a later one', async () => {
  const p = await run({ open: () => 'net::ERR_FAILED' })
  assert.deepEqual([p.fine, p.tried, p.problems], [false, [], [{ condition: 'normal', why: 'did not open: net::ERR_FAILED' }]])
  const q = await run({ open: (log) => (log.length > 2 ? 'net::ERR_FAILED' : null) })
  assert.equal(q.fine, false); assert.deepEqual(q.problems.map((x) => x.condition), ['narrow-container', 'large-text', 'long-labels', 'low-window'])
  assert.match(report([p], readProject('{}')), /^NOT CHECKED http[^\n]*\n  problem    normal: did not open[\s\S]*1 page: 0 fine, 0 with faults, 1 not checked; 0 faults, 0 exceptions$/)
  const broken = await tryPage(async () => { throw new Error('gone\nstack') }, 'http://x.test/')
  assert.deepEqual([broken.fine, broken.problems], [false, [{ condition: 'normal', why: 'gone' }]])
})

test('what was not looked at is said', async () => {
  const p = await run({ wide: 500, nothing: 'long-labels', frames: 2, shadows: 3, facts: () => ({ controls: [control('#skip', [-999, 0, 9, 9], { reached: false })] }) }, { off: ['low-window'] })
  assert.deepEqual(p.notLooked, ['controls that are out of reach in the normal page too, such as a skip link or a closed panel: 1', 'what is inside frames: 2', 'what is inside shadow roots: 3', 'narrow-container at 640px: the container is 500px wide in the normal page', 'long-labels: the page has nothing to change', 'low-window: the project turned it off'])
  assert.deepEqual((await run({})).notLooked, []); assert.equal(p.fine, true)
  const text = report([p], readProject('{}'), ['a note'])
  assert.match(text, /not looked at on any page: colours; .*browsers other than Chromium; a note/); for (const n of p.notLooked) assert.ok(text.includes(`  not looked ${n}`), n)
  const two = await run({ boxes: 2 }, { container: 'section' })
  assert.deepEqual(two.problems, [{ condition: 'narrow-container', why: 'the container "section" names 2 elements; name one' }])
})

test('the container condition reads the container, and only that one', async () => {
  const seen = []
  await run({ facts: (n, v, inBox) => { seen.push(`${n} ${inBox}`); return {} } })
  assert.deepEqual([...new Set(seen)], ['normal false', 'narrow-window false', 'narrow-container true', 'large-text false', 'long-labels false', 'low-window false'])
  const asked = []; await tryPage((url, container) => { asked.push(container); return fake().open(url, container) }, 'http://x.test/', readProject('{"container":"#seats"}'))
  assert.deepEqual(asked, Array(6).fill('#seats'))
  assert.deepEqual(brief(await tryPage(fake({ facts: () => text('#a', 9) }).open, 'http://x.test/', undefined, {})), [], 'the rules it is given are the rules it uses')
})

test('every line prints the width, the height and the text size the page had', async () => {
  const p = await run({ facts: (n, v) => (n === 'narrow-window' && v < 400 ? text('#a', 9) : {}) }), out = report([p], readProject('{}')).split('\n').filter((l) => /^  (tried|fault|exception)/.test(l))
  assert.equal(out.length, 12); for (const l of out) assert.match(l, / \| \d+ × \d+, text 16px/)
  assert.ok(out.some((l) => /^  fault      narrow-window \| 399 × 800, text 16px \| clipped text: #a .* \| fails from 399px, fine at 400px$/.test(l)))
  const had = { width: 9, height: 8, text: 32, scale: [200, 200], container: 640, labels: 84 }
  assert.deepEqual(['normal', 'large-text', 'narrow-container', 'long-labels'].map((n) => sizes(n, had)), ['9 × 8, text 32px', '9 × 8, text 32px (200 %)', '9 × 8, text 32px, container 640px', '9 × 8, text 32px, labels 84 characters'])
  assert.equal(sizes('large-text', { ...had, text: null, scale: null }), '9 × 8, text none')
})

// ---- The command, with a stand-in for Playwright: pages are named by their address.
mkdirSync(join(scratch, 'pw/node_modules/playwright'), { recursive: true }); mkdirSync(join(scratch, 'with')); mkdirSync(join(scratch, 'none')); mkdirSync(join(scratch, 'broken/node_modules/playwright'), { recursive: true })
writeFileSync(join(scratch, 'broken/node_modules/playwright/index.js'), 'throw new Error("half installed")')
writeFileSync(join(scratch, 'pw/node_modules/playwright/index.js'), `
exports.chromium = { launch: async () => { if (process.env.NO_BROWSER) throw new Error('no executable\\nmore'); return { close: async () => {}, newContext: async ({ viewport }) => ({ close: async () => {}, newPage: async () => {
  let size = viewport, next = viewport, url, box = 1000, scale = 100, waited = 0
  return {
    goto: async (u) => { url = u; if (u.includes('down')) throw new Error('net::ERR_REFUSED\\nmore'); return { status: () => (u.includes('gone') ? 410 : 200) } },
    waitForTimeout: async (ms) => { waited += ms; if (ms >= 100) size = next }, url: () => (url.includes('moved') ? 'http://x.test/login' : url), setViewportSize: async (s) => { if (!url.includes('stuck')) next = s },
    evaluate: async (f, a) => {
      globalThis.uiGeometryConditions = {
        arrive: () => ({ title: '', h1: '', password: url.includes('door'), content: url.includes('late') && waited < 700 ? 0 : 1 }), prepare: (c) => ({ boxes: c === '.two' ? 2 : 1, box: c ?? 'main', width: 1000 }),
        set: (n, v) => { if (n === 'narrow-container') { if (url.includes('own')) return { container: v }; return { container: (box = v) } } if (url.includes('plain')) return null; if (n === 'large-text') return { scale: (scale = v) }; return { labels: 9 } },
        read: (selectors, inBox) => ({ had: { ...size, text: 16, scale: [scale, scale], container: box, labels: 9 }, facts: { sideways: { can: true, room: size.width, width: url.includes('wide') ? Math.max(600, size.width) : inBox && url.includes('box') ? 1400 : size.width, root: 'html', out: [] }, texts: [], controls: [] }, named: selectors.map((q) => ({ count: 1, element: q })), frames: 0, shadows: 0 }),
      }
      return typeof f === 'string' ? undefined : f(a)
    },
  }
} }) } } }`)
const off = ['long-labels'], PW = ['--playwright', join(scratch, 'pw')]
writeFileSync(join(scratch, 'with/ui-geometry.conditions.json'), JSON.stringify({ off, pages: ['http://x.test/one', 'http://x.test/two'] }))
writeFileSync(join(scratch, 'own.json'), JSON.stringify({ off, exceptions: [{ element: '#a', condition: 'low-window', reason: 'a sample' }] })); writeFileSync(join(scratch, 'bad.json'), '{"pagse":[]}')
const command = (args, { cwd = 'with', env = {} } = {}) => { const r = spawnSync(process.execPath, [here('./conditions.mjs'), ...args], { encoding: 'utf8', cwd: join(scratch, cwd), env: { ...process.env, NODE_PATH: '', ...env } }); return { code: r.status, out: r.stdout, err: r.stderr } }

test('the command: 0 for a fine page, 1 for a fault, a page that did not open, a login and a size not taken', () => {
  const at = (name) => command([`http://x.test/${name}`, '--wait', '0', ...PW]), fine = at('fine')
  assert.equal(fine.code, 0, fine.err); assert.match(fine.out, /^FINE http:\/\/x\.test\/fine\n/); assert.match(fine.out, /tried      narrow-window 320px \| 320 × 800/); assert.match(fine.out, /tried      low-window 320px \| 1280 × 320/)
  const wide = at('wide'); assert.equal(wide.code, 1); assert.match(wide.out, /fault      narrow-window \| 599 × 800, text 16px \| sideways scrolling: html sticks out 1px \| fails from 599px, fine at 600px/)
  const box = at('box'); assert.equal(box.code, 1); assert.match(box.out, /fault      narrow-container /); assert.doesNotMatch(box.out, /fault      (normal|low-window) /)
  assert.match(at('plain').out, /not looked large-text: the page has nothing to change/)
  assert.match(at('late').out, /is empty: no text and no control/); assert.equal(command(['http://x.test/late', '--wait', '700', ...PW]).code, 0, 'a longer wait')
  for (const [name, why] of [['moved', /shows a login: it moved to http:\/\/x\.test\/login/], ['down', /did not open: net::ERR_REFUSED\n/], ['gone', /did not open: it answered 410/], ['door', /shows a login: it has a password field/], ['stuck', /did not take the size: width asked 768px, the page has 1280px/], ['own', /did not take the size: container asked 640px, the page has 1000px/]]) { const r = at(name); assert.equal(r.code, 1, name); assert.match(r.out, /^NOT CHECKED /); assert.match(r.out, why) }
})

test('the command reads the project file of its folder or a named one, and says which', () => {
  const own = command([...PW, '--wait', '0'])
  assert.equal(own.code, 0, own.err); assert.match(own.out, /FINE http:\/\/x\.test\/one[\s\S]*FINE http:\/\/x\.test\/two[\s\S]*project file: ui-geometry\.conditions\.json\n2 pages: 2 fine/); assert.match(own.out, /long-labels: the project turned it off/)
  assert.match(command(['http://x.test/three', ...PW, '--wait', '0']).out, /the 2 pages of the project file, because pages were given\n1 page: /)
  const named = command(['http://x.test/one', '--project', join(scratch, 'own.json'), ...PW, '--wait', '0'], { cwd: 'none' }); assert.match(named.out, /own\.json\n1 page: 1 fine/); assert.match(named.out, /exception not needed: #a/)
  assert.match(command(['http://x.test/one', ...PW, '--wait', '0'], { cwd: 'none' }).out, /no project file \(ui-geometry\.conditions\.json\) in /)
  writeFileSync(join(scratch, 'more.json'), JSON.stringify({ off, container: '.two', exceptions: [{ element: 'html', condition: 'narrow-window', reason: 'a plan' }] }))
  const more = command(['http://x.test/wide', '--project', join(scratch, 'more.json'), ...PW, '--wait', '0']); assert.match(more.out, /the container "\.two" names 2 elements/); assert.match(more.out, /exception  narrow-window .* allowed: a plan/)
  const json = JSON.parse(command(['http://x.test/wide', ...PW, '--wait', '0', '--json']).out)
  assert.deepEqual([json.pages[0].findings[0].page, json.pages[0].findings[0].fails, json.pages[0].fine], ['http://x.test/wide', 599, false]); assert.ok(json.notLooked.includes('colours'))
  writeFileSync(join(scratch, 'none/a page.html'), ''); assert.match(command(['a page.html', ...PW, '--wait', '0'], { cwd: 'none' }).out, /file:\/\/\/.*\/a%20page\.html/)
})

test('the command says why it cannot run, with exit 2', () => {
  const no = (why, args, more) => { const r = command(args, { cwd: 'none', ...more }); assert.equal(r.code, 2, r.out); assert.match(r.err, why); assert.match(r.err, /^cannot try: /) }
  no(/give a URL or an HTML file/, PW); no(/nowhere\.html is neither a URL nor a file/, ['nowhere.html', ...PW]); no(/unknown option --widths/, ['http://x.test/', '--widths', ...PW])
  no(/--wait takes milliseconds/, ['http://x.test/', '--wait', 'soon', ...PW]); no(/--project needs a value/, ['http://x.test/', '--project']); no(/--project needs a value/, ['http://x.test/', '--project', '--json'])
  no(/bad\.json: unknown key "pagse"/, ['http://x.test/', '--project', join(scratch, 'bad.json')]); no(/absent\.json: ENOENT/, ['http://x.test/', '--project', 'absent.json'])
  no(/playwright does not resolve from /, ['http://x.test/']); no(/playwright failed to load: half installed/, ['http://x.test/', '--playwright', join(scratch, 'broken')])
  no(/the browser did not start: no executable\n/, ['http://x.test/', ...PW], { env: { NO_BROWSER: '1' } })
})

// ---- Real pages in Chromium
const inBrowser = (name, fn) => test(name, { skip: browser ? false : why }, fn)
const fixture = (name) => pathToFileURL(here(`./fixtures/conditions/${name}.html`)).href

inBrowser('fixtures: each planted fault is found alone, at its size, and not without its rule', async () => {
  const open = openWith(browser, 50), without = (gone) => Object.fromEntries(Object.entries(RULES).filter(([k]) => k !== gone))
  for (const [name, finding, want] of [
    ['sideways', 'sideways scrolling', 'narrow-window sideways scrolling #banner 599 600'],
    ['container', 'sideways scrolling', 'narrow-container sideways scrolling #columns > p:nth-of-type(2) 499 500'],
    ['clipped', 'clipped text', 'large-text clipped text #price 163 162'],
    ['overlap', 'overlapping controls', 'long-labels overlapping controls #save 185 184'],
    ['unreachable', 'control out of reach', 'low-window control out of reach #send 379 380'],
    ['touch', 'touch areas that meet', 'narrow-window touch areas that meet #up 398 399'],
  ]) {
    const p = await tryPage(open, fixture(name))
    assert.deepEqual([brief(p), p.problems], [[want], []], name)
    assert.deepEqual(brief(await tryPage(open, fixture(name), readProject('{}'), without(finding))), [], `${name} without its rule`)
  }
  const fine = await tryPage(open, fixture('fine'))
  assert.deepEqual([fine.fine, brief(fine), fine.problems, fine.tried.length], [true, [], [], 11])
})

inBrowser('fixtures: a login and a page that keeps its own sizes are not checked', async () => {
  const open = openWith(browser, 50), login = await tryPage(open, fixture('login')), own = await tryPage(open, fixture('ignores'))
  assert.deepEqual([login.fine, login.problems[0].why], [false, 'shows a login: it has a password field'])
  assert.deepEqual([own.fine, own.problems.map((p) => p.why)], [false, ['the page did not take the size: container asked 640px, the page has 1280px', 'the page did not take the size: text asked 150 %, the page has text at 100 %']])
  assert.equal((await tryPage(open, fixture('absent'))).problems[0].why.startsWith('did not open: '), true)
})

/** What conditions.js reads on a small page, 1280 × 800, after one change. */
const read = async (body, { set, container = null, selectors = [], html = '' } = {}) => {
  const file = join(scratch, 'small.html'); writeFileSync(file, `<!doctype html><html ${html}><meta charset="utf-8"><style>* { box-sizing: border-box } body { margin: 0; font: 16px/20px Arial } button { padding: 0; border: 0; font: inherit; width: 40px; height: 40px }</style><body>${body}</body></html>`)
  const s = await openWith(browser, 0)(pathToFileURL(file).href, container)
  try { const asked = set ? await s.set(...set) : null; const r = await s.read(selectors, !!container); return { ...r, ...r.facts, asked, box: s.box, arrival: s.arrival, control: (id) => r.facts.controls.find((c) => c.element === `#${id}`), line: (id) => r.facts.texts.find((t) => t.element === `#${id}`) } } finally { await s.close() }
}
const ids = (list) => list.map((x) => x.element)

inBrowser('in the page: what counts as shown, and the name of an element', async () => {
  const p = await read('<button id="a">A</button><button id="b" style="opacity:0">B</button><button id="c" style="visibility:hidden">C</button><div inert><button id="d">D</button></div><button id="e" style="width:0;height:9px"></button><button id="f" style="width:9px;height:0"></button><p class="x">One</p><p>Two</p><i id="twin">x</i><i id="twin">y</i><b id="1 b">z</b>')
  assert.deepEqual(ids(p.controls), ['#a']); assert.deepEqual(ids(p.texts), ['#a', 'body > p:nth-of-type(1)', 'body > p:nth-of-type(2)', 'body > i:nth-of-type(1)', 'body > i:nth-of-type(2)', '#\\31 \\ b'])
  const n = await read('<button id="a" aria-label="Close">x</button><button id="b"> Save  it </button><input id="c" value="Lamp"><a id="d" href="#">' + 'x'.repeat(40), { selectors: ['button', '#a', 'nav'] })
  assert.deepEqual(['a', 'b', 'c'].map((i) => n.control(i).name), ['Close', 'Save it', 'Lamp']); assert.equal(n.control('d').name, 'x'.repeat(30)); assert.deepEqual(n.named, [{ count: 2, element: null }, { count: 1, element: '#a' }, { count: 0, element: null }])
})

inBrowser('in the page: what scrolling can and cannot bring back', async () => {
  const deep = '<div style="height:2000px"></div><button id="a">A</button>', at = async (body, more) => (await read(body, more)).control('a')?.reached
  assert.equal(await at(deep), true, 'the window scrolls')
  assert.equal(await at(`<style>body { overflow: hidden; height: 100vh }</style>${deep}`), false, 'body says no for the window')
  assert.equal(await at(`<style>html { overflow: hidden }</style>${deep}`), false, 'html says no')
  assert.equal(await at(`<style>html { overflow: clip }</style>${deep}`), false, 'clip is a no as well')
  assert.equal(await at(`<style>html { overflow: hidden } body { height: 100vh; overflow: auto }</style>${deep}`), true, 'body scrolls by itself')
  assert.equal(await at(`<style>html { overflow: hidden } body { height: 100vh; overflow: hidden }</style>${deep}`), false)
  assert.equal(await at('<button id="a" style="position:absolute;left:-999px">A</button>'), false, 'before the start')
  assert.equal(await at('<button id="a" style="position:fixed;top:2000px">A</button><div style="height:3000px"></div>'), false, 'fixed')
  assert.equal(await at('<style>body { overflow: hidden; height: 50px }</style><div style="height:200px"></div><button id="a">A</button>'), true, 'the window takes the overflow of body, so body cuts nothing')
  assert.deepEqual((await read('<style>html { overflow: hidden }</style><button id="a" style="margin-left:1260px">A</button>')).control('a').rects[0], [1260, 0, 20, 40], 'what shows of it in a window that does not scroll')
  assert.equal(await at('<div style="transform:translateX(0)"><button id="a" style="position:fixed;top:2000px">A</button></div>'), true, 'fixed in a moved box scrolls with it')
  assert.equal(await at(`<div style="height:100px;overflow:auto">${deep}</div>`), true, 'an inner area scrolls')
  assert.equal(await at(`<div style="height:100px;overflow:hidden">${deep}</div>`), false, 'a cut box does not')
  assert.equal(await at(`<div style="height:100px;overflow:hidden"><div style="position:absolute;top:150px"><button id="a">A</button></div></div>`), true, 'it does not hold the cut box as its own')
  assert.equal(await at(`<div style="position:fixed;inset:0;overflow:auto;display:flex;align-items:center"><div style="height:3000px"><button id="a">A</button></div></div>`), false, 'centred past the start of its scroll area')
  assert.equal(await at(`<div style="position:fixed;top:0;height:2000px;overflow:auto"><div style="height:2500px"></div><button id="a">A</button></div>`), false, 'the end of a scroll area that is itself outside')
  assert.equal(await at(`<div id="s" style="height:100px;overflow:auto"><button id="a">A</button><div style="height:900px"></div></div><script>s.scrollTop = 500</script>`), true, 'already scrolled past')
  assert.equal(await at('<div dir="rtl" style="width:100px;overflow:auto"><div style="width:900px;text-align:left"><button id="a">A</button></div></div>'), true, 'right to left')
  assert.equal(await at('<div dir="rtl" style="width:100px;overflow:auto"><div style="width:900px"><button id="a" style="position:relative;left:300px">A</button></div></div>'), false, 'right to left, before the start')
  assert.equal(await at('<div style="width:1px;height:1px;overflow:hidden;position:absolute"><button id="a">A</button></div>'), undefined, 'hidden on purpose')
  assert.equal(await at('<div><span style="overflow:hidden"><button id="a">A</button></span></div>'), true, 'overflow does nothing inline')
})

inBrowser('in the page: cut text', async () => {
  const t = async (style, inner = 'Twenty four euros', more) => (await read(`<p id="a" style="margin:0;${style}">${inner}</p>`, more)).line('a')
  const whole = await t(''); assert.deepEqual([whole.x, whole.y, whole.seen, whole.by, whole.ellipsis, whole.size], [0, 0, true, null, false, 16])
  const across = await t('width:60px;overflow:hidden;white-space:nowrap'); assert.ok(across.x > 50 && across.y === 0 && across.seen); assert.equal(across.by, '#a')
  assert.equal((await t('width:60px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis')).ellipsis, true)
  assert.ok((await t('width:60px;overflow:auto;white-space:nowrap')).x < 1)
  const down = await t('width:60px;height:20px;overflow:hidden'); assert.ok(down.y > 16 && down.seen, 'a line that is gone whole, beside one that shows')
  assert.equal((await t('height:20px;overflow:hidden;padding-top:60px')).seen, false); assert.equal((await t('width:60px;overflow:hidden;padding-left:90px')).seen, false)
  const start = await t('overflow:hidden;white-space:nowrap;text-indent:-30px'); assert.ok(start.x > 29 && start.x < 31, 'cut at its start')
  assert.equal((await read('<div id="s" style="height:100px;overflow:auto"><p id="a">A</p><div style="height:900px"></div></div><script>s.scrollTop = 500</script>')).line('a').y, 0, 'already scrolled past')
  assert.equal(await t('width:1px;height:1px;overflow:hidden'), undefined)
})

inBrowser('in the page: what sticks out sideways', async () => {
  const s = async (body, more) => { const r = (await read(body, more)).sideways; return [r.can, r.width > r.room, ...ids(r.out)] }
  assert.deepEqual(await s('<div id="a" style="width:1500px"><p style="width:1500px">A</p></div>'), [true, true, '#a'], 'the outermost')
  assert.deepEqual(await s('<div><p id="a" style="width:1500px">A</p></div>'), [true, true, '#a'])
  assert.deepEqual(await s(`<p id="a">${'x'.repeat(300)}</p>`), [true, true, '#a'], 'a long word')
  assert.deepEqual(await s('<div style="overflow:auto"><p style="width:1500px">A</p></div>'), [true, false])
  assert.deepEqual(await s('<p style="position:fixed;width:1500px">A</p>'), [true, false]); assert.deepEqual(await s('<div id="b" style="width:1500px">B</div><p style="position:fixed;width:1600px">A</p>'), [true, true, '#b'], 'not a fixed box')
  assert.equal((await s('<style>body { overflow-x: hidden }</style><div id="a" style="width:1500px">A</div>'))[0], false); assert.equal((await s('<style>html { overflow-x: clip }</style><div id="a" style="width:1500px">A</div>'))[0], false)
  assert.deepEqual(await s('<div id="a" style="width:1500px">A</div>', { html: 'dir="rtl"' }), [true, true, '#a'], 'right to left')
  const by = async (body, more) => (await read(body, more)).sideways.out.map((o) => o.by)
  assert.deepEqual(await by('<script>addEventListener("load", () => scrollTo(100, 0))</script><div id="a" style="width:1500px">A</div>'), [220], 'already scrolled')
  const inside = '<main id="m" style="width:200px;border-left:9px solid"><p id="a" style="width:1000px">A</p></main><p style="width:1500px">B</p>'
  assert.deepEqual(await s(inside, { container: '#m' }), [true, true, '#a']); assert.equal((await s(inside.replace('width:200px', 'width:200px;overflow:hidden'), { container: '#m' }))[0], false)
  assert.deepEqual(await by(inside, { container: '#m' }), [809], 'from the inner edge of its border'); assert.deepEqual(await by(`<style>html { overflow: hidden }</style>${inside.replace('1000px', '1500px')}`, { container: '#m' }), [1309], 'the window does not cut it')
  assert.deepEqual(await s(inside.replace('width:200px', 'width:200px;overflow:auto'), { container: '#m' }), [true, true, '#a'], 'its own edge does not cut it'); assert.deepEqual(await s(inside.replace('</main>', '<b style="position:fixed;left:0;width:1200px">C</b></main>'), { container: '#m' }), [true, true, '#a'], 'not a fixed box')
  assert.equal((await read(inside, { container: '#m' })).sideways.root, '#m'); assert.equal((await read(inside)).sideways.root, 'html')
})

inBrowser('in the page: controls and their touch areas', async () => {
  const more = '#a::after { content: ""; position: absolute; inset: -5px }', t = async (css, body = '<button id="a">A</button>') => (await read(`<style>#a { ${css} } ${more}</style>${body}`)).control('a').touch
  assert.deepEqual(await t('position: relative; left: 9px; top: 9px'), [4, 4, 50, 50]); assert.deepEqual(await t('position: relative; border: 2px solid; left: 9px; top: 9px'), [6, 6, 46, 46])
  assert.deepEqual(await t('margin: 9px'), [9, 9, 40, 40], 'the box of another element')
  assert.deepEqual(await t('position: relative; left: 9px; top: 9px; } #a::after { pointer-events: none'), [9, 9, 40, 40]); assert.deepEqual(await t('position: relative; left: 9px; top: 9px; } #a#a::after { position: static'), [9, 9, 40, 40]); assert.deepEqual(await t('position: relative; left: 9px; top: 9px; } #a#a::after { content: none'), [9, 9, 40, 40])
  assert.deepEqual((await read('<style>#a { position: relative; left: 9px; top: 9px } #a::before { content: ""; position: absolute; inset: -5px }</style><button id="a">A</button>')).control('a').touch, [4, 4, 50, 50])
  const label = (type) => `<style>input { display: block; margin: 0; width: 13px; height: 13px } label { position: absolute; left: 0; top: 0; width: 90px; height: 30px }</style><input id="a" type="${type}"><label for="a">All</label>`
  assert.deepEqual((await read(label('checkbox'))).control('a').touch, [0, 0, 90, 30]); assert.deepEqual((await read(label('radio'))).control('a').touch, [0, 0, 90, 30]); assert.deepEqual((await read(label('text'))).control('a').touch, [0, 0, 13, 13])
  assert.equal((await read('<div style="height:20px;overflow:auto"><button id="a">A</button></div>')).control('a').touch, null); assert.equal((await read('<div style="width:20px;overflow:auto"><button id="a">A</button></div>')).control('a').touch, null)
  const c = await read('<div id="bar" style="position:sticky;top:0"><button id="a">A</button></div><div id="low" style="position:fixed;bottom:0"><button id="b">B</button></div><a id="c" href="#"><button id="d">D</button></a><p>See <a id="e" href="#">it</a> now</p><p> <a id="f" href="#">all</a> </p><p>Or <button id="g">G</button></p><input id="h"><textarea id="i"></textarea><select id="j"></select><button id="k" style="white-space:nowrap"><span>a label that is long</span></button>')
  assert.deepEqual(['a', 'b', 'c'].map((i) => c.control(i).layer), ['#bar', '#low', '']); assert.deepEqual(c.control('d').inside, ['#c'])
  assert.deepEqual(['e', 'f', 'g'].map((i) => c.control(i).inText), [true, false, false]); assert.deepEqual(['h', 'i', 'j', 'k'].map((i) => c.control(i).field), [true, true, true, false])
  assert.ok(c.control('k').rects.some((r) => r[2] > 100), 'its label counts as part of it'); assert.equal(c.control('k').box[2], 40)
  assert.equal((await read('<button id="a" style="white-space:nowrap;overflow:hidden">a label that is long</button>')).control('a').rects.every((r) => r[2] <= 40), true, 'only what shows of it')
})

inBrowser('in the page: every kind of control is one', async () => {
  const roles = ['button', 'link', 'tab', 'checkbox', 'radio', 'switch', 'menuitem', 'option', 'slider', 'combobox']
  const p = await read(`<a href="#">A</a><a>no</a><button>B</button><input><input type="hidden"><select></select><textarea></textarea><details><summary>S</summary></details>${roles.map((r) => `<b role="${r}">${r}</b>`).join('')}<b role="note">no</b>`)
  assert.deepEqual(p.controls.map((c) => c.element.replace(/^body > |:nth-of-type\(\d+\)/g, '')), ['a', 'button', 'input', 'select', 'textarea', 'details > summary', ...roles.map(() => 'b')])
})

inBrowser('in the page: text size, labels and container change, and are read back from the page', async () => {
  const body = '<style>h1 { font-size: 2rem } small { font-size: 10px !important } i { font-size: 0 }</style><h1>Big</h1><p>Most of the text is here</p><small>s</small><i>none</i><p hidden style="font-size:30px">' + 'Text that nobody sees. '.repeat(20)
  const plain = await read(body), big = await read(body, { set: ['large-text', 200] })
  assert.deepEqual([plain.had.text, plain.had.scale, big.had.text, big.had.scale, big.asked.scale], [16, [100, 100], 32, [200, 200], 200]); assert.deepEqual(big.texts.map((t) => t.size), [64, 32, 20])
  assert.deepEqual((await read('<style>* { transition: all 5s }</style><p>A</p>', { set: ['large-text', 200] })).had.scale, [200, 200], 'a slow transition is not waited for')
  assert.deepEqual((await read('<p>A</p><p id="b">B</p><script>new MutationObserver(() => b.remove()).observe(b, { attributes: true })</script>', { set: ['large-text', 200] })).had.scale, [200, 200], 'text the page took away')
  assert.equal((await read('<img alt="">', { set: ['large-text', 200] })).asked, null); assert.equal((await read('<p>no label</p>', { set: ['long-labels', 200] })).asked, null)
  assert.deepEqual((await read('<img alt="">')).had.scale, null); assert.equal((await read('<img alt="">')).had.text, null)
  const labels = '<button>Save <b>it</b></button><label>Name</label><fieldset><legend>Who</legend></fieldset><table><tr><th>Day</th><td>Cell</td></tr></table><input type="submit" value="Send"><input type="button" value="Go"><input type="reset" value="Undo"><input type="submit" value="Off" hidden><label><a href="#">Help</a></label><button><i aria-hidden="true">menu</i></button><button hidden>Off</button><p>Text</p>'
  const l = await read(labels, { set: ['long-labels', 200] }), before = await read(labels)
  assert.equal(before.had.labels, 5 + 2 + 4 + 3 + 3 + 4 + 2 + 4 + 4); assert.equal(l.had.labels, 9 + 4 + 8 + 6 + 6 + 8 + 4 + 8 + 8); assert.equal(l.asked.labels, l.had.labels); assert.equal(l.controls[0].name, 'Save Sav it i')
  const gone = await read('<button id="a">Save</button><script>new MutationObserver(() => { a.textContent = "Save" }).observe(a, { characterData: true, subtree: true })</script>', { set: ['long-labels', 200] })
  assert.notEqual(gone.had.labels, gone.asked.labels, 'a label the page wrote anew')
  const box = async (b, more) => { const r = await read(b, { set: ['narrow-container', 300], ...more }); return [r.box.box, r.box.boxes, r.had.container] }
  assert.deepEqual(await box('<style>main { min-width: 900px !important }</style><main style="padding:20px;box-sizing:content-box">A</main>'), ['body > main', 1, 300]); assert.deepEqual(await box('<div role="main">A</div>'), ['body > div', 1, 300]); assert.deepEqual(await box('<div>A</div>'), ['body', 1, 300])
  assert.deepEqual(await box('<div style="display:flex"><main style="flex:1">A</main></div>'), ['body > div > main', 1, 300]); assert.deepEqual(await box('<main>A</main><div id="b">B</div>', { container: '#b' }), ['#b', 1, 300])
  assert.equal((await read('<p>A</p><p>B</p>', { container: 'p' })).box.boxes, 2)
})

inBrowser('in the page: what it shows on arrival, and what is not read', async () => {
  const a = (await read('<title>Orders</title><h1> Hello </h1><input type="password" hidden>')).arrival
  assert.deepEqual([a.title, a.h1, a.password, a.content > 0, a.status, a.url === a.asked], ['Orders', 'Hello', false, true, 200, true])
  assert.equal((await read('<input type="password">')).arrival.password, true); assert.equal((await read('<div></div><p hidden>A</p>')).arrival.content, 0); assert.equal((await read('<input>')).arrival.content, 1); assert.equal((await read('<p>A</p>')).arrival.content, 1)
  const n = await read('<iframe></iframe><div><template shadowrootmode="open">x</template></div>'); assert.deepEqual([n.frames, n.shadows], [1, 1])
})
