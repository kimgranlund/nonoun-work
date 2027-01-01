import './node-version.mjs';
// Invoked in the dependency-installed fixture copy by check-packages.mjs.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, rmSync, cpSync, symlinkSync, writeFileSync, readFileSync, appendFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { audit } from './style-audit.mjs';

const sample = new URL('../assets/styles/', import.meta.url);
const policy = JSON.parse(readFileSync(new URL('policy.json', sample)));
function copy(t) {
  const root = mkdtempSync(join(tmpdir(), 'css-audit-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  cpSync(sample, root, { recursive: true });
  return root;
}
test('import ordering, conditions, selector lists and token edges', (t) => {
  const root = copy(t);
  const r = audit(root, 'entry.css', policy);
  assert.deepEqual(r.findings, []);
  assert.deepEqual(
    r.imports.map((i) => i.layer),
    ['base', 'controls'],
  );
  assert.deepEqual(r.rules.find((x) => x.selector === '.slider:hover .thumb').declarations[0].tokens, [
    '--slider-hover-face',
  ]);
  assert.ok(r.rules.some((x) => x.context[0]?.startsWith('@scope ')));
  assert.ok(r.rules.some((x) => x.context[0]?.startsWith('@container ')));
  appendFileSync(join(root, 'entry.css'), '@import "theme.css" layer(base) print;');
  assert.deepEqual(audit(root, 'entry.css').rules.at(-1).context, ['@import print']);
});
for (const [name, css, extra, code] of [
  ['guide override', '.thumb { color: red }', {}, 'unlayered'],
  [
    'indented ID',
    '@layer controls { @media (forced-colors: active) {\n      :where(.ok), #escaped { color: CanvasText } } }',
    {},
    'id',
  ],
  [
    'suffix outside :where',
    '@layer controls { :where(:scope).extra { color:red } }',
    { max: { a: 0, b: 0, c: 0 } },
    'specificity',
  ],
  [
    'nested state',
    '@layer controls { .slider { @media (hover:hover) { &:hover #leak { color:red } } } }',
    {},
    'id',
  ],
  ['important utility', '@layer controls { .thumb { color:red!important } }', {}, 'important'],
  ['late layer', '@layer emergency;', {}, 'layer-order'],
  ['missing scope', '@layer controls { :where(.thumb) { color:red } }', { scope: true }, 'unscoped'],
])
  test(name, (t) => {
    const root = copy(t);
    // Check the precise mutation in isolation. A failure elsewhere cannot satisfy this test.
    writeFileSync(join(root, 'changed.css'), '@layer base, controls, documentation;\n' + css);
    const result = audit(root, 'changed.css', { ...policy, ...extra });
    assert.ok(
      result.findings.some((f) => f.code === code),
      JSON.stringify(result),
    );
  });
for (const [css, reason] of [
  ['@import "entry.css";', /cycle/],
  ['@import url(https://example.org/test.css);', /relative import/],
  ['.x {} @import "theme.css";', /Late/],
  ['@import "policy.json";', /Outside CSS root/],
])
  test('refuse ' + css, (t) => {
    const root = copy(t);
    writeFileSync(join(root, 'entry.css'), css);
    assert.throws(() => audit(root, 'entry.css'), reason);
  });
test('a malformed budget cannot disable a gate silently', (t) => {
  const root = copy(t);
  for (const bad of [
    { max: { a: 0 } },
    { layers: true },
    { noIds: 'yes' },
    { owners: { 'theme.css': { owner: 'palette' } } },
    { owners: { 'theme.css': { layers: ['base'] } } },
  ])
    assert.throws(() => audit(root, 'entry.css', bad), /Invalid CSS policy/);
});
test('detect a recipe moved to docs and a context that can reach through another panel', (t) => {
  const root = copy(t);
  writeFileSync(join(root, 'entry.css'), '@import "slider.css" layer(documentation);');
  appendFileSync(
    join(root, 'slider.css'),
    '\n:is([data-material="lit"], [data-material="matte"]) .thumb { color:red }',
  );
  const findings = audit(root, 'entry.css', policy).findings;
  assert.ok(findings.some((f) => f.code === 'ownership' && f.owner === 'slider' && f.layer === 'documentation'));
  assert.equal(findings.filter((f) => f.code === 'context-descendant' && f.selector.includes('.thumb')).length, 1);
});

// Audit one sheet on its own, with any others beside it.
function sheet(t, css, policy, others = {}) {
  const root = copy(t);
  for (const [name, text] of Object.entries({ 'one.css': css, ...others })) writeFileSync(join(root, name), text);
  return audit(root, 'one.css', policy);
}
test('declarations written directly in @scope are rules of its root', (t) => {
  const css = `@layer controls { @scope (.card) {
  color: red !important; background: VAR(--face);
  .x { margin: 0 }
  gap: 1px;
  @media print { color: blue }
  @font-face { font-family: x }
} }
@media print { color: ignored }`;
  const { rules, findings } = sheet(t, css, { noImportant: true, layered: true, scope: true });
  assert.deepEqual(
    rules.map((r) => [r.selector, r.line, r.declarations.map((d) => d.property).join()]),
    [
      [':where(:scope)', 2, 'color,background'],
      ['.x', 3, 'margin'],
      [':where(:scope)', 4, 'gap'],
      [':where(:scope)', 5, 'color'],
    ],
  );
  assert.deepEqual(rules[0].specificity, [0, 0, 0]);
  assert.deepEqual(rules[0].declarations[1].tokens, ['--face']);
  assert.equal(rules[3].context.length, 2);
  assert.deepEqual(findings.map((f) => [f.code, f.line]), [['important', 2]]);
});
test('an & left at the top level adds no specificity', (t) => {
  const { rules } = sheet(t, '& .x { color: red } .y { & .z { color: red } } #a.b c { color: red } @scope (.s) { &.w { color: red } }');
  assert.deepEqual(rules.map((r) => r.specificity), [[0, 1, 0], [0, 2, 0], [1, 1, 1], [0, 1, 0]]);
  assert.equal(rules[1].selector, '.y .z');
});
test('imports after a layer statement, a block or a rule are refused', (t) => {
  const others = { 't.css': '.t { color: red }', 'b.css': '.b { color: red }' };
  const both = sheet(t, '@layer x; @layer y; @import "t.css"; @import "b.css"; @layer z;', {}, others);
  assert.equal(both.rules.length, 2);
  for (const css of [
    '@import "t.css"; @layer x; @import "b.css";',
    '@media print {} @import "t.css";',
    '@media print { @import "t.css"; }',
  ])
    assert.throws(() => sheet(t, css, {}, others), /Late or nested/, css);
});
test('nested, dotted and anonymous layers keep their parent', (t) => {
  const others = { 't.css': '@layer in { .t { color: red } }', 'p.css': '.p { color: red }' };
  const css = '@import "t.css" layer(out.mid) print; @import "p.css" layer; @layer { .q { color: red } }';
  const { layers, rules } = sheet(t, css, {}, others);
  assert.deepEqual(layers, ['out', 'out.mid', 'out.mid.in', '<anonymous-1>', '<anonymous-2>']);
  assert.deepEqual(rules.map((r) => r.layer), ['out.mid.in', '<anonymous-1>', '<anonymous-2>']);
});
test('the layer and conditions of an outer import reach the sheets inside it', (t) => {
  const others = { 't.css': '@import "b.css" screen;', 'b.css': '.b { color: red }' };
  const [rule] = sheet(t, '@charset "utf-8"; @import "t.css" layer(outer) print;', {}, others).rules;
  assert.deepEqual([rule.layer, rule.context], ['outer', ['@import print', '@import screen']]);
});
test('keyframes are skipped and nesting that cannot be flattened is refused', (t) => {
  assert.deepEqual(sheet(t, '@keyframes a { from { color: red } } @-webkit-keyframes b { to { color: red } }').rules, []);
  assert.throws(() => sheet(t, '.x { @unknown y { color: red } }'), /Flatten nested style rules/);
});
test('a sheet missing from the owner map fails, and a listed one passes', (t) => {
  const owners = { 'other.css': { owner: 'other', layers: [''] } };
  assert.deepEqual(sheet(t, '.x { color: red }', { owners }).findings.map((f) => [f.code, f.owner]), [['ownership', null]]);
  assert.deepEqual(sheet(t, '.x { color: red }', { owners: { 'one.css': { owner: 'x', layers: [''] } } }).findings, []);
});
test('only a named attribute with a descendant or child after it needs a nested host test', (t) => {
  const found = (selector) => sheet(t, selector + ' { color: red }', { contexts: ['data-m'] }).findings.length;
  for (const selector of ['[data-m] .x', '[data-m] > .x']) assert.equal(found(selector), 1, selector);
  for (const selector of ['[data-m]', '[data-n] .x', '.x [data-m]', '[data-m] + .x', '[data-m].x'])
    assert.equal(found(selector), 0, selector);
});
test('a file outside the root is refused, by path or through a link', (t) => {
  const root = copy(t), inner = join(root, 'inner');
  mkdirSync(inner);
  writeFileSync(join(inner, 'up.css'), '@import "../theme.css";');
  symlinkSync(join(root, 'theme.css'), join(inner, 'link.css'));
  writeFileSync(join(inner, 'through.css'), '@import "link.css";');
  for (const entry of ['up.css', 'through.css', '../theme.css'])
    assert.throws(() => audit(inner, entry), /Outside CSS root/, entry);
});
test('the number of loaded sheets is limited', (t) => {
  const others = { 'leaf.css': '' };
  for (let i = 0; i < 11; i++) others[i + '.css'] = `@import "${i ? i - 1 + '.css' : 'leaf.css'}";`.repeat(2);
  assert.throws(() => sheet(t, '@import "10.css";', {}, others), /Import expansion limit/);
});
test('the command exits 0, 1 or 2', (t) => {
  const root = copy(t);
  const run = (...args) =>
    spawnSync(process.execPath, [fileURLToPath(new URL('style-audit.mjs', import.meta.url)), ...args], { encoding: 'utf8' });
  const clean = run(root, 'entry.css', join(root, 'policy.json'));
  assert.equal(clean.status, 0);
  assert.deepEqual(JSON.parse(clean.stdout).findings, []);
  writeFileSync(join(root, 'bad.css'), '.x { color: red }');
  assert.equal(run(root, 'bad.css', join(root, 'policy.json')).status, 1);
  for (const args of [[], [root], [root, 'missing.css'], [root, 'entry.css', join(root, 'policy.json'), 'extra']]) {
    const { status, stdout, stderr } = run(...args);
    assert.deepEqual([status, stdout], [2, '']);
    assert.match(stderr, /^Incomplete inventory: /);
  }
});
