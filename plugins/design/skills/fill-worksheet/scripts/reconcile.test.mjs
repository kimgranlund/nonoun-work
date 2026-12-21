// Only an approval that still matches the current worksheet reaches the project (issue #440).
//   node --test scripts/reconcile.test.mjs
// The adapter is a spy: it keeps what it is given and writes nothing. Each mismatch also runs against a copy of
// reconcile.mjs with that one comparison removed, which must let the approval through (the negative control).
import assert from 'node:assert/strict'
import { execFileSync, spawnSync } from 'node:child_process'
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { after, test } from 'node:test'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { problems } from './build.mjs'
import { reconcile } from './reconcile.mjs'
import { validate } from './schema.mjs'

const here = path.dirname(fileURLToPath(import.meta.url))
const read = (...p) => JSON.parse(readFileSync(path.join(here, '..', ...p), 'utf8'))
const DEMO = read('assets', 'demo.worksheet.json'), FEEDBACK = read('schemas', 'feedback.schema.json')
const clone = (x) => JSON.parse(JSON.stringify(x))
const tmp = mkdtempSync(path.join(os.tmpdir(), 'fill-worksheet-reconcile-'))
after(() => rmSync(tmp, { recursive: true, force: true }))

const entry = (record, field, decision, more = {}) => ({ record, field, decision, value: null, from: null, refs: [], breaks: [], note: '', ...more })
const YEARS = entry('harbour-lights', 'years', 'approve', { value: '2019–22', from: 'contract' })
const ROLE = entry('fjord-archive', 'role', 'approve', { value: 'Design lead', from: 'profile', refs: [{ dictionary: 'roles', id: 'r-design-lead', text: 'Design lead' }] })
const paste = (entries, next = 'apply', note = '') => ({ skill: 'fill-worksheet', schema: 1, worksheet: DEMO.worksheet, round: 1, entries, overall: { next, note }, capturedAt: '2026-12-10T14:02:11.000Z' })
const rec = (s, id) => s.records.find((r) => r.id === id)
const fld = (s, r, f) => rec(s, r).fields.find((x) => x.id === f)

// the project's side: the spy gets each entry of `apply`, nothing else
function run(change, feedback, by = reconcile) {
  const spec = clone(DEMO); change(spec)
  const before = JSON.stringify([spec, feedback]), sent = []
  const out = by(spec, feedback)
  assert.equal(JSON.stringify([spec, feedback]), before, 'reconcile changed its input')
  for (const e of out.apply) sent.push(e)
  return { spec, out, sent }
}
let n = 0
async function without(from, to) {
  const dir = path.join(tmp, `c${n++}`), file = path.join(dir, 'reconcile.mjs')
  cpSync(path.join(here, 'schema.mjs'), path.join(dir, 'schema.mjs'))
  const src = readFileSync(path.join(here, 'reconcile.mjs'), 'utf8')
  assert.ok(src.includes(from), `negative control: reconcile.mjs no longer holds ${from}`)
  writeFileSync(file, src.replace(from, to))
  return (await import(pathToFileURL(file))).reconcile
}

test('the unchanged worksheet sends the approval as it was copied', () => {
  const { out, sent } = run(() => {}, paste([YEARS, ROLE]))
  assert.deepEqual(sent, [YEARS, ROLE])
  assert.deepEqual([out.disputes, out.confirm, out.authored], [[], [], []])
})

test('the #440 paste passes the schema, and the old reading (take the option by its id) sends an unseen value', () => {
  const p = paste([YEARS]), { spec, out, sent } = run((s) => { fld(s, 'harbour-lights', 'years').candidates[0].value = '2019–23' }, p)
  assert.deepEqual([problems(spec), validate(FEEDBACK, p)], [[], []])
  const byId = p.entries.map((e) => fld(spec, e.record, e.field).candidates.find((o) => o.id === e.from).value)
  assert.deepEqual(byId, ['2019–23']) // what the instructions before #440 wrote
  assert.deepEqual(sent, [])
  assert.deepEqual([out.disputes[0].earlier, out.disputes[0].current], ['2019–22', '2019–23'])
  assert.match(out.disputes[0].say, /Harbour Lights, Years: .*“2019–22”.*“2019–23”/)
})

