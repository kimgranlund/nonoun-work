import { test } from 'node:test'
import assert from 'node:assert/strict'
import { capabilities, compatible, resolveVariant, renderVariant } from '../scripts/icon-axes.mjs'

function leaf(t) {
  return [{id:'edge',nodes:[
    {role:'stem',op:'M',xy:[4-t,24]},
    {role:'tip',op:'C',xy:[4,12-4*t,12-4*t,8-4*t,26+t,6-t]},
    {role:'heel',op:'Q',xy:[25+t,22+4*t,16,24+t]},
    {role:'root',op:'L',xy:[10,26+t]}
  ]}]
}
function family(masters) {
  return {axes:{...capabilities.axes,weight:{kind:'continuous',range:[100,500],default:100}},
    icons:{leaf:{advance:30,anchor:[15,16],masters}}}
}
const at = (f,weight) => resolveVariant(f,'leaf',{weight})

test('family weights move both handles, endpoints and lines, with the original landmarks intact', () => {
  const pair = [leaf(0),leaf(1)]
  const f = family(pair)
  assert.ok(compatible(...pair))
  for (const [i,d] of [
    'M4 24C4 12 12 8 26 6Q25 22 16 24L10 26Z',
    'M3.75 24C4 11 11 7 26.25 5.75Q25.25 23 16 24.25L10 26.25Z',
    'M3.5 24C4 10 10 6 26.5 5.5Q25.5 24 16 24.5L10 26.5Z',
    'M3.25 24C4 9 9 5 26.75 5.25Q25.75 25 16 24.75L10 26.75Z',
    'M3 24C4 8 8 4 27 5Q26 26 16 25L10 27Z'
  ].entries()) {
    const result = at(f,100+i*100)
    assert.equal(result.kind,i===0 || i===4 ? 'named' : 'interpolation')
    assert.equal(result.name,'leaf-'+(100+i*100)+'-0')
    assert.equal(result.advance,30)
    assert.deepEqual(result.anchor,[15,16])
    assert.deepEqual(result.paths,[{d}])
    assert.ok(renderVariant(result,2).svg.includes(d))
  }
  assert.deepEqual(pair,[leaf(0),leaf(1)])
  assert.equal(resolveVariant(f,'leaf',{weight:300,grade:.5}).kind,'unsupported')
})

const ring = () => [{id:'rim',nodes:[[2,2],[30,2],[30,26],[2,26]].map((xy,i) =>
  ({role:'rim'+i,op:i?'L':'M',xy}))},
  {id:'eye',nodes:[[10,8],[10,20],[22,20],[22,8]].map((xy,i) =>
    ({role:'eye'+i,op:i?'L':'M',xy}))}]

for (const [reason,change] of [
  [/contour count/i,m => m.pop()],
  [/contour order/i,m => m.reverse()],
  [/point count/i,(_,n) => n.pop()],
  [/start point/i,(_,n) => {n.push(n.shift()); n[0].op='M'; n[3].op='L'}],
  [/reversed point direction/i,(_,n) => {n.splice(1,3,...n.slice(1).reverse())}],
  [/direction/i,(_,n) => {const tmp=n[1].xy; n[1].xy=n[3].xy; n[3].xy=tmp}],
  [/point kind/i,(_,n) => {n[1]={...n[1],op:'Q',xy:[8,14,10,20]}}],
  [/role/i,(_,n) => {n[1].role='nose'}],
  [/coordinate/i,(_,n) => {n[1].xy[0]=Infinity}]
]) test('refuses unmatched '+reason.source, () => {
  const pair = [ring(),ring()]
  change(pair[1],pair[1][1].nodes)
  const before = structuredClone(pair)
  const result = at(family(pair),300)
  assert.equal(result.kind,'unsupported')
  assert.match(result.reason,reason)
  assert.equal(compatible(...pair),false)
  assert.deepEqual(pair,before)
})

test('the named pickup and its fallback explain why the window disappears', () => {
  for (const size of [12,16,23.99]) {
    const result = resolveVariant(capabilities,'pickup',{size})
    assert.equal(result.name,'compact')
    assert.match(result.reason,/window.*crowd/i)
    assert.deepEqual(result.paths,capabilities.icons.pickup.drawings[0].paths)
  }
})

test('a rotating opening collapses halfway even though both endpoints are open', () => {
  const a = ring(), b = ring()
  b[1].nodes.forEach(({xy}) => {xy[0]=32-xy[0]; xy[1]=28-xy[1]})
  const f = family([a,b])
  for (const weight of [100,500]) assert.equal(at(f,weight).opening,12)
  assert.equal(at(f,200).opening,6)
  assert.equal(at(f,300).kind,'unsupported')
  assert.match(at(f,300).reason,/opening/i)
})

test('graded family contours keep an opening inside a concave rim', () => {
  const master = x => {
    const [rim,hole] = ring()
    rim.nodes.splice(3,0,...[[20,26],[20,6],[12,6],[12,26]].map((xy,i) =>
      ({role:'cut'+i,op:'L',xy})))
    hole.nodes.forEach((node,i) => {node.xy[0]=i<2 ? x : x+4})
    return [rim,hole]
  }
  const icons = {arch:{advance:32,anchor:[16,16],masters:{2:[master(5),master(23)]}}}
  const read = grade => resolveVariant({axes:capabilities.axes,icons},'arch',{grade})
  for (const grade of [0,1]) assert.equal(read(grade).opening,4)
  for (const grade of [.25,.5,.75]) {
    assert.equal(read(grade).kind,'unsupported')
    assert.match(read(grade).reason,/opening/i)
  }
})
