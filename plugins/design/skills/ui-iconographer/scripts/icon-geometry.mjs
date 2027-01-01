import { createHash } from 'node:crypto'
import { positive, requireValue as check } from './input.mjs'
import { geometry, slice } from './icon-geometry-vector.mjs'

const pair = p => Array.isArray(p) && p.length === 2 && p.every(Number.isFinite)
const named = s => typeof s === 'string' && s.trim()

function measureGaps(probes, ranges) {
  const entries = []
  for (const {id,from,to,junction} of probes) {
    if (junction) continue
    const axis = from[0] === to[0] ? 1 : 0
    const a = Math.min(from[axis],to[axis]), b = Math.max(from[axis],to[axis])
    const spans = ranges(from[1-axis],axis).filter(([x,u]) => x<=b && u>=a)
    let gap = null
    if (spans.length && spans[0][0]<=a && spans.at(-1)[1]>=b) {
      if (spans.length===1) gap = 0
      if (spans.length===2) gap = spans[1][0]-spans[0][1]
    }
    entries.push([id,gap])
  }
  const values = entries.map(([,value]) => value)
  return {gaps:Object.fromEntries(entries),
    minGap:values.length && !values.includes(null) ? Math.min(...values) : null}
}

// Reflect each union of intervals and measure the fraction of unmatched paint.
// This samples the contours in source space independently of device resolution.
function symmetryError(shapes, bounds, symmetry) {
  if (!symmetry || symmetry==='intentional') return {status:symmetry ?? 'undeclared',deviation:null}
  const axis = symmetry.axis==='x' ? 0 : 1
  const start = bounds[1-axis], end = bounds[3-axis], sections = 128
  let total=0, matched=0
  for (let i=0; i<sections; i++) {
    const spans = slice(shapes,start+(i+0.5)*(end-start)/sections,axis)
    const reflected = spans.map(([a,b]) => [2*symmetry.at-b,2*symmetry.at-a]).reverse()
    let j=0
    for (const [a,b] of spans) {
      total+=b-a
      while (j<reflected.length && reflected[j][1]<=a) j++
      for (let k=j; k<reflected.length && reflected[k][0]<b; k++)
        matched+=Math.min(b,reflected[k][1])-Math.max(a,reflected[k][0])
    }
  }
  return {sections,status:total ? 'measured' : 'empty',deviation:total ? Math.max(0,1-matched/total) : null}
}

// Overlay exact horizontal intervals on each device pixel at several heights.
function sample(shapes, {scale,offset,cssSize,deviceScale,pixelOrigin,samples}) {
  const side = cssSize*deviceScale
  const [width,height] = pixelOrigin.map(p => Math.ceil(p+side))
  const alpha = Array(width*height).fill(0)
  for (let y=0; y<height; y++) for (let j=0; j<samples; j++) {
    const row = y+(j+0.5)/samples
    if (row<pixelOrigin[1] || row>=pixelOrigin[1]+side) continue
    for (const [x,u] of slice(shapes,(row-offset[1])/scale)) {
      const left = Math.max(pixelOrigin[0],offset[0]+x*scale)
      const right = Math.min(pixelOrigin[0]+side,offset[0]+u*scale)
      for (let i=Math.floor(left); i<right; i++) {
        const coverage = Math.min(i+1,right)-Math.max(i,left)
        if (coverage>0) alpha[y*width+i]+=coverage/samples
      }
    }
  }
  return {width,height,alpha:alpha.map(a => Math.min(1,a))}
}

function holes({width,height,alpha}, threshold) {
  const clear = alpha.map(a => a<threshold)
  const counters = []
  for (let i=0; i<clear.length; i++) {
    if (!clear[i]) continue
    const region = [i]
    clear[i] = false
    let exterior = false
    for (const p of region) {
      const x = p%width, y = Math.floor(p/width)
      if (!x || !y || x===width-1 || y===height-1) exterior = true
      for (const q of [p-width,p+width,x ? p-1 : -1,x<width-1 ? p+1 : -1]) {
        if (!clear[q]) continue
        clear[q] = false
        region.push(q)
      }
    }
    if (!exterior) counters.push(region.length)
  }
  return counters
}

