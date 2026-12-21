// Exercise the CLI against throwaway files only. No Figma installation required.
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, mkdtempSync, rmSync, symlinkSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'

const script = fileURLToPath(new URL('./inspect-plugin.mjs', import.meta.url))
const base = {
  name: 'Fixture', id: '9007199254740993', api: '1.0.0', editorType: ['figma'], main: './dist/main.js',
  documentAccess: 'dynamic-page', networkAccess: { allowedDomains: ['none'] },
}

function fixture(t) {
  const parent = mkdtempSync(join(tmpdir(), 'plugin-'))
  t.after(() => rmSync(parent, { recursive: true, force: true }))
  const dir = join(parent, 'fixture')
  const write = (path, data) => writeFileSync(join(dir, path), data)
  const manifest = props => write('manifest.json', JSON.stringify({ ...base, ...props }))
  mkdirSync(join(dir, 'dist'), { recursive: true })
  write(base.main, 'throw new Error("do not run")')
  manifest()
  function run(error, ...args) {
    const { status, stdout, stderr } = spawnSync(process.execPath, [script, 'manifest.json', ...args],
      { cwd: dir, encoding: 'utf8' })
    if (error) {
      assert.equal(status, 1)
      assert.equal(stdout, '')
      assert.doesNotMatch(stderr, /PRIVATE_INPUT/)
      assert.match(JSON.parse(stderr).error, error)
    } else {
      assert.equal(status, 0, stderr)
      assert.equal(stderr, '')
      return JSON.parse(stdout)
    }
  }
  return { dir, write, manifest, run }
}

test('checks exact string identity independently of the plugin name and permits no UI', t => {
  const { manifest, run } = fixture(t)
  const original = run(null, '--expect-id', base.id)
  assert.deepEqual(original.warnings, [])
  assert.deepEqual(original.entries.map(e => e.field), ['manifest', 'main'])
  manifest({ name: 'Renamed' })
  const renamed = run(null, '--expect-id', base.id)
  assert.equal(renamed.name, 'Renamed')
  assert.notEqual(renamed.entries[0].sha256, original.entries[0].sha256)
  manifest({ id: '9007199254740992' })
  run(/does not match/, '--expect-id', base.id)
  manifest({ id: undefined })
  assert.match(run().warnings.join(' '), /placeholder/)
  run(/does not match/, '--expect-id', base.id)
  run(/Usage/, '--expect-id')
  run(/Usage/, '--expect-name', base.name)
})

test('hashes only the manifest and declared entries, including every named UI', t => {
  const { manifest, write, run } = fixture(t)
  const ui = { welcome: 'a.html', review: 'dist/b.html' }
  manifest({ ui })
  write(ui.welcome, 'Welcome')
  write(ui.review, Buffer.from([255]))
  const original = run()
  assert.deepEqual(original.entries.map(e => e.field), ['manifest', 'main', 'ui.welcome', 'ui.review'])
  assert.equal(original.entries[3].sha256, createHash('sha256').update(Buffer.from([255])).digest('hex'))
  write('unrelated.txt', 'PRIVATE_INPUT')
  assert.deepEqual(run(), original)
  write(ui.review, Buffer.from([254]))
  const changed = run()
  assert.deepEqual(changed.entries.slice(0, 3), original.entries.slice(0, 3))
  assert.notEqual(changed.entries[3].sha256, original.entries[3].sha256)
  manifest({ ui: ui.welcome })
  assert.equal(run().entries[2].path, ui.welcome)
})

test('reports access and development settings without exposing or running a build command', t => {
  const { dir, manifest, run } = fixture(t)
  const networkAccess = { allowedDomains: ['*'], devAllowedDomains: ['http://localhost:3000'] }
  const settings = { permissions: ['currentuser'], enablePrivatePluginApi: true, enableProposedApi: true, networkAccess }
  manifest({ ...settings, build: 'echo PRIVATE_INPUT > ran', id: 'replace-me', documentAccess: undefined })
  const report = run()
  assert.equal(existsSync(join(dir, 'ran')), false)
  assert.doesNotMatch(JSON.stringify(report), /PRIVATE_INPUT/)
  for (const [key, value] of Object.entries(settings)) assert.deepEqual(report[key], value)
  for (const warning of [/broad/, /devAllowedDomains/, /reasoning/, /placeholder/, /dynamic-page/, /build command/])
    assert.match(report.warnings.join(' '), warning)
  manifest({ networkAccess: undefined })
  assert.match(run().warnings.join(' '), /No networkAccess/)
})

test('rejects invalid JSON, malformed declarations and missing files', t => {
  const { manifest, write, run } = fixture(t)
  write('manifest.json', '{"PRIVATE_INPUT": 1,}')
  run(/Invalid UTF-8 or JSON/)
  write('manifest.json', Buffer.from([255]))
  run(/Invalid UTF-8 or JSON/)
  for (const [props, error] of [
    [{ main: 'absent.js' }, /Missing main/], [{ ui: 'absent.html' }, /Missing ui/],
    [{ ui: { popup: 'absent.html' } }, /Missing ui.popup/], [{ ui: [] }, /Expected ui/],
    [{ main: 'dist' }, /regular file/], [{ id: 1 }, /string id/], [{ editorType: 'figma' }, /editorType/],
    [{ networkAccess: { allowedDomains: [] } }, /allowedDomains/],
  ]) {
    manifest(props)
    run(error)
  }
})

test('rejects traversal, absolute paths, URLs and symlinks even for existing files', t => {
  const { dir, manifest, write, run } = fixture(t)
  write('../outside.js', 'PRIVATE_INPUT')
  for (const main of ['../outside.js', join(dir, 'dist/main.js'), '..\\outside.js', 'https://example.org/code.js']) {
    manifest({ main })
    run(/relative local file/)
  }
  symlinkSync('../outside.js', join(dir, 'link.js'))
  symlinkSync('..', join(dir, 'linked'), 'dir')
  for (const ui of ['link.js', 'linked/outside.js']) {
    manifest({ ui })
    run(/symlink/)
  }
  write('../other.json', JSON.stringify(base))
  rmSync(join(dir, 'manifest.json'))
  symlinkSync('../other.json', join(dir, 'manifest.json'))
  run(/symlink/)
})
