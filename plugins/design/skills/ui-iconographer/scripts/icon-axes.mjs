import './node-version.mjs'
import {checkDrawings, pick} from './proof.mjs'
import {geometry, slice} from './icon-geometry-vector.mjs'
import {escape, positive, requireValue as check} from './input.mjs'

// The frame study keeps its own stricter endpoint contract.
const corners = ['topLeft','topRight','bottomRight','bottomLeft']
function rectangle(id, inset, reverse = false) {
  const end = 32 - inset
  const points = [[inset,inset],[end,inset],[end,end],[inset,end]]
  return {id, nodes: (reverse ? [0,3,2,1] : [0,1,2,3]).map((i,j) =>
    ({role: corners[i], op: j ? 'L' : 'M', xy: points[i]}))}
}
function frame(inset) {
  return [rectangle('rim',4),rectangle('opening',inset,true)]
}

const body = {
  id:'body',
  nodes: ['tail','bed','post','roof','windshield','hood','nose','sill'].map((role,i) => ({
    role, op: i ? 'L' : 'M', xy: [[3,16],[13,16],[13,8],[20,8],[26,16],[29,16],[29,22],[3,22]][i]
  }))
}
const windowPane = {id:'window', nodes:[
  {role:'post',op:'M',xy:[16,11]}, {role:'slope',op:'L',xy:[19,11]},
  {role:'base',op:'L',xy:[22,16]}, {role:'corner',op:'L',xy:[16,16]}
]}
const path = ({nodes}) => nodes.map(({op,xy}) => op + xy.join(' ')).join('') + 'Z'
const vehicle = (name, range, contours) => ({
  name, ...range, contours, paths: [
    ...contours.map(c => ({d:path(c),stroke:2})),
    ...[8,24].map(x => ({d:'M'+(x-3)+' 25a3 3 0 1 0 6 0a3 3 0 1 0 -6 0Z',stroke:2}))
  ]
})

export const capabilities = {
  axes: {
    size: {kind:'discrete', unit:'CSS px', default:16, range:[12,48]},
    weight: {kind:'discrete', unit:'source units', default:2, values:[2,3]},
    grade: {kind:'continuous', unit:'additional source units', default:0, range:[0,1]},
    fill: {kind:'discrete', default:'outline', values:['outline','solid']},
    motion: {kind:'unsupported', default:'static', reduced:'static'}
  },
  icons: {
    frame: {
      profile:'square-frame', advance:32, anchor:[16,16], minOpening:16,
      masters: {2:[frame(6),frame(7)], 3:[frame(7),frame(8)]},
      solid:frame(6).slice(0,1)
    },
    pickup: {
      id:'pickup', weight:2, grade:0, fill:'outline', fallback:'compact',
      drawings:[
        vehicle('compact',{from:16,below:24,reason:'The window would crowd the cab at this size.'},[body]),
        vehicle('window',{from:24},[body,windowPane])
      ]
    }
  }
}

const arity = {M:2,L:2,Q:4,C:6}
const named = value => typeof value === 'string' && value.trim()

function correspondence(a,b) {
  check(Array.isArray(a) && Array.isArray(b) && a.length && a.length === b.length,'Different or empty contour count')
  const ids = new Set()
  for (const [i,{id,nodes}] of a.entries()) {
    check(named(id) && !ids.has(id),'Missing or duplicate contour id')
    ids.add(id)
    check(id === b[i].id,'Different contour order or id')
    const other = b[i].nodes
    check(Array.isArray(nodes) && Array.isArray(other) && nodes.length === other.length,'Different point count in '+id)
    check(nodes.length >= 2,'Too few points in '+id)
    if (nodes.length>2 && nodes[0].role===other[0].role &&
        nodes.slice(1).every((node,j) => node.role===other.at(-1-j).role))
      throw Error('Reversed point direction in '+id)
    const roles = new Set()
    for (const [j,{role,op,xy}] of nodes.entries()) {
      check(named(role) && !roles.has(role),'Missing or duplicate point role in '+id)
      roles.add(role)
      check(role === other[j].role,(j ? 'Different point role or order in ' : 'Different start point in ')+id)
      check(op === other[j].op && (j ? ['L','Q','C'].includes(op) : op === 'M'),'Different or invalid point kind at '+role)
      for (const coords of [xy,other[j].xy])
        check(Array.isArray(coords) && coords.length === arity[op] && [...coords].every(Number.isFinite),
          'Invalid coordinates at '+role)
    }
  }
}

