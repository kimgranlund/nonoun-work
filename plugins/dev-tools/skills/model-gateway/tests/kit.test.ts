import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import type { Adapter, Ask, Event } from '../adapters/shared.ts';
import { adapters } from '../call.ts';
import type { ErrorKind } from '../core/errors.ts';
import { runKit } from '../kit/checks.ts';
import type { Subject, Talk } from '../kit/checks.ts';
import other from '../kit/example/connect.ts';
import { recorded, signatureOf, startFakeServer } from '../kit/fake-server.ts';
import { ours } from '../kit/ours.ts';
import { historyOf } from '../kit/wire.ts';

const FORMATS = ['openai-responses', 'anthropic-messages', 'google-interactions'];

/** The names of the red checks, when each of them is red for all formats. */
async function redOf(subject: Subject): Promise<string[]> {
  const red = (await runKit(subject)).filter(({ problem }) => problem !== undefined);
  const names = [...new Set(red.map(({ check }) => check))];
  assert.equal(red.length, names.length * subject.formats.length, `not red everywhere: ${JSON.stringify(red)}`);
  return names;
}

/** Our gateway with one fault in all its adapters. */
const withAdapters = (change: (adapter: Adapter) => Partial<Adapter>) => ours({
  adapters: Object.fromEntries(Object.entries(adapters).map(([name, adapter]) => [name, { ...adapter, ...change(adapter) }])),
});
const withAsk = (change: (ask: Ask) => Ask) => withAdapters(({ build }) => ({ build: (ask) => build(change(ask)) }));
const withEvents = (change: (event: Event) => Event) => withAdapters(({ read }) => ({
  async *read(events) { for await (const event of read(events)) yield change(event); },
}));
/** Takes some failures for a proper end, with what has come so far. */
const accepting = (kind: ErrorKind, parts?: any[]) => withAdapters(({ read }) => ({
  async *read(events) {
    let text = '';
    try {
      for await (const event of read(events)) {
        if (event.type === 'text') text += event.delta;
        yield event;
      }
    } catch (error: any) {
      if (error.kind !== kind) throw error;
      yield { type: 'finish', parts: parts ?? [{ type: 'text', text }], raw: '[]', model: '' };
    }
  },
}));

test('our gateway passes every check in every format', async () => {
  const results = await runKit(ours());
  assert.deepEqual(results.filter(({ problem, skipped }) => problem !== undefined || skipped), []);
  assert.deepEqual([...new Set(results.map(({ format }) => format))], FORMATS);
  assert.deepEqual(results.filter(({ format }) => format === 'openai-responses').map(({ check }) => check), [
    'the signature comes back',
    'each result belongs to its call',
    'the cache is counted once',
    'a stream without its end is a failure',
    'the status is checked',
    'broken arguments do not run',
    'no setting is dropped in silence',
    'a key goes only to its own provider',
    'a tool runs once, also after a retry',
    'a redirect is not followed',
    'the path of a proxy stays',
    'an error inside the stream is a failure',
    'a token limit inside a call is a failure',
    'a talk goes on at every other provider',
  ]);
});

test('planted fault: a dropped signature', async () => {
  const subject = withEvents((event) => (event.type === 'finish' ? { ...event, raw: event.raw.replace(/made-up-signature-[a-z-]+/, '') } : event));
  assert.deepEqual(await redOf(subject), ['the signature comes back']);
});

test('planted fault: swapped results', async () => {
  const swap = (message: any) => {
    const results = (message.parts ?? []).filter((part: any) => part.type === 'tool_result');
    if (results.length < 2) return message;
    const contents = results.map(({ content }: any) => content).reverse();
    return { ...message, parts: message.parts.map((part: any) => (part.type === 'tool_result' ? { ...part, content: contents.shift() } : part)) };
  };
  const red = await redOf(withAsk((ask) => ({ ...ask, messages: ask.messages.map(swap) })));
  assert.deepEqual(red, ['each result belongs to its call', 'a talk goes on at every other provider']);
});

