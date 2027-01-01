import assert from 'node:assert/strict'
import {execFileSync, spawnSync} from 'node:child_process'
import {mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import test from 'node:test'

function example(name) {
  const text = readFileSync(new URL('../references/' + name + '.md', import.meta.url), 'utf8')
  return text.match(/^```sh\n([\s\S]*?)^```/m)[1]
}

function scratch(t) {
  const cwd = mkdtempSync(join(tmpdir(), 'review-'))
  t.after(() => rmSync(cwd, {recursive: true, force: true}))
  return cwd
}

test('missing lists cannot look like a match', t => {
  const cwd = scratch(t)
  const compare = () => spawnSync('bash', ['-c', example('selection')], {cwd, encoding: 'utf8'})
  assert.notEqual(compare().status, 0)
  writeFileSync(join(cwd, 'expected.txt'), 'both\nA\nA\n')
  writeFileSync(join(cwd, 'selected.txt'), 'B\nboth\n')
  const different = compare()
  assert.equal(different.status, 0)
  assert.equal(different.stdout, 'A\n\tB\n')
  writeFileSync(join(cwd, 'selected.txt'), 'A\nboth\n')
  const same = compare()
  assert.equal(same.status, 0)
  assert.equal(same.stdout, '')
})

test('a shell with errexit still starts the suite on changes and diff errors', t => {
  const cwd = scratch(t)
  const git = (...args) => execFileSync('git', ['-c', 'user.name=Example',
    '-c', 'user.email=trial@example.com', ...args], {cwd})
  git('init', '-q')
  writeFileSync(join(cwd, 'old'), 'input')
  git('add', 'old')
  git('commit', '-qm', 'start')
  git('mv', 'old', 'new')
  git('commit', '-qm', 'move')
  for (const path of ['old', 'new', 'other']) {
    const run = spawnSync('bash', ['-ec', example('repeated-work') +
      'needs_run HEAD^ HEAD ' + path + '\necho run'], {cwd, encoding: 'utf8'})
    assert.equal(run.stdout, path === 'other' ? '' : 'run\n')
  }
  const error = spawnSync('bash', ['-ec', example('repeated-work') +
    'needs_run missing HEAD old\necho run'], {cwd, encoding: 'utf8'})
  assert.equal(error.stdout, 'run\n')
})
