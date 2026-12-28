const fs = require('node:fs'),
  path = require('node:path'),
  os = require('node:os'),
  assert = require('node:assert/strict');
const inspect = require('./inspect.cjs');
const { compile } = require('./tokens.cjs');
const base = path.join(__dirname, '../assets/example');
const original = path.join(base, 'system.json');
const fixture = fs.mkdtempSync(path.join(os.tmpdir(), 'ui-design-system-test-'));
const manifest = path.join(fixture, 'system.json');
const data = require(original),
  tokens = require(path.join(base, data.tokens));
const css = fs.readFileSync(path.join(base, data.styles), 'utf8');
let count = 0;
try {
  for (const file of fs.readdirSync(base)) fs.copyFileSync(path.join(base, file), path.join(fixture, file));
  function test(name, fn) {
    fn();
    count++;
    console.log('ok', name);
  }
  function bad(code, change) {
    test(code, () => {
      const d = structuredClone(data),
        t = structuredClone(tokens);
      const styles = change(d, t);
      fs.writeFileSync(manifest, JSON.stringify(d));
      fs.writeFileSync(path.join(fixture, data.tokens), JSON.stringify(t));
      fs.writeFileSync(path.join(fixture, data.styles), typeof styles === 'string' ? styles : css);
      assert.throws(() => inspect(manifest), new RegExp(code));
    });
  }
  test('example and export agree', () => assert.equal(inspect(original).tokens, 13));
  test('alias, precondition and recovery', () => {
    assert.equal(inspect(original, 'fix selection', 'no-selection').allowed, false);
    assert.equal(inspect(original, 'action.repair', 'editable-selection').allowed, true);
  });
  test('trace a component through its role to the source channels', () => {
    const token = inspect(original, 'button ink').tokens[0];
    assert.deepEqual(token.chain, [
      'component.button.ink',
      'semantic.color.on-action.primary',
      'ref.color.neutral.050',
    ]);
    assert.deepEqual(token.value, inspect(original, 'ref.color.neutral.050').value);
  });
  test('written channels stop before the digits that differ between Node versions', () => {
    const { output } = compile(tokens, data.contrast, css);
    const channels = [...output.matchAll(/color\(srgb ([^/]+) \//g)].flatMap((m) => m[1].trim().split(' '));
    assert.equal(channels.length, 9);
    assert.deepEqual(
      channels.filter((n) => !/^\d(\.\d{1,10})?$/.test(n)),
      [],
    );
  });
  test('wide gamut mapping leaves the master intact', () => {
    const t = structuredClone(tokens);
    t.ref.color.blue['700'].$value.components = [0.65, 0.32, 32];
    const before = JSON.stringify(t);
    const { mapped } = compile(t, [], css);
    assert.ok(mapped.length === 1 && mapped[0].deltaEOK > 0);
    assert.equal(JSON.stringify(t), before);
  });
  bad('REG002', (d) => {
    d.schemaVersion = 3;
  });
  bad('REG003', (d) => {
    d.records[1].id = d.records[0].id;
  });
  bad('REG004', (d) => {
    d.records[3].aliases.push('actions');
  });
  bad('REG005', (d) => {
    delete d.records[1].example;
  });
  bad('REG007', (d) => {
    delete d.records[2].requires;
  });
  bad('REG008', (d) => {
    d.records[1].delivery = 'public';
  });
  bad('REG009', (d) => {
    d.records[1].links[0].to = 'component.button.face';
  });
  bad('TOK003', (d, t) => {
    t.semantic['color-text-primary'] = t.semantic.color.text.primary;
  });
  bad('TOK004', (d, t) => {
    t.ref['invalid.name'] = t.ref.space;
  });
  bad('TOK005', (d, t) => {
    t.component.button.ink.$value = '{component.button.ink}';
  });
  bad('TOK006', (d, t) => {
    t.component.button.ink.$value = '{semantic.color.missing}';
  });
  bad('TOK007', (d, t) => {
    t.component.button.ink.$value = '{semantic.space.control-inset}';
  });
  bad('TOK008', (d, t) => {
    t.component.button.face.$value = '{ref.color.blue.700}';
  });
  bad('TOK010', (d, t) => {
    t.ref.space['200'].$value.value = 14;
  });
  bad('CLR001', (d, t) => {
    t.ref.color.blue['700'].$value = '#3355aa';
  });
  bad('CLR002', (d, t) => {
    t.ref.color.blue['700'].$value.components[2] = 400;
  });
  bad('CLR003', (d, t) => {
    t.ref.color.neutral['050'].$value.alpha = 0.4;
  });
  bad('CLR004', (d) => {
    d.contrast[0].fg = d.contrast[0].bg;
  });
  bad('CSS001', () => css + 'a{--component-button-face:transparent}');
  bad('CSS002', () => css + 'a{color:var(--ref-color-neutral-050)}');
  bad('CSS003', () => css + 'a{color:#abcdef}');
  bad('CSS004', () => css + 'a{color:var(--semantic-space-control-inset)}');
  bad('GEN001', (d, t) => {
    t.ref.space['200'].$value.value = 9;
  });
  console.log(count, 'checks passed');
} finally {
  for (const file of fs.readdirSync(fixture)) fs.unlinkSync(path.join(fixture, file));
  fs.rmdirSync(fixture);
}