const cross = ([x,y],[u,v],[p,q]) => (u-x)*(q-y)-(v-y)*(p-x)
const apart = (a,b,c,d) => Math.max(a,b)<Math.min(c,d) || Math.max(c,d)<Math.min(a,b)
function intersects(a,b,c,d) {
  return !apart(a[0],b[0],c[0],d[0]) && !apart(a[1],b[1],c[1],d[1]) &&
    cross(a,b,c)*cross(a,b,d)<=0 && cross(c,d,a)*cross(c,d,b)<=0
}

function touches(a,b) {
  for (let i=1; i<a.length; i++) {
    for (let j=a===b ? i+2 : 1; j<b.length; j++) {
      if (a===b && i===1 && j===b.length-1) continue
      if (intersects(a[i-1],a[i],b[j-1],b[j])) return true
    }
  }
  return false
}

function inside([x,y],polygon) {
  return slice([{paths:[polygon]}],y).some(([left,right]) => left<x && x<right)
}

// Use the same flattened curves as the geometry check. Keep the original
// commands for export. Every contour after the rim is a separate counter.
function inspect(contours) {
  const d = contours.map(path).join('')
  const {shapes} = geometry({paths:[{d}]},.001)
  const polygons = shapes[0].paths
  // Bound pairwise segment checks for unusually complex drawings.
  check(polygons.reduce((n,p) => n+p.length,0)<=4096,'Too many segments to verify openings')
  const directions = []
  let opening = Infinity
  for (const [i,points] of polygons.entries()) {
    const area = points.slice(1).reduce((sum,[x,y],j) => sum+points[j][0]*y-points[j][1]*x,0)
    check(Number.isFinite(area) && area && !touches(points,points),
      i ? 'Lost or crossed opening' : 'Degenerate or crossed outline')
    directions.push(Math.sign(area))
    if (!i) continue
    check(directions[i] !== directions[0],'Opening direction must oppose rim')
    check(inside(points[0],polygons[0]),'Lost opening inside rim')
    for (let j=0; j<i; j++) {
      const other = polygons[j]
      check(!touches(points,other) && (!j || !inside(points[0],other) && !inside(other[0],points)),
        'Opening touches rim or overlaps another opening')
    }
    for (const axis of [0,1]) {
      const coords = points.map(p => p[axis])
      opening = Math.min(opening,Math.max(...coords)-Math.min(...coords))
    }
  }
  return {d,directions,opening:opening===Infinity ? undefined : opening}
}

function sameDirections(a,b) {
  check(a.directions.every((sign,i) => sign === b.directions[i]),'Different contour direction')
}

function endpoints(a,b) {
  correspondence(a,b)
  const ends = [inspect(a),inspect(b)]
  sameDirections(...ends)
  return ends
}

export function compatible(a,b) {
  try {
    endpoints(a,b)
    return true
  } catch {
    return false
  }
}

function blend(record, id, axis, weight, grade) {
  const continuous = axis?.kind === 'continuous'
  const pair = continuous ? record.masters : record.masters?.[weight]
  check(Array.isArray(pair) && pair.length === 2,'Expected two masters for this weight')
  let t = grade
  if (continuous) {
    check(grade === 0,'Weight masters require grade 0')
    const [low,high] = axis.range
    check(Number.isFinite(low) && Number.isFinite(high) && low<high,'Invalid weight range')
    t = (weight-low)/(high-low)
  }
  check(t>=0 && t<=1,'Blend outside master range')
  const [a,b] = pair
  const ends = endpoints(a,b)
  const {anchor,advance,minOpening} = record
  check(positive(advance) && Array.isArray(anchor) && anchor.length===2 && [...anchor].every(Number.isFinite),
    'Invalid advance or alignment')
  if (record.profile === 'square-frame') {
    check(advance===32 && anchor[0]===16 && anchor[1]===16,'Invalid frame alignment')
    for (const [i,end] of ends.entries()) {
      const expected = frame(4+weight+i)
      correspondence(expected,pair[i])
      check(end.d===expected.map(path).join(''),'Invalid frame endpoint geometry')
    }
  }
  const namedEnd = t===0 || t===1
  const sample = namedEnd ? ends[t] : inspect(a.map(({nodes},i) => ({
    nodes:nodes.map(({op,xy},j) => ({op,xy:xy.map((v,k) => v+(b[i].nodes[j].xy[k]-v)*t)}))
  })))
  sameDirections(ends[0],sample)
  if (minOpening !== undefined)
    check(positive(minOpening) && [...ends,sample].every(s => s.opening>=minOpening),'Lost minimum opening')
  return {kind:namedEnd ? 'named' : 'interpolation',
    name:id+'-'+weight+'-'+grade, paths:[{d:sample.d}],opening:sample.opening,advance,anchor}
}

