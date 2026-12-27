import assert from 'node:assert/strict';
import { test } from 'node:test';
import { GatewayError, nextStep } from '../core/errors.ts';
import type { ErrorKind, NextStep } from '../core/errors.ts';

// For each kind: the advice after no, one and two failures of this kind with the same model.
const expected: [ErrorKind, NextStep, NextStep, NextStep][] = [
  ['rate_limit', 'same', 'same', 'other'],
  ['overloaded', 'same', 'same', 'other'],
  ['network', 'same', 'same', 'other'],
  ['timeout', 'same', 'same', 'other'],
  ['interrupted', 'same', 'same', 'other'],
  ['quota', 'stop', 'stop', 'stop'],
  ['auth', 'stop', 'stop', 'stop'],
  ['permission', 'stop', 'stop', 'stop'],
  ['bad_request', 'stop', 'stop', 'stop'],
  ['unsupported_setting', 'stop', 'stop', 'stop'],
  ['too_long', 'other', 'other', 'other'],
  ['refusal', 'stop', 'stop', 'stop'],
  ['bad_output', 'same', 'other', 'other'],
  ['cut_tool_call', 'same', 'other', 'other'],
  ['bad_tool_input', 'same', 'other', 'other'],
  ['history_changed', 'same', 'stop', 'stop'],
  ['own_limit', 'stop', 'stop', 'stop'],
];

for (const [kind, first, second, third] of expected) {
  test(`advice for ${kind}`, () => {
    assert.deepEqual([nextStep(kind), nextStep(kind, 1), nextStep(kind, 2)], [first, second, third]);
  });
}

test('a wait that is too long sends the call to another model', () => {
  assert.equal(nextStep('rate_limit', 0, { waitFits: false }), 'other');
});

test('quota and refusal go to another model only when the project allows it', () => {
  assert.equal(nextStep('quota', 0, { allowOther: ['quota'] }), 'other');
  assert.equal(nextStep('refusal', 0, { allowOther: ['refusal'] }), 'other');
  assert.equal(nextStep('refusal', 0, { allowOther: ['quota'] }), 'stop');
});

test('an error carries its kind, its message and the wait of the provider', () => {
  const error = new GatewayError('rate_limit', 'slow down', 2000);
  assert.ok(error instanceof Error);
  assert.deepEqual([error.name, error.kind, error.message, error.retryAfterMs], ['GatewayError', 'rate_limit', 'slow down', 2000]);
});
