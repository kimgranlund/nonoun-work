// Optional paired test. Pass an explicitly trusted agent-contracts skill root.
// Never get an executable or module path from the inventory being tested.
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { generate } from './generate.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));
assert.equal(process.argv.length, 3, 'Usage: node scripts/exercise-contracts.mjs TRUSTED_SKILL_ROOT');
const cli = resolve(process.argv[2], 'scripts/cli.mjs');
function reader(code, ...args) {
  const r = spawnSync(process.execPath, [cli, ...args], { encoding: 'utf8' });
  assert.equal(r.status, code, r.error?.message || r.stderr || r.stdout);
  return JSON.parse(r.stdout || r.stderr);
}
const scratch = mkdtempSync(join(tmpdir(), 'component-contracts-'));
try {
  const data = JSON.parse(execFileSync(process.execPath, [join(root, 'scripts/example.mjs')]));
  const guide = join(scratch, 'guide'),
    bundle = join(scratch, 'bundle');
  const manifest = generate(data, join(root, 'assets/example'), guide);
  const catalog = join(guide, manifest.contracts);
  assert.equal(reader(0, 'build', catalog, bundle).items, data.components.length);
  assert.equal(reader(0, 'check', catalog, bundle).state, 'current');
  const result = reader(0, 'resolve', bundle, 'fix selection');
  assert.equal(result.record.id, 'repair-selection');
  assert.equal(result.record.reference.delivery, 'simulation');
  assert.equal(result.record.reference.stage, 'proposed');
  assert.deepEqual(
    result.classification.map((c) => c.id),
    ['family.workflows', 'type.form'],
  );
  assert.deepEqual(
    result.record.links.map((l) => l.to),
    ['selection', 'repair', 'result'],
  );
  assert.equal(reader(2, 'plan', bundle, 'id:repair', 'absent-host', 'absent-args').state, 'non-action');
  assert.equal(reader(2, 'resolve', bundle, 'unlisted').state, 'unknown');
  const target = join(guide, result.record.reference.file);
  writeFileSync(target, readFileSync(target, 'utf8') + ' ');
  assert.match(reader(1, 'check', catalog, bundle).error, /Reference drift/);
  console.log(
    'PASS: paired build, check, alias, taxonomy, composition, simulation, non-action, unknown and drift',
  );
} finally {
  rmSync(scratch, { recursive: true, force: true });
}
