// The key-holding server with a fake API and a fake store: `node --test worker.test.mjs` in this folder, and before each deploy.
// It uses a configuration of its own, so it holds for any config.mjs; the last test reads the real wrangler.toml and config.mjs.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { CONFIG } from './config.mjs';
import { UPSTREAM, Usage, addressOf, bodyFor, faultIn, take, worker } from './worker.mjs';

const config = { models: { big: 'model-a', small: 'model-b' }, effort: 'medium', maxTokens: 8000, maxBytes: 96 * 1024, maxMessages: 60, tools: ['change_page', 'show_part'], rules: 'Only this page.' };

const KEY = 'sk-test-not-a-real-key', PAGE = 'https://someone.github.io', DAY = Date.parse('2026-12-28T10:00:00Z');
const storage = () => {
  const m = new Map(), s = { m, alarm: 0 }, tick = () => new Promise((r) => { setImmediate(r); }); // a real store answers later, so calls sent together can cross
  return Object.assign(s, { get: async (k) => { await tick(); return m.get(k); }, put: async (k, v) => { await tick(); m.set(k, v); }, deleteAll: async () => { m.clear(); }, setAlarm: async (t) => { s.alarm = t; } });
};
/** The USAGE binding over the real Usage object, which takes one request at a time as Cloudflare's does. */
const usage = () => {
  const s = storage();
  let last = Promise.resolve();
  const object = new Usage({ storage: s, blockConcurrencyWhile: (f) => { const r = last.then(f); last = r.catch(() => {}); return r; } });
  return { s, object, idFromName: (n) => n, get: () => ({ fetch: (url, init) => object.fetch(new Request(url, init)) }) };
};
const reply = { id: 'msg_1', model: 'x', usage: { input_tokens: 9 }, stop_reason: 'end_turn', content: [{ type: 'text', text: 'hi', citations: null }] };
const setup = ({ status = 200, json = reply, env = {}, at = () => DAY, fail = false } = {}) => {
  const sent = [], store = usage();
  const w = worker({ config, now: at, fetch: async (url, init) => { sent.push({ url, init, body: JSON.parse(init.body) }); if (fail) throw new Error(`no route for ${KEY}`); return new Response(JSON.stringify(json), { status }); } });
  const all = { ANTHROPIC_API_KEY: KEY, ALLOWED_ORIGINS: PAGE, CALLS_PER_VISITOR: '3', CALLS_PER_DAY: '5', USAGE: store, ...env };
  const go = (body, { method = 'POST', origin = PAGE, ip = '203.0.113.7', path = '/v1/messages', headers = {} } = {}) => w.fetch(new Request(`https://proxy.example${path}`, { method, headers: { ...(origin ? { origin } : {}), 'cf-connecting-ip': ip, ...headers }, ...(method === 'POST' ? { body: typeof body === 'string' ? body : JSON.stringify(body) } : {}) }), all);
  return { go, sent, store };
};
const tool = { name: config.tools[0], description: 'Changes it.', input_schema: { type: 'object', properties: {} } };
const ask = { system: 'Guide', messages: [{ role: 'user', content: 'hello' }], tools: [tool] };

test('the key goes upstream and never to the page, and the page gets the answer alone', async () => {
  const { go, sent } = setup();
  const r = await go(ask), text = await r.text();
  assert.equal(r.status, 200);
  assert.equal(r.headers.get('access-control-allow-origin'), PAGE);
  assert.deepEqual(JSON.parse(text), { content: [{ type: 'text', text: 'hi' }], stop_reason: 'end_turn' });
  assert.equal(sent[0].url, UPSTREAM);
  assert.equal(sent[0].init.headers['x-api-key'], KEY);
  assert.equal(sent[0].init.redirect, 'manual', 'the key follows no redirect');
  assert.ok(!text.includes(KEY));
});

test('the server sets the model, the effort, the length and its own rules first, with no fallback model', () => {
  const b = bodyFor(ask, config);
  assert.equal(b.model, 'model-a', 'the first model when the page names none');
  assert.equal(bodyFor({ ...ask, model: 'small' }, config).model, 'model-b');
  assert.equal(b.max_tokens, config.maxTokens);
  assert.equal(b.output_config.effort, 'medium');
  assert.equal(b.fallbacks, undefined);
  assert.deepEqual(b.system.map((s) => s.text), [config.rules, 'Guide']);
  assert.ok(b.cache_control && b.system[1].cache_control, 'the guide and the messages are cached');
});

test('another origin, or none, is refused before anything is counted or sent', async () => {
  for (const origin of ['https://example.com', 'http://someone.github.io', 'https://someone.github.io.example.com', 'null', null]) {
    const { go, sent, store } = setup();
    const r = await go(ask, { origin });
    assert.equal(r.status, 403, String(origin));
    assert.equal(r.headers.get('access-control-allow-origin'), null);
    assert.equal(sent.length + store.s.m.size, 0);
  }
});

