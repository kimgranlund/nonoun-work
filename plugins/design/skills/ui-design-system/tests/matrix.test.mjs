import test from 'node:test';
import assert from 'node:assert/strict';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync, readFileSync, appendFileSync, existsSync, symlinkSync } from 'node:fs';
import { generate } from '../scripts/generate.mjs';
import { matrix } from '../scripts/matrix.mjs';
const root = fileURLToPath(new URL('../', import.meta.url));
const json = (p) => JSON.parse(readFileSync(p));
function setup(t, edit = () => {}) {
  const dir = mkdtempSync(join(tmpdir(), 'sheet-plan-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const guide = join(dir, 'guide'),
    out = join(dir, 'out');
  const data = JSON.parse(execFileSync(process.execPath, [join(root, 'scripts/example.mjs')]));
  edit(data.components);
  generate(data, join(root, 'assets/example'), guide);
  return { guide, out, plan: json(join(root, 'assets/conformance/plan.json')) };
}
test('coverage separates examples from composition and preserves unobserved cells', (t) => {
  const { guide, out, plan } = setup(t);
  plan.examples = plan.examples.slice(0, 2);
  const { targets, coverage, unrecorded } = matrix(guide, plan, out);
  assert.equal(targets, 10);
  assert.equal(unrecorded, 8);
  assert.deepEqual(coverage.find((r) => r.subject === 'selection').indirect, ['repair-selection']);
  assert(coverage.find((r) => r.subject === 'repair-selection').needsOrchestration);
  assert(coverage.find((r) => r.subject === 'result').needsExample);
  const cells = json(join(out, 'guide.json')).targets;
  assert.equal(cells.filter((c) => c.implementation === 'unknown').length, 8);
  assert.equal(cells.find((c) => c.surface === 'app' && c.variant === 'compact').implementation, 'absent');
  const release = join(out, 'release.json');
  appendFileSync(join(guide, 'component-repair.html'), ' ');
  matrix(guide, plan, out + '2');
  assert.notDeepEqual(json(release), json(join(out + '2', 'release.json')));
});
test('reject unknown links, unused or duplicate observations, missing variants and changed records before writing', (t) => {
  const { guide, out, plan } = setup(t);
  for (const [edit, diagnostic] of [
    [(x) => (x.examples[0].illustrates = 'missing'), /endpoint/],
    [(x) => x.adoption.push(x.adoption[0]), /duplicate adoption/],
    [(x) => (x.adoption[0].surface = 'missing'), /Unknown/],
    [(x) => (x.variants.repair = []), /Invalid variants/],
    [(x) => x.surfaces.push(x.surfaces[0]), /Duplicate target/],
  ]) {
    const p = structuredClone(plan);
    edit(p);
    assert.throws(() => matrix(guide, p, out), diagnostic);
  }
  appendFileSync(join(guide, 'component-repair.json'), ' ');
  assert.throws(() => matrix(guide, plan, out), /Record drift/);
  assert(!existsSync(out));
});

test('a composite with its own example still needs explicit children', (t) => {
  const { guide, out, plan } = setup(
    t,
    (items) => delete items.find((c) => c.id === 'repair-selection').children,
  );
  const parent = matrix(guide, plan, out).coverage.find((c) => c.subject === 'repair-selection');
  assert(parent.direct && parent.needsOrchestration);
});

test('both checkers execute when invoked through a symlink', (t) => {
  const { guide, out } = setup(t);
  for (const name of ['matrix', 'probe']) {
    const link = out + '-' + name + '.mjs';
    try {
      symlinkSync(join(root, 'scripts', name + '.mjs'), link, 'file');
    } catch (err) {
      if (err.code === 'EPERM') return t.skip('symlinks unavailable');
      throw err;
    }
    const missing = spawnSync(process.execPath, [link], { encoding: 'utf8' });
    assert.equal(missing.status, 1);
    assert.match(missing.stderr, /Usage:/);
    if (name === 'matrix') {
      const result = execFileSync(process.execPath, [
        link,
        guide,
        join(root, 'assets/conformance/plan.json'),
        out,
      ]);
      assert.equal(JSON.parse(result).targets, 10);
    }
  }
});
