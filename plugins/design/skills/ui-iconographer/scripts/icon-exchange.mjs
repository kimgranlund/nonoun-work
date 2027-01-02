import {isDeepStrictEqual} from 'node:util'
import {pickupBrief, pickupProposal} from './pickup-exchange.mjs'
import {pathBrief, pathProposal} from './icon-paths.mjs'
import {measureIcon} from './icon-geometry.mjs'
import {geometry, slice} from './icon-geometry-vector.mjs'

export function prepare(family, intent, revision) {
  if (family.authoring !== undefined) {
    const brief = pathBrief(family, intent, revision)
    if (brief.question) return brief
    const {slots,state,role,style} = family.authoring
    for (const [i,slot] of brief.slots.entries()) {
      const {probes=[]} = slots[i]
      if (!Array.isArray(probes)) throw Error('Expected gap probes')
      slot.probes = probes.map(({id,parts,from,to})=>{
        if (!Array.isArray(parts) || parts.length!==2 || parts[0]===parts[1] ||
            !parts.every(part=>typeof part==='string' && Object.hasOwn(slot.before.parts,part)))
          throw Error('Expected two distinct parts for gap probe ' + id)
        return structuredClone({id,parts,from,to})
      })
    }
    return {...brief,state,role,style}
  }
  if (family.exchange === 'pickup') return pickupBrief(family, intent, revision)
  throw Error('Supply an authoring record or set "exchange": "pickup" for the pickup study')
}

// A probe must still land on its named parts after an edit. Another path
// covering a missed endpoint could otherwise make the union look measurable.
function gapResult({target,vector}, paths, rule) {
  const {id,unit,value:minimum,tolerance=0,enforcement} = rule
  const result = {id,unit,minimum,tolerance,enforcement,value:null,status:'unmeasured'}
  if (!target.probes.length) return {...result,reason:'No gap probes for this master.'}
  const reasons = []
  let smallest
  for (const {id,parts,from,to} of target.probes) {
    const axis = from[0]===to[0] ? 1 : 0
    const missed = [from,to].findIndex((point,i)=>{
      const path = paths.find(p=>p.id===parts[i])
      const {shapes} = geometry({paths:[path]},target.tolerance)
      return !slice(shapes,point[1-axis],axis).some(([a,b])=>a<=point[axis] && point[axis]<=b)
    })
    const value = vector.gaps[id]
    if (missed!==-1) reasons.push('Gap probe '+id+' misses '+parts[missed]+'.')
    else if (value===null) reasons.push('No single gap at probe '+id+'.')
    else if (!smallest || value<smallest.value) smallest = {parts,probe:id,value}
  }
  // A single measured breach is conclusive. A pass needs every probe.
  if (reasons.length) result.reason = reasons.join(' ')
  if (smallest && smallest.value < minimum-tolerance)
    return {...result,...smallest,status:'broken'}
  if (reasons.length) return result
  return {...result,...smallest,status:'kept'}
}

function measureRows(brief,rows) {
  const reports = []
  const {family,role,state,style,sourceRevision:revision} = brief
  for (const [i,row] of rows.entries()) {
    const {size,master,before,after} = row
    const {probes,resolution} = brief.slots[i]
    const rule = resolution.trace.find(t=>t.field==='minGap' && t.outcome==='applied')
    for (const [stage,art] of Object.entries({before,after})) {
      const drawing = {id:stage+'-'+size,name:master,size,box:resolution.values.box,
        paths:art.paths,family,role,state,style,revision,construction:'paths'}
      for (const deviceScale of [1,2]) {
        const report = measureIcon(drawing,{cssSize:size,deviceScale,probes})
        reports.push(report)
        if (rule && deviceScale===1) art.minGap = gapResult(report,art.paths,rule)
      }
    }
    if (row.changed && rule?.enforcement==='required' && after.minGap.status!=='kept')
      row.decision.candidate='revise'
  }
  return reports
}

export function propose(brief,reply) {
  return proposalWithReports(brief,reply).rows
}

// Only the reply crosses the trust boundary. Rebuild the brief from local sources.
export function proposalWithReports(brief, reply) {
  const fields = ['familyRevision','operation','part','pending','reason','rules','sourceRevision','value']
  if (!['pickup','paths'].includes(brief.format)) throw Error('Rebuild the brief from the local family')
  if (reply?.format !== brief.format) throw Error(`Expected "format": "${brief.format}" in the reply`)
  fields.push('format')
  if (reply.format === 'paths') fields.push('family','icon')
  if (!Array.isArray(brief.slots) || !reply || !isDeepStrictEqual(Object.keys(reply).sort(),fields.sort()) ||
      typeof reply.reason !== 'string' || !reply.reason.trim() ||
      !isDeepStrictEqual(reply.pending,brief.pending))
    throw Error('Incomplete or malformed reply')
  if (brief.familyRevision !== reply.familyRevision || brief.sourceRevision !== reply.sourceRevision ||
      brief.family !== reply.family || brief.icon !== reply.icon)
    throw Error('Stale revision or wrong target')
  const edit = brief.edits.find(e => e.operation === reply.operation &&
    e.part === reply.part && e.value === reply.value)
  if (!edit || brief.locked.includes(reply.part)) throw Error('Locked or unsupported edit')
  const ids = new Set(brief.slots.flatMap(s=>s.resolution.trace.filter(t=>t.outcome==='applied').map(t=>t.id)))
  if (!Array.isArray(reply.rules) || new Set(reply.rules).size !== ids.size ||
      reply.rules.length !== ids.size || reply.rules.some(id=>!ids.has(id))) throw Error('Rule mismatch')
  const rows = brief.format === 'paths' ? pathProposal(brief,edit,reply) : pickupProposal(brief,reply)
  const result = structuredClone(rows)
  const reports = brief.format==='paths' ? measureRows(brief,result) : []
  return {rows:result,reports}
}

// Reconstruct from the trusted brief so arbitrary SVG cannot be selected.
export function review(previous, brief, reply, size, choice) {
  const row=propose(brief,reply).find(r=>r.size===size)
  if (!row) throw Error('Unknown master')
  if (choice==='reverse' && previous.history.length)
    return {current:previous.history.at(-1),history:previous.history.slice(0,-1)}
  if (['reject','revise'].includes(choice)) return previous
  if (choice!=='accept' || row.changed===false || row.decision.candidate==='revise') throw Error('Invalid drawing selection')
  return {current:row.after.svg,history:[...previous.history,previous.current]}
}
