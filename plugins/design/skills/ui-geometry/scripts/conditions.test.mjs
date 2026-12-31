// node --test conditions.test.mjs
// The rules, the narrowing, the project file, the report and the command run without a browser: on written facts, a page
// that is an object, and a stand-in for Playwright. check-conditions-browser.mjs checks the same command on real pages.
import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { symlinkSync, mkdtempSync, mkdirSync, readdirSync, readFileSync, writeFileSync, rmSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { RULES, judge, refused, differs, readProject, valuesOf, breakpointWidths, tryPage, report, sizes } from './conditions.mjs'

const here = (name) => fileURLToPath(new URL(name, import.meta.url))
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

test('pairs: every side counts, whichever control comes first', () => {
  const both = (a, b, more = {}, other = {}) => { const [x, y] = [control('a', a, more), control('b', b, other)]; const one = found({ controls: [x, y] }), two = found({ controls: [y, x] }); assert.equal(one.length, two.length, `${a} ${b}`); return one.map((f) => f.replace(/ a b$/, '')).join() }
  const large = [100, 300, 60, 80], over = (box) => both(large, box)
  for (const [box, side] of [[[42, 310, 60, 50], 'left'], [[158, 310, 70, 50], 'right'], [[110, 242, 30, 60], 'above'], [[110, 378, 30, 70], 'below']]) assert.equal(over(box), 'overlapping controls', side)
  for (const box of [[40, 310, 60, 50], [160, 310, 70, 50], [110, 240, 30, 60], [110, 380, 30, 70]]) assert.equal(over(box), '', `beside it: ${box}`)
  const field = (box) => both(large, box, { field: true }); assert.equal(field(large), '', 'as large as the field')
  for (const box of [[99, 310, 40, 40], [121, 310, 40, 40], [110, 299, 40, 40], [110, 341, 40, 40]]) assert.equal(field(box), 'overlapping controls', `sticks out of the field: ${box}`)
  // A target of 20 by 20 has its middle 10px inside; under 12px from the large one is too near.
  for (const [box, side] of [[[79, 330, 20, 20], 'left'], [[161, 330, 20, 20], 'right'], [[120, 279, 20, 20], 'above'], [[120, 381, 20, 20], 'below']]) assert.equal(both(large, box), 'touch areas that meet', side)
  assert.equal(both(large, [80, 280, 20, 20]), '', 'at the corner, 14px from it'); assert.equal(both(large, [78, 320, 10, 50]), '', 'a narrow one, its middle 17px from it')
  for (const box of [[78, 330, 20, 20], [162, 330, 20, 20], [120, 278, 20, 20], [120, 382, 20, 20], [78.01, 330, 20, 20]]) assert.equal(both(large, box), '', `12px from it: ${box}`)
  assert.equal(both([10, 300, 20, 20], [10, 323.9, 20, 20]), 'touch areas that meet'); assert.equal(both([10, 300, 20, 20], [10, 324, 20, 20]), ''); assert.equal(both([10, 300, 20, 20], [10, 323.99, 20, 20]), '', 'a rounded 24px')
  assert.equal(both(large, [110, 310, 30, 30], {}, { inText: true }), 'overlapping controls', 'one of them in a sentence')
})

test('one element can have two faults, and one control can meet two others', () => {
  assert.deepEqual(found({ sideways: { can: true, room: 320, width: 400, root: 'html', out: [{ element: 'p', by: 80 }] }, texts: [line({ x: 9 })] }), ['sideways scrolling p', 'clipped text p'])
  assert.deepEqual(found({ controls: [control('a', [0, 0, 90, 40]), control('b', [0, 0, 30, 40]), control('c', [50, 0, 30, 40])] }), ['overlapping controls a b', 'overlapping controls a c'])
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
  assert.deepEqual(differs({ width: 320.5, scale: 201 }, had), [], 'a rounded size'); assert.equal(differs({ width: 320.6 }, had).length, 1); assert.equal(differs({ scale: 201.1 }, had).length, 1)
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
  const all = 'narrow-window, narrow-container, large-text, long-labels, low-window', says = (text, message) => assert.throws(() => readProject(text), { message })
  says('{"off":["wide"]}', `off names the condition "wide"; the conditions are ${all}`); says(e({ condition: 'any' }), `an exception names the condition "any"; the conditions are ${all}, normal`)
  says('{"add":{"narrow-window":[1280]}}', 'add narrow-window: 1280 must be a whole number under 1280'); says('{"add":{"narrow-container":[0]}}', 'add narrow-container: 0 must be a whole number over 0')
  says('{"exceptions":[{}]}', 'an exception needs an element, a condition and a reason; {} has no element'); assert.deepEqual(readProject('{"add":{"low-window":[1]}}').add, { 'low-window': [1] })
  assert.deepEqual(readProject('{}'), { pages: [], container: null, off: [], add: {}, exceptions: [] })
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
  const open = async (url, container, scan) => {
    if (page.open) { const e = page.open(log); if (e) return { arrival: { error: e } } }
    let now = ['normal', null]
    const s = {
      arrival: { asked: url, url, status: 200, title: '', h1: '', password: false, content: 1 }, box: { boxes: page.boxes ?? 1, width: page.wide ?? 1000, media: scan && page.media },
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

test('width features include both ends of ranges and only the adjacent whole pixels', () => {
  assert.deepEqual(breakpointWidths(['(min-width: 37.5em), (width: 600px)', 'screen and (max-width:40REM)']), [641, 640, 639, 601, 600, 599])
  assert.deepEqual(breakpointWidths(['(500.25px < width <= 660px) and (height > 800px)', '(55em >= width > 50rem)']), [881, 880, 879, 801, 800, 799, 661, 660, 659, 501, 500])
  assert.deepEqual(breakpointWidths(['(width = 320px)', '(1280px >= width)', '(width > 9000px)', '(device-width: 450px)', '(width <= 250px)']), [1279, 321, 320])
})

test('the width limit keeps defaults and project values first and reports the exact remainder', async () => {
  const queries = Array.from({ length: 11 }, (_, i) => `(width > ${1000 - 10 * i}px)`)
  const page = { media: { queries, unreadable: ['https://styles.test/other.css'] } }
  const p = await run(page, { add: { 'narrow-window': [330, 330, 768] } })
  const widths = (r) => r.tried.filter((t) => t.condition === 'narrow-window').map((t) => t.value)
  assert.deepEqual(widths(p), [...breakpointWidths(queries).slice(0, 28), 768, 480, 330, 320])
  assert.deepEqual(p.notLooked, ['narrow-window: cannot read style sheet https://styles.test/other.css', 'narrow-window: width limit reached, skipped 910, 909, 901, 900, 899 px'])
  assert.deepEqual([p.fine, p.findings], [true, []])
  const off = await run(page, { off: ['narrow-window'], add: { 'narrow-window': [333] } })
  assert.deepEqual([widths(off), off.notLooked], [[333], []])
})

test('even a different fault at every width cannot make narrowing unbounded', async () => {
  const f = fake({ facts: (name, v) => name === 'narrow-window' && v < 1280 ? text(`#at${v}`, 10) : {} })
  const p = await tryPage(f.open, 'http://x.test/')
  assert.equal(f.log.filter(([name]) => name === 'narrow-window').length, 1 + 64)
  assert.ok(p.notLooked.some((message) => message.includes('width limit reached')))
  assert.equal(p.findings.length, 64)
  assert.match(report([p], readProject('{}')), /fails at 320px, fine at 480px/)
})

test('the smallest failing size is found by narrowing down, from the last value that passed', async () => {
  const f = fake({ facts: (n, v) => (n === 'narrow-window' && v <= 611 ? text('#a', 9) : n === 'large-text' && v >= 163 ? text('#b', 9) : n === 'low-window' && v <= 480 ? text('#c', 9) : {}) })
  const p = await tryPage(f.open, 'http://x.test/')
  assert.deepEqual(brief(p), ['narrow-window clipped text #a 611 612', 'large-text clipped text #b 163 162', 'low-window clipped text #c 480 481'])
  assert.equal(p.findings[0].page, 'http://x.test/'); assert.equal(p.findings[0].had.width, 611); assert.equal(p.fine, false)
  const widths = f.log.filter(([n]) => n === 'narrow-window').map(([, v]) => v)
  assert.equal(new Set(widths).size, widths.length, 'no size is read twice'); assert.deepEqual(widths.slice(0, 4), [1280, 768, 480, 624], 'the start, then the values, then between the last pass and the first fault')
  assert.equal(f.log.filter((x) => x === 'closed').length, 6)
})

test('a fault of the normal page is listed there once, and one that is allowed there still counts under a condition', async () => {
  const page = { facts: () => text('#a', 9) }, p = await run(page)
  assert.deepEqual(brief(p), ['normal clipped text #a null null'])
  assert.deepEqual(p.tried.map((t) => [t.faults, t.known]), [[1, 0], ...Array(11).fill([0, 1])])
  assert.match(report([p], readProject('{}')), /tried      low-window 320px \| 1280 × 320, text 16px \| no fault, and 1 the normal page has too\n  fault      normal \| 1280 × 800, text 16px \| clipped text: #a .* \| fails at the normal size\n/)
  const gone = () => ({ texts: [line({ element: '#a', x: 9, seen: false })] })
  assert.equal((await run({ facts: gone })).fine, true, 'text that is hidden in the normal page too'); assert.deepEqual(brief(await run({ facts: (n, v) => (n === 'low-window' && v < 800 ? gone() : text('#a', 0)) })), ['low-window clipped text #a 799 800'])
  const q = await run(page, { off: ['narrow-container', 'large-text', 'long-labels', 'low-window'], exceptions: [{ element: '#a', condition: 'normal', reason: 'a sample' }] })
  assert.deepEqual(brief(q), ['normal clipped text #a null null', 'narrow-window clipped text #a 1280 null'])
  assert.deepEqual(q.findings.map((f) => f.reason), ['a sample', undefined]); assert.equal(q.findings[1].had.width, 1280); assert.equal(q.fine, false)
})

test('every condition reads its own start first, and a fault that is there already is one of the normal size', async () => {
  const at = async (condition, normal) => { const p = await run({ wide: 400, facts: (n, v, inBox) => (n === condition ? text('#a', 9) : {}) }); assert.deepEqual(brief(p), [`${condition} clipped text #a ${normal} null`]); return p }
  const p = await at('narrow-container', 400)
  assert.deepEqual(p.tried.filter((t) => t.condition === 'narrow-container').map((t) => [t.value, t.faults, t.had.container]), [[400, 1, 400], [320, 1, 320]])
  assert.match(report([p], readProject('{}')), /  tried      narrow-container 400px \| 1280 × 800, text 16px, container 400px \| 1 fault\n[\s\S]*  fault      narrow-container \| 1280 × 800, text 16px, container 400px \| .* \| fails at the normal size\n/)
  await at('narrow-window', 1280); await at('low-window', 800); await at('large-text', 100); await at('long-labels', 100)
  const healed = await run({ wide: 400, facts: (n, v) => (n === 'narrow-container' && v === 400 ? text('#a', 9) : {}) }); assert.deepEqual(brief(healed), ['narrow-container clipped text #a 400 null'], 'also when it is gone in a narrower one')
  const alone = await run({ wide: 300, facts: (n) => (n === 'narrow-container' ? text('#a', 9) : {}) }); assert.deepEqual(brief(alone), ['narrow-container clipped text #a 300 null'], 'also when no value is narrower')
  const allowed = await run({ facts: (n, v) => (n === 'normal' || v === 1280 ? text('#a', 9) : {}) }, { exceptions: [{ element: '#a', condition: 'normal', reason: 'a sample' }] })
  assert.deepEqual(brief(allowed), ['normal clipped text #a null null'], 'allowed in the normal page, and no value of the condition has it')
})

test('no line calls a size fine that was not read with the rule that found the fault', async () => {
  for (const fails of [1, 319, 320, 321, 479, 480, 640, 767, 999, 1000]) {
    const read = new Map(), p = await run({ facts: (n, v) => { const f = n !== 'normal' && !n.startsWith('l') && v <= fails; read.set(`${n} ${v}`, f); return f ? text('#a', 9) : {} } })
    for (const f of p.findings) { assert.equal(read.get(`${f.condition} ${f.fails}`), true); if (f.fine !== null) assert.equal(read.get(`${f.condition} ${f.fine}`), false, `${f.condition} ${f.fine}`) }
    assert.equal(p.findings.length, fails < 320 ? 0 : 2)
  }
})

// Faults that take turns: each element has its own sizes, from the mildest to the hardest it fails at.
const turns = (sizes) => (n, v) => ({ texts: Object.entries(sizes[n] ?? {}).filter(([, [mild, hard]]) => v >= Math.min(mild, hard) && v <= Math.max(mild, hard)).map(([element]) => line({ element, x: 9 })) })

test('a fault that is only seen between the tried values is narrowed and listed too, in every condition', async () => {
  const all = { 'narrow-window': { '#a': [700, 600], '#b': [599, 500], '#c': [499, 1] }, 'narrow-container': { '#a': [699, 500], '#b': [499, 1] }, 'large-text': { '#a': [110, 120], '#b': [121, 130], '#c': [131, 999] }, 'long-labels': { '#a': [130, 160], '#b': [161, 999] }, 'low-window': { '#a': [700, 600], '#b': [599, 1] } }
  assert.deepEqual(brief(await run({ facts: turns(all) })), [
    'narrow-window clipped text #a 700 701', 'narrow-window clipped text #b 599 600', 'narrow-window clipped text #c 499 500', 'narrow-container clipped text #a 699 700', 'narrow-container clipped text #b 499 500',
    'large-text clipped text #a 110 109', 'large-text clipped text #b 121 120', 'large-text clipped text #c 131 130', 'long-labels clipped text #a 130 129', 'long-labels clipped text #b 161 160', 'low-window clipped text #a 700 701', 'low-window clipped text #b 599 600'])
  const pair = await run({ facts: (n, v) => (n === 'narrow-window' ? { controls: [control('#a', [0, 0, 20, 20]), control('#b', [Math.max(0, v - 560), 0, 20, 20])] } : {}) })
  assert.deepEqual(brief(pair), ['narrow-window touch areas that meet #a 583 584', 'narrow-window overlapping controls #a 578 579'])
  const back = await run({ facts: turns({ 'narrow-window': { '#a': [1000, 1000], '#b': [700, 1] } }) }); assert.deepEqual(brief(back), ['narrow-window clipped text #b 700 701'], 'a fault at one size that was not read is not known')
  const allowed = await run({ facts: (n, v) => (n === 'normal' ? text('#a', 9) : turns({ 'narrow-window': { '#a': [1280, 1000], '#b': [900, 1] } })(n, v)) }, { exceptions: [{ element: '#a', condition: 'normal', reason: 'a sample' }] })
  assert.deepEqual(brief(allowed), ['normal clipped text #a null null', 'narrow-window clipped text #a 1280 null', 'narrow-window clipped text #b 900 901'], 'allowed in the normal page only, and seen again in between')
  const once = await run({ facts: (n, v) => (n === 'normal' ? text('#a', 9) : turns({ 'narrow-window': { '#a': [480, 480] } })(n, v)) }, { exceptions: [{ element: '#a', condition: 'normal', reason: 'a sample' }] })
  assert.deepEqual(brief(once), ['normal clipped text #a null null', 'narrow-window clipped text #a 480 481'], 'allowed in the normal page only, and seen at one size')
})

test('whatever a page does, every fault that was read is listed once, at its mildest size read, beside a size read without it', async () => {
  let seed = 7; const next = (n) => (seed = (seed * 16807) % 2147483647) % n
  for (let round = 0; round < 60; round++) {
    const sizes = Object.fromEntries([['narrow-window', 1280, 1], ['narrow-container', 1000, 1], ['low-window', 800, 1], ['large-text', 100, 200], ['long-labels', 100, 200]].map(([n, from, to]) => [n, Object.fromEntries(['#a', '#b', '#c', '#d'].map((k) => [k, [0, 0].map(() => from + Math.sign(to - from) * next(Math.abs(to - from) + 1))]))]))
    const reads = {}, facts = turns(sizes), p = await run({ facts: (n, v) => { const f = facts(n, v); (reads[n] ??= new Map()).set(v, new Set(f.texts.map((t) => t.element))); return f } })
    for (const [n, read] of Object.entries(reads)) for (const element of new Set([...read.values()].flatMap((x) => [...x]))) {
      const at = [...read].filter(([, x]) => x.has(element)).map(([v]) => v), start = [...read.keys()][0], mild = n.startsWith('l') && n !== 'low-window' ? Math.min(...at) : Math.max(...at), listed = p.findings.filter((f) => f.condition === n && f.element === element), why = `round ${round}: ${n} ${element}`
      assert.equal(listed.length, 1, why); assert.equal(listed[0].fails, mild, why)
      if (mild === start) assert.equal(listed[0].fine, null, why); else { assert.equal(Math.abs(listed[0].fine - mild), 1, why); assert.equal(read.get(listed[0].fine)?.has(element), false, why) }
    }
  }
})

test('an exception covers one element under one condition, stays in the output, and is not used when it names several', async () => {
  const page = { facts: (n, v) => (n === 'normal' || v === 1280 || v === 800 ? {} : { texts: [line({ element: '#a', x: 9 }), line({ element: '#b', x: 9 })] }) }, only = ['narrow-container', 'large-text', 'long-labels']
  const ex = (element, condition = 'low-window') => ({ off: only, exceptions: [{ element, condition, reason: 'a sample' }] })
  const p = await run(page, ex('#a'))
  assert.deepEqual(p.findings.filter((f) => f.reason).map((f) => `${f.condition} ${f.element} ${f.reason}`), ['low-window #a a sample'])
  assert.equal(p.findings.length, 4); assert.equal(p.fine, false)
  const all = await run({ facts: (n, v) => (n === 'low-window' && v < 800 ? text('#a', 9) : {}) }, ex('#a'))
  assert.equal(all.fine, true); assert.doesNotMatch(report([all], readProject(JSON.stringify(ex('#a')))), /not needed/); assert.match(report([all], readProject(JSON.stringify(ex('#a')))), /exception  low-window \| 1280 × 799, text 16px \| clipped text: #a .* \| allowed: a sample/)
  const many = await run({ ...page, named: () => ({ count: 2, element: null }) }, ex('button'))
  assert.equal(many.findings.filter((f) => f.reason).length, 0); assert.equal(many.problems[0].condition, 'normal'); assert.match(many.problems[0].why, /"button" names 2 elements and is not used/)
  const pair = await run({ facts: (n, v) => (n === 'low-window' && v < 800 ? { controls: [control('#a', [0, 0, 40, 40]), control('#b', [9, 0, 40, 40])] } : {}) }, ex('#b'))
  assert.deepEqual(pair.findings.map((f) => f.reason), ['a sample'], 'either control of a pair')
  assert.match(report([await run({}, ex('#a'))], readProject(JSON.stringify(ex('#a')))), /exception not needed: #a under low-window \(a sample\)/)
})

test('a size the page did not take fails the page, and nothing under that condition is judged', async () => {
  const p = await run({ off: 5, facts: (n) => (n === 'narrow-window' ? text('#a', 9) : {}) })
  assert.deepEqual(p.problems, [{ condition: 'narrow-window', why: 'the page did not take the size: width asked 1280px, the page has 1285px' }])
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
  assert.match(text, /not looked at on any page: colours; .*browsers other than Chromium; a login with no password field and no login word, which is not recognised; a note/); for (const n of p.notLooked) assert.ok(text.includes(`  not looked ${n}`), n)
  const reached = await run({ facts: () => ({ controls: [control('#a', [0, 0, 40, 40])] }) }); assert.deepEqual(reached.notLooked, [], 'a control in reach is not one of them')
  const lost = await run({ facts: (n, v) => ({ controls: [control('#a', [0, 0, 40, 40], { reached: n !== 'low-window' || v > 379, by: 'the window' })] }) }); assert.deepEqual(brief(lost), ['low-window control out of reach #a 379 380'])
  const two = await run({ boxes: 2 }, { container: 'section' }); assert.equal(two.tried.some((t) => t.condition === 'narrow-container'), false)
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
  assert.equal(out.length, 13); for (const l of out) assert.match(l, / \| \d+ × \d+, text 16px/)
  assert.ok(out.some((l) => /^  fault      narrow-window \| 399 × 800, text 16px \| clipped text: #a .* \| fails from 399px, fine at 400px$/.test(l)))
  const had = { width: 9, height: 8, text: 32, scale: [200, 200], container: 640, labels: 84 }
  assert.deepEqual(['normal', 'large-text', 'narrow-container', 'long-labels'].map((n) => sizes(n, had)), ['9 × 8, text 32px', '9 × 8, text 32px (200 %)', '9 × 8, text 32px, container 640px', '9 × 8, text 32px, labels 84 characters'])
  assert.equal(sizes('large-text', { ...had, text: null, scale: null }), '9 × 8, text none'); assert.match(sizes('large-text', { ...had, scale: [199, 201] }), /\(199 %\)$/, 'the smallest text')
  const { had: read, ...normal } = p.tried[0]; assert.deepEqual([normal, read.width], [{ condition: 'normal', value: null, faults: 0, known: 0 }, 1280])
})

test('the whole report, word for word', () => {
  const had = (width, height, more = {}) => ({ width, height, text: 16, scale: [100, 100], container: 1000, labels: 9, ...more }), none = { tried: [], findings: [], problems: [], notLooked: [] }
  const project = readProject(JSON.stringify({ exceptions: [{ element: '#b', condition: 'low-window', reason: 'a plan' }, { element: '#z', condition: 'normal', reason: 'old' }] }))
  const pages = [
    { ...none, page: 'http://x.test/0', fine: true },
    { ...none, page: 'http://x.test/a', fine: true, tried: [{ condition: 'normal', value: null, had: had(1280, 800), faults: 0, known: 0 }] },
    { ...none, page: 'http://x.test/b', fine: false, notLooked: ['a', 'b'],
      tried: [{ condition: 'narrow-window', value: 320, had: had(320, 800), faults: 1, known: 0 }, { condition: 'large-text', value: 200, had: had(1280, 800, { text: 32, scale: [200, 200] }), faults: 2, known: 3 }, { condition: 'long-labels', value: 200, had: had(1280, 800, { labels: 18 }), faults: 0, known: 0 }],
      findings: [{ condition: 'normal', finding: 'clipped text', detail: '#a loses 9px', fails: null, fine: null, had: had(1280, 800) }, { condition: 'large-text', finding: 'clipped text', detail: '#c', fails: 163, fine: 162, had: had(1280, 800, { text: 26, scale: [163, 163] }) }, { condition: 'low-window', finding: 'clipped text', detail: '#b', fails: 379, fine: 380, had: had(1280, 379), exception: 0, reason: 'a plan' }] },
    { ...none, page: 'http://x.test/c', fine: false, problems: [{ condition: 'normal', why: 'did not open' }] },
  ]
  assert.deepEqual(report(pages, project, ['one', 'two']).split('\n'), [
    'FINE http://x.test/0',
    'FINE http://x.test/a',
    '  tried      normal | 1280 × 800, text 16px | no fault',
    'FAULTS http://x.test/b',
    '  tried      narrow-window 320px | 320 × 800, text 16px | 1 fault',
    '  tried      large-text 200 % | 1280 × 800, text 32px (200 %) | 2 faults, and 3 the normal page has too',
    '  tried      long-labels 200 % | 1280 × 800, text 16px, labels 18 characters | no fault',
    '  fault      normal | 1280 × 800, text 16px | clipped text: #a loses 9px | fails at the normal size',
    '  fault      large-text | 1280 × 800, text 26px (163 %) | clipped text: #c | fails from 163 %, fine at 162 %',
    '  exception  low-window | 1280 × 379, text 16px | clipped text: #b | fails from 379px, fine at 380px | allowed: a plan',
    '  not looked a',
    '  not looked b',
    'NOT CHECKED http://x.test/c',
    '  problem    normal: did not open',
    'exception not needed: #z under normal (old)',
    'not looked at on any page: colours; menus, dialogs and panels that are closed when the page opens; what an inner scroll area or a fixed bar covers; two conditions at once; a fault that shows only at sizes between two that were read; browsers other than Chromium; a login with no password field and no login word, which is not recognised; one; two',
    '4 pages: 2 fine, 1 with faults, 1 not checked; 2 faults, 1 exception',
  ])
})

test('each finding says what it saw', () => {
  const says = (f, before) => [...judge(facts(f), before).values()].map((x) => x.detail)
  assert.deepEqual(says({ sideways: { can: true, room: 320, width: 400, root: 'html', out: [{ element: 'table', by: 80 }, { element: 'pre', by: 9 }] } }), ['table sticks out 80px', 'pre sticks out 9px'])
  assert.deepEqual(says({ sideways: { can: true, room: 320, width: 400, root: 'html', out: [] } }), ['html sticks out 80px'])
  assert.deepEqual(says({ texts: [line({ x: 9, y: 9 }), line({ element: 'h1', y: 9, ellipsis: true })] }), ['p loses 9px of a line, cut by main', 'h1 loses 9px of its height, cut by main, with an ellipsis'])
  assert.deepEqual(says({ texts: [line({ x: 1, y: 9 }), line({ x: 1.5 })] }), ['p loses 1.5px of a line, cut by main']); assert.deepEqual(says({ texts: [line({ x: 1, y: 9 })] }), ['p loses 9px of its height, cut by main'])
  const gone = { texts: [line({ x: 90, seen: false })] }; assert.deepEqual(says(gone, { texts: new Set(['p']), controls: new Set() }), ['p is gone, cut by main'])
  const pair = [control('#a', [0, 0, 40, 40], { name: 'Save' }), control('#b', [9, 0, 40, 40])]; assert.deepEqual(says({ controls: pair }), ['#a "Save" and #b'])
  assert.deepEqual(says({ controls: [control('#a', [0, 0, 20, 20], { name: 'Up' }), control('#b', [21, 0, 20, 20])] }), ['#a "Up" and #b'])
  assert.deepEqual(says({ controls: [control('#a', [0, 0, 40, 40], { name: 'Send', reached: false, by: 'the window' })] }, { texts: new Set(), controls: new Set(['#a']) }), ['#a "Send" is outside the window, and no scrolling brings it back'])
})

// ---- The command, with a stand-in for Playwright: pages are named by their address.
mkdirSync(join(scratch, 'pw/node_modules/playwright'), { recursive: true }); mkdirSync(join(scratch, 'with')); mkdirSync(join(scratch, 'none')); mkdirSync(join(scratch, 'broken/node_modules/playwright'), { recursive: true })
writeFileSync(join(scratch, 'broken/node_modules/playwright/index.js'), 'throw new Error("half installed")')
writeFileSync(join(scratch, 'pw/node_modules/playwright/index.js'), `
exports.chromium = { launch: async () => { if (process.env.NO_BROWSER) throw new Error('no executable\\nmore'); let open = 1; process.on('exit', () => { if (open) console.error('left open: ' + open) }); return { close: async () => { open-- }, newContext: async ({ viewport }) => ({ close: async () => { open-- }, newPage: async () => { open++;
  let size = viewport, next = viewport, url, box = 1000, scale = 100, waited = 0
  return {
    goto: async (u, how) => { url = u; if (how.waitUntil !== 'load' || how.timeout !== 45000) throw new Error('waits ' + JSON.stringify(how)); if (u.includes('blank')) return null; if (u.includes('down')) throw new Error('net::ERR_REFUSED\\nmore'); return { status: () => (u.includes('gone') ? 410 : 200) } },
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
const command = (args, { cwd = 'with', env = {} } = {}, file = here('./conditions.mjs')) => { const r = spawnSync(process.execPath, [file, ...args], { encoding: 'utf8', cwd: join(scratch, cwd), env: { ...process.env, NODE_PATH: '', ...env } }); return { code: r.status, out: r.stdout, err: r.stderr } }

test('a symlink to the skill preserves the conditions fault report', () => {
  const link = join(scratch, 'linked skill')
  symlinkSync(here('../'), link, 'dir')
  const args = ['http://x.test/wide', '--wait', '0', ...PW]
  const direct = command(args)
  assert.equal(direct.code, 1)
  assert.ok(direct.out)
  assert.deepEqual(command(args, undefined, join(link, 'scripts', 'conditions.mjs')), direct)
})


test('the command: 0 for a fine page, 1 for a fault, a page that did not open, a login and a size not taken', () => {
  const at = (name) => command([`http://x.test/${name}`, '--wait', '0', ...PW]), fine = at('fine')
  assert.equal(fine.code, 0, fine.err); assert.match(fine.out, /^FINE http:\/\/x\.test\/fine\n/); assert.match(fine.out, /tried      narrow-window 320px \| 320 × 800/); assert.match(fine.out, /tried      low-window 320px \| 1280 × 320/)
  const wide = at('wide'); assert.equal(wide.code, 1); assert.match(wide.out, /fault      narrow-window \| 599 × 800, text 16px \| sideways scrolling: html sticks out 1px \| fails from 599px, fine at 600px/)
  const box = at('box'); assert.equal(box.code, 1); assert.match(box.out, /fault      narrow-container /); assert.doesNotMatch(box.out, /fault      (normal|low-window) /)
  assert.match(at('plain').out, /not looked large-text: the page has nothing to change/)
  const blank = at('blank'); assert.equal(blank.code, 0, 'a page that gives no answer, such as about:blank'); for (const r of [fine, wide, blank, at('down')]) assert.equal(r.err, '', 'every page and the browser are closed')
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
  assert.deepEqual(Object.keys(json), ['pages', 'exceptions', 'notLooked']); assert.deepEqual(json.exceptions, []); assert.deepEqual(json.notLooked.slice(-2), ['project file: ui-geometry.conditions.json', 'the 2 pages of the project file, because pages were given'])
  writeFileSync(join(scratch, 'pw/ui-geometry.conditions.json'), '{}'); assert.equal(command(['http://x.test/one', '--wait', '0'], { cwd: 'pw' }).code, 0, 'Playwright of the folder it runs in')
  writeFileSync(join(scratch, 'none/a page.html'), ''); assert.match(command(['a page.html', ...PW, '--wait', '0'], { cwd: 'none' }).out, /file:\/\/\/.*\/a%20page\.html/)
})

test('the command says why it cannot run, with exit 2', () => {
  const no = (why, args, more) => { const r = command(args, { cwd: 'none', ...more }); assert.equal(r.code, 2, r.out); assert.match(r.err, why); assert.match(r.err, /^cannot try: /) }
  no(/give a URL or an HTML file/, PW); no(/nowhere\.html is neither a URL nor a file/, ['nowhere.html', ...PW]); no(/unknown option --widths/, ['http://x.test/', '--widths', ...PW])
  no(/--wait takes milliseconds/, ['http://x.test/', '--wait', 'soon', ...PW]); no(/--project needs a value/, ['http://x.test/', '--project']); no(/--project needs a value/, ['http://x.test/', '--project', '--json'])
  no(/bad\.json: unknown key "pagse"/, ['http://x.test/', '--project', join(scratch, 'bad.json')]); no(/absent\.json: ENOENT/, ['http://x.test/', '--project', 'absent.json'])
  no(/playwright does not resolve from .*none; run this from a project that has it installed, or name one with --playwright\n/, ['http://x.test/']); no(/playwright does not resolve from absent; run/, ['http://x.test/', '--playwright', 'absent']); no(/playwright failed to load: half installed/, ['http://x.test/', '--playwright', join(scratch, 'broken')])
  no(/the browser did not start: no executable\n/, ['http://x.test/', ...PW], { env: { NO_BROWSER: '1' } })
})

test('the page script says why it cannot run with exit 2, and a failing case ends it with exit 1', () => {
  const go = (args, env = {}, cwd = 'none') => { const r = spawnSync(process.execPath, [here('./check-conditions-browser.mjs'), ...args], { encoding: 'utf8', cwd: join(scratch, cwd), env: { ...process.env, NODE_PATH: '', ...env } }); return { code: r.status, out: r.stdout, err: r.stderr } }
  const no = (why, args, env) => { const r = go(args, env); assert.equal(r.code, 2, r.out); assert.match(r.err, why); assert.equal(r.out, '') }
  no(/^cannot check: playwright does not resolve from .*none; pass --playwright/, []); no(/the only option is --playwright/, ['--playwright']); no(/the only option is --playwright/, ['fixtures']); no(/the only option is --playwright/, [...PW, 'fixtures']); no(/the only option is --playwright/, ['--project', join(scratch, 'pw')])
  no(/playwright failed to load: half installed/, ['--playwright', join(scratch, 'broken')]); no(/the browser did not start: no executable\n$/, PW, { NO_BROWSER: '1' })
  mkdirSync(join(scratch, 'tmp')); const r = go(PW, { TMPDIR: join(scratch, 'tmp'), TEMP: join(scratch, 'tmp') }); assert.deepEqual(readdirSync(join(scratch, 'tmp')), [], 'its small pages are removed'); assert.equal(r.code, 1, r.err); assert.match(r.out, /^FAIL fixtures: each planted fault[\s\S]*\n21 cases ran, 21 failed\n$/); assert.equal(r.err, '', 'the browser is closed'); assert.equal(go([], {}, 'pw').code, 1, 'Playwright of the folder it runs in')
})