export function resolveVariant(family, id, request = {}) {
  const {axes,icons} = family
  const record = icons[id]
  const reject = reason => ({kind:'unsupported', reason})
  if (!Object.hasOwn(icons,id)) return reject('Unknown icon')
  if (!axes || !Object.keys(axes).length) {
    if (Object.keys(request).some(k => k !== 'size')) return reject('Static family')
    return {kind:'named',name:id,paths:record.paths,size:request.size ?? record.size}
  }
  if ('reducedMotion' in request && typeof request.reducedMotion !== 'boolean') return reject('Invalid motion preference')
  for (const key of Object.keys(request))
    if (key !== 'reducedMotion' && !Object.hasOwn(axes,key)) return reject('Undeclared axis '+key)
  const options = {}
  for (const [key,axis] of Object.entries(axes)) {
    const value = Object.hasOwn(request,key) ? request[key] : axis.default
    if (axis.range && (!Number.isFinite(value) || value < axis.range[0] || value > axis.range[1]) ||
        axis.values && !axis.values.includes(value) ||
        axis.kind === 'unsupported' && value !== axis.default) return reject('Unsupported '+key)
    options[key] = value
  }
  const {size,weight,grade=0,fill} = options
  try {
    if (record.drawings) {
      if (weight !== record.weight || grade !== record.grade || fill !== record.fill)
        return reject('Pickup has discrete outline masters only')
      checkDrawings(record)
      const {drawing,caption} = pick(record,size)
      return {kind:caption.includes('fallback outside') ? 'fallback' : 'named',
        size,name:drawing.name,paths:drawing.paths,reason:drawing.reason ? caption+'. '+drawing.reason : caption}
    }
    if (fill === 'solid') {
      if (!record.solid || grade || weight !== 2) return reject('Solid has no weight or grade variants')
      return {kind:'named',size,name:'solid',paths:[{d:record.solid.map(path).join('')}]}
    }
    return {size,...blend(record,id,axes.weight,weight,grade)}
  } catch (error) {
    return reject(error.message)
  }
}

// Produce a vector export and its raster target after deciding the CSS slot.
export function renderVariant(decision,density) {
  if (!positive(density) || !positive(decision.size) || decision.kind === 'unsupported') throw Error('No export')
  const px = decision.size*density
  const ink = decision.paths.map(({d,stroke}) =>
    '<path d="'+escape(d)+'"'+(stroke ? ' fill="none" stroke="currentColor" stroke-width="'+escape(stroke)+'"' : '')+'/>').join('')
  return {name:decision.name, cssPx:decision.size, pixels:px,
    svg:'<svg xmlns="http://www.w3.org/2000/svg" width="'+px+'" height="'+px+'" viewBox="0 0 32 32">'+ink+'</svg>'}
}

export function axisTrial() {
  const samples = [
    ...[2,3].flatMap(weight => [0,0.25,0.5,0.75,1].map(grade => ['frame',{weight,grade}])),
    ...[12,16,23,24,25,32].map(size => ['pickup',{size}])
  ]
  return samples.map(([id,request]) => {
    const decision = resolveVariant(capabilities,id,request)
    return {id,request,decision,exports:[1,2].map(d => renderVariant(decision,d))}
  })
}
