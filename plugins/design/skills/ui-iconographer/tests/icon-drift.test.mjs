import test from 'node:test'
import assert from 'node:assert/strict'
import { measureIcon } from '../scripts/icon-geometry.mjs'
import { reviewDrift,driftTrial } from '../scripts/icon-drift.mjs'

const box = {family:'Transit',role:'vehicle',style:'outline',state:'rest',name:'small',construction:'wheel'}
const wheel = {id:'wheel',revision:1}
function row(id,x=6,revision=1) {
  return {drawing:{...box,id,revision,paths:[{d:'M'+x+' 10H22L26 17H4Z',stroke:2}],
    circles:[{cx:10,cy:20,r:3,stroke:2}]},options:{cssSize:16,deviceScale:2},dependencies:[wheel]}
}
const decision = (from,to,kind) => ({from,to,kind,fromRevision:1,toRevision:1,master:'small',state:'rest',
  cssSize:16,deviceScale:2,status:'approved',reason:'Documented vehicle relationship',review:'At wheel revision'})
const settings = {drift:0.001,near:0.1}
function catalogue() {
  const changed = row('cab',6.5,2)
  changed.baseline = {...row('cab'),status:'approved'}
  const mirror = row('mirror')
  mirror.drawing.paths[0].d='M26 10H10L6 17H28Z'
  mirror.drawing.circles[0].cx=22
  const solid = row('solid')
  solid.drawing.construction='solid'
  solid.drawing.paths=[{d:'M8 10H24V19H8Z'}]
  solid.drawing.circles=[]
  solid.dependencies=[]
  return [row('car'),row('copy'),changed,mirror,solid]
}

test('Exact source, subtle baseline change, neighbouring overlap and registered overlays', () => {
  const entries=catalogue(), original=structuredClone(entries)
  const relations=[decision('car','mirror','mirror')]
  const {review,stats}=reviewDrift(entries,{...settings,relations})
  assert.deepEqual(entries,original)
  assert.equal(stats.catalogue,5)
  assert.equal(stats.comparisons,7)
  assert.equal(review.findings[0].kind,'exact')
  assert.equal(review.findings[0].to.id,'copy')
  assert.equal(review.findings[0].changes.distance,0)
  const drift=review.findings.find(r => r.kind==='drift')
  assert.equal(drift.baseline,'approved')
  assert.equal(drift.from.revision,1)
  assert.equal(drift.to.revision,2)
  assert.ok(drift.changes.distance>0 && drift.changes.distance<settings.near)
  assert.match(drift.overlay,/<svg .*width="16"/)
  for (const paint of ['#263542','#bf4211','#008c91']) assert.ok(drift.overlay.includes(paint))
  assert.ok(review.findings.some(r => r.kind==='resemblance'))
  assert.equal(review.explained[0].decision.kind,'mirror')
  for (const id of ['mirror','solid']) assert.ok(!review.findings.some(r => [r.from.id,r.to.id].includes(id)))
  assert.deepEqual(reviewDrift(entries,{...settings,relations,limit:1}).review.findings,[review.findings[0]])
})

test('Approval is scoped to the original pair and must include a reason and trigger', () => {
  const entries=[row('a'),row('b')]
  for (const kind of ['alias','component','exception','acknowledged']) {
    const relation=decision('a','b',kind)
    const {review}=reviewDrift(entries,{relations:[relation]})
    assert.equal(review.total,0)
    assert.deepEqual(review.explained[0].decision,relation)
    assert.throws(() => reviewDrift(entries,{relations:[{...relation,review:''}]}),/trigger/)
    assert.equal(reviewDrift(entries,{relations:[{...relation,toRevision:2}]}).review.total,1)
  }
  entries[1].drawing.state='disabled'
  assert.equal(reviewDrift(entries).stats.comparisons,0)
  const variant=row('a')
  variant.drawing.state='disabled'
  assert.deepEqual(reviewDrift([entries[0],variant]).review.stateVariants[0].states,['rest','disabled'])
  entries[1].drawing.state='rest'
  entries[1].options.pixelOrigin=[0.5,0]
  assert.equal(reviewDrift(entries).stats.comparisons,0)
  delete entries[1].drawing.role
  assert.ok(reviewDrift(entries).review.missing.some(r => r.reason.includes('Incomplete')))
  entries[0].baseline=row('a')
  assert.throws(() => reviewDrift(entries),/approved baseline/)
})

test('A single edit and a shared wheel revision invalidate only dependent measurements and pairs', t => {
  const entries=catalogue(), cache=new Map()
  const run = () => reviewDrift(entries,{...settings,cache})
  const cold=run()
  const warm=run()
  assert.deepEqual(warm.review,cold.review)
  assert.equal(warm.stats.rendered,0)
  assert.equal(warm.stats.recomputed,0)
  entries[1]=row('copy',6.25,2)
  const one=run()
  assert.equal(one.stats.rendered,1)
  assert.equal(one.stats.recomputed,3)
  assert.deepEqual(one.review,reviewDrift(entries,settings).review)
  for (const entry of entries.filter(e => e.dependencies.length)) {
    entry.dependencies=[{...wheel,revision:2}]
    entry.drawing.circles[0].r=3.25
  }
  const shared=run(), clean=reviewDrift(entries,settings)
  assert.equal(shared.stats.rendered,4)
  assert.deepEqual(shared.stats.invalidated.map(r => r.id),['car','copy','cab','mirror'])
  assert.equal(clean.stats.rendered,6)
  assert.deepEqual(shared.review,clean.review)
  for (const {stats} of [cold,warm,one,shared,clean]) t.diagnostic(JSON.stringify(stats))
})

test('The portable trial keeps its proposal source separate from approval and run timing', () => {
  const measure = entry => measureIcon(entry.drawing,entry.options)
  const a=measure(row('before-16')), b=measure(row('after-16',7))
  const result=driftTrial(a,b)
  assert.equal(result.findings[0].baseline,'proposal source')
  assert.deepEqual(JSON.parse(JSON.stringify(result)),driftTrial(a,b))
  assert.ok(!JSON.stringify(result).includes('runtimeMs'))
})

test('A lookup shortlist limits comparisons without hiding copies or baseline drift',()=>{
  const entries=catalogue()
  const options={...settings,neighbours:[['cab','car'],['car','cab']]}
  const {review,stats}=reviewDrift(entries,options)
  assert.equal(stats.comparisons,3)
  assert.deepEqual(review.findings.map(f=>f.kind).sort(),['drift','exact','resemblance'])
  assert.throws(()=>reviewDrift([entries[0],entries[0]],options),/Duplicate drawing/)
})
