import './node-version.mjs';
import { createHash } from 'node:crypto';
import { existsSync, readdirSync, readFileSync, realpathSync, statSync, mkdirSync, writeFileSync } from 'node:fs';
import { dirname, basename, isAbsolute, join, relative, resolve, sep } from 'node:path';
import { pathToFileURL } from 'node:url';
import { parseInventory } from './inventory.mjs';
import { resources } from './resources.mjs';
import { render } from './sheets.mjs';

const asset = (name) => readFileSync(new URL('../assets/' + name, import.meta.url), 'utf8');
const json = (name) => JSON.parse(asset(name + '.json'));
const taxonomy = json('taxonomy');
const profiles = Object.fromEntries(
  ['control', 'reference', 'composite', 'workflow'].map((name) => [
    name,
    { ...json('templates/common'), ...json('templates/' + name) },
  ]),
);
const detailFields = [...new Set(Object.values(profiles).flatMap(Object.keys))];
const types = new Map();
for (const [family, group] of Object.entries(taxonomy.families)) {
  for (const [type, definition] of Object.entries(group.types)) {
    const template = definition.template ?? group.template;
    if (types.has(type) || !Object.hasOwn(profiles, template)) throw Error('Invalid taxonomy entry ' + type);
    types.set(type, {
      family,
      template,
      intent: definition.intent,
      ...(definition.apg && { apg: 'https://www.w3.org/WAI/ARIA/apg/patterns/' + definition.apg + '/' }),
    });
  }
}
const text = (x) => typeof x === 'string' && x.trim().length > 0;
const slug = (x) => text(x) && /^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$/.test(x);
function requireThat(test, why) {
  if (!test) throw Error(why);
}
function fields(obj, allowed, what) {
  requireThat(obj && typeof obj === 'object' && !Array.isArray(obj), 'Expected object for ' + what);
  for (const name of Object.keys(obj)) requireThat(allowed.includes(name), `Unknown field ${what}.${name}`);
}
function list(data, label, valid = text) {
  requireThat(Array.isArray(data) && data.length, 'Invalid or empty list ' + label);
  const seen = new Set();
  data.forEach((entry, i) => {
    requireThat(
      valid(entry) && !seen.has(entry),
      `Invalid or duplicate entry ${label}[${i}]: ${JSON.stringify(entry)?.slice(0, 120)}`,
    );
    seen.add(entry);
  });
}
const digest = (data) => createHash('sha256').update(data).digest('hex');
const terms = (s) => s.normalize('NFC').trim().toLowerCase().replace(/\s+/g, ' ');
const sorted = (o) =>
  Object.fromEntries(
    Object.keys(o)
      .sort()
      .map((k) => [k, o[k]]),
  );
const encode = (obj) => JSON.stringify(obj, null, 2) + '\n';