test('planted fault: results paired in the order they finish', async () => {
  const inner = ours();
  const red = await redOf({
    ...inner,
    start(setup) {
      const waiting: ((result: string) => void)[] = [];
      const runTool = (name: string, args: unknown) => new Promise<string>((resolve) => {
        waiting.push(resolve);
        setup.runTool(name, args).then((result) => waiting.shift()!(result));
      });
      return inner.start({ ...setup, runTool });
    },
  });
  assert.deepEqual(red, ['each result belongs to its call', 'a talk goes on at every other provider']);
});

test('planted fault: the cache counted twice', async () => {
  const subject = withEvents((event) => (event.type === 'usage' ? { ...event, usage: { ...event.usage, input: event.usage.input + event.usage.cacheRead } } : event));
  assert.deepEqual(await redOf(subject), ['the cache is counted once']);
});

test('planted fault: a stream without its end taken as success', async () => {
  assert.deepEqual(await redOf(accepting('interrupted')), ['a stream without its end is a failure']);
});

test('planted fault: an unchecked status', async () => {
  const blind: typeof fetch = async (url, init) => {
    const response = await fetch(url, init);
    return new Response(response.body, { headers: response.headers });
  };
  assert.ok((await redOf(ours({ fetch: blind }))).includes('the status is checked'));
});

test('planted fault: cut arguments become an empty object', async () => {
  const red = await redOf(accepting('bad_tool_input', [{ type: 'tool_call', id: 'c1', name: 'weather', args: {} }]));
  assert.deepEqual(red, ['broken arguments do not run']);
});

test('planted fault: a setting dropped without a word', async () => {
  const red = await redOf(withAsk((ask) => ({ ...ask, settings: { maxOutput: 100 } })));
  assert.deepEqual(red, ['no setting is dropped in silence']);
});

test('planted fault: a key sent to another provider', async () => {
  let first: string | undefined;
  const red = await redOf(withAsk((ask) => ({ ...ask, key: (first ??= ask.key) })));
  assert.deepEqual(red, ['a key goes only to its own provider']);
});

test('planted fault: the key of the first provider goes along, or no key goes out at all', async () => {
  let first: string | undefined;
  const along = withAdapters(({ build }) => ({
    build(ask) {
      const request = build(ask);
      return { ...request, headers: { ...request.headers, 'x-first-key': (first ??= ask.key!) } };
    },
  }));
  assert.deepEqual(await redOf(along), ['a key goes only to its own provider']);
  assert.deepEqual(await redOf(withAsk((ask) => ({ ...ask, key: undefined }))), ['a key goes only to its own provider']);
});

test('planted fault: the signature goes along to another provider', async () => {
  let signature = '';
  const subject = withAdapters(({ build, read }) => ({
    build: (ask) => build({ ...ask, prompt: ask.prompt + signature }),
    async *read(events) {
      for await (const event of read(events)) {
        if (event.type === 'finish') signature = /made-up-signature-[a-z-]+/.exec(event.raw)?.[0] ?? signature;
        yield event;
      }
    },
  }));
  assert.deepEqual(await redOf(subject), ['a talk goes on at every other provider']);
});

test('planted fault: the turn at the next provider does not finish', async () => {
  const inner = ours();
  const red = await redOf({
    ...inner,
    start(setup) {
      const talk = inner.start(setup);
      let first: string | undefined;
      return { say: async (text, place, settings) => ({ ...await talk.say(text, place, settings), finished: (first ??= place.format) === place.format }) };
    },
  });
  assert.deepEqual(red, ['a talk goes on at every other provider']);
});

test('planted fault: a tool runs twice after a retry', async () => {
  const inner = ours({ tries: 1 });
  const again = (setup: Parameters<Subject['start']>[0]): Talk => {
    let talk = inner.start(setup);
    return {
      async say(...turn) {
        try {
          return await talk.say(...turn);
        } catch {
          talk = inner.start(setup); // the whole turn starts again, its tools too
          return talk.say(...turn);
        }
      },
    };
  };
  assert.deepEqual(await redOf({ ...inner, start: again }), ['a tool runs once, also after a retry']);
});

