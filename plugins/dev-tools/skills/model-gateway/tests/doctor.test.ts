import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { mkdtempSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import type { TestContext } from 'node:test';
import { fileURLToPath } from 'node:url';
import { doctor } from '../kit/doctor.ts';
import type { Setup } from '../kit/doctor.ts';
import { recorded, startFakeServer } from '../kit/fake-server.ts';
import type { FakeAnswer, Script, Seen } from '../kit/fake-server.ts';

const FORMAT = 'google-interactions';
const ORDER = '{\\"customer\\":\\"Ada\\",\\"items\\":[{\\"name\\":\\"pen\\",\\"count\\":2},{\\"name\\":\\"book\\",\\"count\\":1}]}';

/** A provider that does what it is asked. */
function willing({ method, body }: Seen): FakeAnswer {
  if (method === 'GET') return { body: '{}' };
  const [tool] = JSON.parse(body).tools;
  if (!tool) return recorded(FORMAT, 'text');
  const args = tool.name === 'note' ? '{\\"text\\":\\"hello\\"}' : ORDER;
  const call = recorded(FORMAT, 'one-call').body;
  return { body: call.replace('weather', tool.name).replace('{\\"city\\":', '').replace('\\"Oslo\\"}', args) };
}

async function serve(t: TestContext, script: Script) {
  const server = await startFakeServer(script);
  t.after(() => server.close());
  return server;
}

const setupFor = (address: string, more: Partial<Setup> = {}): Setup => ({
  catalog: {
    models: { 'big-1': { adapter: FORMAT, address, keyVar: 'RED_KEY', abilities: { thinking: ['low'] } } },
    roles: { main: { models: ['big-1'], settings: { thinking: 'low' } } },
  },
  allowedHosts: [new URL(address).host],
  prices: { readOn: '2026-12-27', models: { 'big-1': { input: 10, output: 50 } } },
  ...more,
});

async function examine(setup: Setup, { live = true, env = { RED_KEY: 'made-up-key' } }: { live?: boolean; env?: Record<string, string> } = {}) {
  const lines: string[] = [];
  const healthy = await doctor(setup, { env, live, print: (line) => lines.push(line) });
  return { healthy, lines };
}
const NEVER = 'Never checked here: long talks and a change of provider (run the kit), images, limits under load, today\'s prices, and what a provider does with the data.';

test('a healthy model passes everything, and the cost stands ahead of the first call', async (t) => {
  const server = await serve(t, willing);
  const seenAt: number[] = [];
  const lines: string[] = [];
  const healthy = await doctor(setupFor(server.address), { env: { RED_KEY: 'made-up-key' }, live: true, print: (line) => { lines.push(line); seenAt.push(server.seen.length); } });
  assert.equal(healthy, true);
  assert.deepEqual(lines, [
    'ok   main, big-1: key',
    'ok   main, big-1: address',
    'A live run makes 3 paid calls: a tiny call, a tool call, a schema for each model that is ready.',
    'It costs at most about 0.33 US dollars, by the prices of 2026-12-27.',
    'ok   main, big-1: model known',
    'ok   main, big-1: a tiny call',
    'ok   main, big-1: a tool call',
    'ok   main, big-1: a schema',
    NEVER,
  ]);
  assert.deepEqual(seenAt.slice(0, 4), [0, 0, 0, 0]);
  assert.deepEqual(server.seen.map(({ method }) => method), ['GET', 'POST', 'POST', 'POST']);
  assert.deepEqual(JSON.parse(server.seen[1].body).generation_config, { thinking_level: 'low', max_output_tokens: 2000 });
});

test('without --live it calls nobody and says what it left out', async (t) => {
  const server = await serve(t, willing);
  const { healthy, lines } = await examine(setupFor(server.address), { live: false });
  assert.equal(healthy, true);
  assert.equal(server.seen.length, 0);
  assert.deepEqual(lines.slice(4), ['Not checked without --live: whether the provider knows the model, a tiny call, a tool call, a schema.', NEVER]);
});

test('a missing key and an unreachable service are two messages', async (t) => {
  const server = await serve(t, willing);
  const missing = await examine(setupFor(server.address), { env: {} });
  assert.equal(missing.healthy, false);
  assert.equal(missing.lines[0], 'BAD  main, big-1: key: the key is missing: big-1 needs a key in RED_KEY');
  assert.match(missing.lines[2], /^A live run makes 0 paid calls/);
  assert.equal(server.seen.length, 0);

  const gone = await startFakeServer([]);
  await gone.close();
  const unreachable = await examine(setupFor(gone.address));
  assert.equal(unreachable.healthy, false);
  assert.match(unreachable.lines[4], /^BAD {2}main, big-1: model known: the service is not reachable: cannot reach 127\.0\.0\.1:\d+: ECONNREFUSED$/);
  assert.equal(unreachable.lines[5], 'Not checked for main, big-1: a tiny call, a tool call, a schema.');
  assert.equal(unreachable.lines[6], NEVER);
});

test('an address that is not allowed gets nothing', async (t) => {
  const server = await serve(t, willing);
  const { healthy, lines } = await examine(setupFor(server.address, { allowedHosts: ['red.example'] }));
  assert.equal(healthy, false);
  assert.match(lines[1], /^BAD {2}main, big-1: address: 127\.0\.0\.1:\d+ is not in allowedHosts$/);
  assert.equal(server.seen.length, 0);
  const plain = await examine(setupFor('http://red.example'), { live: false });
  assert.equal(plain.lines[1], 'BAD  main, big-1: address: only https may leave this machine');
  for (const address of ['https://red.example', 'http://localhost:1', 'http://127.0.0.1:1', 'http://[::1]:1']) {
    assert.equal((await examine(setupFor(address), { live: false })).healthy, true, address);
  }
});

test('a live run names what it skipped for a model that is not ready', async (t) => {
  const server = await serve(t, willing);
  const elsewhere = await serve(t, willing);
  const model = { adapter: FORMAT, address: server.address, abilities: {} };
  const catalog = {
    models: { a: model, b: { ...model, keyVar: 'BLUE_KEY' }, c: { ...model, address: elsewhere.address } },
    roles: { main: { models: ['a'] }, quick: { models: ['b'] }, judge: { models: ['c'] } },
  };
  const { healthy, lines } = await examine(setupFor(server.address, { catalog }));
  assert.equal(healthy, false);
  assert.match(lines[2], /^BAD {2}quick, b: key: the key is missing/);
  assert.match(lines[5], /^BAD {2}judge, c: address: .* is not in allowedHosts$/);
  assert.deepEqual(lines.filter((line) => line.startsWith('Not checked')), [
    'Not checked for quick, b: model known, a tiny call, a tool call, a schema.',
    'Not checked for judge, c: model known, a tiny call, a tool call, a schema.',
  ]);
  assert.deepEqual([server.seen.length, elsewhere.seen.length], [4, 0]);
  const offline = await examine(setupFor(server.address, { catalog }), { live: false });
  assert.deepEqual(offline.lines.filter((line) => line.startsWith('Not checked')).length, 1);
});

test('an unknown model, a wrong key, an overloaded and a slow service each say so', async (t) => {
  for (const [status, words] of [[404, 'the provider does not know big-1'], [401, 'auth: 401'], [529, 'overloaded: 529'], [504, 'the service is not reachable: 504']] as const) {
    const server = await serve(t, [{ status, body: '' }]);
    const { healthy, lines } = await examine(setupFor(server.address));
    assert.equal(healthy, false);
    assert.equal(lines[4], `BAD  main, big-1: model known: ${words}`);
    assert.equal(server.seen.length, 1);
  }
});

test('a model that calls no tool, another tool, or breaks the schema is found', async (t) => {
  const only = (change: (request: Seen) => FakeAnswer | undefined) => (request: Seen) => change(request) ?? willing(request);
  const asks = ({ method, body }: Seen, name: string) => method === 'POST' && JSON.parse(body).tools[0]?.name === name;
  const lineOf = async (script: Script, n: number) => (await examine(setupFor((await serve(t, script)).address))).lines[n];

  assert.equal(await lineOf(only((request) => (asks(request, 'note') ? recorded(FORMAT, 'text') : undefined)), 6), 'BAD  main, big-1: a tool call: the model did not call the tool');
  assert.equal(await lineOf(only((request) => (asks(request, 'order') ? recorded(FORMAT, 'one-call') : undefined)), 7), 'BAD  main, big-1: a schema: the model did not call the tool');
  assert.equal(await lineOf(only((request) => (asks(request, 'order') ? recorded(FORMAT, 'text') : undefined)), 7), 'BAD  main, big-1: a schema: the model did not call the tool');
  const zero = only((request) => (asks(request, 'order') ? { body: willing(request).body!.replace('\\"count\\":2', '\\"count\\":0') } : undefined));
  assert.equal(await lineOf(zero, 8), NEVER); // nothing is left after the last step
  assert.match(await lineOf(zero, 7), /^BAD {2}main, big-1: a schema: the input breaks the schema: .*at least 1/);
  assert.equal(await lineOf(only(({ method, body }) => (method === 'POST' && JSON.parse(body).tools.length === 0 ? recorded(FORMAT, 'one-call') : undefined)), 5), 'BAD  main, big-1: a tiny call: the answer has no text');
});

test('a model without a price has an unknown cost, and a smaller limit of the role stays', async (t) => {
  const server = await serve(t, willing);
  const { catalog } = setupFor(server.address);
  const small = { ...catalog, models: { 'big-1': { ...catalog.models['big-1'], abilities: { maxOutput: { min: 1, max: 9000 } } } }, roles: { main: { models: ['big-1'], settings: { maxOutput: 500 } } } };
  const { lines } = await examine(setupFor(server.address, { catalog: small, prices: undefined }));
  assert.equal(lines[3], 'Its cost is unknown: no price for big-1.');
  assert.equal(JSON.parse(server.seen[1].body).generation_config.max_output_tokens, 500);
  const large = { ...small, roles: { main: { models: ['big-1'], settings: { maxOutput: 9000 } } } };
  await examine(setupFor(server.address, { catalog: large }));
  assert.equal(JSON.parse(server.seen[5].body).generation_config.max_output_tokens, 2000);
  assert.equal((await examine(setupFor(server.address, { prices: { readOn: 'x', models: {} } }), { live: false })).lines[3], 'Its cost is unknown: no price for big-1.');
});

test('a model may reason before it calls a tool, and an inherited name has no price', async (t) => {
  const thought = recorded(FORMAT, 'reasoning-and-call').body;
  const server = await serve(t, (request) => (request.method === 'POST' && JSON.parse(request.body).tools[0]?.name === 'note'
    ? { body: thought.replace('"name":"weather"', '"name":"note"') } : willing(request)));
  assert.equal((await examine(setupFor(server.address))).lines[6], 'ok   main, big-1: a tool call');
  const { catalog } = setupFor(server.address);
  const odd = { models: { constructor: catalog.models['big-1'] }, roles: { main: { models: ['constructor'] } } };
  assert.equal((await examine(setupFor(server.address, { catalog: odd }), { live: false })).lines[3], 'Its cost is unknown: no price for constructor.');
});

test('without prices and without a ready model there is no day to name, and a mistake in the setup is an error', async (t) => {
  const server = await serve(t, willing);
  assert.equal((await examine(setupFor(server.address, { prices: undefined }), { env: {} })).lines[3], 'It costs at most about 0.00 US dollars.');
  const { catalog } = setupFor(server.address);
  const wrong = { ...catalog, models: { 'big-1': { ...catalog.models['big-1'], adapter: 'made-up' } } };
  await assert.rejects(examine(setupFor(server.address, { catalog: wrong })), /unknown adapter made-up/);
});

test('every role and every model of it is checked', async (t) => {
  const server = await serve(t, willing);
  const model = { adapter: FORMAT, address: server.address, abilities: {} };
  const catalog = { models: { a: model, b: model }, roles: { main: { models: ['a', 'b'] }, quick: { models: ['b'] } } };
  const { lines } = await examine(setupFor(server.address, { catalog, prices: { readOn: '2026-12-27', models: { a: { input: 1, output: 1 }, b: { input: 1, output: 1 } } } }), { live: false, env: {} });
  assert.deepEqual(lines.slice(0, 6).map((line) => line.replace(/^ok {3}/, '')), ['main, a: key', 'main, a: address', 'main, b: key', 'main, b: address', 'quick, b: key', 'quick, b: address']);
  assert.match(lines[6], /^A live run makes 9 paid calls/);
  assert.match(lines[7], /0\.03 US dollars/);
});

test('the command reads its setup from a file and ends with 0 or 1', async (t) => {
  const server = await serve(t, willing);
  const folder = mkdtempSync(join(tmpdir(), 'doctor-'));
  t.after(() => rmSync(folder, { recursive: true }));
  const file = join(folder, 'setup.json');
  writeFileSync(file, JSON.stringify(setupFor(server.address)));
  const script = new URL('../kit/doctor.ts', import.meta.url);
  const node = (env: Record<string, string>, args: string[]) => new Promise<{ code: unknown; out: string }>((resolve) => {
    execFile(process.execPath, args, { env }, (error, out) => resolve({ code: error?.code ?? 0, out }));
  });
  const run = (env: Record<string, string>, ...flags: string[]) => node(env, [fileURLToPath(script), file, ...flags]);
  const offline = await run({ RED_KEY: 'made-up-key' });
  assert.deepEqual([offline.code, server.seen.length], [0, 0]);
  assert.match(offline.out, /Not checked without --live/);
  const live = await run({ RED_KEY: 'made-up-key' }, '--live');
  assert.deepEqual([live.code, server.seen.length], [0, 4]);
  assert.doesNotMatch(live.out, /made-up-key/);
  assert.equal((await run({})).code, 1);
  // Through a link it is still a command, and an import runs nothing.
  symlinkSync(fileURLToPath(script), join(folder, 'link.ts'));
  assert.match((await node({ RED_KEY: 'made-up-key' }, [join(folder, 'link.ts'), file])).out, /Not checked without --live/);
  assert.deepEqual(await node({}, ['--input-type=module', '-e', `await import(${JSON.stringify(script.href)})`]), { code: 0, out: '' });
});
