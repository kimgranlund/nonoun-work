import test from 'node:test'
import assert from 'node:assert/strict'
import {affected,flatten,library,wheel,wheels} from '../scripts/icon-parts.mjs'

const axle={...wheel,id:'axle',layers:wheels,anchors:{origin:[0,0]},box:[32,32]}
const use={id:'axle',revision:1,anchor:'origin',at:[0,0]}
const next=structuredClone(wheel)
next.revision=2
next.parameters.radius.value=3.5
const index=library([wheel,next,axle])
test('Preview three affected vehicles once each and preserve detached artwork',()=>{
  const detached=flatten(index,wheels).ink
  const drawings=['pickup','bus','van','local'].map((id,i)=>({id,master:16,state:'default',
    instances:[wheels,wheels,[use],[{detached}]][i]}))
  assert.deepEqual(affected(index,drawings,wheel).map(r=>[r.id,r.direct]),
    [['pickup',true],['bus',true],['van',false]])
  assert.deepEqual(flatten(index,[use]).ink,detached)
  assert.deepEqual(flatten(index,[wheels[0],{...wheels[1],revision:2}]).ink.map(r=>r.r),[3,3.5])
  assert.equal(flatten(index,[use]).ink[1].r,3)
})
test('Nested errors, cycles and parameter limits are fatal',()=>{
  for(const edit of [{anchor:'lost'},{revision:3},{parameters:{radius:9}},{scale:0}])
    assert.throws(()=>flatten(index,[{...wheels[0],...edit}]))
  assert.throws(()=>flatten(library([axle]),[use]),/revision/)
  assert.throws(()=>flatten(library([{...axle,layers:[use]}]),[use]),/cycle/)
})
test('A scaled arrowhead transforms its control points and paint',()=>{
  const arrow={...axle,id:'arrow',strokeMode:'scale',layers:[
    {commands:[['M',[0,0]],['Q',[3,1],[5,5]],['L',[0,10]]],stroke:1}]}
  assert.deepEqual(flatten(library([arrow]),[{...use,id:'arrow',scale:2,at:[1,2]}]).ink,
    [{d:'M1 2Q7 4 11 12L1 22',stroke:2}])
})
