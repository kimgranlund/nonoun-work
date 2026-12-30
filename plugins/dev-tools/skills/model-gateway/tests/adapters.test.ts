import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { test } from 'node:test';
import type { Ask, Event } from '../adapters/shared.ts';
import { adapters } from '../call.ts';
import { checkSettings, openCatalog } from '../core/catalog.ts';
import type { GatewayError } from '../core/errors.ts';
import { readEvents } from '../core/events.ts';
import type { Message } from '../core/transcript.ts';
import { errorBefore, recorded, signatureOf } from '../kit/fake-server.ts';
import type { Recording } from '../kit/fake-server.ts';

const OPENAI = 'openai-responses';
const ANTHROPIC = 'anthropic-messages';
const GOOGLE = 'google-interactions';
const FORMATS = [OPENAI, ANTHROPIC, GOOGLE];

type Outcome = { events: Event[]; error?: GatewayError };

async function read(format: string, body: string): Promise<Outcome> {
  const events: Event[] = [];
  try {
    for await (const event of adapters[format].read(readEvents(new Blob([body]).stream()))) events.push(event);
    return { events };
  } catch (error: any) {
    return { events, error };
  }
}
const play = (format: string, name: Recording) => read(format, recorded(format, name).body);
const finishOf = ({ events, error }: Outcome): any => {
  assert.equal(error, undefined);
  return events.at(-1);
};
const kindOf = async (outcome: Promise<Outcome>) => (await outcome).error?.kind;
const only = (events: Event[], type: string): any[] => events.filter((event) => event.type === type);

/** A stream of a format from its bare events. */
const stream = (...events: object[]) => events.map((event) => `data: ${JSON.stringify(event)}\n\n`).join('');

const ask = (more: Partial<Ask> = {}): Ask => ({ model: 'm', key: 'k', prompt: 'P', tools: [], messages: [], settings: { maxOutput: 100 }, ...more });
const bodyOf = (format: string, more: Partial<Ask> = {}) => JSON.parse(adapters[format].build(ask(more)).body!);

