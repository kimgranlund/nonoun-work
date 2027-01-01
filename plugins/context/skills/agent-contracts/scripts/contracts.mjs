// Offline example. No network, external schema resolution or operation dispatch.
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync, mkdirSync, writeFileSync, lstatSync } from 'node:fs';
import { dirname, join } from 'node:path';
// Resolve npm packages only after the Node version check.
const { default: Ajv } = await import('ajv/dist/2020.js');
const { parseTree } = await import('jsonc-parser');

const schema = JSON.parse(readFileSync(new URL('../assets/contracts.schema.json', import.meta.url)));
const ajv = new Ajv({ strictRequired: false, ownProperties: true });
ajv.addSchema(schema);
const digest = (bytes) => createHash('sha256').update(bytes).digest('hex');
const encode = (value) => JSON.stringify(value, null, 2) + '\n';
const normalize = (s) => s.normalize('NFC').trim().toLowerCase().replace(/\s+/gu, ' ');
function ensure(ok, message) {
  if (!ok) throw Error(message);
}
function validate(check, data, label) {
  if (!check(data)) {
    const { instancePath, message } = check.errors[0];
    throw Error(`${label}${instancePath}: ${message}`);
  }
}
export function read(file, kind) {
  return readSnapshot(file, kind).data;
}
export function readSnapshot(file, kind) {
  const stat = lstatSync(file);
  ensure(stat.isFile() && stat.size <= 1024 * 1024, 'Expected regular file up to 1 MiB: ' + file);
  const bytes = readFileSync(file);
  ensure(bytes.length <= 1024 * 1024, 'Expected file up to 1 MiB: ' + file);
  const contents = new TextDecoder('utf-8', { fatal: true }).decode(bytes);
  const errors = [];
  const tree = parseTree(contents, errors, { disallowComments: true });
  ensure(tree && !errors.length, 'Invalid JSON: ' + file);
  function walk(node) {
    if (node.type === 'object') {
      const keys = node.children.map((p) => p.children[0].value);
      ensure(new Set(keys).size === keys.length, 'Duplicate JSON key in ' + file);
    }
    if (node.type === 'number')
      ensure(
        Number.isFinite(node.value) && Math.abs(node.value) <= Number.MAX_SAFE_INTEGER,
        'Numeric range in ' + file,
      );
    for (const child of node.children ?? []) walk(child);
  }
  walk(tree);
  const data = JSON.parse(contents);
  if (kind) validate(ajv.getSchema(schema.$id + '#/$defs/' + kind), data, file);
  return { data, bytes };
}
function indexed(items, label) {
  const map = new Map(items.map((x) => [x.id, x]));
  ensure(map.size === items.length, 'Duplicate ' + label + ' id');
  return map;
}
function operationSchema(action) {
  const { inputs } = action.operation;
  for (const [key, spec] of Object.entries(inputs.properties)) {
    ensure(key !== 'constructor' && key !== 'prototype', 'Reserved input name ' + key);
    if (spec.type === 'integer') ensure(spec.minimum <= spec.maximum, 'Reversed input range ' + key);
  }
  for (const key of inputs.required)
    ensure(Object.hasOwn(inputs.properties, key), 'Undeclared required input ' + key);
  return ajv.compile(inputs);
}

// Generated resource catalogues and authored action directories share one
// compiler and resolver. Only the directory format may declare operations.
function source(root) {
  if (!lstatSync(root).isDirectory()) {
    const catalog = read(root, 'catalog');
    const folder = dirname(root);
    const names = new Set(readdirSync(folder));
    const references = new Set();
    function verify({ file, sha256 }) {
      ensure(names.has(file) && !references.has(file), 'Missing or repeated reference ' + file);
      references.add(file);
      const location = join(folder, file);
      const stat = lstatSync(location);
      ensure(stat.isFile() && stat.size <= 1024 * 1024, 'Invalid reference ' + file);
      ensure(digest(readFileSync(location)) === sha256, 'Reference drift for ' + file);
    }
    for (const item of catalog.evidence) verify(item);
    for (const item of catalog.records) {
      ensure(
        item.reference.stage !== 'deprecated' || item.status === 'deprecated',
        'Deprecated resource cannot be active: ' + item.id,
      );
      verify(item.reference);
    }
    for (const rel of catalog.model.relations)
      ensure(rel.from === 'resource' && rel.to === 'resource', 'Expected resource relation ' + rel.id);
    return catalog;
  }
  const model = read(join(root, 'model.json'), 'model');
  const lexicon = read(join(root, 'lexicon.json'), 'lexicon');
  const dir = join(root, 'items');
  ensure(lstatSync(dir).isDirectory(), 'Expected items directory');
  const records = readdirSync(dir)
    .sort()
    .map((name) => {
      ensure(name.endsWith('.manifest.json'), 'Unexpected item ' + name);
      const record = read(join(dir, name), 'manifest');
      ensure(name === record.id + '.manifest.json', 'Manifest filename mismatch ' + name);
      return record;
    });
  ensure(
    records.every((item) => !item.reference),
    'File references require a resource catalog',
  );
  return { model, lexicon, records };
}

