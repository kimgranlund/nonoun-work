#!/usr/bin/env node
import './node-version.mjs';
// The commands for one voice.manifest.json. No dependency. Run with no command for the usage.
// Exit 0: done, nothing to fix. 1: something to fix or ask. 2: the call or a file cannot be used.
import { existsSync, readFileSync, realpathSync, writeFileSync } from 'node:fs'
import { basename, dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { CASINGS, FILE, SCHEMA, VoiceError, against, casingHits, checkText, choices, contractionHits, findManifest, forReader, problems, readManifest } from './voice.mjs'

const USAGE = `usage: node scripts/author.mjs <command>
  propose <answers.json> [--out <file>]       a manifest from an interview, with every choice nobody stated marked as inferred
  test [<manifest>]                           does each card catch its own Don't and pass its own Do
  check <surface> [--warning] [--voice <manifest>] <file> | --text "<text>"
  guide [<manifest>] [--out <file>] [--check] write the style guide, or compare it with the manifest
  headline <readings.json>                    count what three people said a title is about
  schema                                      print the format as JSON Schema
Without a manifest named, the nearest ${FILE} up to the repository's top is used.`
const q = (s) => JSON.stringify(s), many = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`

// How many approved texts a casing or contraction choice needs before it may be inferred.
export const ENOUGH = 3
// A manifest from the answers: the answers are the manifest's own fields, plus `heard`, the names of the choices somebody
// stated. Any other choice is marked as inferred, so a forgotten mark reads as "ask", never as "agreed".
export function propose({ heard = [], ...answers }) {
  const m = { format: 1, ...answers }, because = {}, ask = []
  for (const k of ['casing', 'contractions']) m[k] = m[k] ?? {}
  for (const k of ['rules', 'terms', 'banned', 'examples', 'inferred']) m[k] = m[k] ?? []
  const bad = problems(m)
  if (bad.length) return { manifest: m, bad, ask }
  m.casing = { ...m.casing }; m.contractions = { ...m.contractions }
  for (const s of Object.keys(m.surfaces)) {
    const said = m.examples.filter((x) => x.surface === s).map((x) => x.text), names = m.terms.filter((t) => t.surfaces.includes(s)).map((t) => t.write)
    // A casing is a choice about short lines. The approved lines settle it when they fit one casing and no other.
    if (!m.casing[s] && said.length && said.every((t) => t.length <= 80 && !/[.!?]$/.test(t))) {
      const plain = said.map((t) => names.reduce((r, n) => r.replaceAll(n, '0'), t)), fit = CASINGS.filter((c) => plain.every((t) => !casingHits(t, c).length))
      if (said.length >= ENOUGH && fit.length === 1) { m.casing[s] = fit[0]; because[`casing.${s}`] = `all ${said.length} approved texts fit ${fit[0]} case and no other` } else ask.push(`casing.${s}: ${said.length} approved texts do not settle it`)
    }
    if (!m.contractions[s] && said.length) {
      const short = said.filter((t) => contractionHits(t, 'avoid').length).length, full = said.filter((t) => contractionHits(t, 'use').length).length
      const pick = short >= ENOUGH && !full ? 'use' : full >= ENOUGH && !short ? 'avoid' : null
      if (pick) { m.contractions[s] = pick; because[`contractions.${s}`] = `${short || full} approved texts ${pick === 'use' ? 'use contractions and none spells one out' : 'spell them out and none uses one'}` } else ask.push(`contractions.${s}: ${short} approved texts use one, ${full} spell one out`)
    }
  }
  const all = choices(m), marked = m.inferred.map((x) => x.field)
  heard.forEach((h, i) => {
    if (!all.includes(h)) bad.push({ field: `heard[${i}]`, say: `${q(h)} names no choice in these answers` })
    else if (marked.includes(h)) bad.push({ field: `heard[${i}]`, say: `${q(h)} is also under inferred` })
  })
  m.inferred = [...m.inferred, ...all.filter((c) => !heard.includes(c) && !marked.includes(c)).map((field) => ({ field, because: because[field] ?? 'drafted for this voice; nobody stated it' }))]
  const order = Object.keys(SCHEMA.properties)
  return { manifest: Object.fromEntries(order.filter((k) => k in m).map((k) => [k, m[k]])), bad, ask }
}

// Does the manifest agree with itself? A scripted card must catch its Don't and pass its Do on every surface it names, and
// each Do and approved text must be clean under the whole voice. A reader's card is listed, never passed.
export function testManifest(m) {
  const faults = [], reader = [], why = (list) => list.map((f) => `${f.rules[0] ?? f.by} ("${f.found}")`).join(', ')
  const flat = (t) => t.trim().replace(/\s+/g, ' ').replace(/[‘’]/g, "'")
  const opposed = (text, surfaces, field) => m.rules.forEach((r, i) => {
    const overlap = surfaces.filter((s) => r.surfaces.includes(s))
    if (overlap.length) r.dont.forEach((t, j) => {
      if (flat(t) === flat(text)) faults.push(`${field}: same example as rules[${i}].dont[${j}] (${r.id}) on ${overlap.join(', ')}`)
    })
  })
  // A required term masks matches inside its name. Check exact bans separately.
  const requested = (text, surfaces, field) => m.banned.forEach((ban, i) => {
    const overlap = surfaces.filter((s) => ban.surfaces.includes(s))
    if (overlap.length && flat(text).toLowerCase() === flat(ban.phrase).toLowerCase())
      faults.push(`${field}: ${q(text)} conflicts with banned[${i}].phrase on ${overlap.join(', ')}`)
  })
  m.terms.forEach((t, i) => requested(t.write, t.surfaces, `terms[${i}].write`))
  m.banned.forEach((b, i) => { if (b.instead) requested(b.instead, b.surfaces, `banned[${i}].instead`) })
  m.examples.forEach((x, i) => opposed(x.text, [x.surface], `examples[${i}].text`))
  let scripted = 0
  m.rules.forEach((r, i) => {
    const own = (t, s) => checkText(m, s, t).filter((f) => f.rules.includes(r.id)), at = (k, j) => `rules[${i}].${k}[${j}] (${r.id})`
    if (r.check.by === 'reader') reader.push(r)
    else {
      scripted++
      for (const s of r.surfaces) r.dont.forEach((t, j) => { if (!own(t, s).length) faults.push(`${at('dont', j)}: ${q(t)} is not caught by its own rule on ${s}`) })
    }
    r.do.forEach((t, j) => {
      const field = at('do', j)
      opposed(t, r.surfaces, field)
      const all = r.surfaces.map((s) => checkText(m, s, t))
      all.forEach((hits, k) => {
        const surface = r.surfaces[k]
        for (const hit of hits) {
          if (hit.rules.includes(r.id)) faults.push(`${field}: ${q(t)} breaks its own rule on ${surface}`)
          else {
            // A multi-surface example may need different capitals for a title and a label.
            if (hit.by === 'casing' && !hit.rules.length && all.some((x) => !x.length)) continue
            const other = hit.rules.map((id) => `rules[${m.rules.findIndex((x) => x.id === id)}] (${id})`)
            if (!other.length && hit.by === 'banned') other.push(`banned[${m.banned.findIndex((x) => flat(x.phrase).toLowerCase() === flat(hit.found).toLowerCase() && x.surfaces.includes(surface))}]`)
            faults.push(`${field}: ${q(t)} breaks ${other.join(', ') || hit.by} on ${surface}`)
          }
        }
      })
    })
  })
  m.examples.forEach((x, i) => { const f = checkText(m, x.surface, x.text); if (f.length) faults.push(`examples[${i}]: the approved ${x.surface} ${q(x.text)} breaks ${why(f)}`) })
  return { faults, scripted, reader }
}

// Advice for writers. A warning is explicitly marked by the caller, never guessed from prose.
export function checkWriting(m, surface, text, warning = false) {
  const safe = (word) => !/\bclick\b/i.test(word) && !/^(?:go|here|learn more|more|more info|read more|submit)[.:…]*$/i.test(word)
  return checkText(m, surface, text).flatMap((fault) => {
    if (warning && fault.by === 'contractions' && m.contractions[surface] === 'use') return []
    if (!fault.write || safe(fault.write.trim().replace(/\s+/g, ' '))) return [fault]
    const { write, ...rest } = fault
    return [{ ...rest, say: 'the voice and accessibility rules disagree. Name the action for keyboard, touch and mouse users.' }]
  })
}

// Text for Markdown: nothing in a manifest can open a tag, a link or a table cell.
const md = (s) => s.replace(/\s+/g, ' ').trim().replace(/[\\`*_[\]<>|]/g, '\\$&')
const MARK = 'Generated by authoring-voice from '
export function guide(m, from = FILE) {
  const open = new Map(m.inferred.map((x) => [x.field, x.because])), flag = (field) => (open.has(field) ? ' (inferred, not confirmed)' : '')
  const block = (title, lines) => (lines.length ? [`## ${title}`, '', ...lines, ''] : []), on = (x) => x.surfaces.join(', ')
  const checked = { banned: 'script, from the banned phrases', terms: 'script, from the terms', casing: 'script, from the casing', contractions: 'script, from the contractions', sentence: 'script, by sentence length', pattern: 'script, by pattern' }
  return [
    `<!-- ${MARK}${from}. Do not edit this page: change the manifest and generate it again. -->`, '',
    `# How ${md(m.name)} writes`, '', `This page is generated from \`${from}\`. An edit made here is lost: change that file instead.`, '',
    ...block('Still to confirm', m.inferred.map((x) => `- ${md(x.field)}: ${md(x.because)}`)),
    ...block('Surfaces', Object.entries(m.surfaces).map(([s, { tone }]) => `- **${s}**: ${md(tone)}${flag(`surfaces.${s}`)}${m.casing[s] ? ` Casing: ${m.casing[s]}${flag(`casing.${s}`)}.` : ''}${m.contractions[s] ? ` Contractions: ${m.contractions[s]}${flag(`contractions.${s}`)}.` : ''}`)),
    ...block('Headlines', m.headline ? [`From ${m.headline.least} to ${m.headline.most}${flag('headline')}.`] : []),
    ...block('Rules', m.rules.flatMap((r) => [`### ${md(r.rule)}${flag(`rules.${r.id}`)}`, '', md(r.reason), '', `- Where: ${on(r)}`, ...r.do.map((t) => `- Do: ${md(t)}`), ...r.dont.map((t) => `- Don't: ${md(t)}`), `- Why not: ${md(r.whyNot)}`, `- Checked by: ${checked[r.check.by] ?? `a reader. ${md(r.check.ask)}`}`, `- Source: ${md(r.source)}`, ''])).slice(0, m.rules.length ? -1 : undefined),
    ...block('Terms', m.terms.map((t) => `- Write **${md(t.write)}**${t.not.length ? `, not ${t.not.map(md).join(', ')}` : ''}${t.meaning ? `: ${md(t.meaning)}` : ''} (${on(t)})${flag(`terms.${t.write}`)}`)),
    ...block('Phrases this voice never uses', m.banned.map((b) => `- ${md(b.phrase)}${b.instead ? `; write ${md(b.instead)}` : ''} (${on(b)})${flag(`banned.${b.phrase}`)}`)),
    ...block('Approved examples', m.examples.map((x) => `- ${x.surface}: ${md(x.text)} (${md(x.source)})`)),
  ].join('\n').replace(/\n+$/, '\n')
}

