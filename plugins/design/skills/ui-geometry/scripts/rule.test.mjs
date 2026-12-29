// node --test rule.test.mjs
// The formulas, the two files, the four states, the proposal, the reports and the command.
import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, mkdirSync, readFileSync, readdirSync, realpathSync, rmSync, symlinkSync, writeFileSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { check, propose, readFormula, readRule, readSizes, report, reportProposal } from './rule.mjs'

const COMMAND = fileURLToPath(new URL('./rule.mjs', import.meta.url))
const DOC = readFileSync(new URL('../references/rule.md', import.meta.url), 'utf8')
const scratch = realpathSync(mkdtempSync(join(tmpdir(), 'geometry-rule-')))
after(() => rmSync(scratch, { recursive: true, force: true }))

const value = (text, v = { n: 14, u: 4 }) => readFormula(text, ['n', 'u'])(v)
const rule = (more = {}) => readRule(JSON.stringify({ unit: '4', round: 'none', roles: {}, ...more }))
const sizes = (...rows) => readSizes(JSON.stringify({ n: 16, lengths: rows.map(([role, px, n], i) => ({ id: `s${i + 1}`, role, px, n })) }))
const states = (r, s) => check(r, s).sizes.map((x) => x.state)
/** What one formula gives at n 16, u 4, with this rounding. */
const gives = (formula, round) => check(rule({ roles: { a: formula }, round }), sizes(['a', 0])).sizes[0].gives

test('a formula: numbers, names, the four operators, brackets, min and max', () => {
  const cases = { '12': 12, '0.75': 0.75, n: 14, u: 4, '8 * u': 32, '8*u': 32, 'n / 2 - 3': 4, '2 + 3 * 4': 14, '(2 + 3) * 4': 20, '20 - 5 - 3': 12, '24 / 4 / 2': 3, '2 * n + u': 32, '-u + 10': 6, '10 - -u': 14, 'min(n, u, 9)': 4, 'max(2, u, n)': 14, 'max(2, 1.25 * u)': 5, 'min(7)': 7, ' ( n ) ': 14 }
  for (const [text, is] of Object.entries(cases)) assert.equal(value(text), is, text)
})

test('a formula that is not allowed is refused, with the place', () => {
  const at = (text, names = ['n', 'u']) => { try { readFormula(text, names); return 'read' } catch (e) { return e.message.match(/ is not allowed at (.*); a formula has /)?.[1] ?? e.message } }
  const cases = {
    'process.exit(3)': '"process"', 'globalThis': '"globalThis"', 'constructor': '"constructor"', 'min.constructor': '"."', 'n.constructor': '"."', 'toString(1)': '"toString"', 'n; u': '";"', 'n => u': '"="', '`n`': '"`"', 'n ** 2': '"*"',
    '2n': '"n"', '2 3': '"3"', '1e3': '"e3"', '1.': '"."', '.5': '"."', 'n % 2': '"%"', 'n × 2': '"×"', 'N': '"N"', 'm_1': '"m_1"', '+n': '"+"',
    '': 'its end', '2 *': 'its end', '(n': 'its end', 'min(n, u': 'its end', 'min n': '"n"', 'min(': 'its end', 'min()': '")"', 'max(n,)': '")"', '(n]': '"]"', 'n)': '")"',
  }
  for (const [text, where] of Object.entries(cases)) assert.equal(at(text), where, text)
  assert.equal(at('u', ['n']), '"u"')
  assert.throws(() => readFormula('n!', ['n', 'u']), { message: '"n!" is not allowed at "!"; a formula has numbers, n, u, + - * / ( ), min( , ) and max( , )' })
  assert.throws(() => readFormula(4, ['n']), { message: 'a formula is a text, not 4' }); assert.throws(() => readFormula(['n'], ['n']), { message: 'a formula is a text, not ["n"]' })
})

