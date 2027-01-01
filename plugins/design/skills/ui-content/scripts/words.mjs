#!/usr/bin/env node
import './node-version.mjs';
// The wording faults a script can find. No dependency:
//
//   node scripts/words.mjs label|instruction [--term <name>]... [--voice <file>] "<text>"...
//
// Prints one line per fault and exits 1, or prints "no fault found" and exits 0. A clean result is not a good label: no
// script knows whether the words are true. --term names a product's own word or phrase, whose capitals and spelling stay.
//
// A project may hold its voice in a voice.manifest.json: --voice names it, or the nearest one up to the repository's top
// is used. A label is read as its surface "interface", an instruction as "instructions". Without one, or without that
// surface in it, the defaults here stand. A manifest that cannot be used exits 2 and is never skipped.
import { realpathSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { VoiceError, checkText, findManifest, forReader, readManifest } from './voice.mjs'

// Labels that do not say what happens. Matched against the whole label, so "Submit" is a fault and "Submit claim" is not.
export const VAGUE = ['click here', 'go', 'here', 'learn more', 'more', 'more info', 'read more', 'submit']
// Longer words with a plain one that does the same work: the table in references/instructions.md, checked against it.
export const PLAIN = {
  'initiate': 'start', 'commence': 'start', 'terminate': 'stop', 'utilize': 'use', 'prior to': 'before',
  'subsequent to': 'after', 'in order to': 'to', 'in the event that': 'if', 'ascertain': 'find out',
}
export const SENTENCE_WORDS = 20
// Faults that keep a control usable by everyone. No product term and no voice lifts them.
export const ACCESS = ['empty', 'vague', 'click']

const escape = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
const without = (text, terms) => terms.reduce((t, term) => t.replaceAll(new RegExp(`(?<![\\p{L}\\p{N}])${escape(term)}(?![\\p{L}\\p{N}])`, 'gu'), '\u0000'), text)
// "utilize" also stands for utilise, utilizes, utilized and utilizing.
const inflected = (word) => (word.includes(' ') ? escape(word) : `${escape(word.replace(/e$/, '')).replace('z', '[sz]')}(?:e|es|ed|ing|s)?`)

// When rules conflict, accessibility comes first, then the product's terms, the voice, and last the other defaults here.
// So these two see only the names the caller passes with --term. A term from a manifest never hides them.
const access = (label, given) => {
  const own = without(label, given), f = []
  if (/\bclick\b/i.test(own)) f.push({ fault: 'click', say: 'drop "Click": name the action, which also works by touch and keyboard' })
  if (VAGUE.includes(own.toLowerCase().replace(/[.:\u2026]+$/, ''))) f.push({ fault: 'vague', say: 'say what happens or what it leads to' })
  return f
}
const has = (voice, surface) => Boolean(voice) && Object.hasOwn(voice.surfaces, surface)
const named = (voice, surface) => (has(voice, surface) ? voice.terms.filter((t) => t.surfaces.includes(surface)).map((t) => t.write).flatMap((w) => [w, w.replaceAll("'", '\u2019'), w.replaceAll('\u2019', "'")]) : [])
const ranked = (defaults, text, surface, voice, given) => {
  if (!has(voice, surface)) return defaults
  const cards = voice.rules.filter((r) => r.surfaces.includes(surface)), replaced = cards.flatMap((r) => r.replaces ?? [])
  if (voice.casing[surface]) replaced.push('case')
  if (cards.some((r) => r.check.by === 'sentence')) replaced.push('long')
  return [...defaults.filter((x) => ACCESS.includes(x.fault) || !replaced.includes(x.fault)),
    // A name passed with --term is the product's own, so the voice leaves it alone too. When the voice's own word would be
    // flagged in a label, the fault stays and only that advice goes.
    ...checkText({ ...voice, terms: [...voice.terms, ...given.map((write) => ({ write, not: [], surfaces: [surface] }))] }, surface, text)
      .map((x) => ({ fault: `voice, ${x.rules.join(', ') || x.by}`, say: `"${x.found}": ${surface === 'interface' && x.write && access(x.write, given).length ? 'this voice does not use it; say what happens' : x.say}` }))]
}

export function checkLabel(text, { terms: given = [], voice } = {}) {
  const f = [], label = text.trim(), terms = named(voice, 'interface'), own = without(label, [...given, ...terms])
  if (!label) return [{ fault: 'empty', say: 'has no text' }]
  if (/\bplease\b/i.test(own)) f.push({ fault: 'please', say: 'drop "Please"' })
  f.push(...access(label, given))
  if (/(?<![\w-])(a|an|the)(?=\s)|^(An|The)\s/.test(own)) f.push({ fault: 'article', say: 'drop the article' })
  if (/[^.]\.$/.test(own)) f.push({ fault: 'full stop', say: 'drop the full stop' })
  if (/:$/.test(own)) f.push({ fault: 'colon', say: 'drop the colon' })
  // Sentence case: a capital first, and no later word with one capital and then lowercase. PNG and iOS keep theirs.
  const words = own.match(/[\p{L}\p{N}\u0000][\p{L}\p{N}'\u2019\u0000]*/gu) ?? []
  const shouting = own === own.toUpperCase() && words.some((w) => /^\p{Lu}{6,}$/u.test(w))
  if (shouting || /^\p{Ll}+$/u.test(words[0] ?? '') || words.slice(1).some((w) => /^\p{Lu}\p{Ll}+/u.test(w))) f.push({ fault: 'case', say: 'use sentence case, and pass a proper name with --term' })
  return ranked(f, label, 'interface', voice, given)
}

export function checkInstruction(text, { terms: given = [], voice } = {}) {
  const terms = [...given, ...named(voice, 'instructions')]
  const f = [], own = without(text, terms)
  if (!text.trim()) return [{ fault: 'empty', say: 'has no text' }]
  if (/\bplease\b/i.test(own)) f.push({ fault: 'please', say: 'drop "Please"' })
  for (const [long, short] of Object.entries(PLAIN)) if (new RegExp(`\\b${inflected(long)}\\b`, 'i').test(own)) f.push({ fault: 'plain word', say: `write "${short}", not "${long}"` })
  for (const sentence of text.split(/(?<=[.!?])\s+/)) {
    const n = sentence.trim().split(/\s+/).filter((w) => /[\p{L}\p{N}]/u.test(w)).length
    if (n > SENTENCE_WORDS) f.push({ fault: 'long', say: `a sentence holds ${n} words; look for a second step in it (over ${SENTENCE_WORDS})` })
  }
  return ranked(f, text, 'instructions', voice, given)
}

if (process.argv[1] && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url))) {
  const [kind, ...rest] = process.argv.slice(2), terms = [], texts = []
  let bad = !['label', 'instruction'].includes(kind), path
  for (let i = 0; i < rest.length; i++) {
    if (!['--term', '--voice'].includes(rest[i])) texts.push(rest[i])
    else if (!rest[i + 1]) bad = true
    else if (rest[i++] === '--term') terms.push(rest[i])
    else path = rest[i]
  }
  if (bad || !texts.length) { console.error('usage: node scripts/words.mjs label|instruction [--term <name>]... [--voice <file>] "<text>"...'); process.exit(2) }
  let voice
  try { path ??= findManifest(); voice = path && readManifest(path) } catch (e) { if (!(e instanceof VoiceError)) throw e; console.error(e.message); process.exit(2) }
  const surface = kind === 'label' ? 'interface' : 'instructions'
  if (voice) console.log(`voice: ${voice.name}, from ${path}${has(voice, surface) ? '' : `; it has no surface "${surface}", so the defaults stand`}`)
  const found = texts.flatMap((t) => (kind === 'label' ? checkLabel : checkInstruction)(t, { terms, voice }).map((x) => `${JSON.stringify(t)}: ${x.fault}: ${x.say}`))
  console.log(found.length ? found.join('\n') : 'no fault found')
  if (has(voice, surface)) for (const x of forReader(voice, surface)) console.log(`for a reader: ${x.rule}: ${x.ask}`)
  process.exit(found.length ? 1 : 0)
}
