import test from 'node:test'
import assert from 'node:assert/strict'
import {flatten, library, wheel, wheels, wheelTrial} from '../scripts/icon-parts.mjs'
import {bicycle,transit} from '../scripts/icon-lookup.mjs'

const axle = {id:'tandem', revision:1, box:[32,32], source:wheel.source,
  anchors:{origin:[0,0]}, strokeMode:'fixed', layers:wheels}
const pin = {id:'tandem', revision:1, anchor:'origin', at:[0,0]}
const trailer = {id:'trailer', master:'small', state:'rest', instances:[pin]}

test('The study finds both bicycle wheels, the pickup and the nested bus once each', () => {
  const {drawings,affected} = wheelTrial()
  assert.deepEqual(affected.map(row=>[row.id,row.direct]).sort(),
    [['bicycle',true],['bus',false],['pickup',true]])
  assert.deepEqual(drawings.find(row=>row.id==='bicycle').instances,bicycle.wheels)
})

test('A new catalogue drawing enters the study and leaves when its pin changes', t => {
  const record = {...structuredClone(transit.drawings[0]),id:'coach'}
  transit.drawings.push(record)
  t.after(()=>transit.drawings.pop())
  const users = () => wheelTrial().affected.filter(row=>row.id==='coach')
  assert.deepEqual(users(),[{id:'coach',master:'coach-32',state:'rest',direct:true}])
  record.parts[0].revision = 2
  assert.deepEqual(users(),[])
  delete record.parts[0].revision
  assert.throws(users,/Missing component revision.*wheel/)
})

test('Adding a record finds its live masters and states through all paths', () => {
  const drawings = [
    trailer,
    {...trailer,state:'active',instances:[pin,...wheels]},
    {...trailer,master:'large',instances:wheels},
    {...trailer,master:'large'}
  ]
  assert.deepEqual(wheelTrial(drawings,[axle]).affected,[
    {id:'trailer',master:'small',state:'rest',direct:false},
    {id:'trailer',master:'small',state:'active',direct:true},
    {id:'trailer',master:'large',state:'rest',direct:true}
  ])
})

test('A detached copy and an upgraded pin leave only the old pin under review', () => {
  const ink = flatten(library([wheel]),wheels).ink
  const drawings = [
    {...trailer,instances:[{detached:ink}]},
    {...trailer,id:'new',instances:[{...wheels[0],revision:2}]},
    {...trailer,id:'old',instances:wheels}
  ]
  const original = structuredClone(drawings)
  const trial = wheelTrial(drawings)
  assert.deepEqual(trial.affected.map(row=>row.id),['old'])
  assert.deepEqual(drawings,original)
  assert.deepEqual(flatten(library([wheel]),trial.drawings[2].instances).ink,ink)
  assert.deepEqual(trial.after.map(ring=>ring.r),[3.5,3.5])
})

test('A cycle names the repeated part even after a live wheel', () => {
  assert.throws(()=>wheelTrial([trailer],[{...axle,layers:[...wheels,pin]}]),/cycle.*tandem/)
})

test('An absent nested revision names the missing part and revision', () => {
  const missing = {...wheels[0],id:'rim',revision:7}
  assert.throws(()=>wheelTrial([trailer],[{...axle,layers:[missing]}]),/Missing.*rim.*7/)
})