test('rounding: to the nearest, up and down, to any step, and none', () => {
  const to = (step, way) => ({ to: step, way })
  assert.deepEqual(['17.4', '17.5', '17.6'].map((f) => gives(f, to(1, 'nearest'))), [17, 18, 18])
  assert.deepEqual(['17.1', '17', '17.9'].map((f) => gives(f, to(1, 'up'))), [18, 17, 18]); assert.deepEqual(['17.1', '17', '17.9'].map((f) => gives(f, to(1, 'down'))), [17, 17, 17])
  assert.deepEqual(['nearest', 'up', 'down'].map((way) => gives('21', to(4, way))), [20, 24, 20]); assert.equal(gives('17.3', to(0.5, 'nearest')), 17.5)
  assert.equal(gives('17.3', 'none'), 17.3)
  // Without tidying, 0.07 / 0.01 is just over 7 and would go up to 8, and 3 * 0.1 is not 0.3.
  assert.equal(gives('0.07', to(0.01, 'up')), 0.07); assert.equal(gives('0.3', to(0.1, 'nearest')), 0.3)
})

test('a rounding fault: a size that was not rounded, or was rounded the other way, is named with both values', () => {
  const r = rule({ round: { to: 1, way: 'nearest' }, roles: { pad: '1.1 * n' } })
  assert.deepEqual(states(r, sizes(['pad', 18])), ['follows'])
  assert.deepEqual(check(r, sizes(['pad', 17.6], ['pad', 17])).sizes.map((s) => [s.state, s.px, s.gives, s.exact]), [['differs', 17.6, 18, 17.6], ['differs', 17, 18, 17.6]])
  assert.equal(check(r, sizes(['pad', 3, 3])).sizes[0].exact, 3.3, 'not 3.3000000000000003')
  assert.deepEqual(states(rule({ round: 'none', roles: { pad: '1.1 * n' } }), sizes(['pad', 17.6], ['pad', 18])), ['follows', 'differs'])
})

test('line heights that follow a second rule are named, and follow once that rule is written as its own role', () => {
  const texts = [12, 14, 16, 20, 24], second = texts.map((n) => ['line-height', 1.25 * n, n]), roles = { 'line-height': '1.5 * n' }
  assert.deepEqual(states(rule({ roles }), sizes(...texts.map((n) => ['line-height', 1.5 * n, n]))), Array(5).fill('follows'))
  assert.deepEqual(states(rule({ roles }), sizes(['line-height', 24, 16], ...second)), ['follows', ...Array(5).fill('differs')])
  const own = rule({ roles: { ...roles, 'line-height.compact': '1.25 * n' } })
  assert.deepEqual(states(own, sizes(...second.map(([, ...x]) => ['line-height.compact', ...x]))), Array(5).fill('follows'))
})

test('the unit is computed at the n of each size, and rounded only in its own way', () => {
  const at = (unit) => check(rule({ unit, round: { to: 1, way: 'nearest' }, roles: { a: '4 * u' } }), sizes(['a', 0, 14], ['a', 0, 17])).sizes.map((s) => [s.u, s.gives])
  assert.deepEqual(at('n / 2 - 3'), [[4, 16], [5.5, 22]])
  assert.deepEqual(at({ formula: 'n / 2 - 3', round: { to: 1, way: 'down' } }), [[4, 16], [5, 20]])
  assert.deepEqual(at('n / 3'), [[4.666667, 19], [5.666667, 23]])
})

test('a size follows within 0.03px, on both sides', () => {
  assert.deepEqual(states(rule({ roles: { a: '5' } }), sizes(['a', 5.03], ['a', 4.97], ['a', 5.031], ['a', 4.969])), ['follows', 'follows', 'differs', 'differs'])
})

test('accepted: by id and px, with its reason, also for a size without a rule, and never for one that follows', () => {
  const accepted = [{ id: 's1', px: 18, reason: 'one' }, { id: 's2', px: 13, reason: 'two' }, { id: 's3', px: 20, reason: 'three' }, { id: 's4', px: 21, reason: 'four' }, { id: 'gone', px: 22, reason: 'five' }]
  const c = check(rule({ roles: { a: '5 * u', b: '1' }, accepted }), sizes(['a', 18], [undefined, 13], ['a', 20], ['a', 22], ['a', 18]))
  assert.deepEqual(c.sizes.map((s) => [s.state, s.reason, s.gives]), [['accepted', 'one', 20], ['accepted', 'two', undefined], ['follows', undefined, 20], ['differs', undefined, 20], ['differs', undefined, 20]])
  assert.deepEqual(c.unused.map((a) => a.id), ['s3', 's4', 'gone']); assert.deepEqual(c.idle, ['b'])
})

