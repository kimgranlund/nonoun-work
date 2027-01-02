import test from 'node:test'
import assert from 'node:assert/strict'
import { measureIcon, compareIcon } from '../scripts/icon-geometry.mjs'

const base = {id:'ring',revision:1,name:'regular',state:'rest',family:'signs',
  role:'action',style:'line',construction:'round',box:[32,32]}
const ring = r => ({...base,circles:[{cx:16,cy:16,r,stroke:2}]})
const symmetry = {axis:'x',at:16}
const diameter = {id:'diameter',from:[9,16],to:[23,16]}
const near = (actual,expected,error=1e-9) => assert.ok(Math.abs(actual-expected)<error,
  actual+' outside tolerance of '+expected)

for (const cssSize of [16,32]) for (const deviceScale of [1,2]) {
  const options = {cssSize,deviceScale,symmetry,probes:[diameter]}
  test('Ring and offset solid at '+cssSize+' CSS px and '+deviceScale+'x', () => {
    const input = ring(7), copy = structuredClone(input)
    const report = measureIcon(input,options)
    const {vector,raster,target} = report
    assert.deepEqual(input,copy)
    assert.deepEqual(measureIcon(input,options),report)
    assert.deepEqual(vector.bounds,[8,8,24,24])
    assert.deepEqual(vector.footprint,[16,16])
    assert.equal(vector.minGap,12)
    assert.equal(vector.contourCount,1)
    assert.deepEqual(vector.strokes,[2])
    assert.deepEqual(vector.curvatures,[1/7])
    assert.equal(target.scale,cssSize*deviceScale/32)
    assert.equal(raster.width,cssSize*deviceScale)
    assert.equal(raster.alpha.length,raster.width**2)
    assert.deepEqual(raster.bounds,[1,1,3,3].map(n => n*cssSize/4))
    assert.equal(raster.counterCount,1)
    near(raster.inkRatio,28*Math.PI/1024,0.0001)
    near(raster.minGap,12*cssSize/32)
    near(raster.symmetry.deviation,0)
    for (const n of raster.centroid) near(n,0)
    for (const air of raster.quadrantAir) near(air,(1-raster.inkRatio)*cssSize**2/4)

    const solid = {...base,id:'solid',paths:[{d:'M16 8h8v16h-8z'}]}
    const shifted = measureIcon(solid,{cssSize,deviceScale,symmetry})
    near(shifted.raster.inkRatio,1/8)
    assert.deepEqual(shifted.raster.centroid,[cssSize/8,0])
    assert.equal(shifted.vector.symmetry.deviation,1)
    assert.equal(shifted.raster.symmetry.deviation,1)
    assert.equal(shifted.raster.counterCount,0)
    const centred = measureIcon(solid,{cssSize,deviceScale,origin:[20,16],symmetry:'intentional'})
    assert.deepEqual(centred.raster.centroid,[0,0])
    assert.equal(centred.raster.symmetry.status,'intentional')
    assert.equal(centred.vector.symmetry.deviation,null)
  })
  test('Counter survival at '+cssSize+' CSS px and '+deviceScale+'x', () => {
    const report = measureIcon(ring(2),{...options,probes:[{...diameter,from:[14,16],to:[18,16]}]})
    const expected = cssSize*deviceScale>16
    assert.equal(report.vector.minGap,2)
    assert.equal(report.raster.counterCount,Number(expected))
    const rule = {id:'retain-hole',metric:'counterCount',min:1,unit:'count',tolerance:0}
    assert.equal(compareIcon(report,[],[rule]).breaches.length,Number(!expected))
  })
}

test('Mirrored diagonals, deliberate junction, gap tolerance and missing probe', () => {
  const drawing = {...base,paths:[{d:'M4 4L14 14 M28 4L18 14',stroke:2}]}
  const gap = {id:'between',from:[14,14],to:[18,14]}
  const junction = {id:'join',from:[4,4],to:[5,4],junction:true}
  const opts = {cssSize:32,symmetry,probes:[gap,junction]}
  const report = measureIcon(drawing,opts)
  const {vector,raster} = report
  assert.deepEqual(vector.bounds,[3,3,29,15])
  assert.deepEqual(vector.angles,[45,135])
  assert.equal(vector.nodeCount,4)
  assert.equal(vector.contourCount,2)
  near(vector.symmetry.deviation,0)
  near(raster.symmetry.deviation,0)
  assert.deepEqual(vector.gaps,{between:2})
  const rule = {id:'clearance',metric:'minGap',min:2.25,unit:'source',tolerance:0.25}
  assert.equal(compareIcon(report,[],[rule]).breaches.length,0)
  assert.equal(compareIcon(report,[],[{...rule,min:2.26}]).breaches.length,1)
  assert.throws(() => compareIcon(report,[],[{...rule,unit:'css-px'}]),/unit/)
  const missing = measureIcon(drawing,{...opts,probes:[diameter]})
  assert.equal(missing.vector.minGap,null)
  assert.deepEqual(compareIcon(missing,[],[rule]).unresolved,[rule])
})

