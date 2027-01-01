import './node-version.mjs';
// Consumes a trusted, freshly generated guide. The companion owns evidence semantics.
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, mkdirSync, lstatSync, existsSync, realpathSync } from 'node:fs';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';

const digest = (bytes) => createHash('sha256').update(bytes).digest('hex');
const key = ({ subject, surface, variant, environment }) =>
  JSON.stringify([subject, surface, variant, environment]);
const id = (x) => typeof x === 'string' && x.length <= 80 && /^[a-z][a-z0-9]*(?:[.-][a-z0-9]+)*$/.test(x);
function exact(obj, fields) {
  assert(obj && typeof obj === 'object' && !Array.isArray(obj), 'Expected object');
  assert.deepEqual(Object.keys(obj).sort(), fields.sort(), 'Expected fields ' + fields.join(', '));
}
export function matrix(dir, plan, out) {
  exact(plan, ['surfaces', 'variants', 'examples', 'adoption']);
  assert(
    plan.variants && typeof plan.variants === 'object' && !Array.isArray(plan.variants),
    'Invalid variants',
  );
  for (const a of [plan.surfaces, plan.examples, plan.adoption]) assert(Array.isArray(a), 'Expected array');
  assert(plan.surfaces.length, 'Missing surface');
  const pins = {};
  function input(name) {
    assert(
      /^[a-z][a-z0-9.-]*$/.test(name) && lstatSync(join(dir, name)).isFile(),
      'Invalid guide file ' + name,
    );
    const bytes = readFileSync(join(dir, name));
    pins[name] = digest(bytes);
    return bytes;
  }
  const manifest = JSON.parse(input('manifest.json'));
  const catalog = JSON.parse(input('agent-contracts.json'));
  assert.equal(catalog.model.revision, manifest.revision, 'Revision mismatch');
  for (const name of ['manifest.json', 'sources.json', 'coverage.json']) {
    if (name !== 'manifest.json') input(name);
    assert.equal(catalog.evidence.find((r) => r.file === name)?.sha256, pins[name], 'Drift in ' + name);
  }
  for (const name of ['index.html', 'sheet.css']) input(name);
  const ids = Object.keys(manifest.registry).sort();
  assert(ids.length && ids.every(id), 'Bad subject');
  assert.deepEqual(catalog.records.map((r) => r.id).sort(), ids, 'Registry mismatch');
  const rows = new Map(),
    coverage = [];
  for (const name of Object.keys(plan.variants))
    assert(ids.includes(name), 'Unknown variant subject ' + name);
  const examples = new Set(),
    sources = new Set();
  for (const e of plan.examples) {
    exact(e, ['sheet', 'illustrates']);
    assert(ids.includes(e.sheet) && ids.includes(e.illustrates), 'Unknown example endpoint');
    const pair = e.sheet + ' ' + e.illustrates;
    assert(!examples.has(pair), 'Duplicate example');
    examples.add(pair);
    sources.add(e.sheet);
  }
  for (const subject of ids) {
    const file = 'component-' + subject + '.json';
    const page = JSON.parse(input(file));
    const ref = catalog.records.find((r) => r.id === subject).reference;
    assert.equal(page.id, subject);
    if (sources.has(subject)) assert(page.example, 'No example on ' + subject);
    assert.equal(ref.file, file);
    assert.equal(pins[file], ref.sha256, 'Record drift ' + subject);
    input('component-' + subject + '.html');
    const direct = examples.has(subject + ' ' + subject);
    const indirect = plan.examples
      .filter((e) => e.illustrates === subject && e.sheet !== subject)
      .map((e) => e.sheet);
    const composite = page.children.length > 0 || ['composite', 'workflow'].includes(page.template);
    coverage.push({
      subject,
      direct,
      indirect,
      children: page.children,
      needsExample: !direct && !indirect.length,
      needsOrchestration:
        composite && (!direct || !page.children.length || !page.details.composition?.length),
    });
    const variants = Object.hasOwn(plan.variants, subject) ? plan.variants[subject] : ['regular'];
    assert(
      Array.isArray(variants) && variants.length && variants.every(id),
      'Invalid variants for ' + subject,
    );
    for (const { surface, environment } of plan.surfaces) {
      assert(
        id(surface) && typeof environment === 'string' && environment.trim() && environment.length <= 512,
        'Invalid surface or environment',
      );
      for (const variant of variants) {
        const target = {
          subject,
          surface,
          variant,
          environment,
          design: 'unknown',
          implementation: 'unknown',
        };
        assert(!rows.has(key(target)), 'Duplicate target');
        rows.set(key(target), target);
      }
    }
  }
  for (const s of plan.surfaces) exact(s, ['surface', 'environment']);
  const seen = new Set();
  for (const row of plan.adoption) {
    exact(row, ['subject', 'surface', 'variant', 'environment', 'design', 'implementation']);
    const k = key(row);
    assert(rows.has(k) && !seen.has(k), 'Unknown or duplicate adoption ' + k);
    assert(
      ['unknown', 'approved', 'proposed', 'retired'].includes(row.design) &&
        ['unknown', 'absent', 'simulation', 'implemented'].includes(row.implementation),
      'Invalid adoption',
    );
    rows.set(k, row);
    seen.add(k);
  }
  const base = { version: 1, audience: 'internal' };
  const sheets = { ...base, id: 'sheets', requires: [], provides: ['sheet-coverage'], pins, coverage };
  const guide = {
    ...base,
    id: 'guide',
    provides: ['adoption'],
    requires: [{ id: 'sheets', version: 1, capabilities: ['sheet-coverage'] }],
    targets: [...rows.values()],
  };
  const files = new Map();
  const artifacts = [guide, sheets].map((item) => {
    const file = item.id + '.json',
      bytes = JSON.stringify(item) + '\n';
    files.set(file, bytes);
    return { id: item.id, file, sha256: digest(bytes) };
  });
  files.set(
    'release.json',
    JSON.stringify(
      { format: 1, revision: manifest.revision, root: 'guide', audience: 'internal', artifacts },
      null,
      2,
    ) + '\n',
  );
  for (const [file, bytes] of files)
    assert(Buffer.byteLength(bytes) <= 1048576, 'Split oversized matrix ' + file);
  mkdirSync(out);
  for (const [file, bytes] of files) writeFileSync(join(out, file), bytes, { flag: 'wx' });
  return { targets: rows.size, unrecorded: rows.size - seen.size, coverage };
}
if (
  process.argv[1] &&
  existsSync(process.argv[1]) &&
  import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href
) {
  const [dir, file, out, ...extra] = process.argv.slice(2);
  assert(dir && file && out && !extra.length, 'Usage: node scripts/matrix.mjs GUIDE PLAN.json NEW_DIRECTORY');
  console.log(JSON.stringify(matrix(dir, JSON.parse(readFileSync(file)), out), null, 2));
}
