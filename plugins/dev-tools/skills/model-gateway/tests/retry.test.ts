import assert from 'node:assert/strict';
import { test } from 'node:test';
import { GatewayError } from '../core/errors.ts';
import { withRetry } from '../core/retry.ts';
import type { Attempt, Limits, Timing } from '../core/retry.ts';

const HOUR = 3_600_000;
const limits: Limits = { tries: 10, deadlineMs: HOUR, firstWaitMs: 100 };

/** A clock that only moves when somebody waits. */
function fakeTiming(random = 1): Timing & { waits: number[] } {
  let time = 0;
  const waits: number[] = [];
  return { waits, now: () => time, random: () => random, sleep: async (ms) => { waits.push(ms); time += ms; } };
}

/** Fails with each error in turn, then answers. Remembers how it was called. */
function failing(...errors: unknown[]) {
  const calls: Attempt<string>[] = [];
  const run = async (attempt: Attempt<string>) => {
    calls.push(attempt);
    if (errors.length > 0) throw errors.shift();
    return `answer from ${attempt.model}`;
  };
  return { calls, run };
}

const overloaded = () => new GatewayError('overloaded', 'busy');

test('tries the same model again and tells it why the last try failed', async () => {
  const error = overloaded();
  const { calls, run } = failing(error);
  assert.equal(await withRetry(['a', 'b'], run, limits, fakeTiming()), 'answer from a');
  assert.deepEqual(calls.map((call) => call.last), [undefined, error]);
});

test('goes to the next model when the same one keeps failing, without a wait', async () => {
  const timing = fakeTiming();
  const { calls, run } = failing(overloaded(), overloaded(), overloaded(), overloaded());
  const models = ['a', 'b'];
  assert.equal(await withRetry(models, run, limits, timing), 'answer from b');
  assert.deepEqual(models, ['a', 'b']);
  assert.deepEqual(calls.map((call) => call.model), ['a', 'a', 'a', 'b', 'b']);
  assert.deepEqual(timing.waits, [100, 200, 100]);
});

test('counts the failures of each kind on their own', async () => {
  const { calls, run } = failing(overloaded(), new GatewayError('bad_output', 'cut off'));
  await withRetry(['a', 'b'], run, limits, fakeTiming());
  assert.deepEqual(calls.map((call) => call.model), ['a', 'a', 'a']);
});

test('fails with the last error when no model is left', async () => {
  const error = new GatewayError('too_long', 'too much text');
  await assert.rejects(withRetry(['a'], failing(error).run, limits, fakeTiming()), error);
});

test('stops at once for a kind that nobody can repair', async () => {
  const error = new GatewayError('auth', 'no key');
  const { calls, run } = failing(error);
  await assert.rejects(withRetry(['a', 'b'], run, limits, fakeTiming()), error);
  assert.equal(calls.length, 1);
});

test('goes to another model after a refusal only when the project allows it', async () => {
  const refusal = () => new GatewayError('refusal', 'no');
  await assert.rejects(withRetry(['a', 'b'], failing(refusal()).run, limits, fakeTiming()), /no/);
  assert.equal(await withRetry(['a', 'b'], failing(refusal()).run, { ...limits, allowOther: ['refusal'] }, fakeTiming()), 'answer from b');
});

test('an error that is not ours is a bug and is not tried again', async () => {
  const error = new TypeError('oops');
  const { calls, run } = failing(error);
  await assert.rejects(withRetry(['a', 'b'], run, limits, fakeTiming()), error);
  assert.equal(calls.length, 1);
});

test('the limit of tries counts over all models', async () => {
  const { calls, run } = failing(...Array.from({ length: 9 }, overloaded));
  await assert.rejects(withRetry(['a', 'b'], run, { ...limits, tries: 4 }, fakeTiming()), /busy/);
  assert.deepEqual(calls.map((call) => call.model), ['a', 'a', 'a', 'b']);
});

test('waits as long as the provider says', async () => {
  const timing = fakeTiming();
  await withRetry(['a'], failing(new GatewayError('rate_limit', 'slow down', 7000)).run, limits, timing);
  assert.deepEqual(timing.waits, [7000]);
});

test('without a word from the provider the wait grows and has some chance in it', async () => {
  const [low, high] = [fakeTiming(0), fakeTiming(1)];
  await withRetry(['a'], failing(overloaded(), overloaded()).run, limits, low);
  await withRetry(['a'], failing(overloaded(), overloaded()).run, limits, high);
  assert.deepEqual([low.waits, high.waits], [[50, 100], [100, 200]]);
});

test('the first wait is half a second when nothing else is set', async () => {
  const timing = fakeTiming();
  await withRetry(['a'], failing(overloaded()).run, { tries: 2, deadlineMs: HOUR }, timing);
  assert.deepEqual(timing.waits, [500]);
});

