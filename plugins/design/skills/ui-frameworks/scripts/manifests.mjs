import './node-version.mjs';
// Checks every component manifest against references/manifest.schema.json, the parts record it names against the format
// of ui-anatomy, and both against the rules of docs/specs/manifest.md, and writes kit/registry.json, the generated index of the components.
//
//   node scripts/manifests.mjs           check the manifests, then write the registry and kit/styles/kit.css
//   node scripts/manifests.mjs --check   exit 1 if a manifest breaks a rule or the registry is stale
//
// A kit from before the parts records gets one message with the command that moves it, scripts/move-structure.mjs.
//
// In a kit create-kit made, kit/kit.json names its one target: the files of the others are not asked for, and the
// registry and kit.css name the files that target has.
//
// Each problem names the rule it breaks (H1 to H16). scripts/check-structure.mjs runs the rules about
// the structure on copies with one of them broken at a time.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { problems as recordProblems } from './peers/ui-anatomy/scripts/parts-record.mjs';
import { holdsStructure, whole } from './structure.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const PREFIX = 'ui';
/** The files a component built for the Web Components target has (D48). */
const FILES = (m) => (m.kind === 'recipe' ? [`${m.id}.css`, `${m.id}.manifest.json`] : [`${m.id}.class.js`, `${m.id}.js`, `${m.id}.props.js`, `${m.id}.css`, `${m.id}.manifest.json`]);
/** The parts record of a component, beside its manifest. @param {string} id */
export const recordOf = (id) => `${id}.parts.json`;
/** The framework targets whose files the checker knows, and the files a built component has in each (X10). */
export const TARGET_FILES = { targets: ['react', 'svelte'], files: (/** @type {string} */ id, /** @type {string} */ target = 'react') => [target === 'svelte' ? `${id}.svelte` : `${id}.js`, `${id}.css`] };
/** The fields a consumer routes by. The registry keeps each one unchanged (H11). */
export const ROUTING = ['kind', 'family', 'stratum', 'role', 'focus'];

// ---------- the subset of JSON Schema the manifest schema uses ----------
const typeOf = (v) => (v === null ? 'null' : Array.isArray(v) ? 'array' : Number.isInteger(v) ? 'integer' : typeof v);
/**
 * @param {any} value @param {any} schema @param {any} rootSchema @param {string} at
 * @returns {string[]} One message per violation, each starting with the path of the value.
 */
export function validate(value, schema, rootSchema = schema, at = '') {
  if (schema.$ref) return validate(value, schema.$ref.split('/').slice(1).reduce((s, key) => s[key], rootSchema), rootSchema, at);
  const out = [];
  const where = at || '(the manifest)';
  const type = typeOf(value);
  if (schema.type) {
    const allowed = [].concat(schema.type);
    if (!allowed.includes(type) && !(type === 'integer' && allowed.includes('number'))) return [`${where}: is ${type}, not ${allowed.join(' or ')}`];
  }
  if ('const' in schema && value !== schema.const) out.push(`${where}: is ${JSON.stringify(value)}, not ${JSON.stringify(schema.const)}`);
  if (schema.enum && !schema.enum.includes(value)) out.push(`${where}: ${JSON.stringify(value)} is not one of ${schema.enum.join(', ')}`);
  if (type === 'string') {
    if (schema.pattern && !new RegExp(schema.pattern).test(value)) out.push(`${where}: "${value}" does not match ${schema.pattern}`);
    if (schema.minLength && value.length < schema.minLength) out.push(`${where}: shorter than ${schema.minLength} characters`);
  }
  if (type === 'array') {
    if (schema.minItems && value.length < schema.minItems) out.push(`${where}: fewer than ${schema.minItems} item(s)`);
    if (schema.uniqueItems && new Set(value.map((v) => JSON.stringify(v))).size !== value.length) out.push(`${where}: an item is listed twice`);
    if (schema.items) value.forEach((item, i) => out.push(...validate(item, schema.items, rootSchema, `${at}[${i}]`)));
  }
  if (type === 'object') {
    for (const key of schema.required ?? []) if (!(key in value)) out.push(`${where}: the field "${key}" is missing`);
    for (const [key, item] of Object.entries(value)) {
      const here = at ? `${at}.${key}` : key;
      if (schema.propertyNames?.pattern && !new RegExp(schema.propertyNames.pattern).test(key)) out.push(`${here}: the name does not match ${schema.propertyNames.pattern}`);
      if (schema.properties?.[key]) out.push(...validate(item, schema.properties[key], rootSchema, here));
      else if (schema.additionalProperties === false) out.push(`${here}: the schema has no such field`);
      else if (typeof schema.additionalProperties === 'object') out.push(...validate(item, schema.additionalProperties, rootSchema, here));
    }
  }
  return out;
}

