#!/usr/bin/env node
import './node-version.mjs';
// The skill's own check. No dependency: node scripts/check.mjs
//
// Each check reads the guides, the skill's text files or the functions of scripts/values.mjs and scripts/words.mjs, and
// returns the faults it finds. Each has a negative control: a copy with one fault planted, on which the check must fail. A control that passes
// is itself a failure, so a check can never go quiet. A control made with bites() also names the faults it must raise,
// and no others. The same examples in a real page: check-examples-browser.mjs, which needs Playwright.
import { spawnSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join, normalize, relative } from 'node:path'
import { fileURLToPath } from 'node:url'
import * as values from './values.mjs'
import * as words from './words.mjs'
import { REPLACEABLE, problems } from './voice.mjs'

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..')
const walk = (dir) => readdirSync(dir).flatMap((n) => { const p = join(dir, n); return n === '.git' || n === 'node_modules' ? [] : statSync(p).isDirectory() ? walk(p) : [p] })
const SKILL = 'SKILL.md', VALUES = 'references/values.md', LABELS = 'references/labels.md', STEPS = 'references/instructions.md'
// The command runs in a folder of its own, so a voice of the project this check runs in cannot change the result.
const SCRATCH = mkdtempSync(join(tmpdir(), 'ui-content-'))
process.on('exit', () => rmSync(SCRATCH, { recursive: true, force: true }))
const cliIn = (cwd, ...args) => { const r = spawnSync(process.execPath, [join(ROOT, 'scripts/words.mjs'), ...args], { encoding: 'utf8', cwd }); return { status: r.status, out: r.stdout + r.stderr } }
const cli = (...args) => cliIn(SCRATCH, ...args)
const load = () => {
  const files = walk(ROOT).filter((p) => /\.(md|mjs|js|json|css|html)$/.test(p)).map((p) => [relative(ROOT, p), readFileSync(p, 'utf8')])
  return { files, docs: Object.fromEntries(files.filter(([p]) => p.endsWith('.md'))), values: { ...values }, words: { ...words }, cli, cliIn }
}
const slug = (h) => h.toLowerCase().replace(/[^a-z0-9 -]/g, '').trim().replace(/ +/g, '-')
const MINUS = '−', INF = '∞', NBSP = ' '
// The rules, by the text that opens each, under the one file that is its home.
const RULES = {
  [SKILL]: ['## When rules conflict', '## Quick edit', '## Boundaries'],
  [VALUES]: ['**Figures.**', '**Signs.**', '**Editing a signed value.**', '**Units.**', '**Dimensions.**', '**Floors.**', '**Widths that hold.**', '**Time.**', '**Plurals.**', '**Compact numbers.**', '**No value.**'],
  [LABELS]: ['**Labels.**', '**A heading tells people where they are going.', '| Surface | Writing principle |', '**Copy and save.**', '**Empty states.**', '**Loading states.**', '**Translation.**', '**Check words and implementation separately.**'],
  [STEPS]: ['**Use the same term for the same thing.', '**Control the vocabulary.**', '**Put prerequisites first.**', '**Give a direct instruction.**', '**Make responsibility explicit.**', '**Include a check.**', 'sets a 20-word limit', '**Plain words.**', '**Proposed agent wording.**', '**Recommended release check.**'],
}
// Every sentence of the guides that matches the first pattern must match the second, and at least one must exist: a rule
// turned round in prose ("zero prints with a plus sign") is a fault that no example shows.
const STATEMENTS = [
  ['zero has no sign', /\bzero prints\b/i, /\bzero prints with no sign\b/i],
  ['no Please or Click in a label', /[“"](please|click)[”"]|\bwith (please|click)\b/i, /\b(no|never|without|drop|finds) (“|")?(please|click)\b/i],
  ['sentence case', /\bin (sentence|title) case\b/i, /\bin sentence case\b/i],
]

// Drafts of other fields: [options, text, committed number or the reason for no commit].
const FIELDS = [[{ min: 0, max: 100, step: 1 }, '-5', 'range'], [{ min: 0, max: 100, step: 1 }, '\u22125', 'range'], [{ min: 0, max: 100, step: 1 }, '50', 50], [{ min: 0, max: 100, step: 1 }, '100', 100],
  [{ min: 0, max: 100, step: 1 }, '101', 'range'], [{ min: 0, max: 100, step: 1 }, '0.5', 'step'], [{ min: 1, max: 9, step: 2 }, '3', 3], [{ min: 1, max: 9, step: 2 }, '4', 'step'],
  [{ min: 0, max: 1, step: 0.05 }, '0.15', 0.15], [{ min: 0, max: 1, step: 0.05 }, '0.12', 'step'], [{ min: -1, max: 0, step: 0.25 }, '-0.75', -0.75], [{ min: 0, max: 1, step: 1e-7 }, '0.0000003', 3e-7]]

// Signed formatting: the locales of issue #398. ar-EG, he-IL and fa-IR open a signed number with a direction mark.
const LOCALES = ['en-US', 'ar-EG', 'he-IL', 'fa-IR']
// Drafts of the en-US field in values.mjs (-12 to +12, step 0.1): text to committed number, or null for no commit.
const DRAFTS = [['\u22126.0', -6], ['-6.0', -6], ['+6', 6], ['6', 6], ['0', 0], ['\u22120', 0], ['0.5', 0.5], ['-0.3', -0.3], ['12', 12], ['-12', -12],
  ['', null], ['-', null], ['\u2212', null], ['+', null], ['.', null], ['6abc', null], ['6 dB', null], ['--6', null], ['1e1', null], ['0.15', null], ['13', null], ['\u221212.1', null]]

// What each documented action really puts on the clipboard or in a file, by the table's Result cell. The facts are read
// from these bytes, not from the table.
const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=', 'base64')
const layers = JSON.stringify({ layers: [{ type: 'text', text: 'Total' }, { type: 'rect', width: 320, height: 180 }] })
const flat = JSON.stringify({ layers: [{ type: 'image', data: `data:image/png;base64,${PNG.toString('base64')}` }] })
const PAYLOADS = {
  'Structured clipboard text': { to: 'clipboard', type: 'text/plain', bytes: Buffer.from(layers) },
  'Structured clipboard text holding one bitmap': { to: 'clipboard', type: 'text/plain', bytes: Buffer.from(flat) },
  'Clipboard bitmap': { to: 'clipboard', type: 'image/png', bytes: PNG },
  'Saved interchange file': { to: 'file', type: 'application/json', bytes: Buffer.from(layers) },
}
const isPng = (b) => b.subarray(0, 8).equals(Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]))
const facts = ({ to, type, bytes }) => {
  if (isPng(bytes)) return { to, type, format: 'PNG', oneImage: true, importer: false }
  const doc = JSON.parse(bytes.toString('utf8')), [only] = doc.layers
  return { to, type, format: 'JSON', importer: true, oneImage: doc.layers.length === 1 && only.type === 'image' && isPng(Buffer.from(only.data.split(',')[1], 'base64')) }
}
const FORMATS = ['PNG', 'JSON', 'SVG', 'JPEG', 'PDF']
// The faults of one row's wording against the payload it describes.
const wording = ({ label, recipient, editable, support }, payload) => {
  const f = [], is = facts(payload), said = `${label} ${support}`, words = label.split(' ')
  const verb = is.to === 'file' ? 'Save' : 'Copy'
  if (words[0] !== verb) f.push(`verb is not ${verb}`)
  for (const w of words) if (FORMATS.includes(w.toUpperCase()) && w !== w.toUpperCase()) f.push(`format ${w} loses its capitals`)
  if (words.slice(1).some((w) => /^[A-Z]/.test(w) && !FORMATS.includes(w.toUpperCase()))) f.push('not in sentence case')
  for (const fmt of FORMATS) if (fmt !== is.format && new RegExp(`\\b${fmt}\\b`, 'i').test(said)) f.push(`names ${fmt}, but the payload is ${is.format}`)
  // A bitmap or a file is known by its format; text on the clipboard by the one recipient that can read it.
  if (is.type !== 'text/plain' && !new RegExp(`\\b${is.format}\\b`, 'i').test(label)) f.push(`label does not name ${is.format}`)
  if (is.type === 'text/plain' && !/\bfor importer\b/.test(label)) f.push('label does not name the importer')
  if (is.type === 'text/plain' && !/\bpaste into the import field\b/i.test(support)) f.push('no visible paste instruction')
  if (is.importer !== /\bimporter\b/i.test(recipient)) f.push(`recipient is ${JSON.stringify(recipient)}`)
  if (is.importer && is.oneImage && !(/\bimage\b/.test(label) && /\bone image\b/.test(support))) f.push('does not say it imports as one image')
  if (!is.oneImage && /\bimage\b/i.test(said)) f.push('says image, but the payload holds layers')
  if (is.oneImage && /\b(layers|editable)\b/i.test(said)) f.push('claims editable layers, but the payload is one image')
  if (editable !== (is.oneImage ? 'One image' : 'Layers')) f.push(`editable as ${editable}, but the payload is ${is.oneImage ? 'one image' : 'layers'}`)
  return f
}
const cells = (line) => line.split('|').slice(1, -1).map((x) => x.trim())
// The rows under one table head, in one guide.
const table = (c, file, head) => {
  const lines = c.docs[file].split('\n'), rows = []
  for (let i = lines.indexOf(head) + 2; i > 1 && lines[i]?.startsWith('|'); i++) rows.push(cells(lines[i]))
  return rows
}
// A number as a guide writes it for a machine, with or without code marks.
const num = (cell) => Number(cell.replaceAll('`', ''))
// Rows of a table whose later cells are what a helper prints for the first; an empty table is a fault.
const printed = (c, head, ...shows) => {
  const rows = table(c, VALUES, head)
  if (!rows.length) return [`${VALUES}: no rows under ${head}`]
  return rows.flatMap(([n, ...out]) => shows.flatMap((show, k) => {
    const got = show(num(n)).replaceAll('\u00A0', ' ')
    return got === out[k] ? [] : [`${n} prints ${JSON.stringify(got)}, but the guide says ${JSON.stringify(out[k])}`]
  }))
}
const actions = (c) => table(c, LABELS, '| Result | Label | Recipient | Editable as | Supporting text |')
  .map(([result, label, recipient, editable, support]) => ({ result, label, recipient, editable, support }))