test('a size without a role, or with one the rule does not have, has no rule', () => {
  assert.deepEqual(states(rule({ roles: { a: '5 * u' } }), sizes([undefined, 20], ['b', 20], ['constructor', 20], ['a', 20])), ['no rule', 'no rule', 'no rule', 'follows'])
})

test('a rule that cannot be read is refused', () => {
  const r = 'round must be "none" or { "to": a number of px over 0, "way": "nearest", "up" or "down" }'
  const refused = (more, message) => assert.throws(() => rule(more), { message }, message)
  assert.throws(() => readRule('[]'), { message: 'the rule must be an object with unit, round, roles, accepted' }); assert.throws(() => readRule('null'), { message: /^the rule must be an object/ }); assert.throws(() => readRule('4'), { message: /^the rule must be an object/ })
  refused({ units: '4' }, 'the rule: unknown key "units"; the keys are unit, round, roles, accepted')
  for (const round of [undefined, null, 'up', 1, [], {}, { to: 0, way: 'up' }, { to: -1, way: 'up' }, { to: '1', way: 'up' }, { way: 'up' }, { to: 1 }, { to: 1, way: 'even' }, { to: 1, way: 'toString' }]) refused({ round }, r)
  refused({ round: { to: 1, way: 'up', at: 2 } }, 'round: unknown key "at"; the keys are to, way')
  for (const roles of [undefined, null, 'x', ['4']]) refused({ roles }, 'roles must be an object with a formula per role')
  refused({ unit: undefined }, 'unit: a formula is a text, not undefined')
  assert.throws(() => rule({ unit: '2 * u' }), { message: /^unit: "2 \* u" is not allowed at "u"/ }); assert.throws(() => rule({ roles: { height: 'eval(n)' } }), { message: /^role "height": "eval\(n\)" is not allowed at "eval"/ })
  refused({ roles: { a: { formula: 'n', round: 'up' } } }, `role "a": ${r}`)
  refused({ roles: { a: { formula: 'n', rounding: 'none' } } }, 'role "a": a formula: unknown key "rounding"; the keys are formula, round')
  refused({ accepted: {} }, 'accepted must be a list')
  refused({ accepted: [{ id: 'a', px: 1, reason: 'x' }, 'b'] }, 'accepted 2 must be an object with id, px, reason')
  refused({ accepted: [{ id: 'a', px: 1, reason: 'x', role: 'y' }] }, 'accepted 1: unknown key "role"; the keys are id, px, reason')
  for (const a of [{ px: 1, reason: 'x' }, { id: ' ', px: 1, reason: 'x' }, { id: 'a', px: '1', reason: 'x' }, { id: 'a', px: 1 }, { id: 'a', px: 1, reason: ' ' }]) refused({ accepted: [a] }, 'accepted 1: needs the id of a size, its px and a reason')
  assert.throws(() => check(rule({ roles: { a: '4 / (n - 16)' } }), sizes(['a', 4])), { message: 'role "a": formula "4 / (n - 16)" gives no finite number at n 16' })
  for (const unit of ['1 / 0', '0 / 0']) assert.throws(() => check(rule({ unit, roles: { a: 'min(u, 8)' } }), sizes(['a', 8])), { message: `role "a": unit formula "${unit}" gives no finite number at n 16` }, unit)
  for (const unit of ['n - 16', '3 - n']) assert.throws(() => check(rule({ unit, roles: { a: 'min(u, 8)' } }), sizes(['a', 8])), { message: 'the unit gives no size over 0 at n 16' }, unit)
})

