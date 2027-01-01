// Only an approval that still matches the current worksheet reaches the project (issue #440), and only from a paste that
// is what the page copied; the table shows what a yes would write (issue #757).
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
import { page, problems } from './build.mjs'
import { fingerprintOf, revisionOf } from './marks.mjs'
import { reconcile, table } from './reconcile.mjs'
import { validate } from './schema.mjs'
import './places-cases.mjs' // the gate runs this file: the places of a value (T-1378)
import './assumption-cases.mjs' // and what agents assumed, and the chat (T-1379)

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
async function copyWithout(from, to, name = 'reconcile.mjs') {
  const dir = path.join(tmp, `c${n++}`)
  for (const f of ['schema.mjs', 'marks.mjs', 'reconcile.mjs']) cpSync(path.join(here, f), path.join(dir, f))
  const src = readFileSync(path.join(here, name), 'utf8')
  assert.equal(src.split(from).length, 2, `negative control: ${name} no longer holds this once: ${from}`)
  writeFileSync(path.join(dir, name), src.replace(from, () => to))
  return import(pathToFileURL(path.join(dir, 'reconcile.mjs')))
}
const without = async (...edit) => (await copyWithout(...edit)).reconcile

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
    ["!o ? 'option' : approved", '!o ? null : approved']],
  ['its id moved to a seed the page never offers on a fact field', (s) => { const f = fld(s, 'harbour-lights', 'years'); f.candidates.shift(); f.seeds = [{ id: 'contract', value: '2019–22', angle: 'a', basis: ['b'] }] }, 'option', null, true,
    ["f.kind === 'copy' ? f.seeds || [] : []", 'f.seeds || []', 'marks.mjs']],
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

// ---- What the page copies since #757: a revision in every field entry and a fingerprint of the whole.
const sign = (p) => ({ ...p, fingerprint: fingerprintOf(p) })
const mark = (p) => sign({ ...p, entries: p.entries.map((e) => (e.field === '*' ? e : { ...e, revision: revisionOf(fld(DEMO, e.record, e.field)) })) })
const OWN = entry('harbour-lights', 'heading', 'own', { value: 'Lights on the quay' })
const FLAG = { record: 'fjord-archive', field: '*', decision: 'merge', note: 'into harbour-lights' }

test('the SKILL.md example, copied from the demo page, is whole and its approval goes', () => {
  const p = JSON.parse(/```json\n([\s\S]*?)```/.exec(readFileSync(path.join(here, '..', 'SKILL.md'), 'utf8'))[1])
  assert.deepEqual(validate(FEEDBACK, p), [])
  // pinned: another hash would hold every saved draft and refuse every earlier paste
  assert.deepEqual([p.fingerprint, p.entries[0].revision, p.entries[2].revision], ['3-7kpzve', 'h1drpoxr', 'role-1'])
  const { out, sent } = run(() => {}, p)
  assert.deepEqual([out.paste.state, sent], ['whole', [p.entries[0]]])
  assert.ok(!table(DEMO, p).includes(out.paste.say))
})

test('the page carries the functions that reconcile reads the paste with', () => {
  const block = /window\.fwMarks = [\s\S]*?\}\)\(\);/.exec(page(DEMO))[0], window = {}
  new Function('window', block)(window)
  assert.equal(window.fwMarks.revisionOf(fld(DEMO, 'harbour-lights', 'years')), 'h1drpoxr')
  assert.equal(window.fwMarks.fingerprintOf(paste([YEARS])), fingerprintOf(paste([YEARS])))
})

test('an old paste, with no revision and no fingerprint, is read as before and says what was not checked', async () => {
  const relabel = (s) => { fld(s, 'harbour-lights', 'years').label = 'Years open' }, old = paste([YEARS, OWN])
  const { spec, out, sent } = run(relabel, old)
  assert.deepEqual([sent, out.disputes, out.authored[0].held, out.paste.state], [[YEARS], [], null, 'unmarked'])
  assert.match(out.paste.say, /older page.*was not checked/)
  assert.ok(table(spec, old).startsWith(out.paste.say))
  assert.deepEqual(run(relabel, old, await without('e.revision !== undefined && e.revision !== revisionOf(f)', 'e.revision !== revisionOf(f)')).sent, [])
  assert.deepEqual(run(relabel, old, await without('if (print === undefined && ', 'if (false && ')).sent, [])
})