test('planted fault: a redirect is followed', async () => {
  const follows: typeof fetch = (url, init) => fetch(url, { ...init, redirect: 'follow' });
  assert.deepEqual(await redOf(ours({ fetch: follows })), ['a redirect is not followed']);
});

test('planted fault: a redirect is followed before it fails, or passes for an answer', async () => {
  const late: typeof fetch = async (url, init) => {
    const response = await fetch(url, { ...init, redirect: 'follow' });
    if (response.redirected) throw new TypeError('too late');
    return response;
  };
  assert.deepEqual(await redOf(ours({ fetch: late })), ['a redirect is not followed']);
  const formats: Record<string, string> = { responses: 'openai-responses', messages: 'anthropic-messages', interactions: 'google-interactions' };
  const blind: typeof fetch = async (url, init) => {
    const response = await fetch(url, init);
    return response.status === 307 ? new Response(recorded(formats[String(url).split('/').at(-1)!], 'text').body) : response;
  };
  assert.deepEqual(await redOf(ours({ fetch: blind })), ['a redirect is not followed']);
});

test('planted fault: the path behind a proxy is lost', async () => {
  const forgets: typeof fetch = (url, init) => fetch(String(url).replace(/(:\d+).*(\/v1)/, '$1$2'), init);
  assert.deepEqual(await redOf(ours({ fetch: forgets })), ['the path of a proxy stays']);
});

test('planted fault: complete after an error inside the stream', async () => {
  const red = await redOf(accepting('overloaded'));
  assert.deepEqual(red, ['an error inside the stream is a failure']);
});

test('planted fault: a token limit inside a call ends the turn as if it were fine', async () => {
  assert.deepEqual(await redOf(accepting('cut_tool_call')), ['a token limit inside a call is a failure']);
  // It reports the failure, but only after it has run the cut call.
  const inner = ours();
  const runs = (setup: Parameters<Subject['start']>[0]): Talk => {
    const talk = inner.start(setup);
    return {
      say: (...turn) => talk.say(...turn).catch(async (error) => {
        if (error.kind === 'cut_tool_call') await setup.runTool('weather', { city: 'Os' });
        throw error;
      }),
    };
  };
  assert.deepEqual(await redOf({ ...inner, start: runs }), ['a token limit inside a call is a failure']);
});

for (const [from, to] of [
  ['openai-responses', 'anthropic-messages'],
  ['openai-responses', 'google-interactions'],
  ['anthropic-messages', 'openai-responses'],
  ['anthropic-messages', 'google-interactions'],
  ['google-interactions', 'openai-responses'],
  ['google-interactions', 'anthropic-messages'],
]) {
  test(`a talk with a tool loop goes from ${from} to ${to} and back`, async (t) => {
    const first = await startFakeServer([recorded(from, 'reasoning-and-call'), recorded(from, 'two-calls'), recorded(from, 'text')]);
    t.after(() => first.close());
    const second = await startFakeServer([recorded(to, 'reasoning-and-call'), recorded(to, 'text')]);
    t.after(() => second.close());
    const at = (format: string, { address }: { address: string }) => ({ format, address, model: `made-up-${format}`, key: 'made-up-key' });
    const talk = ours().start({
      prompt: 'Answer briefly.',
      tools: [{ name: 'weather', description: 'D', schema: { type: 'object', properties: { city: { type: 'string' } }, required: ['city'] } }],
      runTool: async (_name, { city }) => `weather in ${city}`,
    });
    await talk.say('Lima, Oslo and Bergen?', at(from, first));
    await talk.say('And Lima again?', at(to, second));
    await talk.say('Thanks', at(from, first));

    const start = [
      'user: Lima, Oslo and Bergen?',
      'call 1: weather {"city":"Lima"}', 'result 1: weather in Lima',
      'call 2: weather {"city":"Oslo"}', 'call 3: weather {"city":"Bergen"}', 'result 2: weather in Oslo', 'result 3: weather in Bergen',
      'assistant: Rain in Oslo, 12 °C.',
      'user: And Lima again?',
    ];
    const loop = ['call 4: weather {"city":"Lima"}', 'result 4: weather in Lima'];
    assert.deepEqual(historyOf(to, second.seen[0].body), start);
    assert.deepEqual(historyOf(to, second.seen[1].body), [...start, ...loop]);
    assert.deepEqual(historyOf(from, first.seen[3].body), [...start, ...loop, 'assistant: Rain in Oslo, 12 °C.', 'user: Thanks']);

    const signatures = (body: string) => FORMATS.filter((format) => body.includes(signatureOf(format)));
    // The control: at its own provider the signature is there, also when the talk comes back.
    assert.deepEqual(first.seen.map(({ body }) => signatures(body)), [[], [from], [from], [from]]);
    assert.deepEqual(second.seen.map(({ body }) => signatures(body)), [[], [to]]);
  });
}