test('a list of sizes that cannot be read is refused', () => {
  const refused = (file, message) => assert.throws(() => readSizes(JSON.stringify(file)), { message }, message)
  for (const file of [null, {}, [], { lengths: {} }, { lengths: 'abc' }, { lengths: [] }]) refused(file, 'lengths must be a list with at least one size')
  for (const l of [null, { px: 4 }, { id: 'a' }, { id: 'a', px: '4px' }, { id: 4, px: 4 }]) refused({ n: 16, lengths: [{ id: 'x', px: 1 }, l] }, 'size 2: needs an id and px, a number')
  for (const n of [undefined, 0, -1, '16']) refused({ lengths: [{ id: 'a', px: 4, n }] }, 'a: needs n, the font size it belongs to in px, on the size or on the file')
  assert.deepEqual(readSizes('{ "n": 16, "lengths": [{ "id": "a", "px": 4, "component": "x" }, { "id": "b", "role": "r", "px": 4, "n": 0.5 }] }'), [{ id: 'a', role: undefined, px: 4, n: 16 }, { id: 'b', role: 'r', px: 4, n: 0.5 }])
})

test('the proposal: the simplest formula that explains the most sizes', () => {
  // Enough sizes on a 4px unit that the few of the role under test do not move it.
  const grid = [['height', 32], ['depth', 24], ['gap', 12], ...Array(20).fill(['height', 32]), ...Array(20).fill(['gap', 12])], found = (...rows) => propose(sizes(...grid, ...rows))
  assert.deepEqual(found(), { unit: '4', round: 'none', roles: { height: '8 * u', depth: '6 * u', gap: '3 * u' } })
  const role = (...rows) => found(...rows.map((x) => ['x', ...x])).roles.x, ratio = (a, round) => ({ formula: `${a} * n`, round }), whole = (to) => ({ to, way: 'nearest' })
  assert.equal(role([8], [20], [20]), '5 * u', 'the most frequent size'); assert.equal(role([8], [20]), '2 * u', 'the first of two that explain as many'); assert.equal(role([18]), '4.5 * u', 'a half')
  assert.equal(role([1], [1]), '1', 'a fixed size that two share'); assert.equal(role([1]), undefined, 'one size does not explain itself'); assert.equal(role([1], [1], [1]), '1')
  assert.deepEqual(role([15, 10], [21, 14]), ratio(1.5, 'none')); assert.deepEqual(role([14, 10], [21, 15]), ratio(1.4, 'none'))
  assert.deepEqual(role([12.5, 10], [17.5, 14]), ratio(1.25, 'none')); assert.deepEqual(role([13.5, 10], [18.9, 14]), ratio(1.35, 'none')); assert.deepEqual(role([38, 10], [53.2, 14]), ratio(3.8, 'none')); assert.deepEqual(role([42.5, 10], [59.5, 14]), undefined, 'over 4 times n')
  assert.deepEqual(role([40, 10], [56, 14], [60, 15]), ratio(4, 'none'))
  assert.equal(role([13.3, 14], [13.3, 14]), '13.3', 'not 0.95 * n: one font size does not show a slope')
  assert.deepEqual(role([14, 10], [18, 13], [21, 15], [24, 17]), ratio(1.4, whole(1)))
  assert.equal(role([14, 10], [18, 13]), '3.5 * u', 'two font sizes do not show a rounded slope')
  assert.deepEqual(role([20, 14], [24, 16], [32, 21], [40, 26], [44, 30]), ratio(1.5, whole(4)))
  assert.equal(role([15, 10]), undefined, 'one size does not show a slope'); assert.deepEqual(role([14, 10], [18, 13], [24, 17]), ratio(1.4, whole(1)), 'three font sizes are enough')
  assert.equal(role([14, 10], [14, 10], [18, 13]), '3.5 * u', 'three sizes at two font sizes'); assert.deepEqual(role([20, 14], [24, 16], [40, 26]), ratio(1.5, whole(4))); assert.equal(role([20, 14], [24, 16]), '5 * u')
  assert.deepEqual(role([12, 8], [12, 9], [8, 5]), ratio(1.5, whole(4)), 'halves before quarters: not 1.25'); assert.deepEqual(role([12, 5], [16, 7], [20, 8]), ratio(2.5, whole(4)), 'every half: not 2.25')
  assert.deepEqual(role([14, 8], [16, 9], [18, 10]), ratio(1.75, whole(1)), 'quarters before tenths: not 1.8'); assert.deepEqual(role([11, 8], [14, 10], [15, 11]), ratio(1.4, whole(1)), 'tenths before twentieths: not 1.35')
  assert.equal(role([5.3, 3], [7.5, 5], [10.8, 8]), '1.1 * n + 2'); assert.equal(role([14, 10], [19.4, 14], [26.15, 19]), '1.35 * n + 0.5'); assert.equal(role([50, 10], [70, 14], [95, 19]), '5 * n + 0')
  assert.equal(role([14, 10], [30, 14], [50, 19]), '4 * n - 26'); assert.equal(role([13, 10], [15.2, 14], [17.95, 19]), '0.55 * n + 7.5'); assert.equal(role([14, 10], [30.3, 14]), '3.5 * u', 'two points are always on a line')
  assert.deepEqual(propose(sizes([undefined, 32], ['a', 24], [undefined, 20], [undefined, 12])).roles, { a: '6 * u' })
  assert.equal(propose(sizes(['a', 32], ['b', 32])).unit, '4', 'not 4.25, which is only near')
})

