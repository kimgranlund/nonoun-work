import test from 'node:test'
import assert from 'node:assert/strict'
import {compareRelease, migrationExample, releaseTrial} from '../scripts/icon-lifecycle.mjs'

const svg = '<svg viewBox="0 0 32 32"><path d="M2 2H8" stroke="currentColor"/></svg>'
const example = () => migrationExample(svg)
const codes = report => report.diagnostics.map(d => d.code).sort()

test('rename, stale consumer, early retirement and rejected output, then migrate', () => {
  const {blocked, clean} = releaseTrial(svg)
  assert.deepEqual(codes(blocked), ['expired-exception','premature-removal','stale-consumer','stale-file','unapproved-output'])
  assert.equal(blocked.ok, false)
  assert.equal(clean.ok, true)
  assert.deepEqual(codes(clean), [])
  assert.deepEqual(clean.changes.map(c => [c.id,c.field,c.impact]),
    [['pickup','name','compatible'],['pickup','aliases','compatible']])
  assert.equal(clean.rejected[0].proposal, 'window')
  assert.deepEqual(clean.consumers.map(c => c.renderer), ['svg','mask'])
  assert.equal(clean.consumers[0].rules.find(r => r.field === 'wheelRadius').id, 'tyre')
  assert.equal(blocked.consumers[0].release, 2)
  assert.deepEqual(releaseTrial(svg), {blocked,clean})
})

for (const [code, mutate] of [
  ['alias-cycle', r => r.aliases[1].replacement = 'truck'],
  ['replacement', r => r.aliases[1].replacement = 'missing'],
  ['replacement', (r,d) => d.deprecation = {reason:'obsolete',replacement:'van',remove:5}],
  ['id-change', (r,d) => d.id = 'van'],
  ['mapping-collision', (r,d) => r.drawings.push({...d,id:'van',name:'van'})],
  ['missing-alias', r => r.aliases.pop()],
  ['premature-removal', r => r.drawings = []],
  ['family-approval', r => r.familyDecision = 'proposed'],
  ['drawing-approval', (r,d) => d.review.decision = 'proposed'],
  ['drawing-approval', (r,d) => d.svg += ' '],
  ['stale-file', (r,d) => d.files[0].content = svg.replace('M2','M3')],
  ['missing-file', (r,d) => d.files.pop()],
  ['provenance', (r,d) => d.licence = ''],
  ['expired-exception', (r,d) => { r.events = ['redraw']; d.exceptions = [{event:'redraw',owner:'team'}] }],
  ['open-checks', (r,d) => d.review.openChecks.push('test on device')],
  ['size-decision', (r,d) => d.review.entry = {decision:'keep', reviews:[{sizePx:32,decision:'revise'}]}],
  ['accessibility', r => delete r.usages[0].accessibleName],
  ['rtl', (r,d) => d.direction = 'directional'],
  ['missing-consumer', r => r.usages.pop()],
  ['stale-consumer', r => r.usages[0].verification = 'pending']
]) test('detect ' + code, () => {
  const {before,clean} = example()
  mutate(clean,clean.drawings[0])
  const original = structuredClone({before,clean})
  const report = compareRelease(before,clean)
  assert.ok(codes(report).includes(code))
  assert.deepEqual({before,clean}, original)
})

test('classify each dimension by policy and scope component impact to the affected master', () => {
  const {before,clean} = example()
  const d = clean.drawings[0]
  d.svg += ' '
  d.meaning = 'Delivery truck'
  d.sizes.push(16)
  d.states.push('idle')
  d.direction = 'directional'
  d.dependencies.wheel++
  d.tokens.stroke++
  d.files[0].path = 'new.svg'
  clean.family.iconography.tokens.stem.value = 3
  clean.usages[0].master = 'large'
  const result = compareRelease(before,clean,[{id:'pickup',master:'large',state:'charging'}])
  assert.deepEqual(result.changes.map(c => c.field), [
    'name','geometry','meaning','sizes','states','direction','dependencies','tokens','files','aliases','component'
  ])
  assert.equal(result.changes.find(c => c.field === 'meaning').impact,'breaking')
  assert.equal(result.changes.find(c => c.field === 'geometry').impact,'review')
  assert.ok(result.consumers[0].fields.includes('component'))
  assert.ok(!result.consumers[1].fields.includes('component'))
  assert.ok(result.consumers[1].fields.includes('rules'))
})
