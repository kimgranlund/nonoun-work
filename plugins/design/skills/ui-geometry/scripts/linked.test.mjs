import { test } from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync, spawnSync } from 'node:child_process'
import { readFileSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { tmpdir } from 'node:os'
import { derive, emit, lines, linkedGeometry, linkedCSS } from './derive.mjs'
import { fitLinked } from './fit.mjs'
import { check, readSizes, readRule } from './rule.mjs'

const { cases } = JSON.parse(readFileSync(new URL('../references/linked-spacing-cases.json', import.meta.url)))
const cli = (...args) => JSON.parse(execFileSync(process.execPath, [join(import.meta.dirname, 'derive.mjs'), ...args], { encoding: 'utf8' }))
const close = (a, b) => assert.ok(Math.abs(a - b) < 1e-8, a + ' ≠ ' + b)
test('linked v1: 260 lengths agree in the calculator, CLI and emitted JSON', () => {
  assert.equal(cases.length, 13)
  for (const { inputs, expectedPx } of cases) {
    const o = { profile: 'linked', linked: inputs }
    const computed = linkedGeometry(inputs)
    assert.equal(Object.keys(computed).length, 20)
    const args = ['--preset', 'linked', '--linked', JSON.stringify(inputs)]
    assert.deepEqual(cli(...args, '--json'), derive(o))
    assert.deepEqual(cli(...args, '--emit', 'json'), JSON.parse(JSON.stringify(emit(o))))
    for (const { symbol, profile, line, px } of lines(o)) {
      assert.equal(profile, 'linked')
      close(computed[symbol], expectedPx[symbol])
      close(px, expectedPx[symbol])
      close(line.a * inputs.bodyPx + line.b, px)
    }
  }
})

test('named defaults, scope overrides, discrete and capped choices', () => {
  const root = linkedGeometry()
  assert.equal(root.controlHeight, 32)
  assert.equal(linkedGeometry({ heightSteps: 6 }).controlHeight, 24)
  const local = { heightSteps: 10, radiusUnits: 9, sidePaddingUnits: 3, partGapBasis: 'step' }
  const child = linkedGeometry(local)
  assert.deepEqual([child.textEnd, child.partGap, child.controlGap, child.controlRadius], [15, 8, 8, 20])
  assert.deepEqual(linkedGeometry(), root)
  assert.match(linkedCSS({ scope: 'F', linked: local }), /--control-part-gap: calc\(var\(--step\) /)
  for (const invalid of [null, [], { size: 10 }, { bodyPx: 0 }, { bodyPx: NaN }, { borderPx: -1 }, { partGapUnits: '2' },
    { heightSteps: 11 }, { layoutFactor: 0 }, { corner: 'none' }, { textPadding: '3' }, { partGapBasis: 'height' }]) {
    assert.throws(() => linkedGeometry(invalid))
  }
  for (const scope of ['control-unit', 'body-line', 'layout-factor']) assert.throws(() => linkedCSS({ scope }), /collides/)
  assert.throws(() => derive({ profile: 'linkde' }), /unknown profile/)
  assert.throws(() => derive({ linked: local }), /require the linked profile/)
})

test('a project selects a profile and local options can override it without changing old preset measurements', () => {
  const dir = mkdtempSync(join(tmpdir(), 'linked-'))
  try {
    const file = join(dir, 'linked.json')
    writeFileSync(file, JSON.stringify({ profile: 'linked', linked: { heightSteps: 10, layoutFactor: 1.25 } }))
    const rows = cli('--preset', file, '--n', '14', '--linked', '{"heightSteps":8}', '--json')
    assert.equal(rows.find((r) => r.id === 'linked.controlGap').px, 8.75)
    assert.equal(rows.find((r) => r.id === 'linked.partGap').px, 7)
    for (const [profile, height] of Object.entries({ affine: 30, standard: 32, ladder: 30 })) {
      const after = cli('--preset', profile, '--json')
      assert.equal(after[0].profile, profile)
      assert.equal(after.find((r) => r.id === 'controls.control.h').px, height)
    }
    writeFileSync(file, JSON.stringify({ preset: 'ladder' }))
    assert.equal(cli('--preset', file, '--json')[0].profile, 'ladder')
    assert.equal(cli('--json')[0].profile, 'affine')
  } finally { rmSync(dir, { recursive: true, force: true }) }
})

test('linked rules check each scope independently, and one sample proves neither relationship', () => {
  const data = { n: 16, lengths: [{ id: 'base', px: 8, role: 'partGap' }] }
  assert.equal(fitLinked(data).heightSweep, false)
  data.lengths.push({ id: 'big', px: 8, role: 'partGap', linked: { heightSteps: 10 } },
    { id: 'row', px: 8, role: 'controlGap' }, { id: 'roomy', px: 10, role: 'controlGap', linked: { layoutFactor: 1.25 } })
  const fit = fitLinked(data)
  assert.ok(fit.heightSweep && fit.layoutSweep)
  assert.equal(fit.checks[1].error, -2)
  const run = () => check(readRule('{"profile":"linked"}'), readSizes(JSON.stringify(data))).sizes.map((r) => r.state)
  assert.deepEqual(run(), ['follows', 'differs', 'follows', 'follows'])
  data.lengths[1].linked.partGapBasis = 'step'
  assert.ok(run().every((s) => s === 'follows'))
})

test('fit only infers linked from profile and respects an explicit preset', t => {
  const dir = mkdtempSync(join(tmpdir(), 'fit-'))
  t.after(() => rmSync(dir, { recursive: true, force: true }))
  const file = join(dir, 'lengths.json')
  const fit = (meta, ...args) => {
    writeFileSync(file, JSON.stringify({ ...meta, n: 16, lengths: [{ id: 'base', px: 8, role: 'partGap' }] }))
    return JSON.parse(execFileSync(process.execPath, [join(import.meta.dirname, 'fit.mjs'), file, '--json', ...args]))
  }
  const standard = fit({})
  for (const meta of [{ profile: 'marketing' }, { preset: 'affine' }, { preset: 'linked' }]) {
    assert.deepEqual(fit(meta), standard)
  }
  assert.deepEqual(fit({ profile: 'linked' }, '--preset', 'standard'), standard)
  assert.notDeepEqual(fit({}, '--preset', 'affine'), standard)
  const linked = fit({ profile: 'linked' })
  assert.equal(linked.profile, 'linked')
  assert.deepEqual(fit({ profile: 'marketing' }, '--preset', 'linked'), linked)
})

test('linked fit refuses unsupported outputs before writing any report', t => {
  const dir = mkdtempSync(join(tmpdir(), 'fit-'))
  t.after(() => rmSync(dir, { recursive: true, force: true }))
  const file = join(dir, 'lengths.json'), out = join(dir, 'report')
  writeFileSync(file, JSON.stringify({ profile: 'linked', lengths: [{ id: 'base', px: 8, role: 'partGap' }] }))
  writeFileSync(out, 'original')
  for (const flag of ['--html', '--preset-out']) {
    const run = spawnSync(process.execPath, [join(import.meta.dirname, 'fit.mjs'), file, '--md', out, flag, out], { encoding: 'utf8' })
    assert.equal(run.status, 2)
    assert.match(run.stderr, new RegExp(flag))
    assert.equal(readFileSync(out, 'utf8'), 'original')
  }
})
