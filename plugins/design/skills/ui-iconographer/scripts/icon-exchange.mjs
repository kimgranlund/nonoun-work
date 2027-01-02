import {isDeepStrictEqual} from 'node:util'
import {pickupBrief, pickupProposal} from './pickup-exchange.mjs'
import {pathBrief, pathProposal} from './icon-paths.mjs'

export function prepare(family, intent, revision) {
  if (family.authoring !== undefined) return pathBrief(family, intent, revision)
  if (family.exchange === 'pickup') return pickupBrief(family, intent, revision)
  throw Error('Supply an authoring record or set "exchange": "pickup" for the pickup study')
}

// Only the reply crosses the trust boundary. Rebuild the brief from local sources.
export function propose(brief, reply) {
  const fields = ['familyRevision','operation','part','pending','reason','rules','sourceRevision','value']
  if (!['pickup','paths'].includes(brief.format)) throw Error('Rebuild the brief from the local family')
  if (reply?.format !== brief.format) throw Error(`Expected "format": "${brief.format}" in the reply`)
  fields.push('format')
  if (reply.format === 'paths') fields.push('family','icon')
  if (!Array.isArray(brief.slots) || !reply || !isDeepStrictEqual(Object.keys(reply).sort(),fields.sort()) ||
      typeof reply.reason !== 'string' || !reply.reason.trim() ||
      !isDeepStrictEqual(reply.pending,brief.pending))
    throw Error('Incomplete or malformed reply')
  if (brief.familyRevision !== reply.familyRevision || brief.sourceRevision !== reply.sourceRevision ||
      brief.family !== reply.family || brief.icon !== reply.icon)
    throw Error('Stale revision or wrong target')
  const edit = brief.edits.find(e => e.operation === reply.operation &&
    e.part === reply.part && e.value === reply.value)
  if (!edit || brief.locked.includes(reply.part)) throw Error('Locked or unsupported edit')
  const ids = new Set(brief.slots.flatMap(s=>s.resolution.trace.filter(t=>t.outcome==='applied').map(t=>t.id)))
  if (!Array.isArray(reply.rules) || new Set(reply.rules).size !== ids.size ||
      reply.rules.length !== ids.size || reply.rules.some(id=>!ids.has(id))) throw Error('Rule mismatch')
  const rows = brief.format === 'paths' ? pathProposal(brief,edit,reply) : pickupProposal(brief,reply)
  return structuredClone(rows)
}

// Reconstruct from the trusted brief so arbitrary SVG cannot be selected.
export function review(previous, brief, reply, size, choice) {
  const row=propose(brief,reply).find(r=>r.size===size)
  if (!row) throw Error('Unknown master')
  if (choice==='reverse' && previous.history.length)
    return {current:previous.history.at(-1),history:previous.history.slice(0,-1)}
  if (['reject','revise'].includes(choice)) return previous
  if (choice!=='accept' || row.changed===false || row.decision.candidate==='revise') throw Error('Invalid drawing selection')
  return {current:row.after.svg,history:[...previous.history,previous.current]}
}