const NOT = 'not looked at: whether a size is large enough to read or to press: a size can follow the rule and still be too small; whether the rule itself is a good one; sizes that are not in the list of sizes; a size next to its neighbour (neighbours.mjs); the page when it is narrow, low or has large text (conditions.mjs)'

test('the report: the four lists, what was not needed or not used, and the count', () => {
  const r = rule({ round: { to: 1, way: 'nearest' }, roles: { a: '1.1 * n', b: { formula: 'n', round: { to: 4, way: 'down' } }, c: { formula: 'n', round: 'none' } }, accepted: [{ id: 's3', px: 9, reason: 'old' }, { id: 's9', px: 7, reason: 'gone' }] })
  const s = sizes(['a', 18], ['a', 17], ['b', 9], ['z', 5], [undefined, 6])
  assert.equal(report(r, check(r, s), 'x.json', ['more']), [
    'NOT ALL FOLLOW x.json',
    '  follows    s1 | 18px | a at n 16, u 4: 1.1 * n, rounded to the nearest multiple of 1px',
    '  differs    s2 | 17px, the rule gives 18px (17.6px before rounding) | a at n 16, u 4: 1.1 * n, rounded to the nearest multiple of 1px',
    '  accepted   s3 | 9px, the rule gives 16px | reason: old',
    '  no rule    s4 | 5px, the rule has no role "z"', '  no rule    s5 | 6px, it has no role',
    '  not needed accepted s9 at 7px: no size in the list needs it',
    '  not used   role "c": no size in the list has it, so its formula was not checked',
    `${NOT}; more`, '5 sizes: 1 follow, 1 differ, 1 accepted, 2 without a rule',
  ].join('\n'))
  const head = (...rows) => { const x = sizes(...rows); return report(r, check(r, x), 'y').split('\n')[0] }
  assert.deepEqual([head(['a', 18]), head(['a', 1]), head(['z', 1])], ['ALL FOLLOW OR ARE ACCEPTED y', 'NOT ALL FOLLOW y', 'NOT ALL FOLLOW y'])
  const b = sizes(['b', 16], ['c', 16]), text = report(r, check(r, b), 'y')
  assert.match(text, /b at n 16, u 4: n, rounded down to a multiple of 4px\n/); assert.match(text, /c at n 16, u 4: n, not rounded\n/); assert.ok(text.includes(`\n${NOT}\n2 sizes: 2 follow`))
})

