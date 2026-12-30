// The worksheet builder of plugins/design/skills/fill-worksheet as one file, for a project without the plugin (T-1380).
//
//   node scripts/worksheet-bundle.mjs make <commit> <folder>     write fill-worksheet.mjs and fill-worksheet.mjs.sha256
//   node scripts/worksheet-bundle.mjs attach <tag>               put both on the GitHub release of a pushed tag, download
//                                                                them again and compare (docs/references/release.md)
//   node scripts/worksheet-bundle.mjs selftest [--skills <dir>]  the checks, on scratch repositories, with stand-ins for
//                                                                gh and curl; --skills takes the skill from a copy
//
// The file is made from what a commit holds, never from the working tree, and holds no date and no path of this machine:
// the same commit gives the same bytes. The skill's sources go in unedited but for their import and export lines and
// the usage lines. They find the skill's other files through `need` and `fs` at the end of the file (RUNTIME below).
import { spawnSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { chmodSync, cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..')
const SKILL = 'plugins/design/skills/fill-worksheet', PLUGIN = 'plugins/design/.claude-plugin/plugin.json'
const NAME = 'fill-worksheet.mjs', SUM = `${NAME}.sha256`
// The scripts that become code, and the files those scripts read. The selftest fails when a script needs one more.
const CODE = ['marks.mjs', 'schema.mjs', 'build.mjs', 'reconcile.mjs']
const DATA = [
  'assets/template.html', 'assets/worksheet.css', 'assets/worksheet.js', 'assets/feedback.css', 'assets/feedback.js',
  'assets/places.js', 'schemas/worksheet.schema.json', 'schemas/feedback.schema.json', 'scripts/marks.mjs',
]

const RUNTIME = String.raw`
const require = createRequire(import.meta.url), disk = require('node:fs')
// The skill's folder as its scripts see it. It is not on the disk: FILES answers for it.
const SKILL = new URL('./fill-worksheet.skill/', import.meta.url)
const fs = {
  ...disk,
  readFileSync: (file, ...rest) => FILES.get(path.relative(fileURLToPath(SKILL), file).split(path.sep).join('/')) ?? disk.readFileSync(file, ...rest),
  realpathSync: (file) => file, // the scripts ask only whether they are the command, which is a name in SKILL
}
const need = (name) => name === 'node:fs' ? fs : name.startsWith('node:') ? require(name) : MODULES[name](need, { url: new URL('scripts/' + name, SKILL).href })

const [command, ...rest] = process.argv.slice(2)
if (command === '--version') console.log(VERSION)
else if (command === 'build' || command === 'reconcile') {
  process.argv = [process.argv[0], fileURLToPath(new URL('scripts/' + command + '.mjs', SKILL)), ...rest]
  need('./' + command + '.mjs')
} else {
  console.error('usage: node fill-worksheet.mjs build <worksheet.json> <page.html>\n       node fill-worksheet.mjs reconcile [--table | --record] <worksheet.json> <feedback.json>\n       node fill-worksheet.mjs --version')
  process.exit(2)
}
`

const sha256 = (bytes) => createHash('sha256').update(bytes).digest('hex')

// A command's output; its failure ends this one with what it said.
function run(cmd, args, env) {
  const r = spawnSync(cmd, args, { cwd: ROOT, env, encoding: 'utf8', maxBuffer: 1 << 26 })
  if (r.status !== 0) throw new Error(`${cmd} ${args.join(' ')}: ${r.error ? r.error.message : r.stderr.trim()}`)
  return r.stdout
}

const commitOf = (ref) => run('git', ['rev-parse', `${ref}^{commit}`]).trim()

// The one file for a commit, as text.
function bundle(commit) {
  const read = (file) => run('git', ['show', `${commit}:${file}`])
  const taken = {} // module: the names other modules import from it
  const bodies = CODE.map((name) => {
    const code = read(`${SKILL}/scripts/${name}`)
      .replace(/^#!.*\n/, '')
      .replace(/^import (\w+|\{ \w+(?:, \w+)* \}) from '(node:[\w/]+)'$/gm, "const $1 = need('$2')")
      .replace(/^import \{ (\w+(?:, \w+)*) \} from '(\.\/[\w-]+\.mjs)'$/gm, (_, names, from) => {
        taken[from] = `${taken[from] || ''}${names}, `
        return `const { ${names} } = need('${from}')`
      })
      .replace(/^export (?=const |function )/gm, '')
      .replaceAll('import.meta', 'meta')
      .replace(/usage: node scripts\/(\w+)\.mjs/g, `usage: node ${NAME} $1`)
    const left = /^(?:import|export)\b.*/m.exec(code)
    if (left) throw new Error(`${name}: this line does not fit in one file, teach scripts/worksheet-bundle.mjs its form: ${left[0]}`)
    return [name, code]
  })
  const modules = bodies.map(([name, code]) => `'./${name}': (need, meta) => {\n${code}\nreturn { ${taken[`./${name}`] || ''} }\n},\n`)
  const version = `fill-worksheet ${JSON.parse(read(PLUGIN)).version} (nonoun-work design plugin, commit ${commit})`
  return `// ${version}
// The worksheet builder as one file: it needs only Node. Run it with no arguments for its commands.
// Made by scripts/worksheet-bundle.mjs of https://github.com/kimgranlund/nonoun-work: change the skill there, not this file.
import { createRequire } from 'node:module'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const VERSION = ${JSON.stringify(version)}
const FILES = new Map([
${DATA.map((file) => `[${JSON.stringify(file)}, ${JSON.stringify(read(`${SKILL}/${file}`))}],\n`).join('')}])
const MODULES = {
${modules.join('')}}
${RUNTIME}`
}

// Write the file and its sum, in the form `shasum -a 256 -c` reads; returns the sum.
function make(commit, dir) {
  const text = bundle(commit), sum = sha256(text)
  mkdirSync(dir, { recursive: true })
  writeFileSync(path.join(dir, NAME), text)
  writeFileSync(path.join(dir, SUM), `${sum}  ${NAME}\n`)
  return sum
}

// A release is reproducible even after the bundler itself changes. The tag's make command reads
// Git objects, so it needs the repository location, not a checkout or the release credentials.
function makeTagged(tag, commit, dir, made) {
  const file = 'scripts/worksheet-bundle.mjs'
  if (!run('git', ['ls-tree', '--name-only', commit, '--', file]).trim()) throw new Error(`${tag} has no ${file}`)
  const script = path.join(dir, file)
  mkdirSync(path.dirname(script))
  writeFileSync(script, run('git', ['show', `${commit}:${file}`]))
  run(process.execPath, [script, 'make', commit, made], {
    PATH: process.env.PATH,
    GIT_DIR: run('git', ['rev-parse', '--absolute-git-dir']).trim(),
  })
  const sum = sha256(readFileSync(path.join(made, NAME)))
  if (readFileSync(path.join(made, SUM), 'utf8') !== `${sum}  ${NAME}\n`) throw new Error(`${tag} made an inconsistent ${SUM}`)
  return sum
}

function attach(tag) {
  const commit = commitOf(`refs/tags/${tag}`)
  const dir = mkdtempSync(path.join(os.tmpdir(), 'worksheet-attach-')), made = path.join(dir, 'made'), back = path.join(dir, 'back')
  try {
    const sum = makeTagged(tag, commit, dir, made)
    const view = spawnSync('gh', ['release', 'view', tag, '--json', 'assets'], { cwd: ROOT, encoding: 'utf8' })
    let there = []
    if (view.status === 0) there = JSON.parse(view.stdout).assets.map((a) => a.name)
    else if (/release not found/.test(view.stderr)) run('gh', ['release', 'create', tag, '--verify-tag', '--title', tag, '--notes', 'What changed: CHANGELOG.md at this tag.'])
    else throw new Error(`gh release view ${tag}: ${view.error ? view.error.message : view.stderr.trim()}`)
    // A file that is there is never replaced, because a project may hold its sum; the comparison below reads it.
    const missing = [NAME, SUM].filter((n) => !there.includes(n))
    if (missing.length) run('gh', ['release', 'upload', tag, ...missing.map((n) => path.join(made, n))])
    mkdirSync(back)
    run('gh', ['release', 'download', tag, '--dir', back, '--pattern', NAME, '--pattern', SUM])
    const got = sha256(readFileSync(path.join(back, NAME)))
    if (got !== sum) throw new Error(`${NAME} on the release ${tag} is not the file this commit makes: its SHA-256 is ${got}, expected ${sum}`)
    if (readFileSync(path.join(back, SUM), 'utf8') !== readFileSync(path.join(made, SUM), 'utf8')) throw new Error(`${SUM} on the release ${tag} does not hold the sum ${sum}`)
    console.log(`release ${tag}: ${missing.length ? `attached ${missing.join(' and ')}` : 'both files were there'}; the downloaded copy matches ${sum}`)
  } finally { rmSync(dir, { recursive: true, force: true }) }
}

// ---- selftest ----

// A stand-in for gh with one release folder, STUB_DIR/<tag>. STUB_MODE is what goes wrong. It logs each call.
const GH = `
const fs = require('node:fs'), path = require('node:path')
const [, verb, tag, ...rest] = process.argv.slice(2), root = process.env.STUB_DIR, mode = process.env.STUB_MODE, dir = path.join(root, tag)
const fail = (t) => { console.error(t); process.exit(1) }
fs.appendFileSync(path.join(root, 'log'), process.argv.slice(2).map((a) => path.basename(a)).join(' ') + '\\n')
if (process.argv[2] !== 'release') fail('unknown command')
if (verb !== 'create' && !fs.existsSync(dir)) fail(mode === 'offline' ? 'error connecting to api.github.com' : 'release not found')
if (verb === 'view') console.log(JSON.stringify({ assets: fs.readdirSync(dir).map((name) => ({ name })) }))
else if (verb === 'create') { if (!rest.includes('--verify-tag')) fail('no --verify-tag'); fs.mkdirSync(dir) }
else if (verb === 'upload') {
  if (mode === 'refuse') fail('HTTP 403')
  for (const f of rest) {
    const to = path.join(dir, path.basename(f))
    if (fs.existsSync(to)) fail('asset under the same name already exists')
    fs.copyFileSync(f, to)
    if (mode === 'spoil ' + path.basename(f)) fs.appendFileSync(to, ' ')
  }
} else if (verb === 'download') {
  const to = rest[rest.indexOf('--dir') + 1]
  rest.forEach((a, i) => { if (a === '--pattern') fs.copyFileSync(path.join(dir, rest[i + 1]), path.join(to, rest[i + 1])) })
} else fail('unknown verb')
`
// A stand-in for curl -O: the last part of the address, from the release folder the address names.
const CURL = `
const fs = require('node:fs'), url = process.argv.at(-1)
const m = /^https:\\/\\/github\\.com\\/kimgranlund\\/nonoun-work\\/releases\\/download\\/(v[\\d.]+)\\/([\\w.-]+)$/.exec(url)
if (!m || process.argv[2] !== '-fsSLO') { console.error('unknown address or flags: ' + process.argv.slice(2).join(' ')); process.exit(22) }
fs.copyFileSync(process.env.STUB_DIR + '/' + m[1] + '/' + m[2], m[2])
`

function selftest(skills) {
  const tmp = mkdtempSync(path.join(os.tmpdir(), 'worksheet-bundle-'))
  let failed = 0, count = 0
  const check = (name, fn) => {
    let why
    count++
    try { why = fn() === true ? '' : 'not so' } catch (e) { why = e.message }
    if (why) failed++
    console.log(why ? `FAIL ${name}: ${why}` : `ok   ${name}`)
  }
  const at = (...p) => path.join(tmp, ...p), text = (file) => readFileSync(file, 'utf8')
  const exec = (cmd, args, cwd, env = {}) => {
    const r = spawnSync(cmd, args, { cwd, encoding: 'utf8', env: { ...process.env, ...env }, maxBuffer: 1 << 26 })
    if (r.error) throw r.error
    return { status: r.status, out: r.stdout, err: r.stderr }
  }
  const must = (r) => { if (r.status !== 0) throw new Error(`exit ${r.status}: ${r.err}${r.out}`); return r }
  const git = (cwd, ...args) => must(exec('git', ['-c', 'user.name=selftest', '-c', 'user.email=selftest@example.invalid', '-c', 'commit.gpgsign=false', '-c', 'tag.gpgsign=false', ...args], cwd)).out.trim()
  const node = (cwd, ...args) => exec(process.execPath, args, cwd)
  try {
    // a scratch repository with this script, the skill and the plugin's manifest, one release before the script and one with it
    const repo = at('repo'), skill = path.join(repo, SKILL), script = (r) => path.join(r, 'scripts/worksheet-bundle.mjs')
    cpSync(path.join(skills, 'fill-worksheet'), skill, { recursive: true })
    for (const f of [PLUGIN, 'scripts/worksheet-bundle.mjs']) { mkdirSync(path.dirname(path.join(repo, f)), { recursive: true }); cpSync(path.join(ROOT, f), path.join(repo, f)) }
    git(tmp, 'init', '-q', repo)
    git(repo, 'commit', '--allow-empty', '-qm', 'before the script'); git(repo, 'tag', 'v1.0.6')
    git(repo, 'add', '-A'); git(repo, 'commit', '-qm', 'one'); git(repo, 'tag', '-a', 'v1.0.7', '-m', 'release')
    const commit = git(repo, 'rev-parse', 'HEAD')
    git(tmp, 'clone', '-q', repo, at('elsewhere'))

    const said = must(node(repo, script(repo), 'make', 'v1.0.7', at('one'))).out
    const file = at('one', NAME), sum = sha256(readFileSync(file))
    check('make prints the sum and writes it beside the file', () => said === `${sum}  ${file}\n` && !text(file).includes('{ undefined }') && text(at('one', SUM)) === `${sum}  ${NAME}\n`)
    check('the same commit in another folder gives the same bytes', () => {
      must(node(at('elsewhere'), script(at('elsewhere')), 'make', 'HEAD', at('two')))
      return text(at('two', NAME)) === text(file) && text(at('two', SUM)) === text(at('one', SUM))
    })
    check('an edit that is not committed stays out', () => {
      const css = path.join(at('elsewhere'), SKILL, 'assets/worksheet.css'), before = text(css)
      writeFileSync(css, before + '/* later */')
      must(node(at('elsewhere'), script(at('elsewhere')), 'make', 'HEAD', at('three')))
      writeFileSync(css, before)
      return text(at('three', NAME)) === text(file)
    })
    check('an import the script cannot join is refused', () => {
      const other = at('refuse')
      git(tmp, 'clone', '-q', repo, other)
      const marks = path.join(other, SKILL, 'scripts/marks.mjs')
      writeFileSync(marks, "import * as fs from 'node:fs'\n" + text(marks))
      git(other, 'commit', '-qam', 'two')
      const r = node(other, script(other), 'make', 'HEAD', at('four'))
      return r.status === 1 && r.err.includes("marks.mjs: this line does not fit in one file") && r.err.includes("import * as fs from 'node:fs'") && !existsSync(at('four', NAME))
    })

    check('a script gets every name it imports, whoever else imports that module', () => {
      const other = at('names')
      git(tmp, 'clone', '-q', repo, other)
      const build = path.join(other, SKILL, 'scripts/build.mjs')
      writeFileSync(build, text(build).replace("import { optionsOf } from './marks.mjs'", "import { optionsOf, guessOf } from './marks.mjs'\nconsole.log(typeof guessOf)"))
      git(other, 'commit', '-qam', 'two')
      must(node(other, script(other), 'make', 'HEAD', at('five')))
      return node(tmp, at('five', NAME), 'build').out === 'function\n'
    })

    // the file alone in a folder outside every repository, beside the skill's own scripts
    const out = at('project folder')
    mkdirSync(out)
    cpSync(file, path.join(out, NAME))
    cpSync(path.join(skill, 'assets/demo.worksheet.json'), path.join(out, 'worksheet.json'))
    writeFileSync(path.join(out, 'feedback.round-1.json'), /```json\n([\s\S]*?)```/.exec(text(path.join(skill, 'SKILL.md')))[1])
    // answers asked in the chat have no revision and no fingerprint: --record gives them both
    const { fingerprint, ...chat } = JSON.parse(text(path.join(out, 'feedback.round-1.json')))
    writeFileSync(path.join(out, 'chat.json'), JSON.stringify({ ...chat, entries: chat.entries.map(({ revision, ...e }) => e) }))
    writeFileSync(path.join(out, 'bad.json'), '{}')
    const version = JSON.parse(text(path.join(repo, PLUGIN))).version
    check('it prints its version and commit', () => must(node(out, NAME, '--version')).out === `fill-worksheet ${version} (nonoun-work design plugin, commit ${commit})\n`)
    check('it builds the demo page the skill builds', () => {
      const mine = must(node(out, NAME, 'build', 'worksheet.json', 'page.html')), theirs = must(node(out, path.join(skill, 'scripts/build.mjs'), 'worksheet.json', 'skill.html'))
      return text(path.join(out, 'page.html')) === text(path.join(out, 'skill.html')) && text(path.join(out, 'page.html')).length > 50000 && mine.out === theirs.out.replace('skill.html', 'page.html')
    })
    for (const [paste, ...flags] of [['feedback.round-1.json'], ['feedback.round-1.json', '--table'], ['chat.json', '--record']]) {
      check(`reconcile ${flags.join('') || 'as JSON'} prints what the skill prints`, () => {
        const mine = must(node(out, NAME, 'reconcile', ...flags, 'worksheet.json', paste)), theirs = must(node(out, path.join(skill, 'scripts/reconcile.mjs'), ...flags, 'worksheet.json', paste))
        return mine.out.length > 100 && mine.out === theirs.out
      })
    }
    check('it refuses a bad worksheet as the skill does', () => {
      const mine = node(out, NAME, 'build', 'bad.json', 'none.html'), theirs = node(out, path.join(skill, 'scripts/build.mjs'), 'bad.json', 'none.html')
      return mine.status === 1 && mine.err === theirs.err && mine.err.includes('no page written') && !existsSync(path.join(out, 'none.html'))
    })
    check('its usage names the file, not the skill’s scripts', () => {
      const all = [[], ['other'], ['build'], ['reconcile']].map((a) => node(out, NAME, ...a))
      return all.every((r) => r.status === 2 && r.err.startsWith('usage: node fill-worksheet.mjs ') && !r.err.includes('scripts/')) && all[2].err.includes('mjs build <') && all[3].err.includes('mjs reconcile [')
    })

    // the release step, with a stand-in for gh; the token and the settings folder keep a real gh from doing anything
    const bin = at('bin')
    mkdirSync(bin)
    for (const [name, code] of [['gh', GH], ['curl', CURL]]) { writeFileSync(path.join(bin, name), `#!${process.execPath}\n${code}`); chmodSync(path.join(bin, name), 0o755) }
    const env = (dir, mode = '') => ({ PATH: `${bin}${path.delimiter}${process.env.PATH}`, STUB_DIR: dir, STUB_MODE: mode, GH_TOKEN: 'none', GH_CONFIG_DIR: at('gh'), TMPDIR: at('step') })
    mkdirSync(at('step/worksheet-attach-'), { recursive: true }) // another program's folder: it stays
    writeFileSync(at('step/worksheet-attach-/theirs'), '')
    const stub = (name, ...files) => { // a release folder; no files: no release yet
      const dir = at(name)
      mkdirSync(files.length ? path.join(dir, 'v1.0.7') : dir, { recursive: true })
      for (const [n, body] of files) if (n) writeFileSync(path.join(dir, 'v1.0.7', n), body)
      return dir
    }
    const step = (dir, mode, tag = 'v1.0.7') => exec(process.execPath, [script(repo), 'attach', tag], repo, env(dir, mode))
    const verbs = (dir) => text(path.join(dir, 'log')).trim().split('\n').map((l) => l.split(' ')[1]).join(' ')
    const EMPTY = [''], live = stub('live')
    check('the command in release.md makes the release and attaches both files', () => {
      const cmd = /`node (scripts\/worksheet-bundle\.mjs) (attach) (v1\.0\.)N`/.exec(text(path.join(ROOT, 'docs/references/release.md')))
      const r = must(exec(process.execPath, [cmd[1], cmd[2], `${cmd[3]}7`], repo, env(live)))
      return text(path.join(live, 'log')) === `release view v1.0.7 --json assets
release create v1.0.7 --verify-tag --title v1.0.7 --notes What changed: CHANGELOG.md at this tag.
release upload v1.0.7 ${NAME} ${SUM}
release download v1.0.7 --dir back --pattern ${NAME} --pattern ${SUM}\n` && r.out === `release v1.0.7: attached ${NAME} and ${SUM}; the downloaded copy matches ${sum}\n` &&
        [NAME, SUM].every((n) => text(path.join(live, 'v1.0.7', n)) === text(at('one', n)))
    })
    check('a release that exists is used', () => { const d = stub('exists', EMPTY); must(step(d)); return verbs(d) === 'view upload download' })
    check('a second run uploads nothing and compares again', () => { const d = stub('again', [NAME, text(file)], [SUM, text(at('one', SUM))]); return must(step(d)).out.includes('both files were there') && verbs(d) === 'view download' })
    check('a later bundler still verifies the earlier release without uploading', () => {
      const d = stub('older', [NAME, text(file)], [SUM, text(at('one', SUM))])
      const original = text(script(repo))
      try {
        writeFileSync(script(repo), original.replace('const text = bundle(commit),', "const text = bundle(commit) + '// later',"))
        must(node(repo, script(repo), 'make', commit, at('later')))
        return text(at('later', NAME)) !== text(file) && must(step(d)).out.includes(`downloaded copy matches ${sum}`) && verbs(d) === 'view download'
      } finally { writeFileSync(script(repo), original) }
    })
    check('a release before the bundler stops before gh', () => {
      const d = stub('before'), r = step(d, '', 'v1.0.6')
      return r.status === 1 && !r.out && r.err === 'v1.0.6 has no scripts/worksheet-bundle.mjs\n' && !existsSync(path.join(d, 'log'))
    })
    check('a run that stopped halfway goes on', () => { const d = stub('half', [NAME, text(file)]); return must(step(d)).out.includes(`attached ${SUM};`) && verbs(d) === 'view upload download' })
    check('a changed file on the release fails', () => { const r = step(stub('spoil', EMPTY), `spoil ${NAME}`); return r.status === 1 && r.err.includes(`${NAME} on the release v1.0.7 is not the file this commit makes`) && r.err.includes(sum) && !r.out })
    check('a changed sum on the release fails', () => { const r = step(stub('spoilsum', EMPTY), `spoil ${SUM}`); return r.status === 1 && r.err.includes(`${SUM} on the release v1.0.7 does not hold the sum`) && !r.out })
    check('a refused upload fails', () => { const r = step(stub('refuse-up', EMPTY), 'refuse'); return r.status === 1 && r.err.includes('HTTP 403') && !r.out })
    check('no answer from GitHub makes no release', () => { const d = stub('offline'), r = step(d, 'offline'); return r.status === 1 && r.err === 'gh release view v1.0.7: error connecting to api.github.com\n' && verbs(d) === 'view' })
    check('a name that is no tag is refused before gh', () => { const d = stub('notag', EMPTY), r = step(d, '', 'HEAD'); return r.status === 1 && r.err.startsWith('git rev-parse refs/tags/HEAD^{commit}: fatal') && !r.err.endsWith('\n\n') && !existsSync(path.join(d, 'log')) })

    check('without git or gh it says which is missing', () => {
      const none = at('nothing'), some = at('git only')
      mkdirSync(none); mkdirSync(some)
      writeFileSync(path.join(some, 'git'), `#!/bin/sh\nexec '${exec('sh', ['-c', 'command -v git'], tmp).out.trim()}' "$@"\n`)
      chmodSync(path.join(some, 'git'), 0o755)
      const [a, b] = [none, some].map((PATH) => exec(process.execPath, [script(repo), 'attach', 'v1.0.7'], repo, { ...env(live), PATH }))
      return a.status === 1 && a.err.includes('spawnSync git ENOENT') && b.status === 1 && b.err.includes('spawnSync gh ENOENT')
    })
    check('the step leaves nothing behind', () => readdirSync(at('step')).join() === 'worksheet-attach-' && existsSync(at('step/worksheet-attach-/theirs')) && git(repo, 'status', '--porcelain') === '')

    // what the skill tells a project to run
    const blocks = [...text(path.join(skill, 'references/one-file.md')).matchAll(/```sh\n([\s\S]*?)```/g)].map((m) => m[1].replaceAll('v1.0.N', 'v1.0.7'))
    const home = at('fetched')
    mkdirSync(home)
    const shell = (code) => exec('bash', ['-c', code], home, env(live))
    check('one-file.md: the fetch prints the version after the sum', () => blocks.length === 2 && must(shell(blocks[0])).out === `${NAME}: OK\nfill-worksheet ${version} (nonoun-work design plugin, commit ${commit})\n`)
    for (const f of ['worksheet.json', 'feedback.round-1.json']) cpSync(path.join(out, f), path.join(home, f))
    check('one-file.md: the later commands build and reconcile', () => must(shell(blocks[1])).out.includes('| Field | Value today |') && text(path.join(home, 'page.html')) === text(path.join(out, 'page.html')))
    check('one-file.md: a changed file is not run', () => {
      rmSync(path.join(home, 'page.html'))
      writeFileSync(path.join(home, NAME), text(file) + ' ')
      const later = shell(blocks[1])
      writeFileSync(path.join(live, 'v1.0.7', NAME), text(file) + ' ')
      const first = shell(blocks[0])
      return later.status !== 0 && !existsSync(path.join(home, 'page.html')) && !later.out.includes('| Field |') && first.status !== 0 && !first.out.includes('commit')
    })

    // the design gate's row: which changes run it, and with whose skill. This script is a stub there, so nothing nests.
    const gate = at('gate'), put = (file, body) => { mkdirSync(path.dirname(path.join(gate, file)), { recursive: true }); writeFileSync(path.join(gate, file), body) }
    for (const f of [`${SKILL}/SKILL.md`, 'docs/references/release.md', 'docs/other.md']) put(f, 'one')
    put('scripts/worksheet-bundle.mjs', '')
    put('scripts/check-design.sh', text(path.join(ROOT, 'scripts/check-design.sh')))
    git(tmp, 'init', '-q', gate); git(gate, 'add', '-A'); git(gate, 'commit', '-qm', 'one')
    const rows = (file) => {
      writeFileSync(path.join(gate, file), '// two')
      const r = exec('bash', [path.join(gate, 'scripts/check-design.sh'), '--changed', 'HEAD'], gate)
      git(gate, 'checkout', '-q', '.')
      return r.out.split('\n').filter((l) => l.includes('@worksheet-bundle: '))
    }
    for (const f of [`${SKILL}/SKILL.md`, 'scripts/worksheet-bundle.mjs', 'docs/references/release.md']) {
      check(`the design gate runs this for a change to ${f}`, () => { const l = rows(f); return l.length === 1 && l[0].startsWith('ok ') && /worksheet-bundle\.mjs selftest --skills \S*gate\/plugins\/design\/skills /.test(l[0]) })
    }
    check('the design gate leaves this out for another change', () => rows('docs/other.md').length === 0)
    check('selftest reads the skill from its own repository or from --skills', () => { // a script with no skill beside it, so nothing nests
      mkdirSync(at('bare/scripts'), { recursive: true })
      cpSync(path.join(ROOT, 'scripts/worksheet-bundle.mjs'), at('bare/scripts/worksheet-bundle.mjs'))
      const [own, given] = [[], ['--skills', 'given']].map((a) => node(tmp, 'bare/scripts/worksheet-bundle.mjs', 'selftest', ...a))
      return own.status === 1 && own.err.includes('bare/plugins/design/skills/fill-worksheet') && given.status === 1 && given.err.includes("'given/fill-worksheet'")
    })
    check('a wrong command prints the usage', () => [[], ['make', 'HEAD'], ['attach']].every((a) => { const r = node(tmp, 'bare/scripts/worksheet-bundle.mjs', ...a); return r.status === 2 && r.err.startsWith('usage: ') }))
  } finally { rmSync(tmp, { recursive: true, force: true }) }
  console.log(`worksheet-bundle selftest: ${count} checks, ${failed} failed`)
  return failed ? 1 : 0
}

const [command, ...args] = process.argv.slice(2)
try {
  if (command === 'make' && args.length === 2) console.log(`${make(commitOf(args[0]), args[1])}  ${path.join(args[1], NAME)}`)
  else if (command === 'attach' && args.length === 1) attach(args[0])
  else if (command === 'selftest') process.exitCode = selftest(args[0] === '--skills' ? args[1] : path.join(ROOT, 'plugins/design/skills'))
  else { console.error('usage: node scripts/worksheet-bundle.mjs make <commit> <folder> | attach <tag> | selftest [--skills <dir>]'); process.exitCode = 2 }
} catch (e) { console.error(e.message); process.exitCode = 1 }
