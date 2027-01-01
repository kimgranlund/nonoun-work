#!/usr/bin/env node
import './node-version.mjs';
// Holds the structure of the kit's components: the rules between a manifest and its parts record, the command that moves
// an older kit, and with a browser each component on its page against its record, by the checker of ui-anatomy.
//
//   node scripts/check-structure.mjs                                        the rules and the command, no browser
//   node scripts/check-structure.mjs <project> [chromium,firefox,webkit]    those, then every component on its page
//
// <project> is a folder whose node_modules has playwright and the browsers. The pages and the known differences are in
// scripts/structure-pages.mjs. Exit 0: all hold. 1: a case or a component does not. 2: a wrong argument or no browser.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { isDeepStrictEqual } from 'node:util';
import { fileURLToPath } from 'node:url';
import { CannotRun, launch, playwrightFrom } from './peers/ui-anatomy/scripts/page-check.mjs';
import { partsOn } from './peers/ui-anatomy/scripts/parts-page.mjs';
import { comparePage, openValues, partsOnPage, selectorsFor } from './peers/ui-anatomy/scripts/parts-record.mjs';
import { createKit } from './create-kit.mjs';
import { check, context, readSources, recordOf } from './manifests.mjs';
import { pages } from './structure-pages.mjs';
import { whole } from './structure.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
let bad = 0;
const report = (/** @type {boolean} */ ok, /** @type {string} */ what, /** @type {unknown} */ detail = '') => {
  if (!ok) bad++;
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${what}${ok || !detail ? '' : `: ${typeof detail === 'string' ? detail : JSON.stringify(detail)}`}`);
};

// ---------- the rules between a manifest and its record ----------
/** [what is broken, in which component, how, the rule and the words that must be reported, alone] */
const RULES = /** @type {[string, string, (source: { manifest: any, record: any }) => void, string, string][]} */ ([
  ['a structural field in the manifest too', 'button', ({ manifest }) => { manifest.role = 'button'; }, 'H2', 'role: the schema has no such field'],
  ['a structural field of a part in the manifest too', 'button', ({ manifest }) => { manifest.parts.submit.tag = 'button'; }, 'H2', 'parts.submit.tag: the schema has no such field'],
  ['a record of another name', 'button', ({ manifest }) => { manifest.record = 'key.parts.json'; }, 'H16', 'the record is "key.parts.json", but the record of this component is button.parts.json'],
  ['no record', 'button', (source) => { source.record = undefined; }, 'H16', 'the parts record button.parts.json is missing'],
  ['a record that breaks its format', 'date-field', ({ record }) => { record.parts.input.relations = { 'aria-details': { to: 'popup' } }; }, 'H16', 'date-field.parts.json: the name "aria-details"'],
  ['a part the record lacks', 'button', ({ manifest }) => { manifest.parts.icon = { material: null, note: 'x' }; }, 'H9', 'the part "icon" is not in button.parts.json'],
  ['a part the manifest lacks', 'button', ({ manifest }) => { delete manifest.parts.submit; }, 'H9', 'button.parts.json has the part "submit", which the manifest does not list'],
  ['a created part of two tags', 'button', ({ record }) => { record.parts.submit.element = 'button input'; }, 'H9', 'creates the part "submit", so its record needs one tag and a place'],
  ['a created part with no place', 'button', ({ record }) => { delete record.parts.submit.at; }, 'H9', 'creates the part "submit", so its record needs one tag and a place'],
  ['a created part after another', 'date-field', ({ record }) => { record.parts.toggle.at = 'after input'; }, 'H9', 'creates the part "toggle", so its record needs one tag and a place'],
  ['roleBy with no role', 'tabs', ({ manifest }) => { manifest.parts.root.roleBy = 'class'; }, 'H9', 'the part "root" has roleBy'],
  ['roleBy on a part of the author', 'combobox', ({ manifest }) => { manifest.parts.input.roleBy = 'class'; }, 'H9', 'the part "input" has roleBy'],
  ['a component whose root is another element', 'button', ({ record }) => { record.parts.root.element = 'button'; }, 'H15', 'the root is "button", not ui-button'],
  ['a recipe for two elements', 'badge', ({ record }) => { record.parts.root.element = 'span b'; }, 'H15', 'a style-only recipe names its native element'],
  ['a recipe with a tabindex', 'link', ({ record }) => { record.parts.root.attrs = { tabindex: { value: '0' } }; }, 'H15', 'has no tabindex'],
  ['a recipe that submits a value', 'badge', ({ record }) => { record.form = 'root'; }, 'H15', 'no form association'],
  ['a tabindex on a root that takes no focus', 'button', ({ record }) => { record.focus = null; }, 'H3', 'the root has tabindex "0" and focus is on no part'],
  ['a tabindex that is no number', 'button', ({ record }) => { record.parts.root.attrs.tabindex.value = 'first'; }, 'H3', 'the root has tabindex "first"'],
  ['a state of the markup in interaction', 'badge', ({ manifest }) => { manifest.interaction = ['open']; }, 'H4', 'the state "open" is no state of the group interaction'],
  ['an interaction state in the record', 'badge', ({ record }) => { record.states = { hover: { part: 'root', source: ':hover' } }; }, 'H4', 'the state "hover" belongs in interaction of the manifest'],
  ['a state nobody knows', 'badge', ({ record }) => { record.states = { fresh: { part: 'root', source: '.fresh' } }; }, 'H4', 'the state "fresh" is not in the state matrix'],
  ['an attribute whose state is in neither file', 'button', ({ record }) => { delete record.states.disabled; }, 'H4', 'the attribute "disabled" sets the state "disabled"'],
]);

function rules() {
  const sources = readSources(), kit = context();
  report(!check(sources, kit).length, 'the kit follows the rules', check(sources, kit));
  for (const [what, id, change, rule, words] of RULES) {
    const copy = structuredClone(sources);
    change(copy[id]);
    const found = check(copy, kit);
    report(found.length === 1 && found[0].id === id && found[0].rule === rule && found[0].message.includes(words), `rule ${rule}: ${what}`, found);
  }
}

/** The structure of four manifests as schema 1 had it, written out: what the join must give back. */
const JOINED = /** @type {Record<string, any>} */ ({
  button: {
    role: 'button', focus: 'own', tabindex: 0, formAssociated: true, states: ['hover', 'focus-visible', 'active', 'disabled', 'submit'], element: undefined,
    parts: { root: { kind: 'root' }, submit: { kind: 'element', tag: 'button', at: 'end', lazy: true, attrs: { type: 'submit', hidden: '', tabindex: '-1' }, when: 'submit' } },
  },
  link: { role: null, focus: 'own', tabindex: null, formAssociated: false, states: ['hover', 'focus-visible', 'active', 'current'], element: 'a', parts: { root: { kind: 'root' } } },
  toast: { role: null, focus: 'none', tabindex: null, formAssociated: false, states: ['open'], element: undefined, parts: { root: { kind: 'root' }, icon: { kind: 'author' }, close: { kind: 'author' } } },
  tab: { role: 'tab', focus: 'roving', tabindex: null, formAssociated: false, states: ['hover', 'focus-visible', 'active', 'selected', 'disabled'], element: undefined, parts: { root: { kind: 'root' } } },
});

function joining() {
  const sources = readSources();
  for (const [id, wanted] of Object.entries(JOINED)) {
    const { role, focus, tabindex, formAssociated, states, element, parts } = whole(sources[id].manifest, sources[id].record);
    const got = { role, focus, tabindex, formAssociated, states, element, parts: Object.fromEntries(Object.entries(parts).map(([name, /** @type {any} */ { material, note, ...rest }]) => [name, rest])) };
    report(isDeepStrictEqual(got, wanted), `the join gives the structure of ${id}`, got);
  }
}

// ---------- a kit from before the records ----------
/** A manifest as schema 1 had it: the structure in the manifest itself. @param {any} manifest @param {any} record */
function before(manifest, record) {
  const old = { ...whole(manifest, record), schema: 1 }, conditions = new Set(Object.values(record.parts).map((p) => p.when));
  old.states = old.states.filter((/** @type {string} */ id) => !conditions.has(id));
  if (old.parts.submit) old.parts.submit.when = 'type is submit';
  return old;
}
const text = (/** @type {string} */ dir) => Object.fromEntries(fs.readdirSync(dir, { recursive: true, withFileTypes: true }).filter((e) => e.isFile()).map((e) => path.join(e.parentPath, e.name)).sort().map((file) => [path.relative(dir, file), fs.readFileSync(file, 'utf8')]));

function moving() {
  const project = fs.mkdtempSync(path.join(os.tmpdir(), 'check-structure-')), kit = path.join(project, 'kit');
  const node = (/** @type {string[]} */ ...args) => { const { status, stdout, stderr } = spawnSync(process.execPath, args, { cwd: project, encoding: 'utf8' }); return { status, out: stdout + stderr }; };
  try {
    for (const folder of ['scripts', 'references']) fs.cpSync(path.join(root, folder), path.join(project, folder), { recursive: true });
    createKit({ destination: kit, components: ['button', 'calendar', 'tabs', 'link', 'date-field'] });
    const fresh = text(kit), ids = Object.keys(readSources(kit)), at = (/** @type {string} */ id, /** @type {string} */ file) => path.join(kit, 'components', id, file);
    report(ids.length === 8 && ids.every((id) => fs.existsSync(at(id, recordOf(id)))), 'a created kit has the record of each component', ids);
    report(node('scripts/manifests.mjs', '--check').status === 0, 'a created kit passes manifests.mjs --check');
    const none = node('scripts/move-structure.mjs', '--write');
    report(none.status === 0 && none.out === 'nothing to move: every manifest names its parts record\n' && isDeepStrictEqual(text(kit), fresh), 'a created kit has nothing to move', none);
    fs.rmSync(at('link', 'link.parts.json'));
    const gone = node('scripts/manifests.mjs', '--check');
    report(gone.status === 1 && gone.out === 'ERROR kit/components/link/link.manifest.json H16: the parts record link.parts.json is missing\n1 problem(s)\n', 'a missing record is one problem of manifests.mjs', gone);
    const lint = node('scripts/lint-recipes.mjs');
    report(lint.status === 1 && lint.out.includes('link.manifest.json has no parts record link.parts.json beside it'), 'a script that needs a missing record names it', lint);

    // The same kit as an earlier version made it. A project's own component says a condition in its own words.
    for (const [id, { manifest, record }] of Object.entries(readSources())) {
      if (!ids.includes(id)) continue;
      const old = before(manifest, record);
      if (id === 'date-field') old.parts.toggle.when = 'the input can be changed';
      if (id === 'tab') old.states.reverse(); // the order never meant anything
      fs.writeFileSync(at(id, `${id}.manifest.json`), JSON.stringify(old, null, 2) + '\n');
      fs.rmSync(at(id, recordOf(id)), { force: true });
    }
    const old = text(kit), told = node('scripts/manifests.mjs', '--check'), run = node('scripts/manifests.mjs');
    report(told.status === 1 && told.out.split('\n').length === 3 && told.out.startsWith('ERROR kit/components: 8 manifest(s)') && told.out.includes('"node scripts/move-structure.mjs --write" moves it'), 'an older kit gets one message that names the command', told);
    report(isDeepStrictEqual(run, told), 'the same without --check', run);
    report(node('scripts/props.mjs', '--check').status === 0 && node('scripts/lint-recipes.mjs').status === 0, 'the other scripts still read an older kit');
    const dry = node('scripts/move-structure.mjs');
    report(dry.status === 0 && dry.out.includes('nothing was written; "node scripts/move-structure.mjs --write" moves the structure of 8 component(s)') && dry.out.includes('kit/components/button: 2 part(s) to button.parts.json; to decide: label,'), 'the command says what would move', dry);
    report(node('scripts/move-structure.mjs', '--wite').status === 2, 'an unknown argument is refused');
    report(isDeepStrictEqual(text(kit), old), 'and none of them changed a file');

    // It writes all of them or none.
    const refuses = (/** @type {string} */ what, /** @type {() => void} */ breaks, /** @type {string} */ words, /** @type {() => void} */ mends) => {
      breaks();
      const was = text(kit), refused = node('scripts/move-structure.mjs', '--write');
      report(refused.status === 1 && refused.out.includes(words) && refused.out.endsWith('1 problem(s); nothing was written\n') && isDeepStrictEqual(text(kit), was), `the command refuses ${what}`, refused);
      mends();
    };
    const put = (/** @type {string} */ id, /** @type {(manifest: any) => void} */ change) => () => { const m = JSON.parse(old[`components/${id}/${id}.manifest.json`]); change(m); fs.writeFileSync(at(id, `${id}.manifest.json`), JSON.stringify(m, null, 2) + '\n'); };
    refuses('to overwrite a record', () => fs.writeFileSync(at('tab', 'tab.parts.json'), '{}'), 'tab.manifest.json: tab.parts.json is there already', () => fs.rmSync(at('tab', 'tab.parts.json')));
    refuses('a structure the format has no words for', put('tab', (m) => { m.role = 'My tab'; }), 'tab.manifest.json: the record.parts.root.role is "My tab"', put('tab', () => {}));
    refuses('a structure that would not come back the same', put('tab', (m) => { m.tabindex = 0; }), 'tab.manifest.json: the record cannot hold its focus', put('tab', () => {}));

    const moved = node('scripts/move-structure.mjs', '--write'), sources = readSources(kit);
    report(moved.status === 0 && moved.out.endsWith('moved the structure of 8 component(s)\n'), 'with --write it moves them', moved);
    const passes = node('scripts/manifests.mjs', '--check'), after = text(kit);
    report(passes.status === 0, 'the moved kit passes manifests.mjs --check', passes);
    report(node('scripts/props.mjs', '--check').status === 0, 'and its props files are as before');
    const rest = (/** @type {Record<string, string>} */ files) => Object.fromEntries(Object.entries(files).filter(([file]) => !/\.(manifest|parts)\.json$/.test(file)));
    report(isDeepStrictEqual(rest(after), rest(old)), 'no other file changed');
    report(isDeepStrictEqual(sources.button.record.states.submit, { part: 'root', source: '[type=submit]' }) && sources.button.record.parts.submit.when === 'submit', 'a condition on an attribute becomes a state', sources.button.record);
    report(sources['date-field'].record.parts.toggle.when === '?', 'any other condition is left to decide', sources['date-field'].record.parts.toggle);
    report(sources.calendar.record.focus === '?' && sources.button.record.focus === 'root' && sources.calendar.record.parts.day.in === '?' && sources.calendar.record.parts.header.in === 'root', 'what the manifest did not say is open, and what it said is not', sources.calendar.record);
  } finally { fs.rmSync(project, { recursive: true, force: true }); }
}

// ---------- the components on their pages ----------
/** What is wrong with one component, given what the checker saw. @param {any} record @param {any} page @param {{ looks: any[], failures: string[] }} seen @param {string} engine */
function judge(record, page, { looks, failures }, engine) {
  const { differences, failures: never, unseen } = comparePage(record, looks);
  // A finding that starts with the name of an engine is known in that one only.
  const known = Object.keys(page.findings ?? {}).filter((line) => !/^(chromium|firefox|webkit) /.test(line) || line.startsWith(`${engine} `)).map((line) => line.replace(`${engine} `, ''));
  const found = [...new Set(differences.map((/** @type {any} */ d) => `${d.part} ${d.field}: ${d.is} -> ${d.expected}`))];
  return [
    ...failures, ...never,
    ...found.filter((line) => !known.includes(line)),
    ...known.filter((line) => !found.includes(line)).map((line) => `a listed finding is gone: ${line}`),
    ...unseen.map((name) => `the part ${name} is on no page`),
    ...openValues(record).map((at) => `${at} is still open`),
  ];
}

/** The page of one component as a document that loads the kit. @param {string} html */
function documentOf(html) {
  const ids = [...new Set([...html.matchAll(/<ui-([a-z-]+)/g)].map(([, id]) => id))];
  return `<!doctype html><html lang="en-US" class="light" data-density="default"><meta charset="utf-8"><title>Structure</title><link rel="stylesheet" href="/kit/styles/kit.css"><body>${html}<script type="module">${ids.map((id) => `import '/kit/components/${id}/${id}.js';`).join('')}</script></body></html>`;
}

/** Serves the kit and the pages on a free port of this machine. */
async function serve() {
  const TYPES = /** @type {Record<string, string>} */ ({ '.css': 'text/css', '.js': 'text/javascript' });
  const server = http.createServer((request, response) => {
    const [, first, id] = (request.url ?? '').split('/'), file = path.join(root, path.normalize(request.url ?? ''));
    if (first === 'page' && pages[id]) return response.writeHead(200, { 'content-type': 'text/html' }).end(documentOf(pages[id].html));
    if (first !== 'kit' || !fs.existsSync(file)) return response.writeHead(404).end();
    return response.writeHead(200, { 'content-type': TYPES[path.extname(file)] ?? 'text/plain' }).end(fs.readFileSync(file));
  });
  await new Promise((/** @type {(value?: any) => void} */ done) => server.listen(0, '127.0.0.1', done));
  return { server, base: `http://127.0.0.1:${/** @type {any} */ (server.address()).port}` };
}