function ink(shapes, target) {
  const {deviceScale:dpr,offset,scale,pixelOrigin,origin,threshold,probes,symmetry} = target
  const grid = sample(shapes,target)
  const {width,height,alpha} = grid
  const align = origin.map((n,i) => offset[i]+n*scale)
  const quadrantAir = [0,0,0,0]
  let weight=0, dx=0, dy=0, left=width, top=height, right=0, bottom=0
  let difference=0
  const axis = symmetry?.axis === 'x' ? 0 : 1
  const mirror = 2*(offset[axis]+symmetry?.at*scale)
  for (let i=0; i<alpha.length; i++) {
    const x=i%width, y=Math.floor(i/width), value=alpha[i]
    const u=x+0.5-align[0], v=y+0.5-align[1]
    const area = [x,y].reduce((a,n,j) => a*(Math.min(n+1,pixelOrigin[j]+target.cssSize*dpr)-Math.max(n,pixelOrigin[j])),1)
    quadrantAir[(u>=0 ? 1 : 0)+(v>=0 ? 2 : 0)] += Math.max(0,area-value)/(dpr*dpr)
    if (!value) continue
    weight+=value
    dx+=value*u
    dy+=value*v
    left=Math.min(left,x)
    top=Math.min(top,y)
    right=Math.max(right,x+1)
    bottom=Math.max(bottom,y+1)
    if (Number.isInteger(mirror)) {
      const mx = axis===0 ? mirror-x-1 : x, my = axis===1 ? mirror-y-1 : y
      const reflected = mx>=0 && my>=0 && mx<width && my<height ? alpha[my*width+mx] : 0
      difference+=Math.max(0,value-reflected)
    }
  }
  const bounds = weight ? [left,top,right,bottom].map((n,i) => (n-pixelOrigin[i%2])/dpr) : null
  const counters = holes(grid,threshold)
  const gaps = measureGaps(probes,(at,j) => {
    const k = Math.floor(at*scale+offset[1-j]), spans=[]
    if (k<0 || k>=(j ? width : height)) return spans
    let open=false
    for (let n=0; n<(j ? height : width); n++) {
      const painted=alpha[j ? n*width+k : k*width+n]>=threshold
      if (painted && !open) spans.push([(n-offset[j])/scale])
      if (painted) spans.at(-1)[1]=(n+1-offset[j])/scale
      open=painted
    }
    return spans
  })
  const css = n => n===null ? null : n*scale/dpr
  const status = !symmetry ? 'undeclared' : symmetry==='intentional' ? 'intentional' :
    !weight ? 'empty' : Number.isInteger(mirror) ? 'measured' : 'unaligned axis'
  return {...grid,unit:'css-px',bounds,footprint:weight ? [(right-left)/dpr,(bottom-top)/dpr] : null,
    inkRatio:weight/(target.cssSize*dpr)**2, centroid:weight ? [dx/weight/dpr,dy/weight/dpr] : null,
    quadrantAir,counters,counterCount:counters.length,minGap:css(gaps.minGap),
    gaps:Object.fromEntries(Object.entries(gaps.gaps).map(([k,v]) => [k,css(v)])),
    symmetry:{status,deviation:status==='measured' ? difference/weight : null}}
}

