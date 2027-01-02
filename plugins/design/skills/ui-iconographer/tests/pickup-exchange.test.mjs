import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {prepare,propose,review} from '../scripts/icon-exchange.mjs'
const load=n=>JSON.parse(readFileSync(new URL(n,import.meta.url)))
const family=load('../references/examples/transport.json'), reply=load('../references/examples/pickup-reply.json')
const brief=prepare(family,'electric pickup')
test('Ambiguous intent and obsolete pins stop construction',()=>{
  assert.ok(prepare(family,'truck').question)
  const changed=structuredClone(family)
  changed.iconography.tokens.wheel.value=4
  assert.throws(()=>prepare(changed,'electric pickup'),/Wheel/)
})
test('Stale replies and invalid edits leave the brief unchanged',()=>{
  const original=structuredClone(brief)
  assert.throws(()=>propose(prepare({...family,revision:'r2'},brief.intent),reply),/Stale/)
  for (const edit of [{sourceRevision:'old'},{part:'rearWheel'},{operation:'append'},{value:'other'},
      {rules:['sample']},{reason:''},{pending:[]},{extra:1}])
    assert.throws(()=>propose(brief,{...reply,...edit}))
  assert.deepEqual(brief,original)
})
test('A drawing decision is reversible and preserves rejected detail separately',()=>{
  for(const row of propose(brief,reply)){
    assert.equal(row.decision.initial,'revise')
    assert.equal(row.decision.candidate,'pending')
    const state={current:row.before.svg,history:[]}
    for(const choice of ['reject','revise']) assert.deepEqual(review(state,brief,reply,row.size,choice),state)
    const selected=review(state,brief,reply,row.size,'accept')
    assert.ok(row.rejected.parts.window)
    assert.ok(!selected.current.includes(row.rejected.parts.window))
    assert.deepEqual(review(selected,brief,reply,row.size,'reverse'),state)
  }
  assert.deepEqual(family,load('../references/examples/transport.json'))
})
test('Review reconstructs the candidate and refuses injected SVG',()=>{
  const [row]=propose(brief,reply)
  const state={current:row.before.svg,history:[]}
  assert.throws(()=>review(state,brief,{...reply,after:row.rejected},16,'accept'))
  assert.throws(()=>review(state,brief,reply,24,'accept'))
  assert.equal(review(state,brief,reply,16,'accept').current,row.after.svg)
})
test('All active construction scopes participate in the brief',()=>{
  for (const scope of [{style:'outline'},{role:'vehicle'},{master:'pickup-16'}]){
    const changed=structuredClone(family)
    const rules=changed.iconography.rules
    rules.heavy={...rules.outline,ref:'wheel',scope}
    assert.throws(()=>prepare(changed,brief.intent),/Unsupported pickup construction/)
  }
})
