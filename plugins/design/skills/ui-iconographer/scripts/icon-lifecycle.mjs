import './node-version.mjs'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {isDeepStrictEqual} from 'node:util'
import {compare, resolve, validate} from './icon-rules.mjs'
import {checkDecisions} from './decisions.mjs'

const text = s => typeof s === 'string' && !!s.trim()
const version = n => Number.isSafeInteger(n) && n > 0
const digest = s => createHash('sha256').update(s).digest('hex')
const index = rows => new Map(rows.map(row => [row.id, row]))
const changed = (a, b) => !isDeepStrictEqual(a, b)

// Compare actual delivered bytes with the two outputs of this producer.
export function representations(svg) {
  if (!text(svg)) throw new TypeError('Expected source SVG')
  return {svg, mask: 'url("data:image/svg+xml,' + encodeURIComponent(svg) + '")'}
}

function snapshot(drawing) {
  const {name, svg, meaning, sizes, states, direction, dependencies, tokens, mappings, apis, deprecation} = drawing
  const files = drawing.files.map(f => [f.path, f.kind, digest(f.content)]).sort()
  return {name, geometry:digest(svg), meaning, sizes, states, direction, dependencies, tokens, mappings, apis, deprecation, files}
}

function namesFor(registry, fail) {
  const names = new Map(), mappings = new Map()
  for (const drawing of registry.drawings) {
    const {id, name, mappings: codes, introduced, deprecation} = drawing
    if (!text(name) || names.has(name)) fail('name-collision', id, name)
    names.set(name, id)
    if (!version(introduced) || introduced > registry.version) fail('introduction', id)
    if (deprecation && (!text(deprecation.reason) || !version(deprecation.remove) ||
      deprecation.remove <= introduced || deprecation.replacement === id ||
      !registry.drawings.some(row => row.id === deprecation.replacement))) fail('replacement', id)
    for (const [kind, value] of Object.entries(codes)) {
      const key = kind + ':' + value
      if (!['unicode','ligature'].includes(kind) || (kind === 'unicode'
        ? !Number.isInteger(value) || value < 0 || value > 0x10ffff || (value >= 0xd800 && value <= 0xdfff)
        : !text(value))) fail('mapping', id, key)
      if (mappings.has(key)) fail('mapping-collision', id, key)
      mappings.set(key, id)
    }
  }
  const aliases = new Map()
  for (const row of registry.aliases) {
    const {name, replacement, introduced, remove, reason, apis} = row
    if (!text(name) || names.has(name) || aliases.has(name)) fail('name-collision', null, name)
    if (!text(replacement) || !text(reason) || !version(introduced) || introduced > registry.version ||
      !version(remove) || remove <= introduced || !apis?.length) fail('alias', null, name)
    aliases.set(name, row)
  }
  for (const name of aliases.keys()) {
    const seen = new Set()
    let key = name
    while (aliases.has(key) && !seen.has(key)) {
      seen.add(key)
      key = aliases.get(key).replacement
    }
    if (seen.has(key)) fail('alias-cycle', null, name)
    else if (!names.has(key)) fail('replacement', null, name)
    else names.set(name, names.get(key))
  }
  return names
}

function checkDrawing(registry, drawing, paths, fail) {
  const {id, source, licence, revision, contributions, review, svg, files, exceptions} = drawing
  if (![id,source,licence,revision].every(text) || !contributions.length ||
    !contributions.every(c => ['human','agent'].includes(c.kind) && text(c.author) && text(c.work)))
    fail('provenance', id)
  if (![review.proposal, review.reviewer, review.reason, review.baseline].every(text) ||
    review.decision !== 'approved' || review.digest !== digest(svg) || review.revision !== revision)
    fail('drawing-approval', id)
  if (review.openChecks.length) fail('open-checks', id, review.openChecks)
  if (review.entry) {
    try {
      checkDecisions(review.entry)
      if (!['adopt','keep'].includes(review.entry.decision)) fail('size-decision', id)
    } catch (error) {
      fail('size-decision', id, error.message)
    }
  }
  for (const {owner, expiry, event} of exceptions) {
    if (!text(owner) || (!text(event) && expiry === undefined) || (expiry !== undefined && !version(expiry)))
      fail('exception', id)
    else if (expiry <= registry.version || (event && registry.events.includes(event)))
      fail('expired-exception', id, {owner, expiry, event})
  }
  const expected = representations(svg)
  for (const kind of Object.keys(expected)) if (!files.some(file => file.kind === kind)) fail('missing-file', id, kind)
  for (const file of files) {
    if (!text(file.path) || paths.has(file.path)) fail('file-collision', id, file.path)
    paths.add(file.path)
    if (drawing.trials.some(t => t.decision === 'rejected' && t.proposal === file.proposal) ||
      !Object.hasOwn(expected, file.kind) || file.decision !== 'approved' || file.proposal !== review.proposal)
      fail('unapproved-output', id, file.path)
    if (file.revision !== revision || file.content !== expected[file.kind]) fail('stale-file', id, file.path)
  }
}