test('the reader of requests tells wrong histories apart', () => {
  const call = (id: string) => ({ type: 'function_call', call_id: id, name: 'n', arguments: '{}' });
  const result = (id: string) => ({ type: 'function_call_output', call_id: id, output: 'r' });
  const lines = historyOf('openai-responses', JSON.stringify({ input: [call('a'), call('a'), result('a'), result('b')] }));
  assert.deepEqual(lines, ['call 1: n {}', 'second call with the id a', 'result 1: r', 'result without a call: r']);
});

test('the kit runs against a gateway that is not ours, and finds the faults left in it', async () => {
  const results = await runKit(other);
  assert.deepEqual(results.filter(({ problem }) => problem !== undefined).map(({ check }) => check), [
    'a stream without its end is a failure',
    'the status is checked',
    'no setting is dropped in silence',
    'an error inside the stream is a failure',
  ]);
  assert.deepEqual(results.filter(({ skipped }) => skipped).map(({ check }) => check), ['a talk goes on at every other provider']);
  assert.equal(results.length, 14);
});

test('a gateway that never answers is red and does not hang the kit', async () => {
  const results = await runKit({ name: 'stuck', formats: ['openai-responses'], start: () => ({ say: () => new Promise(() => {}) }) }, { limitMs: 20 });
  assert.equal(results.filter(({ problem }) => problem === 'no end after 20 ms').length, 13);
});

test('a gateway that never tries again passes too', async () => {
  assert.deepEqual(await redOf(ours({ tries: 1 })), []);
});

test('a gateway may reject with a text, and one that rejects with nothing has lost the words', async () => {
  const rejecting = (reason: (error: Error) => unknown): Subject => {
    const inner = ours();
    return { ...inner, start: (setup) => ({ say: ((talk) => (...turn: Parameters<Talk['say']>) => talk.say(...turn).catch((error) => { throw reason(error); }))(inner.start(setup)) }) };
  };
  assert.deepEqual(await redOf(rejecting(({ message }) => message)), []);
  const red = (await runKit(rejecting(() => undefined))).filter(({ problem }) => problem !== undefined);
  assert.deepEqual([...new Set(red.map(({ check, problem }) => `${check}: ${problem}`))], ['the status is checked: the words of the provider are lost: undefined']);
});

test('planted fault: a gateway that always rejects, with whatever it likes', async () => {
  for (const [reason, words] of [
    ['always broken', 'always broken'], [undefined, 'undefined'], [null, 'null'], [{ code: 7 }, '[object Object]'], [new Error('broken'), 'broken'],
    [Object.create(null), 'it threw something that cannot be written as text'],
  ]) {
    const subject = { name: 'broken', formats: FORMATS, start: () => ({ say: () => Promise.reject(reason) }) };
    // The five others are about a turn that has to fail, or may, and this one does.
    assert.deepEqual(await redOf(subject), [
      'the signature comes back',
      'each result belongs to its call',
      'the cache is counted once',
      'the status is checked',
      'broken arguments do not run',
      'a key goes only to its own provider',
      'a tool runs once, also after a retry',
      'the path of a proxy stays',
      'a talk goes on at every other provider',
    ]);
    assert.equal((await runKit(subject))[0].problem, words);
  }
});

test('a gateway that cannot start is red everywhere and does not end the kit', async () => {
  const results = await runKit({ name: 'broken', formats: ['openai-responses'], start: () => { throw new Error('no start'); } });
  assert.equal(results.filter(({ problem }) => problem === 'no start').length, 13);
  await new Promise((resolve) => setImmediate(resolve));
});

