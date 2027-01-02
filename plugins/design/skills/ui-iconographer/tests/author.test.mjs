import test from 'node:test'
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {existsSync,mkdtempSync,readFileSync,readdirSync,rmSync,writeFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {fileURLToPath} from 'node:url'
import {prepare,propose,review} from '../scripts/icon-exchange.mjs'

const root = fileURLToPath(new URL('../',import.meta.url))
const familyFile = join(root,'references/examples/field-signs.json')
const replyFile = join(root,'references/examples/field-reply.json')
const read = file => JSON.parse(readFileSync(file,'utf8'))
const family = read(familyFile), reply = read(replyFile)
const intent = 'overnight camping'

test('An unfamiliar intent gets the question for this family',()=>{
  assert.deepEqual(prepare(family,'tent'),{question:family.authoring.question})
  assert.throws(()=>prepare({...family,authoring:null},intent))
  assert.throws(()=>prepare(family,intent,'old'),/Stale/)
  const source = structuredClone(family)
  source.authoring.references[0].status='draft'
  source.authoring.references[1].revision='previous'
  source.authoring.references[2].privateNotes='omit'
  const brief = prepare(source,intent)
  assert.deepEqual(brief.references.map(r=>r.id),['pines'])
  assert.ok(!('privateNotes' in brief.references[0]))
})

test('Only the 18 px crescent changes. The other master remains locked',()=>{
  const brief = prepare(family,intent)
  const [small,regular] = propose(brief,reply)
  assert.equal(small.size,18)
  assert.equal(small.decision.candidate,'pending')
  assert.deepEqual(Object.keys(small.before.parts).filter(id=>small.before.parts[id]!==small.after.parts[id]),['crescent'])
  assert.equal(regular.size,24)
  assert.deepEqual(regular.after,regular.before)
  assert.equal(regular.decision.candidate,'unchanged')
  const start={current:small.before.svg,history:[]}
  assert.throws(()=>review(start,brief,reply,24,'accept'))
  const selected=review(start,brief,reply,18,'accept')
  assert.equal(selected.current,small.after.svg)
  assert.deepEqual(review(selected,brief,reply,18,'reverse'),start)
  assert.deepEqual(review(start,brief,reply,18,'reject'),start)
  assert.deepEqual(family,read(familyFile))
})

test('A different family can change a different part on two slots with its own policy',()=>{
  const other=structuredClone(family)
  other.family='Markers'
  const a=other.authoring
  Object.assign(a,{icon:'sign',intent:'trail',locked:['post'],references:[],
    slots:[20,30].map(size=>({size,master:'mark'+size,parts:{post:'M5 4V18',flag:'M5 4H17L14 8H5'}})),
    edits:[{operation:'replace',part:'flag',value:'short',paths:{mark20:'M5 4H12',mark30:'M5 4H15'}}]})
  const brief=prepare(other,'trail')
  assert.throws(()=>propose(brief,reply),/wrong target/)
  const rows=propose(brief,{...reply,family:other.family,icon:a.icon,part:'flag',value:'short'})
  assert.deepEqual(rows.map(r=>r.after.parts.flag),['M5 4H12','M5 4H15'])
  for (const r of rows) assert.equal(r.before.parts.post,r.after.parts.post)
})

test('Rectangular boxes would change scale between the proof and the square SVG',()=>{
  const source=structuredClone(family)
  source.iconography.tokens.box.value=[32,16]
  assert.throws(()=>prepare(source,intent),/square box/)
})

test('Malformed operations, stale inputs and pasted artwork fail atomically',()=>{
  const brief=prepare(family,intent)
  for(const change of [{family:'other'},{icon:'other'},{sourceRevision:'old'},{familyRevision:'old'},
    {part:'entrance'},{value:'missing'},{operation:'remove'},{rules:[]},{pending:[]},{svg:'<svg/>'}]){
    assert.throws(()=>propose(brief,{...reply,...change}))
  }
  for(const mutate of [
    a=>a.edits[0].privateNotes='omit',
    a=>a.edits[0].paths.small=' M0 0H1',
    a=>a.edits.push(a.edits[0]),
    a=>a.slots[0].size=24,
    a=>a.edits[0].paths.ghost='M0 0H1',
    a=>a.edits[0].paths.small='<script/>',
    a=>a.edits[0].part='fly',
    a=>delete a.slots[1].parts.poles,
    a=>a.edits[0].paths.small='M1 1L2'
  ]){
    const bad=structuredClone(family)
    mutate(bad.authoring)
    assert.throws(()=>prepare(bad,intent))
  }
  assert.deepEqual(brief,prepare(family,intent))
})

test('A fresh command run measures and proofs both sizes without a custom builder',t=>{
  const dir=mkdtempSync(join(tmpdir(),'field-'))
  t.after(()=>rmSync(dir,{force:true,recursive:true}))
  const run=(name,...args)=>execFileSync(process.execPath,['scripts/author.mjs',familyFile,intent,
    join(dir,name),...args],{cwd:root,stdio:'pipe'})
  run('brief')
  assert.deepEqual(readdirSync(join(dir,'brief')),['brief.json'])
  const bad=join(dir,'bad.json')
  writeFileSync(bad,JSON.stringify({...reply,part:'fly'}))
  assert.throws(()=>run('invalid',bad),/Locked/)
  assert.ok(!existsSync(join(dir,'invalid')))
  run('first',replyFile)
  run('second',replyFile)
  assert.throws(()=>run('first',replyFile),/EEXIST/)
  for (const file of readdirSync(join(dir,'first')))
    assert.deepEqual(readFileSync(join(dir,'first',file)),readFileSync(join(dir,'second',file)))
  const reports=read(join(dir,'first','measurements.json'))
  assert.equal(reports.length,8)
  for(const {target,vector,raster} of reports){
    assert.deepEqual(target.box,[24,24])
    assert.equal(raster.width,target.cssSize*target.deviceScale)
    assert.ok(raster.inkRatio>0)
    assert.ok(vector.strokes.every(s=>s===1.5))
  }
  const proof=execFileSync(process.execPath,['scripts/proof.mjs',join(dir,'first','catalogue.json')],{cwd:root,encoding:'utf8'})
  assert.match(proof,/stroke-linecap="square" stroke-linejoin="bevel"/)
})
