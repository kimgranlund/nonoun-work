// node --test icons.test.mjs: the worked numbers of a native select's caret (equations.md › 4) and icon export by display size and density (› 17).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { derive, PRESETS } from './derive.mjs'

const px = (s) => derive({ preset: PRESETS.standard, n: 14 }).find((r) => r.symbol === s).px

// One inset places the slot and the text: centre caretInset + S/2, end padding caretInset + S + I − b.
const caret = ({ caretInset, S, I, b }) => ({ slot: caretInset, centre: caretInset + S / 2, padEnd: caretInset + S + I - b })
// The text's trailing edge sits padEnd + b from the control edge; the slot's inner edge sits slot + S from it.
const clearance = ({ slot, padEnd }, { S, b }) => padEnd + b - (slot + S)

test("a native select's caret shares one inset with its end padding", () => {
  const S = px('S'), I = px('I'), b = px('b'), h = px('h')
  assert.deepEqual([h, S, I, b], [32, 20, 6, 1])
  const at6 = caret({ caretInset: I, S, I, b }), at9 = caret({ caretInset: 9, S, I, b })
  assert.deepEqual([at6.centre, at6.padEnd], [16, 31])
  assert.deepEqual([at9.centre - at6.centre, at9.padEnd - at6.padEnd], [3, 3])
  for (const c of [at6, at9]) assert.equal(clearance(c, { S, b }), I, 'text ends I clear of the slot')
  // negative control: a slot moved to 9 with the padding left at inset 6 puts the text 3px nearer the slot
  const drifted = { slot: 9, padEnd: at6.padEnd }
  assert.notEqual(clearance(drifted, { S, b }), I)
})

const DRAWING = { 16: 'small', 32: 'regular' } // the optical master is chosen by display size
const PLACEMENTS = [
  { surface: 'toolbar', display: 16, density: 1 },
  { surface: 'toolbar', display: 16, density: 2 },
  { surface: 'listing', display: 32, density: 1 },
  { surface: 'listing', display: 32, density: 2 },
]
const exportIcon = (p) => ({ ...p, drawing: DRAWING[p.display], output: p.display * p.density, name: `${p.surface}-${DRAWING[p.display]}-${p.display}@${p.density}x` })
const byKey = (files, key) => new Map(files.map((f) => [key(f), f]))
// Fallback: one asset per physical size goes to the drawing for the smaller display.
const onePerSize = (files) => {
  const m = new Map()
  for (const f of files) if (!m.has(f.output) || f.display < m.get(f.output).display) m.set(f.output, f)
  return m
}

test('icon export keys by display size and density', () => {
  const files = PLACEMENTS.map(exportIcon)
  assert.deepEqual(files.map((f) => [f.drawing, f.output]), [['small', 16], ['small', 32], ['regular', 32], ['regular', 64]])
  const named = byKey(files, (f) => f.name)
  assert.equal(named.size, 4, 'every placement keeps its own file')
  assert.equal(named.get('toolbar-small-16@2x').drawing, 'small')
  assert.equal(named.get('listing-regular-32@1x').drawing, 'regular')
  // negative control: a width-only lookup loses a file and serves the regular drawing to the 2x toolbar
  const byWidth = byKey(files, (f) => f.output)
  assert.equal(byWidth.size, 3)
  assert.equal(byWidth.get(32).drawing, 'regular')
  // fallback: the shared 32 x 32 is the small drawing
  assert.equal(onePerSize(files).get(32).drawing, 'small')
})
