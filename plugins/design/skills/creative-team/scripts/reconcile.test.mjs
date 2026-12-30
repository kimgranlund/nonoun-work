// node --test scripts/reconcile.test.mjs: a synthetic inventory of 174 rows, and every way one is refused.
import { spawnSync } from 'node:child_process'
import { mkdtempSync, rmSync, symlinkSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { tmpdir } from 'node:os'
import { fileURLToPath } from 'node:url'
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { reconcile } from './reconcile.mjs'

const counts = { Docs: 154, Product: 3, Playground: 5, Examples: 3, Guides: 2, Packages: 7 }
const rows = Object.entries(counts).flatMap(([group, count]) =>
  Array.from({ length: count }, (_, i) => ({ group, id: group + i, revision: 'r1' })))
const answers = rows.map(({ id, revision }, i) => ({ id, revision,
  status: i < 106 ? 'draft' : i === 153 ? 'retained' : 'edit',
  reason: i === 153 ? 'Keep the familiar label Video' : 'Static control cannot send mail' }))

test('totals and groups add up to the inventory', () => {
  const report = reconcile(rows, answers)
  assert.deepEqual(report.total, { draft: 106, edit: 67, retained: 1, unresolved: 0, corrected: 0 })
  for (const [name, n] of Object.entries(counts)) assert.equal(Object.values(report.groups[name]).reduce((a, b) => a + b), n)
})

test('a repeated, missing or stale row is refused', () => {
  assert.throws(() => reconcile(rows.concat(rows[0]), answers), /duplicate/)
  assert.throws(() => reconcile(rows, answers.slice(1)), /Missing/)
  assert.throws(() => reconcile(rows, answers.concat(answers[0])), /duplicate/)
  assert.throws(() => first({ revision: 'r0' }), /Stale/)
})

test('a note on an approval needs a reason, or stays unresolved', () => {
  const correction = { note: 'Preview only', reason: '' }
  assert.throws(() => first(correction), /Explain/)
  assert.deepEqual(first({ ...correction, status: 'unresolved' }).unresolved, ['Docs0'])
  assert.equal(first({ ...correction, status: 'corrected', reason: 'Owner specified preview only' }).total.corrected, 1)
})

test('a note is text, and a correction quotes the owner', () => {
  assert.throws(() => first({ note: { text: 'reject' } }), /as text/)
  assert.throws(() => first({ note: ['reject'] }), /as text/)
  assert.throws(() => first({ status: 'corrected', reason: 'Clearer' }), /Quote the owner/)
})

test('the illustrative control and the noted approval stay visible among 174 rows', () => {
  const note = 'Wait, this also deletes the bookings. Say so.'
  const source = rows.map(row => row.id === 'Product1' ? { ...row, note } : row)
  const decide = change => reconcile(source, answers.map(a => a.id === 'Product1' ? { ...a, ...change } :
    a.id === 'Playground2' ? { ...a, status: 'retained', reason: 'Illustration: the button sends nothing' } : a))
  const held = decide({ status: 'unresolved', note })
  assert.deepEqual([held.unresolved, held.cleared, held.groups.Playground.retained], [['Product1'], [], 1])
  assert.equal(Object.values(held.total).reduce((a, b) => a + b), 174)
  assert.deepEqual(decide({ status: 'draft', note, reason: 'Owner withdrew the note' }).cleared, ['Product1'])
  assert.throws(() => decide({ status: 'draft', reason: 'approved' }), /word for word/)
  assert.throws(() => decide({ status: 'draft', note: 'Looks good', reason: 'approved' }), /word for word/)
  assert.throws(() => decide({ status: 'draft', note, reason: '' }), /Explain/)
})

function first(change) { return reconcile(rows, [{ ...answers[0], ...change }, ...answers.slice(1)]) }

function files(t) {
  const cwd = mkdtempSync(join(tmpdir(), 'labels-'))
  t.after(() => rmSync(cwd, { recursive: true, force: true }))
  const put = (name, text) => writeFileSync(join(cwd, name), text)
  const run = (...args) => spawnSync(process.execPath, [fileURLToPath(new URL('./reconcile.mjs', import.meta.url)), ...args], { cwd, encoding: 'utf8' })
  put('source.json', JSON.stringify(rows))
  put('decisions.json', JSON.stringify(answers))
  return { put, run }
}

for (const [what, input, why] of [
  ['missing file', undefined, /not found/], ['empty file', '  ', /empty/],
  ['invalid JSON', '{', /invalid JSON/], ['wrong list', '{}', /array/],
  ['null row', '[null]', /row 1/], ['broken after BOM', '\uFEFF[', /invalid JSON/]
]) test('one error line for ' + what + ' on either side', t => {
  const { put, run } = files(t)
  if (input !== undefined) put('bad.json', input)
  for (const args of [['bad.json', 'decisions.json'], ['source.json', 'bad.json']]) {
    const { status, stderr, stdout } = run(...args)
    assert.equal(status, 2)
    assert.equal(stdout, '')
    assert.match(stderr, /^bad\.json: [^\r\n]+\n$/)
    assert.match(stderr, why)
  }
})

test('missing arguments name the expected files', t => {
  const { run } = files(t)
  for (const args of [[], ['source.json']]) {
    const { status, stderr } = run(...args)
    assert.equal(status, 2)
    assert.match(stderr, /^usage: .*source\.json decisions\.json\n$/)
  }
})

test('a BOM on either list preserves the complete report', t => {
  const { run, put } = files(t)
  put('source.json', '\uFEFF' + JSON.stringify(rows))
  put('decisions.json', '\uFEFF' + JSON.stringify(answers))
  const { status, stdout } = run('source.json', 'decisions.json')
  assert.equal(status, 0)
  assert.deepEqual(JSON.parse(stdout), reconcile(rows, answers))
})

test('the command answers through a linked skill folder', t => {
  const { run } = files(t)
  const dir = mkdtempSync(join(tmpdir(), 'labels-link-'))
  t.after(() => rmSync(dir, { recursive: true, force: true }))
  const link = join(dir, 'linked skill')
  symlinkSync(fileURLToPath(new URL('..', import.meta.url)), link, 'dir')
  const linked = spawnSync(process.execPath, [join(link, 'scripts', 'reconcile.mjs')], { encoding: 'utf8' })
  assert.equal(linked.status, 2)
  assert.equal(linked.stderr, run().stderr)
})
