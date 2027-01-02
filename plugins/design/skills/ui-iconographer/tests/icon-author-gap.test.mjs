import test from 'node:test'
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {mkdtempSync,readFileSync,rmSync,writeFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {prepare,propose,review} from '../scripts/icon-exchange.mjs'

const root = new URL('../',import.meta.url)
const read = path => JSON.parse(readFileSync(path,'utf8'))
const family = () => read(new URL('references/examples/field-signs.json',root))
const reply = read(new URL('references/examples/field-reply.json',root))
const intent = 'overnight camping'

function author(t,source) {
  const dir = mkdtempSync(join(tmpdir(),'icon-gap-'))
  t.after(()=>rmSync(dir,{recursive:true,force:true}))
  const file = join(dir,'family.json'), output = join(dir,'review')
  writeFileSync(file,JSON.stringify(source))
  execFileSync(process.execPath,['scripts/author.mjs',file,intent,output,
    'references/examples/field-reply.json'],{cwd:root})
  return {rows:read(join(output,'review.json')),reports:read(join(output,'measurements.json'))}
}

test('Both masters keep the one-unit minimum before and after the edit at both densities',t=>{
  const {rows,reports} = author(t,family())
  assert.deepEqual(rows.map(r=>r.size),[18,24])
  assert.equal(reports.length,8)
  for (const row of rows) for (const stage of ['before','after']) {
    const gap = row[stage].minGap
    assert.equal(gap.status,'kept')
    assert.equal(gap.minimum,1)
    assert.ok(gap.value>=1)
    for (const scale of [1,2]) {
      const {vector,target,raster} = reports.find(r=>r.target.id===stage+'-'+row.size && r.target.deviceScale===scale)
      assert.equal(target.probes.length,2)
      assert.ok(Number.isFinite(raster.minGap))
      assert.equal(vector.minGap,Math.min(...Object.values(vector.gaps)))
      assert.equal(vector.minGap,gap.value)
    }
  }
})

test('The original wider crescent breaks the rule and cannot be accepted',t=>{
  const source = family()
  source.authoring.edits[0].paths.small='M18 2C11 2 16 12.5 22 5.5C19 6 17 4.5 18 2Z'
  const {rows:[small,regular]} = author(t,source)
  assert.equal(small.decision.candidate,'revise')
  const gap = small.after.minGap
  assert.equal(gap.status,'broken')
  assert.deepEqual(gap.parts,['poles','crescent'])
  assert.ok(gap.value>0.80 && gap.value<0.85)
  assert.equal(regular.after.minGap.status,'kept')
  assert.throws(()=>review({},prepare(source,intent),reply,18,'accept'),/Invalid drawing selection/)

  const probes = source.authoring.slots[0].probes
  probes.find(p=>p.id==='roof').from=[16,23]
  probes.reverse()
  const [partial] = propose(prepare(source,intent),reply)
  assert.equal(partial.after.minGap.status,'broken')
  assert.deepEqual(partial.after.minGap.parts,gap.parts)
  assert.equal(partial.after.minGap.value,gap.value)
  assert.match(partial.after.minGap.reason,/roof misses fly/)
  assert.equal(partial.before.minGap.status,'unmeasured')
  assert.equal(partial.decision.candidate,'revise')
})

test('One part leaves no measurable opening and no clearance claim',()=>{
  const source = family()
  source.authoring.locked=[]
  for (const slot of source.authoring.slots) {
    slot.parts = {crescent:slot.parts.crescent}
    delete slot.probes
  }
  const [row] = propose(prepare(source,intent),reply)
  assert.equal(row.after.minGap.status,'unmeasured')
  assert.equal(row.after.minGap.value,null)
  assert.match(row.after.minGap.reason,/no gap/i)
  assert.equal(row.decision.candidate,'revise')
})

test('A merged opening measures zero, with tolerance and enforcement from the applied rule',()=>{
  const source = family()
  const slot = source.authoring.slots[0]
  slot.parts = {left:'M5 3V18',right:'M9 3V18'}
  slot.probes = [{id:'opening',parts:['left','right'],from:[5,8],to:[6.5,8]}]
  Object.assign(source.authoring,{locked:['left'],slots:[slot],
    edits:[{operation:'replace',part:'right',value:'near',paths:{small:'M6.5 3V18'}}]})
  const rule = source.iconography.rules.minGap
  const run = ()=>propose(prepare(source,intent),{...reply,part:'right',value:'near'})[0]
  const row = run()
  assert.equal(row.after.minGap.value,0)
  assert.equal(row.after.minGap.status,'broken')
  assert.equal(row.before.minGap.status,'unmeasured')
  rule.tolerance=1
  assert.equal(run().after.minGap.status,'kept')
  rule.tolerance=0
  rule.enforcement='advisory'
  assert.equal(run().decision.candidate,'pending')
})
