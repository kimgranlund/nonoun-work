import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { inspectRelease, blankReport, assess, sha256, challenge } from '../scripts/conformance.mjs';
import { read } from '../scripts/contracts.mjs';

const path = (name) => fileURLToPath(new URL('../assets/conformance/' + name + '.json', import.meta.url));
const original = inspectRelease(path('release'));
const evidence = () => read(path('report'));
test('release graph: independently re-pin malformed packages before validation', (t) => {
  const dir = mkdtempSync(join(tmpdir(), 'release-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const fixture = { guide: read(path('guide')), symbols: read(path('symbols')) };
  const release = join(dir, 'release.json');
  function check(data) {
    const index = read(path('release'));
    for (const entry of index.artifacts) {
      const bytes = JSON.stringify(data[entry.id]);
      writeFileSync(join(dir, entry.file), bytes);
      entry.sha256 = sha256(bytes);
    }
    writeFileSync(release, JSON.stringify(index));
    const snapshot = inspectRelease(release);
    // An adapter must also verify that the advertised feature is actually usable.
    const symbols = snapshot.items.get('symbols');
    if (symbols.provides.includes('small-master')) {
      assert(symbols.drawings?.length, 'Missing drawings');
      for (const drawing of symbols.drawings)
        assert(Number.isFinite(drawing.size) && drawing.size > 0, 'Invalid master size');
    }
    return snapshot;
  }
  const legacy = structuredClone(fixture);
  legacy.guide.requires[0].capabilities = [];
  legacy.symbols.provides = [];
  delete legacy.symbols.drawings;
  assert.doesNotThrow(() => check(legacy));
  challenge(fixture, check, [
    { name: 'false feature claim', edit: (x) => delete x.symbols.drawings, expect: /Missing drawings/ },
    {
      name: 'negative geometry',
      edit: (x) => (x.symbols.drawings[0].size = -25),
      expect: /Invalid master size/,
    },
    { name: 'invalid type', edit: (x) => (x.symbols.drawings[0].size = '16'), expect: /Invalid master size/ },
    {
      name: 'same version, older feature set',
      edit: (x) => (x.symbols.provides = []),
      expect: /lacks small-master/,
    },
    { name: 'version', edit: (x) => (x.symbols.version = 3), expect: /Version mismatch/ },
    { name: 'private', edit: (x) => (x.symbols.audience = 'internal'), expect: /Private artifact/ },
    { name: 'unknown', edit: (x) => (x.guide.requires[0].id = 'absent'), expect: /missing dependency/ },
    {
      name: 'cycle',
      edit: (x) => x.symbols.requires.push({ id: 'guide', version: 1, capabilities: [] }),
      expect: /cycle/,
    },
    { name: 'not indexed', edit: (x) => (x.guide.requires = []), expect: /Unreachable/ },
    {
      name: 'duplicate target',
      edit: (x) => x.guide.targets.push({ ...x.guide.targets[0], implementation: 'absent' }),
      expect: /Duplicate/,
    },
  ]);
  const fresh = check(fixture);
  assert.throws(() => assess(fresh, evidence()), /Stale/);
  writeFileSync(join(dir, 'symbols.json'), '{}');
  assert.throws(() => inspectRelease(release), /drift/);
});
test('evidence is scoped to the release and all expected targets', () => {
  assert.equal(assess(original, evidence()).state, 'pass');
  const check = (x) => assess(original, x);
  challenge(evidence(), check, [
    { name: 'wrong revision', edit: (x) => (x.revision = 'old'), expect: /Stale/ },
    { name: 'wrong variant', edit: (x) => (x.assessments[0].variant = 'other'), expect: /Unexpected/ },
    {
      name: 'omitted dimension',
      edit: (x) => delete x.assessments[0].checks.accessible,
      expect: /accessible/,
    },
    {
      name: 'no proof',
      edit: (x) => delete x.assessments[0].checks.rendered.evidence,
      expect: /needs evidence/,
    },
    {
      name: 'false pass',
      edit: (x) => (x.assessments[0].checks.rendered = { status: 'unknown', reason: 'pending' }),
      expect: /contradicts/,
    },
  ]);
  for (const implementation of ['simulation', 'absent', 'unknown']) {
    const r = structuredClone(original);
    [...r.targets.values()][0].implementation = implementation;
    assert.throws(() => assess(r, evidence()), /product release/);
  }
  const target = structuredClone(original);
  target.targets.set('missing', {});
  assert.throws(() => assess(target, evidence()), /Missing assessment/);
});
test('unknown, failure, non-applicability and time-bound exceptions remain distinct', () => {
  const report = evidence(),
    c = report.assessments[0].checks;
  c.accessible = {
    status: 'accepted-exception',
    owner: 'access team',
    evidence: 'capture-1',
    reason: 'contrast',
    decision: 'record-1',
    reviewBy: '2030-01-01',
  };
  assert.equal(assess(original, report, '2029-12-01').state, 'accepted-exception');
  assert.throws(() => assess(original, report, '2030-01-02'), /expired/);
  delete c.accessible.decision;
  assert.throws(() => assess(original, report, '2029-12-01'), /decision/);
  c.accessible = { status: 'not-applicable', reason: 'data only' };
  c.verified = { status: 'unknown', reason: 'pending' };
  assert.equal(assess(original, report).state, 'unknown');
  c.resolved = { status: 'fail', reason: 'missing alias', evidence: 'log-5' };
  assert.equal(assess(original, report).state, 'fail');
});
test('the mutation runner rejects a surviving fault or the wrong diagnostic', () => {
  const m = [{ name: 'example', edit: (x) => (x.valid = false), expect: /expected/ }];
  assert.throws(() => challenge({ valid: true }, () => {}, m), /survived/);
  assert.throws(
    () =>
      challenge(
        { valid: true },
        (x) => {
          if (!x.valid) throw Error('unrelated');
        },
        m,
      ),
    /wrong reason/,
  );
});

test('blank reports make no claims and malformed clocks and runner errors fail closed', () => {
  const report = blankReport(original);
  assert.equal(assess(original, report).counts.unknown, 7 * original.targets.size);
  for (const date of ['', '2026-02-29', null])
    assert.throws(() => assess(original, report, date), /Invalid UTC day/);
  assert.throws(
    () =>
      challenge({ ok: true }, (x) => x.ok, [{ name: 'bad', edit: (x) => (x.ok = false), expect: /failure/ }]),
    /must throw/,
  );
});

test('the checked objects and hashes come from the same file reads', async () => {
  const { default: fs } = await import('node:fs');
  const { syncBuiltinESMExports } = await import('node:module');
  const readFile = fs.readFileSync;
  const seen = new Set();
  try {
    fs.readFileSync = function (file, ...args) {
      assert(!seen.has(file), 'Re-read ' + file);
      seen.add(file);
      return readFile(file, ...args);
    };
    syncBuiltinESMExports();
    assert.equal(inspectRelease(path('release')).releaseSha256, original.releaseSha256);
    assert.equal(seen.size, 3);
  } finally {
    fs.readFileSync = readFile;
    syncBuiltinESMExports();
  }
});

test('verification cannot opt out of an applicable target', () => {
  const report = evidence(),
    row = report.assessments[0];
  const na = { status: 'not-applicable', reason: 'host has no such feature' };
  row.checks.verified = na;
  assert.throws(() => assess(original, report), /verification scope/);
  for (const dim in row.checks) row.checks[dim] = na;
  const result = assess(original, report);
  assert.equal(result.state, 'not-applicable');
  assert.equal(result.excluded.length, 1);
});
