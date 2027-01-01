import test from 'node:test'
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {mkdtempSync,readdirSync,readFileSync,rmSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {fileURLToPath} from 'node:url'

test('The offline trial is deterministic and separates rejected art', t=>{
  const root=mkdtempSync(join(tmpdir(),'pickup-'))
  t.after(()=>rmSync(root,{recursive:true,force:true}))
  const cwd=fileURLToPath(new URL('../',import.meta.url))
  const run=name=>execFileSync(process.execPath,['scripts/pickup.mjs',join(root,name)],{cwd,stdio:'pipe'})
  run('one')
  run('two')
  assert.throws(()=>run('one'),/EEXIST/)
  const list=name=>readdirSync(join(root,name),{recursive:true,withFileTypes:true})
    .filter(e=>e.isFile()).map(e=>join(e.parentPath,e.name).slice(join(root,name).length+1)).sort()
  const read=(name,file)=>readFileSync(join(root,name,file),'utf8')
  const data=file=>JSON.parse(read('one',file))
  assert.deepEqual(list('one'),list('two'))
  for(const file of list('one')) assert.equal(read('one',file),read('two',file),file)
  const catalogue=data('catalogue.json')
  assert.deepEqual(catalogue.icons.map(i=>i.id),['before-16','after-16','before-32','after-32'])
  for(const row of data('review.json')){
    const detail=row.rejected.parts.window
    assert.ok(read('one','rejected/window-'+row.size+'.svg').includes(detail))
    assert.ok(!row.after.svg.includes(detail))
    assert.equal(row.decision.candidate,'pending')
    const overlay=execFileSync(process.execPath,['scripts/proof.mjs','--overlay',
      join(root,'one','catalogue.json'),'before-'+row.size,'after-'+row.size],{cwd,encoding:'utf8'})
    assert.ok(overlay.includes('<svg'))
  }
  const reports=data('measurements.json')
  assert.equal(reports.length,8)
  for (const report of reports) assert.equal(report.vector.gaps.cab,report.target.id.startsWith('before')?0.5:2)
  assert.ok(data('drift.json').every(r=>r.findings.length===1))
  assert.equal(data('migration-study.json').clean.ok,true)
  assert.ok(data('migration-study.json').clean.consumers.every(use=>use.fields.includes('component')))
  assert.equal(data('migration-study.json').blocked.ok,false)
  assert.equal(data('axis-study.json').length,16)
  assert.equal(data('placements.json').length,16)
  assert.equal(data('wheel-impact.json').affected.length,3)
  assert.ok(data('brief.json').slots.every(s=>s.related.confusion.some(r=>r.id==='van')))
})
