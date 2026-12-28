import assert from 'node:assert/strict';
import { test } from 'node:test';
import { checkSettings, keyFor, openCatalog } from '../core/catalog.ts';
import type { Catalog, ModelEntry } from '../core/catalog.ts';

const big: ModelEntry = {
  adapter: 'red',
  address: 'https://red.example',
  keyVar: 'RED_KEY',
  abilities: { thinking: ['off', 'low', 'high'], tool: ['auto', 'forced'], effort: ['low', 'high'], maxOutput: { min: 1, max: 8000 } },
  rules: [
    { when: { tool: ['forced'] }, needs: { thinking: ['off'] } },
    { when: { thinking: ['off'], tool: ['auto'] }, needs: { effort: ['low'], maxOutput: { min: 1, max: 100 } } },
  ],
};
const small: ModelEntry = { adapter: 'blue', address: 'http://localhost:1234', abilities: { tool: ['auto'] } };
const catalog: Catalog = {
  models: { big, small },
  roles: { main: { models: ['big', 'small'], settings: { tool: 'auto' } }, judge: { models: ['small'] } },
};

/** The message of the failure at start, for a catalog with one part replaced. */
function failure(change: { models?: Catalog['models']; roles?: Catalog['roles'] }, names: string[] = []): string {
  try {
    openCatalog({ ...catalog, ...change }, names);
  } catch (error) {
    return String(error);
  }
  return 'no failure';
}
const withSettings = (settings: Record<string, string | number>) => failure({ roles: { main: { models: ['big'], settings } } });

test('a role leads to its models, in order, with their settings', () => {
  const roles = openCatalog(catalog, ['main', 'judge']);
  assert.deepEqual(roles.main, { models: [{ ...big, id: 'big' }, { ...small, id: 'small' }], settings: { tool: 'auto' } });
  assert.deepEqual(roles.judge, { models: [{ ...small, id: 'small' }], settings: {} });
});

test('a role without a model fails at start', () => {
  assert.match(failure({}, ['fast']), /role fast has no model/);
  assert.match(failure({ roles: { main: { models: [] } } }), /role main has no model/);
});

test('an unknown model fails at start, also in a role the code does not name', () => {
  assert.match(failure({ roles: { main: { models: ['big', 'old'] } } }), /role main names the unknown model old/);
  assert.match(failure({ roles: { main: { models: ['constructor'] } } }), /role main names the unknown model constructor/);
});

test('a setting the model lacks fails at start', () => {
  assert.match(withSettings({ speed: 'fast' }), /role main: big has no setting speed/);
  assert.match(withSettings({ thinking: 'max' }), /role main: big does not take thinking max, only \["off","low","high"\]/);
});

test('a number has to be in its range', () => {
  assert.equal(withSettings({ maxOutput: 1 }), 'no failure');
  assert.equal(withSettings({ maxOutput: 8000 }), 'no failure');
  assert.match(withSettings({ maxOutput: 0 }), /does not take maxOutput 0/);
  assert.match(withSettings({ maxOutput: 8001 }), /does not take maxOutput 8001/);
  assert.match(withSettings({ maxOutput: '5' }), /does not take maxOutput 5/);
});

test('every model of a role must take its settings', () => {
  assert.match(failure({ roles: { main: { models: ['big', 'small'], settings: { tool: 'forced', thinking: 'off' } } } }), /small does not take tool forced/);
});

test('an ability can depend on another one', () => {
  assert.equal(withSettings({ tool: 'forced', thinking: 'off' }), 'no failure');
  assert.match(withSettings({ tool: 'forced', thinking: 'low' }), /big takes \{"tool":\["forced"\]\} only together with \{"thinking":\["off"\]\}/);
  assert.match(withSettings({ tool: 'forced' }), /only together with/);
});

test('a rule applies when all of its conditions hold, and then needs all of its parts', () => {
  assert.equal(withSettings({ tool: 'auto', thinking: 'low', effort: 'high' }), 'no failure');
  assert.equal(withSettings({ tool: 'auto', thinking: 'off', effort: 'low', maxOutput: 100 }), 'no failure');
  assert.match(withSettings({ tool: 'auto', thinking: 'off', effort: 'low', maxOutput: 101 }), /only together with/);
  assert.match(withSettings({ tool: 'auto', thinking: 'off', effort: 'high', maxOutput: 100 }), /only together with/);
});

test('a rule cannot name a setting that does not exist', () => {
  const rules = [{ when: { tol: ['forced'] }, needs: { thinkin: ['off'] } }];
  const message = failure({ models: { big: { ...big, rules }, small } });
  assert.match(message, /model big: a rule names tol, which is not in abilities/);
  assert.match(message, /model big: a rule names thinkin, which is not in abilities/);
});

test('all problems come in one message', () => {
  assert.equal(failure({ roles: { main: { models: ['old', 'older'] } } }).split('\n').length, 3);
});

test('a setting for a single call is checked too', () => {
  const [model] = openCatalog(catalog, ['main']).main.models;
  checkSettings(model, { thinking: 'low' });
  assert.throws(() => checkSettings(model, { speed: 'fast' }), { kind: 'unsupported_setting', message: 'big has no setting speed' });
});

test('a key in place of its name fails and is not repeated in the message', () => {
  const message = failure({ models: { big: { ...big, keyVar: 'sk-made-up-123' }, small } });
  assert.match(message, /model big: keyVar must be the name of a variable/);
  assert.doesNotMatch(message, /made-up/);
});

test('a key fails too when only its start or only its end looks like a name', () => {
  assert.match(failure({ models: { big: { ...big, keyVar: 'sk-MADE_UP' }, small } }), /model big: keyVar must be the name of a variable/);
  assert.match(failure({ models: { big: { ...big, keyVar: 'MADE-up' }, small } }), /model big: keyVar must be the name of a variable/);
});

test('an unknown field fails, such as one with a key in it, and its value is not repeated', () => {
  const message = failure({ models: { big: { ...big, apiKey: 'sk-made-up-123' } as ModelEntry, small } });
  assert.match(message, /model big has the unknown field apiKey/);
  assert.doesNotMatch(message, /made-up/);
});

test('the provider follows from the model, not from the key that is set', () => {
  const env = { BLUE_KEY: 'made-up' };
  const [model] = openCatalog(catalog, ['main']).main.models;
  assert.equal(model.adapter, 'red');
  assert.throws(() => keyFor(model, env), { kind: 'auth', message: 'big needs a key in RED_KEY' });
  assert.throws(() => keyFor(model, { ...env, RED_KEY: '' }), { kind: 'auth' });
  assert.equal(keyFor(model, { ...env, RED_KEY: 'red-made-up' }), 'red-made-up');
});

test('a model without keyVar needs no key', () => {
  assert.equal(keyFor(openCatalog(catalog, ['judge']).judge.models[0], {}), undefined);
});