// The path as the disk spells it, or undefined when a part is missing. A disk that ignores case opens CONTROLS.css
// for controls.css, so ask the folder for its own names. An exact name wins over one that differs only in case.
function spelling(root, path) {
  const fold = (s) => s.normalize('NFC').toLowerCase();
  const found = [];
  for (const part of path.split('/')) {
    const names = readdirSync(join(root, ...found));
    const name = names.includes(part) ? part : names.find((n) => fold(n) === fold(part));
    if (name === undefined) return undefined;
    found.push(name);
  }
  return found.join('/');
}
// Read only regular files under the supplied root, including after resolving symlinks.
function inventory(root, hashes, path) {
  requireThat(
    text(path) &&
      !isAbsolute(path) &&
      !/[\\:#?\x00-\x1f]/.test(path) &&
      !path.split('/').some((s) => ['', '.', '..'].includes(s)),
    'Unsafe source ' + path,
  );
  if (Object.hasOwn(hashes, path)) return;
  const actual = spelling(root, path);
  requireThat(actual === undefined || actual === path, `Source ${path} is named ${actual} on disk`);
  const location = realpathSync(join(root, path));
  const rel = relative(root, location);
  requireThat(
    !isAbsolute(rel) && rel.split(sep)[0] !== '..' && statSync(location).isFile(),
    'Outside root or not a file ' + path,
  );
  hashes[path] = digest(readFileSync(location));
}

export function generate(input, rootDir, outDir, { linkExamples = false, sourceUrl } = {}) {
  const root = realpathSync(rootDir);
  const path = resolve(outDir);
  const out = join(realpathSync(dirname(path)), basename(path));
  fields(input, ['schemaVersion', 'project', 'revision', 'components', 'discovered'], 'inventory');
  const { project, revision, components, discovered } = input;
  requireThat(
    input.schemaVersion === 1 && text(project) && text(revision),
    'Expected schemaVersion 1, project and revision',
  );
  list(components, 'components', (c) => slug(c?.id));
  if (discovered !== undefined && !(Array.isArray(discovered) && !discovered.length))
    list(discovered, 'discovered');
  const hashes = Object.create(null),
    lexicon = Object.create(null),
    registry = Object.create(null);
  const ids = new Set(components.map((c) => c.id));
  requireThat(ids.size === components.length, 'Duplicate component id');
  requireThat(!ids.has('registry'), 'Reserved component id registry');
  const pages = [],
    parents = new Map(),
    gaps = {};
  for (const c of [...components].sort((a, b) => (a.id < b.id ? -1 : 1))) {
    const { id, name, type, owner, purpose, status, sources, example } = c;
    const classification = types.get(type);
    requireThat(classification, `${id}: unknown type ${type}`);
    const template = c.template ?? classification.template;
    requireThat(
      typeof template === 'string' && Object.hasOwn(profiles, template),
      'Unknown template for ' + id,
    );
    const prompts = { ...profiles[template] };
    for (const field of detailFields) if (Object.hasOwn(c, field) && !(field in prompts)) prompts[field] = '';
    fields(
      c,
      [
        'id',
        'name',
        'type',
        'owner',
        'purpose',
        'status',
        'sources',
        'example',
        'aliases',
        'labels',
        'children',
        'template',
        'surface',
        'delivery',
        'design',
        ...Object.keys(prompts),
      ],
      id,
    );
    requireThat(
      [name, owner, purpose].every(text) &&
        ['proposed', 'documented', 'implemented', 'deprecated'].includes(status),
      'Invalid identity or status for ' + id,
    );
    for (const key of ['surface', 'delivery', 'design'])
      if (key in c) requireThat(text(c[key]), 'Invalid ' + key + ' on ' + id);
    list(sources, id + '.sources');
    for (const path of sources) inventory(root, hashes, path);
    if ('example' in c) {
      requireThat(
        text(example) && /^[^#]+\.html?(?:#[a-zA-Z0-9_.:-]+)?$/.test(example),
        'Expected local HTML example for ' + id,
      );
      inventory(root, hashes, example.split('#')[0]);
    }
    if ('aliases' in c) list(c.aliases, id + '.aliases');
    // Text the product shows. Two controls may share it, so it never enters the lexicon.
    if ('labels' in c) list(c.labels, id + '.labels');
    for (const term of [id, name, ...(c.aliases ?? [])].map(terms)) {
      requireThat(!term.startsWith('id:'), 'Reserved term ' + term);
      requireThat(!lexicon[term] || lexicon[term] === id, 'Ambiguous term ' + term);
      lexicon[term] = id;
    }
    if ('children' in c) list(c.children, id + '.children', slug);
    for (const child of c.children ?? []) {
      requireThat(ids.has(child), 'Missing child ' + child + ' of ' + id);
      if (!parents.has(child)) parents.set(child, []);
      parents.get(child).push(id);
    }
    const questions = {};
    const details = {};
    for (const [field, prompt] of Object.entries(prompts)) {
      if (!(field in c)) {
        questions[field] = prompt;
        continue;
      }
      if (!text(c[field])) list(c[field], id + '.' + field);
      details[field] = c[field];
    }
    if (!example) questions.example = 'Where is a reproducible example of this component?';
    gaps[id] = Object.keys(questions);
    registry[id] = {
      name,
      type,
      family: classification.family,
      status,
      owner,
      record: 'component-' + id + '.json',
      sheet: 'component-' + id + '.html',
    };
    pages.push({
      id,
      name,
      type,
      ...classification,
      template,
      owner,
      purpose,
      status,
      sources,
      example,
      surface: c.surface,
      delivery: c.delivery,
      design: c.design,
      aliases: c.aliases ?? [],
      labels: c.labels ?? [],
      children: c.children ?? [],
      details,
      questions,
    });
  }
  const done = new Set(),
    visiting = new Set();
  function visit(id) {
    if (done.has(id)) return;
    requireThat(!visiting.has(id), 'Composition cycle at ' + id);
    visiting.add(id);
    for (const parent of parents.get(id) ?? []) visit(parent);
    visiting.delete(id);
    done.add(id);
  }
  for (const p of pages) {
    visit(p.id);
    p.usedBy = parents.get(p.id) ?? [];
  }
  const coverage = {
    declared: ids.size,
    missingFields: gaps,
    comparison:
      discovered === undefined
        ? null
        : {
            discovered: discovered.length,
            onlyDeclared: [...ids].filter((x) => !discovered.includes(x)).sort(),
            onlyDiscovered: discovered.filter((x) => !ids.has(x)).sort(),
          },
  };
  const manifest = {
    schemaVersion: 1,
    project,
    revision,
    inventorySha256: digest(encode(input)),
    registry,
    lexicon: sorted(lexicon),
    coverage: 'coverage.json',
    sources: 'sources.json',
    guide: 'index.html',
    contracts: 'agent-contracts.json',
  };
  const files = {
    'manifest.json': encode(manifest),
    'coverage.json': encode(coverage),
    'sources.json': encode(sorted(hashes)),
  };
  for (const p of pages) files[registry[p.id].record] = encode(p);
  files[manifest.contracts] = encode(resources(manifest, pages, taxonomy, files));
  for (const [file, bytes] of Object.entries(files))
    requireThat(Buffer.byteLength(bytes) <= 1024 * 1024, file + ' exceeds 1 MiB');
  const exampleUrl = linkExamples
    ? (example) => {
        const [path, anchor] = example.split('#');
        const local = relative(out, join(root, path));
        requireThat(!isAbsolute(local), 'Examples must share an output volume');
        return local.split(sep).map(encodeURIComponent).join('/') + (anchor ? '#' + anchor : '');
      }
    : null;
  Object.assign(files, render(manifest, pages, coverage, asset, exampleUrl, sourceUrl));
  // Build all bytes before creation. Refuse an existing destination, even an empty one.
  mkdirSync(out);
  for (const [name, body] of Object.entries(files)) writeFileSync(join(out, name), body, { flag: 'wx' });
  return manifest;
}
if (
  process.argv[1] &&
  existsSync(process.argv[1]) &&
  import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href
) {
  try {
    const [source, root, out, flag, ...extra] = process.argv.slice(2);
    requireThat(
      out && !extra.length && (!flag || flag === '--link-examples'),
      'Usage: node scripts/generate.mjs inventory.json source-root new-output-folder [--link-examples]',
    );
    const m = generate(parseInventory(readFileSync(source, 'utf8')), root, out, { linkExamples: !!flag });
    console.log(Object.keys(m.registry).length + ' sheets written to ' + realpathSync(out));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
