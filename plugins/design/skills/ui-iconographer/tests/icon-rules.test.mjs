import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {resolve, validate, compare, recurring, schema} from '../scripts/icon-rules.mjs'
const fixture = () => JSON.parse(readFileSync(new URL('../references/examples/transport.json', import.meta.url)))
const small = {icon:'pickup', size:16, state:'charging'}
const large = {...small, size:32}

test('schema 1 and unknown extensions pass through unchanged', () => {
  const f = {schema:1, defaults:{box:[256,256],stroke:'round'}, custom:{note:'keep'}, decisions:['keep']}
  const copy = structuredClone(f)
  assert.deepEqual(resolve(f, small), {values:{},trace:[],diagnostics:[]})
  assert.deepEqual(f, copy)
})
test('only approved rules apply, with evidence', () => {
  const f = fixture()
  const {values,trace,diagnostics} = resolve(f, small)
  assert.deepEqual(diagnostics, [])
  assert.deepEqual(values, {stroke:2,wheelRadius:3,minGap:2,box:[32,32],origin:[0,0],grid:0.5,cap:'round',join:'round',minAperture:1.5})
  assert.equal(resolve(f, large).values.minGap, 1)
  assert.deepEqual(trace.filter(r => r.field === 'minGap').map(r => [r.id,r.outcome]),
    [['clearance','lower precedence'],['fractional','ignored'],['sample','ignored'],['small','applied']])
  assert.equal(trace.find(r => r.id === 'small').exception.parent, 'clearance')
})
test('an exception shields the 16 px drawing across revisions', () => {
  const f = fixture()
  f.revision = 'r2'
  f.iconography.tokens.opening.value = 1.25
  assert.deepEqual(compare(fixture(), f, [small,large]), [
    {request:large, changes:[{field:'minGap',before:1,after:1.25}]}
  ])
})
test('scope order and token aliases', () => {
  const f = fixture(), {rules,tokens} = f.iconography
  const query = {...large,style:'line',role:'control',category:'road'}
  tokens.alias = {ref:'stem'}
  rules.outline.ref = 'alias'
  assert.equal(resolve(f,query).values.stroke,2)
  for (const [i,k] of schema.order.slice(1,-1).entries()) {
    tokens[k] = {unit:'source',value:i+3}
    rules[k] = {...rules.outline,ref:k,scope:{[k]:query[k]}}
    assert.equal(resolve(f,query).values.stroke,i+3)
  }
})
test('same-level disagreements are unresolved in either order', () => {
  const f = fixture(), x = f.iconography
  x.rules.other = {...x.rules.clearance,ref:'trial'}
  const a = resolve(f,large)
  assert.equal(a.values.minGap,undefined)
  assert.equal(a.diagnostics[0].code,'conflict')
  assert.deepEqual(a.diagnostics[0].referenceRow,f.referenceRow)
  x.rules = Object.fromEntries(Object.entries(x.rules).reverse())
  assert.deepEqual(resolve(f,large),a)
})
for (const [code,path,edit] of [
  ['range','tokens.wheel.value',x => x.tokens.wheel.value = -1],
  ['unit','tokens.wheel.unit',x => x.tokens.wheel.unit = 'px'],
  ['dangling','rules.tyre.ref',x => x.rules.tyre.ref = 'unknown'],
  ['cycle','tokens.wheel.ref',x => {x.tokens.stem={ref:'wheel'}; x.tokens.wheel={ref:'stem'}}],
  ['missing','rules.small.exception.proof',x => delete x.rules.small.exception.proof],
  ['parent','rules.small.exception.parent',x => x.rules.small.exception.parent='deleted'],
  ['stale','rules.small.exception.parent',x => x.rules.small.exception.parent='tyre']
]) test(code + ' at ' + path, () => {
  const f = fixture()
  edit(f.iconography)
  assert.deepEqual(validate(f),[{code,path:'iconography.'+path}])
  assert.deepEqual(resolve(f,small).values,{})
})
test('Reject malformed field names and inconsistent categories',()=>{
  const f=fixture()
  assert.equal(resolve(f,{...small,category:'water'}).diagnostics[0].code,'category')
  f.iconography.rules.outline.field=['stroke']
  assert.equal(validate(f)[0].code,'field')
})