// ---------- reading the kit ----------
/** A file named from the project root, kit/…, in the kit folder that holds it. create-kit passes the folder it writes. */
const KIT = path.join(root, 'kit');
const inKit = (file, kit) => path.join(kit, file.replace(/^kit\//, ''));
/**
 * What create-kit recorded: the one target of the kit, and the components its manifests use that were not copied.
 * Null for the whole kit, which has every target.
 * @returns {{ target: string, notCopied?: string[] } | null}
 */
export function made(kit = KIT) {
  const file = path.join(kit, 'kit.json');
  return fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, 'utf8')) : null;
}
export const schema = () => JSON.parse(fs.readFileSync(path.join(root, 'references/manifest.schema.json'), 'utf8'));
const readJson = (file) => JSON.parse(fs.readFileSync(file, 'utf8'));
/** One component's manifest and its record, which is undefined when the file is not there. @param {string} dir @param {string} id */
function source(dir, id) {
  const file = path.join(dir, id, recordOf(id));
  return { manifest: readJson(path.join(dir, id, `${id}.manifest.json`)), record: fs.existsSync(file) ? readJson(file) : undefined };
}
const idsIn = (dir) => fs.readdirSync(dir).filter((id) => fs.existsSync(path.join(dir, id, `${id}.manifest.json`)));
/** Every manifest with its record, as written, by the name of its folder. @returns {Record<string, { manifest: any, record: any }>} */
export function readSources(kit = KIT) {
  const dir = path.join(kit, 'components');
  return Object.fromEntries(idsIn(dir).map((id) => [id, source(dir, id)]));
}
/** One manifest with the structure of its record. @param {string} dir The components folder. @param {string} id */
export function readManifest(dir, id) {
  const { manifest, record } = source(dir, id);
  if (!record && !holdsStructure(manifest)) throw new Error(`${id}.manifest.json has no parts record ${recordOf(id)} beside it; run node scripts/manifests.mjs --check`);
  return whole(manifest, record);
}
/** @returns {Record<string, any>} Every manifest with the structure of its record, by the name of its folder. */
export function readManifests(kit = KIT) {
  const dir = path.join(kit, 'components');
  return Object.fromEntries(idsIn(dir).map((id) => [id, readManifest(dir, id)]));
}
/** What the rules need from the rest of the kit. A test passes its own, to break one thing at a time. */
export function context() {
  const dir = path.join(root, 'kit/components'), behaviours = path.join(root, 'kit/behaviours');
  return {
    made: made(),
    /** The states of the matrix, id to group. */
    states: Object.fromEntries(readJson(path.join(root, 'references/states.json')).states.map((s) => [s.id, s.group])),
    // A copied kit of components that mount none has no such folder.
    behaviours: (fs.existsSync(behaviours) ? fs.readdirSync(behaviours) : []).filter((f) => f.endsWith('.js')).map((f) => f.slice(0, -3)),
    files: (id) => (fs.existsSync(path.join(dir, id)) ? fs.readdirSync(path.join(dir, id)) : []),
    /** The files of a component in a framework target's folder, kit/<target>/<id>/. @param {string} target @param {string} id */
    targetFiles: (target, id) => (fs.existsSync(path.join(root, 'kit', target, id)) ? fs.readdirSync(path.join(root, 'kit', target, id)) : []),
  };
}

// ---------- the rules ----------
/**
 * @param {Record<string, { manifest: any, record: any }>} sources  By folder name.
 * @param {ReturnType<typeof context>} kit
 * @returns {{ rule: string, id: string, message: string }[]}
 */