test('a preflight and a GET answer without a call, and GET says ready only when everything is set', async () => {
  const { go, sent } = setup();
  const pre = await go(null, { method: 'OPTIONS' });
  assert.equal(pre.status, 204);
  assert.equal(pre.headers.get('access-control-allow-headers'), 'content-type');
  assert.match(pre.headers.get('access-control-allow-methods'), /POST/);
  assert.deepEqual(await (await go(null, { method: 'GET' })).json(), { ready: true, models: ['big', 'small'] });
  assert.equal(sent.length, 0);
  assert.equal((await go(null, { method: 'PUT' })).status, 405);
  assert.equal((await go(ask, { path: '/v1/files' })).status, 404);
});

test('a missing key or store, or a cap that is no whole number, refuses every call', async () => {
  for (const env of [{ ANTHROPIC_API_KEY: '' }, { USAGE: undefined }, { CALLS_PER_DAY: undefined }, { CALLS_PER_DAY: '' }, { CALLS_PER_DAY: 'lots' }, { CALLS_PER_VISITOR: '-1' }, { CALLS_PER_VISITOR: '1e9' }]) {
    const { go, sent } = setup({ env });
    assert.equal((await (await go(null, { method: 'GET' })).json()).ready, false, JSON.stringify(env));
    assert.equal((await go(ask)).status, 503, JSON.stringify(env));
    assert.equal(sent.length, 0);
  }
  const broken = setup({ env: { USAGE: { idFromName: (n) => n, get: () => ({ fetch: async () => { throw new Error('down'); } }) } } });
  const lost = await broken.go(ask);
  assert.equal(lost.status, 503);
  assert.equal((await lost.json()).error.type, 'count', 'a page tells it from a proxy that is not set up');
  assert.equal(broken.sent.length, 0);
});

test('a visitor\'s cap holds for that visitor, the day\'s for everyone, and midnight starts both again', async () => {
  let now = DAY;
  const { go, sent } = setup({ at: () => now });
  for (let i = 0; i < 3; i++) assert.equal((await go(ask)).status, 200);
  const over = await go(ask);
  assert.equal(over.status, 429);
  assert.equal(over.headers.get('access-control-allow-origin'), PAGE, 'the page can read why');
  assert.match((await over.json()).error.message, /^You have reached/);
  assert.equal((await go(ask, { headers: { 'x-forwarded-for': '198.51.100.1', 'x-real-ip': '198.51.100.1' } })).status, 429, 'a header the caller writes makes no new visitor');
  for (let i = 0; i < 2; i++) assert.equal((await go(ask, { ip: '198.51.100.9' })).status, 200);
  const all = await go(ask, { ip: '198.51.100.9' });
  assert.match((await all.json()).error.message, /^This public chat/);
  assert.equal(sent.length, 5);
  now += 86400000;
  assert.equal((await go(ask)).status, 200);
});

test('calls sent together do not pass the cap', async () => {
  const { go, sent } = setup();
  const got = await Promise.all(Array.from({ length: 12 }, () => go(ask)));
  assert.equal(got.filter((r) => r.status === 200).length, 3);
  assert.equal(sent.length, 3);
});

test('a count stamped with an older day is refused and leaves the new day\'s alone', async () => {
  const s = storage(), one = { visitor: 'a', perVisitor: 2, perDay: 2 };
  assert.equal(await take(s, { ...one, day: '2026-12-29' }), null);
  assert.equal(await take(s, { ...one, day: '2026-12-28' }), 'all');
  assert.equal(s.m.get('all'), 1);
});

test('the store holds no address, and an IPv6 host counts by its /64', async () => {
  const { go, store } = setup();
  await go(ask, { ip: '2001:db8:1:2::5' });
  await go(ask, { ip: '2001:0db8:0001:0002:ffff::1' });
  assert.ok(![...store.s.m.keys()].join().includes('2001'));
  assert.equal([...store.s.m.keys()].filter((k) => k.startsWith('v:')).length, 1);
  assert.equal(store.s.alarm, Date.parse('2026-12-30T00:00:00Z'));
  await store.object.alarm();
  assert.equal(store.s.m.size, 0, 'the last day is cleared');
  const at = (ip) => addressOf(new Request('https://x.example', { headers: { 'cf-connecting-ip': ip } }));
  assert.equal(at('2001:db8::1'), '2001:db8:0:0');
  assert.equal(at('203.0.113.7'), '203.0.113.7');
});