test('the report of a proposal says what it explains and what it does not', () => {
  const s = sizes(['a', 32], ['a', 32], ['a', 20], ['b', 1], [undefined, 13], ...Array(20).fill(['a', 32])), proposed = propose(s)
  assert.equal(reportProposal(proposed, check(readRule(JSON.stringify(proposed)), s), 'x.json', ['more']), [
    'PROPOSED, NOT CHECKED x.json', '  proposal   unit u: 4px', '  proposal   a: 8 * u, not rounded | explains 22 of 23 sizes',
    '  no rule    s3 | 20px | the proposal gives 32px', '  no rule    s4 | 1px | no formula found for b', '  no rule    s5 | 13px | it has no role',
    '  to use it, ask which formulas are meant and keep those in ui-geometry.rule.json:',
    '{', '  "unit": "4",', '  "round": "none",', '  "roles": {', '    "a": "8 * u"', '  }', '}',
    `${NOT}; more`, 'the proposal explains 22 of 25 sizes: nothing was checked and nothing was written',
  ].join('\n'))
})

// ---- The command
const LIST = { n: 14, lengths: [
  { id: 'button.height', role: 'height', px: 32 }, { id: 'chip.height', role: 'height', px: 26 }, { id: 'button.radius', role: 'radius', px: 5 },
  { id: 'body.line-height', role: 'line-height', px: 21, n: 14 }, { id: 'title.line-height', role: 'line-height', px: 32, n: 20 }, { id: 'src/card.css:12 padding', px: 13 }] }
const RULE = JSON.parse(DOC.match(/```json\n([^]*?)```/)[1])
const folder = (name, files) => { const dir = join(scratch, name); mkdirSync(dir); for (const [f, v] of Object.entries(files)) writeFileSync(join(dir, f), typeof v === 'string' ? v : JSON.stringify(v)); return dir }
const run = (cwd, ...argv) => { const r = spawnSync(process.execPath, [COMMAND, ...argv], { cwd, encoding: 'utf8', timeout: 20000 }); return { status: r.status, out: r.stdout, err: r.stderr } }

test('the command prints what references/rule.md shows, with and without a rule', () => {
  const shown = [...DOC.matchAll(/```text\n([^]*?)```/g)].map((m) => m[1])
  assert.equal(shown.length, 2)
  const dir = folder('doc', { 'lengths.json': LIST, 'ui-geometry.rule.json': RULE }), bare = folder('bare', { 'lengths.json': LIST })
  assert.deepEqual(run(dir, 'lengths.json'), { status: 1, out: shown[0], err: '' })
  const r = run(bare, 'lengths.json')
  assert.deepEqual({ ...r, out: r.out.replace(bare, '/work/acme') }, { status: 1, out: shown[1], err: '' })
  assert.deepEqual(readdirSync(bare), ['lengths.json'], 'nothing is written')
  assert.match(DOC, /A size can follow the rule and still be too small to read/)
})

test('the command: exit 0 only when every size follows or is accepted, and --rule wins', () => {
  const list = (...lengths) => ({ n: 16, lengths: lengths.map(([id, role, px]) => ({ id, role, px })) }), fine = { unit: '4', round: 'none', roles: { a: '2 * u' }, accepted: [{ id: 'q', px: 9, reason: 'x' }] }
  const dir = folder('exits', { 'fine.json': list(['p', 'a', 8], ['q', 'a', 9]), 'differs.json': list(['p', 'a', 8], ['r', 'a', 9]), 'bare.json': list(['p', 'a', 8], ['r', undefined, 9]), 'ui-geometry.rule.json': { ...fine, roles: { a: '3 * u' } }, 'other.json': fine })
  assert.deepEqual(['fine.json', 'differs.json', 'bare.json'].map((f) => run(dir, f, '--rule', 'other.json').status), [0, 1, 1])
  assert.match(run(dir, '--rule', 'other.json', 'fine.json').out, /^ALL FOLLOW OR ARE ACCEPTED fine\.json by other\.json\n/); assert.match(run(dir, 'fine.json').out, /^NOT ALL FOLLOW fine\.json by ui-geometry\.rule\.json\n/)
})