export function check(sources, kit = context()) {
  const problems = [];
  const shape = schema();
  // Relations are read from every manifest, also from one whose own rules are broken.
  const manifests = Object.fromEntries(Object.entries(sources).map(([id, { manifest }]) => [id, manifest]));
  /** Whether the kit has this target: a kit made for one target has no files of the others. */
  const has = (target) => !kit.made || kit.made.target === target;
  for (const [folder, { manifest, record }] of Object.entries(sources)) {
    const fail = (rule, message) => problems.push({ rule, id: folder, message });
    if (manifest.id !== folder) fail('H1', `the id is "${manifest.id}", but the folder and the file are named "${folder}"`);
    const broken = validate(manifest, shape);
    for (const message of broken) fail('H2', message);
    const file = recordOf(folder);
    const unsound = manifest.record !== file ? [`the record is "${manifest.record}", but the record of this component is ${file}`]
      : !record ? [`the parts record ${file} is missing`]
        : recordProblems(record).map((message) => `${file}: ${message}`);
    for (const message of unsound) fail('H16', message);
    if (broken.length || unsound.length) continue; // the rules below read fields a schema has just refused
    const apart = [...Object.keys(manifest.parts).filter((name) => !record.parts[name]).map((name) => `the part "${name}" is not in ${file}`),
      ...Object.keys(record.parts).filter((name) => !manifest.parts[name]).map((name) => `${file} has the part "${name}", which the manifest does not list`)];
    for (const message of apart) fail('H9', message);
    if (apart.length) continue;
    const m = whole(manifest, record), structure = record.parts;

    // A style-only recipe is for a native element, which takes focus by itself and is given no tabindex.
    if (m.kind === 'recipe' ? m.tabindex !== null || !/^[a-z][a-z0-9]*$/.test(m.element) || m.formAssociated || m.behaviours.length || Object.keys(m.attributes).some((name) => m.attributes[name].kind !== 'variant') : structure.root.element !== `${PREFIX}-${folder}`) fail('H15', m.kind === 'recipe' ? 'a style-only recipe names its native element, and has no tabindex, no behaviour, no form association and no attribute other than a variant' : `the root is "${structure.root.element}", not ${PREFIX}-${folder}; only a style-only recipe has a native element`);
    if (m.tabindex !== null && (m.focus !== 'own' || !Number.isInteger(m.tabindex))) fail('H3', `the root has tabindex ${JSON.stringify(structure.root.attrs.tabindex.value)} and focus is on ${record.focus ?? 'no part'}; a root with a tabindex, a whole number, takes focus`);
    for (const state of manifest.interaction) if (kit.states[state] !== 'interaction') fail('H4', `the state "${state}" is no state of the group interaction in the state matrix`);
    for (const state of Object.keys(record.states ?? {})) {
      if (kit.states[state] === 'interaction') fail('H4', `the state "${state}" belongs in interaction of the manifest: no attribute of the markup says it`);
      else if (!kit.states[state] && !Object.values(structure).some((p) => [p, ...Object.values(p.relations ?? {})].some(({ when }) => when === state))) fail('H4', `the state "${state}" is not in the state matrix, and no part or relation is there only while it holds`);
    }
    for (const [name, a] of Object.entries(m.attributes)) {
      if (a.state && !m.states.includes(a.state)) fail('H4', `the attribute "${name}" sets the state "${a.state}", which the manifest does not list`);
      if ((a.type === 'enum') !== Array.isArray(a.values)) fail('H5', `the attribute "${name}" has type ${a.type} ${a.values ? 'and' : 'but no'} values; values go with type enum, and only with it`);
      if (a.type === 'enum' && a.values && !a.values.includes(a.default)) fail('H5', `the default of "${name}" is not one of its values`);
    }
    for (const name of m.resets) if (!(name in m.attributes)) fail('H6', `resets names "${name}", which is not an attribute`);
    if (m.resets.length && !m.formAssociated) fail('H6', 'resets is set, but the component is not form-associated');
    for (const token of m.tokens) if (!token.startsWith(`--${m.id}-`)) fail('H7', `the token ${token} does not start with --${m.id}-`);
    // A style-only recipe has the same files in every target (D93).
    const web = m.targets['web-components'] === 'built' && (has('web-components') || m.kind === 'recipe');
    // A component that is only planned may name a behaviour that is still to be written.
    if (web) for (const name of m.behaviours) if (!kit.behaviours.includes(name)) fail('H8', `the behaviour "${name}" has no file in kit/behaviours`);
    for (const [name, p] of Object.entries(m.parts)) {
      if (p.kind === 'element' && !(/^[a-z][a-z0-9]*$/.test(p.tag) && ['start', 'end'].includes(p.at))) fail('H9', `the component creates the part "${name}", so its record needs one tag and a place, start or end`);
    }

    for (const [name, p] of Object.entries(manifest.parts)) if (p.roleBy && !(structure[name].role && ['root', 'element'].includes(m.parts[name].kind))) fail('H9', `the part "${name}" has roleBy, which is for the root or a part the component creates, with a role in the record`);

    // Relations: a family is led by the component it is named for; uses points outside it; writes stays inside both.
    const lead = manifests[m.family];
    if (!lead) fail('H10', `the family "${m.family}" is not the id of a component`);
    else if (lead.family !== m.family) fail('H10', `the family "${m.family}" is led by a component of the family "${lead.family}"`);
    for (const other of m.uses ?? []) {
      if (!manifests[other] && kit.made?.notCopied?.includes(other)) continue;
      if (!manifests[other]) fail('H10', `uses names "${other}", which is not a component`);
      else if (manifests[other].family === m.family) fail('H10', `uses names "${other}", which is in the same family; the family already says so`);
    }
    for (const other of Object.keys(m.writes ?? {})) {
      const known = other === m.id || (m.uses ?? []).includes(other) || manifests[other]?.family === m.family;
      if (!known) fail('H10', `writes names "${other}", which is neither this component, nor in its family, nor in uses`);
    }

    if (web) {
      const have = kit.files(folder);
      for (const file of FILES(m)) if (!have.includes(file)) fail('H11', `the Web Components target is marked built, but ${file} is missing`);
    }
    // A framework target marked built has its component and its generated recipe (docs/specs/targets.md, X10).
    for (const target of TARGET_FILES.targets) {
      if (m.targets[target] !== 'built' || !has(target)) continue;
      const have = kit.targetFiles?.(target, folder) ?? [];
      for (const file of TARGET_FILES.files(folder, target)) if (!have.includes(file)) fail('X10', `the ${target} target is marked built, but kit/${target}/${folder}/${file} is missing`);
    }
  }
  return problems;
}

