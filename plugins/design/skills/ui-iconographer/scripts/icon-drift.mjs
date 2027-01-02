// Compare measurements in their original pixel registration. Never edit an icon.
import { createHash } from 'node:crypto'
import { measureIcon } from './icon-geometry.mjs'
import { requireValue as check } from './input.mjs'

const digest = data => createHash('sha256').update(JSON.stringify(data)).digest('hex')
const fields = ['family','role','style','construction','state','name','cssSize','deviceScale','origin',
  'pixelOrigin','box','renderer','samples','threshold','tolerance']
const group = target => Object.fromEntries(fields.map(k => [k,target[k]]))
const complete = t => fields.every(k => t[k]!=null && t[k]!=='')
const ref = ({target:t}) => ({id:t.id,revision:t.revision,master:t.name,geometry:t.geometry,
  measurement:digest(t)})
const same = (a,b) => JSON.stringify(a)===JSON.stringify(b)
const delta = (a,b) => a && b ? b.map((v,i) => v-a[i]) : null

function differences(a,b) {
  const {alpha,width,height} = a.raster
  check(width===b.raster.width && height===b.raster.height && alpha.length===b.raster.alpha.length,
    'Mismatched sample grids')
  let union=0, change=0
  for (let i=0; i<alpha.length; i++) {
    union+=Math.max(alpha[i],b.raster.alpha[i])
    change+=Math.abs(alpha[i]-b.raster.alpha[i])
  }
  const gap = Number.isFinite(a.vector.minGap) && Number.isFinite(b.vector.minGap) &&
    same(a.target.probes,b.target.probes) ? b.vector.minGap-a.vector.minGap : null
  return {distance:union ? change/union : null,sourceBounds:delta(a.vector.bounds,b.vector.bounds),
    cssCentroid:delta(a.raster.centroid,b.raster.centroid),sourceGap:gap,
    counters:b.raster.counterCount-a.raster.counterCount,
    strokes:[a.vector.strokes,b.vector.strokes]}
}

// Common, removed and added coverage use separate paths. Quantize only the preview.
function overlay(a,b) {
  const {width,height,alpha} = a.raster
  const paths = new Map()
  for (let i=0; i<alpha.length; i++) {
    const x=alpha[i], y=b.raster.alpha[i]
    for (const [color,value] of [['#263542',Math.min(x,y)],['#bf4211',x-y],['#008c91',y-x]]) {
      if (value<=0) continue
      const key = 'fill="'+color+'" fill-opacity="'+Math.ceil(16*value)/16+'"'
      paths.set(key,(paths.get(key)??'')+'M'+(i%width)+' '+Math.floor(i/width)+'h1v1h-1z')
    }
  }
  const side = a.target.cssSize
  return '<svg xmlns="http://www.w3.org/2000/svg" width="'+side+'" height="'+side+'" viewBox="0 0 '+
    width+' '+height+'">'+[...paths].map(([attr,d]) => '<path '+attr+' d="'+d+'"/>').join('')+'</svg>'
}

function decisionFor(relations,a,b) {
  const matches = relations.filter(r =>
    (r.from===a.id && r.to===b.id && r.fromRevision===a.revision && r.toRevision===b.revision ||
     r.from===b.id && r.to===a.id && r.fromRevision===b.revision && r.toRevision===a.revision) &&
    r.master===a.name && r.state===a.state && r.cssSize===a.cssSize && r.deviceScale===a.deviceScale)
  check(matches.length<=1,'Conflicting comparison decisions')
  const row=matches[0]
  if (!row) return null
  check(['alias','mirror','state','component','exception','acknowledged'].includes(row.kind) &&
    row.status==='approved' && [row.reason,row.review].every(v => typeof v==='string' && v.trim()),
    'Expected an approved relationship with a reason and review trigger')
  return structuredClone(row)
}

