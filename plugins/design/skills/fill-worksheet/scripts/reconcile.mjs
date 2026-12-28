#!/usr/bin/env node
// Compare pasted feedback with the worksheet as it is now, before the project writes anything.
//
//   node scripts/reconcile.mjs <worksheet.json> <feedback.json>            the result as JSON
//   node scripts/reconcile.mjs --table <worksheet.json> <feedback.json>    the same as a table for the reader
//   node scripts/reconcile.mjs --record <worksheet.json> <answers.json>    answers asked in the chat, with their marks
//
// An answer belongs to the field and the text the reader saw, not to an id: the spec can change after the copy, and
// the paste still validates. reconcile() is pure and writes nothing; write-back stays with the project. It returns
//   paste      { state, say } from pasteState(): is this what the page copied? A `changed` or `shortened` paste sends
//              nothing: its approvals are disputes and its other entries are held, both for `paste`
//   apply      the entries the project may write now: `ready` when the reader chose Apply, else []
//   ready      approvals whose worksheet, round, record, field, option id, exact value and revision all still match
//   confirm    approvals that match but need a look first: { entry, why: 'breaks' | 'note' | 'record' }, `record` for
//              a flag or note on the whole record
//   disputes   approvals that no longer match, and every entry whose field has another revision now:
//              { entry, reason, earlier, current, say }; `earlier` is the reader's text, `current` what the option (for
//              a written answer, the field) says now, or null when there is none
//   authored   everything else, as the reader left it: { entry, held, why, origin? }. `held` is null, or why the entry
//              has no place in this worksheet; `why` is null, or why it needs a look first: as in `confirm`, or `empty`
//              when it holds nothing to write, `work` for an assumption to change and `question` for one whose question
//              was wrong: neither is a value to write back; `origin` (an edit) is { id, current }, null when that option is gone
//   next, note the overall block
// A kept assumption is an approval of its sentence; its decision says that it was a guess.
// Pastes from before revisions and fingerprints have neither: they are read without those two checks, and `paste` says so.
import { readFileSync, realpathSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { CHANGED, KEPT, WRONG, fingerprintOf, optionsOf, revisionOf } from './marks.mjs'
import { validate } from './schema.mjs'

const REASONS = {
  paste: 'the paste is not what the page copied',
  worksheet: 'the paste is from another worksheet', round: 'the paste is from another round',
  record: 'the record is gone', field: 'the field is gone', repeated: 'the paste answers this field more than once',
  kind: 'that answer does not fit this field, or a part of it is missing', option: 'that option is gone', value: 'that option now says something else',
  revision: 'the field or its options changed since you looked',
}
const FRESH = 'Nothing from it is applied: copy the answers from the page again and save that paste unchanged.'

// Is the paste what the page copied? Also takes a paste the schema refuses, so that one is named too.
export function pasteState(feedback) {
  const entries = Array.isArray(feedback.entries) ? feedback.entries : [], print = feedback.fingerprint
  if (print === undefined && !entries.some((e) => e && e.revision !== undefined)) {
    return { state: 'unmarked', say: 'This paste is from an older page, with no fingerprint and no field revisions: whether it was changed after the copy, or a field asks something else now, was not checked.' }
  }
  if (print === fingerprintOf({ ...feedback, entries })) return { state: 'whole', say: 'The paste is what the page copied.' }
  const copied = parseInt(print, 10)
  if (copied > entries.length) return { state: 'shortened', say: `This paste was shortened after the copy: the page copied ${copied} entries, and ${entries.length} are here. ${FRESH}` }
  return { state: 'changed', say: `This paste was changed after the copy: its text does not match its fingerprint. ${FRESH}` }
}

// Answers asked in the chat, as the page would have copied them: each field's revision and the fingerprint. Only for a
// record that has neither, so a paste that was changed is never marked as whole.
export function marked(spec, answers) {
  if (pasteState(answers).state !== 'unmarked') throw new Error('it has a fingerprint or a revision already: only answers asked in the chat get them here')
  const entries = answers.entries.map((e) => {
    const f = (spec.records.find((r) => r.id === e.record) || { fields: [] }).fields.find((x) => x.id === e.field)
    return f ? { ...e, revision: revisionOf(f) } : e
  })
  return { ...answers, entries, fingerprint: fingerprintOf({ ...answers, entries }) }
}

const broken = (paste) => paste.state === 'changed' || paste.state === 'shortened'

export function reconcile(spec, feedback) {
  const paste = pasteState(feedback)
  const foreign = broken(paste) ? 'paste' : feedback.worksheet !== spec.worksheet ? 'worksheet' : feedback.round !== spec.round ? 'round' : null
  const recordOf = (e) => spec.records.find((r) => r.id === e.record)
  const fieldOf = (e) => (recordOf(e) || { fields: [] }).fields.find((f) => f.id === e.field)
  const optionOf = (e) => { const f = fieldOf(e); return f && optionsOf(f).find((o) => o.id === e.from) }
  const repeated = (e) => feedback.entries.filter((x) => x.record === e.record && x.field === e.field).length > 1
  // An assumption takes its own answers and no other field does. Only its sentence can be kept, a change says what to,
  // and a wrong question, alone, says why.
  const misfit = (e) => {
    const f = fieldOf(e), guess = [KEPT, CHANGED, WRONG].includes(e.decision)
    if (!f || !e.decision || e.decision === 'unknown') return false
    return guess !== (f.kind === 'assumption') || (guess && (e.decision === KEPT) !== (e.from === 'says')) ||
      (e.decision === CHANGED && !(e.value || '').trim()) || (e.decision === WRONG) !== (e.reason !== undefined)
  }
  const misplaced = (e) => foreign || (!recordOf(e) ? 'record' : e.field !== '*' && !fieldOf(e) ? 'field' : repeated(e) ? 'repeated' : misfit(e) ? 'kind' : null)
  const moved = (e) => { const f = fieldOf(e); return !!f && e.revision !== undefined && e.revision !== revisionOf(f) }
  const flagged = new Set(feedback.entries.filter((e) => e.field === '*').map((e) => e.record))
  const lookOf = (e) => (e.breaks.length ? 'breaks' : e.note ? 'note' : flagged.has(e.record) ? 'record' : null)

  const out = { paste, next: feedback.overall.next, note: feedback.overall.note, apply: [], ready: [], confirm: [], disputes: [], authored: [] }
  for (const entry of feedback.entries) {
    const o = optionOf(entry), f = fieldOf(entry), approved = entry.decision === 'approve' || entry.decision === KEPT
    const changed = moved(entry)
    if (!approved && !changed) {
      const why = entry.field === '*' ? null : { [CHANGED]: 'work', [WRONG]: 'question' }[entry.decision] || lookOf(entry) || (entry.value === null && entry.decision !== 'drop' ? 'empty' : null)
      out.authored.push({ entry, held: misplaced(entry), why, ...(entry.decision === 'edit' ? { origin: { id: entry.from, current: o ? o.value : null } } : {}) })
      continue
    }
    // a changed option also changes a derived revision, so the closer reason comes first
    const reason = misplaced(entry) || (approved && !o ? 'option' : approved && o.value !== entry.value ? 'value' : null) || (changed ? 'revision' : null)
    if (reason) {
      const rec = recordOf(entry), current = approved || (entry.from && entry.decision !== CHANGED) ? (o ? o.value : null) : f.value ?? f.says ?? null
      const did = { approve: `approved “${entry.value}” (${entry.from})`, edit: `wrote “${entry.value}”`, own: `wrote “${entry.value}”`, unknown: 'did not know yet', drop: 'dropped this field',
        [KEPT]: `kept “${entry.value}”`, [CHANGED]: `asked to change it to “${entry.value}”`, [WRONG]: `called it a wrong question: “${entry.reason}”` }[entry.decision] || `left the note “${entry.note}”`
      out.disputes.push({ entry, reason, earlier: entry.value, current,
        say: `${rec ? rec.label : entry.record}, ${f ? f.label : entry.field}: you ${did}; ${REASONS[reason]}. Now: ${current !== null ? `“${current}”` : approved || entry.from ? 'nothing under that id' : 'no value'}.` })
      continue
    }
    const why = lookOf(entry)
    if (why) out.confirm.push({ entry, why }); else out.ready.push(entry)
  }
  if (out.next === 'apply') out.apply = out.ready
  return out
}

const NEXT = { apply: 'apply what was approved', draft: 'draft more for the flagged fields', ask: 'ask the rest in chat', review: 'review the approved copy' }
const WHY = { note: 'it has a note', record: 'its record has a flag or a note', empty: 'no value to write' }
const NOT_BACK = { work: 'a piece of work, not a value to write back', question: 'ask it another way or leave it out: nothing to write back' }
// Markdown marks in a text are escaped and its line breaks shown as ↵, so a cell holds the text and nothing else.
const plain = (t) => t.replace(/[\\|<*_`[~]|&(?=#?\w+;)/g, '\\$&').replace(/\r\n?|\n/g, ' ↵ ')

// The same result as Markdown for the reader: is the paste whole, notes and flags, then one row per answered field.
export function table(spec, feedback) {
  const out = reconcile(spec, feedback), head = [], notes = [], rows = [], same = [], count = { will: 0, kept: 0, work: 0, changed: 0, look: 0 }
  if (out.paste.state !== 'whole') head.push(out.paste.say, '')
  if (out.note) notes.push(`- Overall: “${plain(out.note)}”`)
  for (const entry of feedback.entries) {
    const of = (list) => list.find((x) => x.entry === entry), d = of(out.disputes), a = of(out.authored), c = of(out.confirm)
    const rec = spec.records.find((r) => r.id === entry.record), f = rec && rec.fields.find((x) => x.id === entry.field)
    const name = plain(`${rec ? rec.label : entry.record}, ${entry.field === '*' ? 'whole record' : f ? f.label : entry.field}`)
    const reason = d ? d.reason : a ? a.held : null, why = c ? c.why : a ? a.why : null
    if (entry.field === '*' || entry.note) {
      notes.push(`- ${name}: ` + [entry.field === '*' && entry.decision, entry.note && `“${plain(entry.note)}”`, entry.field === '*' && reason && REASONS[reason]].filter(Boolean).join(', '))
    }
    if (entry.field === '*') continue
    const today = !f ? '(gone)' : f.status === 'dropped' ? '(dropped)' : f.value || f.says ? plain(f.value || f.says) : '(not set)'
    const answer = entry.value !== null ? plain(entry.value) : { unknown: '(don’t know yet)', drop: '(drop this field)', [WRONG]: `(wrong question) ${plain(entry.reason || '(no reason)')}` }[entry.decision] || '(note only)'
    if (!reason && !why && (entry.decision === 'drop' ? f.status === 'dropped' : f.status === 'decided' && f.value === entry.value)) { same.push(name); continue }
    let state = 'will', told = 'will change'
    if (reason) {
      state = ['paste', 'worksheet', 'repeated', 'kind'].includes(reason) ? 'look' : 'changed'
      told = `${state === 'look' ? 'needs a look first' : 'changed since you looked'}: ${REASONS[reason]}` + (d && d.current !== null && d.current !== d.earlier ? `, now “${plain(d.current)}”` : '')
    } else if (NOT_BACK[why]) { state = 'work'; told = NOT_BACK[why]
    } else if (why) { state = 'look'; told = `needs a look first: ${why === 'breaks' ? `it breaks ${plain(entry.breaks.join(', '))}` : WHY[why]}`
    } else if (entry.decision === KEPT) { state = 'kept'; told = `will be recorded: ${KEPT}` }
    count[state]++
    rows.push(`| ${name} | ${today} | ${answer} | ${told} |`)
  }
  const answered = new Set(feedback.entries.map((e) => JSON.stringify([e.record, e.field])))
  const open = spec.records.flatMap((r) => r.fields.filter((f) => (f.status || 'open') === 'open' && !answered.has(JSON.stringify([r.id, f.id])))).length
  return [
    ...head, ...(notes.length ? ['Notes and flags:', '', ...notes] : ['Notes and flags: none.']), '',
    `Nothing is written yet: ${count.will} will change, ${count.kept ? `${count.kept} will be recorded as ${KEPT}, ` : ''}${count.work ? `${count.work} not to write back, ` : ''}${count.changed} changed since you looked, ${count.look} ${count.look === 1 ? 'needs' : 'need'} a look first. Your next step: ${broken(out.paste) ? 'copy the answers from the page again' : NEXT[out.next] || 'none chosen'}.`, '',
    ...(rows.length ? ['| Field | Value today | Your answer | What happens |', '|---|---|---|---|', ...rows, ''] : []),
    ...(same.length ? [`Same as today, nothing to write: ${same.join('; ')}.`] : []),
    ...(open ? [`Open fields with no answer: ${open}.`] : []),
    'Not looked at: the project’s own files. “Value today” is what the worksheet file says.',
  ].join('\n')
}

// run as a command, also through a symlinked path (Node reports this module by its real path)
if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2), files = args.filter((x) => x !== '--table' && x !== '--record')
  if (files.length !== 2) { console.error('usage: node scripts/reconcile.mjs [--table | --record] <worksheet.json> <feedback.json>'); process.exit(2) }
  const schemas = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'schemas')
  const [spec, feedback] = files.map((file, i) => {
    let value, errors
    try { value = JSON.parse(readFileSync(file, 'utf8')); errors = validate(JSON.parse(readFileSync(path.join(schemas, ['worksheet', 'feedback'][i] + '.schema.json'), 'utf8')), value) } catch (e) {
      errors = [e.message]
      if (i === 1 && e instanceof SyntaxError) errors.unshift(`This paste breaks off or was changed after the copy: it is not whole JSON. ${FRESH}`)
    }
    if (errors.length && value) { const p = pasteState(value); if (p.state === 'changed' || p.state === 'shortened') errors.unshift(p.say) }
    if (errors.length) { console.error(errors.map((e) => `${file}: ${e}`).join('\n')); process.exit(1) }
    return value
  })
  if (args.includes('--record')) {
    try { console.log(JSON.stringify(marked(spec, feedback), null, 2)) } catch (e) { console.error(`${files[1]}: ${e.message}`); process.exit(1) }
  } else console.log(args.includes('--table') ? table(spec, feedback) : JSON.stringify(reconcile(spec, feedback), null, 2))
}
