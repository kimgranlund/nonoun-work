import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, existsSync, symlinkSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';
import { generate } from '../scripts/generate.mjs';
import { parseInventory } from '../scripts/inventory.mjs';

const base = fileURLToPath(new URL('../', import.meta.url));
const read = (p) => readFileSync(p, 'utf8');
const json = (p) => JSON.parse(read(p));
const fixture = () => JSON.parse(execFileSync(process.execPath, [join(base, 'scripts/example.mjs')]));
const source = join(base, 'assets/example');
function setup(t) {
  const dir = mkdtempSync(join(tmpdir(), 'sheets-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  return { dir, out: join(dir, 'review'), data: fixture() };
}
test('adapter routes aliases, examples and both directions of composition', (t) => {
  const { out, data } = setup(t);
  const m = generate(data, source, out, { linkExamples: true });
  assert.equal(m.lexicon['fix selection'], 'repair-selection');
  assert.equal(m.registry.repair.family, 'actions');
  assert.deepEqual(json(join(out, m.registry.repair.record)).usedBy, ['repair-selection']);
  assert.deepEqual(json(join(out, 'component-repair-selection.json')).children, [
    'selection',
    'repair',
    'result',
  ]);
  assert.match(read(join(out, m.registry.repair.sheet)), /href="[^"]+example\/index.html"/);
  assert.equal(json(join(out, m.coverage)).comparison, null);
  assert.ok(json(join(out, m.coverage)).missingFields.repair.includes('geometry'));
  assert.match(json(join(out, m.sources))['controls.css'], /^[a-f0-9]{64}$/);
  assert.throws(() => generate(data, source, out), /EEXIST/);
});
test('a distinct discovery pass reports both missing directions, including no discoveries', (t) => {
  const { dir, out, data } = setup(t);
  data.discovered = ['repair', 'result', 'extra'];
  generate(data, source, out);
  const diff = json(join(out, 'coverage.json')).comparison;
  assert.deepEqual(diff.onlyDiscovered, ['extra']);
  assert.deepEqual(diff.onlyDeclared, ['repair-selection', 'selection']);
  const other = join(dir, 'empty');
  generate({ ...data, discovered: [] }, source, other);
  assert.equal(json(join(other, 'coverage.json')).comparison.onlyDeclared.length, 4);
});
test('every taxonomy entry builds an addressable sheet and typed record', (t) => {
  const { out, data } = setup(t);
  const tax = json(join(base, 'assets/taxonomy.json'));
  const kinds = Object.values(tax.families).flatMap((group) => Object.keys(group.types));
  data.components = kinds.map((id) => ({ ...data.components[0], id, name: id, type: id }));
  const m = generate(data, source, out);
  assert.equal(Object.keys(m.registry).length, kinds.length);
  const patterns = new Set(),
    templates = new Set();
  for (const [id, entry] of Object.entries(m.registry)) {
    const record = json(join(out, entry.record));
    assert.equal(record.type, id);
    assert.ok(record.intent);
    templates.add(record.template);
    if (record.apg) patterns.add(record.apg);
    assert.match(read(join(out, entry.sheet)), /<h1>/);
    assert.ok(read(join(out, 'index.html')).includes(entry.sheet));
  }
  assert.equal(patterns.size, 30);
  assert.equal(templates.size, 4);
});
test('inventory fields and prompts are discoverable in the TypeScript contract', () => {
  const types = read(join(base, 'assets/inventory.d.ts'));
  for (const name of ['common', 'control', 'composite', 'reference', 'workflow']) {
    for (const field of Object.keys(json(join(base, 'assets/templates/' + name + '.json'))))
      assert.ok(types.includes(field + '?: Detail;'), field);
  }
});
test('portable mode escapes untrusted text, preserves provenance and repeats exactly', (t) => {
  const { data, out, dir } = setup(t);
  data.components[0].name = '<script>alert(1)</script>';
  data.components[0].aliases = ['__proto__'];
  data.components[0].keyboard = 'No focus when disabled';
  const m = generate(data, source, out);
  const other = join(dir, 'repeat');
  generate(data, source, other);
  const html = read(join(out, m.registry.repair.sheet));
  assert.ok(
    !html.includes('<script>') && !html.includes('href="index.html#repair') && !html.includes(source),
  );
  assert.ok(html.includes('&lt;script&gt;') && html.includes('simulation'));
  assert.equal(json(join(out, 'manifest.json')).lexicon.__proto__, 'repair');
  for (const path of [
    'manifest.json',
    'component-repair.json',
    'component-repair.html',
    'index.html',
    'sources.json',
    'coverage.json',
  ])
    assert.equal(read(join(out, path)), read(join(other, path)));
});
test('reject a symlink leaving the source root', (t) => {
  const { data, dir, out } = setup(t);
  const file = join(dir, 'source.html');
  writeFileSync(file, 'example');
  symlinkSync(join(source, 'controls.css'), join(dir, 'escape.css'));
  data.components = [{ ...data.components[0], sources: ['escape.css'], example: 'source.html' }];
  assert.throws(() => generate(data, dir, out), /Outside root/);
  assert.ok(!existsSync(out));
});
for (const [name, edit, why] of [
  ['oversize resource ID', (c) => (c[3].id = 'a'.repeat(81)), /80 characters/],
  ['oversize delivery', (c) => (c[0].delivery = 'a'.repeat(513)), /delivery exceeds 512/],
  ['oversize reference', (c) => (c[0].geometry = 'ø'.repeat(524288)), /component-repair.json exceeds 1 MiB/],
  ['unknown type', (c) => (c[0].type = 'unknown'), /unknown type/],
  ['unknown template', (c) => (c[0].template = 'constructor'), /Unknown template/],
  ['duplicate ID', (c) => (c[1].id = c[0].id), /Duplicate component/],
  ['ambiguous alias', (c) => (c[0].aliases = ['FIX   selection']), /Ambiguous term/],
  ['missing child', (c) => (c[0].children = ['nonexistent']), /Missing child/],
  ['cycle', (c) => (c[0].children = ['repair-selection']), /cycle/],
  ['path in ID', (c) => (c[0].id = '../escape'), /Invalid/],
  ['external source', (c) => (c[0].sources = ['../system.schema.json']), /Unsafe source/],
  ['missing source', (c) => (c[0].sources = ['missing.css']), /ENOENT/],
  ['external example', (c) => (c[0].example = 'https://example.com/unsafe.html'), /Unsafe source/],
  ['typo', (c) => (c[0].staets = ['rest']), /Unknown field/],
  ['unsupported release claim', (c) => (c[0].status = 'shipped'), /Invalid identity/],
  ['blank detail', (c) => (c[0].states = [' ']), /Invalid/],
])
  test('reject ' + name + ' before writing any pages', (t) => {
    const { data, out } = setup(t);
    edit(data.components);
    assert.throws(() => generate(data, source, out), why);
    assert.ok(!existsSync(out));
  });

test('CLI follows symlinks to the skill and resolves sibling links from the real output', (t) => {
  const { dir, data } = setup(t);
  const alias = join(dir, 'plugin');
  symlinkSync(base, alias, 'dir');
  const scratch = join(dir, 'scratch');
  symlinkSync(dir, scratch, 'dir');
  const file = join(dir, 'inventory.json');
  writeFileSync(file, JSON.stringify(data));
  execFileSync(process.execPath, [
    join(alias, 'scripts/generate.mjs'),
    file,
    source,
    join(scratch, 'guide'),
    '--link-examples',
  ]);
  const page = join(dir, 'guide/component-repair.html');
  const href = read(page).match(/href="([^"]+example\/index.html)"/)[1];
  assert.equal(read(join(dir, 'guide', decodeURIComponent(href))), read(join(source, 'index.html')));
});

test('the resource projection and guide use the same IDs, terms, status and relationships', (t) => {
  const { out, data } = setup(t);
  data.components[1].status = 'deprecated';
  const manifest = generate(data, source, out);
  const catalog = json(join(out, manifest.contracts));
  assert.equal(catalog.profile, 'resource-catalog');
  assert.equal(catalog.model.revision, manifest.revision);
  assert.deepEqual(
    catalog.evidence.map((f) => f.file),
    ['manifest.json', 'coverage.json', 'sources.json'],
  );
  const categories = new Map(catalog.model.categories.map((c) => [c.id, c]));
  assert.equal(categories.size, 148);
  assert.equal(catalog.records.length, data.components.length);
  for (const item of catalog.records) {
    assert.equal(item.kind, 'resource');
    assert.ok(!('operation' in item));
    const metadata = manifest.registry[item.id];
    assert.equal(item.reference.file, metadata.record);
    assert.equal(item.reference.stage, metadata.status);
    assert.equal(item.category, 'type.' + metadata.type);
    assert.equal(categories.get(item.category).parent, 'family.' + metadata.family);
    const page = json(join(out, metadata.record));
    assert.deepEqual(
      item.links.filter((l) => l.rel === 'composes').map((l) => l.to),
      page.children,
    );
    assert.deepEqual(
      item.links.filter((l) => l.rel === 'used-by').map((l) => l.to),
      page.usedBy,
    );
    const term = catalog.lexicon.terms.find((e) => e.id === item.id);
    assert.deepEqual(term.aliases, page.aliases);
    assert.equal(term.label, page.name);
    assert.equal(item.status, metadata.status === 'deprecated' ? 'deprecated' : 'active');
  }
});
test('preserve canonical equivalence and reject the reserved ID prefix', (t) => {
  const { data, out } = setup(t);
  data.components[0].aliases = ['café'];
  data.components[1].aliases = ['cafe\u0301'];
  assert.throws(() => generate(data, source, out), /Ambiguous term/);
  data.components[1].aliases = ['ID:repair'];
  assert.throws(() => generate(data, source, out), /Reserved term/);
});

function cli(dir, text) {
  const file = join(dir, 'inventory.json');
  writeFileSync(file, text);
  const args = [join(base, 'scripts/generate.mjs'), file, source, join(dir, 'review')];
  return spawnSync(process.execPath, args, { encoding: 'utf8' });
}
for (const [name, from, to, why] of [
  ['at the top', '"project":', '"project":"First","project":', /Repeated key "project" at project/],
  ['in a component', '"id":"repair",', '"id":"first","id":"repair",', /Repeated key "id" at components\.\d+\.id/],
  ['written with an escape', '"id":"repair",', '"\\u0069d":"first","id":"repair",', /Repeated key "id"/],
])
  test('CLI names a key repeated ' + name, (t) => {
    const { dir, out, data } = setup(t);
    const text = JSON.stringify(data);
    assert.ok(text.includes(from));
    const r = cli(dir, text.replace(from, () => to));
    assert.equal(r.status, 1);
    assert.match(r.stderr, why);
    assert.ok(!existsSync(out));
  });
test('a key may recur in another object, and key-like text in a value is not a key', () => {
  const text = '{"a":[{"id":1,"b":{"id":"\\"id\\":{,"}},{"id":[]}],"id":"a","c":["id","id"]}';
  assert.deepEqual(parseInventory(text), JSON.parse(text));
  assert.throws(() => parseInventory('{"a":[0,{"b":{"x":1,"y":[{}],"x":2}}]}'), /"x" at a\.1\.b\.x/);
});
test('a path in another case than the file or folder on disk is refused on every host', (t) => {
  const { data, dir, out } = setup(t);
  mkdirSync(join(dir, 'src'));
  writeFileSync(join(dir, 'src/controls.css'), 'a');
  const use = (path) => {
    data.components = [{ ...data.components[0], sources: [path] }];
    delete data.components[0].example;
    return () => generate(data, dir, out);
  };
  assert.throws(use('src/CONTROLS.css'), /src\/CONTROLS\.css is named src\/controls\.css on disk/);
  assert.throws(use('SRC/controls.css'), /SRC\/controls\.css is named src\/controls\.css on disk/);
  assert.ok(!existsSync(out));
  use('src/controls.css')();
  assert.deepEqual(Object.keys(json(join(out, 'sources.json'))), ['src/controls.css']);
});
test('discovered names in another case or with spaces are differences; a refused entry is named', (t) => {
  const { data, out } = setup(t);
  for (const [discovered, why] of [
    [['repair', ' '], /discovered\[1\]: " "/],
    [['Repair', 'result', 'Repair'], /discovered\[2\]: "Repair"/],
    [['repair', 7], /discovered\[1\]: 7/],
  ])
    assert.throws(() => generate({ ...data, discovered }, source, out), why);
  generate({ ...data, discovered: ['Repair', 'repair selection', 'result', 'selection'] }, source, out);
  const diff = json(join(out, 'coverage.json')).comparison;
  assert.deepEqual(diff.onlyDiscovered, ['Repair', 'repair selection']);
  assert.deepEqual(diff.onlyDeclared, ['repair', 'repair-selection']);
});

const shared = () =>
  JSON.parse(execFileSync(process.execPath, [join(base, 'scripts/example.mjs'), '--shared-label']));
test('a visible label may be shared, stays out of agent lookup and is readable in the index with its place', (t) => {
  const { out, dir } = setup(t);
  const data = shared();
  const m = generate(data, source, out);
  assert.ok(!Object.hasOwn(m.lexicon, 'undo'));
  for (const id of ['undo-edit', 'undo-repair']) {
    const record = json(join(out, m.registry[id].record));
    assert.deepEqual(record.labels, ['Undo']);
    assert.deepEqual(record.aliases, []);
    assert.match(read(join(out, m.registry[id].sheet)), /<dt>Shown as<\/dt><dd><ul><li>Undo</);
  }
  const html = read(join(out, 'index.html'));
  assert.equal(html.match(/Shown as <span data-term>Undo</g).length, 2);
  for (const place of ['In Editor toolbar · Host editor', 'In Result card · Host editor'])
    assert.ok(html.includes(place), place);
  assert.ok(html.includes('Also called <span data-term>Fix selection<'));
  // The lookup and the agent contracts are the same with and without labels.
  const plain = generate(
    { ...data, components: data.components.map(({ labels, ...c }) => c) },
    source,
    join(dir, 'plain'),
  );
  assert.deepEqual(plain.lexicon, m.lexicon);
  const terms = (folder) => json(join(folder, 'agent-contracts.json')).lexicon;
  assert.deepEqual(terms(join(dir, 'plain')), terms(out));
});
test('a shared canonical alias still stops the build, also when it is a shared label', (t) => {
  const { out } = setup(t);
  const data = shared();
  for (const c of data.components) if (c.id.startsWith('undo-')) c.aliases = ['Undo'];
  assert.throws(() => generate(data, source, out), /Ambiguous term undo/);
  assert.ok(!existsSync(out));
});
test('labels are escaped in the index, and an empty or repeated label is refused', (t) => {
  const { data, out } = setup(t);
  for (const labels of [[], [' '], ['Undo', 'Undo'], 'Undo']) {
    data.components[0].labels = labels;
    assert.throws(() => generate(data, source, out), /repair\.labels/);
  }
  data.components[0].labels = ['<img src=x>'];
  generate(data, source, out);
  const html = read(join(out, 'index.html'));
  assert.ok(html.includes('&lt;img src=x&gt;') && !html.includes('<img'));
});
test('the labels in the example inventory are the words in the example pages', () => {
  for (const { id, labels = [], example } of shared().components)
    for (const label of labels) assert.ok(read(join(source, example.split('#')[0])).includes(label), id + ': ' + label);
});