// A voice for the checks below. It asks for things this skill's defaults refuse, and for one thing no voice may have.
const ALL = ['interface', 'instructions', 'article'], card = (id, surfaces, check, more) => ({ id, rule: id, reason: 'a test', surfaces, do: ['a'], dont: ['b'], whyNot: 'a test', check, source: 'a test', ...more })
const VOICE = {
  format: 1, name: 'Test voice', who: 'product', surfaces: Object.fromEntries(ALL.map((s) => [s, { tone: `quiet ${s}` }])), casing: { interface: 'lower' }, contractions: { instructions: 'avoid' },
  rules: [card('ask-first', ['instructions'], { by: 'reader', ask: 'Does it ask?' }, { replaces: ['please'] }), card('long-steps', ['instructions'], { by: 'sentence', max: 30 }), card('story', ['article'], { by: 'pattern', pattern: 'patch' })],
  terms: [{ write: 'click', not: ['choose'], surfaces: ['interface'] }, { write: 'Song Mode', not: ['loop view'], surfaces: ['interface'] }, { write: 'utilize', not: [], surfaces: ['instructions'] },
    ...['read', 'Click to Ride', 'patch bay'].map((write) => ({ write, not: write === 'Click to Ride' ? ['board'] : [], surfaces: ['interface'] }))],
  banned: [{ phrase: 'song', surfaces: ['interface'] }, { phrase: 'save', surfaces: ['article'] }], examples: [], inferred: [],
}
const wordy = (n) => `${Array(n).fill('word').join(' ')}.`
// Kind, text, the faults with this skill's defaults, and the faults with the voice above.
const RANKED = [
  ['label', 'Export audio', [], ['voice, casing']], ['label', 'export audio', ['case'], []],
  ['label', 'click to export', ['click', 'case'], ['click']], ['label', 'submit', ['vague', 'case'], ['vague']], ['label', 'choose format', ['case'], ['voice, terms']],
  // A manifest's term inside a vague label or an instruction to click hides neither.
  ['label', 'read more', ['vague', 'case'], ['vague']], ['label', 'Click to Ride', ['click', 'case'], ['click']], ['label', 'board now', ['case'], ['voice, terms']],
  ['label', 'open Song Mode', ['case'], []], ['label', 'open song', ['case'], ['voice, banned']], ['label', 'open loop view', ['case'], ['voice, terms']],
  ['label', 'save patch', ['case'], []], ['instruction', 'Please save the patch.', ['please'], []], ['instruction', 'Open it and utilize the menu.', ['plain word'], []],
  ['instruction', wordy(25), ['long'], []], ['instruction', wordy(31), ['long'], ['voice, long-steps']], ['instruction', 'Don\u2019t close it.', [], ['voice, contractions']],
]

