// CLI controls on throwaway builds. No browser, network or third-party packages.
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { mkdirSync, mkdtempSync, readFileSync, renameSync, rmSync, symlinkSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { test } from 'node:test'
import { runInNewContext } from 'node:vm'
import { fileURLToPath } from 'node:url'
import { inspectBuild } from './inspect-build.mjs'

const cli = fileURLToPath(new URL('./inspect-build.mjs', import.meta.url))
const minimal = { name: 'Fixture', version: '0.1.65535.0', manifest_version: 3 }

function fixture(t, manifest = minimal) {
  const dir = mkdtempSync(join(tmpdir(), 'extension-build-'))
  t.after(() => rmSync(dir, { recursive: true, force: true }))
  function write(path, bytes = 'fixture') {
    mkdirSync(dirname(join(dir, path)), { recursive: true })
    writeFileSync(join(dir, path), bytes)
  }
  write('manifest.json', JSON.stringify(manifest))
  return { dir, write }
}

function run(dir, expectedError, script = cli) {
  const { status, stdout, stderr } = spawnSync(process.execPath, [script, dir], { encoding: 'utf8' })
  if (expectedError) {
    assert.equal(status, 1, stdout)
    assert.equal(stdout, '')
    assert.doesNotMatch(stderr, /PRIVATE_INPUT/)
    assert.match(JSON.parse(stderr).error, expectedError)
  } else {
    assert.equal(status, 0, stderr)
    assert.equal(stderr, '')
    return JSON.parse(stdout)
  }
}

test('reports declared access separately and flags review items without blocking the build', t => {
  const access = {
    permissions: ['activeTab'], optional_permissions: ['downloads'],
    host_permissions: ['http://localhost/*'], optional_host_permissions: ['<all_urls>'],
  }
  const matches = ['https://example.org/*']
  const { dir, write } = fixture(t, {
    ...minimal, ...access, background: { service_worker: 'worker.js' }, icons: { 16: 'icons/a.png' },
    action: { default_popup: './popup.html?source=action', default_icon: 'icons/a.png' },
    content_scripts: [{ js: ['main.js'], css: ['page.css'], matches }],
    web_accessible_resources: [{ resources: ['/icons/*', 'main.js'], matches }],
  })
  for (const path of ['worker.js', 'icons/a.png', 'popup.html', 'main.js', 'page.css', 'main.js.map']) write(path)
  const report = run(dir)
  for (const [key, value] of Object.entries({ ...minimal, ...access, content_script_matches: matches, fileCount: 7 }))
    assert.deepEqual(report[key], value)
  for (const warning of ['broad host', 'loopback', 'source maps', 'wildcard']) assert.match(report.warnings.join(' '), new RegExp(warning))
  assert.match(report.limits, /unverified/)
})

test('the CLI still inspects a build through a symlinked skill installation', t => {
  const install = fixture(t), build = fixture(t)
  const link = join(install.dir, 'inspect-build.mjs')
  symlinkSync(cli, link)
  assert.deepEqual(run(build.dir, null, link), inspectBuild(build.dir))
})

test('digest ignores build location and creation order but detects both binary edits and renames', t => {
  const a = fixture(t), b = fixture(t)
  a.write('nested/a', Buffer.from([0xff]))
  a.write('b')
  b.write('b')
  b.write('nested/a', Buffer.from([0xff]))
  const original = run(a.dir)
  assert.match(original.treeSha256, /^[a-f0-9]{64}$/)
  assert.deepEqual(original, inspectBuild(a.dir))
  assert.deepEqual(original, run(b.dir))
  a.write('nested/a', Buffer.from([0xfe]))
  assert.notEqual(run(a.dir).treeSha256, original.treeSha256)
  renameSync(join(b.dir, 'b'), join(b.dir, 'c'))
  assert.notEqual(run(b.dir).treeSha256, original.treeSha256)
})

test('requires a valid MV3 manifest at the root and keeps parse errors private', t => {
  const { dir, write } = fixture(t)
  renameSync(join(dir, 'manifest.json'), join(dir, 'nested.json'))
  write('dist/manifest.json', JSON.stringify(minimal))
  run(dir, /build root/)
  write('manifest.json', '{"a":"PRIVATE_INPUT" INVALID}')
  run(dir, /Invalid manifest/)
  assert.throws(() => inspectBuild(dir), { message: 'Invalid manifest.json' })
  for (const [key, value] of [['manifest_version', 2], ['name', ' '], ['permissions', 'tabs']]) {
    write('manifest.json', JSON.stringify({ ...minimal, [key]: value }))
    run(dir, /manifest_version|name|array/)
  }
  for (const version of ['0.0', '01', '65536', '1.2.3.4.5', '1-beta', 1]) {
    write('manifest.json', JSON.stringify({ ...minimal, version }))
    run(dir, /Invalid Chrome extension version/)
  }
})

for (const [key, field] of Object.entries({
  background: { service_worker: 'missing' }, action: { default_icon: { 32: 'missing' } },
  icons: { 128: 'missing' }, options_ui: { page: 'missing' }, side_panel: { default_path: 'missing' },
  content_scripts: [{ css: ['missing'], matches: ['<all_urls>'] }],
  declarative_net_request: { rule_resources: [{ path: 'missing' }] },
  web_accessible_resources: [{ resources: ['missing'] }],
})) test(`rejects missing ${key} assets`, t => {
  run(fixture(t, { ...minimal, [key]: field }).dir, /Missing local file/)
})

test('rejects escapes, remote URLs and symlinks even when the target exists', t => {
  const { dir, write } = fixture(t)
  for (const value of ['../manifest.json', '%2e%2e/manifest.json', '..\\manifest.json', 'https://example.org/', '//example.org/']) {
    write('manifest.json', JSON.stringify({ ...minimal, action: { default_popup: value } }))
    run(dir, /escaping local path/)
  }
  write('manifest.json', JSON.stringify(minimal))
  symlinkSync('manifest.json', join(dir, 'link'))
  run(dir, /Symlink/)
})

for (const file of ['.env', '.env.local', '.git/config', 'signing.pem', 'private.key', 'renamed.txt'])
  test(`rejects sensitive files at any depth: ${file}`, t => {
    const { dir, write } = fixture(t)
    write('nested/' + file, file === 'renamed.txt' ? '-----BEGIN RSA PRIVATE KEY-----\nPRIVATE_INPUT' : 'PRIVATE_INPUT')
    run(dir, /credentials|private key/)
  })

test('names OS metadata that makes a working tree differ from the ZIP', t => {
  const { dir, write } = fixture(t)
  const original = inspectBuild(dir)
  assert.deepEqual(original.warnings, [])
  write('icons/.DS_Store')
  const changed = inspectBuild(dir)
  assert.notEqual(changed.treeSha256, original.treeSha256)
  assert.match(changed.warnings.join(' '), /icons\/\.DS_Store/)
})

test('Word Count recipe checks its copied build and counts only after invocation', async t => {
  const guide = readFileSync(new URL('../references/architecture.md', import.meta.url), 'utf8')
  const blocks = [...guide.split('## Word Count')[1]?.matchAll(/```bash\n([\s\S]*?)```/g) ?? []]
  assert.equal(blocks.length, 2, 'expected build and permission check in the guide')
  const scratch = mkdtempSync(join(tmpdir(), 'word count-'))
  t.after(() => rmSync(scratch, { recursive: true, force: true }))
  const shell = (index, env = {}) => spawnSync('bash', ['-ec', blocks[index][1]], {
    cwd: new URL('../', import.meta.url), encoding: 'utf8', timeout: 10000,
    env: { ...process.env, TMPDIR: scratch, ...env },
  })
  const made = shell(0)
  assert.equal(made.status, 0, made.stderr)
  const dir = made.stdout.trim()
  assert.equal(dirname(dir), scratch)
  const check = () => shell(1, { BUILD: dir })
  const good = check()
  assert.equal(good.status, 0, good.stderr)
  const path = join(dir, 'manifest.json')
  const manifest = JSON.parse(readFileSync(path))
  assert.equal(manifest.name, 'Word Count')
  for (const extra of [{ permissions: [...manifest.permissions, 'history'] },
    { optional_permissions: ['tabs'] }, { host_permissions: ['<all_urls>'] },
    { optional_host_permissions: ['https://example.org/*'] },
    { content_scripts: [{ matches: ['<all_urls>'], js: ['popup.js'] }] }]) {
    writeFileSync(path, JSON.stringify({ ...manifest, ...extra }))
    const bad = check()
    assert.equal(bad.status, 1)
    assert.match(bad.stderr, /AssertionError/)
  }
  writeFileSync(path, JSON.stringify(manifest))

  const popup = readFileSync(join(dir, 'popup.js'), 'utf8')
  for (const [innerText, expected] of [['one  two\nthree', '3 words'], ['solo', '1 word'],
    [' \t', '0 words'], [null, 'Couldn’t read this page']]) {
    const output = {}
    const chrome = {
      tabs: { query: async options => options.active && options.currentWindow ? [{ id: 42 }] : [] },
      scripting: { executeScript: async ({ target, func }) => {
        assert.equal(JSON.stringify(target), '{"tabId":42}')
        if (innerText === null) throw new Error('restricted')
        return [{ result: runInNewContext('(' + func + ')()', { document: { body: { innerText } } }) }]
      } },
    }
    await runInNewContext(popup, { chrome, document: { querySelector: s => s === 'output' && output } })
    assert.ok(output.textContent.startsWith(expected), output.textContent)
  }
})
