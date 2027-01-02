// Transit fixture. The vehicle faces right in either reading direction.
export const policy = {
  anchors:{start:[6,6],end:[26,6]}, protected:[[8,23,4],[24,23,4],[24,13,1]],
  priority:{add:1,check:2,warning:3,disabled:4},
  prohibited:[['add','disabled']], limit:1, displacement:0,
  diameter:10, gap:1, slashAngle:45, paint:['base','modifier']
}
// Project onto the finite slash. Include the round cap and isolation gap.
const slash='M2 2L18 18'
function intersectsSlash([x,y,r],gap) {
  const nearest=Math.max(2,Math.min(18,(x+y)/2))
  return Math.hypot(x-nearest,y-nearest)<r+1+gap
}
const marks = {
  add:'M-3 0H3M0 -3V3',
  check:'M-3 0L-1 2L3 -2',
  warning:'M0 -3V0'
}
export function placement(requests,{size,rtl=false,rules=policy}) {
  if (!Array.isArray(requests)||!requests.length||requests.some(id=>!Object.hasOwn(policy.priority,id)))
    throw Error('Unknown modifier')
  if (rules.prohibited.some(pair=>pair.every(id=>requests.includes(id)))) throw Error('Prohibited pair')
  const ordered=[...new Set(requests)].sort((a,b)=>rules.priority[b]-rules.priority[a])
  const [id,second]=ordered
  if (second && rules.priority[id]===rules.priority[second]) throw Error('Conflicting priorities')
  if (![16,32].includes(size)) return {fallback:'Request a dedicated drawing'}
  const anchor=id==='disabled'?'diagonal':rtl?'start':'end'
  const at=id==='disabled'?[10,10]:rules.anchors[anchor]
  const diameter=size===16?rules.diameter-2:rules.diameter
  const radius=diameter/2+rules.gap
  if (id==='disabled' && (rules.gap>1 || rules.protected.some(disk=>intersectsSlash(disk,rules.gap))))
    return {fallback:'Protected ink or box edge needs another drawing'}
  if (id!=='disabled' && (at.some(n=>n<radius||n>32-radius) ||
      rules.protected.some(([x,y,r])=>Math.hypot(at[0]-x,at[1]-y)<r+radius)))
    return {fallback:'Protected ink or box edge needs another drawing'}
  return {id,anchor,at,diameter,gap:rules.gap,omitted:ordered.slice(1),
    reason:second?'Highest priority wins the single slot':'Single request'}
}

// Base parts are trusted output of the included drawing constructor.
export function compose(base,requests,options) {
  const plan=placement(requests,options)
  if (plan.fallback) return plan
  const {size,rtl=false}=options
  const {id,at:[x,y],diameter,gap}=plan
  const key='cut-'+id+'-'+size+'-'+(rtl?'rtl':'ltr')
  const hole=id==='disabled'
    ? `<path d="${slash}" fill="none" stroke="black" stroke-width="${2+2*gap}"/>`
    : `<circle cx="${x}" cy="${y}" r="${diameter/2+gap}" fill="black" stroke="none"/>`
  const mask=`<defs><mask id="${key}" maskUnits="userSpaceOnUse" x="0" y="0" width="32" height="32"><rect width="32" height="32" fill="white" stroke="none"/>${hole}</mask></defs>`
  const dot=id==='warning'?'<circle cy="3" r="1" stroke="none" fill="currentColor"/>':''
  const mark=id==='disabled'?`<path d="${slash}"/>`:
    `<g transform="translate(${x} ${y}) scale(${diameter/10})"><path d="${marks[id]}"/>${dot}</g>`
  const body=Object.entries(base.parts).filter(([name])=>name!=='charge').map(([,svg])=>svg).join('')
  const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${mask}<g mask="url(#${key})">${body}</g>${mark}</svg>`
  return {plan,svg}
}
