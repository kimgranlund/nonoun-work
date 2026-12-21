#!/usr/bin/env node
// The skill's own check. No dependency: node scripts/check.mjs
//
// Each check reads SKILL.md, the skill's text files or the functions of scripts/values.mjs, and returns the faults it
// finds. Each has a negative control: a copy with one fault planted, on which the check must fail. A control that passes
// is itself a failure, so a check can never go quiet. A control made with bites() also names the faults it must raise,
// and no others. The same examples in a real page: check-examples-browser.mjs, which needs Playwright.
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs'
import { dirname, join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'
import * as values from './values.mjs'

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..')
const walk = (dir) => readdirSync(dir).flatMap((n) => { const p = join(dir, n); return n === '.git' || n === 'node_modules' ? [] : statSync(p).isDirectory() ? walk(p) : [p] })
const load = () => ({
  skill: readFileSync(join(ROOT, 'SKILL.md'), 'utf8'),
  files: walk(ROOT).filter((p) => /\.(md|mjs|js|json|css|html)$/.test(p)).map((p) => [relative(ROOT, p), readFileSync(p, 'utf8')]),
  values: { ...values },
})
const slug = (h) => h.toLowerCase().replace(/[^a-z0-9 -]/g, '').trim().replace(/ +/g, '-')
const MINUS = '−', INF = '∞', NBSP = ' '
// The rules, by the bold lead-in that opens each: T-002 to T-008, Boundaries from T-001, and three from T-1205.
const RULES = ['**Figures.**', '**Signs.**', '**Units.**', '**Floors.**', '**Widths that hold.**', '**Time.**', '**Labels.**', '**Editing a signed value.**', '**Dimensions.**', '**Copy and save.**', '## Boundaries']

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
const actions = (c) => {
  const lines = c.skill.split('\n'), at = lines.indexOf('| Result | Label | Recipient | Editable as | Supporting text |')
  const rows = []
  if (at >= 0) for (let i = at + 2; lines[i]?.startsWith('|'); i++) { const [result, label, recipient, editable, support] = cells(lines[i]); rows.push({ result, label, recipient, editable, support }) }
  return rows
}

const CHECKS = {
  // Front matter a strict host can read: a name equal to the folder's, a plain one-line description within the limit.
  frontMatter(c) {
    const f = [], m = /^---\n([\s\S]*?)\n---\n/.exec(c.skill)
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
    const desc = (/^description: (.*)$/m.exec(c.skill) || [])[1] || ''
    if (!/\bNOT for\b/.test(desc)) return ['description has no "NOT for" part']
    return ['ui-geometry', 'ui-colors', 'ui-materials', 'ui-interaction-dev'].filter((s) => !desc.includes(s)).map((s) => `description does not name ${s} as a NOT-case`)
  },
  // Every link resolves: an anchor to a heading of SKILL.md, a relative path to a file of the skill.
  links(c) {
    const heads = new Set([...c.skill.matchAll(/^#{1,6} (.+)$/gm)].map((m) => slug(m[1])))
    return [...c.skill.matchAll(/\]\(([^)]+)\)/g)].map((m) => m[1]).filter((to) => !/^https?:/.test(to))
      .filter((to) => (to.startsWith('#') ? !heads.has(to.slice(1)) : !existsSync(join(ROOT, to.split('#')[0]))))
      .map((to) => `SKILL.md: link ${to} does not resolve`)
  },
  // Each rule is still there, under its lead-in.
  rules: (c) => RULES.filter((r) => !c.skill.includes(r)).map((r) => `SKILL.md no longer holds the rule that opens ${r}`),
  // The skill prints what it tells others to print: a true minus before the infinity sign and before a digit of an
  // example value, never a hyphen-minus; and it names the characters by code point.
  glyphs(c) {
    const f = []
    if (!c.skill.includes(MINUS + INF)) f.push('the floor is not written as U+2212 U+221E anywhere')
    if (c.skill.includes('-' + INF)) f.push('a floor is written with a hyphen-minus before the infinity sign')
    for (const m of c.skill.matchAll(/[(\s]-\d[\d:.]*/g)) f.push(`an example value is written with a hyphen-minus: ${m[0].trim()}`)
    for (const cp of ['U+2212', 'U+221E', 'U+00A0']) if (!c.skill.includes(cp)) f.push(`SKILL.md no longer names ${cp}`)
    if (c.skill.includes(NBSP)) f.push('SKILL.md holds a literal no-break space, which an editor cannot see; name it as U+00A0')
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
  // Each documented readout is what formatDimensions prints, with no space a line can break at.
  dimensions(c) {
    const rows = [[320, 180, 'css', 'CSS'], [640, 360, 'image', 'image'], [301, 127, 'image', 'image']]
    return rows.flatMap(([width, height, space, unit]) => {
      const shown = c.values.formatDimensions({ width, height, space }), plain = `${width} \u00D7 ${height} ${unit} px`, f = []
      if (shown !== plain.replaceAll(' ', '\u00A0')) f.push(`${plain}: printed as ${JSON.stringify(shown)}`)
      if (!c.skill.includes(`| ${plain} |`)) f.push(`${plain}: not a readout in SKILL.md`)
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
    const surface = (name) => (new RegExp(`^- ${name}: (.*)$`, 'm').exec(c.skill)?.[1] ?? '').split(', ').sort()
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

const swap = (from, to) => (c) => { if (!c.skill.includes(from)) throw new Error(`control: SKILL.md no longer holds ${JSON.stringify(from)}`); c.skill = c.skill.replace(from, to); return c }
const using = (impl) => (c) => { Object.assign(c.values, impl); return c }
const bites = (mutate, ...faults) => Object.assign((c) => mutate(c), { faults })
const FLAT = 'Structured clipboard text holding one bitmap'
const CONTROLS = {
  frontMatter: [swap('name: ui-content', 'name: ui-text'), swap('description: Print values', 'description: Note: print values')],
  notCases: swap('ui-interaction-dev)', 'the interaction skill)'),
  links: swap('](#boundaries)', '](#borders)'),
  rules: swap('**Floors.**', '**Bottoms.**'),
  glyphs: [swap(MINUS + INF, '-' + INF), swap(`(${MINUS}0:42)`, '(-0:42)'), swap('U+00A0', 'a no-break space')],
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
  dimensions: [
    bites(using({ formatDimensions: (d) => values.formatDimensions({ ...d, space: 'css' }) }), /image px: printed/),
    bites(using({ formatDimensions: (d) => values.formatDimensions(d).replaceAll('\u00A0', ' ') }), /: printed as/),
    bites(swap('| 301 × 127 image px |', '| 301 × 127 px |'), /^301 × 127 image px: not a readout/),
  ],
  actions: [
    bites(swap('| Copy PNG |', '| Copy JSON |'), /^Clipboard bitmap: (names JSON|label does not name PNG)/, /^surface label Copy PNG/),
    bites(swap('| Save JSON |', '| Save Json |'), /^Saved interchange file: format Json/, /^surface label Save JSON/),
    bites(swap('| Copy image for importer |', '| Copy for importer |'), /shares the label/, /^Structured clipboard text holding one bitmap: does not say/),
    // The export falls back to one bitmap and the first row's wording stays as it was.
    bites((c) => { c.payloads = { 'Structured clipboard text': PAYLOADS[FLAT] }; return c }, /^Structured clipboard text: does not say/, /^Structured clipboard text: editable as Layers/),
    bites(swap('Imports as one image.', 'Imports as one image with editable layers.'), /claims editable layers/),
    bites(swap('- Menu: Save JSON, Copy for importer, Copy PNG', '- Menu: Save JSON, Copy for importer, Copy image'), /^surfaces differ/, /^surface label Copy image/),
    bites(swap('| Paste into the import field. |', '| |'), /no visible paste instruction/),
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
  const out = CHECKS[name](mutate({ skill: base.skill, files: [...base.files], values: { ...base.values } })), label = n ? `${name} (${n + 1})` : name
  const wrong = mutate.faults && [...mutate.faults.filter((re) => !out.some((x) => re.test(x))).map((re) => `no fault matches ${re}`), ...out.filter((x) => !mutate.faults.some((re) => re.test(x))).map((x) => `unexpected: ${x}`)]
  if (out.length && wrong?.length) { missed++; console.log(`FAIL control ${label}: ${wrong.join('; ')}`) }
  else if (out.length) { bit++; console.log(`ok   control ${label} fails as it must (${out[0].slice(0, 80)})`) } else { missed++; console.log(`FAIL control ${label}: the mutated copy passed`) }
}
console.log(`ui-content check ${failed || missed ? 'FAILED' : 'passed'}: ${passed} checks passed, ${failed} failed; ${bit} controls bit, ${missed} did not`)
process.exit(failed || missed ? 1 : 0)