test('Only registered peers inform a range and an outlier is separate from a breach', () => {
  const row = (r,changes={},opts={}) => measureIcon({...ring(r),id:'r'+r,...changes},{cssSize:32,...opts})
  const peers = [row(4),row(5),row(11,{}, {deviceScale:2}),row(11,{}, {cssSize:16}),
    ...['family','style','construction','role','state','name'].map(key => row(11,{[key]:'different'}))]
  const {peersUsed,unusual,breaches} = compareIcon(row(7),peers)
  assert.deepEqual(peersUsed.map(p => p.id),['r4','r5'])
  assert.equal(unusual.length,1)
  assert.deepEqual(breaches,[])
})

test('Curvature samples handle a degenerate endpoint and unequal handles without a warning', () => {
  const path = {d:'M4 16C4 16 9 8 12 8C18 8 26 10 28 16',stroke:2}
  const report = measureIcon({...base,paths:[path]},{cssSize:32})
  assert.deepEqual(report.vector.degeneracies,['Undefined tangent at t=0'])
  assert.equal(report.vector.curvatures.length,10)
  assert.equal(report.vector.curvatures[0],null)
  assert.ok(report.vector.curvatures.at(-1)>0)
  assert.deepEqual(compareIcon(report,[]),{peersUsed:[],unusual:[],breaches:[],unresolved:[]})
})

test('Round arcs, quadratic corners and fill winding', () => {
  const read = path => measureIcon({...base,paths:[path]},{cssSize:32,probes:[diameter]})
  const wheel = read({d:'M9 16a7 7 0 1 0 14 0a7 7 0 1 0 -14 0Z',stroke:2})
  assert.deepEqual(wheel.vector.bounds,[8,8,24,24])
  near(wheel.vector.minGap,12,0.002)
  near(wheel.raster.inkRatio,28*Math.PI/1024,0.0001)
  const corner = read({d:'M2 6Q2 4 4 4H18',stroke:2})
  assert.deepEqual(corner.vector.bounds,[1,3,19,7])
  const d='M8 8H24V24H8ZM11 11H21V21H11Z'
  assert.equal(read({d}).raster.counterCount,0)
  assert.equal(read({d,rule:'evenodd'}).raster.counterCount,1)
  assert.equal(read({d,rule:'evenodd'}).vector.minGap,10)
})

test('Effective native weight, inset, fractional pixel registration and empty paint', () => {
  const art = {...base,box:[32,16],size:16,paths:[{d:'M8 8H24',stroke:2,nativeStroke:3}]}
  const small = measureIcon(art,{cssSize:16,deviceScale:2,pixelOrigin:[0.25,0],symmetry})
  const large = measureIcon(art,{cssSize:32})
  assert.deepEqual(small.target.offset,[0.25,8])
  assert.equal(small.raster.symmetry.status,'unaligned axis')
  assert.deepEqual(small.vector.strokes,[3])
  assert.deepEqual(large.vector.strokes,[2])
  const outside = measureIcon({...base,dots:[[50,50,1]]},{cssSize:16})
  assert.equal(outside.raster.bounds,null)
  assert.equal(outside.raster.centroid,null)
  assert.equal(outside.raster.inkRatio,0)
})

test('Unsupported features and malformed inputs fail explicitly', () => {
  for (const path of [{d:'M4 0T6 7'}, {d:'M4 4A2 3 0 0 1 3 2'}, {d:'M0 4L3'},
    {d:'M0 0L2 2',stroke:2,join:'miter'}, {d:'M0 0L2 2',stroke:2,cap:'butt'},
    {d:'M0 0L2 2',stroke:2,join:'square'}, {d:'M0 0L2 2',stroke:2,cap:'bevel'}, {d:'M0 0L2 2',transform:'scale(2)'}])
    assert.throws(() => measureIcon({...base,paths:[path]},{cssSize:16}),/Unsupported|circular|coordinate/)
  assert.throws(() => measureIcon({...ring(3),mask:'clip'},{cssSize:16}),/Unsupported/)
  assert.throws(() => measureIcon(ring(3),{cssSize:16,probes:[diameter,diameter]}),/unique/)
})