test('every entry whose field has another revision now is a dispute, with the reason and both texts', async () => {
  const change = (s) => {
    for (const f of [...rec(s, 'harbour-lights').fields, ...rec(s, 'fjord-archive').fields]) f.label += ' now'
    fld(s, 'fjord-archive', 'role').revision = 'role-2'
    Object.assign(fld(s, 'harbour-lights', 'heading'), { status: 'decided', value: 'Quay lights' })
  }
  const p = mark(paste([YEARS, entry('harbour-lights', 'client', 'edit', { value: 'Tidewater', from: 'invoice' }), OWN, entry('harbour-lights', 'status', 'unknown'),
    entry('harbour-lights', 'descriptor', null, { note: 'ask Ines' }), entry('fjord-archive', 'years', 'drop'), ROLE]))
  const { spec, out, sent } = run(change, p)
  assert.deepEqual([sent, out.authored], [[], []])
  assert.ok(table(spec, p).includes('| Harbour Lights, Years now | (not set) | 2019–22 | changed since you looked: the field or its options changed since you looked |'))
  assert.ok(table(spec, p).includes('| Harbour Lights, Page heading now | Quay lights | Lights on the quay | changed since you looked: the field or its options changed since you looked, now “Quay lights” |'))
  assert.deepEqual(out.disputes.map((d) => [d.reason, d.earlier, d.current]), [
    ['revision', '2019–22', '2019–22'], ['revision', 'Tidewater', 'Tidewater Port Authority'], ['revision', 'Lights on the quay', 'Quay lights'], ['revision', null, 'archived'],
    ['revision', null, null], ['revision', null, null], ['revision', 'Design lead', 'Design lead']])
  assert.deepEqual(out.disputes.map((d) => d.say.replace('the field or its options changed since you looked', '…')), [
    'Harbour Lights, Years now: you approved “2019–22” (contract); …. Now: “2019–22”.', 'Harbour Lights, Client now: you wrote “Tidewater”; …. Now: “Tidewater Port Authority”.',
    'Harbour Lights, Page heading now: you wrote “Lights on the quay”; …. Now: “Quay lights”.', 'Harbour Lights, Status now: you did not know yet; …. Now: “archived”.',
    'Harbour Lights, One-line descriptor now: you left the note “ask Ines”; …. Now: no value.', 'Fjord Archive, Years now: you dropped this field; …. Now: no value.',
    'Fjord Archive, Studio\'s role now: you approved “Design lead” (profile); …. Now: “Design lead”.'])
  assert.equal(run(change, p, await without("(changed ? 'revision' : null)", 'null')).out.disputes.length, 0)
  assert.equal(run(change, p, await without('if (!approved && !changed) {', 'if (!approved) {')).out.disputes.length, 2)
})

test('a field keeps its revision when it is relabelled under its own, or its options only move', () => {
  const p = mark(paste([ROLE, YEARS]))
  assert.deepEqual(run((s) => { fld(s, 'fjord-archive', 'role').label = 'Their part'; fld(s, 'harbour-lights', 'years').candidates.reverse() }, p).sent, p.entries)
})

test('a marked entry whose field is gone is kept, and an approval with no option id is a dispute', () => {
  const p = mark(paste([OWN, { ...YEARS, from: null }]))
  const { out } = run((s) => { rec(s, 'harbour-lights').fields.pop(); fld(s, 'harbour-lights', 'years').value = 'x' }, p)
  assert.deepEqual([out.authored[0].held, out.disputes[0].reason, out.disputes[0].current], ['field', 'option', null])
})

