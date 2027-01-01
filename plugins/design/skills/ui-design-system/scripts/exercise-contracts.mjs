import './node-version.mjs';
// Optional paired test. Pass an explicitly trusted agent-contracts skill root.
// Never get an executable or module path from the inventory being tested.
import { matrix } from './matrix.mjs';
import { createHash } from 'node:crypto';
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
  const exchange = join(scratch, 'exchange');
  const json = (file) => JSON.parse(readFileSync(file));
  const save = (file, data) => writeFileSync(file, JSON.stringify(data));
  matrix(guide, json(join(root, 'assets/conformance/plan.json')), exchange);
  const release = join(exchange, 'release.json'),
    evidence = join(scratch, 'report.json');
  function check(code, ...args) {
    const r = spawnSync(
      process.execPath,
      [resolve(process.argv[2], 'scripts/conformance.mjs'), release, ...args],
      { encoding: 'utf8' },
    );
    assert.equal(r.status, code, r.stderr || r.stdout);
    return JSON.parse(r.stdout || r.stderr);
  }
  assert.equal(check(0).targets.length, 10);
  const report = check(0, '--template');
  save(evidence, report);
  assert.equal(check(2, evidence).counts.unknown, 70);
  const row = report.assessments.find(
    (x) => x.subject === 'repair' && x.surface === 'fixture' && x.variant === 'regular',
  );
  row.checks.rendered = { status: 'pass', evidence: 'example capture' };
  save(evidence, report);
  assert.equal(check(2, evidence).counts.unknown, 69);
  row.checks.published = { status: 'pass', evidence: 'guide screenshot' };
  save(evidence, report);
  assert.match(check(1, evidence).error, /cannot claim product release/);
  const file = join(exchange, 'sheets.json'),
    sheets = json(file);
  function replaceSheet(data) {
    save(file, data);
    const index = json(release);
    index.artifacts.find((x) => x.id === 'sheets').sha256 = createHash('sha256')
      .update(readFileSync(file))
      .digest('hex');
    save(release, index);
  }
  replaceSheet({ ...sheets, provides: [] });
  assert.match(check(1).error, /lacks sheet-coverage/);
  replaceSheet({ ...sheets, annotation: 'updated' });
  assert.equal(check(0).state, 'current');
  assert.match(check(1, evidence).error, /Stale release evidence/);
  console.log(
    'PASS: adoption matrix, 70 pending checks, scoped evidence, false publication, capability and stale report',
  );
  const target = join(guide, result.record.reference.file);
  writeFileSync(target, readFileSync(target, 'utf8') + ' ');
  assert.match(reader(1, 'check', catalog, bundle).error, /Reference drift/);
  console.log(
    'PASS: paired build, check, alias, taxonomy, composition, simulation, non-action, unknown and drift',
  );
} finally {
  rmSync(scratch, { recursive: true, force: true });
}
