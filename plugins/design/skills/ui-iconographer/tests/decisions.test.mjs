import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, mkdtempSync, writeFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { checkDecisions } from '../scripts/decisions.mjs'

const skill = fileURLToPath(new URL('../', import.meta.url))

function lookup(...terms) {
  return spawnSync(process.execPath, [join(skill, 'scripts/read.mjs'), ...terms], {encoding: 'utf8'})
}

test('the guide keeps loop at 24 px and sends it back at 16 px', t => {
  const section = lookup('family', 'review by size')
  assert.equal(section.status, 0, section.stderr)
  assert.match(section.stdout, /examples\/loop\.json/)
  const example = 'references/examples/loop.json'
  const drawing = JSON.parse(readFileSync(join(skill, example)))
  assert.deepEqual(JSON.parse(lookup('examples/loop.json', 'reviews').stdout), drawing.reviews)
  const run = file => spawnSync(process.execPath, ['scripts/decisions.mjs', file],
    {encoding: 'utf8', cwd: skill})
  const good = run(example)
  assert.equal(good.status, 0, good.stderr)
  const {decision, reviews} = JSON.parse(good.stdout)
  assert.equal(decision, 'revise')
  assert.deepEqual(reviews.map(row => [row.sizePx, row.decision]), [[24, 'keep'], [16, 'revise']])
  drawing.decision = 'keep'
  const dir = mkdtempSync(join(tmpdir(), 'loop-'))
  t.after(() => rmSync(dir, {recursive:true}))
  const file = join(dir, 'loop.json')
  writeFileSync(file, JSON.stringify(drawing))
  const bad = run(file)
  assert.equal(bad.status, 1)
  assert.equal(bad.stdout, '')
  assert.match(bad.stderr, /decision: expected revise from reviews\[1\]\.decision, got "keep"/)
})

test('the drawing follows the highest priority review across sizes and states', () => {
  for (const [first, second] of [['revise', 'pending'], ['pending', 'adopt'], ['adopt', 'keep'], ['keep', 'keep']]) {
    const reviews = [{sizePx: 24, state: 'rest', decision: first},
      {sizePx: 24, state: 'hover', decision: second}]
    for (const rows of [reviews, [...reviews].reverse()]) {
      checkDecisions({decision: first, reviews: rows})
      assert.throws(() => checkDecisions({decision: first === 'keep' ? 'adopt' : second, reviews: rows}),
        new RegExp('expected ' + first))
    }
  }
})

test('a partial, unknown, unsized or repeated review names the offending row', () => {
  const row = {sizePx: 16, decision: 'keep'}
  for (const [edit, message] of [
    [{sizePx: 24}, /entryTemplate\.reviews\[1\]\.decision/],
    [{sizePx: 24, decision: 'yes'}, /entryTemplate\.reviews\[1\]\.decision/],
    [{...row, sizePx: null}, /entryTemplate\.reviews\[1\]\.sizePx/],
    [{...row, sizePx: 0}, /entryTemplate\.reviews\[1\]\.sizePx/],
    [row, /entryTemplate\.reviews\[1\]: duplicate/]
  ]) {
    assert.throws(() => checkDecisions({entryTemplate: {decision: 'keep', reviews: [row, edit]}}), message)
  }
})

test('both family files still accept their original rows without decisions', () => {
  for (const file of ['family.template.json', 'noise-icons/family.example.json']) {
    const record = JSON.parse(readFileSync(join(skill, 'references', file)))
    assert.deepEqual(JSON.parse(lookup(file, 'entryTemplate').stdout), record.entryTemplate)
    assert.ok(!Object.hasOwn(record.entryTemplate.reviews[0], 'decision'))
    const original = structuredClone(record)
    checkDecisions(record)
    assert.deepEqual(record, original)
    record.entryTemplate.decision = 'adopt'
    checkDecisions(record)
  }
})
