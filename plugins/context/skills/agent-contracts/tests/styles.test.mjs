import assert from 'node:assert/strict';
import { test } from 'node:test';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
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

test('reject malformed producer records', (t) => {
  const write = setup(t);
  const bad = (name, edit, expect = /INVALID_SOURCE/) => ({ name, edit, expect });
  const target = (key, value) => (s) => s.targets[0][key] = value;
  const trace = (key, value) => (s) => s.targets[0].trace[key] = value;
  challenge(fixture, (s) => projectStyles(write(s)), [
    bad('other format', (s) => s.format = 2),
    bad('extra field', (s) => s.note = 'x'),
    bad('missing field', (s) => delete s.targets[0].environment),
    bad('no declarations', (s) => { s.declarations = []; s.targets[0].candidates = []; }),
    bad('no targets', (s) => s.targets = []),
    bad('repeated target', (s) => s.targets.push(s.targets[0])),
    bad('token name', (s) => s.tokens[0].id = 'slider-face'),
    bad('token name with a tail', (s) => s.tokens[0].id = '--slider-face)'),
    bad('surface', target('surface', 'demo')),
    bad('no candidates', target('candidates', [])),
    bad('repeated declaration', (s) => s.declarations.push({ ...s.declarations[0], source: 'other.css:1' }), /DUPLICATE_ID/),
    bad('repeated token', (s) => s.tokens.push({ ...s.tokens[0], source: 'other.css:1' }), /DUPLICATE_ID/),
    bad('complex value', (s) => s.declarations[0].value = 'calc(1px + 2px)', /UNSUPPORTED_VALUE/),
    bad('fallback', (s) => s.declarations[0].value = 'var(--slider-face, red)', /UNSUPPORTED_VALUE/),
    bad('text before var()', (s) => s.declarations[0].value = 'x var(--slider-face)', /UNSUPPORTED_VALUE/),
    bad('text after var()', (s) => s.declarations[0].value = 'var(--slider-face) x', /UNSUPPORTED_VALUE/),
    bad('two properties', (s) => s.declarations[1].property = 'color', /MIXED_PROPERTIES/),
    bad('match outside the candidates', (s) => s.targets[0].candidates.pop(), /UNKNOWN_MATCH/),
    bad('computed without a winner', (s) => delete s.targets[0].trace.winner, /NO_WINNER/),
    bad('empty evidence', trace('evidence', '')),
  ]);
});

test('an empty token list and an observation with no match are valid', (t) => {
  const data = structuredClone(fixture);
  data.tokens = [];
  for (const item of data.declarations) item.value = '#245cb0';
  data.targets[0].trace = { evidence: 'probe-19', matched: [] };
  const [row] = projectStyles(setup(t)(data)).bindings;
  assert.deepEqual([row.token, row.matched, row.effective, row.computed], [null, false, null, null]);
});

test('a winner with no recorded value reports null', (t) => {
  const data = structuredClone(fixture);
  delete data.targets[0].trace.computed;
  delete data.targets[0].trace.verification;
  const [row] = projectStyles(setup(t)(data)).bindings;
  assert.deepEqual([row.effective, row.computed, row.verified], [true, null, false]);
});

test('shipment needs an approved design and an observed winner', (t) => {
  const write = setup(t);
  challenge(fixture, (s) => projectStyles(write(s)), [
    { name: 'design', edit: (s) => s.targets[1].design = 'proposed', expect: /UNSUPPORTED_SHIPMENT/ },
    { name: 'no trace', edit: (s) => delete s.targets[1].trace, expect: /UNSUPPORTED_SHIPMENT/ },
    {
      name: 'no winner', expect: /UNSUPPORTED_SHIPMENT/,
      edit: (s) => { for (const key of ['winner', 'computed', 'verification']) delete s.targets[1].trace[key]; },
    },
  ]);
});

test('an exception needs every part', (t) => {
  const write = setup(t), data = structuredClone(fixture);
  const { trace } = data.targets[0];
  delete trace.verification;
  trace.exception = {
    status: 'accepted-exception', evidence: 'comparison-2', reason: 'Temporary theme mismatch',
    owner: 'controls', decision: 'decision-5', reviewBy: '2026-11-01',
  };
  const project = (s) => projectStyles(write(s), '2026-10-01');
  assert.equal(project(data).bindings[0].exception, true);
  const drop = (key) => ({ name: key, edit: (s) => delete s.targets[0].trace.exception[key], expect: /INVALID_EXCEPTION/ });
  challenge(data, project, [
    ...['evidence', 'owner', 'reason', 'decision', 'reviewBy'].map(drop),
    { name: 'status', edit: (s) => s.targets[0].trace.exception.status = 'pass', expect: /INVALID_EXCEPTION/ },
    { name: 'date', edit: (s) => s.targets[0].trace.exception.reviewBy = '2026-11-31', expect: /INVALID_EXCEPTION/ },
    { name: 'verified too', edit: (s) => s.targets[0].trace.verification = 'review-32', expect: /INVALID_EXCEPTION/ },
    {
      name: 'no winner', expect: /INVALID_EXCEPTION/,
      edit: (s) => { for (const key of ['winner', 'computed']) delete s.targets[0].trace[key]; },
    },
  ]);
  assert.throws(() => projectStyles(write(data), 'soon'), /EXPIRED_EXCEPTION/);
  assert.throws(() => projectStyles(write(data), '2026-02-30'), /EXPIRED_EXCEPTION/);
});

test('refuse a query or registry of the wrong shape', () => {
  for (const query of [undefined, null, 'slider', [], {}, { consumer: '' }, { consumer: ' ' }, { consumer: 5 }])
    assert.throws(() => lookup(query), { code: 'INVALID_QUERY' }, JSON.stringify(query));
  assert.throws(() => checkStyles(null, path), { code: 'STALE_REGISTRY' });
  for (const bindings of [undefined, 5, [null]])
    assert.throws(() => checkStyles({ ...registry, bindings }, path), { code: 'PROJECTION_DRIFT' });
});

test('the command prints JSON and exits 0, 1 or 2', () => {
  const file = (name) => fileURLToPath(new URL('../' + name, import.meta.url));
  const source = file('assets/styles/source.json'), saved = file('assets/styles/registry.json');
  const run = (...args) => {
    const { status, stdout, stderr } = spawnSync(process.execPath, [file('scripts/styles.mjs'), ...args], { encoding: 'utf8' });
    return [status, JSON.parse(status === 1 ? stderr : stdout)];
  };
  assert.deepEqual(run(source, '--build'), [0, registry]);
  assert.deepEqual(run(source, saved), [0, { state: 'current', revision: 'sample-42', bindings: 4 }]);
  assert.equal(run(source, saved, JSON.stringify({ context }))[0], 0);
  assert.deepEqual(run(source, saved, '{"consumer":"slider.thumb"}').map((x) => x.state ?? x), [2, 'ambiguous']);
  assert.deepEqual(run(source, saved, '{"context":"missing"}'), [2, { state: 'unknown', rows: [] }]);
  for (const args of [[], [source], [source, '--build', ''], [source, saved, '{}', 'extra']]) {
    const [status, { state, error }] = run(...args);
    assert.deepEqual([status, state], [1, 'invalid']);
    assert.match(error, /USAGE/);
  }
  assert.equal(run(source, saved, 'not json')[0], 1);
});
