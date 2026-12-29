// node --test scripts/reconcile.test.mjs: a synthetic inventory of 174 rows, and every way one is refused.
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

function first(change) { return reconcile(rows, [{ ...answers[0], ...change }, ...answers.slice(1)]) }
