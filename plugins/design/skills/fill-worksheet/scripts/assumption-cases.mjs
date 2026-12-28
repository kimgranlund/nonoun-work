// "Is this right?" and the short way in the chat, checked without a browser (T-1379). reconcile.test.mjs, which the gate
// runs, imports it. What the page shows and copies is checked in a browser, by check.mjs.
//   node --test scripts/reconcile.test.mjs
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { after, test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { page, problems } from './build.mjs'
import { fingerprintOf, guessOf, optionsOf, revisionOf } from './marks.mjs'
import { marked, reconcile, table } from './reconcile.mjs'
import { validate } from './schema.mjs'

const file = (p) => fileURLToPath(new URL('../' + p, import.meta.url)), text = (p) => readFileSync(file(p), 'utf8')
const json = (p) => JSON.parse(/```json\n([\s\S]*?)```/.exec(text(p))[1])
const FEEDBACK = JSON.parse(text('schemas/feedback.schema.json')), SPEC = json('references/assumptions.md'), CHAT = json('references/in-chat.md')
const clone = (x) => JSON.parse(JSON.stringify(x))
const tmp = mkdtempSync(path.join(os.tmpdir(), 'fill-worksheet-assumption-'))
after(() => rmSync(tmp, { recursive: true, force: true }))

const guess = (id, says) => ({ id, label: id[0].toUpperCase() + id.slice(1), kind: 'assumption', says, sure: 'low', source: 'Checkout', alternatives: [{ id: 'other', value: 'Another way.' }] })
// the spec behind the example in references/in-chat.md
const SHOP = { schema: 1, worksheet: 'shop-short', title: 'Shop', round: 1, records: [{ id: 'shop', label: 'Shop', fields: [
  { id: 'opened', label: 'Opened', kind: 'fact', candidates: [{ id: 'register', value: '2021', source: 'Trade register' }] },
  guess('guest-orders', 'A guest can order without an account.'), guess('returns', 'Returns are free for 14 days.'), guess('newsletter', 'The newsletter goes out on Mondays.')] }] }
const [OPENED, KEEP, CHANGE, WRONG] = CHAT.entries
const paste = (entries, next = 'apply') => ({ ...CHAT, entries, overall: { next, note: '' } })
const rows = (t) => t.split('\n').filter((l) => l.startsWith('| Shop'))

test('the example in references/assumptions.md builds, and the four keys of an assumption are each needed', () => {
  assert.deepEqual(problems(SPEC), [])
  const f = (s) => s.records[0].fields[0]
  assert.deepEqual([f(SPEC).kind, f(SPEC).alternatives.length], ['assumption', 2])
  for (const k of ['says', 'sure', 'source', 'alternatives']) { const s = clone(SPEC); delete f(s)[k]; assert.deepEqual(problems(s), [`orders/guest-orders: an assumption needs ${k}`]) }
  const one = (more, want) => { const s = clone(SPEC); Object.assign(f(s), more); const out = problems(s); assert.equal(out.length, 1, String(out)); assert.match(out[0], want) }
  one({ says: '' }, /says: shorter/); one({ sure: 'maybe' }, /sure: must be one of "low", "medium", "high"/); one({ source: '' }, /source: shorter/)
  for (const sure of ['low', 'medium', 'high']) { const s = clone(SPEC); f(s).sure = sure; assert.deepEqual(problems(s), []) }
  one({ alternatives: 'x' }, /alternatives: expected array/); one({ alternatives: [] }, /alternatives: fewer than 1/)
  one({ alternatives: [{ value: 'x' }] }, /missing id/); one({ alternatives: [{ id: 'a' }] }, /missing value/); one({ alternatives: [{ id: 'a', value: 'x', best: true }] }, /unknown key best/)
  one({ alternatives: [{ id: 'a b', value: 'x' }] }, /id: does not match/); one({ alternatives: [{ id: 'a', value: '' }] }, /value: shorter/); one({ alternatives: ['x'] }, /expected object/)
  one({ alternatives: [{ id: 'a', value: 'x' }, { id: 'a', value: 'y' }] }, /the option id a repeats/); one({ alternatives: [{ id: 'says', value: 'x' }] }, /the option id says repeats/)
})

test('a kind of field takes no key of another kind', () => {
  const only = (field) => problems({ ...SPEC, rules: [], dictionaries: {}, records: [{ id: 'r', label: 'R', fields: [field] }] })
  const more = { candidates: [], seeds: [], noSeeds: 'x', dictionaries: [], rules: [], constraints: {}, places: [{ label: 'a', width: 1, lines: 1 }] }
  for (const k of ['candidates', 'seeds', 'noSeeds', 'dictionaries', 'rules', 'constraints', 'places']) assert.deepEqual(only({ ...guess('f', 'x'), [k]: more[k] }), [`r/f: ${k} does not belong to a field of kind assumption`])
  const own = guess('f', 'x')
  for (const k of ['says', 'sure', 'source', 'alternatives']) {
    assert.deepEqual(only({ id: 'f', label: 'F', kind: 'fact', [k]: own[k] }), [`r/f: ${k} does not belong to a field of kind fact`])
    assert.deepEqual(only({ id: 'f', label: 'F', kind: 'copy', noSeeds: 'x', [k]: own[k] }), [`r/f: ${k} does not belong to a field of kind copy`])
  }
  assert.deepEqual(only({ id: 'f', label: 'F', kind: 'fact', candidates: [1, 2].map((n) => ({ id: 'a', value: String(n), source: 'x' })) }), ['r/f: the option id a repeats'])
  assert.deepEqual(only({ id: 'f', label: 'F', kind: 'copy', seeds: [1, 2].map((n) => ({ id: 'a', value: String(n), angle: String(n), basis: ['b'] })) }), ['r/f: the option id a repeats'])
})

test('the feedback schema takes the three answers to an assumption, and a reason that says something', () => {
  const says = (e) => validate(FEEDBACK, paste([e]))
  for (const e of [KEEP, CHANGE, WRONG, { ...CHANGE, from: 'other' }, { ...WRONG, revision: 'h1', note: 'x' }]) assert.deepEqual(says(e), [])
  const bad = (e, want) => { const out = says(e); assert.equal(out.length, 1, JSON.stringify(e)); assert.match(out[0], want) }
  bad({ ...KEEP, decision: 'confirmed' }, /decision: must be one of .*"confirmed from a guess", "changed", "wrong question", null/)
  bad({ ...WRONG, reason: ' ' }, /reason: does not match/); bad({ ...WRONG, reason: null }, /reason: expected string/)
})

test('the page data: the page reads a saved choice as the same answer, with the same revision, as reconcile does', () => {
  const html = page(SHOP), window = {}
  new Function('window', /window\.fwMarks = [\s\S]*?\}\)\(\);/.exec(html)[0])(window)
  const spec = JSON.parse(/id="fw-spec">([\s\S]*?)<\/script>/.exec(html)[1]), f = spec.records[0].fields[2], m = window.fwMarks
  assert.deepEqual([m.KEPT, m.CHANGED, m.WRONG], ['confirmed from a guess', 'changed', 'wrong question'])
  assert.deepEqual([m.revisionOf(f), m.optionsOf(f)], [revisionOf(SHOP.records[0].fields[2]), optionsOf(SHOP.records[0].fields[2])])
  for (const of of [m.guessOf, guessOf]) {
    const says = (s) => of(f, s)
    assert.deepEqual(says({ choice: 'opt:says', text: 'x', reason: 'y' }), { decision: 'confirmed from a guess', value: 'Returns are free for 14 days.', from: 'says' })
    assert.deepEqual(says({ choice: 'opt:other' }), { decision: 'changed', value: 'Another way.', from: 'other' })
    assert.deepEqual(says({ choice: 'own', text: ' 30 days.', reason: 'y' }), { decision: 'changed', value: ' 30 days.', from: null })
    assert.deepEqual(says({ choice: 'wrong', text: 'x', reason: 'No returns.' }), { decision: 'wrong question', value: null, from: null, reason: 'No returns.' })
    for (const s of [{ choice: null, text: 'x', reason: 'y' }, { choice: 'own' }, { choice: 'own', text: ' ', reason: 'y' }, { choice: 'wrong' }, { choice: 'wrong', text: 'x', reason: ' ' }, { choice: 'unknown', text: 'x', reason: 'y' }, { choice: 'opt:gone' }]) assert.equal(says(s), null, JSON.stringify(s))
  }
})

