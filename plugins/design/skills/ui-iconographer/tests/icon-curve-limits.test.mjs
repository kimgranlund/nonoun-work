import test from 'node:test'
import assert from 'node:assert/strict'
import { splitCubic } from '../scripts/icon-curves.mjs'
import { geometry } from '../scripts/icon-geometry-vector.mjs'
import { reviewDrift } from '../scripts/icon-drift.mjs'

const outline = d => geometry({paths:[{d,stroke:1}]}, 0.0001).shapes[0].paths[0]

// In coordinates along the two semi-axes, a sector of the unit circle
// has signed area half its angle. Sum triangles from the known centre.
function checkSector(points, normalize, quarters, error) {
  let area = 0, previous
  for (const [x,y] of points) {
    const [u,v] = normalize(x-16,y-16)
    assert.ok(Math.abs(Math.hypot(u,v)-1) < error, 'off the ellipse at ' + [x,y])
    if (previous) area += (previous[0]*v-previous[1]*u)/2
    previous = [u,v]
  }
  assert.ok(Math.abs(area-quarters*Math.PI/4) < error*3, 'signed area ' + area)
}

for (const [large,sweep,quarters] of [[0,1,1],[0,0,-1],[1,1,3],[1,0,-3]]) {
  test(`circular arc with large=${large}, sweep=${sweep}`, () => {
    const end = quarters === 1 || quarters === -3 ? 21 : 11
    const points = outline(`M21 16A5 5 0 ${large} ${sweep} 16 ${end}`)
    checkSector(points, (x,y) => [x/5,y/5], quarters, 0.0001)
  })
}

test('native arcs reject unequal radii and a turned axis separately', () => {
  for (const params of ['10 5 0','10 10 30'])
    assert.throws(() => outline(`M24 22A${params} 1 0 13 20`), /circular arcs with zero rotation/)
})

test('cubic arcs of a rotated ellipse with radii 10 and 5', () => {
  // Quarter-circle handles of length k after mapping the axes to (8,6)
  // and (-3,4). The circular approximation has radial error below 0.00028.
  const k = 4*(Math.SQRT2-1)/3
  const axes = [[8,6],[-3,4],[-8,-6],[3,-4]]
  const point = ([x,y],[u,v]=[0,0]) => [16+x+k*u,16+y+k*v]
  const normalize = (x,y) => [(8*x+6*y)/100,(-3*x+4*y)/25]
  for (const quarters of [1,-1,3,-3]) {
    const order = quarters > 0 ? axes : [axes[0],axes[3],axes[2],axes[1]]
    let d = 'M'+point(order[0]).join(' ')
    for (let i=0; i<Math.abs(quarters); i++) {
      const a=order[i], b=order[i+1]
      const cubic = [point(a),point(a,b),point(b,a),point(b)]
      // An off-centre split must preserve the same outline.
      for (const piece of splitCubic(cubic,0.3)) d += 'C'+piece.slice(1).flat().join(' ')
    }
    checkSector(outline(d), normalize, quarters, 0.0003)
  }
})

// A 25 x 4 bar covers 100 pixels. Trim just the top row so the removed
// width is the percentage change, exact in binary even at the boundaries.
function bar(id, removed=0, revision=1) {
  return {drawing:{id,revision,family:'Meter',role:'level',style:'solid',construction:'bar',
    name:'small',state:'rest',paths:[{d:`M3 14H${28-removed}V15H28V18H3Z`}]},options:{cssSize:32}}
}

for (const [width,expected] of [[0.9375,false],[1,true],[1.0625,true]]) {
  test(`baseline drift at ${width}%`, () => {
    const entry = {...bar('level',width,2),baseline:{...bar('level'),status:'approved'}}
    const {review,stats} = reviewDrift([entry])
    assert.equal(stats.comparisons,1)
    assert.deepEqual(review.findings.map(f=>f.kind),expected ? ['drift'] : [])
  })
}

for (const [width,expected] of [[11.9375,true],[12,true],[12.0625,false]]) {
  test(`peer resemblance at ${width}%`, () => {
    const {review,stats} = reviewDrift([bar('level'),bar('other',width)])
    assert.equal(stats.comparisons,1)
    assert.deepEqual(review.findings.map(f=>f.kind),expected ? ['resemblance'] : [])
  })
}