function build(root) {
  const { model, lexicon, records, profile, evidence } = source(root);
  const categories = indexed(model.categories, 'category');
  for (const c of categories.values()) {
    const visited = new Set();
    let parent = c.parent;
    while (parent) {
      ensure(categories.has(parent), 'Missing category ' + parent);
      ensure(!visited.has(parent), 'Category cycle at ' + parent);
      visited.add(parent);
      parent = categories.get(parent).parent;
    }
  }
  const relations = indexed(model.relations, 'relation');
  const terms = indexed(lexicon.terms, 'term');
  const ids = indexed(records, 'manifest');
  ensure(!ids.has('registry'), 'Reserved item id registry');
  ensure(terms.size === records.length, 'Lexicon and manifest counts differ');
  const files = new Map();
  const entries = records.map((c) => {
    const term = terms.get(c.id);
    ensure(term, 'Missing term ' + c.id);
    ensure(categories.has(c.category), 'Unknown category ' + c.category);
    const links = c.links.map((link) => {
      const edge = relations.get(link.rel);
      const target = ids.get(link.to);
      ensure(
        edge && target && edge.from === c.kind && edge.to === target.kind,
        'Invalid relation ' + c.id + ' ' + link.rel + ' ' + link.to,
      );
      ensure(
        profile || c.status !== 'active' || target.status === 'active',
        'Active record uses deprecated ' + target.id,
      );
      // Read-only catalogues may describe a deprecated resource in either direction.
      return {
        ...link,
        meaning: edge.meaning,
        label: terms.get(target.id)?.label,
        ...(profile && { status: target.status }),
      };
    });
    if (c.kind === 'action') {
      operationSchema(c);
      ensure(
        links.every((e) => ['reads', 'writes'].includes(e.rel)),
        'Unknown action relation',
      );
      ensure(
        links.some((e) => e.rel === 'writes') === (c.operation.effect === 'external-write'),
        'Effect and writes disagree for ' + c.id,
      );
    }
    const record = encode({ ...c, label: term.label, links });
    files.set(c.id + '.json', record);
    return { ...term, kind: c.kind, status: c.status, category: c.category, digest: digest(record) };
  });
  const registry = {
    format: 1,
    revision: model.revision,
    sourceDigest: digest(
      encode(profile ? [profile, model, lexicon, records, evidence] : [model, lexicon, records]),
    ),
    ...(profile && { profile, categories: model.categories }),
    entries,
  };
  validate(ajv.getSchema(schema.$id + '#/$defs/registry'), registry, 'registry');
  indexTerms(entries);
  files.set('registry.json', encode(registry));
  for (const [name, body] of files)
    ensure(Buffer.byteLength(body) <= 1024 * 1024, 'Bundle file exceeds 1 MiB: ' + name);
  return files;
}

function indexTerms(entries) {
  indexed(entries, 'registry');
  const active = new Map(),
    retired = new Set();
  for (const entry of entries) {
    for (const label of [entry.label, ...entry.aliases]) {
      const key = normalize(label);
      ensure(key && !key.startsWith('id:'), 'Reserved label ' + label);
      if (!active.has(key)) active.set(key, new Set());
      active.get(key).add(entry.id);
    }
    for (const label of entry.retired) {
      const key = normalize(label);
      ensure(!key.startsWith('id:'), 'Reserved retired label ' + label);
      retired.add(key);
    }
  }
  for (const key of retired) ensure(!active.has(key), 'Retired term reused: ' + key);
  return { active, retired };
}

