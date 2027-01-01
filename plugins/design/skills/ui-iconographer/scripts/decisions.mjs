import './node-version.mjs';
// Check one drawing entry, or the entry template of a family record.
import { readFileSync, realpathSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

const priority = ['revise', 'pending', 'adopt', 'keep']

export function checkDecisions(record) {
  const prefix = Object.hasOwn(record, 'entryTemplate') ? 'entryTemplate.' : ''
  const entry = prefix ? record.entryTemplate : record
  const rows = entry?.reviews
  if (!Array.isArray(rows)) throw new Error(prefix + 'reviews: expected an array')
  if (!rows.some(row => row && Object.hasOwn(row, 'decision'))) return

  const seen = new Set()
  for (const [i, row] of rows.entries()) {
    const path = prefix + 'reviews[' + i + ']'
    if (!priority.includes(row?.decision)) {
      throw new Error(path + '.decision: expected ' + priority.join(', '))
    }
    // The empty starter row has no size yet.
    if (rows.length === 1 && row.sizePx === null && row.decision === 'pending') continue
    if (!Number.isFinite(row.sizePx) || row.sizePx <= 0) {
      throw new Error(path + '.sizePx: expected a positive number')
    }
    const key = JSON.stringify([row.sizePx, row.state ?? ''])
    if (seen.has(key)) throw new Error(path + ': duplicate size and state')
    seen.add(key)
  }
  const expected = priority.find(value => rows.some(row => row.decision === value))
  if (entry.decision !== expected) {
    const index = rows.findIndex(row => row.decision === expected)
    throw new Error(prefix + 'decision: expected ' + expected + ' from ' +
      prefix + 'reviews[' + index + '].decision, got ' + JSON.stringify(entry.decision))
  }
}

const isMain = () => { try { return realpathSync(process.argv[1]) === fileURLToPath(import.meta.url) } catch { return false } }
if (isMain()) {
  try {
    if (process.argv.length !== 3) throw new Error('Usage: node scripts/decisions.mjs <entry.json>')
    const record = JSON.parse(readFileSync(process.argv[2], 'utf8'))
    checkDecisions(record)
    const entry = record.entryTemplate ?? record
    console.log(JSON.stringify({decision: entry.decision, reviews: entry.reviews}, null, 2))
  } catch (error) {
    console.error(error.message)
    process.exitCode = 1
  }
}
