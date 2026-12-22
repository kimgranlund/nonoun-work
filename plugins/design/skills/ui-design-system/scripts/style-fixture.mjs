// Invoked in the dependency-installed fixture copy by check-packages.mjs.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { mkdtempSync, rmSync, cpSync, writeFileSync, readFileSync, appendFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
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
  for (const bad of [{ max: { a: 0 } }, { layers: true }, { noIds: 'yes' }])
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