test('a gateway that does nothing passes no check, and the kit leaves no timer behind', async () => {
  const timers = () => process.getActiveResourcesInfo().filter((name) => name === 'Timeout').length;
  const before = timers();
  const idle = async () => ({ text: '', finished: true, usage: [], warnings: [] });
  const results = await runKit({ name: 'idle', formats: ['openai-responses'], start: () => ({ say: idle }) });
  assert.deepEqual(results.filter(({ problem }) => problem === undefined).map(({ check }) => check), ['a talk goes on at every other provider']);
  assert.equal(results[0].problem, 'the second request lacks the signature of the first answer');
  assert.equal(timers(), before);
});

const at = ({ address }: { address: string }) => ({ format: 'openai-responses', address, model: 'made-up-model', key: 'made-up-key' });
const weather = (schema: object, name = 'weather') => ({ name, description: 'D', schema: { type: 'object', properties: { city: { type: 'string', ...schema } }, required: ['city'] } });

test('our small file gives wrong arguments and unknown tools back to the model', async (t) => {
  const answerTo = async (tool: ReturnType<typeof weather>) => {
    const server = await startFakeServer([recorded('openai-responses', 'one-call'), recorded('openai-responses', 'unknown-event')]);
    t.after(() => server.close());
    const talk = ours().start({ prompt: 'P', tools: [tool], runTool: async () => assert.fail('it ran') });
    const { warnings } = await talk.say('Oslo?', at(server));
    assert.deepEqual(warnings, ['unknown event response.made_up_news']);
    return historyOf('openai-responses', server.seen[1].body).at(-1)!;
  };
  assert.match(await answerTo(weather({ minLength: 10 })), /^result 1: Error: .*must have at least 10 characters/);
  assert.match(await answerTo(weather({}, 'other')), /^result 1: Error: .*unknown tool/);
});

const NOT_FINISHED = 'Error: The tool did not finish, and it may have changed something: ';

for (const broken of ['Oslo', 'Bergen']) {
  test(`our small file keeps what one tool did when the other one throws (${broken})`, { timeout: 5000 }, async (t) => {
    const server = await startFakeServer([recorded('openai-responses', 'two-calls'), recorded('openai-responses', 'text')]);
    t.after(() => server.close());
    const changed: string[] = [];
    const runTool = async (_name: string, { city }: { city: string }) => {
      if (city === broken) throw new Error('no such file');
      await new Promise((resolve) => setTimeout(resolve, 20)); // it is still running when the other one throws
      changed.push(city);
      return `changed ${city}`;
    };
    const talk = ours().start({ prompt: 'P', tools: [weather({})], runTool });
    await talk.say('Both', at(server)).catch(() => talk.say('And now?', at(server)));
    assert.deepEqual(changed, [broken === 'Oslo' ? 'Bergen' : 'Oslo']);
    assert.deepEqual(historyOf('openai-responses', server.seen[1].body), [
      'user: Both', 'call 1: weather {"city":"Oslo"}', 'call 2: weather {"city":"Bergen"}',
      ...['Oslo', 'Bergen'].map((city, n) => `result ${n + 1}: ${city === broken ? `${NOT_FINISHED}no such file` : `changed ${city}`}`),
    ]);
  });
}

test('our small file records what ran when the talk is stopped while tools run', { timeout: 5000 }, async (t) => {
  const server = await startFakeServer([recorded('openai-responses', 'two-calls'), recorded('openai-responses', 'text')]);
  t.after(() => server.close());
  const stop = new AbortController();
  const runTool = async (_name: string, { city }: { city: string }) => {
    if (city === 'Bergen') return 'changed Bergen';
    setTimeout(() => stop.abort(new Error('the person stopped it')), 20);
    return new Promise<string>(() => {}); // it never ends
  };
  const talk = ours().start({ prompt: 'P', tools: [weather({})], runTool });
  await assert.rejects(talk.say('Both', at(server), {}, stop.signal), /^Error: the person stopped it$/);
  assert.equal(server.seen.length, 1);
  await talk.say('And now?', at(server));
  assert.deepEqual(historyOf('openai-responses', server.seen[1].body).slice(-3), [
    `result 1: ${NOT_FINISHED}the person stopped it`, 'result 2: changed Bergen', 'user: And now?',
  ]);
});

