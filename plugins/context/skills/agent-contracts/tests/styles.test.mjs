import assert from 'node:assert/strict';
import { test } from 'node:test';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { challenge } from '../scripts/conformance.mjs';
import { read } from '../scripts/contracts.mjs';
import { projectStyles, checkStyles, lookupStyles } from '../scripts/styles.mjs';

const path = new URL('../assets/styles/source.json', import.meta.url);
const fixture = read(path);
const registry = read(new URL('../assets/styles/registry.json', import.meta.url));
const lookup = (query) => lookupStyles(registry, path, query);
const context = 'guide.light.hover';

function setup(t) {
  const dir = mkdtempSync(join(tmpdir(), 'style-test-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const source = join(dir, 'source.json');
  return (data) => {
    writeFileSync(source, JSON.stringify(data));
    return source;
  };
}

test('derive both directions and distinguish a match from a winner', () => {
  assert.deepEqual(projectStyles(path), registry);
  assert.equal(checkStyles(registry, path).state, 'current');
  const consumer = 'slider.thumb';
  assert.equal(lookup({ consumer }).state, 'ambiguous');
  assert.equal(lookup({ consumer, context: 'missing' }).state, 'unknown');
  assert.throws(() => lookup({ consumer, mode: 'ignored' }), /INVALID_QUERY/);
  const { rows, state } = lookup({ consumer, context });
  assert.equal(state, 'resolved');
  const [winner, loser] = rows;
  assert.equal(loser.matched, true);
  assert.equal(loser.effective, false);
  assert.equal(loser.computed, null);
  assert.equal(winner.effective, true);
  assert.equal(winner.verified, true);
  assert.equal(winner.shipped, false);
  assert.deepEqual(lookup({ context, selector: '.slider:hover .thumb' }).rows, [winner]);
  assert.equal(winner.declaration, 'thumb.hover');
  assert.equal(winner.token, '--slider-hover-face');
  const uses = lookup({ token: winner.token });
  assert.equal(uses.state, 'resolved');
  assert.deepEqual(uses.rows.map((x) => [x.consumer, x.shipped]), [[consumer, false], [consumer, true]]);
  assert.doesNotMatch(JSON.stringify(uses), /probe-18|review-32|release-42|slider\.css/);
});

test('reject stale, forged and incomplete projections', (t) => {
  const source = setup(t)(fixture);
  // Identical parsed JSON with different bytes must still invalidate the snapshot.
  assert.notEqual(readFileSync(path, 'utf8'), readFileSync(source, 'utf8'));
  assert.throws(() => lookupStyles(registry, source, { context }), { code: 'STALE_REGISTRY' });
  challenge(registry, (r) => checkStyles(r, path), [
    { name: 'old revision', edit: (r) => r.revision += '-old', expect: /STALE_REGISTRY/ },
    { name: 'simulation', edit: (r) => r.bindings[0].shipped = true, expect: /GUIDE_ONLY_SHIPPED/ },
    { name: 'wrong token', edit: (r) => r.bindings[0].token = '--slider-face', expect: /PROJECTION_DRIFT/ },
    { name: 'lost consumer', edit: (r) => r.bindings.pop(), expect: /PROJECTION_DRIFT/ },
    { name: 'private receipt', edit: (r) => r.bindings[0].evidence = 'private', expect: /PROJECTION_DRIFT/ },
  ]);
});

test('reject inconsistent producer data before generating fresh pins', (t) => {
  const write = setup(t);
  challenge(fixture, (s) => projectStyles(write(s)), [
    { name: 'guide delivery', edit: (s) => s.targets[0].delivery = 'guide', expect: /GUIDE_ONLY_SHIPPED/ },
    { name: 'simulation', edit: (s) => s.targets[1].implementation = 'simulation', expect: /UNSUPPORTED_SHIPMENT/ },
    { name: 'missing token', edit: (s) => s.tokens.pop(), expect: /UNKNOWN_TOKEN/ },
    { name: 'unknown rule', edit: (s) => s.targets[0].candidates.push('missing'), expect: /UNKNOWN_DECLARATION/ },
    { name: 'no match', edit: (s) => s.targets[0].trace.matched.shift(), expect: /UNMATCHED_WINNER/ },
    { name: 'no probe', edit: (s) => delete s.targets[0].trace.computed, expect: /NO_COMPUTED_VALUE/ },
    { name: 'duplicate context', edit: (s) => s.targets[1].context = context, expect: /DUPLICATE_CONTEXT/ },
  ]);
});

test('missing observations stay unknown and exceptions expire on one binding', (t) => {
  const write = setup(t), data = structuredClone(fixture);
  const trace = data.targets[0].trace;
  delete data.targets[0].trace;
  const row = projectStyles(write(data)).bindings[0];
  assert.deepEqual([row.matched, row.effective, row.computed], [null, null, null]);
  data.targets[0].trace = trace;
  delete trace.verification;
  trace.exception = {
    status: 'accepted-exception', evidence: 'comparison-2', reason: 'Temporary theme mismatch',
    owner: 'controls', decision: 'decision-5', reviewBy: '2026-11-01',
  };
  const p = write(data);
  const { bindings } = projectStyles(p, '2026-11-01');
  assert.deepEqual(bindings.map((x) => x.exception), [true, false, false, false]);
  assert.equal(bindings[0].verified, false);
  assert.throws(() => projectStyles(p, '2026-11-02'), /EXPIRED_EXCEPTION/);
  delete trace.exception.owner;
  assert.throws(() => projectStyles(write(data), '2026-11-01'), /INVALID_EXCEPTION/);
});
