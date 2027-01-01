import './node-version.mjs';
// Moves the structure of each component out of its manifest into a parts record, <id>.parts.json, for a kit made before
// the records existed. The table from field to field is in docs/specs/manifest.md.
//
//   node scripts/move-structure.mjs           print what would move; change nothing
//   node scripts/move-structure.mjs --write   write the records and the shorter manifests
//
// Run it from the kit's parent folder. It writes all of them or none: a manifest whose structure would not come back the
// same stops it. What a manifest never said is "?" in the record and listed as "to decide"; manifests.mjs accepts it.
import fs from 'node:fs';
import path from 'node:path';
import { isDeepStrictEqual } from 'node:util';
import { fileURLToPath } from 'node:url';
import { openValues, problems } from './peers/ui-anatomy/scripts/parts-record.mjs';
import { readSources, recordOf } from './manifests.mjs';
import { holdsStructure, whole } from './structure.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

/**
 * One manifest of schema 1 as a manifest of schema 2 and its record.
 * @param {any} old @param {{ id: string, group: string, condition: string }[]} matrix  The states of references/states.json.
 */
export function move(old, matrix) {
  const { role, focus, tabindex, formAssociated, states: painted, element, parts, ...rest } = old, known = Object.fromEntries(matrix.map((s) => [s.id, s]));
  /** @type {Record<string, any>} */
  const states = Object.fromEntries(painted.filter((/** @type {string} */ id) => known[id]?.group !== 'interaction').map((/** @type {string} */ id) => [id, { part: 'root', source: known[id]?.condition ?? '' }]));
  /** A condition such as "type is submit" is a state of the root; any other wording is left to decide. @param {string} text */
  const stateOf = (text) => {
    const [, attribute, value] = /^([a-z][a-z-]*) is ([a-z][a-z-]*)$/.exec(text) ?? [];
    if (!attribute) return '?';
    states[value] = { part: 'root', source: `[${attribute}=${value}]` };
    return value;
  };
  const structure = Object.fromEntries(Object.entries(parts).map(([name, /** @type {any} */ p]) => {
    if (name === 'root') return [name, { element: element ?? `ui-${old.id}`, owner: 'page', role, name: '?', content: '?', ...(tabindex === null ? {} : { attrs: { tabindex: { value: String(tabindex), owner: 'component' } } }) }];
    if (p.kind === 'pseudo') return [name, { element: p.pseudo, owner: 'component', role: null, name: 'none', content: 'none', in: '?', count: '?' }];
    if (p.kind === 'author') return [name, { element: '*', owner: 'page', role: '?', name: '?', content: '?', in: '?', count: '?' }];
    const { role: given = null, ...attrs } = p.attrs ?? {};
    return [name, {
      element: p.tag, owner: 'component', role: given, name: '?', content: '?', in: p.lazy ? '?' : 'root', at: p.at,
      ...(p.lazy ? { lazy: true, count: '?' } : {}), ...(p.when ? { when: stateOf(p.when) } : {}),
      ...(Object.keys(attrs).length ? { attrs: Object.fromEntries(Object.entries(attrs).map(([key, value]) => [key, { value }])) } : {}),
    }];
  }));
  const record = {
    focus: focus === 'none' ? '?' : 'root', label: '?', form: formAssociated ? 'root' : '?',
    ...(Object.keys(states).length ? { states } : {}), parts: structure,
  };
  /** @type {Record<string, any>} */
  const manifest = {};
  for (const [key, value] of Object.entries(old)) {
    if (key === 'schema') manifest.schema = 2;
    else if (key === 'role') manifest.record = recordOf(old.id);
    else if (key === 'states') manifest.interaction = painted.filter((/** @type {string} */ id) => known[id]?.group === 'interaction');
    else if (key === 'parts') manifest.parts = Object.fromEntries(Object.entries(parts).map(([name, { material, note }]) => [name, { material, note }]));
    else if (key in rest) manifest[key] = value;
  }
  return { manifest, record };
}

/** What two forms of one manifest say differently. The words of a condition and the order of the states may change. @param {any} old @param {any} now */
export function lost(old, now) {
  const plain = (/** @type {any} */ m) => {
    const { schema, states, parts, ...rest } = m, conditions = new Set(Object.values(now.parts).map((p) => p.when));
    return { ...rest, states: states.filter((/** @type {string} */ id) => old.states.includes(id) || !conditions.has(id)).sort(), parts: Object.fromEntries(Object.entries(parts).map(([name, { when, ...part }]) => [name, { ...part, when: !!when }])) };
  };
  const a = plain(old), b = plain(now);
  return [...new Set([...Object.keys(a), ...Object.keys(b)])].filter((key) => !isDeepStrictEqual(a[key], b[key]));
}

const isMain = () => { try { return fs.realpathSync(process.argv[1]) === fileURLToPath(import.meta.url) } catch { return false } };
if (isMain()) {
  const args = process.argv.slice(2), write = args.includes('--write');
  if (args.some((a) => a !== '--write')) { console.error('usage: node scripts/move-structure.mjs [--write]'); process.exit(2); }
  const matrix = JSON.parse(fs.readFileSync(path.join(root, 'references/states.json'), 'utf8')).states;
  const files = /** @type {[string, any][]} */ ([]), wrong = [];
  let moved = 0;
  for (const [id, { manifest: old, record: there }] of Object.entries(readSources())) {
    if (!holdsStructure(old)) continue;
    const { manifest, record } = move(old, matrix), folder = `kit/components/${id}`;
    const stops = there ? [`${recordOf(id)} is there already`] : problems(record);
    if (!stops.length) stops.push(...lost(old, whole(manifest, record)).map((field) => `the record cannot hold its ${field}`));
    wrong.push(...stops.map((why) => `ERROR ${folder}/${id}.manifest.json: ${why}`));
    files.push([`${folder}/${recordOf(id)}`, record], [`${folder}/${id}.manifest.json`, manifest]);
    moved++;
    const states = Object.keys(record.states ?? {}).map((name) => `the part that shows ${name}`);
    console.log(`${folder}: ${Object.keys(record.parts).length} part(s) to ${recordOf(id)}; to decide: ${[...openValues(record), ...states].join(', ')}`);
  }
  for (const line of wrong) console.log(line);
  if (write && !wrong.length) for (const [file, value] of files) fs.writeFileSync(path.join(root, file), JSON.stringify(value, null, 2) + '\n');
  if (!moved) console.log('nothing to move: every manifest names its parts record');
  else if (wrong.length) console.log(`${wrong.length} problem(s); nothing was written`);
  else console.log(write ? `moved the structure of ${moved} component(s)` : `nothing was written; "node scripts/move-structure.mjs --write" moves the structure of ${moved} component(s)`);
  process.exit(wrong.length ? 1 : 0);
}
