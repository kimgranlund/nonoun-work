import {resolve} from './icon-rules.mjs'
import {geometry} from './icon-geometry-vector.mjs'
import {escape, positive, requireValue as check} from './input.mjs'

const text = s => typeof s === 'string' && s.trim()
const name = s => text(s) && /^[A-Za-z][A-Za-z0-9_-]*$/.test(s)
const record = v => v && typeof v === 'object' && !Array.isArray(v)
const unique = (items,valid) => Array.isArray(items) && items.every(valid) && new Set(items).size===items.length

function render(size, parts, {box,origin,stroke,cap,join,grid}) {
  check(Array.isArray(box) && box.length===2 && box.every(positive) &&
    (grid===undefined || (positive(grid) && Math.max(...box)/grid<=128)) &&
    origin?.[0]===0 && origin[1]===0 && positive(stroke) && text(cap) && text(join), 'Unresolved path construction')
  check(box[0]===box[1], 'Authoring requires a square box for matching SVG and proof sizes')
  const paths = Object.entries(parts).map(([id,d])=>({id,d,stroke,cap,join}))
  check(paths.length && paths.every(p=>name(p.id) && text(p.d) && /^[Mm]/.test(p.d)), 'Expected named paths')
  geometry({box,paths},0.001)
  const ink = paths.map(({id,d})=>`  <path id="${id}" d="${escape(d)}"/>`).join('\n')
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 ${box.join(' ')}" fill="none" stroke="currentColor" stroke-width="${stroke}" stroke-linecap="${cap}" stroke-linejoin="${join}">\n${ink}\n</svg>\n`
  return {parts,paths,svg}
}

export function pathBrief(family,intent,revision) {
  const a = family.authoring
  check(a?.version===1 && text(a.intent) && text(a.question),'Expected a versioned intent and question')
  if (intent!==a.intent) return {question:a.question}
  const {icon,style,state,role,cues,failure,locked,pending,edits} = a
  check([family.family,family.revision,a.revision,icon,style,state,role,failure].every(text) &&
    unique(cues,text) && cues.length && unique(locked,name) && unique(pending,text) &&
    pending.includes('recognition') && pending.includes('consumer'),'Incomplete authoring context')
  check(revision===undefined || revision===a.revision,'Stale source revision')
  check(Array.isArray(a.slots) && a.slots.length && unique(a.slots.map(s=>s.size),positive) &&
    unique(a.slots.map(s=>s.master),name),'Invalid or duplicate size or master')
  const slots = a.slots.map(({size,master,parts})=>{
    check(record(parts) && locked.every(id=>Object.hasOwn(parts,id)),'Missing locked part')
    const resolution = resolve(family,{icon,style,state,role,size,master})
    check(!resolution.diagnostics.length,'Unresolved family constraints')
    return {size,master,resolution,before:render(size,parts,resolution.values)}
  })
  check(Array.isArray(edits) && edits.length,'Missing allowed edits')
  const seen = new Set()
  for (const edit of edits) {
    const {operation,part,value,paths} = edit
    check(Object.keys(edit).length===4,'Unexpected edit fields')
    const key = JSON.stringify([part,value])
    check(operation==='replace' && name(part) && name(value) && !locked.includes(part) &&
      !seen.has(key) && record(paths) && Object.keys(paths).length,'Invalid or locked edit')
    seen.add(key)
    for (const [master,d] of Object.entries(paths)) {
      const slot = slots.find(s=>s.master===master)
      check(slot && Object.hasOwn(slot.before.parts,part) && slot.before.parts[part]!==d,
        'Unknown master, missing part or unchanged edit')
      render(slot.size,{[part]:d},slot.resolution.values)
    }
  }
  const references = (a.references??[]).filter(r=>r.status==='approved' && r.revision===family.revision)
    .map(({id,reason,paths})=>{
      check(name(id) && text(reason) && Array.isArray(paths) && paths.length && paths.every(text),
        'Invalid reference')
      return {id,reason,paths}
    })
  return structuredClone({format:'paths',family:family.family,familyRevision:family.revision,
    sourceRevision:a.revision,icon,intent,cues,failure,locked,pending,edits,references,slots})
}

export function pathProposal(brief,edit,reply) {
  return brief.slots.map(({size,master,before,resolution})=>{
    const changed = Object.hasOwn(edit.paths,master)
    const after = changed ? render(size,{...before.parts,[edit.part]:edit.paths[master]},resolution.values) : before
    return {size,master,changed,before,after,decision:{candidate:changed?'pending':'unchanged',
      unresolved:reply.pending,reason:reply.reason}}
  })
}
