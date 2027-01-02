import {geometry} from './icon-geometry-vector.mjs'
import {draw} from './pickup-art.mjs'

// Transit fixture. The vehicle faces right in either reading direction.
export const policy = {
  anchors:{start:[4.5,4.5],end:[27.5,4.5]}, protected:[[8,23,4],[24,23,4]],
  marks:{add:'M-3 0H3M0 -3V3',check:'M-3 0L-1 2L3 -2',warning:'M0 -3V0'},
  priority:{add:1,check:2,warning:3,disabled:4},
  prohibited:[['add','disabled']], limit:1, displacement:0,
  diameter:9, gap:1, slashAngle:45, paint:['base','modifier']
}
// Project onto the finite slash. Include the round cap and isolation gap.
const slash='M2 2L18 18'
function intersectsSlash([x,y,r],gap) {
  const nearest=Math.max(2,Math.min(18,(x+y)/2))
  return Math.hypot(x-nearest,y-nearest)<r+1+gap
}
// The last segment of each master cab is the windshield. Protect its
// entire round stroke, including the join at the roof and the hood end.
function hitsWindshield(size,[x,y],radius) {
  const cab=draw({size}).paths[1]
  const {shapes}=geometry({paths:[cab]},0.001)
  const [[a,b],[c,d]]=shapes[0].paths[0].slice(-2)
  const dx=c-a, dy=d-b
  const t=Math.max(0,Math.min(1,((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy)))
  return Math.hypot(x-a-t*dx,y-b-t*dy)<radius+cab.stroke/2
}

function validate(id,rules) {
  if (typeof id!=='string' || !/^[a-zA-Z][a-zA-Z0-9_-]*$/.test(id) || !Object.hasOwn(rules.priority,id))
    throw Error('Unknown modifier')
  if (!Number.isFinite(rules.priority[id])) throw Error('Invalid priority for '+id)
  if (id==='disabled') return
  const d=rules.marks?.[id]
  if (!Object.hasOwn(rules.marks??{},id) || typeof d!=='string' || !d.trim())
    throw Error('Missing drawing for '+id)
  // A two-unit round stroke must fit inside the five-unit template radius.
  const {shapes}=geometry({paths:[{d,stroke:2}]},0.001)
  if (shapes[0].paths.some(points=>points.some(([x,y])=>Math.hypot(x,y)>4)))
    throw Error('Oversize drawing for '+id)
}

export function placement(requests,{size,rtl=false,rules=policy}) {
  if (rules.limit!==1) throw Error('Only limit 1 is supported')
  if (rules.displacement!==0) throw Error('Only displacement 0 is supported')
  if (rules.slashAngle!==45) throw Error('Only slashAngle 45 is supported')
  if (!Array.isArray(rules.paint) || rules.paint.length!==2 ||
      rules.paint[0]!=='base' || rules.paint[1]!=='modifier') throw Error('Expected paint order base, modifier')
  if (!Number.isFinite(rules.gap) || rules.gap<0) throw Error('Invalid gap')
  if (!Number.isFinite(rules.diameter) || rules.diameter<=1) throw Error('Invalid diameter')
  if (!Array.isArray(requests)||!requests.length) throw Error('Unknown modifier')
  for (const id of requests) validate(id,rules)
  if (rules.prohibited.some(pair=>pair.every(id=>requests.includes(id)))) throw Error('Prohibited pair')
  const ordered=[...new Set(requests)].sort((a,b)=>rules.priority[b]-rules.priority[a])
  const [id,second]=ordered
  if (second && rules.priority[id]===rules.priority[second]) throw Error('Conflicting priorities')
  if (![16,32].includes(size)) return {fallback:'Request a dedicated drawing'}
  const anchor=id==='disabled'?'diagonal':rtl?'start':'end'
  const at=id==='disabled'?[10,10]:rules.anchors[anchor]
  const diameter=size===16?rules.diameter-1:rules.diameter
  const radius=diameter/2+rules.gap
  if (id==='disabled' && (rules.gap>1 || rules.protected.some(disk=>intersectsSlash(disk,rules.gap))))
    return {fallback:'Protected ink or box edge needs another drawing'}
  // Only the empty margin of the mask can extend beyond the box.
  if (!Array.isArray(at) || at.length!==2 || !Number.isFinite(at[0]) || !Number.isFinite(at[1])) throw Error('Invalid anchor')
  if (id!=='disabled' && (at.some(n=>n<diameter/2||n>32-diameter/2) ||
      hitsWindshield(size,at,radius) ||
      rules.protected.some(([x,y,r])=>Math.hypot(at[0]-x,at[1]-y)<r+radius)))
    return {fallback:'Protected ink or box edge needs another drawing'}
  return {id,anchor,at,diameter,gap:rules.gap,omitted:ordered.slice(1),
    reason:second?'Highest priority wins the single slot':'Single request'}
}

// Base parts are trusted output of the included drawing constructor.
export function compose(base,requests,options) {
  if (Array.isArray(requests) && !requests.length) return {svg:base.svg}
  const plan=placement(requests,options)
  if (plan.fallback) return plan
  const {size,rtl=false,rules=policy}=options
  const {id,at:[x,y],diameter,gap}=plan
  const key='cut-'+id+'-'+size+'-'+(rtl?'rtl':'ltr')
  const hole=id==='disabled'
    ? `<path d="${slash}" fill="none" stroke="black" stroke-width="${2+2*gap}"/>`
    : `<circle cx="${x}" cy="${y}" r="${diameter/2+gap}" fill="black" stroke="none"/>`
  const mask=`<defs><mask id="${key}" maskUnits="userSpaceOnUse" x="0" y="0" width="32" height="32"><rect width="32" height="32" fill="white" stroke="none"/>${hole}</mask></defs>`
  const dot=id==='warning'?'<circle cy="3" r="1" stroke="none" fill="currentColor"/>':''
  const mark=id==='disabled'?`<path d="${slash}"/>`:
    `<g transform="translate(${x} ${y}) scale(${diameter/10})"><path d="${rules.marks[id]}"/>${dot}</g>`
  const body=Object.entries(base.parts).filter(([name])=>name!=='charge').map(([,svg])=>svg).join('')
  const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${mask}<g mask="url(#${key})">${body}</g>${mark}</svg>`
  return {plan,svg}
}
