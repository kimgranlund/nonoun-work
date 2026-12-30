#!/usr/bin/env node
// Repository tool (T-1290): each skill works from its own folder, so a skill that needs another skill's code ships a
// generated copy of it. This script writes every such copy from its one source; it needs the repository checkout, and
// no skill needs it to do its job. Edit the source, never a copy, then run it.
//
// Usage: node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs [--check] [--skills <dir>] [--dev-skills <dir>]
//   (no flag)           write every copy
//   --check             change nothing; print "drift: <file>" for a copy that differs from its source, is missing, or
//                       sits in a generated folder with no source, and exit 1. It first runs its negative control: a
//                       copy with one byte added must read as drift, or the check exits 1 as broken.
//   --skills <dir>      the design skills folder, sources and copies (default plugins/design/skills; a scratch copy
//                       for a control)
//   --dev-skills <dir>  the same for plugins/dev-tools/skills
//
// Every .mjs, .cjs and .js copy starts with a line that names its source. JSON, HTML and licence files cannot all hold
// one, so each skill's scripts/generated.json lists all of its copies with their sources.
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const TOOL = 'plugins/design/skills/ui-geometry/scripts/peer-copies.mjs'
const here = path.dirname(fileURLToPath(import.meta.url))
const args = process.argv.slice(2)
const opt = (name, fallback) => {
  const i = args.indexOf(name)
  if (i < 0) return path.resolve(here, fallback)
  const [, value] = args.splice(i, 2)
  if (!value) { console.error(`${name} takes a directory`); process.exit(2) }
  return path.resolve(value)
}
const ROOTS = { design: opt('--skills', '../..'), 'dev-tools': opt('--dev-skills', '../../../../dev-tools/skills') }
const check = args.includes('--check')
if (args.some((a) => a !== '--check')) { console.error(`usage: node ${TOOL} [--check] [--skills <dir>] [--dev-skills <dir>]`); process.exit(2) }

// A file is named <plugin>:<skill>/<path>.
const at = (id) => { const [plugin, rel] = id.split(':'); return path.join(ROOTS[plugin], rel) }
const shown = (id) => `plugins/${id.replace(':', '/skills/')}`
const read = (id) => readFileSync(at(id), 'utf8')
const json = (x) => JSON.stringify(x, null, 2) + '\n'

const mark = (from) => `// Generated copy of ${from}. Do not edit: edit the source, then run node ${TOOL}.\n`
function marked(text, from) {
  const bang = /^#!.*\n/.exec(text)?.[0] ?? ''
  return bang + mark(from) + text.slice(bang.length)
}
const whole = (id) => () => (/\.[cm]?js$/.test(id) ? marked(read(id), shown(id)) : read(id))

/** One exported function's text, with the comment lines right above it. */
function exported(id, name) {
  const m = new RegExp(`(?:^//[^\\n]*\\n)*^export function ${name}\\([\\s\\S]*?^}\\n`, 'm').exec(read(id))
  if (!m) throw new Error(`${shown(id)} no longer exports the function ${name}`)
  return m[0]
}

const DERIVE = 'design:ui-geometry/scripts/derive.mjs'