async function rendered(/** @type {any} */ browser, /** @type {string} */ engine, /** @type {string} */ base) {
  const sources = readSources();
  const look = (/** @type {string} */ id, /** @type {any} */ record, page = pages[id]) => {
    const { manifest } = sources[id], map = { root: manifest.kind === 'recipe' ? `[data-ui="${id}"]` : `ui-${id}`, parts: Object.fromEntries(Object.entries(page.selectors ?? {}).map(([name, selector]) => [name, { selector }])) };
    return partsOn(browser, { url: `${base}/page/${id}`, states: page.states, timeout: 5000 }, () => selectorsFor(partsOnPage(record), map), record.states);
  };
  report(isDeepStrictEqual(Object.keys(pages).sort(), Object.keys(sources).sort()), 'every component has a page');
  let findings = 0;
  for (const id of Object.keys(sources).sort()) {
    const { record } = sources[id], problems = judge(record, pages[id], await look(id, record), engine);
    findings += Object.keys(pages[id].findings ?? {}).length;
    report(!problems.length, `${engine} ${id}`, `\n       ${problems.join('\n       ')}`);
  }
  console.log(`     ${findings} known finding(s), in scripts/structure-pages.mjs`);

  // Controls: each breaks one thing about the switch, which has no finding, and must be reported as exactly that.
  const { record } = sources.switch, page = pages.switch, broken = (/** @type {(r: any) => void} */ change) => { const r = structuredClone(record); change(r); return r; };
  /** @type {[string, any, any, string[]][]} */
  const controls = [
    ['a record that is wrong', broken((r) => { r.parts.root.role = 'checkbox'; }), page, ['root role: switch -> checkbox']],
    ['a finding that is gone', record, { ...page, findings: { 'root role: x -> y': 'gone' } }, ['a listed finding is gone: root role: x -> y']],
    ['a finding of another engine', record, { ...page, findings: { [`${engine === 'firefox' ? 'webkit' : 'firefox'} root role: x -> y`]: 'elsewhere' } }, []],
    ['a finding of this engine', record, { ...page, findings: { [`${engine} root role: x -> y`]: 'gone' } }, ['a listed finding is gone: root role: x -> y']],
    ['a step that opens nothing', record, { ...page, states: [...page.states, { name: 'never', do: [{ click: '#none' }], shows: 'body' }] }, ['state "never": "#none" finds no element']],
    ['a state on no page', broken((r) => { r.states.open = { part: 'root', source: '[open]' }; }), page, ['state open: "[open]" on root held in no look; open it with --states']],
    ['a part on no page', broken((r) => { r.parts.hint = { element: 'i', owner: 'page', role: null, name: 'none', content: 'none', in: 'root', count: '0..1' }; }), page, ['the part hint is on no page']],
    ['a value nobody decided', broken((r) => { r.label = '?'; }), page, ['label is still open']],
  ];
  for (const [what, against, at, wanted] of controls) {
    const got = judge(against, at, await look('switch', against, at), engine);
    report(isDeepStrictEqual(got, wanted), `${engine} control, ${what}`, got);
  }
}