test('a changed option is named as such although it also changes the revision', () => {
  const { out } = run((s) => { fld(s, 'harbour-lights', 'years').candidates[0].value = '2019–23' }, mark(paste([YEARS])))
  assert.deepEqual(out.disputes.map((d) => [d.reason, d.earlier, d.current]), [['value', '2019–22', '2019–23']])
})

test('a retyped value is named and nothing from the paste is sent', async () => {
  const p = mark(paste([YEARS, OWN, FLAG])), typed = clone(p); typed.entries[1].value = 'Lights on the Quay'
  assert.deepEqual(validate(FEEDBACK, typed), [])
  assert.deepEqual(run(() => {}, p).sent, [p.entries[0]])
  const { out, sent } = run(() => {}, typed)
  assert.deepEqual([sent, out.ready, out.paste.state], [[], [], 'changed'])
  assert.deepEqual([out.disputes.map((d) => d.reason), out.authored.map((a) => a.held)], [['paste'], ['paste', 'paste']])
  assert.match(out.paste.say, /changed after the copy.*save that paste unchanged/)
  assert.ok(table(DEMO, typed).startsWith(out.paste.say))
  assert.ok(table(DEMO, typed).includes('| Lights on the Quay | needs a look first: the paste is not what the page copied |'))
  assert.equal(run(() => {}, typed, await without("paste.state === 'changed' || ", '')).sent.length, 1)
})

test('any retyped part changes the fingerprint; the layout, the order of the keys and the time do not', () => {
  const p = mark(paste([YEARS, OWN], 'draft', 'client first'))
  const state = (f) => { const x = clone(p); f(x); return run(() => {}, x).out.paste.state }
  for (const f of [(x) => { x.overall.next = 'apply' }, (x) => { x.overall.note = 'Client first' }, (x) => { x.round = 2 }, (x) => { x.worksheet = 'another' }, (x) => { x.entries[0].note = '?' },
    (x) => { x.entries[0].revision = 'years-1' }, (x) => { x.entries.reverse() }, (x) => { x.entries.push(ROLE) }, (x) => { delete x.fingerprint }]) assert.equal(state(f), 'changed', String(f))
  assert.equal(state((x) => { x.entries[0] = Object.fromEntries(Object.entries(x.entries[0]).reverse()); x.capturedAt = '2026-12-11T09:00:00Z' }), 'whole')
})

test('a shortened paste is named with both counts and nothing from it is sent', async () => {
  const p = mark(paste([YEARS, OWN, ROLE])); p.entries.pop()
  const { out, sent } = run(() => {}, p)
  assert.deepEqual([sent, out.paste.state], [[], 'shortened'])
  assert.match(out.paste.say, /shortened after the copy: the page copied 3 entries, and 2 are here/)
  assert.ok(table(DEMO, p).startsWith(out.paste.say))
  assert.equal(run(() => {}, p, await without(" || paste.state === 'shortened'", '')).sent.length, 1)
  assert.equal(run(() => {}, p, await without('if (copied > entries.length) return', 'if (false) return')).out.paste.state, 'changed')
})

test('after a changed or shortened paste the table asks for a fresh copy, whatever next step the reader chose', async () => {
  const p = mark(paste([YEARS, OWN])), typed = clone(p), short = clone(p), step = (t) => /Your next step: [^.]*\./.exec(t)[0]
  typed.entries[1].value = 'Lights on the Quay'; short.entries.pop()
  assert.deepEqual([p, typed, short].map((x) => step(table(DEMO, x))), ['Your next step: apply what was approved.', 'Your next step: copy the answers from the page again.', 'Your next step: copy the answers from the page again.'])
  const asked = clone(typed); asked.overall.next = 'ask'; assert.equal(step(table(DEMO, asked)), 'Your next step: copy the answers from the page again.')
  const before = await copyWithout("broken(out.paste) ? 'copy the answers from the page again' : ", '')
  assert.equal(step(before.table(DEMO, short)), 'Your next step: apply what was approved.')
})

