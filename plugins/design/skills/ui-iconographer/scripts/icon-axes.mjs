import './node-version.mjs'
import {checkDrawings, pick} from './proof.mjs'
import {escape, positive} from './input.mjs'

// This study admits only line contours with explicit landmark names.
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
      advance:32, anchor:[16,16], minOpening:16,
      masters: {2:[frame(6),frame(7)], 3:[frame(7),frame(8)]},
      solid:frame(6).slice(0,1)
    },
    pickup: {
      id:'pickup', weight:2, grade:0, fill:'outline', fallback:'compact',
      drawings:[
        vehicle('compact',{from:16,below:24},[body]),
        vehicle('window',{from:24},[body,windowPane])
      ]
    }
  }
}

function signature(contours) {
  const seen = new Set()
  return contours.map(({id,nodes}) => {
    if (!id || seen.has(id) || nodes.length < 3) throw Error('Invalid contour')
    seen.add(id)
    const roles = new Set()
    let area = 0
    for (const [i,{op,role,xy}] of nodes.entries()) {
      if (!role || roles.has(role) || op !== (i ? 'L' : 'M') ||
          xy.length !== 2 || !xy.every(Number.isFinite)) throw Error('Missing or invalid landmark')
      roles.add(role)
      const [x,y] = nodes[(i+1)%nodes.length].xy
      area += xy[0]*y - xy[1]*x
    }
    if (!Number.isFinite(area) || !area) throw Error('Degenerate winding')
    return [id, Math.sign(area), ...roles]
  })
}

// Compare both masters to the declared landmark order, including the first node.
export function compatible(a,b) {
  return a.length > 0 && JSON.stringify(signature(a)) === JSON.stringify(signature(b))
}

function blend(record, weight, grade) {
  const [a,b] = record.masters[weight]
  if (!compatible(a,b) || !compatible(a,frame(6))) throw Error('Incompatible landmarks')
  for (const [i,master] of [a,b].entries()) {
    if (master.map(path).join('') !== frame(4+weight+i).map(path).join(''))
      throw Error('Invalid endpoint geometry')
  }
  // Both endpoints are symmetric frames. Interpolate one inset so opposite
  // sides share the same rounding at fractional grades.
  const opening = 4 + weight + grade
  const contours = frame(opening)
  if (record.advance !== 32 || record.anchor[0] !== 16 || record.anchor[1] !== 16 ||
      32-2*opening < record.minOpening || opening <= 4)
    throw Error('Lost counter, advance or alignment')
  return {kind: grade === 0 || grade === 1 ? 'named' : 'interpolation',
    name:'frame-'+weight+'-'+grade, paths:[{d:contours.map(path).join('')}],
    opening:32-2*opening, advance:record.advance, anchor:record.anchor}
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
  const {size,weight,grade,fill} = options
  try {
    if (record.drawings) {
      if (weight !== record.weight || grade !== record.grade || fill !== record.fill)
        return reject('Pickup has discrete outline masters only')
      checkDrawings(record)
      const {drawing,caption} = pick(record,size)
      return {kind:caption.includes('fallback outside') ? 'fallback' : 'named',
        size,name:drawing.name,paths:drawing.paths,reason:caption}
    }
    if (fill === 'solid') {
      if (grade || weight !== 2) return reject('Solid has no weight or grade variants')
      return {kind:'named',size,name:'solid',paths:[{d:record.solid.map(path).join('')}]}
    }
    return {size,...blend(record,weight,grade)}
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