test('a body the page would not send is refused, and spends nothing', async () => {
  const user = (content) => ({ ...ask, messages: [{ role: 'user', content }] });
  const bad = [
    { ...ask, model: 'opus' }, { ...ask, model: 'model-a' }, { ...ask, model: 'constructor' }, { ...ask, model: ['big'] }, { ...ask, max_tokens: 64000 }, { ...ask, system: [{ type: 'text', text: 'x' }] }, { ...ask, messages: [] },
    { ...ask, messages: [{ role: 'assistant', content: 'x' }] }, { ...ask, messages: [{ role: 'system', content: 'x' }] }, { ...ask, messages: Array(config.maxMessages + 1).fill(ask.messages[0]) },
    user([{ type: 'image', source: { type: 'url', url: 'https://example.com/x.png' } }]), user([{ type: 'document', source: { type: 'url', url: 'https://example.com/x.pdf' } }]),
    user([{ type: 'tool_result', tool_use_id: 'a', content: [{ type: 'image' }] }]), user([{ type: 'text', text: 'x', cache_control: { type: 'ephemeral', ttl: '1h' } }]), user([]), user([null]),
    { ...ask, tools: [{ type: 'web_search_20260209', name: 'web_search' }] }, { ...ask, tools: [{ ...tool, name: 'other' }] }, { ...ask, tools: [{ ...tool, type: 'code_execution' }] }, { ...ask, tools: [tool, tool, tool] }, [], null, 'text',
  ];
  for (const b of bad) {
    assert.ok(faultIn(b, config), JSON.stringify(b).slice(0, 120));
    const { go, sent, store } = setup();
    assert.equal((await go(JSON.stringify(b))).status, 400);
    assert.equal(sent.length + store.s.m.size, 0);
  }
  const { go, sent } = setup();
  assert.equal((await go('{')).status, 400);
  assert.equal((await go({ ...ask, system: 'x'.repeat(config.maxBytes) })).status, 413);
  assert.equal(sent.length, 0);
});

test('an answer with a tool call goes back as it came, so the page can go on', async () => {
  const content = [{ type: 'thinking', thinking: '', signature: 's' }, { type: 'text', text: 'Now.', citations: null }, { type: 'tool_use', id: 't1', name: config.tools[0], input: { size: '18px' }, caller: { type: 'direct' } }];
  const { go, sent } = setup({ json: { ...reply, stop_reason: 'tool_use', content } });
  const first = await (await go(ask)).json();
  const next = { ...ask, messages: [...ask.messages, { role: 'assistant', content: first.content }, { role: 'user', content: [{ type: 'tool_result', tool_use_id: 't1', content: '{}', is_error: true }] }] };
  assert.equal(faultIn(next, config), null);
  assert.equal((await go(next)).status, 200);
  assert.equal(sent[1].body.messages.length, 3);
});

test('a failure upstream says nothing of its text, in the answer or the log', async (t) => {
  const log = t.mock.method(console, 'error', () => {});
  for (const [opts, want] of [[{ status: 429 }, 429], [{ status: 529 }, 529], [{ status: 401 }, 502], [{ status: 400 }, 502], [{ fail: true }, 502], [{ json: { no: 'content' } }, 502]]) {
    const { go } = setup({ json: { error: { message: `secret words ${KEY}` } }, ...opts });
    const r = await go(ask), text = await r.text();
    assert.equal(r.status, want, JSON.stringify(opts));
    assert.ok(!/secret|sk-test/.test(text));
  }
  assert.ok(!/secret|sk-test/.test(JSON.stringify(log.mock.calls.map((c) => c.arguments))));
  assert.equal(log.mock.callCount(), 6);
});

test('with no tools configured, a tool and a tool call are refused', () => {
  const none = { ...config, tools: [] };
  assert.equal(faultIn({ system: '', messages: ask.messages }, none), null);
  assert.ok(faultIn(ask, none));
  assert.ok(faultIn({ system: '', messages: [...ask.messages, { role: 'assistant', content: [{ type: 'tool_use', id: 't', name: 'change_page', input: {} }] }] }, none));
});

test('wrangler.toml and config.mjs name what the Worker reads, and hold no key', async () => {
  const toml = await readFile(new URL('./wrangler.toml', import.meta.url), 'utf8');
  for (const line of ['name = "USAGE"', `class_name = "${Usage.name}"`]) assert.ok(toml.includes(line), line);
  const origins = toml.match(/^ALLOWED_ORIGINS = "(.+)"$/m)?.[1].split(',').map((o) => o.trim()) ?? [];
  assert.ok(origins.length, 'one origin or more');
  for (const o of origins) assert.equal(new URL(o).origin.toLowerCase(), o.toLowerCase(), `${o} is an origin, with no path`);
  for (const cap of ['CALLS_PER_VISITOR', 'CALLS_PER_DAY']) assert.match(toml, new RegExp(`^${cap} = "\\d{1,6}"$`, 'm'));
  assert.ok(!/api_key\s*=|sk-ant-/i.test(toml));
  assert.match(toml, /\[\[migrations\]\]\ntag = "v1"\nnew_sqlite_classes = \["Usage"\]/);
  assert.match(toml, /^main = "entry\.mjs"$/m);
  assert.deepEqual(Object.keys(CONFIG).sort(), Object.keys(config).sort());
  const entry = await import('./entry.mjs');
  assert.deepEqual(Object.keys(entry).sort(), ['Usage', 'default']);
  assert.equal(typeof entry.default.fetch, 'function');
});
