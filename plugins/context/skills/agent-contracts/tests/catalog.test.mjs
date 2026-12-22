import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createHash } from 'node:crypto';
import { mkdtempSync, writeFileSync, rmSync, symlinkSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { run } from '../scripts/contracts.mjs';

function setup(t) {
  const root = mkdtempSync(join(tmpdir(), 'reference-test-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const input = join(root, 'catalog.json'),
    out = join(root, 'build');
  const file = (name, body) => {
    const bytes = JSON.stringify(body);
    writeFileSync(join(root, name), bytes);
    return { file: name, sha256: createHash('sha256').update(bytes).digest('hex') };
  };
  const model = {
    format: 1,
    revision: '94a02bc',
    categories: [
      { id: 'components', label: 'Components' },
      { id: 'actions', label: 'Actions', parent: 'components' },
    ],
    relations: [{ id: 'contains', from: 'resource', to: 'resource', meaning: 'Includes this part' }],
  };
  const terms = ['toolbar', 'save'].map((id) => ({
    id,
    label: id,
    aliases: id === 'save' ? ['store'] : [],
    retired: [],
  }));
  const records = terms.map(({ id }) => ({
    format: 1,
    id,
    kind: 'resource',
    owner: 'editor',
    purpose: 'Describe ' + id,
    status: 'active',
    category: 'actions',
    links: id === 'toolbar' ? [{ rel: 'contains', to: 'save' }] : [],
    reference: { ...file(id + '.json', { id }), stage: 'proposed', delivery: 'simulation' },
  }));
  const source = {
    format: 1,
    profile: 'resource-catalog',
    model,
    lexicon: { format: 1, locale: 'en', terms },
    records,
    evidence: [file('sources.json', {})],
  };
  function build() {
    writeFileSync(input, JSON.stringify(source));
    return run(['build', input, out]);
  }
  return { source, root, input, out, build, check: () => run(['check', input, out]) };
}
test('resolve a resource and its taxonomy without exposing a runnable action', (t) => {
  const { out, build, check } = setup(t);
  assert.equal(build().items, 2);
  assert.equal(check().state, 'current');
  const resolved = run(['resolve', out, 'store']);
  assert.equal(resolved.revision, '94a02bc');
  assert.deepEqual(
    resolved.classification.map((c) => c.id),
    ['components', 'actions'],
  );
  assert.equal(resolved.record.reference.stage, 'proposed');
  assert.equal(resolved.record.reference.delivery, 'simulation');
  assert.equal(run(['plan', out, 'store', 'no-host', 'no-args']).state, 'non-action');
});
test('a deprecated reference can still be described but stays deprecated', (t) => {
  const { source, out, build } = setup(t);
  source.records[1].status = 'deprecated';
  source.records[1].reference.stage = 'deprecated';
  build();
  assert.equal(run(['resolve', out, 'toolbar']).record.links[0].status, 'deprecated');
  assert.equal(run(['resolve', out, 'save']).state, 'deprecated');
});
for (const filename of ['save.json', 'sources.json'])
  test('detect edited ' + filename, (t) => {
    const { root, build, check } = setup(t);
    build();
    writeFileSync(join(root, filename), '{}\n');
    assert.throws(check, /Reference drift/);
  });
test('a renamed file or symlink cannot pass reference validation', (t) => {
  const { root, build, check } = setup(t);
  build();
  const path = join(root, 'save.json');
  rmSync(path);
  assert.throws(check, /Missing or repeated/);
  symlinkSync(join(root, 'toolbar.json'), path);
  assert.throws(check, /Invalid reference/);
});
test('a catalogue rejects even a well-formed operation', (t) => {
  const { source, build } = setup(t);
  const action = JSON.parse(
    readFileSync(new URL('../assets/example/items/preview.manifest.json', import.meta.url)),
  );
  source.records[1] = action;
  assert.throws(build, /catalog.json.*records/);
});
for (const [name, mutate, reason] of [
  ['parent escape', (c) => (c.records[0].reference.file = '../toolbar.json'), /pattern/],
  ['missing reference', (c) => delete c.records[0].reference, /reference/],
  ['missing category', (c) => (c.records[0].category = 'invalid'), /Unknown category/],
  ['mismatched relation kind', (c) => (c.model.relations[0].to = 'action'), /resource relation/],
  ['duplicate record path', (c) => (c.records[0].reference = c.records[1].reference), /repeated reference/],
])
  test('reject ' + name, (t) => {
    const { source, build } = setup(t);
    mutate(source);
    assert.throws(build, reason);
  });

test('a deprecated stage cannot be promoted to an active record', (t) => {
  const { source, build } = setup(t);
  source.records[0].reference.stage = 'deprecated';
  assert.throws(build, /Deprecated resource cannot be active/);
});

test('scoped IDs disambiguate a shared label without giving a depiction authority', (t) => {
  const { source, build, out } = setup(t);
  const ids = ['control.history', 'icon.history'];
  source.model.relations[0] = {
    id: 'renders-icon',
    meaning: 'Uses artwork',
    from: 'resource',
    to: 'resource',
  };
  for (const [i, id] of ids.entries()) {
    source.records[i].id = id;
    Object.assign(source.lexicon.terms[i], {
      id,
      label: 'History',
      aliases: [i ? 'clock symbol' : 'change list'],
    });
  }
  source.records[0].links = [{ rel: 'renders-icon', to: ids[1] }];
  build();
  const lookup = (q) => run(['resolve', out, q]);
  assert.deepEqual(
    lookup('history').choices.map((c) => c.id),
    ids,
  );
  assert.deepEqual(lookup('clock symbol'), lookup('id:icon.history'));
  assert.equal(lookup('change list').record.links[0].to, ids[1]);
  assert.equal(run(['plan', out, 'id:control.history', 'unused', 'unused']).state, 'non-action');
});