function resolve(dir, query) {
  const registry = read(join(dir, 'registry.json'), 'registry');
  const { entries, revision } = registry;
  const { active, retired } = indexTerms(entries);
  const key = normalize(query);
  if (retired.has(key)) return { revision, state: 'retired' };
  const candidates = entries.filter((e) =>
    key.startsWith('id:') ? e.id === key.slice(3) : active.get(key)?.has(e.id),
  );
  if (!candidates.length) return { revision, state: 'unknown' };
  if (candidates.length > 1)
    return { revision, state: 'ambiguous', choices: candidates.map(({ id, label }) => ({ id, label })) };
  const [entry] = candidates;
  const record = read(join(dir, entry.id + '.json'));
  ensure(digest(encode(record)) === entry.digest, 'Record drift for ' + entry.id);
  if (registry.profile)
    ensure(record.kind === 'resource' && record.reference, 'Expected referenced resource');
  const { label, ...manifest } = record;
  manifest.links = manifest.links.map(({ rel, to }) => ({ rel, to }));
  validate(ajv.getSchema(schema.$id + '#/$defs/manifest'), manifest, 'record');
  for (const key of ['id', 'kind', 'status', 'label', 'category'])
    ensure(entry[key] === record[key], 'Registry mismatch ' + key);
  const result = { revision, state: entry.status === 'deprecated' ? 'deprecated' : 'resolved', record };
  if (registry.profile) {
    const categories = indexed(registry.categories, 'category');
    const seen = new Set();
    result.classification = [];
    for (let key = entry.category; key; key = categories.get(key).parent) {
      ensure(categories.has(key) && !seen.has(key), 'Invalid category path at ' + key);
      seen.add(key);
      result.classification.unshift(categories.get(key));
    }
  }
  return result;
}

function plan(dir, query, hostFile, argsFile) {
  const result = resolve(dir, query);
  if (result.state !== 'resolved') return result;
  const { revision, record } = result;
  const { id, operation } = record;
  const base = { revision, id };
  if (record.kind !== 'action') return { ...base, state: 'non-action' };
  const host = read(hostFile, 'host');
  if (host.revision !== revision) return { ...base, state: 'revision-mismatch' };
  if (!host.available.includes(id)) return { ...base, state: 'unavailable' };
  const check = operationSchema(record);
  if (!check(read(argsFile)))
    return {
      ...base,
      state: 'invalid-input',
      errors: check.errors.map(({ instancePath, message }) => ({ instancePath, message })),
    };
  const missing = operation.requires.filter((f) => !host.facts.includes(f));
  if (missing.length) return { ...base, state: 'blocked', missing, recovery: operation.recovery };
  return {
    ...base,
    state: operation.effect === 'external-write' ? 'needs-approval' : 'ready-for-host-check',
    effect: operation.effect,
    expected: operation.output,
  };
}

export function run([command, ...args]) {
  const [path, second] = args;
  if (args.length === 2 && ['build', 'check'].includes(command)) {
    const files = build(path);
    if (command === 'build') {
      mkdirSync(second);
      for (const [name, bytes] of files) writeFileSync(join(second, name), bytes, { flag: 'wx' });
    } else {
      ensure(lstatSync(second).isDirectory(), 'Expected bundle directory');
      const names = readdirSync(second);
      ensure(
        names.length === files.size && names.every((name) => files.has(name)),
        'Unexpected bundle contents',
      );
      for (const [name, bytes] of files) {
        const file = join(second, name);
        const stat = lstatSync(file);
        ensure(
          stat.isFile() &&
            stat.size === Buffer.byteLength(bytes) &&
            readFileSync(file).equals(Buffer.from(bytes)),
          'Stale output ' + name,
        );
      }
    }
    return { state: command === 'build' ? 'built' : 'current', items: files.size - 1 };
  }
  if (command === 'resolve' && args.length === 2) return resolve(...args);
  if (command === 'plan' && args.length === 4) return plan(...args);
  throw Error('Usage: build|check SOURCE BUNDLE, resolve BUNDLE TERM, plan BUNDLE TERM HOST.json ARGS.json');
}
