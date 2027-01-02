import test from 'node:test'
import assert from 'node:assert/strict'
import {policy,placement,compose} from '../scripts/icon-modifiers.mjs'
import {draw} from '../scripts/pickup-art.mjs'

test('Treatments preserve fixed orientation and transparent isolation',()=>{
  for (const size of [16,32]) {
    const base=draw({size}), copy=structuredClone(base)
    for (const id of Object.keys(policy.priority)) {
      const [left,right]=[false,true].map(rtl=>compose(base,[id],{size,rtl}))
      assert.ok(left.svg.includes('mask="url(#'))
      assert.ok(!left.svg.split('</defs>')[1].includes('white'))
      assert.ok(left.svg.includes(base.parts.frontWheel))
      assert.ok(!left.svg.includes(base.parts.charge))
      if (id==='warning') assert.ok(left.svg.includes('cy="3"'))
      if (id==='disabled') assert.ok(right.svg.includes('M2 2L18 18'))
      else assert.equal(left.plan.at[0]+right.plan.at[0],32)
      assert.deepEqual(compose(base,[id],{size}),left)
    }
    assert.deepEqual(base,copy)
  }
})
test('Collision, prohibition, priority and missing master',()=>{
  const size=16
  assert.ok(placement(['disabled'],{size,rules:{...policy,protected:[[18,18,1]]}}).fallback)
  assert.ok(placement(['add'],{size,rules:{...policy,protected:[[26,6,2]]}}).fallback)
  assert.ok(placement(['check'],{size:10}).fallback)
  assert.throws(()=>placement(['disabled','add'],{size}),/Prohibited/)
  assert.throws(()=>placement(['check','add'],{size,rules:{...policy,priority:{check:1,add:1}}}),/Conflicting/)
  assert.equal(placement(['add','warning'],{size}).id,'warning')
})