// name, change to the spec, reason, what the option says now, whether an unrelated approval still goes, the control
const CASES = [
  ['its text changed', (s) => { fld(s, 'harbour-lights', 'years').candidates[0].value = '2019–23' }, 'value', '2019–23', true,
    ['o.value !== entry.value', 'false']],
  ['the option was removed', (s) => { fld(s, 'harbour-lights', 'years').candidates.shift() }, 'option', null, true,
    ["!o ? 'option' : o.value !== entry.value", "!o ? null : o.value !== entry.value"]],
  ['its id moved to a seed the page never offers on a fact field', (s) => { const f = fld(s, 'harbour-lights', 'years'); f.candidates.shift(); f.seeds = [{ id: 'contract', value: '2019–22', angle: 'a', basis: ['b'] }] }, 'option', null, true,
    ["f.kind === 'copy' ? f.seeds || [] : []", 'f.seeds || []']],
  ['the field was removed', (s) => { rec(s, 'harbour-lights').fields.shift() }, 'field', null, true, null],
  ['the record was removed', (s) => { s.records.shift() }, 'record', null, true, null],
  ['the round moved on', (s) => { s.round = 2 }, 'round', '2019–22', false, ["feedback.round !== spec.round ? 'round' : null", 'null']],
  ['the worksheet is another one', (s) => { s.worksheet = 'another' }, 'worksheet', '2019–22', false, ["feedback.worksheet !== spec.worksheet ? 'worksheet' : ", '']],
]
for (const [name, change, reason, current, others, control] of CASES) {
  test(`an approval is held when ${name}`, async () => {
    const { out, sent } = run(change, paste([YEARS, ROLE]))
    assert.deepEqual(sent, others ? [ROLE] : [])
    const d = out.disputes.find((x) => x.entry.field === 'years')
    assert.deepEqual([d.entry, d.reason, d.earlier, d.current], [YEARS, reason, '2019–22', current])
    assert.ok(d.say.includes('“2019–22”') && d.say.includes(current === null ? 'nothing under that id' : `“${current}”`), d.say)
    // a removed field or record needs no control of its own: with no option left there is nothing to match
    if (control) assert.ok(run(change, paste([YEARS, ROLE]), await without(...control)).sent.some((e) => e.field === 'years'), 'the control still held it')
  })
}

test('a paste that answers one field twice sends neither', () => {
  const { out, sent } = run(() => {}, paste([YEARS, { ...YEARS, value: '2019–21', from: 'old-site' }, ROLE]))
  assert.deepEqual(sent, [ROLE])
  assert.deepEqual(out.disputes.map((d) => d.reason), ['repeated', 'repeated'])
})

test('edits, written text, drops, notes and record flags are kept as the reader left them', () => {
  const list = [
    entry('harbour-lights', 'client', 'edit', { value: 'Tidewater (TPA)', from: 'invoice', note: 'short form' }),
    entry('harbour-lights', 'heading', 'own', { value: 'Lights on the quay' }),
    entry('harbour-lights', 'years', null, { note: 'ask Ines' }), entry('fjord-archive', 'years', 'drop'), entry('fjord-archive', 'gone', 'own', { value: 'Kept text' }),
    { record: 'fjord-archive', field: '*', decision: 'merge', note: 'into harbour-lights' },
  ]
  assert.deepEqual(validate(FEEDBACK, paste(list)), [])
  const { out, sent } = run((s) => { fld(s, 'harbour-lights', 'client').candidates[0].value = 'Tidewater Ltd' }, paste(list, 'apply', 'client first'))
  assert.deepEqual([sent, out.disputes, out.note], [[], [], 'client first'])
  assert.deepEqual(out.authored.map((a) => a.entry), list)
  assert.deepEqual(out.authored.map((a) => a.held), [null, null, null, null, 'field', null])
  assert.deepEqual(out.authored[0].origin, { id: 'invoice', current: 'Tidewater Ltd' })
  const gone = run((s) => { fld(s, 'harbour-lights', 'client').candidates = []; s.round = 2 }, paste(list)).out.authored
  assert.deepEqual([gone[0].entry, gone[0].origin, gone[0].held], [list[0], { id: 'invoice', current: null }, 'round'])
})

test('an approval that breaks a check, carries a note or sits in a flagged record waits for a look', () => {
  const broken = entry('harbour-lights', 'descriptor', 'approve', { value: 'A seamless route from gate to quay, at half the walk', from: 'changed', breaks: ['no-hype'] })
  const noted = { ...YEARS, note: 'or is it the other one?' }, flag = { record: 'fjord-archive', field: '*', decision: 'drop', note: '' }
  const { out, sent } = run(() => {}, paste([broken, noted, ROLE, flag]))
  assert.deepEqual(sent, [])
  assert.deepEqual(out.confirm, [{ entry: broken, why: 'breaks' }, { entry: noted, why: 'note' }, { entry: ROLE, why: 'record' }])
})

test('nothing is sent unless the reader chose Apply', async () => {
  for (const next of [null, 'draft', 'ask', 'review']) {
    const { out, sent } = run(() => {}, paste([YEARS], next))
    assert.deepEqual([sent, out.ready], [[], [YEARS]])
  }
  assert.equal(run(() => {}, paste([YEARS], null), await without("if (out.next === 'apply') ", '')).sent.length, 1)
})

test('the command prints the result, and refuses a paste the schema refuses', () => {
  const f = path.join(tmp, 'feedback.json'), cli = path.join(here, 'reconcile.mjs'), demo = path.join(here, '..', 'assets', 'demo.worksheet.json')
  writeFileSync(f, JSON.stringify(paste([YEARS])))
  assert.deepEqual(JSON.parse(execFileSync('node', [cli, demo, f], { encoding: 'utf8' })).apply, [YEARS])
  writeFileSync(f, JSON.stringify({ ...paste([YEARS]), round: 0 }))
  const r = spawnSync('node', [cli, demo, f], { encoding: 'utf8' })
  assert.deepEqual([r.status, r.stdout], [1, '']); assert.match(r.stderr, /round/)
})
