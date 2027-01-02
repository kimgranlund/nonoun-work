import {bicycle,transit} from './icon-lookup.mjs'

// Uniform scale about the named anchor, then translate. Resolve in paint order.
const pair = p => Array.isArray(p) && p.length === 2 && p.every(Number.isFinite)
const pin = ({id, revision}) => JSON.stringify([id, revision])
const counts = {M:1,L:1,Q:2,C:3,Z:0}

export function library(records) {
  const index = new Map()
  for (const record of records) {
    if (!record.id || !record.revision || index.has(pin(record)) ||
        !pair(record.box) || !record.box.every(n=>n>0) || !record.source)
      throw Error('Invalid or duplicate component')
    index.set(pin(record), record)
  }
  return index
}

export function flatten(index, instances) {
  const uses = new Map(), ink = []
  function visit(instance, parent, stack) {
    if (instance.detached && !stack.length) {
      ink.push(...structuredClone(instance.detached))
      return
    }
    const key = pin(instance), part = index.get(key)
    if (!part) throw Error('Missing component revision ' + key)
    if (stack.includes(key)) throw Error('Component cycle ' + key)
    const {at, anchor, scale=1, parameters={}} = instance
    const origin = part.anchors[anchor]
    if (!pair(origin) || !pair(at)) throw Error('Missing anchor or destination')
    if (!(scale>0 && Number.isFinite(scale)) || !['fixed','scale'].includes(part.strokeMode))
      throw Error('Invalid scale or stroke policy')
    const defs = part.parameters ?? {}
    if (Object.keys(parameters).some(k=>!Object.hasOwn(defs,k))) throw Error('Unknown parameter')
    const values = new Map()
    for (const [name,def] of Object.entries(defs)) {
      const value = Object.hasOwn(parameters,name) ? parameters[name] : def.value
      if (def.unit!=='source' || ![value,def.min,def.max].every(Number.isFinite) ||
          value<def.min || value>def.max) throw Error('Parameter outside range ' + name)
      values.set(name,value)
    }
    const point = p => {
      if (!pair(p)) throw Error('Invalid control')
      return parent.point(p.map((v,i)=>at[i]+scale*(v-origin[i])))
    }
    const factor = parent.factor*scale
    uses.set(key,Math.min(stack.length,uses.get(key)??Infinity))
    for (const layer of part.layers) {
      if (layer.id) visit(layer,{point,factor},[...stack,key])
      else {
        const stroke = layer.stroke*(part.strokeMode==='scale'?factor:1)
        if (!(Number.isFinite(stroke)&&stroke>0)) throw Error('Invalid stroke')
        if (layer.circle) {
          const [cx,cy]=point(layer.circle)
          const r = (values.get(layer.radius)??layer.radius)*factor
          if (!(Number.isFinite(r)&&r>0)) throw Error('Invalid radius')
          ink.push({cx,cy,r,stroke})
        } else {
          const d = layer.commands.map(([op,...points])=>{
            if (typeof op!=='string'||!Object.hasOwn(counts,op)||points.length!==counts[op])
              throw Error('Invalid path command')
            return op+points.flatMap(point).join(' ')
          }).join('')
          ink.push({d,stroke})
        }
      }
    }
  }
  for (const item of instances) visit(item,{point:p=>p,factor:1},[])
  return {ink,uses}
}

export function affected(index, drawings, change) {
  const results = new Map()
  for (const {id,master,state,instances} of drawings) {
    const depth = flatten(index,instances).uses.get(pin(change))
    const key = JSON.stringify([id,master,state])
    if (depth!==undefined && !results.get(key)?.direct)
      results.set(key,{id,master,state,direct:depth===0})
  }
  return [...results.values()]
}

export const wheel = {id:'wheel',revision:1,box:[8,8],source:'Original transit study',
  anchors:{centre:[4,4]},parameters:{radius:{value:3,min:2,max:4,unit:'source'}},
  strokeMode:'fixed',layers:[{circle:[4,4],radius:'radius',stroke:2}]}
export const wheels = [8,24].map(x=>({id:wheel.id,revision:wheel.revision,anchor:'centre',at:[x,23]}))

// Expand the catalogue's construction pins into the 32-unit study placements.
// Explicit instances already describe their own placements and detachments.
function studyDrawings(index) {
  return transit.drawings.map(({id,state,parts,instances})=>{
    const placed = instances ?? parts.flatMap(part=>{
      if (part.id!==wheel.id || part.at || part.detached) return part
      if (id==='bus' && part.revision===wheel.revision)
        return {id:'axle',revision:1,anchor:'origin',at:[0,0]}
      const pins = (id==='bicycle'?bicycle.wheels:wheels).map(item=>({...item,...part,revision:part.revision}))
      if (id==='van') return {detached:flatten(index,pins).ink}
      return pins
    })
    return {id,master:id+'-32',state:id==='pickup'?'charging':state,instances:structuredClone(placed)}
  })
}

// Propose a new default radius without touching stored instances.
export function wheelTrial(drawings, parts=[]) {
  const next=structuredClone(wheel)
  next.revision=2
  next.parameters.radius.value=3.5
  const assembly={id:'axle',revision:1,anchors:{origin:[0,0]},box:[32,32],
    source:wheel.source,strokeMode:'fixed',layers:wheels}
  const index=library([wheel,next,assembly,...parts])
  drawings ??= studyDrawings(index)
  const before=flatten(index,wheels).ink
  const proposed=wheels.map(item=>({...item,revision:2}))
  const after=flatten(index,proposed).ink
  return {before,after,drawings,proposed,affected:affected(index,drawings,wheel)}
}