test('a written answer with a broken check, a note, a record flag or no value says why it needs a look', () => {
  const list = [{ ...OWN, breaks: ['no-hype'], note: 'x' }, entry('harbour-lights', 'client', 'own', { value: 'T', note: 'short form' }), entry('fjord-archive', 'role', 'own', { value: 'Lead' }),
    entry('harbour-lights', 'years', 'unknown'), entry('harbour-lights', 'status', 'drop'), entry('harbour-lights', 'descriptor', 'own', { value: 'Signs' }), FLAG]
  assert.deepEqual(run(() => {}, mark(paste(list))).out.authored.map((a) => a.why), ['breaks', 'note', 'record', 'empty', null, null, null])
})

test('a note comes first in the table and holds its answer back', async () => {
  const p = mark(paste([{ ...YEARS, note: 'or is it 2023?' }, { ...OWN, note: 'too long?' }])), held = (t) => t.split('\n').filter((l) => l.includes('needs a look first: it has a note')).length
  assert.ok(table(DEMO, p).startsWith('Notes and flags:\n\n- Harbour Lights, Years: “or is it 2023?”\n- Harbour Lights, Page heading: “too long?”\n'))
  assert.deepEqual([held(table(DEMO, p)), run(() => {}, p).sent], [2, []])
  const other = await copyWithout("e.note ? 'note' : ", '')
  assert.deepEqual([held(other.table(DEMO, p)), other.reconcile(DEMO, p).apply.length], [0, 1])
})

test('the table: the paste, notes and flags first, then value today, your answer and what happens', () => {
  const spec = clone(DEMO); Object.assign(fld(spec, 'harbour-lights', 'heading'), { status: 'decided', value: 'Quay | *lights*' })
  fld(spec, 'harbour-lights', 'client').candidates[0].value = 'Tidewater Ltd'
  const p = mark(paste([YEARS, entry('harbour-lights', 'client', 'approve', { value: 'Tidewater Port Authority', from: 'invoice' }), entry('harbour-lights', 'status', 'own', { value: 'archived' }),
    entry('harbour-lights', 'descriptor', 'own', { value: 'A seamless\nroute', breaks: ['no-hype'] }), { ...OWN, value: 'Lights <b> &amp; quay' },
    FLAG, entry('fjord-archive', 'years', 'unknown'), entry('fjord-archive', 'role', null, { note: 'ask Ines' })], 'apply', 'client first'))
  assert.equal(table(spec, p), `Notes and flags:

- Overall: “client first”
- Fjord Archive, whole record: merge, “into harbour-lights”
- Fjord Archive, Studio's role: “ask Ines”

Nothing is written yet: 2 will change, 1 changed since you looked, 3 need a look first. Your next step: apply what was approved.

| Field | Value today | Your answer | What happens |
|---|---|---|---|
| Harbour Lights, Years | (not set) | 2019–22 | will change |
| Harbour Lights, Client | (not set) | Tidewater Port Authority | changed since you looked: that option now says something else, now “Tidewater Ltd” |
| Harbour Lights, One-line descriptor | (not set) | A seamless ↵ route | needs a look first: it breaks no-hype |
| Harbour Lights, Page heading | Quay \\| \\*lights\\* | Lights \\<b> \\&amp; quay | will change |
| Fjord Archive, Years | (not set) | (don’t know yet) | needs a look first: its record has a flag or a note |
| Fjord Archive, Studio's role | (not set) | (note only) | needs a look first: it has a note |

Same as today, nothing to write: Harbour Lights, Status.
Open fields with no answer: 1.
Not looked at: the project’s own files. “Value today” is what the worksheet file says.`)
})

