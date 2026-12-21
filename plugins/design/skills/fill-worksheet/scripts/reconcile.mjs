#!/usr/bin/env node
// Compare pasted feedback with the worksheet as it is now, before the project writes anything.
//
//   node scripts/reconcile.mjs <worksheet.json> <feedback.json>
//
// An approval belongs to the text the reader saw, not to an option id: the spec can change after the copy, and the
// paste still validates. reconcile() is pure and writes nothing; write-back stays with the project. It returns
//   apply      the entries the project may write now: `ready` when the reader chose Apply, else []
//   ready      approvals whose worksheet, round, record, field, option id and exact value all still match
//   confirm    approvals that match but need a look first: { entry, why: 'breaks' | 'note' | 'record' }, `record` for
//              a flag or note on the whole record
//   disputes   approvals that no longer match: { entry, reason, earlier, current, say }; `current` is what the option
//              says now, or null when there is none
//   authored   everything else, as the reader left it: { entry, held, origin? }. `held` is null, or why the entry has
//              no place in this worksheet; `origin` (an edit) is { id, current }, null when that option is gone
//   next, note the overall block
// The paste holds no label or revision, so a field that asks something new under the same ids and texts still matches:
// give a changed worksheet a new round.
import { readFileSync, realpathSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { validate } from './schema.mjs'

const REASONS = {
  worksheet: 'the paste is from another worksheet', round: 'the paste is from another round',
  record: 'the record is gone', field: 'the field is gone', repeated: 'the paste answers this field more than once',
  option: 'that option is gone', value: 'that option now says something else',
}

export function reconcile(spec, feedback) {
  const foreign = feedback.worksheet !== spec.worksheet ? 'worksheet' : feedback.round !== spec.round ? 'round' : null
  const recordOf = (e) => spec.records.find((r) => r.id === e.record)
  const fieldOf = (e) => (recordOf(e) || { fields: [] }).fields.find((f) => f.id === e.field)
  // the options the page offers: a fact field never has seeds
  const optionOf = (e) => { const f = fieldOf(e); return f && [...(f.candidates || []), ...(f.kind === 'copy' ? f.seeds || [] : [])].find((o) => o.id === e.from) }
  const repeated = (e) => feedback.entries.filter((x) => x.record === e.record && x.field === e.field).length > 1
  const misplaced = (e) => foreign || (!recordOf(e) ? 'record' : e.field !== '*' && !fieldOf(e) ? 'field' : repeated(e) ? 'repeated' : null)
  const flagged = new Set(feedback.entries.filter((e) => e.field === '*').map((e) => e.record))

  const out = { next: feedback.overall.next, note: feedback.overall.note, apply: [], ready: [], confirm: [], disputes: [], authored: [] }
  for (const entry of feedback.entries) {
    const o = optionOf(entry), current = o ? o.value : null
    if (entry.decision !== 'approve') {
      out.authored.push({ entry, held: misplaced(entry), ...(entry.decision === 'edit' ? { origin: { id: entry.from, current } } : {}) })
      continue
    }
    const reason = misplaced(entry) || (!o ? 'option' : o.value !== entry.value ? 'value' : null)
    if (reason) {
      const rec = recordOf(entry), f = fieldOf(entry)
      out.disputes.push({ entry, reason, earlier: entry.value, current,
        say: `${rec ? rec.label : entry.record}, ${f ? f.label : entry.field}: you approved “${entry.value}” (${entry.from}); ${REASONS[reason]}. Now: ${current === null ? 'nothing under that id' : `“${current}”`}.` })
      continue
    }
    const why = entry.breaks.length ? 'breaks' : entry.note ? 'note' : flagged.has(entry.record) ? 'record' : null
    if (why) out.confirm.push({ entry, why }); else out.ready.push(entry)
  }
  if (out.next === 'apply') out.apply = out.ready
  return out
}

// run as a command, also through a symlinked path (Node reports this module by its real path)
if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const files = process.argv.slice(2)
  if (files.length !== 2) { console.error('usage: node scripts/reconcile.mjs <worksheet.json> <feedback.json>'); process.exit(2) }
  const schemas = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'schemas')
  const [spec, feedback] = files.map((file, i) => {
    let value, errors
    try { value = JSON.parse(readFileSync(file, 'utf8')); errors = validate(JSON.parse(readFileSync(path.join(schemas, ['worksheet', 'feedback'][i] + '.schema.json'), 'utf8')), value) } catch (e) { errors = [e.message] }
    if (errors.length) { console.error(errors.map((e) => `${file}: ${e}`).join('\n')); process.exit(1) }
    return value
  })
  console.log(JSON.stringify(reconcile(spec, feedback), null, 2))
}