// Project policy maps changed dimensions to compatible, review or breaking.
export function compareRelease(before, after, affected = []) {
  const diagnostics = [], changes = [], consumers = []
  const fail = (code, id, detail) => diagnostics.push({code, id, detail})
  const old = index(before.drawings), next = index(after.drawings), paths = new Set()
  const oldNames = namesFor(before, fail), names = namesFor(after, fail)
  if (!version(before.version) || !version(after.version) || after.version <= before.version) fail('version')
  if (old.size !== before.drawings.length || next.size !== after.drawings.length) fail('duplicate-id')
  if (after.familyDecision !== 'approved' || validate(after.family).length) fail('family-approval')
  const add = (id, field, from, to) => {
    const impact = after.policy[field] ?? after.policy.default
    if (!['compatible','review','breaking'].includes(impact)) fail('policy', id, field)
    changes.push({id, field, impact, from, to})
  }
  for (const alias of before.aliases) {
    const retained = after.aliases.find(a => a.name === alias.name)
    const id = oldNames.get(alias.name)
    if ((!retained || retained.remove < alias.remove) && after.version < alias.remove)
      fail('premature-removal', id, alias.name)
    if (retained && retained.introduced !== alias.introduced) fail('introduction', id, alias.name)
  }
  for (const [name, id] of oldNames) if (names.has(name) && names.get(name) !== id) fail('id-change', id, name)
  for (const id of new Set([...old.keys(), ...next.keys()])) {
    const a = old.get(id), b = next.get(id)
    if (!b) {
      if (!a.deprecation || after.version < a.deprecation.remove) fail('premature-removal', id, a.name)
      if (a.deprecation && !next.has(a.deprecation.replacement)) fail('replacement', id)
      add(id, 'removed', a.name, null)
      continue
    }
    checkDrawing(after, b, paths, fail)
    if (!a) add(id, 'added', null, b.name)
    else {
      if (a.introduced !== b.introduced) fail('introduction', id)
      if (a.name !== b.name && names.get(a.name) !== id) fail('missing-alias', id, a.name)
      if (a.deprecation && b.deprecation?.remove < a.deprecation.remove) fail('premature-removal', id, a.name)
      const left = snapshot(a), right = snapshot(b)
      for (const field of Object.keys(left)) if (changed(left[field], right[field])) add(id, field, left[field], right[field])
    }
    const left = before.aliases.filter(x => oldNames.get(x.name) === id)
    const right = after.aliases.filter(x => names.get(x.name) === id)
    if (changed(left, right)) add(id, 'aliases', left, right)
  }
  for (const row of affected) {
    if (!next.has(row.id)) fail('unknown-dependant', row.id)
    else add(row.id, 'component', null, row)
  }
  const usages = index(after.usages)
  if (usages.size !== after.usages.length) fail('duplicate-usage')
  for (const prior of before.usages) if (!usages.has(prior.id)) fail('missing-consumer', prior.icon, prior.id)
  for (const use of after.usages) {
    const {icon, id, renderer, state, size, master, verification, revision, release, name} = use
    const drawing = next.get(icon)
    const request = {icon, state, size}
    for (const key of ['style','category','role','master']) if (key in use) request[key] = use[key]
    const rules = resolve(after.family, request)
    const delta = compare(before.family, after.family, [request])[0]
    if (rules.diagnostics.length) fail('unresolved-rules', icon, rules.diagnostics)
    const fields = changes.filter(c => c.id === icon &&
      (c.field !== 'component' || ((!c.to.master || c.to.master === master) && (!c.to.state || c.to.state === state))))
      .map(c => c.field)
    if (delta) fields.push('rules')
    const stale = !drawing || !text(renderer) || names.get(name) !== icon || revision !== drawing.revision ||
      release !== after.version || verification !== 'verified' || !drawing.sizes.includes(size) || !drawing.states.includes(state)
    if (stale) fail('stale-consumer', icon, id)
    const issueCount = diagnostics.length
    if (use.decorative !== true && !text(use.accessibleName)) fail('accessibility', icon, id)
    if (drawing?.direction === 'directional' && !['mirror','preserve','alternate'].includes(use.rtl)) fail('rtl', icon, id)
    if (fields.length || stale || issueCount !== diagnostics.length) consumers.push({...use, fields, expectedRevision:drawing?.revision,
      ruleChanges:delta?.changes,
      rules:rules.trace.filter(r => r.outcome === 'applied')})
  }
  return {from:before.version, to:after.version, ok:!diagnostics.length, diagnostics, changes, consumers,
    approvals:{family:after.familyDecision, drawings:after.drawings.map(({id, revision, review}) => ({id, revision, review}))},
    rejected:after.drawings.flatMap(d => d.trials.filter(t => t.decision === 'rejected').map(t => ({...t, icon:d.id})))}
}