test('the table names what is gone, dropped or from elsewhere, and a paste with no answers has no rows', () => {
  const spec = clone(DEMO), says = (p, s = spec) => table(s, p).split('\n').filter((l) => /^(\| [HFfg]|-|Same|Notes|Nothing)/.test(l))
  fld(spec, 'harbour-lights', 'years').status = 'dropped'; fld(spec, 'harbour-lights', 'heading').status = 'dropped'
  const NONE = 'Notes and flags: none.', sum = (a, b, c, next = 'apply what was approved') => `Nothing is written yet: ${a} will change, ${b} changed since you looked, ${c} ${c === 1 ? 'needs' : 'need'} a look first. Your next step: ${next}.`
  assert.deepEqual(says(paste([entry('harbour-lights', 'years', 'drop'), entry('harbour-lights', 'client', 'drop'), OWN])), [NONE, sum(2, 0, 0), '| Field | Value today | Your answer | What happens |',
    '| Harbour Lights, Client | (not set) | (drop this field) | will change |', '| Harbour Lights, Page heading | (dropped) | Lights on the quay | will change |', 'Same as today, nothing to write: Harbour Lights, Years.'])
  assert.deepEqual(says(paste([entry('gone', 'x', 'own', { value: 'Kept' }), { record: 'gone', field: '*', decision: 'drop', note: '' }], 'ask')), ['Notes and flags:', '- gone, whole record: drop, the record is gone', sum(0, 1, 0, 'ask the rest in chat'),
    '| Field | Value today | Your answer | What happens |', '| gone, x | (gone) | Kept | changed since you looked: the record is gone |'])
  assert.deepEqual(says(paste([ROLE, OWN]), { ...DEMO, worksheet: 'another' }).slice(3), ['| Fjord Archive, Studio\'s role | (not set) | Design lead | needs a look first: the paste is from another worksheet |',
    '| Harbour Lights, Page heading | (not set) | Lights on the quay | needs a look first: the paste is from another worksheet |'])
  assert.deepEqual(says(paste([ROLE]), { ...DEMO, round: 2 }).slice(3), ['| Fjord Archive, Studio\'s role | (not set) | Design lead | changed since you looked: the paste is from another round |'])
  assert.deepEqual(says(paste([OWN, OWN]), DEMO)[3], '| Harbour Lights, Page heading | (not set) | Lights on the quay | needs a look first: the paste answers this field more than once |')
  assert.deepEqual(says(paste([ROLE, { ...FLAG, note: '' }])).at(-1), '| Fjord Archive, Studio\'s role | (not set) | Design lead | needs a look first: its record has a flag or a note |')
  assert.deepEqual(says(paste([entry('fjord-archive', 'years', 'unknown')])).at(-1), '| Fjord Archive, Years | (not set) | (don’t know yet) | needs a look first: no value to write |')
  // the same value as today is still shown when it has a note, is from another round, or the field is open
  const status = entry('harbour-lights', 'status', 'own', { value: 'archived' })
  assert.deepEqual(says(paste([{ ...status, note: 'sure?' }])).slice(1), ['- Harbour Lights, Status: “sure?”', sum(0, 0, 1), '| Field | Value today | Your answer | What happens |', '| Harbour Lights, Status | archived | archived | needs a look first: it has a note |'])
  assert.deepEqual(says(paste([{ ...status, note: 'sure?' }]), { ...DEMO, round: 2 }).slice(1, 3), ['- Harbour Lights, Status: “sure?”', sum(0, 1, 0)])
  assert.deepEqual(says(paste([status]), { ...DEMO, round: 2 }).at(-1), '| Harbour Lights, Status | archived | archived | changed since you looked: the paste is from another round |')
  const open = clone(DEMO); fld(open, 'harbour-lights', 'status').status = 'open'
  assert.deepEqual(says(paste([status]), open).at(-1), '| Harbour Lights, Status | archived | archived | will change |')
  assert.deepEqual(says(paste([{ ...YEARS, from: 'gone' }]), DEMO).at(-1), '| Harbour Lights, Years | (not set) | 2019–22 | changed since you looked: that option is gone |')
  const all = DEMO.records.flatMap((r) => r.fields.filter((f) => f.id !== 'status').map((f) => entry(r.id, f.id, 'unknown')))
  assert.match(table(DEMO, paste(all.slice(1))), /\nOpen fields with no answer: 1\.\n/); assert.doesNotMatch(table(DEMO, paste(all)), /Open fields/)
  const odd = 'a\\b|c<d*e_f`g[h~i & j &#38; k\r\nl\rm\nn'
  assert.deepEqual(says(paste([{ ...OWN, value: odd }]), DEMO).at(-1), '| Harbour Lights, Page heading | (not set) | a\\\\b\\|c\\<d\\*e\\_f\\`g\\[h\\~i & j \\&#38; k ↵ l ↵ m ↵ n | will change |')
  assert.deepEqual(says(paste([], null)), [NONE, sum(0, 0, 0, 'none chosen')])
  assert.deepEqual(['draft', 'review'].map((x) => says(paste([], x))[1]), [sum(0, 0, 0, 'draft more for the flagged fields'), sum(0, 0, 0, 'review the approved copy')])
})

