import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { TestContext } from 'node:test';
import type { Event } from '../adapters/shared.ts';
import { callProvider, knowsModel, targetOf } from '../call.ts';
import type { Call } from '../call.ts';
import { GatewayError } from '../core/errors.ts';
import { errorBefore, recorded, startFakeServer } from '../kit/fake-server.ts';
import type { Script } from '../kit/fake-server.ts';

const FORMAT = 'anthropic-messages';
const TEXT = recorded(FORMAT, 'text');

async function serve(t: TestContext, script: Script) {
  const server = await startFakeServer(script);
  t.after(() => server.close());
  return server;
}

const call = (address: string, more: Partial<Call> = {}) => callProvider({
  model: { id: 'made-up-model', adapter: FORMAT, address, keyVar: 'RED_KEY', abilities: {} },
  key: 'made-up-key', prompt: 'P', tools: [], messages: [{ role: 'user', parts: [{ type: 'text', text: 'Oslo?' }] }], settings: { maxOutput: 100 }, ...more,
});

test('a complete answer comes back with its usage, and events are shown on the way', async (t) => {
  const server = await serve(t, [recorded(FORMAT, 'unknown-event')]);
  const shown: Event[] = [];
  const reply = await call(server.address, { onEvent: (event) => shown.push(event) });
  assert.deepEqual(reply.parts, [{ type: 'text', text: 'Rain in Oslo, 12 °C.' }]);
  assert.equal(reply.raw, '[{"type":"text","text":"Rain in Oslo, 12 °C."}]');
  assert.equal(reply.model, 'claude-made-up-1');
  assert.equal(reply.usage?.output, 30);
  assert.deepEqual(reply.warnings, ['unknown event made_up_news']);
  assert.deepEqual(shown.map(({ type }) => type), ['usage', 'warning', 'text', 'text', 'usage']);
  assert.equal(server.seen[0].headers['x-api-key'], 'made-up-key');
});

test('silence is a timeout: ahead of the first byte, inside the stream and inside an error', async (t) => {
  const half = TEXT.body.slice(0, 900);
  for (const script of [[{ ...TEXT, waitMs: 60_000 }], [{ body: half, then: 'silence' }]] as Script[]) {
    const server = await serve(t, script);
    await assert.rejects(call(server.address, { silenceMs: 100 }), { kind: 'timeout', message: 'nothing came for 100 ms' });
  }
  const server = await serve(t, [{ status: 529, body: '{', then: 'silence' }]);
  await assert.rejects(call(server.address, { silenceMs: 2000 }), { kind: 'overloaded' });
});

test('a slow stream is fine as long as something comes, a comment too', async (t) => {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  const bytes = new TextEncoder();
  const pieces = [': still here\n\n', ': still here\n\n', TEXT.body];
  let signal: AbortSignal | undefined;
  const slow = new ReadableStream<Uint8Array>({
    pull(out) {
      t.mock.timers.tick(300);
      if (signal?.aborted) return out.error(signal.reason);
      out.enqueue(bytes.encode(pieces.shift()!));
      if (pieces.length === 0) out.close();
    },
  }, { highWaterMark: 0 });
  const get = async (_url: unknown, init?: RequestInit) => {
    signal = init!.signal!;
    t.mock.timers.tick(300);
    return new Response(slow);
  };
  const { parts } = await call('http://slow.example', { silenceMs: 400, fetch: get });
  assert.equal(parts.length, 1);
  t.mock.timers.tick(1000);
  assert.equal(signal!.aborted, false); // nothing is left running behind a finished call
});

test('a lost connection is a network error, before and inside the stream', async (t) => {
  const breaks = await serve(t, [{ body: TEXT.body.slice(0, 900), then: 'break' }]);
  await assert.rejects(call(breaks.address), { kind: 'network', message: new RegExp(`cannot reach ${new URL(breaks.address).host}`) });
  const gone = await startFakeServer([TEXT]);
  await gone.close();
  await assert.rejects(call(gone.address), { kind: 'network', message: /ECONNREFUSED/ });
  for (const [reason, words] of [['no route', 'no route'], [undefined, 'undefined'], [null, 'null'], [{ code: 7 }, '[object Object]'], [Object.create(null), 'it threw something that cannot be written as text']]) {
    await assert.rejects(call('http://red.example', { fetch: () => Promise.reject(reason) }), { kind: 'network', message: `cannot reach red.example: ${words}` });
  }
  const odd = async () => { throw new TypeError('no route'); };
  await assert.rejects(call('http://red.example', { fetch: odd }), { kind: 'network', message: 'cannot reach red.example: no route' });
});