test('the command: --json, and what the collector left out', () => {
  const files = { 'l.json': { ...LIST, limits: [{ id: 'tag.radius', why: 'unequal axes' }], missing: ['menu'] } }, more = ['tag.radius, which the collector left out: unequal axes', 'menu, which the collector did not find']
  const dir = folder('json', { ...files, 'ui-geometry.rule.json': RULE }), bare = folder('json-bare', files)
  const r = run(dir, 'l.json', '--json'), told = JSON.parse(r.out)
  assert.ok(r.out.startsWith('{\n "rule"') && run(bare, 'l.json', '--json').out.startsWith('{\n "proposed"'))
  assert.equal(r.status, 1); assert.deepEqual(Object.keys(told), ['rule', 'sizes', 'unused', 'idle', 'notLooked']); assert.equal(told.rule, 'ui-geometry.rule.json'); assert.deepEqual(told.idle, ['card-depth'])
  assert.deepEqual(told.sizes[1], { id: 'chip.height', role: 'height', px: 26, n: 14, state: 'accepted', u: 4, gives: 32, exact: 32, reason: 'fits the 28px table row, agreed in issue 12' })
  assert.equal(told.notLooked.length, 7); assert.deepEqual(told.notLooked.slice(5), more)
  const b = run(bare, '--json', 'l.json'), proposed = JSON.parse(b.out)
  assert.equal(b.status, 1); assert.deepEqual(Object.keys(proposed), ['proposed', 'explained', 'sizes', 'notLooked']); assert.equal(proposed.proposed.unit, '2'); assert.equal(proposed.sizes.length, 6); assert.deepEqual(proposed.notLooked.slice(5), more); assert.equal(proposed.notLooked.length, 7)
  assert.equal(proposed.explained, proposed.sizes.filter((s) => s.state === 'follows').length)
  assert.ok(run(bare, 'l.json').out.includes(`the proposal explains ${proposed.explained} of 6 sizes`))
  for (const d of [dir, bare]) assert.ok(run(d, 'l.json').out.includes(`${NOT}; ${more.join('; ')}\n`))
})

test('the command: it stops with exit 2 and the reason', () => {
  const dir = folder('stops', { 'l.json': LIST, 'bad.json': '{', 'code.json': { unit: '4', round: 'none', roles: { height: 'process.exit(0)' } }, 'zero.json': { unit: '4', round: 'none', roles: { height: '4 / 0' } } })
  const stops = (argv, why) => { const r = run(dir, ...argv); assert.equal(r.status, 2, argv.join(' ')); assert.equal(r.out, ''); assert.match(r.err, why) }
  stops([], /^cannot try: give one file with sizes/); stops(['l.json', 'l.json'], /^cannot try: give one file with sizes/); stops(['l.json', '--fix'], /^cannot try: unknown option --fix\n$/); stops(['l.json', '--rule'], /^cannot try: --rule needs a value\n$/)
  stops(['none.json'], /^cannot try: none\.json: ENOENT/); stops(['bad.json'], /^cannot try: bad\.json: /); stops(['l.json', '--rule', 'none.json'], /^cannot try: none\.json: ENOENT/)
  stops(['l.json', '--rule', 'code.json'], /^cannot try: code\.json: role "height": "process\.exit\(0\)" is not allowed at "process"/); stops(['l.json', '--rule', 'zero.json'], /^cannot try: zero\.json: role "height": formula "4 \/ 0" gives no finite number at n 14\n$/)
})

test('the command: what the collector says must come as lists, with and without a rule', () => {
  const dir = mkdtempSync(join(scratch, 'lists-')), lengths = [{ id: 'x', px: 8, role: 'space', n: 15 }]
  writeFileSync(join(dir, 'r.json'), JSON.stringify({ unit: '4', round: 'none', roles: { space: '2 * u' } }))
  const each = 'limits: each needs an id and a why'
  const wrong = [['limits', { a: 1 }, 'limits must be a list'], ['missing', { a: 1 }, 'missing must be a list'],
    ['limits', null, 'limits must be a list'], ['missing', null, 'missing must be a list'], ['limits', [null], each], ['limits', [{ id: 'x' }], each], ['limits', [{ why: 'x' }], each], ['missing', [null], 'missing: each must be the id of a size']]
  for (const [name, list, why] of wrong) for (const args of [[], ['--rule', 'r.json']]) {
    writeFileSync(join(dir, 'l.json'), JSON.stringify({ lengths, [name]: list }))
    const run = spawnSync(process.execPath, [COMMAND, 'l.json', ...args], { cwd: dir, encoding: 'utf8' })
    assert.deepEqual([run.status, (run.stdout + run.stderr).trim()], [2, `cannot try: l.json: ${why}`])
  }
})