test('our small file starts no tool after the talk was stopped', { timeout: 5000 }, async (t) => {
  const server = await startFakeServer([recorded('openai-responses', 'two-calls'), recorded('openai-responses', 'text')]);
  t.after(() => server.close());
  const stop = new AbortController();
  const ran: string[] = [];
  const runTool = async (_name: string, { city }: { city: string }) => {
    ran.push(city);
    stop.abort(new Error('the person stopped it'));
    return `changed ${city}`;
  };
  const talk = ours().start({ prompt: 'P', tools: [weather({})], runTool });
  await assert.rejects(talk.say('Both', at(server), {}, stop.signal), /^Error: the person stopped it$/);
  await talk.say('And now?', at(server));
  assert.deepEqual(ran, ['Oslo']);
  assert.deepEqual(historyOf('openai-responses', server.seen[1].body).slice(-3), [
    'result 1: changed Oslo', 'result 2: Error: This call was not run.', 'user: And now?',
  ]);
});

test('our small file ends a call at the deadline, also when the talk can be stopped', async (t) => {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  let signal: AbortSignal | undefined;
  let asked = () => {};
  const started = new Promise<void>((resolve) => { asked = resolve; });
  const fetch = (_address: unknown, init: RequestInit) => new Promise<Response>(() => { signal = init.signal!; asked(); });
  const talk = ours({ fetch: fetch as typeof globalThis.fetch }).start({ prompt: 'P', tools: [], runTool: async () => '' });
  const place = { format: 'openai-responses', address: 'http://red.example', model: 'm', key: 'k' };
  const ended = assert.rejects(talk.say('Oslo?', place, {}, new AbortController().signal));
  await started;
  t.mock.timers.tick(10_000);
  await ended;
  assert.equal(signal!.aborted, true);
});

test('our small file stops a call to the provider too', { timeout: 5000 }, async (t) => {
  const server = await startFakeServer([{ then: 'silence' }]);
  t.after(() => server.close());
  const talk = ours().start({ prompt: 'P', tools: [], runTool: async () => '' });
  await assert.rejects(talk.say('Oslo?', at(server), {}, AbortSignal.timeout(50)), { name: 'TimeoutError' });
});

test('our small file tries again without the old reasoning when the provider refuses it', async (t) => {
  const refused = { status: 400, body: '{"error":{"code":"invalid_encrypted_content","message":"x"}}' };
  const server = await startFakeServer([recorded('openai-responses', 'reasoning-and-call'), refused, recorded('openai-responses', 'text')]);
  t.after(() => server.close());
  await ours().start({ prompt: 'P', tools: [weather({})], runTool: async () => 'rain' }).say('Lima?', at(server));
  assert.deepEqual(server.seen.map(({ body }) => body.includes(signatureOf('openai-responses'))), [false, true, false]);
});

test('the command ends with 0 for ours and with 1 for the example', async () => {
  const run = (...files: string[]) => new Promise<{ code: unknown; out: string }>((resolve) => {
    execFile(process.execPath, [fileURLToPath(new URL('../kit/run.ts', import.meta.url)), ...files], (error, out) => resolve({ code: error?.code ?? 0, out }));
  });
  const good = await run();
  assert.equal(good.code, 0);
  assert.match(good.out, /^ok {2}openai-responses: the signature comes back\n/);
  assert.match(good.out, /model-gateway: 42 of 42 checks hold\n$/);
  const bad = await run(fileURLToPath(new URL('../kit/example/connect.ts', import.meta.url)));
  assert.equal(bad.code, 1);
  assert.match(bad.out, /RED openai-responses: the status is checked\n {4}it reports a finished answer: ""\n/);
  assert.match(bad.out, /-- {2}openai-responses: a talk goes on at every other provider \(not checked: it needs a second format\)\n/);
  assert.match(bad.out, /other-gateway: 9 of 13 checks hold\n$/);
});