// ---------- the registry ----------
/** The modules a defining module loads, itself included, as paths from the project root. */
function modules(entry, kit) {
  const seen = new Set();
  const visit = (file) => {
    if (seen.has(file) || !fs.existsSync(inKit(file, kit))) return;
    seen.add(file);
    for (const m of fs.readFileSync(inKit(file, kit), 'utf8').matchAll(/(?:^|\n)\s*import\s[^'"]*?from\s*['"](\.[^'"]+)['"]/g)) visit(path.posix.join(path.posix.dirname(file), m[1]));
  };
  visit(entry);
  return [...seen].sort();
}
/** The recipe of a component and the module that defines it, as paths from the project root, in the target the kit has. */
function filesOf(m, kit) {
  const target = made(kit)?.target;
  const framework = target && target !== 'web-components' && m.kind !== 'recipe';
  const base = framework ? `kit/${target}/${m.id}/${m.id}` : `kit/components/${m.id}/${m.id}`;
  return { recipe: `${base}.css`, module: `${base}.${framework && target === 'svelte' ? 'svelte' : 'js'}` };
}
/** The shared stylesheets the kit's index loads; a framework target needs native.css too (X11). */
function sharedOf(kit) {
  const target = made(kit)?.target;
  return ['reset.css', ...(target && target !== 'web-components' ? ['native.css'] : []), 'tokens.css', 'icons.css'].filter((f) => fs.existsSync(path.join(kit, 'styles', f)));
}
/** @param {Record<string, any>} manifests @param {string} [kit]  The kit folder. */
export function registry(manifests, kit = KIT) {
  const ids = Object.keys(manifests).sort();
  const families = {};
  for (const id of ids) (families[manifests[id].family] ??= []).push(id);
  const components = ids.map((id) => {
    const m = manifests[id];
    const dir = `kit/components/${id}`;
    /** Who writes which attribute on this component's root: the other side of every `writes`. */
    const writtenBy = Object.fromEntries(ids.filter((other) => other !== id && manifests[other].writes?.[id]).map((other) => [other, manifests[other].writes[id]]));
    return {
      id, ...Object.fromEntries(ROUTING.map((field) => [field, m[field]])),
      summary: m.summary, ...(m.kind === 'recipe' ? { element: m.element, selector: `[data-${PREFIX}="${id}"]` } : { tag: `${PREFIX}-${id}` }), path: `${dir}/${id}.manifest.json`,
      targets: m.targets,
      with: [...families[m.family].filter((other) => other !== id), ...(m.uses ?? [])],
      ...(Object.keys(writtenBy).length ? { writtenBy } : {}),
      // A component that is only planned has no files yet, so it lists none.
      styles: [filesOf(m, kit).recipe].filter((file) => fs.existsSync(inKit(file, kit))),
      modules: modules(filesOf(m, kit).module, kit),
    };
  });
  return {
    generated: 'By scripts/manifests.mjs from kit/components/*/*.manifest.json. Do not edit; run node scripts/manifests.mjs.',
    schema: 1,
    prefix: PREFIX,
    shared: { styles: sharedOf(kit).filter((f) => f !== 'icons.css').map((f) => `kit/styles/${f}`), index: 'kit/styles/kit.css' },
    families,
    components,
  };
}
export const render = (manifests, kit = KIT) => JSON.stringify(registry(manifests, kit), null, 2) + '\n';
/** kit/styles/kit.css, the one stylesheet a page links (D49): the shared stylesheets, then every recipe. */
export function index(manifests, kit = KIT) {
  const target = made(kit)?.target;
  const shared = sharedOf(kit).map((f) => `./${f}`);
  const recipes = Object.keys(manifests).sort().map((id) => filesOf(manifests[id], kit).recipe).filter((file) => fs.existsSync(inKit(file, kit))).map((file) => file.replace(/^kit\//, '../'));
  return `@layer reset, base, tokens, recipes, utilities;\n\n/* The kit's index (D49). Link this file ahead of any kit script.\n   Generated by scripts/manifests.mjs from the components that exist${target ? `, for the ${target} target` : ''}. Do not edit. */\n${[...shared, ...recipes].map((f) => `@import '${f}';`).join('\n')}\n`;
}

const isMain = () => { try { return fs.realpathSync(process.argv[1]) === fileURLToPath(import.meta.url) } catch { return false } };
if (isMain()) {
  const onlyCheck = process.argv.includes('--check');
  const sources = readSources();
  const old = Object.values(sources).filter(({ manifest }) => holdsStructure(manifest)).length;
  if (old) {
    console.log(`ERROR kit/components: ${old} manifest(s) still hold the structure of their component, which now has a file of its own, <id>.parts.json. "node scripts/move-structure.mjs" shows what would move and changes nothing; "node scripts/move-structure.mjs --write" moves it.\n1 problem(s)`);
    process.exit(1);
  }
  const problems = check(sources), manifests = problems.length ? {} : readManifests();
  for (const p of problems) console.log(`ERROR kit/components/${p.id}/${p.id}.manifest.json ${p.rule}: ${p.message}`);
  if (!problems.length) {
    // --registry <file> holds another file against the manifests, so a test can show a stale one without touching the real one.
    const other = process.argv.includes('--registry') ? path.resolve(process.argv[process.argv.indexOf('--registry') + 1]) : null;
    for (const [file, wanted] of [['kit/registry.json', render(manifests)], ['kit/styles/kit.css', index(manifests)]]) {
      const target = other && file.endsWith('.json') ? other : path.join(root, file);
      const current = fs.existsSync(target) ? fs.readFileSync(target, 'utf8') : null;
      if (current === wanted) continue;
      if (onlyCheck) { console.log(`ERROR ${file} H12: it is ${current === null ? 'missing' : 'stale'}; run node scripts/manifests.mjs`); problems.push({ rule: 'H12', id: '', message: '' }); }
      else { fs.writeFileSync(target, wanted); console.log(`wrote ${file}`); }
    }
  }
  console.log(problems.length ? `${problems.length} problem(s)` : `${Object.keys(sources).length} manifest(s) follow the schema and the rules${onlyCheck ? ', and the registry matches them' : ''}`);
  process.exit(problems.length ? 1 : 0);
}
