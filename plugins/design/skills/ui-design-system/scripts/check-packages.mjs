#!/usr/bin/env node
import './node-version.mjs';
// The checks that need npm packages, in a disposable copy: nothing is installed in the skill folder.
//   node scripts/check-packages.mjs fixture
//       the token, CSS and action fixture: scripts/fixture-check.cjs, then scripts/inspect.cjs on the example
//   node scripts/check-packages.mjs pair [<agent-contracts skill root>]
//       scripts/exercise-contracts.mjs against a copy of that trusted root (default: $AGENT_CONTRACTS), then once more
//       with one record changed in the copy of this skill, which must fail; then scripts/style-proof.mjs on the sample
//       stylesheet, and once more with its lines moved, which must fail
// Exits 0 when the checks pass, 1 when one fails, and 0 with one line "skip: <why>" when npm is missing or cannot
// fetch the packages. Any other npm error, such as a lockfile that does not match package.json, fails.
import { spawnSync } from 'node:child_process';
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { basename, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const skill = fileURLToPath(new URL('../', import.meta.url));
const UNREACHABLE =
  /\b(?:ENOTFOUND|EAI_AGAIN|ECONNREFUSED|ECONNRESET|ETIMEDOUT|ESOCKETTIMEDOUT|ERR_SOCKET_TIMEOUT|ENETUNREACH|EHOSTUNREACH|ENETDOWN|ENOTCACHED|E401|E403|E407|E429|E5\d\d)\b/;
const [mode, given, ...extra] = process.argv.slice(2);
const companion = given ?? process.env.AGENT_CONTRACTS;
if (!['fixture', 'pair'].includes(mode) || extra.length || (mode === 'fixture' && given)) {
  console.error('Usage: node scripts/check-packages.mjs fixture | pair [<agent-contracts skill root>]');
  process.exit(1);
}
if (mode === 'pair' && !(companion && existsSync(join(companion, 'scripts/cli.mjs')))) {
  console.error(`FAIL pair: no agent-contracts skill at ${companion ?? '(pass its root, or set AGENT_CONTRACTS)'}`);
  process.exit(1);
}

const scratch = mkdtempSync(join(tmpdir(), 'ui-design-system-packages-'));
function copy(from, name) {
  const to = join(scratch, name);
  cpSync(resolve(from), to, { recursive: true, filter: (path) => basename(path) !== 'node_modules' });
  return to;
}
// Returns why the packages cannot be had here, or undefined once they are installed.
function install(cwd) {
  const args = ['ci', '--ignore-scripts', '--prefer-offline', '--no-audit', '--no-fund', '--fetch-retries=1'];
  const r = spawnSync('npm', args, { cwd, encoding: 'utf8', timeout: 180000 });
  if (r.error?.code === 'ENOENT') return 'npm is not installed';
  if (r.error?.code === 'ETIMEDOUT') return 'npm cannot fetch the packages (no answer in 180 s)';
  if (r.status === 0) return undefined;
  const code = r.stderr?.match(/^npm (?:error|ERR!) code (\S+)/m)?.[1] ?? '';
  if (UNREACHABLE.test(code)) return `npm cannot fetch the packages (${code})`;
  throw Error(`npm ci failed in a copy of ${basename(cwd)}\n${r.error?.message ?? r.stderr}`);
}
function run(cwd, ...args) {
  const r = spawnSync(process.execPath, args, { cwd, encoding: 'utf8' });
  return { ok: r.status === 0, output: r.stdout + r.stderr };
}
function must(cwd, ...args) {
  const r = run(cwd, ...args);
  console.log(r.output.trimEnd());
  if (!r.ok) throw Error(args.join(' ') + ' failed');
}

try {
  const own = copy(skill, 'ui-design-system');
  const contracts = mode === 'pair' ? copy(companion, 'agent-contracts') : undefined;
  const missing = install(own) ?? (contracts && install(contracts));
  if (missing) console.log('skip: ' + missing);
  else if (mode === 'fixture') {
    must(own, 'scripts/fixture-check.cjs');
    must(own, 'scripts/style-fixture.mjs');
    must(own, 'scripts/inspect.cjs', 'assets/example/system.json');
  } else {
    must(own, 'scripts/exercise-contracts.mjs', contracts);
    // Negative control: the pair looks up "fix selection", so a record that loses this alias must stop it.
    const file = join(own, 'assets/example/system.json');
    const changed = readFileSync(file, 'utf8').replaceAll(/fix selection/gi, 'mend selection');
    writeFileSync(file, changed);
    const control = run(own, 'scripts/exercise-contracts.mjs', contracts);
    if (control.ok || !/AssertionError/.test(control.output))
      throw Error('the paired check did not refuse a changed record\n' + control.output);
    console.log('PASS: a changed record makes the paired check fail');
    must(own, 'scripts/style-proof.mjs', contracts);
    // Negative control: the registry names lines of the sample, so one line added above them must stop it.
    const sheet = join(own, 'assets/styles/slider.css');
    writeFileSync(sheet, '/* moved */\n' + readFileSync(sheet, 'utf8'));
    const moved = run(own, 'scripts/style-proof.mjs', contracts);
    if (moved.ok || !/Missing or ambiguous CSS/.test(moved.output))
      throw Error('the style check did not refuse a moved rule\n' + moved.output);
    console.log('PASS: a moved rule makes the style check fail');
  }
} catch (error) {
  console.error('FAIL ' + mode + ': ' + error.message);
  process.exitCode = 1;
} finally {
  rmSync(scratch, { recursive: true, force: true });
}
