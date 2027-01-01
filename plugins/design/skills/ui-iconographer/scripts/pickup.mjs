import './node-version.mjs';
import {driftTrial} from './icon-drift.mjs'
import {axisTrial} from './icon-axes.mjs'
import {releaseTrial} from './icon-lifecycle.mjs'
import {wheelTrial} from './icon-parts.mjs'
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs'
import {prepare,propose,review} from './icon-exchange.mjs'
import {measureIcon} from './icon-geometry.mjs'
import {compose,policy} from './icon-modifiers.mjs'
import {proof,modifierProof} from './pickup-proof.mjs'

const read = name => readFileSync(new URL('../references/examples/'+name,import.meta.url),'utf8')
const brief = prepare(JSON.parse(read('transport.json')),'electric pickup')
const reply = JSON.parse(read('pickup-reply.json'))
const rows = propose(brief,reply)
const out = process.argv[2]
if (!out) throw Error('Give a new output directory outside the skill')
const files = new Map()
const icons = [], measurements = [], treatments = []
for (const row of rows) {
  const {size,before,after,rejected} = row
  const baseline = {current:brief.references.find(r=>r.id==='pickup').svg,history:[]}
  const decide = (state,choice) => review(state,brief,reply,size,choice)
  const selected = decide(baseline,'accept')
  if (decide(baseline,'reject')!==baseline || selected.current!==after.svg ||
      decide(selected,'reverse').current!==baseline.current) throw Error('Selection failed')
  files.set('rejected/window-'+size+'.svg',rejected.svg)
  for (const [stage,art] of Object.entries({before,after})) {
    const id = stage+'-'+size
    files.set(id+'.svg',art.svg)
    const drawing = {id,size,paths:art.paths}
    icons.push(drawing)
    for (const deviceScale of [1,2]) {
      const report = measureIcon({...drawing,family:'Transit study',revision:stage,
        name:'pickup-'+size,state:'charging',style:'outline',role:'vehicle',construction:'wheel'},
        {cssSize:size,deviceScale,symmetry:'intentional',
          probes:[{id:'cab',from:[9,9],to:[size===16?12.5:13,9]}]})
      if (Math.abs(report.vector.gaps.cab-art.gap)>report.target.tolerance ||
          !Number.isFinite(report.vector.gaps.cab)) throw Error('Clearance mismatch')
      measurements.push(report)
    }
  }
  for (const rtl of [false,true]) for (const id of Object.keys(policy.priority)) {
    const {svg,plan} = compose(after,[id],{size,rtl})
    if (!svg) throw Error('Modifier needs review')
    const name = id+'-'+size+(rtl?'-rtl':'-ltr')
    files.set('modifiers/'+name+'.svg',svg)
    treatments.push({name,plan,svg,rtl,size})
  }
}
const change = wheelTrial()
files.set('migration-study.json',releaseTrial(rows.find(row=>row.size===32).after.svg,change.affected.filter(r=>r.id==='pickup')))
files.set('axis-study.json',axisTrial())
files.set('wheel-impact.json',change)
const wheelProof = ['before','after'].map(stage=>{
  const circles = change[stage].map(({cx,cy,r,stroke})=>
    `<circle cx="${cx}" cy="${cy}" r="${r}" stroke-width="${stroke}"/>`).join('')
  return `<p>${stage} <svg viewBox="0 0 32 32" width="32" height="32" fill="none" stroke="currentColor">${circles}</svg></p>`
})
files.set('wheels.html','<!doctype html><title>Wheel revision</title><h1>Wheel revision</h1>'+wheelProof.join(''))
files.set('brief.json',brief)
files.set('review.json',rows)
files.set('measurements.json',measurements)
files.set('drift.json',rows.map(({size})=>{
  const [before,after]=measurements.filter(r=>r.target.cssSize===size && r.target.deviceScale===1)
  return driftTrial(before,after)
}))
files.set('placements.json',treatments.map(({name,plan})=>({name,plan})))
files.set('proof.html',proof(rows,read('pickup.svg'),brief.references))
files.set('catalogue.json',{title:'Pickup study',icons})
files.set('modifiers.html',modifierProof(treatments))
// Never overwrite previous work. Only open the directory after all checks.
mkdirSync(out)
for (const dir of ['rejected','modifiers']) mkdirSync(out+'/'+dir)
for (const [name,data] of files) writeFileSync(out+'/'+name,
  typeof data==='string'?data:JSON.stringify(data,null,2)+'\n',{flag:'wx'})