/** derive.mjs for a browser: no shebang, no node: imports, nothing from the CLI section on. */
function browserDerive() {
  const text = read(DERIVE), cut = text.indexOf('\nfunction loadPreset(')
  if (cut < 0) throw new Error(`derive.mjs: CLI section (function loadPreset) not found; update ${TOOL}`)
  const body = text.slice(0, cut + 1).replace(/^#!.*\n/, '').replace(/^import [^\n]* from 'node:[^']+'\n/gm, '')
  const left = body.match(/\bnode:|readFileSync|realpathSync|fileURLToPath|\bprocess\./)
  if (left) throw new Error(`derive.mjs: the browser copy still uses ${left[0]}; update ${TOOL}`)
  return mark(shown(DERIVE)) + body
}

/** The one part of ui-materials' fills.md that ui-frameworks reads: the CSS, without the prose and its links. */
function baseBlock() {
  const m = /^## Base block[\s\S]*?(```css\n[\s\S]*?```\n)/m.exec(read('design:ui-materials/references/fills.md'))
  if (!m) throw new Error('ui-materials/references/fills.md has no base block')
  return `<!-- ${mark(shown('design:ui-materials/references/fills.md')).slice(3, -1)} Only the CSS of its base block is here. -->\n\n## Base block\n\n${m[1]}`
}

const ANATOMY = 'design:ui-anatomy/SKILL.md', RECORD = 'design:ui-anatomy/references/parts-record.md'
/**
 * How ui-anatomy says the structure of a component: its four words for it, then what each field of a parts record means.
 * Links into that skill become their text, because its other files are not here.
 */
function structureGuide() {
  const words = ['Root', 'Part', 'Author attribute', 'Managed attribute'].map((word) => {
    const row = read(ANATOMY).split('\n').find((line) => line.startsWith(`| ${word} |`))
    if (!row) throw new Error(`${shown(ANATOMY)} no longer has the word ${word}`)
    return row
  })
  const sections = ['Fields', 'Name and content'].map((title) => {
    const m = new RegExp(`^## ${title}\\n[\\s\\S]*?(?=^## )`, 'm').exec(read(RECORD))
    if (!m) throw new Error(`${shown(RECORD)} has no section ${title}`)
    return m[0].trimEnd()
  })
  const text = `# Structure of a component\n\n## Words\n\n| Word | Meaning |\n|---|---|\n${words.join('\n')}\n\n${sections.join('\n\n')}\n`
  return `<!-- ${mark(`the words in ${shown(ANATOMY)} and two sections of ${shown(RECORD)}`).slice(3, -1)} -->\n\n${text.replace(/\[([^\]]+)\]\((?!https:)[^)]+\)/g, '$1')}`
}

const chrome = () => mark('findChrome() in plugins/design/skills/ui-geometry/scripts/check-emit-browser.mjs and chromeFlags() in plugins/design/skills/ui-showcase-bento/scripts/check-fixtures.mjs') +
  "import { existsSync, readdirSync } from 'node:fs'\nimport { homedir } from 'node:os'\nimport { join } from 'node:path'\n\n" +
  exported('design:ui-geometry/scripts/check-emit-browser.mjs', 'findChrome') + '\n' + exported('design:ui-showcase-bento/scripts/check-fixtures.mjs', 'chromeFlags')

/**
 * What ui-materials' checks compare against, cut to the keys they read: the peers' vocabularies, ui-geometry's elevation
 * levels, ui-colors' apca.ui, and the paint roles of the system ui-colors generates from ui-materials' own request.
 */
function materialPeers() {
  const words = (id) => JSON.parse(read(id)).concepts.map(({ id, term, aliases }) => ({ id, term, aliases }))
  const colors = JSON.parse(read('design:ui-colors/references/terms.json')), bento = JSON.parse(read('design:ui-showcase-bento/sources/ui-materials.json'))
  const levels = /elevation levels: ([a-z, ]+)\|/.exec(read('design:ui-geometry/references/presets.md'))
  if (!levels) throw new Error('ui-geometry/references/presets.md no longer lists its elevation levels')
  const ui = Number(/APCA_DEFAULTS = \{[^}]*?\bui: (\d+)/.exec(read('design:ui-colors/scripts/system.mjs'))?.[1])
  if (!ui) throw new Error('ui-colors/scripts/system.mjs no longer states APCA_DEFAULTS.ui')
  const request = JSON.parse(execFileSync(process.execPath, [at('design:ui-materials/scripts/request.mjs')], { encoding: 'utf8' }))
  const dir = mkdtempSync(path.join(os.tmpdir(), 'peer-copies-'))
  let modes
  try {
    writeFileSync(path.join(dir, 'request.json'), JSON.stringify({ tonal: false, series: false, alpha: false, dtcg: false, ...request }))
    execFileSync(process.execPath, [at('design:ui-colors/scripts/system.mjs'), '--request', path.join(dir, 'request.json'), '--out', path.join(dir, 'out')], { stdio: ['ignore', 'pipe', 'pipe'] })
    modes = JSON.parse(readFileSync(path.join(dir, 'out/system.json'), 'utf8')).modes
  } finally { rmSync(dir, { recursive: true, force: true }) }
  const names = Object.keys(request.translucent)
  return json({
    $description: `Generated by ${TOOL} from ui-colors, ui-geometry and ui-showcase-bento, cut to what this skill's checks read. Do not edit: run the script after a change to a source or to references/paint.json.`,
    colors: { concepts: words('design:ui-colors/references/terms.json'), roles: colors.roles },
    apcaUi: ui,
    elevationLevels: levels[1].split(',').map((s) => s.trim()),
    geometryTerms: { concepts: words('design:ui-geometry/references/terms.json') },
    bentoTerms: { concepts: words('design:ui-showcase-bento/references/terms.json') },
    bento: { axes: bento.axes, acceptance: bento.acceptance, tokens: { commands: bento.tokens?.commands }, note: bento.note },
    paint: {
      request: request.translucent,
      modes: Object.fromEntries(Object.entries(modes).map(([id, m]) => [id, {
        scheme: m.scheme,
        variables: Object.fromEntries(names.map((n) => [`--colors-${n}`, m.variables[`--colors-${n}`]])),
        translucent: Object.fromEntries(Object.entries(m.translucent).map(([n, t]) => [n, { base: t.base }])),
      }])),
    },
  })
}

// [the copy, its source or sources as shown, how to make its text]
const COPIES = []
const copy = (to, from, make = whole(from)) => COPIES.push([to, shown(from), make])
const tree = (skill, prefix, from, files) => { for (const f of files) copy(`${skill}/${prefix}${f}`, `${from}/${f}`) }

copy('design:ship-digest/scripts/schema.mjs', 'design:fill-worksheet/scripts/schema.mjs')
for (const skill of ['component-variants', 'ui-materials', 'wireframe-review']) copy(`design:${skill}/scripts/derive.mjs`, DERIVE)
copy('design:ui-kit-inspector/examples/inspector-panel/geometry-runtime/derive.js', DERIVE, browserDerive)
copy('design:ui-kit-inspector/examples/inspector-panel/geometry-runtime/provenance.json', DERIVE,
  () => json({ source: 'ui-geometry/scripts/derive.mjs', sha256: createHash('sha256').update(read(DERIVE)).digest('hex') }))
COPIES.push(['design:wireframe-review/scripts/lib/chrome.mjs', 'findChrome() of plugins/design/skills/ui-geometry/scripts/check-emit-browser.mjs, chromeFlags() of plugins/design/skills/ui-showcase-bento/scripts/check-fixtures.mjs', chrome])
copy('design:ui-materials/scripts/contrast.mjs', 'design:ui-colors/scripts/system/contrast.js')
// The files ui-colors' system.mjs reads for any request: its modules, their data, and the tonal generator it runs.
tree('design:ui-frameworks', 'scripts/peers/ui-colors/', 'design:ui-colors', ['scripts/system.mjs', 'scripts/fit-seeds.mjs', 'scripts/seeded.mjs', 'scripts/generate.cjs',
  ...['LICENSE', 'package.json', 'alpha.js', 'anchors.js', 'config.js', 'contrast.js', 'correct.js', 'index.js', 'oklch.js', 'roles.js', 'showcase.js', 'runtime.json', 'radix-colors.json'].map((f) => `scripts/system/${f}`)])
tree('design:ui-frameworks', 'scripts/peers/ui-geometry/', 'design:ui-geometry', ['scripts/derive.mjs', 'references/archetypes.json'])
copy('design:ui-frameworks/scripts/peers/ui-materials/references/fills.md', 'design:ui-materials/references/fills.md', baseBlock)
// The format of a parts record, its checker and the words for structure: their one home is ui-anatomy.
tree('design:ui-frameworks', 'scripts/peers/ui-anatomy/', 'design:ui-anatomy', ['references/parts-record.schema.json',
  ...['parts-record.mjs', 'parts-page.mjs', 'page-check.mjs', 'page-rules.mjs', 'page-parts.mjs', 'compare-record.mjs'].map((f) => `scripts/${f}`)])
COPIES.push(['design:ui-frameworks/scripts/peers/ui-anatomy/references/structure.md', `${shown(ANATOMY)} and ${shown(RECORD)}`, structureGuide])
tree('dev-tools:browser-extension-verify', '', 'dev-tools:chrome-extension', [
  ...['export-checks.mjs', 'export-checks.test.mjs', 'inspect-build.mjs', 'playwright-project.mjs', 'verify-frames.mjs', 'verify.mjs'].map((f) => `scripts/${f}`),
  ...['extension', 'frames'].flatMap((d) => readdirSync(at(`dev-tools:chrome-extension/examples/${d}`)).filter((f) => !f.startsWith('.')).sort().map((f) => `examples/${d}/${f}`))])
// Last, because it runs ui-materials' request.mjs, which reads that skill's copy of derive.mjs.
COPIES.push(['design:ui-materials/scripts/peers.json', 'ui-colors, ui-geometry and ui-showcase-bento (materialPeers() in the script)', materialPeers])
for (const skill of new Set(COPIES.map(([to]) => to.split('/')[0]))) {
  const own = COPIES.filter(([to]) => to.startsWith(skill + '/'))
  COPIES.push([`${skill}/scripts/generated.json`, 'the table in the script', () => json({
    $description: `The generated files of this skill and the source of each. Do not edit them: edit the source, then run node ${TOOL}.`,
    files: Object.fromEntries(own.map(([to, from]) => [to.slice(skill.length + 1), from])),
  })])
}
// Folders that hold nothing but copies: a file there with no row is left over.
const ONLY_COPIES = ['design:ui-frameworks/scripts/peers', 'dev-tools:browser-extension-verify/examples', 'design:ui-kit-inspector/examples/inspector-panel/geometry-runtime']

const differs = (file, want) => !existsSync(file) || readFileSync(file, 'utf8') !== want

if (check) {
  const dir = mkdtempSync(path.join(os.tmpdir(), 'peer-copies-control-')), file = path.join(dir, 'copy')
  const [to, , make] = COPIES[0], text = make()
  writeFileSync(file, text + ' ')
  const bites = differs(file, text) && differs(path.join(dir, 'none'), text)
  writeFileSync(file, text)
  const holds = !differs(file, text)
  rmSync(dir, { recursive: true, force: true })
  if (!bites || !holds) { console.error(`broken check: a changed copy of ${to} did not read as drift`); process.exit(1) }
}
let bad = 0, wrote = 0
for (const [to, from, make] of COPIES) {
  const want = make()
  if (!differs(at(to), want)) continue
  if (check) { console.error(`drift: ${shown(to)} differs from ${from}; run node ${TOOL}`); bad++; continue }
  mkdirSync(path.dirname(at(to)), { recursive: true })
  writeFileSync(at(to), want)
  console.log(`wrote: ${shown(to)}`); wrote++
}
const known = new Set(COPIES.map(([to]) => at(to)))
for (const id of ONLY_COPIES) for (const e of existsSync(at(id)) ? readdirSync(at(id), { recursive: true, withFileTypes: true }) : []) {
  const file = path.join(e.parentPath, e.name)
  if (e.isDirectory() || e.name === '.DS_Store' || known.has(file)) continue
  console.error(`drift: ${shown(id)}/${path.relative(at(id), file)} is in a folder of generated copies and has no source; delete it or add it to ${TOOL}`); bad++
}
console.log(check ? `${COPIES.length} generated files, ${bad} differ from their source` : `${COPIES.length} generated files, ${wrote} written`)
process.exit(bad ? 1 : 0)