test('a reworded sentence or alternative is another revision; how sure the agent is and the source are not', () => {
  const f = guess('returns', 'Returns are free for 14 days.'), other = (more) => revisionOf({ ...f, ...more }) !== revisionOf(f)
  assert.deepEqual([other({ says: 'x' }), other({ alternatives: [{ id: 'other', value: 'x' }] }), other({ label: 'x' }), other({ sure: 'high' }), other({ source: 'x' })], [true, true, true, false, false])
  assert.deepEqual(optionsOf({ kind: 'assumption', says: 'x' }), [{ id: 'says', value: 'x' }]) // a spec built by other means
})

test('a kept assumption is sent with its words, a change and a wrong question never are', () => {
  const p = marked(SHOP, CHAT), out = reconcile(SHOP, p)
  assert.deepEqual(out.apply, p.entries.slice(0, 2)); assert.equal(out.apply[1].decision, 'confirmed from a guess')
  assert.deepEqual(out.authored, [{ entry: p.entries[2], held: null, why: 'work' }, { entry: p.entries[3], held: null, why: 'question' }])
  assert.deepEqual([out.disputes, out.confirm], [[], []])
  // a note, or a flag on the record, does not make a change something to write after a look
  const noted = reconcile(SHOP, paste([{ ...CHANGE, note: 'soon' }, { ...WRONG, note: 'x' }, { ...KEEP, note: 'x' }]))
  assert.deepEqual([noted.authored.map((a) => a.why), noted.confirm.map((c) => c.why), noted.apply], [['work', 'question'], ['note'], []])
})

