import { positive, requireValue as check } from './input.mjs'

const distance = ([x,y], [u,v]) => Math.hypot(x-u, y-v)
const mix = ([x,y], [u,v], t) => [x+(u-x)*t, y+(v-y)*t]
const difference = ([x,y], [u,v]) => [x-u, y-v]

function bezier(points, t) {
  while (points.length > 1) points = points.slice(1).map((p,i) => mix(points[i], p, t))
  return points[0]
}

// A uniform chord has error at most max |P''| times the squared parameter step / 8.
function curve(points, report, append) {
  const derivative = ps => ps.slice(1).map((p,i) => difference(p,ps[i]).map(n => n*(ps.length-1)))
  const velocity = derivative(points), acceleration = derivative(velocity)
  const bound = Math.max(...acceleration.map(v => Math.hypot(...v)))
  const count = Math.max(1, Math.ceil(Math.sqrt(bound/(8*report.tolerance))))
  check(count <= 4096, 'Curve needs too many segments')
  for (const t of [0,0.25,0.5,0.75,1]) {
    const [x,y] = bezier(velocity,t), [u,v] = bezier(acceleration,t)
    const speed = Math.hypot(x,y)
    if (!speed) report.degeneracies.push('Undefined tangent at t=' + t)
    report.curvatures.push(speed ? Math.abs(x*v-y*u) / speed**3 : null)
    if (speed) report.angles.push(angle(x,y))
  }
  for (let i=1; i<=count; i++) append(bezier(points,i/count))
}

const angle = (x,y) => (Math.atan2(y,x)*180/Math.PI+180)%180

function arc(a, b, [r,ry,rotation,large,sweep], report, append) {
  check(positive(r) && r === ry && rotation === 0 && [large,sweep].every(f => f===0 || f===1),
    'Only positive circular arcs with zero rotation are supported')
  const chord = distance(a,b)
  if (!chord) return report.degeneracies.push('Coincident arc endpoints')
  r = Math.max(r,chord/2)
  const offset = (large === sweep ? -1 : 1) * Math.sqrt(Math.max(0,r*r-chord*chord/4))/chord
  const [dx,dy] = difference(b,a)
  const x = (a[0]+b[0])/2-dy*offset, y = (a[1]+b[1])/2+dx*offset
  const start = Math.atan2(a[1]-y,a[0]-x)
  const minor = 2*Math.asin(chord/(2*r))
  const span = (sweep ? 1 : -1)*(large ? 2*Math.PI-minor : minor)
  // Even step counts retain the midpoint of semicircles.
  const count = 2*Math.ceil(Math.abs(span)*Math.sqrt(r/(8*report.tolerance))/2)
  check(count > 0 && count <= 4096, 'Unsupported arc resolution')
  report.curvatures.push(1/r)
  for (let i=1; i<count; i++) {
    const t = start+span*i/count
    append([x+r*Math.cos(t), y+r*Math.sin(t)])
  }
  append(b)
}