const CHECKS = {
  // Front matter a strict host can read: a name equal to the folder's, a plain one-line description within the limit.
  frontMatter(c) {
    const f = [], m = /^---\n([\s\S]*?)\n---\n/.exec(c.docs[SKILL])
    if (!m) return ['SKILL.md has no front matter']
    const name = (/^name: (.*)$/m.exec(m[1]) || [])[1], desc = (/^description: (.*)$/m.exec(m[1]) || [])[1]
    if (name !== 'ui-content') f.push(`name is ${JSON.stringify(name)}, not "ui-content"`)
    if (!desc) return [...f, 'SKILL.md has no description']
    if (desc.length > 1024) f.push(`description is ${desc.length} characters (limit 1024)`)
    if (/: | #/.test(desc)) f.push('description holds ": " or " #", which ends a plain YAML scalar')
    return f
  },
  // The description says what the skill is not for, by naming each sibling that owns the neighbouring ground.
  notCases(c) {
    const desc = (/^description: (.*)$/m.exec(c.docs[SKILL]) || [])[1] || ''
    if (!/\bNOT for\b/.test(desc)) return ['description has no "NOT for" part']
    return ['ui-geometry', 'ui-colors', 'ui-materials', 'ui-interaction-dev'].filter((s) => !desc.includes(s)).map((s) => `description does not name ${s} as a NOT-case`)
  },
  // Every link in every guide resolves inside this skill: an anchor to a heading of the page it names, a path to a file.
  links(c) {
    const heads = (text) => new Set([...text.matchAll(/^#{1,6} (.+)$/gm)].map((m) => slug(m[1])))
    return Object.entries(c.docs).flatMap(([file, text]) => [...text.matchAll(/\]\(([^)]+)\)/g)].map((m) => m[1]).filter((to) => !/^https?:/.test(to)).flatMap((to) => {
      const [path, anchor] = to.split('#'), target = path ? normalize(join(dirname(file), path)) : file
      if (target.startsWith('..')) return [`${file}: link ${to} leaves the skill`]
      if (!existsSync(join(ROOT, target)) || (anchor !== undefined && !heads(c.docs[target] ?? '').has(anchor))) return [`${file}: link ${to} does not resolve`]
      return []
    }))
  },
  // Each rule is there once, in its own guide, and in no other.
  rules: (c) => Object.entries(RULES).flatMap(([home, rules]) => rules.flatMap((rule) => {
    const at = Object.entries(c.docs).flatMap(([file, text]) => Array(text.split(rule).length - 1).fill(file))
    return at.length === 1 && at[0] === home ? [] : [`the rule that opens ${rule} is in ${at.join(', ') || 'no file'}, not once in ${home}`]
  })),
  // The router names every guide, and the moved page holds no rule of its own.
  router(c) {
    const f = [VALUES, LABELS, STEPS].filter((p) => !c.docs[SKILL].includes(`](${p})`)).map((p) => `SKILL.md does not route to ${p}`)
    if (c.docs[SKILL].split('\n').length > 80) f.push('SKILL.md is over 80 lines; move detail into a guide')
    return f
  },
  statements: (c) => {
    const sentences = Object.entries(c.docs).flatMap(([file, text]) => text.split('\n').some((l) => l) ? text.replace(/^(\|.*)$/gm, '$1\n').replace(/([^\n])\n(?!\n)/g, '$1 ').split(/(?<=[.!?:;][”")]*)\s+|\n+/).map((x) => [file, x]) : [])
    return STATEMENTS.flatMap(([name, about, must]) => {
      const hits = sentences.filter(([, x]) => about.test(x) && !x.startsWith('|'))
      if (!hits.length) return [`${name}: no guide says it`]
      return hits.filter(([, x]) => !must.test(x)).map(([file, x]) => `${name}: ${file} says ${JSON.stringify(x.trim())}`)
    })
  },
  // The skill prints what it tells others to print: a true minus before the infinity sign and before a digit of an
  // example value, never a hyphen-minus; and it names the characters by code point.
  glyphs(c) {
    const f = []
    if (!c.docs[VALUES].includes(MINUS + INF)) f.push('the floor is not written as U+2212 U+221E anywhere')
    for (const cp of ['U+2212', 'U+221E', 'U+00A0']) if (!c.docs[VALUES].includes(cp)) f.push(`${VALUES} no longer names ${cp}`)
    for (const [file, text] of Object.entries(c.docs)) {
      if (text.includes('-' + INF)) f.push(`${file}: a floor is written with a hyphen-minus before the infinity sign`)
      for (const m of text.matchAll(/[(\s]-\d[\d:.]*/g)) f.push(`${file}: an example value is written with a hyphen-minus: ${m[0].trim()}`)
      if (text.includes(NBSP)) f.push(`${file} holds a literal no-break space, which an editor cannot see; name it as U+00A0`)
    }
    return f
  },
  // A signed number shows a true minus in every locale and keeps each other character the locale prints.
  signed(c) {
    return LOCALES.flatMap((locale) => {
      const nf = new Intl.NumberFormat(locale, { signDisplay: 'exceptZero', maximumFractionDigits: 1 }), show = (v) => c.values.formatSigned(v, locale)
      if (nf.resolvedOptions().locale !== locale) return [`${locale}: this Node has no data for the locale (full ICU is needed)`]
      const f = [], hex = (s) => [...s].map((x) => x.codePointAt(0).toString(16).toUpperCase().padStart(4, '0')).join(' ')
      const want = (v, text, what) => { if (show(v) !== text) f.push(`${locale} ${what}: ${hex(show(v))}, not ${hex(text)}`) }
      want(-4.2, nf.format(-4.2).replace(/[-\u2212]/, MINUS), 'negative')
      want(4.2, nf.format(4.2), 'positive')
      if (!show(4.2).includes('+')) f.push(`${locale} positive: no plus sign`)
      for (const v of [-0, -0.01]) want(v, new Intl.NumberFormat(locale).format(0), `zero from ${Object.is(v, -0) ? 'negative zero' : 'a small negative'}`)
      return f
    })
  },
  // A draft commits whole or not at all; both minus signs commit one number, which prints U+2212 and serializes in ASCII.
  drafts(c) {
    const f = [], { commitDraft, parseDraft, serialize, formatSigned } = c.values
    for (const [draft, want] of DRAFTS) {
      const got = commitDraft(2.5, draft, parseDraft), value = want ?? 2.5
      if (!Object.is(got.value, value)) f.push(`draft ${JSON.stringify(draft)} holds ${got.value}, not ${value}`)
      else if ((want === null) !== Boolean(got.reason)) f.push(`draft ${JSON.stringify(draft)} gives the reason ${JSON.stringify(got.reason)}`)
    }
    if (serialize(-6) !== '-6') f.push(`-6 serializes as ${JSON.stringify(serialize(-6))}`)
    for (const v of [-6, 0, 0.5, 6]) if (parseDraft(formatSigned(v)).value !== v) f.push(`${v} does not survive display and editing`)
    return f
  },
  // A field that cannot exist, or is half described, throws instead of refusing every draft.
  badFields: (c) => [{ min: 0, max: 1, step: 0 }, { min: 0, max: 1, step: -1 }, { min: 2, max: 1, step: 1 }, { min: 0, max: Infinity, step: 1 }, { min: NaN, max: 1, step: 1 }, { min: 0, max: 1, step: Infinity }, { min: 0 }]
    .flatMap((o) => { try { c.values.parseDraft('1', o); return [`the field ${Object.entries(o).join(' ')} is accepted`] } catch (e) { return e instanceof RangeError ? [] : [`the field ${Object.entries(o).join(' ')} throws ${e.name}`] } }),
  // The field's own min, max and step decide, counted from min.
  fields: (c) => FIELDS.flatMap(([options, draft, want]) => {
    const got = c.values.parseDraft(draft, options), is = got.ok ? got.value : got.reason
    return Object.is(is, want) ? [] : [`${JSON.stringify(options)}: draft ${JSON.stringify(draft)} gives ${is}, not ${want}`]
  }),
  prices: (c) => {
    const example = c.docs[VALUES].match(/`formatNumber\(price, "en-US", (\{.*\})\)`/)
    if (!example) return ['no price example in the guide']
    let options
    try { options = JSON.parse(example[1]) } catch { return ['invalid price options in the guide'] }
    return [[2.75, '2.75'], [2.756, '2.76'], [0, '0.00'], [null, 'Not set'], [undefined, 'Not set'], ['', 'Not set'], [' ', 'Not set']]
      .flatMap(([price, want]) => {
        const got = c.values.formatNumber(price, 'en-US', options)
        return got === want ? [] : [`price ${JSON.stringify(price)} prints ${got}, expected ${want}`]
      })
  },
  // A quantity never prints +, in any locale, and a value that rounds to zero has no sign.
  quantity: (c) => [...printed(c, '| Number | As a quantity | As a change |', c.values.formatNumber, (v) => c.values.formatSigned(v)),
    ...LOCALES.flatMap((l) => (c.values.formatNumber(50, l).includes('+') ? [`${l}: a plain 50 prints a plus sign`] : [])),
    ...[-0, -0.01].flatMap((v) => (c.values.formatNumber(v) === '0' ? [] : [`${v} prints ${c.values.formatNumber(v)}, not 0`]))],
  // Each documented time is what formatTime prints, and no example anywhere pads its leading unit.
  time(c) {
    const f = printed(c, '| Seconds | Printed |', c.values.formatTime), show = c.values.formatTime
    for (const [s, want] of [[0, '0:00'], [59.9, '0:59'], [3599, '59:59'], [3600, '1:00:00'], [-0.4, '0:00'], [36000, '10:00:00']]) if (show(s) !== want) f.push(`${s} seconds print ${show(s)}, not ${want}`)
    for (const s of [NaN, Infinity]) try { show(s); f.push(`${s} seconds print a time`) } catch { /* as it must */ }
    for (const [file, text] of Object.entries(c.docs)) for (const m of text.matchAll(/(?<![\d:])0\d:\d\d/g)) f.push(`${file}: the time ${m[0]} pads its leading unit`)
    return f
  },
  counts(c) {
    const { formatCount, formatCompact } = c.values, en = { one: 'track', other: 'tracks' }
    const f = [...printed(c, '| Count | Printed |', (n) => formatCount(n, en)), ...printed(c, '| Number | Compact |', (n) => formatCompact(n))]
    const pl = { one: 'plik', few: 'pliki', many: 'plików', other: 'pliku' }
    for (const [n, want] of [[1, 'plik'], [2, 'pliki'], [5, 'plików']]) if (!formatCount(n, pl, 'pl').endsWith(`\u00A0${want}`)) f.push(`Polish ${n}: ${formatCount(n, pl, 'pl')}, not ${want}`)
    try { formatCount(5, en, 'pl'); f.push('a missing plural form passes without an error') } catch { /* as it must */ }
    return f
  },
  // Every label the guides recommend passes the label check; every one they reject fails with the fault they name.
  labels(c) {
    const f = [], rows = table(c, LABELS, '| Instead of | Write | Fault |'), faults = (t) => c.words.checkLabel(t).map((x) => x.fault)
    const seen = new Set(rows.map(([, , fault]) => fault))
    for (const k of ['vague', 'please', 'click', 'article', 'full stop', 'colon', 'case']) if (!seen.has(k)) f.push(`no example of the label fault ${k}`)
    for (const [bad, good, fault] of rows) {
      if (faults(good).length) f.push(`the guide recommends ${JSON.stringify(good)}, which has: ${faults(good).join(', ')}`)
      if (!faults(bad).includes(fault)) f.push(`${JSON.stringify(bad)} is not caught as ${fault}`)
    }
    for (const { label } of actions(c)) if (faults(label).length) f.push(`the guide recommends ${JSON.stringify(label)}, which has: ${faults(label).join(', ')}`)
    // Quoted interface text in the surface table opens with a capital or a digit, as a sentence-case label does.
    const surfaces = table(c, LABELS, '| Surface | Writing principle | Music software example |')
    if (surfaces.length < 7) f.push(`the surface table has ${surfaces.length} rows, not 7`)
    for (const [surface, , example] of surfaces) for (const m of example.matchAll(/“([^”]+)”/g)) if (/^\p{Ll}/u.test(m[1])) f.push(`${surface}: the example ${JSON.stringify(m[1])} is not in sentence case`)
    for (const [bad, fault] of [['save patch', 'case'], ['EXPORT AUDIO', 'case'], ['Learn more.', 'vague'], ['The volume', 'article'], ['', 'empty'], ['  ', 'empty']]) if (!faults(bad).includes(fault)) f.push(`${JSON.stringify(bad)} is not caught as ${fault}`)
    // A false alarm is a fault too.
    for (const [ok, terms] of [['Copy PNG'], ['Submit claim'], ['Save as…'], ['12 dB'], ['A to Z'], ['Sort a-z'], ['HTML'], ['ASCII'], ['Open README'], ['Save as...'], ['Open Song Mode', ['Song Mode']]]) if (c.words.checkLabel(ok, { terms }).length) f.push(`${JSON.stringify(ok)} is flagged, and it is a good label`)
    return f
  },
  // The plain-word table is the list the checker holds, and the worked steps pass the checker.
  steps(c) {
    const f = [], rows = table(c, STEPS, '| Instead of | Write |'), faults = (t) => c.words.checkInstruction(t).map((x) => x.fault)
    if (JSON.stringify(rows) !== JSON.stringify(Object.entries(c.words.PLAIN))) f.push('the plain-word table and PLAIN in scripts/words.mjs differ')
    for (const [long] of rows) if (!faults(`Wait, ${long} the export.`).includes('plain word')) f.push(`${JSON.stringify(long)} is not caught as a plain word`)
    const worked = c.docs[STEPS].slice(c.docs[STEPS].indexOf('## Worked example'), c.docs[STEPS].indexOf('## Full review')), steps = [...worked.matchAll(/^\d+\. (.+)$/gm)].map((m) => m[1])
    if (steps.length < 3) f.push(`the worked example has ${steps.length} steps, not 3 or more`)
    for (const step of steps) if (faults(step).length) f.push(`the worked step ${JSON.stringify(step)} has: ${faults(step).join(', ')}`)
    if (!faults(Array(21).fill('word').join(' ') + '.').includes('long') || faults(Array(20).fill('word').join(' ') + '.').length) f.push('the 20-word limit does not hold')
    const line = Array(15).fill('word').join(' ') + '.'
    if (faults(`${line} ${line}`).length) f.push('two short sentences are counted as one long one')
    if (faults(Array(20).fill('word').join(' ') + ' – .').length) f.push('punctuation alone counts as a word')
    for (const w of ['Utilise', 'utilizing', 'initiated', 'terminates']) if (!faults(`${w} the menu.`).includes('plain word')) f.push(`${w} is not caught as a plain word`)
    if (c.words.checkInstruction('Open Initiate.', { terms: ['Initiate'] }).length) f.push('a product name given as a term is flagged')
    if (!faults(' ').includes('empty')) f.push('an empty instruction is not caught')
    if (!faults('Please save the patch.').includes('please')) f.push('"Please" in a step is not caught')
    return f
  },
  // The command the guides give an agent: 0 for no fault, 1 for a fault, 2 for a call it cannot read.
  command: (c) => [[0, 'label', 'Export audio'], [1, 'label', 'Submit'], [1, 'label', 'Export audio', 'Submit'], [1, 'label', 'Open Song Mode'], [0, 'label', '--term', 'Song Mode', 'Open Song Mode'], [0, 'instruction', 'Save the patch.'], [1, 'instruction', 'Utilize the menu.'], [2], [2, 'heading', 'Export audio'], [2, 'label'], [2, 'label', 'Export audio', '--term']]
    .flatMap(([want, ...args]) => { const r = c.cli(...args); return r.status !== want ? [`words.mjs ${args.join(' ')} exits ${r.status}, not ${want}`] : want === 1 && !r.out.includes(': ') ? [`words.mjs ${args.join(' ')} names no fault`] : [] }),
  // Accessibility stands against any voice; then the product's terms, the voice and this skill's defaults, in that order.
  // A card for another surface never reaches a label, and a voice with no such surface leaves the defaults as they are.
  voice(c) {
    const f = problems(VOICE).map((x) => `the test voice is refused: ${x.field}: ${x.say}`), { interface: _, ...others } = VOICE.surfaces
    const run = (kind, text, voice) => c.words[kind === 'label' ? 'checkLabel' : 'checkInstruction'](text, { voice }).map((x) => x.fault)
    for (const [kind, text, plain, voiced] of RANKED) for (const [name, voice, want] of [['no voice', undefined, plain], ['the voice', VOICE, voiced]]) if (run(kind, text, voice).join() !== want.join()) f.push(`${name}: ${kind} ${JSON.stringify(text)} has [${run(kind, text, voice).join(', ')}], not [${want.join(', ')}]`)
    if (run('label', 'export audio', { ...VOICE, surfaces: others }).join() !== 'case') f.push('a voice with no interface surface changes the defaults')
    return f
  },
  // The conflict order, one pair of levels at a time. The higher one wins. A true name is the only accuracy a caller can
  // state, with --term. `says` is what the first fault's advice holds.
  order(c) {
    const plain = { ...VOICE, casing: {}, terms: [{ write: 'tideline', not: ['Tideline'], surfaces: ['interface'] }, { write: 'watering plan', not: [], surfaces: ['interface'] }, { write: "Rider's Pass", not: [], surfaces: ['interface'] }] }
    const steps = { ...VOICE, terms: [{ write: 'click', not: ['choose'], surfaces: ['instructions'] }] }
    return [
      ['accuracy over accessibility', 'label', 'Click to Ride', { terms: ['Click to Ride'], voice: plain }, ''],
      ['accuracy over terms', 'label', 'open loop view', { terms: ['loop view'], voice: VOICE }, ''], ['accuracy over voice', 'label', 'open Big Room', { terms: ['Big Room'], voice: VOICE }, ''],
      ['accessibility over terms', 'label', 'read more', { voice: VOICE }, 'vague'], ['accessibility over terms', 'label', 'Click to Ride', { voice: VOICE }, 'click'],
      ['accessibility over the advice only', 'label', 'choose format', { voice: VOICE }, 'voice, terms', 'this voice does not use it'], ['accessibility over the advice only', 'label', 'board now', { voice: VOICE }, 'voice, terms', 'this voice does not use it'],
      ['advice where no such test applies', 'instruction', 'Now choose a format.', { voice: steps }, 'voice, terms', 'write "click"'],
      ['accessibility over voice', 'label', 'click to export', { voice: VOICE }, 'click'],
      ['terms over voice', 'label', 'open Song Mode', { voice: VOICE }, ''], ['terms over defaults', 'label', 'tideline settings', { voice: plain }, ''], ['terms over defaults', 'label', 'watering plan saved', { voice: plain }, ''], ['terms over defaults', 'label', 'Open Rider\u2019s Pass', { voice: plain }, ''],
      ['a casing listed under not', 'label', 'Tideline settings', { voice: plain }, 'voice, terms', 'write "tideline"'], ['another casing of a term', 'label', 'Edit Watering Plan', { voice: plain }, 'case'],
      ['no fault', 'label', 'Edit watering plan', { voice: plain }, ''], ['no fault', 'label', 'Watering plan', { voice: plain }, ''],
      ['voice over defaults', 'label', 'export audio', { voice: VOICE }, ''], ['voice over defaults', 'instruction', 'Please save the patch.', { voice: VOICE }, ''],
    ].flatMap(([pair, kind, text, options, want, says = '']) => {
      const got = c.words[kind === 'label' ? 'checkLabel' : 'checkInstruction'](text, options), names = got.map((x) => x.fault).join()
      return names === want && (got[0]?.say ?? '').includes(says) ? [] : [`${pair}: ${text} has [${got.map((x) => `${x.fault}: ${x.say}`).join('; ')}], not [${want}${says && `: ${says}`}]`]
    })
  },
  // Every fault of words.mjs is either one no voice lifts or one a rule card may replace.
  replaceable(c) {
    const source = Object.fromEntries(c.files)[join('scripts', 'words.mjs')], made = new Set([...source.matchAll(/fault: '([^']+)'/g)].map((m) => m[1])), listed = [...c.words.ACCESS, ...REPLACEABLE]
    return [...[...made].filter((x) => !listed.includes(x)).map((x) => `the fault ${x} has no rank`), ...listed.filter((x) => !made.has(x)).map((x) => `${x} is ranked, and words.mjs never raises it`), ...REPLACEABLE.filter((x) => c.words.ACCESS.includes(x)).map((x) => `a voice may lift ${x}`)]
  },
  // The command finds the project's manifest from a folder inside it, and refuses a broken one by field.
  project(c) {
    const f = [], top = mkdtempSync(join(SCRATCH, 'project-')), inside = join(top, 'src'), at = join(top, 'voice.manifest.json')
    mkdirSync(join(top, '.git')); mkdirSync(inside)
    const want = (what, status, says) => { const r = c.cliIn(inside, 'label', 'export audio'); if (r.status !== status || !r.out.includes(says)) f.push(`${what}: exit ${r.status} and ${JSON.stringify(r.out)}, not exit ${status} and ${says}`) }
    want('no manifest', 1, 'case: use sentence case')
    writeFileSync(at, JSON.stringify(VOICE)); want('a manifest', 0, 'for a reader: tone: Does it read like this: quiet interface')
    writeFileSync(at, JSON.stringify({ ...VOICE, casing: { interface: 'small' } })); want('a broken manifest', 2, 'casing.interface: must be one of sentence, title, lower')
    writeFileSync(at, JSON.stringify({ ...VOICE, rules: [card('x', ['interface'], { by: 'casing' }, { replaces: ['click'] })] })); want('a voice that lifts an accessibility fault', 2, 'rules[0].replaces[0]: must be one of')
    writeFileSync(at, '{'); want('a manifest that is not JSON', 2, 'is not JSON')
    return f
  },
  // scripts/voice.mjs is generated: its header holds the hash of its lines, so an edit made in the copy shows here.
  generated(c) {
    const [, hash, body] = /^\/\/ Generated from .*\n\/\/ SHA-256 of the lines below: ([0-9a-f]{64})\n([\s\S]*)$/.exec(Object.fromEntries(c.files)[join('scripts', 'voice.mjs')]) ?? []
    return hash && hash === createHash('sha256').update(body).digest('hex') ? [] : ['scripts/voice.mjs was edited by hand; change its home, which its first line names']
  },
  // Each row of the translation table counts its own characters.
  growth(c) {
    const rows = table(c, LABELS, '| English | German | Characters |')
    return rows.length ? rows.flatMap(([en, de, n]) => (n === `${en.length} to ${de.length}` ? [] : [`${en}: ${n}, but the words hold ${en.length} and ${de.length}`])) : ['no translation example']
  },
  // Each documented readout is what formatDimensions prints, with no space a line can break at.
  dimensions(c) {
    const rows = [[320, 180, 'css', 'CSS'], [640, 360, 'image', 'image'], [301, 127, 'image', 'image']]
    return rows.flatMap(([width, height, space, unit]) => {
      const shown = c.values.formatDimensions({ width, height, space }), plain = `${width} \u00D7 ${height} ${unit} px`, f = []
      if (shown !== plain.replaceAll(' ', '\u00A0')) f.push(`${plain}: printed as ${JSON.stringify(shown)}`)
      if (!c.docs[VALUES].includes(`| ${plain} |`)) f.push(`${plain}: not a readout in ${VALUES}`)
      return f
    })
  },
  // Each documented action says what its payload is, who can read it and whether it stays editable; no two share a label,
  // and one action has one label on both surfaces.
  actions(c) {
    const f = [], rows = actions(c)
    for (const name of Object.keys(PAYLOADS)) if (!rows.some((r) => r.result === name)) f.push(`no row for ${name}`)
    for (const r of rows) {
      if (!PAYLOADS[r.result]) f.push(`${r.result}: no payload example`)
      else f.push(...wording(r, c.payloads?.[r.result] ?? PAYLOADS[r.result]).map((x) => `${r.result}: ${x}`))
      if (rows.some((o) => o !== r && o.label === r.label)) f.push(`${r.result}: shares the label ${r.label}`)
    }
    const surface = (name) => (new RegExp(`^- ${name}: (.*)$`, 'm').exec(c.docs[LABELS])?.[1] ?? '').split(', ').sort()
    const [bar, menu] = [surface('Toolbar'), surface('Menu')], labels = rows.map((r) => r.label)
    if (bar.join() !== menu.join()) f.push(`surfaces differ: toolbar ${bar.join(', ')}; menu ${menu.join(', ')}`)
    for (const l of new Set([...bar, ...menu])) if (!labels.includes(l)) f.push(`surface label ${l} is not in the table`)
    return f
  },
  // No file names a host project: the skill serves every system.
  hostNames: (c) => {
    const names = ['omissam', 'nosiam', 'msinredom latnemurtsni'].map((w) => [...w].reverse().join(''))
    return c.files.flatMap(([path, text]) => names.filter((w) => text.toLowerCase().includes(w)).map(() => `${path}: names a host project`))
  },
}

const swap = (file, from, to) => (c) => { if (!c.docs[file].includes(from)) throw new Error(`control: ${file} no longer holds ${JSON.stringify(from)}`); c.docs[file] = c.docs[file].replace(from, to); return c }
const add = (file, text) => (c) => { c.docs[file] += `\n${text}\n`; return c }
const saying = (impl) => (c) => { Object.assign(c.words, impl); return c }
const using = (impl) => (c) => { Object.assign(c.values, impl); return c }
const bites = (mutate, ...faults) => Object.assign((c) => mutate(c), { faults })
const FLAT = 'Structured clipboard text holding one bitmap'
const CONTROLS = {
  frontMatter: [swap(SKILL, 'name: ui-content', 'name: ui-text'), swap(SKILL, 'description: Print values', 'description: Note: print values')],
  notCases: swap(SKILL, 'ui-interaction-dev)', 'the interaction skill)'),
  links: [
    bites(swap(SKILL, 'instructions.md#full-review)', 'instructions.md#long-review)'), /^SKILL.md: link .* does not resolve/),
    bites(add(STEPS, 'See [labels](label.md).'), /^references.instructions.md: link label.md does not resolve/),
    bites(add(VALUES, 'See [form](../../ui-interaction-dev/references/spec.md#form).'), /leaves the skill/),
  ],
  rules: [
    bites(swap(VALUES, '**Floors.**', '**Bottoms.**'), /opens \*\*Floors/),
    bites(add(SKILL, '**Labels.** A second home.'), /opens \*\*Labels/),
  ],
  router: [bites(swap(SKILL, '](references/labels.md)', '](references/values.md)'), /does not route to references.labels/), bites(add(SKILL, '\n'.repeat(60)), /over 80 lines/)],
  statements: [
    bites(swap(VALUES, 'zero prints with no sign', 'zero prints with a plus sign'), /^zero has no sign/),
    bites(swap(LABELS, 'no "Click" or "Please"', 'start with "Please"'), /^no Please or Click/),
    bites(add(LABELS, 'Start with Please.'), /^no Please or Click/),
    bites(swap(LABELS, 'are in sentence case', 'are in title case'), /^sentence case/),
  ],
  glyphs: [swap(VALUES, MINUS + INF, '-' + INF), swap(VALUES, `(${MINUS}0:42)`, '(-0:42)'), (c) => { c.docs[VALUES] = c.docs[VALUES].replaceAll('U+00A0', 'a no-break space'); return c }],
  signed: [
    // The recipe this skill gave before issue #398.
    bites(using({ formatSigned: (v, l) => new Intl.NumberFormat(l, { signDisplay: 'exceptZero', maximumFractionDigits: 1 }).format(v).replace(/^-/, MINUS) }), /^ar-EG negative/, /^he-IL negative/),
    bites(using({ formatSigned: (v, l) => values.formatSigned(v, l).replace(/[\u061C\u200E]/g, '') }), /^ar-EG (neg|pos)/, /^he-IL (neg|pos)/, /^fa-IR (neg|pos)/),
    bites(using({ formatSigned: (v, l) => values.formatSigned(v, l, { signDisplay: 'always' }) }), /zero from/),
  ],
  drafts: [
    // As a number field reads U+2212, and as parseFloat reads trailing text.
    bites(using({ parseDraft: (t) => values.parseDraft(t.replace(/^\u2212/, '')) }), /^draft "\u22126\.0" holds 6,/, /^-6 does not survive/),
    bites(using({ parseDraft: (t) => { const v = parseFloat(t.replace(/^\u2212/, '-')); return Number.isInteger(v * 10) && Math.abs(v) <= 12 ? { ok: true, value: v || 0 } : { ok: false, reason: 'not a number' } } }), /^draft "6abc" holds 6,/, /^draft "6 dB"/, /^draft "1e1"/),
    bites(using({ parseDraft: (t) => (t ? values.parseDraft(t) : { ok: true, value: 0 }) }), /^draft "" holds 0,/),
    bites(using({ serialize: (v) => values.formatSigned(v) }), /^-6 serializes/),
  ],
  fields: [
    // The one symmetric limit this skill had before T-1292.
    bites(using({ parseDraft: (d, o) => values.parseDraft(d, { ...o, min: -o.max }) }), /draft "-5" gives -5/, /draft "\u22125" gives -5/, /"min":-1,.*draft "-0.75" gives range/),
    bites(using({ parseDraft: (d, o) => values.parseDraft(d, { ...o, step: 0.01 }) }), /draft "0.5" gives 0.5/, /draft "4" gives 4/, /draft "0.12" gives 0.12/, /draft "0.0000003" gives step/),
  ],
  badFields: bites(using({ parseDraft: (d, o) => { try { return values.parseDraft(d, o) } catch { return { ok: false, reason: 'range' } } } }), /is accepted$/),
  command: [
    bites((c) => { c.cli = () => ({ status: 0, out: '' }); return c }, /exits 0, not [12]$/),
    bites((c) => { c.cli = (...a) => cli(...a.filter((x) => x !== '--term')); return c }, /--term/),
  ],
  prices: [
    bites(using({ formatNumber: (v, l, o) => values.formatNumber(v, l, { ...o, minimumFractionDigits: 1 }) }), /^price 0 /),
    bites(using({ formatNumber: (v, ...args) => values.formatNumber(v ?? 0, ...args) }), /^price null /, /^price undefined /),
    bites(using({ formatNumber: (v, ...args) => values.formatNumber(v || null, ...args) }), /^price 0 /),
  ],
  quantity: [
    bites(using({ formatNumber: values.formatSigned }), /^50 prints "\+50"/, /a plain 50 prints a plus/),
    bites(using({ formatNumber: (v, l, o) => values.formatNumber(v, l, { ...o, signDisplay: 'auto' }) }), /^0 prints .0, not 0/, /^-0.01 prints/),
  ],
  time: [
    bites((c) => { c.docs[VALUES] = c.docs[VALUES].replaceAll('0:05', '00:05'); return c }, /^5 prints "0:05"/, /the time 00:05 pads/),
    bites(using({ formatTime: (s) => values.formatTime(Math.round(s)) }), /^59.9 seconds print 1:00/),
    bites(using({ formatTime: (s) => values.formatTime(s).replace('\u2212', '-') }), /^`-42` prints/),
  ],
  counts: [
    bites(using({ formatCount: (n, forms, l) => `${values.formatNumber(n, l)}\u00A0${n === 1 ? forms.one : forms.other}` }), /^Polish 2/, /^Polish 5/, /^a missing plural form/),
    bites(swap(VALUES, '| 1234 | 1.2K |', '| 1234 | 1.2k |'), /^1234 prints "1.2K"/),
  ],
  labels: [
    bites(swap(LABELS, '| Submit | Send invoice |', '| Submit | Learn more |'), /recommends "Learn more", which has: vague/),
    bites(swap(LABELS, '| Please add a track | Add track |', '| Please add a track | Please add track |'), /recommends "Please add track"/),
    bites(swap(LABELS, '“Save patch” preserves', '“save patch” preserves'), /^Action: the example "save patch"/),
    ...['vague', 'please', 'click', 'article', 'full stop', 'colon', 'case'].map((k) => bites(saying({ checkLabel: (t, o) => words.checkLabel(t, o).filter((x) => x.fault !== k) }), new RegExp(`is not caught as ${k}$`))),
    bites(saying({ checkLabel: (t) => words.checkLabel(t) }), /^"Open Song Mode" is flagged/),
  ],
  steps: [
    bites(swap(STEPS, '| initiate | start |', '| initiate | begin |'), /table and PLAIN/),
    bites(swap(STEPS, '2. Listen to the start', '2. Prior to that, listen to the start'), /^the worked step "Prior to that/),
    ...[['plain word', /is not caught as a plain word/], ['long', /^the 20-word limit/], ['please', /^"Please" in a step/]].map(([k, re]) => bites(saying({ checkInstruction: (t, o) => words.checkInstruction(t, o).filter((x) => x.fault !== k) }), re)),
  ],
  voice: [
    bites(saying({ checkLabel: (t, o) => words.checkLabel(t, { terms: o?.terms }) }), /^the voice: label/),
    bites(saying({ checkInstruction: (t, o) => words.checkInstruction(t, { terms: o?.terms }) }), /^the voice: instruction/),
    // A voice that lifts an accessibility fault, a story card that reaches a label, and a ban that beats a product's term.
    bites(saying({ checkLabel: (t, o) => words.checkLabel(t, o).filter((x) => !o?.voice || x.fault !== 'click') }), /^the voice: label "click to export" has \[\]/, /^the voice: label "Click to Ride" has \[\]/),
    // Every term of the manifest treated as a name passed with --term, as it was before the first check of T-1293.
    bites(saying({ checkLabel: (t, o) => words.checkLabel(t, { ...o, terms: o?.voice?.terms.map((x) => x.write) }) }), /label "read more" has \[\]/, /label "Click to Ride" has \[\]/, /label "click to export" has/),
    bites(saying({ checkLabel: (t, o) => words.checkLabel(t, o.voice && Object.hasOwn(o.voice.surfaces, 'interface') ? { voice: { ...o.voice, rules: o.voice.rules.map((r) => (r.id === 'story' ? { ...r, surfaces: ALL } : r)) } } : o) }), /^the voice: label "save patch" has \[voice, story\]/),
    bites(saying({ checkLabel: (t, o) => words.checkLabel(t, o.voice && Object.hasOwn(o.voice.surfaces, 'interface') ? { voice: { ...o.voice, terms: [] } } : o) }), /^the voice: label "open Song Mode"/, /^the voice: label "open loop view"/, /^the voice: label "Click to Ride"/, /^the voice: label "(choose format|board now)"/),
  ],
  order: [
    bites(saying({ checkLabel: (t, o) => words.checkLabel(t, { voice: o?.voice }) }), /^accuracy over accessibility/, /^accuracy over terms/, /^accuracy over voice/),
    bites(saying({ checkLabel: (t, o) => words.checkLabel(t, { ...o, voice: { ...o?.voice, terms: [] } }) }), /^terms over voice/, /^terms over defaults: tideline/, /^terms over defaults: watering/, /^terms over defaults: Open Rider/, /^a casing listed under not/, /^accessibility over terms: Click to Ride/, /^accessibility over the advice only/),
    bites(saying({ checkLabel: (t, o) => words.checkLabel(t, o).filter((x) => !words.ACCESS.includes(x.fault)) }), /^accessibility over terms: read more/, /^accessibility over terms: Click/, /^accessibility over voice/),
    // The two ways a word that would be flagged can go wrong: the fault goes with its advice, or the advice stays.
    bites(saying({ checkLabel: (t, o) => words.checkLabel(t, o).filter((x) => !x.say.includes('does not use it')) }), /^accessibility over the advice only: choose/, /^accessibility over the advice only: board/),
    bites(saying({ checkLabel: (t, o) => words.checkLabel(t, o).map((x) => ({ ...x, say: x.say.replace('this voice does not use it', 'write "click"') })) }), /^accessibility over the advice only: choose/, /^accessibility over the advice only: board/),
    bites(saying({ checkInstruction: (t) => words.checkInstruction(t) }), /^advice where no such test applies/, /^voice over defaults: Please/),
  ],
  replaceable: bites((c) => { c.words.ACCESS = ['empty', 'click']; return c }, /^the fault vague has no rank/),
  project: bites((c) => { c.cliIn = (_, ...args) => cli(...args); return c }, /^a manifest: exit 1/, /^a broken manifest: exit 1/, /^a voice that lifts/, /^a manifest that is not JSON/),
  generated: [
    bites((c) => { c.files = c.files.map(([p, t]) => [p, p.endsWith('voice.mjs') ? t.replace("'vivid'", "'bright'") : t]); return c }, /edited by hand/),
    bites((c) => { c.files = c.files.map(([p, t]) => [p, p.endsWith('voice.mjs') ? t.split('\n').slice(2).join('\n') : t]); return c }, /edited by hand/),
  ],
  growth: bites(swap(LABELS, '| 8 to 13 |', '| 8 to 12 |'), /^Settings/),
  dimensions: [
    bites(using({ formatDimensions: (d) => values.formatDimensions({ ...d, space: 'css' }) }), /image px: printed/),
    bites(using({ formatDimensions: (d) => values.formatDimensions(d).replaceAll('\u00A0', ' ') }), /: printed as/),
    bites(swap(VALUES, '| 301 × 127 image px |', '| 301 × 127 px |'), /^301 × 127 image px: not a readout/),
  ],
  actions: [
    bites(swap(LABELS, '| Copy PNG |', '| Copy JSON |'), /^Clipboard bitmap: (names JSON|label does not name PNG)/, /^surface label Copy PNG/),
    bites(swap(LABELS, '| Save JSON |', '| Save Json |'), /^Saved interchange file: format Json/, /^surface label Save JSON/),
    bites(swap(LABELS, '| Copy image for importer |', '| Copy for importer |'), /shares the label/, /^Structured clipboard text holding one bitmap: does not say/),
    // The export falls back to one bitmap and the first row's wording stays as it was.
    bites((c) => { c.payloads = { 'Structured clipboard text': PAYLOADS[FLAT] }; return c }, /^Structured clipboard text: does not say/, /^Structured clipboard text: editable as Layers/),
    bites(swap(LABELS, 'Imports as one image.', 'Imports as one image with editable layers.'), /claims editable layers/),
    bites(swap(LABELS, '- Menu: Save JSON, Copy for importer, Copy PNG', '- Menu: Save JSON, Copy for importer, Copy image'), /^surfaces differ/, /^surface label Copy image/),
    bites(swap(LABELS, '| Paste into the import field. |', '| |'), /no visible paste instruction/),
  ],
  hostNames: (c) => { c.files = [...c.files, ['notes.md', 'Built for ' + [...'omissam'].reverse().join('') + '.']]; return c },
}

const base = load()
let failed = 0, missed = 0, passed = 0, bit = 0
for (const [name, check] of Object.entries(CHECKS)) {
  const out = check(base)
  if (out.length) { failed++; console.log(`FAIL ${name}`); for (const x of out) console.log(`     ${x}`) } else { passed++; console.log(`ok   ${name}`) }
}
for (const [name, mutates] of Object.entries(CONTROLS)) for (const [n, mutate] of [].concat(mutates).entries()) {
  const out = CHECKS[name](mutate({ files: [...base.files], docs: { ...base.docs }, values: { ...base.values }, words: { ...base.words }, cli: base.cli, cliIn: base.cliIn })), label = n ? `${name} (${n + 1})` : name
  const wrong = mutate.faults && [...mutate.faults.filter((re) => !out.some((x) => re.test(x))).map((re) => `no fault matches ${re}`), ...out.filter((x) => !mutate.faults.some((re) => re.test(x))).map((x) => `unexpected: ${x}`)]
  if (out.length && wrong?.length) { missed++; console.log(`FAIL control ${label}: ${wrong.join('; ')}`) }
  else if (out.length) { bit++; console.log(`ok   control ${label} fails as it must (${out[0].slice(0, 80)})`) } else { missed++; console.log(`FAIL control ${label}: the mutated copy passed`) }
}
console.log(`ui-content check ${failed || missed ? 'FAILED' : 'passed'}: ${passed} checks passed, ${failed} failed; ${bit} controls bit, ${missed} did not`)
process.exit(failed || missed ? 1 : 0)
