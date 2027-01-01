import assert from 'node:assert/strict'
import {execFileSync, spawnSync} from 'node:child_process'
import {mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync} from 'node:fs'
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

// Git hooks can redirect child commands even after chdir.
function isolated(cwd) {
  return {cwd, encoding: 'utf8', env: {
    PATH: process.env.PATH, HOME: cwd, GIT_CONFIG_NOSYSTEM: '1',
    GIT_CONFIG_GLOBAL: '/dev/null', GIT_TEMPLATE_DIR: ''
  }}
}

test('missing lists cannot look like a match', t => {
  const cwd = scratch(t)
  const compare = () => spawnSync('bash', ['-c', example('selection')], isolated(cwd))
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
  const outer = scratch(t)
  execFileSync('git', ['init', '-q'], isolated(outer))
  writeFileSync(join(outer, 'old'), 'sentinel')
  const redirect = {GIT_DIR: join(outer, '.git'), GIT_WORK_TREE: outer,
    GIT_INDEX_FILE: join(outer, 'index')}
  for (const [key, value] of Object.entries(redirect)) {
    const saved = process.env[key]
    t.after(() => {
      if (saved === undefined) delete process.env[key]
      else process.env[key] = saved
    })
    process.env[key] = value
  }
  const git = (...args) => execFileSync('git', ['-c', 'user.name=Example',
    '-c', 'user.email=trial@example.com', ...args], isolated(cwd))
  git('init', '-q')
  writeFileSync(join(cwd, 'old'), 'input')
  writeFileSync(join(cwd, ':price'), 'before')
  git('add', '.')
  git('commit', '-qm', 'start')
  git('mv', 'old', 'new')
  writeFileSync(join(cwd, ':price'), 'after')
  git('commit', '-qam', 'move')
  for (const path of ['old', 'new', 'other', ':price']) {
    const run = spawnSync('bash', ['-ec', example('repeated-work') +
      'needs_run HEAD^ HEAD ' + path + '\necho run'], isolated(cwd))
    assert.equal(run.stdout, path === 'other' ? '' : 'run\n')
  }
  const error = spawnSync('bash', ['-ec', example('repeated-work') +
    'needs_run missing HEAD old\necho run'], isolated(cwd))
  assert.equal(error.stdout, 'run\n')
  assert.deepEqual(readdirSync(outer).sort(), ['.git', 'old'])
  assert.equal(readFileSync(join(outer, 'old'), 'utf8'), 'sentinel')
  assert.equal(execFileSync('git', ['rev-list', '--all'], isolated(outer)), '')
})
