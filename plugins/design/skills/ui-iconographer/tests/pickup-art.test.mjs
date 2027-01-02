import test from 'node:test'
import assert from 'node:assert/strict'
import { draw, neighbours } from '../scripts/pickup-art.mjs'

for (const size of [16, 32]) {
  test(`Only the cab changes at ${size}px`, () => {
    const before = draw({size, cab:'before'})
    const after = draw({size, cab:'after'})
    assert.deepEqual(before.wheels, after.wheels)
    assert.deepEqual(before.wheels.map(w => [w.id,w.revision,w.cx,w.cy,w.r]),
      [['wheel',1,8,23,3], ['wheel',1,24,23,3]])
    assert.deepEqual(Object.keys(before.parts).filter(k => before.parts[k] !== after.parts[k]), ['cab'])
    assert.equal(before.gap, 0.5)
    assert.equal(after.gap, 2)
    assert.equal(draw({size,stroke:2.5}).gap, 1.5)
    assert.match(after.svg, new RegExp(`width="${size}" height="${size}"`))
    const detail = draw({size, window:true})
    assert.ok(detail.parts.window)
    assert.equal(detail.svg.replace(detail.parts.window,''), after.svg)
    assert.equal(draw({size}).svg,after.svg)
  })
}
test('Optical masters and examples', () => {
  for (const part of ['cab','charge']) assert.notEqual(draw({size:16}).parts[part],draw({size:32}).parts[part])
  assert.deepEqual(neighbours.map(n => n.status), ['approved','approved','confusable'])
  for (const {svg} of neighbours) assert.equal(svg.match(/<circle /g).length, 2)
  assert.throws(() => draw({size:24}))
  assert.throws(() => draw({size:16,stroke:'2'}))
})