// Markdown without what is not prose: front matter, code, comments and link targets. Lines keep their numbers.
const mask = (text) => text.replace(/[^\n]/g, '\uFFFC')
export function prose(t) {
  let fence = '', comment = false
  const text = t.replace(/^\uFEFF?---\n[\s\S]*?\n---(?=\n|$)/, mask).split('\n').map((line) => {
    const run = /^ {0,3}(`{3,}|~{3,})/.exec(line)
    // Fences inside an HTML comment are examples too. A comment marker inside code is literal.
    if (!fence && (comment || !run)) {
      const inside = comment
      for (const [token] of line.matchAll(/`[^`\n]+`|<!--|-->/g)) {
        if (token === '<!--') comment = true
        if (token === '-->') comment = false
      }
      if (inside) return line
    }
    if (fence) {
      if (run && run[1].startsWith(fence) && /^[ \t\r]*$/.test(line.slice(run[0].length))) fence = ''
    } else {
      if (!run || (run[1][0] === '`' && line.slice(run[0].length).includes('`'))) return line
      fence = run[1]
    }
    return mask(line)
  }).join('\n')
  return [/<!--[\s\S]*?-->/g, /`[^`\n]+`/g, /(?<=\])\([^)\n]*\)/g, /https?:\/\/[^\s)>]+/g].reduce((s, re) => s.replace(re, mask), text)
}

const note = { type: 'string', pattern: '\\S' }, READING = { type: 'object', additionalProperties: false, required: ['reader', 'kind', 'said', 'subject', 'point'], properties: { reader: note, kind: { enum: ['person', 'model'] }, said: note, subject: { type: 'boolean' }, point: { type: 'boolean' } } }
const RECORD = { type: 'object', additionalProperties: false, required: ['title', 'subject', 'point', 'readings'], properties: { title: note, subject: note, point: note, readings: { type: 'array', items: READING } } }
// Three people, and at least two whose own words give the subject and the point. A model's reading is shown, never counted.
export function headline(record) {
  const bad = against(RECORD, record)
  if (bad.length) return { verdict: 'refused', bad }
  const people = record.readings.filter((r) => r.kind === 'person'), right = people.filter((r) => r.subject && r.point).length, models = record.readings.length - people.length
  const who = people.map((r) => r.reader.normalize('NFKC').trim().replace(/\s+/g, ' ').toLowerCase()), twice = who.findIndex((w, i) => who.indexOf(w) < i)
  if (twice >= 0) return { verdict: 'refused', bad: [{ field: 'readings', say: `${q(people[twice].reader)} reads twice; each reader counts once` }] }
  if (people.length > 3) return { verdict: 'refused', bad: [{ field: 'readings', say: `holds ${people.length} people; the test is three. Start a new record for a new title` }] }
  return { verdict: people.length < 3 ? 'pending' : right >= 2 ? 'pass' : 'fail', people: people.length, right, models }
}

function main([command, ...rest]) {
  const opt = {}, args = []
  for (let i = 0; i < rest.length; i++) {
    const k = rest[i]
    if (k === '--warning' && command === 'check') opt.warning = true
    else if (k === '--check') opt.check = true
    else if (['--out', '--voice', '--text'].includes(k)) { if (rest[i + 1] === undefined) return usage(); opt[k.slice(2)] = rest[++i] } else if (k.startsWith('--')) return usage()
    else args.push(k)
  }
  const json = (p) => { try { return JSON.parse(readFileSync(p, 'utf8')) } catch (e) { throw new VoiceError(`${p}: ${e instanceof SyntaxError ? `is not JSON: ${e.message}` : 'cannot be read'}`) } }
  const manifest = (named) => { const p = named ?? findManifest(); if (!p) throw new VoiceError(`no ${FILE} here or above, up to the repository's top; propose one from an interview, or name the file`); return [p, readManifest(p)] }
  const lines = (list) => list.forEach((x) => console.log(x)), shown = (x) => `${x.field}: ${x.say}`

  if (command === 'schema') { console.log(JSON.stringify(SCHEMA, null, 2)); return 0 }
  if (command === 'propose' && args.length === 1) {
    const answers = json(args[0])
    if (answers === null || typeof answers !== 'object' || Array.isArray(answers)) throw new VoiceError(`${args[0]}: must hold an object`)
    if ('heard' in answers && !Array.isArray(answers.heard)) throw new VoiceError(`${args[0]}: heard: must be an array of choices, such as "casing.title"`)
    const { manifest: m, bad, ask } = propose(answers)
    if (bad.length) { console.error(bad.map((x) => `to ask or fix: ${shown(x)}`).join('\n')); return 1 }
    const out = `${JSON.stringify(m, null, 2)}\n`
    if (opt.out) { if (existsSync(opt.out)) throw new VoiceError(`${opt.out} exists; a proposal never replaces a manifest. Name another file and compare`); writeFileSync(opt.out, out) } else process.stdout.write(out)
    console.error([...ask.map((x) => `could ask: ${x}`), `${m.inferred.length} of ${choices(m).length} choices are inferred: confirm each, then delete its line under "inferred"`].join('\n'))
    return 0
  }
  if (command === 'test' && args.length <= 1) {
    const [p, m] = manifest(args[0]), { faults, scripted, reader } = testManifest(m)
    lines(faults.map((f) => `fault ${f}`)); lines(reader.map((r) => `not tested, a reader judges: ${r.id}: ${r.check.ask}`))
    console.log(`${p}: ${faults.length ? many(faults.length, 'fault') : 'agrees with itself'}; ${many(scripted, 'card')} tested, ${reader.length} left to a reader, ${many(m.examples.length, 'approved text')} read, ${many(m.inferred.length, 'choice')} not confirmed`)
    return faults.length ? 1 : 0
  }
  if (command === 'check' && args.length === (opt.text === undefined ? 2 : 1)) {
    const [p, m] = manifest(opt.voice), [surface, file] = args
    let t = opt.text, left = t
    if (t === undefined) { try { t = readFileSync(file, 'utf8') } catch { throw new VoiceError(`${file}: cannot be read`) } t = left = t.replace(/\r\n/g, '\n'); if (/\.(md|markdown|mdx)$/i.test(file)) { t = prose(t); left = t.replace(/[\uFFFC#>*_|~-]/g, '') } }
    if (!left.trim()) throw new VoiceError(`${file ?? 'the text'}: holds nothing to judge`)
    const faults = checkWriting(m, surface, t, opt.warning), ask = forReader(m, surface)
    console.log(`voice: ${m.name}; surface: ${surface}; manifest: ${p}`)
    lines(faults.map((f) => `fault line ${t.slice(0, f.at).split('\n').length}: ${f.rules.join(', ') || f.by}: "${f.found}": ${f.say}${f.inferred ? ' (inferred rule, not confirmed)' : ''}`))
    lines(ask.map((x) => `for a reader: ${x.rule}: ${x.ask}`))
    console.log(`${faults.length ? many(faults.length, 'fault') : 'no fault a script can find'}; ${many(ask.length, 'question')} for a reader`)
    return faults.length ? 1 : 0
  }
  if (command === 'guide' && args.length <= 1) {
    const [p, m] = manifest(args[0]), out = opt.out ?? join(dirname(p), 'voice-guide.md'), want = guide(m, basename(p)), now = existsSync(out) ? readFileSync(out, 'utf8') : null
    if (opt.check) { console.log(now === want ? `ok: ${out} matches ${p}` : `drift: ${out} ${now === null ? 'is missing' : `differs from ${p}`}; put the change in the manifest, then generate the guide again`); return now === want ? 0 : 1 }
    if (now !== null && !now.startsWith(`<!-- ${MARK}`)) throw new VoiceError(`${out} exists and was not generated from a manifest; name another file with --out`)
    writeFileSync(out, want); console.log(`wrote: ${out}`)
    return 0
  }
  if (command === 'headline' && args.length === 1) {
    const r = headline(json(args[0]))
    if (r.bad) throw new VoiceError(r.bad.map((x) => `${args[0]}: ${shown(x)}`).join('\n'))
    console.log(`${r.verdict}: ${r.right} of ${r.people} people gave the subject and the point${r.people < 3 ? `; ${3 - r.people} more to ask` : ''}${r.models ? `; ${many(r.models, 'model reading')} not counted` : ''}`)
    return r.verdict === 'pass' ? 0 : 1
  }
  return usage()
}
const usage = () => { console.error(USAGE); return 2 }

if (process.argv[1] && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url))) {
  try { process.exitCode = main(process.argv.slice(2)) } catch (e) { if (!(e instanceof VoiceError)) throw e; console.error(e.message); process.exitCode = 2 }
}
