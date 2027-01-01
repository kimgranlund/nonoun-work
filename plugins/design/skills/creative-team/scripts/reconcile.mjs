import './node-version.mjs';
import { readFileSync, realpathSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

class InputError extends Error {}

const blank = () => ({ draft: 0, edit: 0, retained: 0, unresolved: 0, corrected: 0 })
const present = x => typeof x === 'string' && x.trim().length > 0

export function reconcile(source, decisions) {
  const remaining = new Map(), groups = new Map(), total = blank(), unresolved = [], cleared = []
  for (const { id, revision, group, note } of source) {
    if (![id, revision, group].every(present) || remaining.has(id)) throw new InputError('Invalid or duplicate source ID ' + id)
    if (note != null && typeof note !== 'string') throw new InputError('Write the source note as text for ' + id)
    remaining.set(id, { revision, group, note })
    if (!groups.has(group)) groups.set(group, blank())
  }
  for (const { id, revision, status, note, reason } of decisions) {
    const row = remaining.get(id)
    if (!row) throw new InputError('Unknown or duplicate decision ' + id)
    if (row.revision !== revision) throw new InputError('Stale revision ' + id)
    if (typeof status !== 'string' || !Object.hasOwn(total, status)) throw new InputError('Unknown status ' + id)
    if (note != null && typeof note !== 'string') throw new InputError('Write the note as text for ' + id)
    if (present(row.note) && !(present(note) && note.includes(row.note.trim()))) throw new InputError('Keep the owner note word for word for ' + id)
    if (status === 'corrected' && !present(note)) throw new InputError('Quote the owner in the note for ' + id)
    if (status === 'unresolved') unresolved.push(id)
    else if ((present(note) || status !== 'draft') && !present(reason)) throw new InputError('Explain the decision for ' + id)
    if (present(row.note) && status !== 'unresolved') cleared.push(id)
    total[status]++
    groups.get(row.group)[status]++
    remaining.delete(id)
  }
  if (remaining.size) throw new InputError('Missing decisions ' + [...remaining.keys()].join(', '))
  return { total, groups: Object.fromEntries(groups), unresolved, cleared }
}

// The real path: through a link to the skill folder the two would differ and the command would do nothing.
const isMain = () => { try { return realpathSync(process.argv[1]) === fileURLToPath(import.meta.url) } catch { return false } }
if (isMain()) {
  const [, , source, decisions] = process.argv
  if (!source || !decisions) {
    console.error('usage: node scripts/reconcile.mjs source.json decisions.json')
    process.exit(2)
  }
  function read(file) {
    let text
    try { text = readFileSync(file, 'utf8') } catch (error) {
      if (error.syscall !== 'open' && error.syscall !== 'read') throw error
      throw new InputError(file + (error.code === 'ENOENT' ? ': file not found' : ': cannot read file'))
    }
    text = text.replace(/^\uFEFF/, '')
    if (!text.trim()) throw new InputError(file + ': empty file')
    let rows
    try { rows = JSON.parse(text) } catch (error) {
      if (!(error instanceof SyntaxError)) throw error
      throw new InputError(file + ': invalid JSON')
    }
    if (!Array.isArray(rows)) throw new InputError(file + ': expected an array')
    const bad = rows.findIndex(row => !row || typeof row !== 'object' || Array.isArray(row))
    if (bad >= 0) throw new InputError(file + ': expected an object at row ' + (bad + 1))
    return rows
  }
  try {
    console.log(JSON.stringify(reconcile(read(source), read(decisions)), null, 2))
  } catch (error) {
    if (!(error instanceof InputError)) throw error
    console.error(error.message.replace(/[\r\n]+/g, ' '))
    process.exitCode = 2
  }
}
