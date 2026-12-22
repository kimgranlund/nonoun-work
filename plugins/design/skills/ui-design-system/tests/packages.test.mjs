import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { appendFileSync, chmodSync, cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync } from 'node:fs';
import { realpathSync, rmSync, writeFileSync } from 'node:fs';
import { basename, delimiter, join } from 'node:path';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';

const base = fileURLToPath(new URL('../', import.meta.url));
const repo = join(base, '../../../..');
// A stand-in npm that records its folder and arguments, then ends as the case says. No test here uses the network.
function setup(t, code) {
  const dir = realpathSync(mkdtempSync(join(tmpdir(), 'packages-test-')));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const bin = join(dir, 'bin');
  mkdirSync(bin);
  const log = join(dir, 'npm.log');
  writeFileSync(join(bin, 'npm'), `#!/bin/sh\necho "$PWD $*" >> "${log}"\necho "npm error code ${code}" >&2\nexit 1\n`);
  chmodSync(join(bin, 'npm'), 0o755);
  return { dir, log, env: { ...process.env, PATH: bin + delimiter + process.env.PATH } };
}
const check = (env) =>
  spawnSync(process.execPath, [join(base, 'scripts/check-packages.mjs'), 'fixture'], { env, encoding: 'utf8' });

test('packages npm cannot fetch are a named skip, from a disposable copy without install scripts', (t) => {
  const { env, log } = setup(t, 'ENOTFOUND');
  const r = check(env);
  assert.equal(r.status, 0, r.stderr);
  assert.match(r.stdout, /^skip: npm cannot fetch the packages \(ENOTFOUND\)$/m);
  const [folder, ...args] = readFileSync(log, 'utf8').trim().split(' ');
  assert.ok(args.includes('ci') && args.includes('--ignore-scripts'));
  assert.ok(!folder.startsWith(realpathSync(base)) && !existsSync(folder), folder);
});
test('any other npm error fails', (t) => {
  for (const code of ['EUSAGE', 'EINTEGRITY', 'E404']) {
    const r = check(setup(t, code).env);
    assert.equal(r.status, 1, code);
    assert.doesNotMatch(r.stdout, /^skip/m);
  }
});
const gate = join(repo, 'scripts/check-design.sh');
const companion = join(repo, 'plugins/context/skills/agent-contracts');
const outside = !(existsSync(gate) && existsSync(companion)) && 'not in a checkout of the repository';
test('the gate runs both checks for a change to agent-contracts and prints their skips', { skip: outside }, (t) => {
  const { dir, env } = setup(t, 'ENOTFOUND');
  const root = join(dir, 'repo');
  const skill = join(root, 'plugins/design/skills/ui-design-system');
  // Without tests/, or the gate's own `node --test` row would run this test again.
  cpSync(base, skill, { recursive: true, filter: (p) => !['node_modules', 'tests'].includes(basename(p)) });
  cpSync(companion, join(root, 'plugins/context/skills/agent-contracts'), { recursive: true });
  cpSync(gate, join(root, 'scripts/check-design.sh'));
  const git = (...args) => execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@t', ...args], { cwd: root });
  git('init', '-q');
  git('add', '-A');
  git('commit', '-qm', 'base', '--no-verify');
  appendFileSync(join(root, 'plugins/context/skills/agent-contracts/SKILL.md'), '\n');
  delete env.AGENT_CONTRACTS;
  const r = spawnSync('bash', ['scripts/check-design.sh', '--changed', 'HEAD'], { cwd: root, env, encoding: 'utf8' });
  assert.equal(r.status, 0, r.stdout + r.stderr);
  for (const mode of ['fixture', 'pair'])
    assert.match(
      r.stdout,
      new RegExp(`^skip ui-design-system: node scripts/check-packages.mjs ${mode} \\(\\d+s\\): npm cannot fetch`, 'm'),
    );
});
