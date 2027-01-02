import {referencesFor} from './icon-lookup.mjs'
import {draw, neighbours} from './pickup-art.mjs'
import {resolve} from './icon-rules.mjs'
export function prepare(family, intent, revision='pickup-1') {
  if (intent !== 'electric pickup') return {question:'Should this show an open pickup bed or an enclosed cargo van?'}
  const slots = [16,32].map(size => {
    const resolution = resolve(family,{icon:'pickup',state:'charging',style:'outline',role:'vehicle',master:'pickup-'+size,size})
    const {values,diagnostics} = resolution
    if (diagnostics.length || !['stroke','wheelRadius','minGap'].every(k => Number.isFinite(values[k])))
      throw Error('Unresolved family constraints')
    if (values.box?.join()!=='32,32' || values.origin?.join()!=='0,0' ||
        values.cap!=='round' || values.join!=='round' || values.stroke!==2)
      throw Error('Unsupported pickup construction')
    if (values.wheelRadius !== 3) throw Error('Wheel revision 1 requires radius 3')
    const before = draw({...values,size,cab:'before'})
    return {size,resolution,before,related:referencesFor(family.revision,size)}
  })
  const matched=new Set(slots.flatMap(({related})=>Object.values(related).flat().map(r=>r.id)))
  return {intent,sourceRevision:revision,familyRevision:family.revision,
    cues:['open bed','short hood','sloping windshield'],
    failure:'Losing an identity cue, moving the wheels or crowding the bolt requires revision.',
    locked:Object.keys(slots[0].before.parts).filter(k => k !== 'cab'),
    references:neighbours.filter(n=>matched.has(n.id)),slots}
}
export function propose(brief, reply) {
  const fields = 'familyRevision operation part pending reason rules sourceRevision value'
  if (!reply || Object.keys(reply).sort().join(' ') !== fields ||
      typeof reply.reason !== 'string' || !reply.reason.trim() ||
      JSON.stringify(reply.pending) !== '["recognition","consumer"]')
    throw Error('Incomplete or malformed reply')
  if (brief.familyRevision !== reply.familyRevision || brief.sourceRevision !== reply.sourceRevision)
    throw Error('Stale revision')
  if (reply.operation !== 'replace' || reply.part !== 'cab' || reply.value !== 'after')
    throw Error('Locked or unsupported edit')
  const ids = new Set(brief.slots.flatMap(s => s.resolution.trace.filter(t=>t.outcome==='applied').map(t=>t.id)))
  if (!Array.isArray(reply.rules) || new Set(reply.rules).size !== ids.size ||
      reply.rules.length !== ids.size || reply.rules.some(id=>!ids.has(id))) throw Error('Rule mismatch')
  return brief.slots.map(({size,before,resolution:{values}})=>{
    const after = draw({...values,size,cab:reply.value})
    if (brief.locked.some(id=>before.parts[id]!==after.parts[id])) throw Error('Locked geometry changed')
    return {size,before,after,minimum:values.minGap,
      rejected:draw({...values,size,cab:reply.value,window:true}),
      decision:{initial:before.gap<values.minGap?'revise':'review',
        candidate:after.gap<values.minGap?'revise':'pending',
        unresolved:[...reply.pending],window:'reject',reason:'The extra line crowds the cab at small sizes.'}}
  })
}
// Reconstruct from the trusted brief so arbitrary SVG cannot be selected.
export function review(previous, brief, reply, size, choice) {
  const row=propose(brief,reply).find(r=>r.size===size)
  if (!row) throw Error('Unknown master')
  if (choice==='reverse' && previous.history.length)
    return {current:previous.history.at(-1),history:previous.history.slice(0,-1)}
  if (['reject','revise'].includes(choice)) return previous
  if (choice!=='accept' || row.after.gap < row.minimum) throw Error('Invalid drawing selection')
  return {current:row.after.svg,history:[...previous.history,previous.current]}
}
