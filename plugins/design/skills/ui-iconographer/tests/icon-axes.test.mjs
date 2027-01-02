import { test } from 'node:test'
import assert from 'node:assert/strict'
import { capabilities, compatible, resolveVariant, renderVariant, axisTrial } from '../scripts/icon-axes.mjs'

const request = (id, options) => resolveVariant(capabilities,id,options)

test('the weight and grade corners, quartiles and midpoint retain advance, anchors and open counter', () => {
  for (const size of [12,48]) for (const weight of [2,3]) for (const grade of [0,.25,.5,.75,1]) {
    const r = request('frame',{weight,grade,size})
    assert.equal(r.kind, grade === 0 || grade === 1 ? 'named' : 'interpolation')
    assert.equal(r.advance,32)
    assert.deepEqual(r.anchor,[16,16])
    const inset = 4+weight+grade
    assert.equal(r.opening,32-2*inset)
    assert.ok(r.opening >= 16)
    assert.equal(r.paths[0].d, 'M4 4L28 4L28 28L4 28Z' +
      'M'+inset+' '+inset+'L'+inset+' '+(32-inset)+'L'+(32-inset)+' '+(32-inset)+'L'+(32-inset)+' '+inset+'Z')
  }
})

test('no point repair for a missing contour, shifted start, reversed order or changed landmark', () => {
  for (const change of [
    m => m.pop(), m => m.reverse(), m => m[0].nodes.pop(),
    m => { const n = m[1].nodes; n.push(n.shift()); n.forEach((p,i) => p.op = i ? 'L' : 'M') },
    m => m[1].nodes.slice(1).reverse().forEach(({xy},i) => {m[1].nodes[i+1].xy = xy}),
    m => {m[1].nodes[2].op = 'C'}, m => {delete m[0].nodes[0].role},
    m => {m[1].nodes[1].role = 'sill'}, m => {m[1].nodes[1].xy[0] += 1}
  ]) {
    const family = structuredClone(capabilities)
    change(family.icons.frame.masters[2][1])
    const original = structuredClone(family)
    assert.equal(resolveVariant(family,'frame',{grade:.5}).kind,'unsupported')
    assert.deepEqual(family,original)
  }
  for (const change of [{advance:31},{anchor:[15,16]},{minOpening:24}]) {
    const family = structuredClone(capabilities)
    Object.assign(family.icons.frame,change)
    assert.equal(resolveVariant(family,'frame',{grade:.5}).kind,'unsupported')
  }
})

test('the pickup loses a window at a declared cut and falls back below 16 CSS px', () => {
  const [small,large] = capabilities.icons.pickup.drawings
  assert.equal(compatible(small.contours,large.contours), false)
  for (const size of [12,15.99,16,23.99,24,24.01,48]) {
    const r = request('pickup',{size})
    assert.equal(r.kind,size < 16 ? 'fallback' : 'named')
    assert.equal(r.name,size < 24 ? 'compact' : 'window')
    assert.equal(r.paths.length,size < 24 ? 3 : 4)
  }
  assert.equal(request('pickup',{grade:.5}).kind,'unsupported')
})

test('discrete options, static legacy paths and excluded combinations are explicit', () => {
  const plain = request('frame',{})
  assert.deepEqual(request('frame',{reducedMotion:true}),plain)
  assert.equal(request('frame',{fill:'solid'}).paths[0].d,'M4 4L28 4L28 28L4 28Z')
  for (const options of [{fill:'solid',grade:.5},{fill:0.5},{size:11},{size:49},{motion:'spin'},
    {grade:-1},{grade:1.1},{grade:NaN},{weight:2.5},{direction:'rtl'},{detail:1}]) {
    const result = request('frame',options)
    assert.equal(result.kind,'unsupported')
    assert.throws(() => renderVariant(result,1),/No export/)
  }
  const legacy = {icons:{mark:{paths:[{d:'M2 2L6 6'}],size:16}}}
  assert.deepEqual(resolveVariant(legacy,'mark').paths,legacy.icons.mark.paths)
  assert.equal(resolveVariant(legacy,'mark',{grade:1}).kind,'unsupported')
})

test('density doubles the export dimensions without reselecting the optical drawing', () => {
  const rows = axisTrial()
  assert.equal(rows.length,16)
  assert.deepEqual(JSON.parse(JSON.stringify(rows)),axisTrial())
  for (const {decision,exports:[one,two]} of rows) {
    assert.equal(one.name,decision.name)
    assert.equal(two.name,one.name)
    assert.equal(two.cssPx,one.cssPx)
    assert.equal(one.pixels,decision.size)
    assert.equal(two.pixels,2*decision.size)
    assert.equal(one.svg.replace('width="'+one.pixels+'" height="'+one.pixels+'"',
      'width="'+two.pixels+'" height="'+two.pixels+'"'),two.svg)
    for (const {d} of decision.paths) assert.ok(one.svg.includes('d="'+d+'"'))
  }
})

test('Fractional grades preserve symmetry between quartiles',()=>{
  for (const weight of [2,3]) for (let i=1;i<100;i++){
    const grade=i/100
    const sample=request('frame',{weight,grade})
    assert.equal(sample.kind,'interpolation')
    assert.ok(Math.abs(sample.opening-(32-2*(4+weight+grade)))<1e-12)
  }
})