test('the command runs through a symbolic link, and importing the script runs nothing', () => {
  const dir = folder('link', { 'l.json': LIST }), link = join(dir, 'skill')
  symlinkSync(fileURLToPath(new URL('.', import.meta.url)), link)
  assert.match(spawnSync(process.execPath, [join(link, 'rule.mjs'), 'l.json'], { cwd: dir, encoding: 'utf8' }).stdout, /^PROPOSED, NOT CHECKED l\.json/)
  const r = spawnSync(process.execPath, ['--input-type=module', '-e', `await import(${JSON.stringify(new URL('./rule.mjs', import.meta.url).href)})`], { encoding: 'utf8' })
  assert.deepEqual([r.status, r.stdout, r.stderr], [0, '', ''])
})

test('the command refuses a nonfinite unit even when the role ignores u', () => {
  const dir = folder('unused-unit', { 'l.json': LIST, 'r.json': { unit: 'n/0', round: 'none', roles: { height: '32' } } })
  const r = run(dir, 'l.json', '--rule', 'r.json')
  assert.deepEqual([r.status, r.out, r.err], [2, '', 'cannot try: r.json: role "height": unit formula "n/0" gives no finite number at n 14\n'])
})

test('the command refuses nonfinite input at every numeric field and identifies failed formulas', async (t) => {
  const dir = folder('nonfinite', {})
  const rule = { unit: '4', round: 'none', roles: { height: 'n' } }
  const round = { to: 'overflow', way: 'up' }
  const size = { id: 'button', role: 'height', px: 14 }
  // Keep a JSON number in the input. JSON.stringify(Infinity) would write null.
  const raw = (obj) => JSON.stringify(obj).replace('"overflow"', '1e999')
  const refuses = async (name, changes, lengths, ...places) => t.test(name, () => {
    writeFileSync(join(dir, 'r.json'), raw({ ...rule, ...changes }))
    writeFileSync(join(dir, 'l.json'), raw({ n: 14, lengths: [size], ...lengths }))
    const r = run(dir, 'l.json', '--rule', 'r.json')
    assert.deepEqual([r.status, r.out], [2, ''])
    assert.match(r.err, /^cannot try: /)
    for (const place of places) assert.ok(r.err.includes(place), r.err)
    assert.doesNotMatch(r.err, /NaNpx|Infinitypx/)
  })
  await refuses('default rounding', { round }, {}, 'round')
  await refuses('unit rounding', { unit: { formula: '4', round } }, {}, 'unit', 'round')
  await refuses('role rounding', { roles: { height: { formula: 'n', round } } }, {}, 'height', 'round')
  await refuses('accepted size', { accepted: [{ id: 'button', px: 'overflow', reason: 'fixed' }] }, {}, 'accepted 1', 'px')
  await refuses('file font size', {}, { n: 'overflow' }, 'file n')
  await refuses('overridden file font size', {}, { n: 'overflow', lengths: [{ ...size, n: 14 }] }, 'file n')
  await refuses('local font size', {}, { lengths: [{ ...size, n: 'overflow' }] }, 'button', 'needs n')
  await refuses('length', {}, { lengths: [{ ...size, px: 'overflow' }] }, 'size 1', 'px')
  for (const formula of ['n / 0', '0 / 0', 'min(n, ' + '9'.repeat(310) + ')']) {
    await refuses('formula ' + formula.slice(0, 8), { roles: { height: formula } }, {}, 'height', formula)
  }
  await refuses('rounding overflow', { round: { to: 1e-320, way: 'up' } }, {}, 'height', '"n"')
})

test('a finite size stays finite when tidying would overflow', () => {
  const result = check(rule({ roles: { height: 'n' } }), sizes(['height', 1e308, 1e308]))
  assert.equal(result.sizes[0].gives, 1e308)
  assert.equal(result.sizes[0].state, 'follows')
})