test('the table says what is recorded, what is work and what was a wrong question', () => {
  assert.equal(table(SHOP, marked(SHOP, CHAT)), `Notes and flags: none.

Nothing is written yet: 1 will change, 1 will be recorded as confirmed from a guess, 2 not to write back, 0 changed since you looked, 0 need a look first. Your next step: apply what was approved.

| Field | Value today | Your answer | What happens |
|---|---|---|---|
| Shop, Opened | (not set) | 2021 | will change |
| Shop, Guest-orders | A guest can order without an account. | A guest can order without an account. | will be recorded: confirmed from a guess |
| Shop, Returns | Returns are free for 14 days. | Returns are free for 30 days. | a piece of work, not a value to write back |
| Shop, Newsletter | The newsletter goes out on Mondays. | (wrong question) We send no newsletter. | ask it another way or leave it out: nothing to write back |

Not looked at: the project’s own files. “Value today” is what the worksheet file says.`)
  const decided = clone(SHOP); Object.assign(decided.records[0].fields[1], { status: 'decided', value: KEEP.value }); Object.assign(decided.records[0].fields[2], { status: 'decided', value: 'Free for 7 days.' })
  assert.match(table(decided, paste([KEEP])), /Same as today, nothing to write: Shop, Guest-orders\./)
  assert.match(table(decided, paste([CHANGE])), /\| Free for 7 days\. \| Returns are free for 30 days\. \|/)
  assert.deepEqual(rows(table(SHOP, paste([{ ...WRONG, reason: 'a|b' }]))), ['| Shop, Newsletter | The newsletter goes out on Mondays. | (wrong question) a\\|b | ask it another way or leave it out: nothing to write back |'])
})

test('an assumption that was reworded since is a dispute, whatever the answer was', () => {
  const now = clone(SHOP); for (const f of now.records[0].fields.slice(1)) f.says += ' Today.'
  const out = reconcile(now, marked(SHOP, paste([KEEP, CHANGE, WRONG])))
  assert.deepEqual([out.apply, out.authored], [[], []])
  assert.deepEqual(out.disputes.map((d) => [d.reason, d.say]), [
    ['value', 'Shop, Guest-orders: you kept “A guest can order without an account.”; that option now says something else. Now: “A guest can order without an account. Today.”.'],
    ['revision', 'Shop, Returns: you asked to change it to “Returns are free for 30 days.”; the field or its options changed since you looked. Now: “Returns are free for 14 days. Today.”.'],
    ['revision', 'Shop, Newsletter: you called it a wrong question: “We send no newsletter.”; the field or its options changed since you looked. Now: “The newsletter goes out on Mondays. Today.”.']])
  // a chosen alternative shows the sentence it was to replace, or the value since decided
  const picked = marked(SHOP, paste([{ ...CHANGE, from: 'other', value: 'Another way.' }]))
  assert.equal(reconcile(now, picked).disputes[0].current, 'Returns are free for 14 days. Today.')
  now.records[0].fields[2].value = 'Free for 7 days.'; assert.equal(reconcile(now, picked).disputes[0].current, 'Free for 7 days.')
})

