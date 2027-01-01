import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  renameSync,
  cpSync,
  mkdtempSync,
  rmSync,
  readFileSync,
  writeFileSync,
  existsSync,
  symlinkSync,
} from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import { run } from '../scripts/contracts.mjs';
const fixture = fileURLToPath(new URL('../assets/example', import.meta.url));
const cli = fileURLToPath(new URL('../scripts/cli.mjs', import.meta.url));
function edit(file, change) {
  const value = JSON.parse(readFileSync(file));
  change(value);
  writeFileSync(file, JSON.stringify(value));
}
function setup(t) {
  const root = mkdtempSync(join(tmpdir(), 'agent-contracts-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const source = join(root, 'source'),
    out = join(root, 'bundle');
  cpSync(fixture, source, { recursive: true });
  const host = join(source, 'host.json');
  return {
    source,
    out,
    host,
    build: () => run(['build', source, out]),
    check: () => run(['check', source, out]),
    lookup: (q) => run(['resolve', out, q]),
    plan: (q, args = 'preview') => run(['plan', out, q, host, join(source, args + '-args.json')]),
  };
}
test('registry links terms to one projected record and keeps host state separate', (t) => {
  const { build, out, lookup, check } = setup(t);
  assert.deepEqual(build(), { state: 'built', items: 4 });
  assert.equal(check().state, 'current');
  assert.equal(existsSync(join(out, 'host.json')), false);
  const x = lookup('  PREVIEW    Export ');
  assert.deepEqual(x, lookup('proof'));
  assert.equal(x.record.id, 'preview');
  assert.equal(x.record.links[0].label, 'Selected asset');
  assert.ok(x.record.links[0].meaning);
  assert.throws(build, /EEXIST/);
});
test('ambiguous, retired, unknown and non-action decisions stop before argument checks', (t) => {
  const { build, plan } = setup(t);
  build();
  const match = plan('export', 'absent');
  assert.equal(match.state, 'ambiguous');
  assert.deepEqual(
    match.choices.map((x) => x.id),
    ['preview', 'publish'],
  );
  assert.equal(plan('ship now', 'absent').state, 'retired');
  assert.equal(plan('new operation', 'absent').state, 'unknown');
  assert.equal(plan('artwork', 'absent').state, 'non-action');
});
test('readiness depends on current host facts and never grants approval', (t) => {
  const { build, plan, host } = setup(t);
  build();
  assert.equal(plan('proof').state, 'ready-for-host-check');
  const publish = () => plan('id:publish', 'publish');
  assert.deepEqual(publish().missing, ['channel-ready']);
  edit(host, (h) => h.facts.push('channel-ready'));
  assert.equal(publish().state, 'needs-approval');
  edit(host, (h) => (h.available = ['preview']));
  assert.equal(publish().state, 'unavailable');
  edit(host, (h) => (h.revision = h.revision === 'sample.2' ? 'sample.1' : 'sample.2'));
  assert.equal(plan('proof').state, 'revision-mismatch');
});
test('unknown approval fields are rejected and invalid arguments are never coerced', (t) => {
  const { build, plan, host, source } = setup(t);
  build();
  assert.equal(plan('proof', 'publish').state, 'invalid-input');
  edit(join(source, 'preview-args.json'), (p) => (p.format = true));
  assert.equal(plan('proof').state, 'invalid-input');
  edit(host, (h) => (h.approved = true));
  assert.throws(() => plan('proof'), /additional properties/);
});
test('deprecated ID cannot be planned', (t) => {
  const { build, plan, source } = setup(t);
  edit(join(source, 'items/preview.manifest.json'), (m) => (m.status = 'deprecated'));
  build();
  assert.equal(plan('id:preview').state, 'deprecated');
});
test('check compares releases while lookup only verifies selected bytes', (t) => {
  const { build, check, source, out, lookup } = setup(t);
  build();
  edit(join(source, 'lexicon.json'), (l) => l.terms[0].aliases.push('work'));
  assert.throws(check, /Stale output registry/);
  edit(join(out, 'preview.json'), (m) => (m.purpose = 'Altered purpose'));
  assert.throws(() => lookup('proof'), /Record drift/);
  assert.equal(lookup('id:publish').state, 'resolved');
});
test('extra files cannot pass the release check', (t) => {
  const { build, check, out } = setup(t);
  build();
  writeFileSync(join(out, 'untracked.json'), '{}');
  assert.throws(check, /Unexpected bundle/);
});
test('reject duplicate JSON keys and symbolic links', (t) => {
  const { source, build } = setup(t);
  const file = join(source, 'model.json');
  writeFileSync(file, '{"name":"old","name":"new"}');
  assert.throws(build, /Duplicate JSON key/);
  rmSync(file);
  symlinkSync(join(fixture, 'model.json'), file);
  assert.throws(build, /regular file/);
});
for (const [label, path, change, expected] of [
  ['category cycle', 'model.json', (m) => (m.categories[0].parent = 'delivery'), /Category cycle/],
  ['missing concept', 'lexicon.json', (l) => l.terms.pop(), /counts differ/],
  ['retired name reuse', 'lexicon.json', (l) => l.terms[0].aliases.push('Ship Now'), /Retired term/],
  ['unknown target', 'items/preview.manifest.json', (m) => (m.links[0].to = 'absent'), /Invalid relation/],
  ['wrong endpoint', 'items/preview.manifest.json', (m) => (m.links[0].to = 'publish'), /Invalid relation/],
  ['name mismatch', 'items/preview.manifest.json', (m) => (m.id = 'other'), /filename mismatch/],
  ['unavailable dependency', 'items/asset.manifest.json', (m) => (m.status = 'deprecated'), /deprecated/],
  ['masked write', 'items/publish.manifest.json', (m) => (m.operation.effect = 'read'), /Effect and writes/],
  [
    'missing input declaration',
    'items/publish.manifest.json',
    (m) => m.operation.inputs.required.push('madeUp'),
    /Undeclared/,
  ],
  [
    'remote schema',
    'items/preview.manifest.json',
    (m) => (m.operation.inputs.$ref = 'https://example.org/'),
    /additional properties/,
  ],
  ['format mismatch', 'model.json', (m) => (m.format = 2), /constant/],
])
  test('reject ' + label + ' before publishing', (t) => {
    const { build, out, source } = setup(t);
    edit(join(source, path), change);
    assert.throws(build, expected);
    assert.ok(!existsSync(out));
  });
test('CLI distinguishes ready, domain stop and malformed invocation', (t) => {
  const { out, build } = setup(t);
  build();
  for (const [args, code, state] of [
    [['resolve', out, 'proof'], 0, 'resolved'],
    [['resolve', out, 'export'], 2, 'ambiguous'],
    [['bad'], 1, 'invalid'],
  ]) {
    const result = spawnSync(process.execPath, [cli, ...args], { encoding: 'utf8' });
    assert.equal(result.status, code);
    assert.equal(JSON.parse(result.stderr || result.stdout).state, state);
  }
});

test('reject case-only filename drift even on case-insensitive volumes', (t) => {
  const { build, check, out } = setup(t);
  build();
  renameSync(join(out, 'preview.json'), join(out, 'PREVIEW.json'));
  assert.throws(check, /Unexpected bundle/);
});
test('extend a lexicon without silently serving the previous release', (t) => {
  const { build, check, out, source, host } = setup(t);
  build();
  edit(join(source, 'lexicon.json'), (l) =>
    l.terms.find((t) => t.id === 'preview').aliases.push('quick look'),
  );
  const revision = 'next.1';
  edit(join(source, 'model.json'), (m) => (m.revision = revision));
  edit(host, (h) => (h.revision = revision));
  assert.throws(check, /Stale output/);
  const next = out + '-next';
  run(['build', source, next]);
  const r = run(['plan', next, 'quick look', host, join(source, 'preview-args.json')]);
  assert.deepEqual([r.id, r.state, r.revision], ['preview', 'ready-for-host-check', revision]);
});

test('shop walkthrough separates agent facts from the inclusive refund limit', (t) => {
  const shop = fileURLToPath(new URL('../assets/shop', import.meta.url));
  const { out } = setup(t);
  run(['build', shop, out]);
  assert.equal(run(['check', shop, out]).state, 'current');
  assert.equal(run(['resolve', out, 'refund']).record.id, 'refund');
  // Read the documented cases as data. Never execute Markdown as shell code.
  const guide = readFileSync(new URL('../references/example.md', import.meta.url), 'utf8');
  const plans = /^node scripts\/cli\.mjs plan "\$out" (id:[\w-]+) "\$shop\/([\w-]+\.json)" "\$shop\/([\w-]+\.json)"$/gm;
  const results = Array.from(guide.matchAll(plans), ([, id, host, args]) =>
    run(['plan', out, id, join(shop, host), join(shop, args)]),
  );
  assert.deepEqual(results.map((r) => [r.id, r.state]), [
    ['take-order', 'needs-approval'],
    ['refund', 'blocked'],
    ['refund', 'needs-approval'],
    ['refund', 'invalid-input'],
  ]);
  assert.deepEqual(results[1].missing, ['refund-allowed']);
  assert.equal(results[3].errors[0].instancePath, '/usdCents');
  assert.equal(run(['plan', out, 'id:take-order', join(shop, 'returns.json'), join(shop, 'new.json')]).state, 'blocked');
});
