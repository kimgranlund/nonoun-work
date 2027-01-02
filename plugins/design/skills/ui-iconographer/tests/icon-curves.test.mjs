import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { splitCubic, endpoint, tension } from '../scripts/icon-curves.mjs'

const file = new URL('../references/examples/curves.json', import.meta.url)
const { icons } = JSON.parse(readFileSync(file))
const sample = id => icons.find(icon => icon.id === id)
const segments = id => {
  const { points, handles } = sample(id).guides
  return points.slice(1).map((q, i) => [
    points[i], handles[2*i].slice(2), handles[2*i+1].slice(2), q
  ])
}

test('the proof exports the measured anchors and handles in path order', () => {
  const html = execFileSync(process.execPath, ['scripts/proof.mjs', 'references/examples/curves.json'],
    { cwd: new URL('../', import.meta.url), encoding: 'utf8' })
  for (const { id, paths, guides } of icons) {
    const pieces = segments(id)
    const d = 'M' + pieces[0][0].join(' ') + pieces.map(([p,a,b,q]) => ' C' + [...a,...b,...q].join(' ')).join('')
    assert.deepEqual(paths, [{ d, stroke: 2 }])
    assert.deepEqual(guides.handles, pieces.flatMap(([p,a,b,q]) => [[...p,...a],[...q,...b]]))
    assert.ok(html.includes('d="' + d + '"'))
  }
})

// Evaluate in the Bernstein basis independently of the subdivision construction.
function at([p,a,b,q], t) {
  const u = 1 - t
  return p.map((x,i) => u**3*x + 3*u*u*t*a[i] + 3*u*t*t*b[i] + t**3*q[i])
}

function deviation(original, [left,right], s) {
  return Math.max(...Array.from({ length: 101 }, (_, i) => {
    const t = i / 100
    const point = t <= s ? at(left, t/s) : at(right, (t-s)/(1-s))
    return Math.hypot(...at(original, t).map((x,j) => x - point[j]))
  }))
}

test('the crown and an off-centre split preserve the outline until one handle moves', () => {
  const [source] = segments('split-before')
  assert.deepEqual(splitCubic(source, 0.5), segments('split-after'))
  for (const s of [0, 1]) assert.throws(() => splitCubic(source, s), RangeError)
  for (const s of [0.5, 0.27]) {
    const pieces = splitCubic(source, s)
    assert.ok(deviation(source, pieces, s) < 1e-12)
    pieces[0][2][0] += 1
    assert.ok(deviation(source, pieces, s) > 0.44)
  }
})

test('one control changes signed curvature while both tangents stay rightward after whole-unit export', () => {
  const [left, right] = segments('join-before')
  const [fixed, trial] = segments('join-after')
  assert.deepEqual(fixed, left)
  assert.deepEqual(right, [[16,12],[19,12],[26,16],[28,24]])
  assert.deepEqual(trial, [left[3],[22,12],right[2],right[3]])
  for (const [piece, side, curvature] of [[left,'end',2/27],[right,'start',8/27],[trial,'start',2/27]]) {
    const rounded = piece.map(point => point.map(Math.round))
    assert.deepEqual(rounded, piece)
    assert.deepEqual(endpoint(rounded, side), { direction: [1,0], curvature })
  }
  assert.equal(endpoint([...trial].reverse(), 'end').curvature, -2/27)
})

test('a broken tangent needs attention only when the join was meant to be smooth', () => {
  const [left, right] = segments('join-before')
  const broken = [right[0],[19,13], ...right.slice(2)]
  const corner = [right[0],[16,15], ...right.slice(2)]
  const incoming = endpoint(left, 'end').direction
  assert.notDeepEqual(endpoint(broken, 'start').direction, incoming)
  // A deliberate quarter turn must survive subdivision on the outgoing side.
  const [first] = splitCubic(corner, 0.5)
  assert.deepEqual(first[0], left[3])
  assert.deepEqual(incoming, [1,0])
  assert.deepEqual(endpoint(first, 'start').direction, [0,1])
  assert.equal(endpoint([right[0],right[0], ...right.slice(2)], 'start'), null)
})

test('shoulder tension survives scaling and leaves unequal ratios intact', () => {
  for (const [id, endLength, endRatio] of [['shoulder-a',8,1/3],['shoulder-b',12,1/2]]) {
    const [piece] = segments(id)
    for (const k of [1, 0.5]) {
      const scaled = piece.map(point => point.map(x => x*k))
      const before = structuredClone(scaled)
      assert.deepEqual(tension(scaled), {
        intersection: [4*k,8*k], lengths: [8*k,endLength*k], ratios: [1/2,endRatio]
      })
      assert.deepEqual(scaled, before)
    }
  }
})

test('parallel lines, collapsed handles and intersections at either anchor have no ratios', () => {
  for (const piece of [
    [[0,0],[1,0],[1,1],[2,1]],
    [[0,0],[0,0],[1,1],[2,1]],
    [[0,0],[0,1],[1,0],[2,0]]
  ]) {
    assert.equal(tension(piece), null)
    assert.equal(tension([...piece].reverse()), null)
  }
})