test('an answer that does not fit its field is never written', () => {
  const held = (e) => { const out = reconcile(SHOP, paste([e])); assert.deepEqual([out.apply, out.confirm], [[], []]); return out.disputes.length ? out.disputes[0].reason : out.authored[0].held }
  const on = (field, decision, value, from) => ({ record: 'shop', field, decision, value, from, refs: [], breaks: [], note: '' })
  assert.equal(held(on('returns', 'approve', 'Another way.', 'other')), 'kind'); assert.equal(held(on('returns', 'approve', 'Returns are free for 14 days.', 'says')), 'kind')
  assert.equal(held(on('returns', 'own', 'x', null)), 'kind'); assert.equal(held(on('returns', 'edit', 'x', 'other')), 'kind'); assert.equal(held(on('returns', 'drop', null, null)), 'kind')
  assert.equal(held(on('opened', 'confirmed from a guess', '2021', 'register')), 'kind'); assert.equal(held(on('opened', 'changed', '2022', null)), 'kind'); assert.equal(held({ ...WRONG, field: 'opened' }), 'kind')
  // only the sentence can be kept, and it is no change
  assert.equal(held(on('returns', 'confirmed from a guess', 'Another way.', 'other')), 'kind'); assert.equal(held(on('returns', 'changed', 'Returns are free for 14 days.', 'says')), 'kind')
  // a source may use the id "says" on another kind of field
  const named = clone(SHOP); named.records[0].fields[0].candidates[0].id = 'says'; assert.equal(reconcile(named, paste([{ ...OPENED, from: 'says' }])).apply.length, 1)
  // a change says what to, and a wrong question, alone, says why
  for (const value of [null, '', ' ']) assert.equal(held(on('returns', 'changed', value, null)), 'kind')
  const { reason, ...silent } = WRONG; assert.equal(held(silent), 'kind'); assert.equal(held({ ...KEEP, reason }), 'kind'); assert.equal(held({ ...OPENED, reason }), 'kind')
  assert.deepEqual(rows(table(SHOP, paste([silent]))), ['| Shop, Newsletter | The newsletter goes out on Mondays. | (wrong question) (no reason) | needs a look first: that answer does not fit this field, or a part of it is missing |'])
  assert.deepEqual([held(on('returns', 'unknown', null, null)), held({ ...on('returns', null, null, null), note: 'x' }), held(CHANGE), held(WRONG)], [null, null, null, null])
  assert.deepEqual(rows(table(SHOP, paste([on('opened', 'changed', '2022', null)]))), ['| Shop, Opened | (not set) | 2022 | needs a look first: that answer does not fit this field, or a part of it is missing |'])
})

test('the short way: answers from the chat get their marks once, and reconcile reads them as whole', () => {
  assert.deepEqual([problems(SHOP), validate(FEEDBACK, CHAT)], [[], []])
  const spec = path.join(tmp, 'spec.json'), answers = path.join(tmp, 'answers.json'), record = path.join(tmp, 'record.json')
  const go = (...args) => spawnSync('node', [file('scripts/reconcile.mjs'), ...args], { encoding: 'utf8' })
  writeFileSync(spec, JSON.stringify(SHOP)); writeFileSync(answers, JSON.stringify(CHAT))
  const made = go('--record', spec, answers); assert.deepEqual([made.status, made.stderr], [0, ''])
  assert.equal(made.stdout, JSON.stringify(marked(SHOP, CHAT), null, 2) + '\n')
  const p = JSON.parse(made.stdout); writeFileSync(record, made.stdout)
  assert.deepEqual(validate(FEEDBACK, p), []); assert.deepEqual(p.entries.map((e) => e.revision), SHOP.records[0].fields.map(revisionOf)); assert.equal(p.fingerprint, fingerprintOf(p))
  assert.deepEqual(p.entries.map(({ revision, ...e }) => e), CHAT.entries)
  assert.equal(JSON.parse(go(spec, record).stdout).paste.state, 'whole'); assert.equal(go('--table', spec, record).stdout, table(SHOP, p) + '\n')
  const again = go('--record', spec, record); assert.deepEqual([again.status, again.stdout], [1, '']); assert.match(again.stderr, /record\.json: it has a fingerprint or a revision already/)
  const few = go('--record', spec); assert.deepEqual([few.status, few.stdout], [2, '']); assert.match(few.stderr, /^usage: .*--table \| --record/)
  assert.throws(() => marked(SHOP, { ...p, entries: p.entries.slice(1) }), /already/)
  // an answer with no place in the worksheet, or on a whole record, is kept without a revision
  const lost = [{ ...OPENED, record: 'gone' }, { ...OPENED, field: 'gone' }, { record: 'shop', field: '*', decision: 'drop', note: '' }]
  const kept = marked(SHOP, paste(lost)); assert.deepEqual(kept.entries, lost); assert.equal(reconcile(SHOP, kept).paste.state, 'whole')
})

test('the steps for the chat say how many values, how many at once, and that each has its source', () => {
  const steps = text('references/in-chat.md')
  assert.match(steps, /up to about 15 values/); assert.match(steps, /rounds of at most four values/); assert.match(steps, /the label, the value, and its source/); assert.match(steps, /No answer is chosen in advance/)
  assert.match(text('references/assumptions.md'), /First what is hard to undo[\s\S]*Then what many\s+people see/); assert.match(text('references/assumptions.md'), /a piece of work, not a value to write back/)
})
