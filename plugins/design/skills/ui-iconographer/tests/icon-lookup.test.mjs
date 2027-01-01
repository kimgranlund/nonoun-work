import { test } from 'node:test'
import assert from 'node:assert/strict'
import { lookup, referencesFor, transit } from '../scripts/icon-lookup.mjs'

const context = { family: 'Transit study', revision: 'r1', style: 'outline', size: 16, state: 'rest', sharePaths: true }
const query = { term: 'ute', locale: 'en-AU', part: { id: 'wheel', revision: 1 }, confusableWith: 'open-truck' }
const ids = rows => rows.map(row => row.id)
const empty = { meaning: [], construction: [], confusion: [] }

test('all three searches give stable evidence in either catalogue order', () => {
  const reversed = { concepts: [...transit.concepts].reverse(), drawings: [...transit.drawings].reverse() }
  for (const size of [16, 32]) {
    const result = referencesFor('r1', size)
    assert.deepEqual(lookup(reversed, {...context,size}, query), result)
    assert.deepEqual(ids(result.meaning), ['pickup'])
    assert.match(result.meaning[0].reason, /synonym matches ute/)
    assert.match(result.meaning[0].cue, /Open bed/)
    assert.deepEqual(ids(result.construction), ['bicycle','bus','pickup','van'])
    assert.equal(result.construction[0].reason, 'Shares wheel revision 1')
    assert.deepEqual(ids(result.confusion), ['van'])
    assert.match(result.confusion[0].reason, /Pickup can resemble Van/)
    assert.match(result.confusion[0].cue, /Roof/)
    for (const row of Object.values(result).flat()) {
      assert.equal(row.sourceId, row.id)
      assert.match(row.sourcePath, /^scripts\//)
    }
  }
})

test('ambiguous categories retain both candidates and rank behind exact names', () => {
  const data = structuredClone(transit)
  const search = () => lookup(data, context, { term: ' Cargo Vehicle ' }).meaning
  assert.deepEqual(ids(search()), ['pickup','van'])
  data.concepts.find(c => c.id === 'closed-van').name = 'Cargo vehicle'
  assert.deepEqual(ids(search()), ['van','pickup'])
  assert.deepEqual(search().map(row => row.reason), ['name matches cargo vehicle','category matches cargo vehicle'])
})

test('missing evidence, retired terms, API aliases and control names stay out', () => {
  const data = structuredClone(transit)
  Object.assign(data.drawings[0], { aliases: ['road-object'], accessibleName: 'Choose vehicle' })
  for (const term of ['utility truck','road-object','Choose vehicle','ute','lorry'])
    assert.deepEqual(lookup(data, context, { term, locale: 'en-US' }), empty)
  assert.deepEqual(lookup(data, context, {part:{id:'wheel',revision:2},confusableWith:'unknown'}), empty)
  assert.deepEqual(referencesFor('r0',16), empty)
  assert.deepEqual(referencesFor('r1',24), empty)
})

test('an exact name cannot admit a draft or a drawing from another context', () => {
  const data = structuredClone(transit)
  data.concepts.push({...data.concepts[0], id: 'other', name: 'Ute'})
  for (const [id,value] of Object.entries({
    family:'Other', revision:'r0', style:'solid', sizes:[32], state:'selected', status:'draft'
  })) data.drawings.push({...data.drawings[0], concept:'other', id, [id]:value})
  assert.deepEqual(lookup(data, context, query), referencesFor('r1',16))
  data.drawings.find(d => d.id === 'van').status = 'draft'
  assert.deepEqual(lookup(data,context,query).confusion, [])
})

test('source paths require both permissions across all result groups', () => {
  const data = structuredClone(transit)
  for (const drawing of data.drawings) delete drawing.sharePath
  for (const result of [lookup(data,context,query), lookup(transit,{...context,sharePaths:false},query)]) {
    for (const row of Object.values(result).flat()) {
      assert.ok(row.sourceId)
      assert.equal('sourcePath' in row, false)
    }
  }
  data.drawings.push(data.drawings[0])
  assert.throws(() => lookup(data,context,query), /Duplicate/)
})