test('429 and 529 keep their wait', async (t) => {
  const busy = await serve(t, [{ status: 429, headers: { 'retry-after': '3' }, body: '{}' }, { status: 529, headers: { 'retry-after': '5' }, body: '{}' }]);
  await assert.rejects(call(busy.address), { kind: 'rate_limit', retryAfterMs: 3000 });
  await assert.rejects(call(busy.address), { kind: 'overloaded', retryAfterMs: 5000 });
});

test('an error status counts, also with a body that reads like an answer', async (t) => {
  const server = await serve(t, [errorBefore(FORMAT), { ...TEXT, status: 500 }]);
  await assert.rejects(call(server.address), { kind: 'bad_request', message: /the request is not valid/ });
  await assert.rejects(call(server.address), { kind: 'overloaded' });
});

test('rubbish and an empty body are failures', async (t) => {
  const server = await serve(t, [{ body: 'data: \u0000{{{\n\n' }, { body: '<html>hello</html>' }, { body: '' }]);
  await assert.rejects(call(server.address), { kind: 'bad_output' });
  await assert.rejects(call(server.address), { kind: 'interrupted' });
  await assert.rejects(call(server.address), { kind: 'interrupted' });
  await assert.rejects(call('http://empty.example', { fetch: async () => new Response(null) }), { kind: 'interrupted' });
});

for (const [format, stray] of [
  ['openai-responses', '{"type":"response.output_item.done"}'],
  ['anthropic-messages', '{"type":"content_block_delta","index":5,"delta":{"type":"text_delta","text":"x"}}'],
  ['google-interactions', '{"event_type":"step.stop","index":5}'],
]) {
  test(`${format}: rubbish that is JSON is a failure of the answer`, async (t) => {
    const server = await serve(t, [{ body: 'data: null\n\n' }, { body: `data: ${stray}\n\n` }]);
    const model = { id: 'made-up-model', adapter: format, address: server.address, abilities: {} };
    await assert.rejects(call(server.address, { model }), { kind: 'bad_output', message: /does not fit its format/ });
    await assert.rejects(call(server.address, { model }), { kind: 'bad_output', message: /does not fit its format/ });
  });
}

test('a redirect is not followed', async (t) => {
  const elsewhere = await serve(t, [TEXT]);
  const server = await serve(t, [{ status: 307, headers: { location: elsewhere.address } }]);
  await assert.rejects(call(server.address), { kind: 'bad_request', message: /^307/ });
  assert.equal(elsewhere.seen.length, 0);
});

test('the path of the address stays, with and without a slash at its end', async (t) => {
  const server = await serve(t, [TEXT]);
  await call(`${server.address}/proxy`);
  await call(`${server.address}/proxy/`);
  assert.deepEqual(server.seen.map(({ path }) => path), ['/proxy/v1/messages', '/proxy/v1/messages']);
});

test('the signal of the caller ends the call with its own reason', async (t) => {
  const server = await serve(t, [{ body: TEXT.body.slice(0, 900), then: 'silence' }]);
  const stop = new AbortController();
  const reason = new GatewayError('own_limit', 'enough');
  const error = await call(server.address, { signal: stop.signal, onEvent: () => stop.abort(reason) }).catch((caught) => caught);
  assert.equal(error, reason);
  const plain = new AbortController();
  const why = new Error('the person pressed stop');
  assert.equal(await call(server.address, { signal: plain.signal, onEvent: () => plain.abort(why) }).catch((caught) => caught), why);
});

test('the key never gets into a message', async (t) => {
  const server = await serve(t, [{ status: 401, headers: { 'retry-after': '1' }, body: '{"error":{"type":"authentication_error","message":"made-up-key is undefined, made-up-key"}}' }]);
  await assert.rejects(call(server.address), { kind: 'auth', retryAfterMs: 1000, message: '401 authentication_error [key] is undefined, [key]' });
  await assert.rejects(call(server.address, { key: undefined }), { kind: 'auth', message: '401 authentication_error made-up-key is undefined, made-up-key' });
});