test('the teaching record and a mapped copy preserve native grids and decisions', () => {
  const f = JSON.parse(readFileSync(new URL('../references/noise-icons/family.example.json', import.meta.url)))
  const original = structuredClone(f)
  assert.deepEqual(validate(f), [])
  assert.deepEqual(resolve(f, {icon:'connector', size:18}).values, {})
  assert.deepEqual(f, original)
  const mapped = {...f, iconography:{
    version:1, source:'family.example.json', author:f.source.owner,
    tokens:{native:{unit:'source', value:f.defaults.box}},
    rules:{box:{field:'box', ref:'native', scope:{}, status:'approved', enforcement:'required',
      evidence:'defaults.box', reason:'Preserve the teaching grid.'}}
  }}
  assert.deepEqual(resolve(mapped, {}).values, {box:[256,256]})
  assert.deepEqual(f, original)
})

test('only larger drawings inherit a new road wheel opening', () => {
  const f = fixture()
  const revised = structuredClone(f)
  revised.revision = 'r2'
  revised.iconography.tokens.aperture.value = 1.25
  const {trace} = resolve(revised, small)
  const rows = trace.filter(r => r.field === 'minAperture')
  assert.deepEqual(rows.map(r => [r.id, r.level, r.outcome, r.value]), [
    ['smallWheelOpening','exception','applied',1.5], ['wheelOpening','category','lower precedence',1.25]
  ])
  const row = rows[0]
  assert.equal(row.source, 'transport.json')
  assert.equal(row.author, 'study designer')
  assert.equal(row.path, 'iconography.rules.smallWheelOpening')
  assert.equal(row.revision, 'r2')
  assert.equal(row.unit, 'source')
  assert.ok(row.evidence && row.reason && row.exception.proof)
  const idle = {...large, state:'idle'}
  assert.deepEqual(compare(f, revised, [small,large,idle]), [large,idle].map(request => ({
    request, changes:[{field:'minAperture', before:1, after:1.25}]
  })))
})

test('master and size have equal rank and constraint differences count', () => {
  const f = fixture(), {rules} = f.iconography
  rules.compact = {...rules.outline, scope:{master:'tiny'}, tolerance:0.1}
  rules.size = {...rules.outline, scope:{size:16}, tolerance:0.2}
  assert.equal(resolve(f, {...small,master:'tiny'}).diagnostics[0].code, 'conflict')
  assert.equal(compare(fixture(), f, [small,large])[0].changes[0].constraints.after.tolerance, 0.2)
})

test('recurrence suggests review and preserves rejected or kept choices', () => {
  const f = fixture(), {categories, rules} = f.iconography
  categories.van = 'road'
  rules.repeat = {...rules.small, scope:{icon:'van',size:16}}
  rules.drop = {...rules.small, status:'rejected'}
  rules.retain = {...rules.small, status:'keep'}
  const original = structuredClone(f)
  assert.deepEqual(recurring(f).suggestions, [{parent:'clearance', status:'proposed',
    paths:['iconography.rules.repeat','iconography.rules.small']}])
  assert.deepEqual(resolve(f, small).trace.filter(r => ['drop','retain'].includes(r.id)).map(r => r.outcome),
    ['ignored','ignored'])
  assert.deepEqual(f, original)
})

test('all remaining field types support typed rules', () => {
  const f = fixture(), {rules, tokens} = f.iconography
  const fields = {
    subgrid:0.25, liveArea:[-1,-1,30,30], keylinesX:[1,31], keylinesY:[2,30], strokeScale:[1,2],
    terminalExtension:1, cornerRadius:2, circleRadius:3, angles:[-30,0,30], symmetry:'vertical',
    overshoot:-0.25, continuity:'G1', exportPrecision:3
  }
  for (const [field, value] of Object.entries(fields)) {
    tokens[field] = {unit:schema.fields[field].unit, value}
    rules[field] = {...rules.outline, field, ref:field}
  }
  rules.angles.choices = [-30,0,30,90]
  rules.strokeScale.range = [0.5,2]
  assert.deepEqual(resolve(f, large).values, {...resolve(fixture(), large).values, ...fields})
})

for (const [path, edit] of [
  ['rules.outline.range', x => x.rules.outline.range = [3,1]],
  ['rules.outline.range', x => x.rules.outline.range = [3,4]],
  ['rules.outline.tolerance', x => x.rules.outline.tolerance = -1],
  ['rules.cap.choices', x => x.rules.cap.choices = ['butt']],
  ['rules.cap.enforcement', x => x.rules.cap.enforcement = 'always'],
  ['tokens.native.value[0]', x => x.tokens.native.value[0] = 0],
  ['tokens.zero.value', x => x.tokens.zero.value = 0],
  ['tokens.stem.unit', x => x.rules.cap.ref = 'stem'],
  ['rules.small.exception.parent', x => x.categories.pickup = 'sea']
]) test('reject invalid ' + path, () => {
  const f = fixture()
  edit(f.iconography)
  assert.ok(validate(f).some(d => d.path === 'iconography.' + path))
})