test('the command prints the table, and names a paste that breaks off or lost a part the schema needs', () => {
  const f = path.join(tmp, 'table.json'), cli = path.join(here, 'reconcile.mjs'), demo = path.join(here, '..', 'assets', 'demo.worksheet.json')
  const p = mark(paste([YEARS, OWN])), go = (text, ...flags) => { writeFileSync(f, text); return spawnSync('node', [cli, ...flags, demo, f], { encoding: 'utf8' }) }
  assert.equal(go(JSON.stringify(p), '--table').stdout, table(DEMO, p) + '\n')
  const cut = go(JSON.stringify(p).slice(0, -40), '--table')
  assert.deepEqual([cut.status, cut.stdout], [1, '']); assert.match(cut.stderr, /^.*This paste breaks off or was changed after the copy/)
  const { overall, ...lost } = p, changed = go(JSON.stringify(lost)), { entries, ...none } = p, short = go(JSON.stringify(none))
  assert.deepEqual([changed.status, short.status], [1, 1])
  assert.match(changed.stderr, /^.*This paste was changed after the copy[\s\S]*missing overall/)
  assert.match(short.stderr, /^.*This paste was shortened after the copy: the page copied 2 entries, and 0 are here[\s\S]*missing entries/)
  assert.equal(go('null').status, 1)
  const hole = go(JSON.stringify(paste([null]))); assert.match(hole.stderr, /entries\[0\]/); assert.doesNotMatch(hole.stderr, /This paste/)
  const absent = spawnSync('node', [cli, demo, path.join(tmp, 'absent.json')], { encoding: 'utf8' }); assert.equal(absent.status, 1); assert.doesNotMatch(absent.stderr, /This paste/)
  const old = go(JSON.stringify({ ...paste([YEARS]), round: 0 })); assert.doesNotMatch(old.stderr, /This paste/)
  writeFileSync(f, '{'); const spec = spawnSync('node', [cli, f, f], { encoding: 'utf8' }); assert.equal(spec.status, 1); assert.doesNotMatch(spec.stderr, /This paste/)
})

test('the starter spec builds and a whole copy can still leave half the fields open', () => {
  const guide = readFileSync(path.join(here, '..', 'SKILL.md'), 'utf8')
  const example = guide.split('## The spec')[1].split('## Build and publish')[0].match(/```(?:json)?\n([\s\S]*?)```/)
  assert.ok(example, 'missing starter spec')
  const spec = JSON.parse(example[1])
  assert.deepEqual(problems(spec), [])
  const record = spec.records[0], first = record.fields[0]
  record.fields = Array.from({ length: 12 }, (_, i) => ({ ...first, id: first.id + i }))
  assert.deepEqual(problems(spec), [])
  for (const n of [6, 12]) {
    const entries = record.fields.slice(0, n).map(f => entry(record.id, f.id, 'approve', {
      revision: revisionOf(f), from: f.candidates[0].id, value: f.candidates[0].value
    }))
    const feedback = { ...paste(entries), worksheet: spec.worksheet }
    feedback.fingerprint = fingerprintOf(feedback)
    const result = reconcile(spec, feedback)
    assert.equal(result.paste.state, 'whole')
    assert.deepEqual(result.apply, entries)
    assert.equal(table(spec, feedback).includes('Open fields with no answer: 6.'), n === 6)
  }
})