function reviewPairs(items, {cache=new Map(),relations=[],neighbours,limit=8,near=0.12,drift=0.01}, stats) {
  check(Number.isInteger(limit) && limit>=1 && limit<=100 &&
    [near,drift].every(n => Number.isFinite(n) && n>=0 && n<=1),'Invalid drift review limits')
  // Explicit shortlists are symmetric. Still compare every exact source and baseline.
  const adjacent = new Map()
  if (neighbours!==undefined) {
    check(Array.isArray(neighbours),'Expected an array of neighbour pairs')
    for (const edge of neighbours) {
      check(Array.isArray(edge) && edge.length===2 && edge.every(id=>typeof id==='string' && id),
        'Expected two neighbour IDs')
      for (const [a,b] of [edge,[edge[1],edge[0]]]) {
        if (!adjacent.has(a)) adjacent.set(a,new Set())
        adjacent.get(a).add(b)
      }
    }
  }
  const groups = new Map(), states=new Map(), candidates=[], explained=[], missing=[]
  function compare(left,right,baseline) {
    const a=left.report, b=right.report
    if (!same(group(a.target),group(b.target))) {
      missing.push({from:ref(a),to:ref(b),reason:'Different registration or group'})
      return
    }
    stats.comparisons++
    const key='pair/'+left.key+'/'+right.key
    if (!cache.has(key)) {
      cache.set(key,differences(a,b))
      stats.recomputed++
    }
    const changes = cache.get(key)
    const {distance,sourceGap}=changes
    const exact = a.target.geometry===b.target.geometry
    const pair = {from:ref(a),to:ref(b),group:group(a.target),baseline,changes}
    if (distance===null) {
      missing.push({...pair,reason:'No visible paint'})
      return
    }
    const kind = baseline ? 'drift' : exact ? 'exact' : 'resemblance'
    const decision=decisionFor(relations,a.target,b.target)
    if (decision) {
      explained.push({...pair,kind,decision})
      return
    }
    if (baseline ? exact || distance<drift : !exact && distance>near) return
    const priority = kind==='exact' ? 2 : baseline ? distance : 1-distance
    const limits = sourceGap===null ? ['No matched clearance probes'] : []
    if (!changes.cssCentroid) limits.push('Missing centroid')
    if (!exact && !distance) limits.push('Distinct sources below raster resolution')
    candidates.push({pair:{...pair,kind,priority,limits},a,b})
  }
  for (const item of items) {
    const t=item.report.target
    if (!complete(t)) {
      missing.push({to:ref(item.report),reason:'Incomplete comparison group'})
      continue
    }
    if (item.baseline) compare(item.baseline,item,item.baseline.status)
    else missing.push({to:ref(item.report),reason:'No approved baseline'})
    const stateKey=JSON.stringify([t.id,{...group(t),state:null}])
    if (!states.has(stateKey)) states.set(stateKey,new Set())
    states.get(stateKey).add(t.state)
    const key=JSON.stringify(group(t))
    if (!groups.has(key)) groups.set(key,{ids:new Map(),sources:new Map()})
    const {ids,sources}=groups.get(key)
    check(!ids.has(t.id),'Duplicate drawing ID in one registered group')
    if (!sources.has(t.geometry)) sources.set(t.geometry,[])
    const exact=sources.get(t.geometry)
    if (neighbours===undefined) {
      for (const peer of ids.values()) compare(peer,item,null)
    } else {
      const peers=new Set(exact)
      for (const id of adjacent.get(t.id)??[]) if (ids.has(id)) peers.add(ids.get(id))
      for (const peer of peers) compare(peer,item,null)
    }
    ids.set(t.id,item)
    exact.push(item)
  }
  candidates.sort((a,b) => b.pair.priority-a.pair.priority)
  const findings=candidates.slice(0,limit).map(({pair,a,b}) => ({...pair,overlay:overlay(a,b)}))
  const stateVariants = [...states].filter(([,set]) => set.size>1).map(([key,set]) => {
    const [id,registration]=JSON.parse(key)
    return {id,registration,states:[...set]}
  })
  return structuredClone({scope:neighbours===undefined?'all peers':'exact sources and listed neighbours',stateVariants,thresholds:{near,drift,limit},recognition:'Human review required',
    confidence:'Registered monochrome samples only. Small changes can fall below raster resolution.',
    total:candidates.length,findings,explained,missing})
}

// Each entry supplies its already resolved art and versioned transitive dependencies.
// Keep a Map across runs in one process. A new Map gives a clean run.
export function reviewDrift(entries,options={}) {
  const start = performance.now(), cache = options.cache ?? new Map()
  const stats = {catalogue:entries.length,rendered:0,comparisons:0,recomputed:0,invalidated:[]}
  function read({drawing,options:settings,dependencies=[]}) {
    const key=digest([drawing,settings,dependencies])
    if (!cache.has(key)) {
      cache.set(key,measureIcon(drawing,settings))
      stats.rendered++
      stats.invalidated.push({id:drawing.id,revision:drawing.revision,dependencies:structuredClone(dependencies)})
    }
    return {key,report:cache.get(key)}
  }
  const items=entries.map(entry => {
    const item=read(entry)
    if (entry.baseline) {
      check(entry.baseline.status==='approved' && entry.baseline.drawing.id===entry.drawing.id,
        'Expected approved baseline for the same icon')
      item.baseline={...read(entry.baseline),status:'approved'}
    }
    return item
  })
  const review=reviewPairs(items,{...options,cache},stats)
  return {review,stats:{...stats,runtimeMs:performance.now()-start}}
}

// This trial compares a sketch proposal to its starting point without granting approval.
export function driftTrial(before,after) {
  const baseline={report:before,key:'before',status:'proposal source'}
  return reviewPairs([{report:after,key:'after',baseline}],{drift:0.01,limit:1},
    {comparisons:0,recomputed:0})
}