test('an error of the app keeps its own type', async (t) => {
  const server = await serve(t, [TEXT]);
  const own = new TypeError('a bug in the app at made-up-key');
  const error = await call(server.address, { onEvent: () => { throw own; } }).catch((caught) => caught);
  assert.equal(error, own);
});

test('the model is looked up: known, unknown, and refused', async (t) => {
  const server = await serve(t, [{ body: '{}' }, { status: 404, body: '{}' }, { status: 401, body: '{}' }]);
  const model = { id: 'made-up-model', adapter: FORMAT, address: server.address, abilities: {} };
  assert.equal(await knowsModel({ model, key: 'k' }), true);
  assert.equal(await knowsModel({ model, key: 'k' }), false);
  await assert.rejects(knowsModel({ model, key: 'k' }), { kind: 'auth' });
  assert.deepEqual([server.seen[0].method, server.seen[0].path], ['GET', '/v1/models/made-up-model']);
});

test('the origin names adapter, model and account, and an unknown adapter is an error', () => {
  const model = { id: 'm', adapter: FORMAT, address: 'https://red.example', keyVar: 'RED_KEY', abilities: {} };
  const { origin, resultPlace } = targetOf(model);
  assert.deepEqual([origin, resultPlace], [{ adapter: FORMAT, model: 'm', account: 'RED_KEY' }, 'before-user-text']);
  assert.equal(targetOf({ ...model, keyVar: undefined }).origin.account, 'none');
  assert.throws(() => targetOf({ ...model, adapter: 'constructor' }), /m names the unknown adapter constructor/);
});

test('an adapter that ends without an answer is a failure', async (t) => {
  const server = await serve(t, [TEXT]);
  const { adapters } = await import('../call.ts');
  const quiet = { ...adapters[FORMAT], async *read() {} };
  await assert.rejects(call(server.address, { adapters: { [FORMAT]: quiet } }), { kind: 'interrupted' });
});

test('the fake server closes, also with a silent connection', async () => {
  const server = await startFakeServer([{ body: 'data: x\n\n', then: 'silence' }]);
  const open = await fetch(server.address);
  const limit = new Promise((resolve) => setTimeout(resolve, 5000, 'still open').unref());
  assert.equal(await Promise.race([server.close(), limit]), undefined);
  await open.body!.cancel().catch(() => {});
});

test('the fake server listens on this machine only', async (t) => {
  const { address } = await serve(t, [TEXT]);
  assert.match(address, /^http:\/\/127\.0\.0\.1:\d+$/);
});

test('a project can bring its own adapters under its own names', async (t) => {
  const { adapters } = await import('../call.ts');
  const own = { mine: { ...adapters[FORMAT], callId: (n: number) => `mine_${n}` } };
  const server = await serve(t, [{ body: '{}' }]);
  const model = { id: 'm', adapter: 'mine', address: server.address, abilities: {} };
  assert.equal(targetOf(model, own).callId(1), 'mine_1');
  assert.equal(await knowsModel({ model, key: 'k', adapters: own }), true);
});

test('the fake server reads long bodies, names its content, and can fall silent or break off without a word', async (t) => {
  const server = await serve(t, [{ body: '' }, errorBefore(FORMAT), { then: 'silence' }, { then: 'break' }]);
  const long = '€'.repeat(300_000);
  const first = await fetch(server.address, { method: 'POST', body: long });
  assert.equal(first.headers.get('content-type'), 'text/event-stream');
  assert.ok(server.seen[0].body === long, 'the long body changed on its way');
  assert.equal((await fetch(server.address)).headers.get('content-type'), 'application/json');
  const stop = new AbortController();
  const limit = setTimeout(() => stop.abort(new Error('no headers')), 5000);
  const silent = await fetch(server.address, { signal: stop.signal });
  clearTimeout(limit);
  assert.equal(silent.status, 200);
  await silent.body!.cancel();
  await assert.rejects(fetch(server.address).then((response) => response.text()), TypeError);
});

test('a fake server that still waits keeps no process alive', async (t) => {
  const timers = () => process.getActiveResourcesInfo().filter((name) => name === 'Timeout').length;
  const server = await serve(t, [{ waitMs: 60_000 }]);
  const before = timers();
  const stop = new AbortController();
  const asked = fetch(server.address, { signal: stop.signal }).catch(() => {});
  while (server.seen.length === 0) await new Promise((resolve) => setImmediate(resolve));
  assert.equal(timers(), before);
  stop.abort();
  await asked;
});
