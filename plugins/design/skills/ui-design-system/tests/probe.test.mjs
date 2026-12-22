import test from 'node:test';
import assert from 'node:assert/strict';
import { differences, matched, mismatched, sharedScale, unproven } from '../scripts/probe.mjs';

const side = (host, over = {}) => ({
  host,
  component: 'action',
  part: 'label',
  fixture: 'note-7',
  variant: 'quiet',
  state: 'rest',
  role: 'button',
  name: 'Save draft',
  context: { selector: '#' + host, role: 'region', name: host },
  control: 'button',
  partSelector: '.label',
  ...over,
});
const facts = (over = {}) => ({
  contexts: 1,
  contextNamed: 1,
  controls: 1,
  named: 1,
  shown: 'button "Save draft"',
  proven: { component: true, fixture: true, variant: true, state: true },
  parts: 1,
  ...over,
});
const box = (over = {}) => ({ width: 80, height: 22.4, styles: { 'padding-inline-start': '8px' }, ...over });

test('two descriptions of one control match, and each shared field can break the match', () => {
  assert.deepEqual(mismatched(side('guide'), side('product')), []);
  for (const field of ['component', 'part', 'fixture', 'variant', 'state', 'role', 'name'])
    assert.deepEqual(mismatched(side('guide'), side('product', { [field]: 'other' })), [
      `${field}: guide ${side('guide')[field]}, product other`,
    ]);
});

test('a missing field and one host given twice are refused', () => {
  const blank = { variant: undefined };
  assert.deepEqual(mismatched(side('guide', blank), side('product', blank)), [
    'guide: variant is missing',
    'product: variant is missing',
  ]);
  assert.deepEqual(mismatched(side('guide'), side('guide')), ['both sides are guide']);
});

test('a named part needs a selector on each side, and the control itself takes none', () => {
  const none = { partSelector: undefined };
  const whole = { part: 'control', ...none };
  assert.deepEqual(mismatched(side('guide', none), side('product', none)), [
    'guide: part label has no partSelector',
    'product: part label has no partSelector',
  ]);
  assert.deepEqual(mismatched(side('guide'), side('product', none)), ['product: part label has no partSelector']);
  assert.deepEqual(mismatched(side('guide', whole), side('product', whole)), []);
  assert.deepEqual(mismatched(side('guide', whole), side('product', { part: 'control' })), [
    'product: part control is the control itself and takes no partSelector',
  ]);
});

test('the page has to show every declared fact', () => {
  assert.deepEqual(unproven(side('product'), facts()), []);
  for (const [over, diagnostic] of [
    [{ contexts: 2 }, /2 contexts match #product/],
    [{ contextNamed: 0 }, /context is not region "product"/],
    [{ controls: 0 }, /0 controls match button/],
    [{ named: 0, shown: 'button "Delete draft"' }, /expected button "Save draft", the page shows button "Delete draft"/],
    [{ parts: 0 }, /0 parts match label/],
    ...['component', 'fixture', 'variant', 'state'].map((field) => [
      { proven: { ...facts().proven, [field]: false } },
      new RegExp('does not prove ' + field),
    ]),
  ]) {
    const problems = unproven(side('product'), facts(over));
    assert.equal(problems.length, 1);
    assert.match(problems[0], /^product: /);
    assert.match(problems[0], diagnostic);
  }
});

test('a difference is named with both values; one layout step is not a difference', () => {
  assert.deepEqual(differences(box(), box({ height: 22.41 })), []);
  assert.deepEqual(differences(box(), box({ width: 80.1, styles: { 'padding-inline-start': '12px' } })), [
    { property: 'width', guide: 80, product: 80.1 },
    { property: 'padding-inline-start', guide: '8px', product: '12px' },
  ]);
});

test('a matched comparison refuses unlike controls before it opens a page', async () => {
  await assert.rejects(matched(side('guide'), side('product', { name: 'Delete draft' }), ['height']), (error) => {
    assert.match(error.message, /^Not the same control\n  name: guide Save draft, product Delete draft\n/);
    assert.match(error.message, /\n  guide: action label, button "Save draft"/);
    assert.match(error.message, /\n  product: action label, button "Delete draft"/);
    return true;
  });
  await assert.rejects(matched(side('guide'), side('product'), []), /List the properties/);
});

test('a product that cannot run leaves the comparison unverified', async () => {
  const absent = { host: 'product', unavailable: 'no test account' };
  assert.deepEqual(await matched(side('guide'), absent, ['height']), {
    check: 'matched comparison',
    result: 'unverified',
    shows: 'nothing was compared: product could not run (no test account)',
  });
});

test('a shared scale check says that identity was not checked', async () => {
  const at = (value) => ({ evaluate: async () => ({ width: 1, height: 1, styles: { height: value } }) });
  const result = await sharedScale(at('32px'), at('32px'), 'height');
  assert.equal(result.check, 'shared scale');
  assert.match(result.shows, /height 32px; whether they are the same control was not checked/);
  await assert.rejects(sharedScale(at('32px'), at('28px'), 'height'), /height differs/);
  await assert.rejects(sharedScale(at(''), at(''), 'height'), /No computed value/);
});
