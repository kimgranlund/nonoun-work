#!/usr/bin/env node
// The wording faults a script can find. No dependency:
//
//   node scripts/words.mjs label|instruction [--term <name>]... "<text>"...
//
// Prints one line per fault and exits 1, or prints "no fault found" and exits 0. A clean result is not a good label: no
// script knows whether the words are true. --term names a product's own word or phrase, whose capitals and spelling stay.
import { realpathSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

// Labels that do not say what happens. Matched against the whole label, so "Submit" is a fault and "Submit claim" is not.
export const VAGUE = ['click here', 'go', 'here', 'learn more', 'more', 'more info', 'read more', 'submit']
// Longer words with a plain one that does the same work: the table in references/instructions.md, checked against it.
export const PLAIN = {
  'initiate': 'start', 'commence': 'start', 'terminate': 'stop', 'utilize': 'use', 'prior to': 'before',
  'subsequent to': 'after', 'in order to': 'to', 'in the event that': 'if', 'ascertain': 'find out',
}
export const SENTENCE_WORDS = 20

const escape = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
const without = (text, terms) => terms.reduce((t, term) => t.replaceAll(new RegExp(`(?<![\\p{L}\\p{N}])${escape(term)}(?![\\p{L}\\p{N}])`, 'gu'), '\u0000'), text)
// "utilize" also stands for utilise, utilizes, utilized and utilizing.
const inflected = (word) => (word.includes(' ') ? escape(word) : `${escape(word.replace(/e$/, '')).replace('z', '[sz]')}(?:e|es|ed|ing|s)?`)

export function checkLabel(text, { terms = [] } = {}) {
  const f = [], label = text.trim(), own = without(label, terms)
  if (!label) return [{ fault: 'empty', say: 'has no text' }]
  if (/\bplease\b/i.test(own)) f.push({ fault: 'please', say: 'drop "Please"' })
  if (/\bclick\b/i.test(own)) f.push({ fault: 'click', say: 'drop "Click": name the action, which also works by touch and keyboard' })
  if (VAGUE.includes(own.toLowerCase().replace(/[.:\u2026]+$/, ''))) f.push({ fault: 'vague', say: 'say what happens or what it leads to' })
  if (/(?<![\w-])(a|an|the)(?=\s)|^(An|The)\s/.test(own)) f.push({ fault: 'article', say: 'drop the article' })
  if (/[^.]\.$/.test(own)) f.push({ fault: 'full stop', say: 'drop the full stop' })
  if (/:$/.test(own)) f.push({ fault: 'colon', say: 'drop the colon' })
  // Sentence case: a capital first, and no later word with one capital and then lowercase. PNG and iOS keep theirs.
  const words = own.match(/[\p{L}\p{N}\u0000][\p{L}\p{N}'\u2019\u0000]*/gu) ?? []
  const shouting = own === own.toUpperCase() && words.some((w) => /^\p{Lu}{6,}$/u.test(w))
  if (shouting || /^\p{Ll}+$/u.test(words[0] ?? '') || words.slice(1).some((w) => /^\p{Lu}\p{Ll}+/u.test(w))) f.push({ fault: 'case', say: 'use sentence case, and pass a proper name with --term' })
  return f
}

export function checkInstruction(text, { terms = [] } = {}) {
  const f = [], own = without(text, terms)
  if (!text.trim()) return [{ fault: 'empty', say: 'has no text' }]
  if (/\bplease\b/i.test(own)) f.push({ fault: 'please', say: 'drop "Please"' })
  for (const [long, short] of Object.entries(PLAIN)) if (new RegExp(`\\b${inflected(long)}\\b`, 'i').test(own)) f.push({ fault: 'plain word', say: `write "${short}", not "${long}"` })
  for (const sentence of text.split(/(?<=[.!?])\s+/)) {
    const n = sentence.trim().split(/\s+/).filter((w) => /[\p{L}\p{N}]/u.test(w)).length
    if (n > SENTENCE_WORDS) f.push({ fault: 'long', say: `a sentence holds ${n} words; look for a second step in it (over ${SENTENCE_WORDS})` })
  }
  return f
}

if (process.argv[1] && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url))) {
  const [kind, ...rest] = process.argv.slice(2), terms = [], texts = []
  let bad = !['label', 'instruction'].includes(kind)
  for (let i = 0; i < rest.length; i++) {
    if (rest[i] !== '--term') texts.push(rest[i])
    else if (rest[++i]) terms.push(rest[i])
    else bad = true
  }
  if (bad || !texts.length) { console.error('usage: node scripts/words.mjs label|instruction [--term <name>]... "<text>"...'); process.exit(2) }
  const found = texts.flatMap((t) => (kind === 'label' ? checkLabel : checkInstruction)(t, { terms }).map((x) => `${JSON.stringify(t)}: ${x.fault}: ${x.say}`))
  console.log(found.length ? found.join('\n') : 'no fault found')
  process.exit(found.length ? 1 : 0)
}