// All approvals, contributor roles and checks below are simulated for this exercise.
export function migrationExample(svg) {
  const size = Number(svg.match(/\bwidth="([0-9]+)"/)?.[1] ?? 32)
  const family = JSON.parse(readFileSync(new URL('../references/examples/transport.json', import.meta.url)))
  const apis = ['vehicle-picker'], revision = 'pickup-1', proposal = 'rename'
  const alias = {name:'truck', replacement:'pickup', introduced:1, remove:4, reason:'Clarify the vehicle', apis}
  const files = Object.entries(representations(svg)).map(([kind,content]) => ({
    path:kind === 'svg' ? 'pickup.svg' : 'pickup.mask', kind, content, revision, proposal, decision:'approved'
  }))
  const drawing = {
    id:'pickup', name:'pickup', revision, introduced:1, apis, mappings:{unicode:0xe001, ligature:'pickup'},
    meaning:'Electric pickup', sizes:[size], states:['charging'], direction:'physical',
    dependencies:{wheel:1}, tokens:{stroke:2}, source:'study/pickup.svg', licence:'Study example only',
    contributions:[{kind:'human', author:'designer', work:'Reference row'}, {kind:'agent', author:'assistant', work:'SVG'}],
    review:{proposal, decision:'approved', reviewer:'study reviewer', reason:'Retain the open bed',
      baseline:'pickup-1 at ' + size + ' px', revision, digest:digest(svg), openChecks:[]},
    trials:[{proposal:'window', decision:'rejected', reason:'Crowds the bolt'}],
    exceptions:[{owner:'designer', expiry:3, reason:'Review cab clearance'}], svg, files
  }
  const usages = ['svg','mask'].map(renderer => ({
    id:'picker-' + renderer, icon:'pickup', name:'pickup', renderer, revision, release:2,
    verification:'verified', state:'charging', style:'outline', role:'vehicle', master:'pickup-'+size, size, accessibleName:'Choose electric pickup'
  }))
  const before = {version:2, family, familyDecision:'approved', events:[], drawings:[drawing], usages,
    aliases:[alias], policy:{default:'review', name:'compatible', aliases:'compatible', removed:'breaking', meaning:'breaking'}}
  const clean = structuredClone(before)
  clean.version = 3
  clean.drawings[0].name = 'electric-pickup'
  clean.drawings[0].exceptions = []
  clean.aliases.push({name:'pickup', replacement:'electric-pickup', introduced:3, remove:5, reason:'Identify power source', apis})
  for (const use of clean.usages) {
    use.release = 3
    use.name = 'electric-pickup'
  }
  const blocked = structuredClone(clean)
  blocked.usages[0] = structuredClone(usages[0])
  blocked.aliases.shift()
  blocked.drawings[0].exceptions = structuredClone(drawing.exceptions)
  const mask = blocked.drawings[0].files[1]
  mask.proposal = 'window'
  mask.content = representations(svg.replace('</svg>', '<path d="M1 1H2"/></svg>')).mask
  return {before, blocked, clean}
}

export function releaseTrial(svg,affected=[]) {
  const {before, blocked, clean} = migrationExample(svg)
  return {blocked:compareRelease(before, blocked, affected), clean:compareRelease(before, clean, affected)}
}
