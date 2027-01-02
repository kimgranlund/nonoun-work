import './node-version.mjs'

// A local index of the base vehicles. Approval applies only within this study.
export const transit = {
  concepts: [
    {
      id: 'open-truck', name: 'Pickup', category: 'cargo vehicle', use: 'carry open loads',
      synonyms: { 'en-AU': ['ute'], 'en-US': ['pickup truck'] }, retired: ['utility truck'],
      related: ['closed-van'], confusableWith: ['closed-van'], cue: 'Open bed behind the cab'
    },
    {
      id: 'closed-van', name: 'Van', category: 'cargo vehicle', use: 'deliver parcels',
      synonyms: { 'en-AU': ['delivery van'] }, related: ['open-truck'],
      confusableWith: ['open-truck'], cue: 'Roof over the entire cargo area'
    },
    {
      id: 'passenger-bus', name: 'Bus', category: 'public transport', use: 'board a route',
      synonyms: { 'en-AU': ['coach'] }, related: ['closed-van'],
      confusableWith: [], cue: 'Long row of windows'
    },
    {
      id: 'pedal-cycle', name: 'Bicycle', category: 'active transport', use: 'cycle route',
      synonyms: { 'en-AU': ['bike'] }, related: [],
      confusableWith: [], cue: 'Open triangular frame'
    }
  ],
  drawings: [
    ['pickup', 'open-truck'], ['bus', 'passenger-bus'], ['van', 'closed-van'], ['bicycle', 'pedal-cycle']
  ].map(([id, concept]) => ({
    id, concept, family: 'Transit study', revision: 'r1', style: 'outline', sizes: [16, 32],
    state: 'rest', status: 'approved', parts: [{ id: 'wheel', revision: 1 }],
    sourceId: id, sharePath: true,
    sourcePath: id === 'bicycle' ? 'scripts/icon-lookup.mjs' : 'scripts/pickup-art.mjs'
  }))
}

// Local construction reference in the same 32-unit box as the motor vehicles.
export const bicycle = {
  frame: 'M8 23L12 14H21L15 23H8M15 23L11 11H9M13 11H11M24 23L20 10H23',
  wheels: [8, 24].map(x => ({ id: 'wheel', revision: 1, anchor: 'centre', at: [x,23], parameters: {radius: 4} }))
}

const normalize = s => s.normalize('NFC').trim().toLowerCase()
const compareId = (a,b) => a.id < b.id ? -1 : a.id > b.id ? 1 : 0

export function lookup({ concepts, drawings }, context, { term, locale, part, confusableWith }) {
  const index = new Map(concepts.map(c => [c.id, c]))
  if (index.size !== concepts.length || new Set(drawings.map(d => d.id)).size !== drawings.length)
    throw Error('Duplicate concept or drawing ID')
  const groups = { meaning: [], construction: [], confusion: [] }
  const word = term && normalize(term)
  const target = index.get(confusableWith)
  for (const drawing of drawings) {
    const concept = index.get(drawing.concept)
    if (!concept || drawing.status !== 'approved' || !drawing.sizes.includes(context.size) ||
        ['family','revision','style','state'].some(key => !context[key] || context[key] !== drawing[key])) continue
    const row = {
      id: drawing.id, concept: concept.id, name: concept.name, cue: concept.cue,
      sourceId: drawing.sourceId,
      ...(drawing.sharePath === true && context.sharePaths === true ? {sourcePath: drawing.sourcePath} : {})
    }
    if (word) {
      const candidates = [
        ['name', [concept.name]],
        ['synonym', Object.hasOwn(concept.synonyms, locale) ? concept.synonyms[locale] : []],
        ['category', [concept.category]],
        ['use', [concept.use]]
      ]
      const rank = candidates.findIndex(([, words]) => words.some(w => normalize(w) === word))
      if (rank >= 0) groups.meaning.push({...row, rank, reason: candidates[rank][0] + ' matches ' + word})
    }
    if (part && drawing.parts.some(p => p.id === part.id && p.revision === part.revision))
      groups.construction.push({...row, reason: 'Shares ' + part.id + ' revision ' + part.revision})
    if (target?.confusableWith.includes(concept.id))
      groups.confusion.push({...row, reason: target.name + ' can resemble ' + concept.name + ' at a glance'})
  }
  groups.meaning.sort((a,b) => a.rank - b.rank || compareId(a,b))
  groups.construction.sort(compareId)
  groups.confusion.sort(compareId)
  return groups
}

export function referencesFor(revision, size) {
  return lookup(transit, { family: 'Transit study', revision, style: 'outline', size, state: 'rest', sharePaths: true },
    { term: 'ute', locale: 'en-AU', part: { id: 'wheel', revision: 1 }, confusableWith: 'open-truck' })
}