// The caller resolves the optical drawing by CSS size before varying device density.
export function measureIcon(drawing, {cssSize,deviceScale=1,pixelOrigin=[0,0],origin,
  probes=[],symmetry=null,samples=8,threshold=0.5,tolerance=0.001}) {
  const {id,revision,name='base',state='default',family,role,style,construction,box=[32,32]} = drawing
  check(named(id) && (named(revision) || Number.isFinite(revision)) && named(name) && named(state),
    'Expected drawing ID, revision, master and state')
  check(pair(box) && box.every(positive) && positive(cssSize) && positive(deviceScale) &&
    cssSize*deviceScale<=1024 && pair(pixelOrigin) && pixelOrigin.every(p => p>=0 && p<1), 'Invalid target')
  origin ??= box.map(n => n/2)
  check(pair(origin) && Number.isInteger(samples) && samples>=1 && samples<=64 && positive(threshold) &&
    threshold<=1 && positive(tolerance), 'Invalid sampling settings')
  check(symmetry===null || symmetry==='intentional' || (['x','y'].includes(symmetry?.axis) && Number.isFinite(symmetry.at)),
    'Expected a symmetry axis or intentional asymmetry')
  const ids=new Set()
  for (const {id,from,to,junction=false} of probes) {
    check(named(id) && !ids.has(id) && typeof junction==='boolean' && pair(from) && pair(to) &&
      ((from[0]===to[0]) !== (from[1]===to[1])), 'Expected a unique axis-aligned gap probe')
    ids.add(id)
  }
  const scale = cssSize*deviceScale/Math.max(...box)
  check(positive(scale), 'Invalid device scale')
  const offset = box.map((n,j) => pixelOrigin[j]+(cssSize*deviceScale-n*scale)/2)
  const target = structuredClone({id,revision,name,state,family,role,style,construction,box,cssSize,deviceScale,
    origin,pixelOrigin,scale,offset,renderer:'scanline-v1',samples,threshold,tolerance,probes,symmetry})
  for (const key of ['transform','transforms','mask','clipPath','filter','opacity','fill','stroke','svg','drawings'])
    check(drawing[key]===undefined, 'Unsupported or unresolved drawing attribute ' + key)
  const paths = drawing.paths?.map(path => {
    if (path.nativeStroke===undefined) return path
    check(positive(path.nativeStroke) && positive(path.stroke) && positive(drawing.size), 'Invalid native stroke')
    return cssSize===drawing.size ? {...path,stroke:path.nativeStroke} : path
  })
  const {shapes,report} = geometry({...drawing,paths},tolerance)
  // Record exact effective source data. Flattening alone could hide a changed handle.
  const pathData = paths?.map(({d,stroke,rule='nonzero',cap='round',join='round'}) =>
    cap==='round' && join==='round' ? [d,stroke,rule] : [d,stroke,rule,cap,join]) ?? []
  const circleData = drawing.circles?.map(({cx,cy,r,stroke}) => [cx,cy,r,stroke]) ?? []
  target.geometry = createHash('sha256').update(JSON.stringify([box,pathData,circleData,drawing.dots ?? []])).digest('hex')
  const vector = {...report,symmetry:symmetryError(shapes,report.bounds,symmetry),...measureGaps(probes,(at,j) => slice(shapes,at,j))}
  return {target,vector,raster:ink(shapes,target)}
}

export function compareIcon(report, peers, rules=[]) {
  const fields = ['family','role','style','construction','state','name']
  const compatible = peers.filter(({target:t}) => fields.every(k => named(t[k]) && t[k]===report.target[k]) &&
    ['cssSize','deviceScale','samples','threshold','renderer','tolerance','box','origin','pixelOrigin'].every(k =>
      JSON.stringify(t[k])===JSON.stringify(report.target[k])))
  const peersUsed = compatible.map(({target:{id,revision}}) => ({id,revision}))
  const ratios = compatible.map(p => p.raster.inkRatio)
  const unusual = [], breaches = [], unresolved = []
  if (ratios.length>=2 && (report.raster.inkRatio<Math.min(...ratios) || report.raster.inkRatio>Math.max(...ratios)))
    unusual.push({metric:'inkRatio',range:[Math.min(...ratios),Math.max(...ratios)],value:report.raster.inkRatio})
  for (const rule of rules) {
    const {id,metric,unit,min=-Infinity,max=Infinity,tolerance} = rule
    const metrics = {minGap:['source',report.vector.minGap],counterCount:['count',report.raster.counterCount],
      inkRatio:['ratio',report.raster.inkRatio],symmetry:['ratio',report.raster.symmetry.deviation]}
    check(named(id) && Object.hasOwn(metrics,metric) && unit===metrics[metric][0] && min<=max &&
      (Number.isFinite(min) || Number.isFinite(max)) && [min,max].every(n => typeof n==='number') &&
      Number.isFinite(tolerance) && tolerance>=0, 'Invalid measurement rule or unit')
    const value=metrics[metric][1]
    if (value===null) unresolved.push(rule)
    else if (value<min-tolerance || value>max+tolerance) breaches.push({rule,value})
  }
  return {peersUsed,unusual,breaches,unresolved}
}