test('a wait over the own maximum goes to the next model instead', async () => {
  const timing = fakeTiming();
  const slow = failing(new GatewayError('rate_limit', 'slow down', 7000));
  assert.equal(await withRetry(['a', 'b'], slow.run, { ...limits, maxWaitMs: 6999 }, timing), 'answer from b');
  assert.deepEqual(timing.waits, []);
});

test('a wait of exactly the own maximum is still waited for', async () => {
  const timing = fakeTiming();
  const slow = failing(new GatewayError('rate_limit', 'slow down', 7000));
  assert.equal(await withRetry(['a', 'b'], slow.run, { ...limits, maxWaitMs: 7000 }, timing), 'answer from a');
  assert.deepEqual(timing.waits, [7000]);
});

test('a wait that would pass the deadline goes to the next model instead', async () => {
  const timing = fakeTiming();
  const waits = failing(new GatewayError('rate_limit', 'slow down', HOUR - 1), new GatewayError('rate_limit', 'slow down', 1));
  assert.equal(await withRetry(['a', 'b'], waits.run, limits, timing), 'answer from b');
  assert.deepEqual(timing.waits, [HOUR - 1]);
});

test('ends at the deadline even when the call never answers, and tells the call', async () => {
  let signal: AbortSignal | undefined;
  const hang = (attempt: Attempt<string>) => { signal = attempt.signal; return new Promise<never>(() => {}); };
  await assert.rejects(withRetry(['a', 'b'], hang, { tries: 9, deadlineMs: 20 }), { kind: 'own_limit', message: 'no answer within 20 ms' });
  assert.equal(signal?.aborted, true);
});

test('a call that fails because of the deadline is not tried again', async () => {
  let calls = 0;
  const abortable = ({ signal }: Attempt<string>) => new Promise<never>((_, reject) => {
    calls++;
    signal.addEventListener('abort', () => reject(new GatewayError('network', 'connection lost')));
  });
  await assert.rejects(withRetry(['a', 'b'], abortable, { tries: 9, deadlineMs: 20 }), { kind: 'own_limit' });
  assert.equal(calls, 1);
});

test('leaves no timer behind', async () => {
  const before = process.getActiveResourcesInfo().filter((name) => name === 'Timeout').length;
  await withRetry(['a'], failing().run, limits);
  assert.equal(process.getActiveResourcesInfo().filter((name) => name === 'Timeout').length, before);
});

test('really waits when no clock is passed in', async () => {
  const start = performance.now();
  await withRetry(['a'], failing(new GatewayError('rate_limit', 'slow down', 30), overloaded()).run, { tries: 3, deadlineMs: HOUR, firstWaitMs: 1 });
  assert.ok(performance.now() - start >= 28);
});

for (const what of ['output was shown', 'a tool ran']) {
  test(`starts nothing again after ${what}`, async () => {
    const done: string[] = [];
    const run = async ({ commit }: Attempt<string>) => {
      commit();
      done.push(what);
      throw overloaded();
    };
    await assert.rejects(withRetry(['a', 'b'], run, limits, fakeTiming()), /busy/);
    assert.deepEqual(done, [what]);
  });
}

// Project example for references/cost.md. Reserve inside withRetry, before every attempt.
function budgeted(reserve: () => Promise<boolean>, send: (attempt: Attempt<string>) => Promise<string>) {
  return async (attempt: Attempt<string>) => {
    if (!await reserve()) throw new GatewayError('own_limit', 'no room left');
    // The counter may have answered after withRetry gave up.
    attempt.signal.throwIfAborted();
    return send(attempt);
  };
}

test('concurrent calls share the last two reservations, including a retry', async () => {
  let spent = 96;
  const reserve = async () => {
    // In one process, keep the check and addition together, without an await.
    if (spent + 2 > 100) return false;
    spent += 2;
    return true;
  };
  const { run, calls } = failing(overloaded());
  const start = () => withRetry(['a', 'b'], budgeted(reserve, run), limits, fakeTiming());
  const results = await Promise.allSettled(Array.from({ length: 8 }, start));
  assert.equal(spent, 100);
  assert.equal(calls.length, 2);
  assert.equal(results.filter((result) => result.status === 'fulfilled').length, 1);
  for (const result of results) {
    if (result.status === 'rejected') assert.equal(result.reason.kind, 'own_limit');
  }
});

test('a silent counter stops the call, even if permission comes after the deadline', async () => {
  const { run, calls } = failing();
  let allow!: (ok: boolean) => void;
  const pending = new Promise<boolean>((resolve) => { allow = resolve; });
  const attempt = budgeted(() => pending, run);
  await assert.rejects(withRetry(['a', 'b'], attempt, { tries: 3, deadlineMs: 20 }), { kind: 'own_limit' });
  assert.equal(calls.length, 0);
  allow(true);
  await new Promise((resolve) => setImmediate(resolve));
  assert.equal(calls.length, 0);
});
