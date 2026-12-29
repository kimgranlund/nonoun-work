// node --test neighbours.test.mjs
// The relations, the pairs file, the conditions, the proposals, the report and the command run without a browser: on written
// lengths, a page that is an object, and a stand-in for Playwright. check-conditions-browser.mjs checks them on real pages.
import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { symlinkSync, mkdtempSync, mkdirSync, readdirSync, readFileSync, writeFileSync, rmSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { RELATIONS, judgePair, neverThere, propose, proposeFor, readPairs, report, reportProposals, tryPairs } from './neighbours.mjs'
import { readProject } from './conditions.mjs'

const here = (name) => fileURLToPath(new URL(name, import.meta.url))
const scratch = mkdtempSync(join(tmpdir(), 'geometry-neighbours-'))
after(() => rmSync(scratch, { recursive: true, force: true }))

const part = (element, box, more = {}) => ({ element, box, corners: Array(4).fill([more.round ?? 0, more.round ?? 0]), text: null, ...more })
const words = (left, right, baseline) => ({ text: { left, right, baseline } })
const pairOf = (relation, more = {}) => readPairs(JSON.stringify({ pairs: [{ relation, parts: ['#a', '#b'], ...more }] }))[0]
const judged = (relation, a, b, more) => judgePair(pairOf(relation, more), [a, b])
const state = (...a) => judged(...a).state

test('the relations and their tolerances', () => {
  assert.deepEqual(Object.entries(RELATIONS).map(([k, r]) => [k, r.tolerance]), [['corner', 0.25], ['left-edge', 0.5], ['right-edge', 0.5], ['baseline', 0.5], ['same-height', 0.5], ['min-distance', 0.1], ['min-size', 0.1]])
})

test('corner, beside each other: a list is not rounder than the field that opens it', () => {
  const field = part('#a', [0, 0, 200, 32], { round: 8 }), list = (round, box = [0, 36, 200, 90]) => part('#b', box, { round })
  assert.deepEqual(judged('corner', field, list(12)), { state: 'fault', off: 4, says: '#b is 12px round, rounder than the 8px of #a' })
  assert.deepEqual([8.25, 8.26, 8, 2, 0].map((r) => state('corner', field, list(r))), ['holds', 'fault', 'holds', 'holds', 'holds'])
  assert.equal(state('corner', field, list(12), { tolerance: 4 }), 'holds')
  for (const box of [[-1, 4, 50, 20], [4, -1, 50, 20], [151, 4, 50, 20], [4, 13, 50, 20]]) assert.match(judged('corner', field, list(12, box)).says, /rounder than/, `past one side: ${box}`)
  const joined = { ...list(0), corners: [[0, 0], [0, 0], [8, 8], [8, 8]] }
  assert.equal(state('corner', { ...field, corners: [[8, 8], [8, 8], [0, 0], [0, 0]] }, joined), 'holds', 'a joined pair is compared by its roundest corners')
})

test('corner, one inside the other: the outer corner less the distance', () => {
  const card = part('#a', [0, 0, 200, 60], { round: 16 }), well = (round, box = [6, 6, 188, 48]) => part('#b', box, { round })
  assert.deepEqual(judged('corner', card, well(10.4)), { state: 'fault', off: 0.4, says: 'the top left corner of #b is 10.4px round and 10px fits: 16px less a distance of 6px' })
  assert.deepEqual([10, 10.25, 9.75, 10.26, 9.74].map((r) => state('corner', card, well(r))), ['holds', 'holds', 'holds', 'fault', 'fault'])
  assert.equal(state('corner', card, well(16, [0, 0, 200, 60])), 'holds', 'no distance'); assert.equal(state('corner', card, well(15, [-0.05, 0, 200, 60])), 'fault', 'still inside')
  const off = (i, pair) => { const w = well(10); w.corners = w.corners.map((c, k) => (k === i ? pair : c)); return judged('corner', card, w).says }
  assert.deepEqual([0, 1, 2, 3].map((i) => off(i, [7, 7]).match(/^the (.*) corner of/)[1]), ['top left', 'top right', 'bottom right', 'bottom left'])
  assert.match(off(2, [10, 7]), /is 10px by 7px round and 10px fits/); assert.match(off(2, [7, 10]), /is 7px by 10px round/)
  assert.deepEqual(judged('corner', card, well(8, [8, 4, 184, 52])).says, 'the top left corner of #b is 8px round and 8px by 12px fits: 16px less a distance of 8px by 4px')
  // Only the top left corner lies within the curve of the card; the others may be as they are.
  assert.equal(state('corner', card, well(10, [6, 6, 60, 20])), 'holds'); assert.equal(state('corner', card, { ...well(3, [6, 6, 60, 20]), corners: [[10, 10], [3, 3], [3, 3], [3, 3]] }), 'holds')
  for (const box of [[16, 16, 168, 28], [16, 6, 168, 48], [6, 16, 188, 28]]) assert.deepEqual(judged('corner', card, well(9, box)), { state: 'not there', why: 'no corner of #b lies within a corner of #a' })
})

test('left-edge and right-edge: two texts that start 2px apart, or two boxes', () => {
  const a = part('#a', [10, 0, 100, 20], words(16, 90, 14)), b = (x) => part('#b', [10, 30, 100, 20], words(16 + x, 90 + x, 44))
  assert.deepEqual(judged('left-edge', a, b(2), { read: 'text' }), { state: 'fault', off: 2, says: 'the left edge of the text is at 16px and 18px' })
  assert.deepEqual(judged('right-edge', a, b(-2), { read: 'text' }), { state: 'fault', off: 2, says: 'the right edge of the text is at 90px and 88px' })
  for (const relation of ['left-edge', 'right-edge']) {
    assert.deepEqual([0.5, -0.5, 0.51, -0.51].map((x) => state(relation, a, b(x), { read: 'text' })), ['holds', 'holds', 'fault', 'fault'])
    assert.equal(state(relation, a, b(2), { read: 'box' }), 'holds', 'the boxes are in line'); assert.equal(state(relation, a, b(2), { read: 'text', tolerance: 2 }), 'holds')
    assert.deepEqual(judged(relation, a, part('#b', [0, 0, 9, 9]), { read: 'text' }), { state: 'not there', why: '#b shows no text' }); assert.equal(judged(relation, part('#a', [0, 0, 9, 9]), a, { read: 'text' }).why, '#a shows no text')
  }
  assert.equal(judged('left-edge', a, part('#b', [12, 30, 98, 20]), { read: 'box' }).says, 'the left edge of the box is at 10px and 12px'); assert.equal(state('right-edge', a, part('#b', [12, 30, 98, 20]), { read: 'box' }), 'holds')
  assert.equal(judged('right-edge', a, part('#b', [10, 30, 103, 20]), { read: 'box' }).says, 'the right edge of the box is at 110px and 113px')
})

test('baseline: the first lines stand on one line', () => {
  const a = part('#a', [0, 0, 50, 30], words(0, 50, 22)), b = (y) => part('#b', [60, 5, 50, 20], words(60, 90, y))
  assert.deepEqual(judged('baseline', a, b(23)), { state: 'fault', off: 1, says: 'the first lines stand at 22px and 23px' })
  assert.deepEqual([22.5, 21.5, 22.51, 21.49].map((y) => state('baseline', a, b(y))), ['holds', 'holds', 'fault', 'fault'])
  assert.equal(judged('baseline', a, part('#b', [0, 0, 9, 9])).why, '#b shows no text'); assert.equal(judged('baseline', part('#a', [0, 0, 9, 9]), a).why, '#a shows no text')
})

test('same-height', () => {
  const at = (h) => part('#b', [60, 0, 90, h]), a = part('#a', [0, 0, 50, 32])
  assert.deepEqual(judged('same-height', a, at(33)), { state: 'fault', off: 1, says: '32px and 33px high' })
  assert.deepEqual([32.5, 31.5, 32.51, 31.49].map((h) => state('same-height', a, at(h))), ['holds', 'holds', 'fault', 'fault'])
})

test('min-distance: from edge to edge, on any side', () => {
  const a = part('#a', [100, 100, 40, 40]), at = (x, y) => part('#b', [x, y, 40, 40])
  assert.deepEqual(judged('min-distance', a, at(146, 100), { min: 8 }), { state: 'fault', off: 2, says: '6px apart, at least 8px is asked' })
  assert.deepEqual([[147.9, 100], [147.89, 100], [100, 148], [100, 147], [52, 100], [53, 100], [100, 52], [100, 53], [200, 200]].map((p) => state('min-distance', a, at(...p), { min: 8 })), ['holds', 'fault', 'holds', 'fault', 'holds', 'fault', 'holds', 'fault', 'holds'])
  assert.match(judged('min-distance', a, at(143, 144), { min: 8 }).says, /^5px apart/, 'corner to corner'); assert.match(judged('min-distance', a, at(110, 110), { min: 8 }).says, /^0px apart/); assert.match(judged('min-distance', a, at(141, 141), { min: 8 }).says, /^1\.41px apart/)
})

test('min-size: the smaller part, on its smaller side', () => {
  const a = part('#a', [0, 0, 24, 24]), at = (w, h) => part('#b', [60, 0, w, h])
  assert.deepEqual(judged('min-size', a, at(20, 24), { min: 24 }), { state: 'fault', off: 4, says: '#b is 20px by 24px, at least 24px is asked' })
  assert.deepEqual([[23.9, 24], [23.89, 24], [24, 23], [90, 24]].map((s) => state('min-size', a, at(...s), { min: 24 })), ['holds', 'fault', 'fault', 'holds'])
  assert.match(judged('min-size', part('#a', [0, 0, 9, 9]), at(20, 20), { min: 24 }).says, /^#a is 9px by 9px/); assert.match(judged('min-size', a, at(30, 24), { min: 25 }).says, /^#a is 24px by 24px/, 'the first of two that are equal')
})

test('a part that is not there is never fine', () => {
  const a = part('#a', [0, 0, 9, 9]), gone = { why: '#b is not shown' }
  assert.deepEqual(judged('same-height', a, gone), { state: 'not there', why: '#b is not shown' }); assert.deepEqual(judged('same-height', gone, a), { state: 'not there', why: '#b is not shown' })
})

test('the pairs file: the tolerance of the pair, of the file, then ours', () => {
  const own = readPairs('{"tolerance":{"corner":1,"min-size":0},"pairs":[{"relation":"corner","parts":["#a","#b"],"tolerance":2},{"relation":"corner","parts":["#a","#c"]},{"relation":"baseline","parts":["#a","#b"]},{"relation":"min-size","parts":["#a","#b"],"min":0.5},{"relation":"left-edge","parts":["#a","#b"],"read":"box","tolerance":0}]}')
  assert.deepEqual(own.map((p) => p.tolerance), [2, 1, 0.5, 0, 0]); assert.deepEqual(own[3], { relation: 'min-size', parts: ['#a', '#b'], min: 0.5, tolerance: 0 })
})

test('the pairs file: anything else is refused, with the reason', () => {
  const says = (text, why) => assert.throws(() => readPairs(text), (e) => { assert.equal(e.message, why); return true })
  const one = (more, why) => says(JSON.stringify({ pairs: [{ relation: 'corner', parts: ['#a', '#b'], ...more }] }), `pair 1: ${why}`)
  assert.throws(() => readPairs('{'), SyntaxError)
  says('{"pair":[]}', 'the file: unknown key "pair"; the keys are tolerance, pairs'); for (const t of ['{}', '{"pairs":[]}', '{"pairs":"#a"}']) says(t, 'pairs must be a list with at least one pair')
  const names = 'corner, left-edge, right-edge, baseline, same-height, min-distance, min-size'
  says('{"tolerance":{"corners":1},"pairs":[]}', `tolerance: unknown relation "corners"; the relations are ${names}`); one({ relation: 'edge' }, `unknown relation "edge"; the relations are ${names}`)
  for (const v of ['"1"', '-1', 'null']) says(`{"tolerance":{"corner":${v}},"pairs":[]}`, 'tolerance corner: a tolerance is a number of px, 0 or more')
  for (const tolerance of ['1', -0.1]) one({ tolerance }, 'a tolerance is a number of px, 0 or more')
  one({ tolerence: 1 }, 'unknown key "tolerence"; the keys are relation, parts, read, min, tolerance')
  for (const parts of [undefined, '#a', ['#a'], ['#a', '#b', '#c'], ['#a', 1], ['#a', ' ']]) one({ parts }, 'parts must be two selectors')
  one({ read: 'box' }, 'corner takes no read'); one({ min: 1 }, 'corner takes no min')
  for (const read of [undefined, 'ink']) one({ relation: 'left-edge', read }, 'left-edge needs read, "text" or "box"')
  one({ relation: 'right-edge' }, 'right-edge needs read, "text" or "box"')
  for (const min of [undefined, '8', 0]) one({ relation: 'min-distance', min }, 'min-distance needs min, a number of px over 0')
  one({ relation: 'min-size' }, 'min-size needs min, a number of px over 0')
  says('{"pairs":[{"relation":"corner","parts":["#a","#b"]},{"relation":"corner","parts":["#a","#b"]}]}', 'pair 2: corner #a and #b is named twice')
})

// ---- A page that is an object: the height of #b is a function of the condition and the value, null when it is not there.
const pairs = [{ relation: 'same-height', parts: ['#a', '#b'], tolerance: 0.5 }, { relation: 'baseline', parts: ['#a', '#c'], tolerance: 0.5 }]
const fake = (height, page = {}) => async (url) => {
  if (page.error) return { arrival: { error: page.error } }
  let now = ['normal', null]
  return {
    arrival: { asked: url, url, status: 200, title: '', h1: '', password: false, content: 1 }, box: { boxes: 1, width: 1000 },
    async set(name, value) { now = [name, value]; return name === 'narrow-window' ? { width: value } : name === 'low-window' ? { height: value } : name === 'narrow-container' ? { container: value } : {} },
    async read(selectors) {
      page.selectors?.push(selectors); const [name, value] = now
      return { had: { width: name === 'narrow-window' ? value : 1280, height: name === 'low-window' ? value : 800, text: 16, scale: [100, 100], container: name === 'narrow-container' ? value : 1000, labels: 9 }, facts: { sideways: { can: true, room: 1, width: 9, root: 'html', out: [] }, texts: [], controls: [{ reached: false }] }, named: [], frames: 1, shadows: 0 }
    },
    async run(what, given) {
      if (typeof what === 'string') return assert.match(what, /globalThis\.uiGeometryNeighbours = /)
      if (!given) return [part('#a', [0, 0, 40, 32], { up: -1, opens: 1 }), part('#b', [0, 40, 40, 32], { up: -1, opens: -1, round: 4 })]
      assert.equal(given, pairs); const h = height(...now), a = part('#a', [0, 0, 40, 32], words(0, 40, 20)), b = h === null ? { why: '#b is not shown' } : part('#b', [50, 0, 40, h])
      return [[a, b], [a, part('#c', [0, 0, 40, 32], words(0, 40, 20))]]
    },
    async close() {},
  }
}
const project = readProject('{"off":["large-text","long-labels"],"exceptions":[{"element":"#a","condition":"narrow-window","reason":"for conditions.mjs"}]}')
const tried = (height, page) => tryPairs(fake(height, page), 'http://x.test/', pairs, project)
const brief = (p) => p.findings.map((f) => [f.condition, f.pair, f.fails, f.fine, f.before])

test('a pair is tried under every condition, and a fault is narrowed down to its size', async () => {
  const selectors = [], p = await tried((n, v) => (n === 'narrow-window' && v < 600 ? 40 : 32), { selectors })
  assert.deepEqual(p.tried.map((t) => [t.condition, t.value, ...t.had.states.map((s) => s.state)]), [['normal', null, 'holds', 'holds'], ['narrow-window', 768, 'holds', 'holds'], ['narrow-window', 480, 'fault', 'holds'], ['narrow-window', 320, 'fault', 'holds'], ['narrow-container', 1000, 'holds', 'holds'], ['narrow-container', 640, 'holds', 'holds'], ['narrow-container', 320, 'holds', 'holds'], ['low-window', 480, 'holds', 'holds'], ['low-window', 320, 'holds', 'holds']])
  assert.deepEqual([brief(p), p.fine, p.findings[0].detail, p.findings[0].finding], [[['narrow-window', 0, 599, 600, 'holds']], false, '32px and 40px high', 'same-height'])
  assert.deepEqual(p.notLooked, ['what is inside frames: 1', 'large-text: the project turned it off', 'long-labels: the project turned it off'], 'nothing about controls, which are not read here')
  assert.ok(selectors.every((s) => s.length === 0), 'the exceptions of conditions.mjs cover no pair')
  assert.deepEqual(brief(await tried(() => 40)), [['normal', 0, null, null, null]], 'a fault of the normal page is listed once')
})

test('a size at which the pair is not there is not called fine', async () => {
  const p = await tried((n, v) => (n !== 'narrow-window' ? 32 : v > 599 ? null : 40))
  assert.deepEqual(brief(p), [['narrow-window', 0, 599, 600, 'not there']])
  const text = report([p], pairs); assert.match(report([await tried((n, v) => (n === 'low-window' && v < 400 ? 40 : 32))], pairs), /\| fails from 399px, fine at 400px\n/)
  assert.match(text, /\| fails from 599px, not there at 600px\n/); assert.match(text, /\n  not there  same-height #a and #b \| #b is not shown \| narrow-window 768px\n/)
})

test('a pair that was never there is named; one that was there once is not', async () => {
  const never = await tried(() => null), once = await tried((n) => (n === 'low-window' ? 32 : null)), shut = await tried(() => 32, { error: 'refused' })
  assert.deepEqual([never, once].map((p) => neverThere([p], pairs)), [[pairs[0]], []]); assert.deepEqual(neverThere([never, once], pairs), [], 'on any page')
  assert.deepEqual([neverThere([shut], pairs), shut.problems, shut.fine], [[], [{ condition: 'normal', why: 'did not open: refused' }], false], 'nothing was read')
})

test('the whole report, word for word', async () => {
  const pages = [await tried(() => 32), await tried((n, v) => (v === 320 ? null : n === 'low-window' ? 33 : 32)), await tried(() => 40), await tried(() => 32, { error: 'refused' })]
  for (const [i, p] of pages.entries()) { p.page = `http://x.test/${i}`; p.tried = p.tried.filter((t) => t.value === null || t.value === 320); p.notLooked = i ? [] : ['frames: 1'] }
  assert.deepEqual(report(pages, pairs, ['one', 'two']).split('\n'), [
    'FINE http://x.test/0',
    '  tried      normal | 1280 × 800, text 16px | 2 hold, 0 faults, 0 not there',
    '  tried      narrow-window 320px | 320 × 800, text 16px | 2 hold, 0 faults, 0 not there',
    '  tried      narrow-container 320px | 1280 × 800, text 16px, container 320px | 2 hold, 0 faults, 0 not there',
    '  tried      low-window 320px | 1280 × 320, text 16px | 2 hold, 0 faults, 0 not there',
    '  not looked frames: 1',
    'FAULTS http://x.test/1',
    '  tried      normal | 1280 × 800, text 16px | 2 hold, 0 faults, 0 not there',
    '  tried      narrow-window 320px | 320 × 800, text 16px | 1 hold, 0 faults, 1 not there',
    '  tried      narrow-container 320px | 1280 × 800, text 16px, container 320px | 1 hold, 0 faults, 1 not there',
    '  tried      low-window 320px | 1280 × 320, text 16px | 1 hold, 0 faults, 1 not there',
    '  fault      low-window | 1280 × 800, text 16px | same-height #a and #b: 32px and 33px high | tolerance 0.5px | fails at the normal size',
    '  not there  same-height #a and #b | #b is not shown | narrow-window 320px, narrow-container 320px, low-window 320px',
    'FAULTS http://x.test/2',
    '  tried      normal | 1280 × 800, text 16px | 1 hold, 1 fault, 0 not there',
    '  tried      narrow-window 320px | 320 × 800, text 16px | 1 hold, 1 fault, 0 not there',
    '  tried      narrow-container 320px | 1280 × 800, text 16px, container 320px | 1 hold, 1 fault, 0 not there',
    '  tried      low-window 320px | 1280 × 320, text 16px | 1 hold, 1 fault, 0 not there',
    '  fault      normal | 1280 × 800, text 16px | same-height #a and #b: 32px and 40px high | tolerance 0.5px | fails at the normal size',
    'NOT CHECKED http://x.test/3',
    '  problem    normal: did not open: refused',
    'not looked at on any page: pairs that the pairs file does not name; the text inside a field; a part that is scaled or turned; a corner that the outer part cuts off; whether something covers a part; two conditions at once; a fault that shows only at sizes between two that were read; browsers other than Chromium; one; two',
    '4 pages, 2 pairs: 2 faults, 1 page not checked, 0 pairs never there',
  ])
  const gone = await tried(() => null), lines = report([gone], pairs).split('\n')
  assert.equal(lines[0], 'NOT ALL THERE http://x.test/'); assert.ok(lines.includes('never there, so not checked: same-height #a and #b')); assert.match(lines.at(-1), /^1 page, 2 pairs: 0 faults, 0 pages not checked, 1 pair never there$/)
})

test('proposals: an inner corner, an opened part and the next part, those that are off first', () => {
  const at = (element, box, more = {}) => part(element, box, { up: 0, opens: -1, control: false, ...more }), says = (list) => propose(list).map((x) => `${x.state} ${x.pair.relation} ${x.pair.parts.join(' ')}${x.pair.read ? ` ${x.pair.read}` : ''}`)
  const body = at('body', [0, 0, 800, 600], { up: -1 })
  assert.deepEqual(says([body, at('#a', [0, 0, 100, 20], words(0, 90, 15)), at('#b', [0, 20, 100, 20], words(2, 90, 35)), at('#c', [0, 40, 100, 20], words(2, 90, 55))]), ['fault left-edge #a #b text', 'holds left-edge #b #c text'])
  assert.deepEqual([4, -4, 4.1].map((x) => says([body, at('#a', [0, 0, 100, 20], words(9, 90, 15)), at('#b', [0, 20, 100, 20], words(9 + x, 90, 35))]).length), [1, 1, 0], 'further apart is meant to be')
  assert.deepEqual(says([body, at('#b', [0, 20, 100, 20], words(0, 90, 35)), at('#a', [0, 0, 100, 20], words(2, 90, 15))]), [], 'the next part stands above')
  const row = (h, y, control, other = control) => says([body, at('#a', [0, 0, 100, 32], { control, ...words(0, 90, 20) }), at('#b', [110, 0, 100, h], { control: other, ...words(110, 190, y) })])
  assert.deepEqual([row(33, 21, true), row(33, 25, false), row(37, 25, true), row(33, 25, true, false), row(33, 25, false, true)], [['fault baseline #a #b', 'fault same-height #a #b'], [], [], [], []])
  assert.deepEqual(says([body, at('#card', [0, 0, 200, 60], { round: 16 }), at('#wrap', [6, 6, 188, 48], { up: 1 }), at('#well', [6, 6, 188, 48], { up: 2, round: 10 }), at('#plain', [6, 6, 188, 48], { up: 2 })]).filter((x) => x.includes('corner')), ['holds corner #card #well'])
  assert.deepEqual(says([body, at('#card', [0, 0, 200, 60], { round: 1 }), at('#well', [0, 0, 200, 60], { up: 1, round: 1 })]), ['holds corner #card #well'])
  assert.deepEqual(says([body, at('#field', [0, 0, 200, 32], { round: 8, opens: 3 }), at('#gap', [0, 32, 200, 4], { up: 1 }), at('#list', [0, 36, 200, 90], { up: -1, round: 12 })]), ['fault corner #field #list'])
  assert.deepEqual(says([body, at('#a', [0, 0, 9, 9], words(0, 9, 5)), at('#b', [0, 9, 9, 9], { up: 1, ...words(0, 9, 15) })]), [], 'only parts of one parent')
  for (const y of [[0, 32], [32, 0]]) assert.deepEqual(says([body, at('#a', [0, y[0], 90, 32], { control: true }), at('#b', [0, y[1], 90, 32], { control: true })]), [], 'one above the other is not beside')
})

test('the proposals say what they are, and are a pairs file when saved', async () => {
  const got = await proposeFor(fake(() => 32), 'http://x.test/'); assert.deepEqual([got.why, got.proposals.length], [null, 1])
  const text = reportProposals([got], ['a note']), lines = text.split('\n')
  assert.deepEqual([lines[0], lines[1]], ['PROPOSED, NOT CHECKED http://x.test/', '  proposal   corner #a and #b | off now: #b is 4px round, rounder than the 0px of #a'])
  assert.equal(lines[2], '  to use some, keep the lines you mean in ui-geometry.neighbours.json:')
  assert.deepEqual(readPairs(text.match(/ {2}\{ "pairs": \[[\s\S]*\] \}/)[0]), [{ relation: 'corner', parts: ['#a', '#b'], tolerance: 0.25 }])
  assert.deepEqual(lines.slice(-2), ['not proposed: min-distance and min-size, because the page does not say which number you want; right-edge; parts that are not next to each other; a note', '1 page: nothing was checked and nothing was written'])
  const x = (i) => ({ pair: { relation: 'baseline', parts: ['#a', `#p${i}`] }, state: 'holds' }), many = (n) => reportProposals([{ page: 'p', why: null, proposals: Array.from({ length: n }, (_, i) => x(i)) }])
  assert.equal(many(23).match(/proposal   /g).length, 20); assert.match(many(23), /baseline #a and #p0 \| holds now\n/); assert.match(many(23), /\n  not shown  3 more proposals; --json gives all\n/); assert.doesNotMatch(many(20), /not shown/); assert.doesNotMatch(many(0), /to use some/)
  const shut = await proposeFor(fake(() => 32, { error: 'refused' }), 'http://x.test/'); assert.match(reportProposals([shut]), /^NOT CHECKED http:\/\/x\.test\/\n  problem    normal: did not open: refused\nnot proposed/)
  let closed = 0; const broken = async (url) => ({ arrival: { asked: url, url, title: '', h1: '', content: 1 }, run: async () => { throw new Error('no corner\nmore') }, close: async () => { closed++ } })
  assert.deepEqual([await proposeFor(broken, 'p'), closed], [{ page: 'p', why: 'no corner', proposals: [] }, 1])
})

// ---- The command, with a stand-in for Playwright: pages are named by their address.
for (const d of ['pw/node_modules/playwright', 'with', 'none']) mkdirSync(join(scratch, d), { recursive: true })
writeFileSync(join(scratch, 'pw/node_modules/playwright/index.js'), `
exports.chromium = { launch: async () => { let open = 1; process.on('exit', () => { if (open) console.error('left open: ' + open) }); return { close: async () => { open-- }, newContext: async ({ viewport }) => ({ close: async () => { open-- }, newPage: async () => { open++
  let size = viewport, url, box = 1000
  const part = (element, h, round) => ({ element, up: -1, opens: element === '#a' ? 1 : -1, control: true, box: [element === '#a' ? 0 : 50, 0, 40, h], corners: Array(4).fill([round, round]), text: null })
  return {
    goto: async (u) => { url = u; return { status: () => 200 } }, waitForTimeout: async () => {}, url: () => url, setViewportSize: async (s) => { size = s },
    evaluate: async (f, a) => {
      if (typeof f === 'string') { if (f.includes('globalThis.uiGeometryNeighbours')) globalThis.uiGeometryNeighbours = {
        read: (pairs) => pairs.map(() => [part('#a', 32, 0), url.includes('never') || (url.includes('partly') && size.width < 500) ? { why: '#b is not shown' } : part('#b', url.includes('off') ? 34 : 32, 0)]),
        page: () => [part('#a', 32, 0), part('#b', 34, 4)],
      }; return }
      globalThis.uiGeometryConditions = { arrive: () => ({ title: '', h1: '', password: false, content: 1 }), prepare: () => ({ boxes: 1, box: 'main', width: 1000 }), set: (n, v) => (n === 'narrow-container' ? { container: (box = v) } : null),
        read: () => ({ had: { ...size, text: 16, scale: null, container: box, labels: 9 }, facts: {}, named: [], frames: 0, shadows: 0 }) }
      return f(a)
    },
  }
} }) } } }`)
const own = JSON.stringify({ pairs: [{ relation: 'same-height', parts: ['#a', '#b'] }] }), PW = ['--playwright', join(scratch, 'pw'), '--wait', '0']
writeFileSync(join(scratch, 'with/ui-geometry.neighbours.json'), own); writeFileSync(join(scratch, 'named.json'), own.replace('"parts"', '"tolerance":2,"parts"')); writeFileSync(join(scratch, 'bad.json'), '{"pair":[]}')
const command = (args, cwd = 'with', file = here('./neighbours.mjs')) => { const r = spawnSync(process.execPath, [file, ...args, ...PW], { encoding: 'utf8', cwd: join(scratch, cwd), env: { ...process.env, NODE_PATH: '' } }); return { code: r.status, out: r.stdout, err: r.stderr } }

test('a symlink to the skill preserves the neighbours fault report', () => {
  const link = join(scratch, 'linked skill')
  symlinkSync(here('../'), link, 'dir')
  const args = ['http://x.test/off']
  const direct = command(args)
  assert.equal(direct.code, 1)
  assert.ok(direct.out)
  assert.deepEqual(command(args, undefined, join(link, 'scripts', 'neighbours.mjs')), direct)
})


test('the command: 0 when every pair holds where it was there, 1 for a fault and for a pair that was never there', () => {
  const at = (name, more = []) => command([`http://x.test/${name}`, ...more])
  const fine = at('fine'); assert.deepEqual([fine.code, fine.err], [0, '']); assert.match(fine.out, /^FINE [\s\S]*; pairs file: ui-geometry\.neighbours\.json\n1 page, 1 pair: 0 faults/); assert.doesNotMatch(fine.out, /exceptions? of the project file/)
  const partly = at('partly'); assert.equal(partly.code, 0); assert.match(partly.out, /^NOT ALL THERE [\s\S]*\n  not there  same-height #a and #b \| #b is not shown \| narrow-window 480px, narrow-window 320px\n/)
  const off = at('off'); assert.equal(off.code, 1); assert.match(off.out, /^FAULTS /); const never = at('never'); assert.equal(never.code, 1); assert.match(never.out, /never there, so not checked: same-height #a and #b/)
  const named = at('off', ['--pairs', join(scratch, 'named.json')]); assert.equal(named.code, 0, 'the tolerance of a named file'); assert.match(named.out, /pairs file: .*named\.json\n/)
  const json = JSON.parse(at('never', ['--json']).out); assert.deepEqual(Object.keys(json), ['pages', 'pairs', 'neverThere', 'notLooked']); assert.deepEqual([json.neverThere, json.pages[0].tried[0].had.states[0].state, json.notLooked[0], json.notLooked.at(-1)], [json.pairs, 'not there', 'pairs that the pairs file does not name', 'pairs file: ui-geometry.neighbours.json'])
})

test('the command reads the pages and conditions of the project file, and not its exceptions', () => {
  writeFileSync(join(scratch, 'project.json'), JSON.stringify({ pages: ['http://x.test/off'], off: ['low-window'], exceptions: [{ element: '#a', condition: 'normal', reason: 'a plan' }] }))
  const r = command(['--project', join(scratch, 'project.json')]); assert.equal(r.code, 1); assert.match(r.out, /^FAULTS http:\/\/x\.test\/off\n/); assert.match(r.out, /low-window: the project turned it off/); assert.match(r.out, /; the 1 exception of the project file, which count for conditions\.mjs only\n/)
})

test('without a pairs file the command proposes, exits 1 and writes nothing', () => {
  const r = command(['http://x.test/fine'], 'none'); assert.deepEqual([r.code, r.err], [1, '']); assert.match(r.out, /^PROPOSED, NOT CHECKED http:\/\/x\.test\/fine\n  proposal   corner #a and #b \| off now: [\s\S]*no pairs file \(ui-geometry\.neighbours\.json\) in .*none\n1 page: nothing was checked and nothing was written\n$/)
  const json = JSON.parse(command(['http://x.test/fine', '--json'], 'none').out); assert.deepEqual(Object.keys(json), ['proposed', 'notLooked']); assert.deepEqual(json.proposed[0].proposals[0].pair, { relation: 'corner', parts: ['#a', '#b'] }); assert.match(json.notLooked.at(-1), /^no pairs file/)
  assert.deepEqual(readdirSync(join(scratch, 'none')), [])
})

test('the command says why it cannot run, with exit 2', () => {
  const no = (why, args) => { const r = command(args, 'none'); assert.equal(r.code, 2, r.out); assert.match(r.err, why) }
  no(/^cannot try: .*bad\.json: the file: unknown key "pair"/, ['http://x.test/', '--pairs', join(scratch, 'bad.json')]); no(/^cannot try: absent\.json: ENOENT/, ['http://x.test/', '--pairs', 'absent.json']); no(/^cannot try: --pairs needs a value/, ['http://x.test/', '--pairs'])
  no(/^cannot try: unknown option --write/, ['http://x.test/', '--write']); no(/^cannot try: give a URL/, [])
})

test('references/neighbours.md gives the relations with their tolerances, and its pairs file is one', () => {
  const md = readFileSync(here('../references/neighbours.md'), 'utf8')
  assert.deepEqual([...md.matchAll(/^\| `([a-z-]+)` \| ([\d.]+) px \|/gm)].map((m) => [m[1], Number(m[2])]), [['corner', 0.25], ['left-edge', 0.5], ['right-edge', 0.5], ['baseline', 0.5], ['same-height', 0.5], ['min-distance', 0.1], ['min-size', 0.1]])
  assert.deepEqual(readPairs(md.match(/```json\n([\s\S]*?)```/)[1]).map((p) => [p.relation, p.tolerance]), [['corner', 0.25], ['left-edge', 1], ['min-distance', 0.1], ['same-height', 2]])
})