const strokeReport = (d,paint={},options={}) => measureIcon(
  {...base,paths:[{d,stroke:4,...paint}]},{cssSize:32,...options})

test('Square ends extend each open subpath along its own tangent', () => {
  const d='M4 8H12 M20 8H28'
  const probes=[{id:'edge',from:[11,9.75],to:[21,9.75]}]
  const square=strokeReport(d,{cap:'square'},{probes})
  assert.equal(square.vector.contourCount,2)
  assert.equal(square.vector.minGap,4)
  assert.equal(square.raster.minGap,4)
  assert.equal(square.raster.inkRatio*1024,96)
  const round=strokeReport(d,{}, {probes})
  near(round.vector.minGap,8-2*Math.sqrt(4-1.75**2))
  assert.equal(round.raster.minGap,6)
  assert.notEqual(square.target.geometry,round.target.geometry)
  assert.deepEqual(round,strokeReport(d,{cap:'round',join:'round'},{probes}))

  const line=strokeReport('M8 8L24 24',{cap:'square'})
  const extent=2*Math.SQRT2
  assert.deepEqual(line.vector.bounds,[8-extent,8-extent,24+extent,24+extent])
  near(line.raster.inkRatio*1024,64*Math.SQRT2+16,0.02)
})

test('Bevel and round joins combine independently with both caps', () => {
  const d='M8 8H24V24'
  for (const cap of ['round','square']) for (const join of ['round','bevel']) {
    const {raster}=strokeReport(d,{cap,join},{samples:64})
    const ends=cap==='round' ? 4*Math.PI : 16
    const corner=join==='round' ? Math.PI : 2
    near(raster.inkRatio*1024,128-4+ends+corner,0.002)
  }
  const peak='M8 16L16 8L24 16 M8 3H24'
  const probes=[{id:'opening',from:[16,3],to:[16,8]}]
  const bevel=strokeReport(peak,{join:'bevel'},{probes})
  near(strokeReport('M8 16L16 8L24 16',{join:'bevel'}).vector.bounds[1],8-Math.SQRT2)
  near(bevel.vector.minGap,3-Math.SQRT2)
  assert.equal(bevel.raster.minGap,2)
  const rounded=strokeReport(peak,{},{probes})
  assert.equal(rounded.vector.minGap,1)
  assert.notEqual(rounded.target.geometry,bevel.target.geometry)
})

test('Closing a contour bevels the seam, even when the endpoint repeats', () => {
  const paint={cap:'square',join:'bevel'}
  for (const d of ['M8 8H24V24H8Z','M8 8V24H24V8H8Z']) {
    const {raster}=strokeReport(d,paint)
    assert.equal(raster.inkRatio*1024,248)
    assert.equal(raster.counterCount,1)
    assert.equal(raster.alpha[6*32+6],0)
  }
  assert.equal(strokeReport('M8 8H24V24H8V8',paint).raster.inkRatio*1024,250)
})

test('Curves use endpoint tangents and join only at authored nodes', () => {
  const paint={cap:'square',join:'bevel'}
  const arch=strokeReport('M8 16C8 8 24 8 24 16',paint)
  assert.deepEqual(arch.vector.bounds,[6,8,26,18])
  assert.equal(arch.raster.alpha[17*32+6],1)
  const arc=strokeReport('M8 16A8 8 0 0 1 24 16',paint,{samples:64})
  assert.deepEqual(arc.vector.bounds,[6,6,26,18])
  near(arc.raster.inkRatio*1024,32*Math.PI+16,0.02)
  const closed='M8 16C8 8 24 8 24 16Z'
  const bevel=strokeReport(closed,paint)
  assert.deepEqual(bevel.raster,strokeReport(closed,{join:'bevel'}).raster)
  assert.equal(bevel.raster.alpha[17*32+6],0)
  assert.ok(strokeReport(closed,{cap:'square'}).raster.alpha[17*32+6]>0)
})

test('A bevel and its stroke share an edge without a spurious probe gap', () => {
  const probes=[{id:'seam',from:[10,8],to:[13,8]}]
  const {vector}=strokeReport('M4 12L12 8.2L16 21',{stroke:3,cap:'square',join:'bevel'},{probes})
  assert.equal(vector.minGap,0)
})