// ---------- run ----------
try {
  const [project, engines = 'chromium', ...more] = process.argv.slice(2);
  if (more.length) throw new CannotRun('too many arguments');
  rules();
  joining();
  const props = spawnSync(process.execPath, [path.join(root, 'scripts/props.mjs'), '--check'], { encoding: 'utf8' });
  report(props.status === 0, 'the props files are what the manifests and the records give', props.stdout);
  moving();
  // Only a run with no arguments starts this one, so it cannot start itself.
  if (!project) {
    const many = spawnSync(process.execPath, [fileURLToPath(import.meta.url), 'a', 'chromium', 'b'], { encoding: 'utf8', timeout: 20000 });
    report(many.status === 2 && many.stderr.startsWith('too many arguments\nusage: '), 'too many arguments: exit 2 with the usage', many.stderr);
  }
  if (project) {
    const playwright = playwrightFrom(project), { server, base } = await serve();
    try {
      for (const engine of engines.split(',')) {
        const browser = await launch(playwright, engine);
        try { await rendered(browser, engine, base); } finally { await browser.close(); }
      }
    } finally { server.close(); }
  }
  console.log(bad ? `${bad} problem(s)` : `the structure holds${project ? '' : ' (no browser)'}`);
  process.exitCode = bad ? 1 : 0;
} catch (error) {
  if (!(error instanceof CannotRun)) throw error;
  console.error(`${error.message}\nusage: node scripts/check-structure.mjs [<project-with-playwright> [chromium,firefox,webkit]]`);
  process.exitCode = 2;
}