function contours({d, stroke}, report) {
  check(typeof d === 'string' && /^\s*[mM]/.test(d) && !/(?:[a-z]\s*,|,\s*(?:,|[a-z]|$))/i.test(d),
    'Expected SVG path data beginning with a move')
  const tokens = d.match(/[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?|[^\s,]/gi)
  let index = 0, command, current = [0,0], points
  const paths = []
  const number = () => {
    const value = Number(tokens[index++])
    check(Number.isFinite(value), 'Missing or invalid path coordinate')
    return value
  }
  const append = p => {
    check(points.length < 32768, 'Too many path segments')
    points.push(p)
  }
  const close = () => {
    if (distance(current,points[0])) {
      report.angles.push(angle(...difference(points[0],current)))
      report.curvatures.push(0)
      append(points[0])
    }
    current = points[0]
    points = undefined
  }
  while (index < tokens.length) {
    if (/^[a-z]$/i.test(tokens[index])) command = tokens[index++]
    check(command && /^[mlhvqacz]$/i.test(command), 'Unsupported path command ' + command)
    const op = command.toUpperCase()
    const coordinate = i => number() + (op === command ? 0 : current[i])
    const point = () => [coordinate(0),coordinate(1)]
    if (op === 'M') {
      const next = point()
      if (points && !stroke) close()
      current = next
      paths.push(points = [current])
      report.nodeCount++
      command = command === 'M' ? 'L' : 'l'
      continue
    }
    check(points, 'Move required after close')
    if (op === 'Z') {
      close()
      command = undefined
      continue
    }
    const controls = op === 'C' ? [point(),point()] : op === 'Q' ? [point()] : []
    const params = op === 'A' && Array.from({length:5},number)
    const end = op === 'H' ? [coordinate(0),current[1]] : op === 'V' ? [current[0],coordinate(1)] : point()
    if (controls.length) curve([current,...controls,end],report,append)
    else if (params) arc(current,end,params,report,append)
    else {
      if (distance(current,end)) {
        report.angles.push(angle(...difference(end,current)))
        report.curvatures.push(0)
      } else report.degeneracies.push('Zero length segment')
      append(end)
    }
    current = end
    report.nodeCount++
  }
  if (points && !stroke) close()
  check(paths.every(ps => ps.length >= (stroke ? 2 : 4)), 'Empty or incomplete contour')
  return paths
}

function allowed(shape, keys) {
  for (const key of Object.keys(shape)) check(keys.includes(key), 'Unsupported geometry attribute ' + key)
}

export function geometry(drawing, tolerance) {
  const report = {unit:'source', method:'round stroke envelopes and flattened contours', tolerance,
    strokes:[], angles:[], curvatures:[], contourCount:0, nodeCount:0, degeneracies:[]}
  const shapes = []
  let left = Infinity, top = Infinity, right = -Infinity, bottom = -Infinity
  function include([x,y], r) {
    check([x,y,r].every(Number.isFinite), 'Invalid coordinate')
    left = Math.min(left,x-r)
    right = Math.max(right,x+r)
    top = Math.min(top,y-r)
    bottom = Math.max(bottom,y+r)
  }
  for (const path of drawing.paths ?? []) {
    allowed(path,['d','stroke','nativeStroke','cap','join','rule','id'])
    const {stroke,cap='round',join='round',rule='nonzero'} = path
    check((stroke === undefined || positive(stroke)) && cap==='round' && join==='round' &&
      ['nonzero','evenodd'].includes(rule), 'Unsupported path paint')
    if (stroke) report.strokes.push(stroke)
    const paths = contours(path,report)
    report.contourCount += paths.length
    for (const points of paths) for (const p of points) include(p,(stroke ?? 0)/2)
    shapes.push({paths,stroke,rule})
  }
  const dots = (drawing.dots ?? []).map(dot => {
    check(Array.isArray(dot) && dot.length===3, 'Expected dot coordinates and radius')
    return {cx:dot[0],cy:dot[1],r:dot[2]}
  })
  for (const circle of [...drawing.circles ?? [],...dots]) {
    allowed(circle,['cx','cy','r','stroke','id','revision'])
    const {cx,cy,r,stroke} = circle
    check(positive(r) && (stroke === undefined || positive(stroke)), 'Invalid circle or stroke')
    if (stroke) report.strokes.push(stroke)
    report.curvatures.push(1/r)
    report.contourCount++
    const outer = r+(stroke ?? 0)/2, inner = stroke ? Math.max(0,r-stroke/2) : 0
    include([cx,cy],outer)
    shapes.push({center:[cx,cy],outer,inner})
  }
  check(shapes.length, 'No geometry')
  report.bounds = [left,top,right,bottom]
  check(report.bounds.every(Number.isFinite), 'Unbounded geometry')
  report.footprint = [right-left,bottom-top]
  return {shapes,report}
}

// Slice a round stroke as a rectangle with a disk on each end.
function capsule(ranges, x,y,u,v,r) {
  if (Math.min(y,v)>r || Math.max(y,v)<-r) return
  const dx=u-x, dy=v-y, length=Math.hypot(dx,dy)
  const xs = []
  for (const [a,b] of [[x,y],[u,v]]) if (Math.abs(b)<=r) {
    const h=Math.sqrt(r*r-b*b)
    xs.push(a-h,a+h)
  }
  if (dy) for (const side of [-r,r]) {
    const t = -(y+side*dx/length)/dy
    if (t>=0 && t<=1) xs.push(x+t*dx-side*dy/length)
  }
  if (xs.length) ranges.push([Math.min(...xs),Math.max(...xs)])
}

// Intersect horizontal or vertical scanlines with all painted layers and union overlaps.
export function slice(shapes, at, axis=0) {
  const ranges = [], other=1-axis
  for (const {paths,stroke,rule,center,outer,inner} of shapes) {
    if (center) {
      const x=center[axis], y=Math.abs(center[other]-at)
      if (y>outer) continue
      const h=Math.sqrt(outer*outer-y*y)
      if (y<inner) {
        const k=Math.sqrt(inner*inner-y*y)
        ranges.push([x-h,x-k],[x+k,x+h])
      } else ranges.push([x-h,x+h])
      continue
    }
    const hits=[]
    for (const ps of paths) for (let i=1; i<ps.length; i++) {
      const x=ps[i-1][axis], y=ps[i-1][other]-at, u=ps[i][axis], v=ps[i][other]-at
      if (stroke) capsule(ranges,x,y,u,v,stroke/2)
      else if ((y>0)!==(v>0)) hits.push([x-y*(u-x)/(v-y),v>y ? 1 : -1])
    }
    let winding=0, start
    for (const [x,sign] of hits.sort((a,b)=>a[0]-b[0])) {
      if (!winding) start=x
      winding = rule==='evenodd' ? 1-winding : winding+sign
      if (!winding && x>start) ranges.push([start,x])
    }
  }
  const union=[]
  for (const [x,u] of ranges.sort((a,b)=>a[0]-b[0])) {
    const last=union.at(-1)
    if (last && x<=last[1]) last[1]=Math.max(last[1],u)
    else union.push([x,u])
  }
  return union
}
