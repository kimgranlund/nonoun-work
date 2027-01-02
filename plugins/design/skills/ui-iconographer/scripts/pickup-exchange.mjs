import {referencesFor} from './icon-lookup.mjs'
import {draw, neighbours} from './pickup-art.mjs'
import {resolve} from './icon-rules.mjs'
export function pickupBrief(family, intent, revision='pickup-1') {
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
  return {format:'pickup', intent, pending:['recognition','consumer'],
    edits:[{operation:'replace',part:'cab',value:'after'}],sourceRevision:revision,familyRevision:family.revision,
    cues:['open bed','short hood','sloping windshield'],
    failure:'Losing an identity cue, moving the wheels or crowding the bolt requires revision.',
    locked:Object.keys(slots[0].before.parts).filter(k => k !== 'cab'),
    references:neighbours.filter(n=>matched.has(n.id)),slots}
}

export function pickupProposal(brief, reply) {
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
