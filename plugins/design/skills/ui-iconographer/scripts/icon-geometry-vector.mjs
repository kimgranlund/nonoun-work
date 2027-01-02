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
  // Repeated endpoint controls use the first nonzero derivative direction.
  const moving = v => Math.hypot(...v)>0
  return t => t===0 ? velocity.find(moving) : t===1 ? velocity.findLast(moving) : bezier(velocity,t)
}

const angle = (x,y) => (Math.atan2(y,x)*180/Math.PI+180)%180

function arc(a, b, [r,ry,rotation,large,sweep], report, append) {
  check(positive(r) && r === ry && rotation === 0 && [large,sweep].every(f => f===0 || f===1),
    'Only positive circular arcs with zero rotation are supported')
  const chord = distance(a,b)
  if (!chord) {
    report.degeneracies.push('Coincident arc endpoints')
    return
  }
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
  return (_, [u,v]) => sweep ? [y-v,u-x] : [v-y,x-u]
}

// Sweep a diameter perpendicular to the tangent. Chord boundaries within
// one curve share the same diameter. Only command boundaries get joins.
function strokeContour({points,segments,closed}, r, cap, join, shapes, include) {
  function triangle(a,b,c) {
    for (const p of [a,b,c]) include(p,0)
    shapes.push({triangle:[a,b,c]})
  }
  function disk(p) {
    include(p,r)
    shapes.push({center:p,outer:r,inner:0})
  }
  function section([x,y],[dx,dy]) {
    const scale=r/Math.hypot(dx,dy), u=dx*scale, v=dy*scale
    return {p:[x,y],left:[x-v,y+u],right:[x+v,y-u],u,v}
  }
  function band(a,b) {
    // Split at the centre so each edge matches the adjacent bevel exactly.
    for (const side of ['left','right']) {
      triangle(a[side],a.p,b[side])
      triangle(a.p,b.p,b[side])
    }
  }
  function end(a,sign) {
    if (cap==='round') return disk(a.p)
    const shift = ([x,y]) => [x+sign*a.u,y+sign*a.v]
    band(a,{p:shift(a.p),left:shift(a.left),right:shift(a.right)})
  }
  function corner(a,b) {
    if (join==='round') return disk(a.p)
    const side=a.u*b.v>a.v*b.u ? 'right' : 'left'
    triangle(a[side],a.p,b[side])
  }
  let first, last
  for (const {start,stop,tangent} of segments) {
    let previous
    for (let i=start+1; i<=stop; i++) {
      const a=points[i-1], b=points[i]
      if (!distance(a,b)) continue
      const crossSection = j => {
        const direction=tangent?.((j-start)/(stop-start),points[j])
        return section(points[j],direction && Math.hypot(...direction) ? direction : difference(b,a))
      }
      const from=previous ?? crossSection(i-1), to=crossSection(i)
      if (!previous && last) corner(last,from)
      first ??= from
      band(from,to)
      previous=last=to
    }
  }
  if (!first) {
    // SVG gives an entirely stationary subpath the positive x direction.
    first=last=section(points[0],[1,0])
  } else if (closed) return corner(last,first)
  end(first,-1)
  end(last,1)
}

function contours({d, stroke}, report) {
  check(typeof d === 'string' && /^\s*[mM]/.test(d) && !/(?:[a-z]\s*,|,\s*(?:,|[a-z]|$))/i.test(d),
    'Expected SVG path data beginning with a move')
  const tokens = d.match(/[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?|[^\s,]/gi)
  let index = 0, command, current = [0,0], points, contour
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
      contour.segments.push({start:points.length-1,stop:points.length})
      append(points[0])
    }
    contour.closed=true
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
      points = [current]
      paths.push(contour = {points,segments:[],closed:false})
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
    const start=points.length-1
    let tangent
    if (controls.length) tangent=curve([current,...controls,end],report,append)
    else if (params) tangent=arc(current,end,params,report,append)
    else {
      if (distance(current,end)) {
        report.angles.push(angle(...difference(end,current)))
        report.curvatures.push(0)
      } else report.degeneracies.push('Zero length segment')
      append(end)
    }
    contour.segments.push({start,stop:points.length-1,tangent})
    current = end
    report.nodeCount++
  }
  if (points && !stroke) close()
  check(paths.every(({points}) => points.length >= (stroke ? 2 : 4)), 'Empty or incomplete contour')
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
    check((stroke === undefined || positive(stroke)) && ['square','round'].includes(cap) && ['bevel','round'].includes(join) &&
      (stroke || cap==='round' && join==='round') &&
      ['nonzero','evenodd'].includes(rule), 'Unsupported path paint')
    if (stroke) report.strokes.push(stroke)
    const parts = contours(path,report)
    report.contourCount += parts.length
    if (cap!=='round' || join!=='round') {
      report.method='tangent stroke sections and flattened contours'
      for (const part of parts) strokeContour(part,stroke/2,cap,join,shapes,include)
      continue
    }
    const paths = parts.map(part => part.points)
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
  for (const {paths,stroke,rule,center,outer,inner,triangle} of shapes) {
    if (triangle) {
      const a0=triangle[0][other], a1=triangle[1][other], a2=triangle[2][other]
      if (at<Math.min(a0,a1,a2) || at>Math.max(a0,a1,a2)) continue
      const xs=[]
      for (let i=0; i<3; i++) {
        let a=triangle[i], b=triangle[(i+1)%3]
        // Evaluate shared edges in the same direction to avoid artificial gaps.
        if (a[other]>b[other]) [a,b]=[b,a]
        if (at===a[other]) xs.push(a[axis])
        if (at===b[other]) xs.push(b[axis])
        if (at>a[other] && at<b[other])
          xs.push(a[axis]+(at-a[other])*(b[axis]-a[axis])/(b[other]-a[other]))
      }
      if (xs.length) ranges.push([Math.min(...xs),Math.max(...xs)])
      continue
    }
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
