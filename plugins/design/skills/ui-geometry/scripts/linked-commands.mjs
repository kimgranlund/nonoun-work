// Repository check, like peer-copies.mjs. Exercise the published entry points without writing their outputs.
import { spawnSync } from 'node:child_process'
import { mkdtempSync, rmSync, symlinkSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const skills = process.env.DESIGN_LINK_SKILLS ? resolve(process.env.DESIGN_LINK_SKILLS) : fileURLToPath(new URL('../..', import.meta.url))
const cases = {
  'component-variants': ['geometry'],
  'ui-frameworks': ['create-kit', 'icons', 'lint-recipes', 'manifests', 'move-structure', 'panda', 'probe-hosts', 'targets', 'tokens'],
  'ui-geometry': ['archetypes', 'dimensions', 'docs', 'terms', 'panel-layout', 'kit-fixture', 'check-emit-browser', 'check-narrow-panel'],
  'ui-iconographer': ['grid-study'],
  'ui-interaction-dev': ['spec'],
  'ui-materials': ['request'],
  'ui-showcase-bento': ['check-fixtures', 'pack', 'scaffold', 'terms'],
  'wireframe-review': ['check-review-patterns', 'select-checks'],
}

const temp = mkdtempSync(join(tmpdir(), 'linked commands-'))
const args = {
  archetypes: ['observed.json'], dimensions: ['observed.json'], docs: ['--check'], spec: ['--check'],
  icons: ['--check'], manifests: ['--check'], panda: ['--check'], targets: ['--check'], tokens: ['--check'],
  'check-review-patterns': ['missing-scratch'], 'select-checks': ['SKILL.md'],
}
function run(argv) {
  // Give browser probes a failed launch or a missing scratch project. Never start a browser here.
  const env = { ...process.env, GEOMETRY_CHROME: '/usr/bin/false', BENTO_CHROME: '/usr/bin/false', PW: '' }
  const result = spawnSync(process.execPath, argv, { cwd: temp, env, encoding: 'utf8', timeout: 60000 })
  if (result.error || result.signal) throw result.error ?? new Error(result.signal)
  return result
}

let count = 0
try {
  writeFileSync(join(temp, 'observed.json'), '{}')
  for (const [skill, commands] of Object.entries(cases)) {
    const link = join(temp, 'linked ' + skill)
    symlinkSync(join(skills, skill), link, 'dir')
    for (const command of commands) {
      const script = join(skill, 'scripts', command + '.mjs')
      const file = join(skills, script)
      const flags = args[command] ?? []
      const direct = run([file, ...flags])
      const linked = run([join(link, 'scripts', command + '.mjs'), ...flags])
      const imported = run(['--input-type=module', '-e', 'await import(process.argv[2]); console.log("imported")',
        fileURLToPath(import.meta.url), pathToFileURL(file).href, ...flags])
      if (!(direct.stdout || direct.stderr) || direct.status !== linked.status ||
          direct.stdout !== linked.stdout || direct.stderr !== linked.stderr) {
        console.error('FAIL linked command', script, 'direct exit', direct.status, 'linked exit', linked.status)
        process.exitCode = 1
      }
      if (imported.status !== 0 || imported.stdout !== 'imported\n' || imported.stderr) {
        console.error('FAIL import', script, imported.stderr)
        process.exitCode = 1
      }
      count++
    }
  }
  console.log('Checked', count, 'commands directly, through linked folders and as imports')
} finally {
  rmSync(temp, { recursive: true, force: true })
}