test('every adapter names its pages and the day, and uses neither network nor settings', () => {
  for (const file of ['openai-responses.ts', 'anthropic-messages.ts', 'google-interactions.ts']) {
    const source = readFileSync(new URL(`../adapters/${file}`, import.meta.url), 'utf8');
    assert.match(source, /^\/\/ .*read on 2026-12-27, and never tried live:\n(\/\/ https:\/\/\S+\n){5,}/m, file);
  }
  for (const file of readdirSync(new URL('../adapters/', import.meta.url))) {
    const source = readFileSync(new URL(`../adapters/${file}`, import.meta.url), 'utf8');
    assert.doesNotMatch(source, /\bfetch\b|\bprocess\b|\bnode:|withRetry|setTimeout|import\(/, file);
  }
});

test('every recorded answer says that it is written and not recorded live', () => {
  for (const format of FORMATS) {
    const files = readdirSync(new URL(`../kit/recorded/${format}/`, import.meta.url)).sort();
    assert.deepEqual(files, [
      'cut-call.sse', 'cut-off.sse', 'error-before.json', 'error-inside.sse', 'one-call.sse',
      'reasoning-and-call.sse', 'refusal.sse', 'text.sse', 'two-calls.sse', 'unknown-event.sse',
    ]);
    for (const file of files) {
      const text = readFileSync(new URL(`../kit/recorded/${format}/${file}`, import.meta.url), 'utf8');
      assert.match(text.slice(0, 200), /Written for this skill from the provider's documentation on 2026-12-27\. Not recorded live/, `${format} ${file}`);
    }
  }
});

for (const format of FORMATS) {
  const oslo = { type: 'tool_call', id: { [OPENAI]: 'call_oa_oslo', [ANTHROPIC]: 'toolu_an_oslo', [GOOGLE]: 'fc_go_oslo' }[format], name: 'weather', args: { city: 'Oslo' } };
  const bergen = { type: 'tool_call', id: { [OPENAI]: 'call_oa_bergen', [ANTHROPIC]: 'toolu_an_bergen', [GOOGLE]: 'fc_go_bergen' }[format], name: 'weather', args: { city: 'Bergen' } };

  test(`${format}: text comes in pieces and as a whole`, async () => {
    const outcome = await play(format, 'text');
    const { parts, model } = finishOf(outcome);
    assert.deepEqual(only(outcome.events, 'text').map(({ delta }) => delta), ['Rain in Oslo, ', '12 °C.']);
    assert.deepEqual(parts, [{ type: 'text', text: 'Rain in Oslo, 12 °C.' }]);
    assert.equal(model, { [OPENAI]: 'gpt-made-up-1', [ANTHROPIC]: 'claude-made-up-1', [GOOGLE]: 'gemini-made-up-1' }[format]);
    assert.deepEqual(only(outcome.events, 'warning'), []);
  });

  test(`${format}: one call, and two at once`, async () => {
    assert.deepEqual(finishOf(await play(format, 'one-call')).parts, [oslo]);
    assert.deepEqual(finishOf(await play(format, 'two-calls')).parts, [oslo, bergen]);
  });

  test(`${format}: reasoning is shown, and its signature is only in the exact answer`, async () => {
    const outcome = await play(format, 'reasoning-and-call');
    const { parts, raw } = finishOf(outcome);
    assert.deepEqual(only(outcome.events, 'reasoning').map(({ delta }) => delta), ['The user asks about the weather.']);
    assert.deepEqual(parts.map(({ type, summary }: any) => [type, summary]), [['reasoning', 'The user asks about the weather.'], ['tool_call', undefined]]);
    assert.ok(raw.includes(signatureOf(format)));
    assert.ok(!raw.includes('not-complete-yet'));
    assert.ok(!JSON.stringify(parts).includes(signatureOf(format)));
    assert.deepEqual(only(outcome.events, 'warning'), []);
  });

  test(`${format}: every bad ending is a failure of its own kind`, async () => {
    assert.equal(await kindOf(play(format, 'refusal')), 'refusal');
    assert.equal(await kindOf(play(format, 'cut-off')), 'bad_output');
    assert.equal(await kindOf(play(format, 'cut-call')), 'cut_tool_call');
    assert.equal(await kindOf(play(format, 'error-inside')), 'overloaded');
    assert.match((await play(format, 'refusal')).error!.message, /I cannot help with that\./);
    assert.deepEqual(only((await play(format, 'refusal')).events, 'warning'), []);
    assert.match((await play(format, 'error-inside')).error!.message, /Made up: /);
  });

  test(`${format}: a failure still says what it cost`, async () => {
    assert.equal(only((await play(format, 'cut-off')).events, 'usage').at(-1).usage.output, 30);
  });

  test(`${format}: an unknown event is a warning`, async () => {
    const outcome = await play(format, 'unknown-event');
    assert.deepEqual(only(outcome.events, 'warning'), [{ type: 'warning', message: 'unknown event made_up_news' }].map((event) => (
      format === OPENAI ? { ...event, message: 'unknown event response.made_up_news' } : event)));
    assert.equal(finishOf(outcome).parts[0].text, 'Rain in Oslo, 12 °C.');
  });

  test(`${format}: a stream cut after any event is a failure`, async () => {
    for (const name of ['text', 'two-calls', 'reasoning-and-call'] as const) {
      const pieces = recorded(format, name).body.split(/(?<=\n\n)/);
      const last = format === GOOGLE ? pieces.length - 2 : pieces.length - 1; // Google sends [DONE] behind the final event
      for (let count = 0; count < last; count++) {
        const kind = await kindOf(read(format, pieces.slice(0, count).join('')));
        assert.ok(kind === 'interrupted' || (name !== 'text' && kind === 'cut_tool_call'), `${name} after ${count} events: ${kind}`);
      }
      assert.equal(await kindOf(read(format, pieces.slice(0, last + 1).join(''))), undefined);
    }
    // Once the event that opens a call is there, the end of the stream cuts that call.
    const pieces = recorded(format, 'one-call').body.split(/(?<=\n\n)/);
    const opens = pieces.findIndex((piece) => piece.includes('"name":"weather"'));
    assert.equal(await kindOf(read(format, pieces.slice(0, opens).join(''))), 'interrupted');
    assert.equal(await kindOf(read(format, pieces.slice(0, opens + 1).join(''))), 'cut_tool_call');
  });

  test(`${format}: rubbish and an empty answer are failures`, async () => {
    assert.equal(await kindOf(read(format, 'data: {"half":\n\n')), 'bad_output');
    assert.equal(await kindOf(read(format, '<html>Bad gateway</html>')), 'interrupted');
    const broken = recorded(format, 'one-call').body.replaceAll('\\"Oslo\\"}', '');
    assert.equal(await kindOf(read(format, broken)), 'bad_tool_input');
  });

  test(`${format}: the request holds prompt, tools, talk and key in their places`, () => {
    const messages: Message[] = [
      { role: 'user', parts: [{ type: 'text', text: 'Look' }, { type: 'image', mime: 'image/png', data: 'AAAA' }] },
      { role: 'assistant', parts: [{ type: 'text', text: 'Yes' }, { type: 'tool_call', id: 'c1', name: 'weather', args: { city: 'Oslo' } }] },
      { role: 'tool', parts: [{ type: 'tool_result', callId: 'c1', content: 'no', isError: true }] },
      { role: 'assistant', raw: '[{"n":1.0}]' },
    ];
    const tools = [{ name: 'weather', description: 'D', schema: { type: 'object' } }];
    const { method, path, headers, body } = adapters[format].build(ask({ messages, tools }));
    assert.equal(method, 'POST');
    assert.match(body!, /\{"n":1\.0\}/);
    const expected = {
      [OPENAI]: {
        path: '/v1/responses',
        headers: { authorization: 'Bearer k', 'content-type': 'application/json' },
        body: {
          model: 'm', stream: true, store: false, max_output_tokens: 100,
          tools: [{ type: 'function', name: 'weather', description: 'D', parameters: { type: 'object' }, strict: true }],
          input: [
            { role: 'developer', content: 'P' },
            { role: 'user', content: [{ type: 'input_text', text: 'Look' }, { type: 'input_image', detail: 'auto', image_url: 'data:image/png;base64,AAAA' }] },
            { role: 'assistant', content: 'Yes' },
            { type: 'function_call', call_id: 'c1', name: 'weather', arguments: '{"city":"Oslo"}' },
            { type: 'function_call_output', call_id: 'c1', output: 'Error: no' },
            { n: 1 },
          ],
        },
      },
      [ANTHROPIC]: {
        path: '/v1/messages',
        headers: { 'x-api-key': 'k', 'anthropic-version': '2026-10-21', 'content-type': 'application/json' },
        body: {
          model: 'm', stream: true, cache_control: { type: 'ephemeral' }, max_tokens: 100, system: 'P',
          tools: [{ name: 'weather', description: 'D', input_schema: { type: 'object' }, strict: true }],
          messages: [
            { role: 'user', content: [{ type: 'text', text: 'Look' }, { type: 'image', source: { type: 'base64', media_type: 'image/png', data: 'AAAA' } }] },
            { role: 'assistant', content: [{ type: 'text', text: 'Yes' }, { type: 'tool_use', id: 'c1', name: 'weather', input: { city: 'Oslo' } }] },
            { role: 'user', content: [{ type: 'tool_result', tool_use_id: 'c1', content: 'no', is_error: true }] },
            { role: 'assistant', content: [{ n: 1 }] },
          ],
        },
      },
      [GOOGLE]: {
        path: '/v1beta/interactions',
        headers: { 'x-goog-api-key': 'k', 'content-type': 'application/json' },
        body: {
          model: 'm', stream: true, store: false, system_instruction: 'P',
          generation_config: { tool_choice: 'validated', max_output_tokens: 100 },
          tools: [{ type: 'function', name: 'weather', description: 'D', parameters: { type: 'object' } }],
          input: [
            { type: 'user_input', content: [{ type: 'text', text: 'Look' }, { type: 'image', mime_type: 'image/png', data: 'AAAA' }] },
            { type: 'model_output', content: [{ type: 'text', text: 'Yes' }] },
            { type: 'function_call', id: 'c1', name: 'weather', arguments: { city: 'Oslo' } },
            { type: 'function_result', call_id: 'c1', result: [{ type: 'text', text: 'no' }], is_error: true },
            { n: 1 },
          ],
        },
      },
    }[format]!;
    assert.deepEqual({ path, headers, body: JSON.parse(body!) }, expected);
  });

  test(`${format}: a result that is fine is not marked, a server without a key gets none, and a part without a place is refused`, () => {
    const fine: Message[] = [{ role: 'tool', parts: [{ type: 'tool_result', callId: 'c1', content: 'yes' }] }];
    assert.doesNotMatch(adapters[format].build(ask({ messages: fine })).body!, /Error|is_error/);
    const free = adapters[format].build(ask({ key: undefined })).headers;
    assert.deepEqual(Object.keys(free).filter((name) => /key|authorization/.test(name)), []);
    for (const role of ['user', 'assistant'] as const) {
      assert.throws(() => adapters[format].build(ask({ messages: [{ role, parts: [{ type: 'refusal' }] }] })), { kind: 'bad_request' });
    }
  });

  test(`${format}: the question for a model is a free GET with the key`, () => {
    const { method, path, headers, body } = adapters[format].lookUp('m-1', 'k');
    assert.deepEqual([method, path, body], ['GET', { [OPENAI]: '/v1/models/m-1', [ANTHROPIC]: '/v1/models/m-1', [GOOGLE]: '/v1beta/models/m-1' }[format], undefined]);
    assert.match(JSON.stringify(headers), /"(Bearer )?k"/);
  });

  test(`${format}: a setting or a value it does not know is refused`, () => {
    for (const settings of [{ temperature: 1 }, { thinking: 'a bit' }, { tool: 'weather' }, { constructor: 1 }, { thinking: 'constructor' }] as Ask['settings'][]) {
      assert.throws(() => bodyOf(format, { settings: { maxOutput: 100, ...settings } }), { kind: 'unsupported_setting' });
    }
  });

  test(`${format}: an error ahead of the stream keeps the words of the provider`, () => {
    const { status, body } = errorBefore(format);
    const error = adapters[format].failure(status, new Headers(), body);
    assert.equal(error.kind, 'bad_request');
    assert.match(error.message, /^400 .*Made up: the request is not valid\.$/);
  });

  test(`${format}: a page without a known code is judged by its status`, () => {
    const kinds = [400, 401, 402, 403, 404, 408, 413, 429, 500, 502, 503, 504, 529, 307].map((status) => adapters[format].failure(status, new Headers(), '<html>').kind);
    assert.deepEqual(kinds, [
      'bad_request', 'auth', 'quota', 'permission', 'bad_request', 'timeout', 'too_long', 'rate_limit',
      'overloaded', 'overloaded', 'overloaded', 'timeout', 'overloaded', 'bad_request',
    ]);
    assert.equal(adapters[format].failure(500, new Headers(), 'null').kind, 'overloaded');
  });

  test(`${format}: the wait of the provider is kept`, () => {
    const wait = (headers: Record<string, string>) => adapters[format].failure(429, new Headers(headers), '').retryAfterMs;
    assert.equal(wait({ 'retry-after': '7' }), 7000);
    assert.equal(wait({}), undefined);
    assert.equal(wait({ 'retry-after': 'Wed, 21 Oct 2026 07:28:00 GMT' }), undefined);
    assert.equal(wait({ 'retry-after': '7', 'x-should-retry': 'false' }), Infinity);
    assert.equal(wait({ 'retry-after': '7', 'x-should-retry': 'true' }), 7000);
  });
}

test('the three ways to count give the same five numbers', async () => {
  const [openai, anthropic, google] = await Promise.all(FORMATS.map(async (format) => only((await play(format, 'text')).events, 'usage').at(-1).usage));
  const five = ({ provider: _, ...numbers }: any) => numbers;
  assert.deepEqual(five(openai), { input: 100, cacheRead: 40, cacheWrite: 10, output: 30, reasoning: 20 });
  assert.deepEqual(five(anthropic), five(openai));
  // Google does not say what went into the cache, so it stays in the input.
  assert.deepEqual(five(google), { input: 110, cacheRead: 40, cacheWrite: null, output: 30, reasoning: 20 });
  // The same call, and each provider writes other numbers for it.
  assert.deepEqual([openai.provider.input_tokens, openai.provider.output_tokens], [150, 30]);
  assert.deepEqual([anthropic.provider.input_tokens, anthropic.provider.output_tokens], [100, 30]);
  assert.deepEqual([google.provider.total_input_tokens, google.provider.total_output_tokens], [150, 10]);
});

test('counters that are left out are zero', async () => {
  const usageOf = async (format: string, ...events: object[]) => {
    const { provider: _, ...numbers } = only((await read(format, stream(...events))).events, 'usage').at(-1).usage;
    return Object.values(numbers);
  };
  assert.deepEqual(await usageOf(OPENAI, { type: 'response.completed', response: { usage: { input_tokens: 5, output_tokens: 2 } } }), [5, 0, 0, 2, 0]);
  assert.deepEqual(await usageOf(ANTHROPIC, { type: 'message_start', message: { model: 'm', usage: { input_tokens: 5, output_tokens: 2 } } }), [5, 0, 0, 2, 0]);
  assert.deepEqual(await usageOf(GOOGLE, { event_type: 'interaction.completed', interaction: { status: 'completed', usage: { total_input_tokens: 5, total_output_tokens: 2 } } }), [5, 0, null, 2, 0]);
});

test('settings become the words of each provider', () => {
  const words = (format: string, settings: Ask['settings']) => {
    const { model: _, stream: _s, store: _t, tools: _u, input: _i, messages: _m, system: _y, system_instruction: _n, cache_control: _c, max_tokens: _x, max_output_tokens: _o, ...rest } = bodyOf(format, { settings: { maxOutput: 100, ...settings } });
    return rest;
  };
  const effort = (word: string) => ({ reasoning: { effort: word } });
  for (const [level, word] of [['off', 'none'], ['minimal', 'minimal'], ['low', 'low'], ['medium', 'medium'], ['high', 'high'], ['xhigh', 'xhigh'], ['max', 'max']]) {
    assert.deepEqual(words(OPENAI, { thinking: level }), effort(word));
  }
  for (const level of ['low', 'medium', 'high', 'xhigh', 'max']) {
    assert.deepEqual(words(ANTHROPIC, { thinking: level }), { thinking: { type: 'adaptive' }, output_config: { effort: level } });
  }
  assert.deepEqual(words(ANTHROPIC, { thinking: 'off' }), { thinking: { type: 'disabled' } });
  assert.throws(() => words(ANTHROPIC, { thinking: 'minimal' }), { kind: 'unsupported_setting' });
  for (const level of ['minimal', 'low', 'medium', 'high', 'xhigh']) {
    assert.deepEqual(words(GOOGLE, { thinking: level }), { generation_config: { max_output_tokens: 100, thinking_level: level } });
  }
  assert.throws(() => words(GOOGLE, { thinking: 'off' }), { kind: 'unsupported_setting' });
  assert.throws(() => words(GOOGLE, { thinking: 'max' }), { kind: 'unsupported_setting' });
  for (const [tool, openai, anthropic, google] of [['auto', 'auto', 'auto', 'validated'], ['any', 'required', 'any', 'any'], ['none', 'none', 'none', 'none']]) {
    assert.deepEqual(words(OPENAI, { tool }), { tool_choice: openai });
    assert.deepEqual(words(ANTHROPIC, { tool }), { tool_choice: { type: anthropic } });
    assert.deepEqual(words(GOOGLE, { tool }), { generation_config: { max_output_tokens: 100, tool_choice: google } });
  }
  assert.throws(() => bodyOf(ANTHROPIC, { settings: {} }), { kind: 'unsupported_setting', message: /maxOutput/ });
});

test('the codes of each provider', () => {
  const kind = (format: string, status: number, error: object) => adapters[format].failure(status, new Headers(), JSON.stringify({ error })).kind;
  for (const [status, code, wanted] of [
    [429, 'rate_limit_exceeded', 'rate_limit'], [503, 'slow_down', 'rate_limit'], [500, 'server_error', 'overloaded'], [400, 'server_is_overloaded', 'overloaded'],
    [429, 'insufficient_quota', 'quota'], [429, 'credit_balance_exhausted', 'quota'], [429, 'organization_spend_limit_exceeded', 'quota'],
    [429, 'project_spend_limit_exceeded', 'quota'], [429, 'api_key_spend_limit_exceeded', 'quota'], [429, 'organization_usage_limit_exceeded', 'quota'],
    [400, 'context_length_exceeded', 'too_long'], [400, 'invalid_encrypted_content', 'history_changed'], [500, 'invalid_prompt', 'bad_request'],
    [400, 'bio_policy', 'refusal'], [400, 'misalignment_policy_violation', 'refusal'], [400, 'image_content_policy_violation', 'refusal'],
  ] as const) assert.equal(kind(OPENAI, status, { code }), wanted, code);
  assert.equal(kind(OPENAI, 429, { code: null, type: 'insufficient_quota' }), 'quota');

  for (const [status, type, wanted] of [
    [400, 'rate_limit_error', 'rate_limit'], [400, 'overloaded_error', 'overloaded'], [400, 'api_error', 'overloaded'], [400, 'timeout_error', 'timeout'],
    [400, 'billing_error', 'quota'], [400, 'authentication_error', 'auth'], [400, 'permission_error', 'permission'], [400, 'request_too_large', 'too_long'],
  ] as const) assert.equal(kind(ANTHROPIC, status, { type }), wanted, type);
  assert.equal(kind(ANTHROPIC, 429, { type: 'rate_limit_error', details: { error_code: 'enforced_spend_limit_reached' } }), 'quota');
  assert.equal(kind(ANTHROPIC, 400, { type: 'invalid_request_error', message: 'thinking is bound to a different conversation' }), 'history_changed');
  assert.equal(kind(ANTHROPIC, 400, { type: 'invalid_request_error', message: 'thinking blocks in the latest assistant message cannot be modified' }), 'history_changed');

  for (const [status, code, wanted] of [
    [400, 'rate_limit_exceeded', 'rate_limit'], [400, 'too_many_requests', 'rate_limit'], [429, 'quota_exceeded', 'quota'], [400, 'payment_required', 'quota'],
    [400, 'authentication', 'auth'], [400, 'permission_denied', 'permission'], [400, 'api_error', 'overloaded'], [400, 'service_unavailable', 'overloaded'],
    [400, 'deadline_exceeded', 'timeout'], [400, 'gateway_timeout', 'timeout'], [500, 'invalid_request', 'bad_request'],
    [400, 'malformed_function_call', 'bad_tool_input'], [400, 'malformed_tool_call', 'bad_tool_input'],
    [400, 'safety', 'refusal'], [400, 'recitation', 'refusal'], [400, 'language', 'refusal'], [400, 'prohibited_content', 'refusal'],
    [400, 'spii', 'refusal'], [400, 'blocklist', 'refusal'], [400, 'content_blocked', 'refusal'],
  ] as const) assert.equal(kind(GOOGLE, status, { code }), wanted, code);
});

test('an error inside the stream without a known code is a bad output', async () => {
  assert.equal(await kindOf(read(OPENAI, stream({ type: 'error', code: 'new_code', message: 'x' }))), 'bad_output');
  assert.equal(await kindOf(read(ANTHROPIC, stream({ type: 'error', error: { type: 'new_type', message: 'x' } }))), 'bad_output');
  assert.equal(await kindOf(read(GOOGLE, stream({ event_type: 'error', error: { code: 'new_code', message: 'x' } }))), 'bad_output');
});

test('openai: failed, filtered and only half complete answers', async () => {
  const end = (type: string, response: object) => ({ type, response: { model: 'm', ...response } });
  const call = { type: 'function_call', call_id: 'c1', name: 'weather', arguments: '{}' };
  assert.equal(await kindOf(read(OPENAI, stream(end('response.failed', { error: { code: 'rate_limit_exceeded', message: 'x' } })))), 'rate_limit');
  assert.equal(await kindOf(read(OPENAI, stream(end('response.failed', {})))), 'bad_output');
  assert.equal(await kindOf(read(OPENAI, stream(end('response.incomplete', { incomplete_details: { reason: 'content_filter' } })))), 'refusal');
  assert.equal(await kindOf(read(OPENAI, stream(end('response.incomplete', { incomplete_details: null })))), 'bad_output');
  assert.equal(await kindOf(read(OPENAI, stream(end('response.completed', {})))), 'bad_output');
  // The call was opened and never done, and the response still says completed.
  assert.equal(await kindOf(read(OPENAI, stream({ type: 'response.output_item.added', output_index: 0, item: call }, end('response.completed', {})))), 'cut_tool_call');
  const strange = await read(OPENAI, stream({ type: 'response.output_item.done', output_index: 0, item: { type: 'made_up_item' } }, { type: 'response.output_item.done', output_index: 1, item: call }, end('response.completed', {})));
  assert.deepEqual((await read(OPENAI, stream({ type: 'response.queued' }))).events, []);
  assert.deepEqual(strange.events[0], { type: 'warning', message: 'unknown item made_up_item' });
  assert.deepEqual(finishOf(strange).parts.length, 1);
  assert.match(finishOf(strange).raw, /made_up_item/);
});

const anthropic = (stop: object, ...events: object[]) => stream(
  { type: 'message_start', message: { model: 'm', usage: { input_tokens: 1, output_tokens: 1 } } }, ...events,
  { type: 'message_delta', delta: stop, usage: { output_tokens: 2 } }, { type: 'message_stop' },
);
const block = (index: number, content_block: object, ...deltas: object[]) => [
  { type: 'content_block_start', index, content_block }, ...deltas.map((delta) => ({ type: 'content_block_delta', index, delta })), { type: 'content_block_stop', index },
];

test('anthropic: every stop reason', async () => {
  const text = block(0, { type: 'text', text: 'x' });
  const call = block(0, { type: 'tool_use', id: 'c1', name: 'weather', input: {} });
  const stop = (reason: string, content = text) => kindOf(read(ANTHROPIC, anthropic({ stop_reason: reason }, ...content)));
  assert.equal(await stop('end_turn'), undefined);
  assert.equal(await stop('stop_sequence'), undefined);
  assert.equal(await stop('tool_use', call), undefined);
  assert.equal(await stop('max_tokens'), 'bad_output');
  assert.equal(await stop('model_context_window_exceeded'), 'bad_output');
  assert.equal(await stop('refusal'), 'refusal');
  assert.equal(await stop('pause_turn'), 'bad_output');
  assert.equal(await stop('schema_enforcement_failed', call), 'cut_tool_call');
  assert.equal(await stop('end_turn', call), 'cut_tool_call');
  assert.equal(await stop('tool_use', call.slice(0, 1)), 'cut_tool_call'); // the call never closed
  assert.equal(await stop('end_turn', []), 'bad_output');
  assert.equal(await stop('end_turn', block(0, { type: 'thinking', thinking: 'x', signature: 's' })), 'bad_output');
});

test('anthropic: numbers in a call keep their form, hidden reasoning stays, and unknown pieces are warnings', async () => {
  const outcome = await read(ANTHROPIC, anthropic({ stop_reason: 'tool_use' },
    ...block(0, { type: 'redacted_thinking', data: 'hidden' }),
    ...block(1, { type: 'made_up_block', data: 1 }),
    ...block(2, { type: 'text', text: '' }, { type: 'made_up_delta' }, { type: 'text_delta', text: 'x' }),
    ...block(3, { type: 'tool_use', id: 'c1', name: 'n', input: {} }, { type: 'input_json_delta', partial_json: '{"a": 1.0, "b": 12345678901234567890}' }),
    ...block(4, { type: 'tool_use', id: 'c2', name: 'n', input: {} }, { type: 'input_json_delta', partial_json: '' }),
  ));
  const { parts, raw } = finishOf(outcome);
  assert.equal(raw, '[{"type":"redacted_thinking","data":"hidden"},{"type":"made_up_block","data":1},{"type":"text","text":"x"},'
    + '{"type":"tool_use","id":"c1","name":"n","input":{"a": 1.0, "b": 12345678901234567890}},{"type":"tool_use","id":"c2","name":"n","input":{}}]');
  assert.deepEqual(parts.map(({ type, args }: any) => [type, args]), [
    ['reasoning', undefined], ['text', undefined], ['tool_call', { a: 1, b: 12345678901234567890 }], ['tool_call', {}],
  ]);
  assert.deepEqual(only(outcome.events, 'warning').map(({ message }) => message), ['unknown block made_up_block', 'unknown delta made_up_delta']);
});

const google = (status: string, ...events: object[]) => stream(...events, { event_type: 'interaction.completed', interaction: { status, model: 'm' } });
const step = (index: number, content: object, ...deltas: object[]) => [
  { event_type: 'step.start', index, step: content }, ...deltas.map((delta) => ({ event_type: 'step.delta', index, delta })), { event_type: 'step.stop', index },
];

test('google: every status', async () => {
  const text = step(0, { type: 'model_output' }, { type: 'text', text: 'x' });
  const call = step(0, { type: 'function_call', id: 'c1', name: 'n', arguments: {} });
  const end = (status: string, content = text) => kindOf(read(GOOGLE, google(status, ...content)));
  assert.equal(await end('completed'), undefined);
  assert.equal(await end('requires_action', call), undefined);
  assert.equal(await end('incomplete'), 'bad_output');
  assert.equal(await end('requires_continuation'), 'bad_output');
  assert.equal(await end('failed'), 'bad_output');
  const errors = [{ code: 'new_code', message: 'first' }, { code: 'safety', message: 'second' }];
  const failed = await read(GOOGLE, stream({ event_type: 'interaction.completed', interaction: { status: 'failed', model: 'm', errors } }));
  assert.deepEqual([failed.error?.kind, failed.error?.message], ['refusal', 'failed new_code safety first second']);
  assert.equal(await end('cancelled', call), 'cut_tool_call');
  assert.equal(await end('requires_action', call.slice(0, 1)), 'cut_tool_call'); // the call never closed
  assert.equal(await end('completed', step(0, { type: 'model_output' })), 'bad_output');
  assert.equal(await end('completed', step(0, { type: 'thought' })), 'bad_output');
});

test('google: numbers in a call keep their form, a thought can come whole, and unknown pieces are warnings', async () => {
  const outcome = await read(GOOGLE, google('requires_action',
    ...step(0, { type: 'thought', signature: 's', summary: [{ type: 'text', text: 'why' }] }, { type: 'thought_summary', content: { type: 'image', data: '' } }),
    ...step(1, { type: 'made_up_step' }, { type: 'made_up_delta' }),
    ...step(2, { type: 'function_call', id: 'c1', name: 'n', arguments: {} }, { type: 'arguments_delta', arguments: '{"a": 1.0}' }),
    ...step(3, { type: 'function_call', id: 'c2', name: 'n', arguments: { whole: true } }),
  ));
  const { parts, raw } = finishOf(outcome);
  assert.equal(raw, '[{"type":"thought","signature":"s","summary":[{"type":"text","text":"why"}]},{"type":"made_up_step"},'
    + '{"type":"function_call","id":"c1","name":"n","arguments":{"a": 1.0}},{"type":"function_call","id":"c2","name":"n","arguments":{"whole":true}}]');
  assert.deepEqual(parts, [
    { type: 'reasoning', summary: 'why' }, { type: 'tool_call', id: 'c1', name: 'n', args: { a: 1 } }, { type: 'tool_call', id: 'c2', name: 'n', args: { whole: true } },
  ]);
  assert.deepEqual(only(outcome.events, 'warning').map(({ message }) => message), ['unknown delta thought_summary', 'unknown step made_up_step', 'unknown delta made_up_delta']);
});

test('what each provider needs for its history', () => {
  const rules = FORMATS.map((format) => [adapters[format].callId(3), adapters[format].resultOrder, adapters[format].resultPlace]);
  assert.deepEqual(rules, [['call_3', 'as-called', 'own-message'], ['call_3', 'as-called', 'before-user-text'], ['call_3', 'as-called', 'own-message']]);
});

test('a code that is null stays out of the message, and an inherited name is no code', () => {
  const { status, body } = errorBefore(OPENAI);
  assert.equal(adapters[OPENAI].failure(status, new Headers(), body).message, '400 invalid_request_error Made up: the request is not valid.');
  assert.equal(adapters[OPENAI].failure(500, new Headers(), '{"error":{"code":"constructor"}}').kind, 'overloaded');
});

test('the order of an answer is the one the provider numbers, not the one its pieces arrive in', async () => {
  const names = (outcome: Outcome) => finishOf(outcome).parts.map(({ name }: any) => name);
  const item = (output_index: number, name: string) => ({ type: 'response.output_item.done', output_index, item: { type: 'function_call', call_id: name, name, arguments: '{}' } });
  assert.deepEqual(names(await read(OPENAI, stream(item(1, 'second'), item(0, 'first'), { type: 'response.completed', response: { model: 'm' } }))), ['first', 'second']);
  const call = (index: number, name: string) => block(index, { type: 'tool_use', id: name, name, input: {} });
  assert.deepEqual(names(await read(ANTHROPIC, anthropic({ stop_reason: 'tool_use' }, ...call(1, 'second'), ...call(0, 'first')))), ['first', 'second']);
  const part = (index: number, name: string) => step(index, { type: 'function_call', id: name, name, arguments: {} });
  assert.deepEqual(names(await read(GOOGLE, google('requires_action', ...part(1, 'second'), ...part(0, 'first')))), ['first', 'second']);
});

test('openai: several summaries are lines of one reasoning', async () => {
  const reasoning = { type: 'reasoning', summary: [{ type: 'summary_text', text: 'one' }, { type: 'summary_text', text: 'two' }] };
  const message = { type: 'message', content: [{ type: 'output_text', text: 'x' }] };
  const done = [reasoning, message].map((item, output_index) => ({ type: 'response.output_item.done', output_index, item }));
  assert.equal(finishOf(await read(OPENAI, stream(...done, { type: 'response.completed', response: { model: 'm' } }))).parts[0].summary, 'one\ntwo');
});

test('anthropic: the reason has no empty words, and a spend limit counts inside the stream too', async () => {
  const cut = await read(ANTHROPIC, anthropic({ stop_reason: 'max_tokens', stop_details: { category: null, explanation: 'too long' } }, ...block(0, { type: 'text', text: 'x' })));
  assert.equal(cut.error?.message, 'the answer is not complete: max_tokens too long');
  const limit = { type: 'error', error: { type: 'rate_limit_error', message: 'x', details: { error_code: 'enforced_spend_limit_reached' } } };
  assert.equal(await kindOf(read(ANTHROPIC, stream(limit))), 'quota');
});

test('a model without tool search gets every plain tool or an error naming toolSearch', () => {
  const tools = Array.from({ length: 64 }, (_, i) => ({
    name: 'lookup_' + i, schema: { type: 'object', properties: {}, required: [], additionalProperties: false as const },
  }));
  for (const adapter of FORMATS) {
    const plain = { adapter, address: 'http://localhost', abilities: { maxOutput: [100] } };
    const capable = { ...plain, abilities: { ...plain.abilities, toolSearch: [true] } };
    const models = { capable, plain };
    const roles = { main: { models: ['capable', 'plain'], settings: { maxOutput: 100 } } };
    const { main } = openCatalog({ models, roles }, ['main']);
    const search = { ...main.settings, toolSearch: true };
    checkSettings(main.models[0], search);
    const model = main.models[1];
    assert.throws(() => checkSettings(model, search), { kind: 'unsupported_setting', message: 'plain has no setting toolSearch' });
    assert.throws(() => openCatalog({ models, roles: { main: { ...roles.main, settings: search } } }, ['main']),
      /role main: plain has no setting toolSearch/);

    checkSettings(model, main.settings);
    const request = { model: model.id, key: undefined, tools, settings: main.settings };
    const expected = tools.map(({ name, schema }) => {
      if (adapter === ANTHROPIC) return { name, input_schema: schema, strict: true };
      return { type: 'function', name, parameters: schema, ...(adapter === OPENAI && { strict: true }) };
    });
    assert.deepEqual(bodyOf(adapter, request).tools, expected);
    assert.throws(() => bodyOf(adapter, { ...request, settings: search }), /toolSearch/);
  }
});
