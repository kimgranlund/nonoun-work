// A key-holding server for one page: a Cloudflare Worker that adds the key to a Messages API request from a public page, which can hold no key.
//   GET  /v1/messages: { ready, models }    whether everything is set, never any of the key; it calls no model
//   POST /v1/messages { model, system, messages, tools }: { content, stop_reason }    one model call; the page runs the tool loop
// The origin check stops other sites in a browser and no script: a script sends any Origin. So the caps bound the spend. They are counted before
// the call, in one place, and a cap, a key or a store that is missing or wrong refuses the request.
// What a project changes is in config.mjs and wrangler.toml; this file holds the rules.
import { CONFIG } from './config.mjs';

export const UPSTREAM = 'https://api.anthropic.com/v1/messages';

const enc = new TextEncoder();
const plain = (o) => o !== null && typeof o === 'object' && !Array.isArray(o);
const only = (o, keys) => Object.keys(o).every((k) => keys.includes(k));
const isText = (b) => b.type === 'text' && typeof b.text === 'string' && only(b, ['type', 'text']);

/** The blocks a message may hold, by who says it. None makes the API fetch an address, a file or an image. */
const blocksFor = (tools) => ({
  user: (b) => isText(b) || (b.type === 'tool_result' && typeof b.tool_use_id === 'string' && typeof b.content === 'string' && (b.is_error === undefined || typeof b.is_error === 'boolean') && only(b, ['type', 'tool_use_id', 'content', 'is_error'])),
  assistant: (b) => isText(b)
    || (b.type === 'tool_use' && typeof b.id === 'string' && tools.includes(b.name) && plain(b.input) && only(b, ['type', 'id', 'name', 'input']))
    || (b.type === 'thinking' && typeof b.thinking === 'string' && typeof b.signature === 'string' && only(b, ['type', 'thinking', 'signature']))
    || (b.type === 'redacted_thinking' && typeof b.data === 'string' && only(b, ['type', 'data'])),
});
/** An answer's blocks cut to the fields `blocksFor` takes, so the page can send them back as they are. */
const cut = (content) => content.flatMap((b) => {
  if (b.type === 'text') return [{ type: 'text', text: b.text }];
  if (b.type === 'tool_use') return [{ type: 'tool_use', id: b.id, name: b.name, input: b.input }];
  if (b.type === 'thinking') return [{ type: 'thinking', thinking: b.thinking ?? '', signature: b.signature }];
  if (b.type === 'redacted_thinking') return [{ type: 'redacted_thinking', data: b.data }];
  return [];
});

/** What is wrong with a page's request, or null. */
export function faultIn(input, config = CONFIG) {
  const BLOCK = blocksFor(config.tools);
  if (!plain(input)) return 'the body is a JSON object';
  if (!only(input, ['model', 'system', 'messages', 'tools'])) return 'the body holds only model, system, messages and tools';
  if (input.model !== undefined && (typeof input.model !== 'string' || !Object.hasOwn(config.models, input.model))) return `the model is one of ${Object.keys(config.models).join(', ')}`;
  if (typeof input.system !== 'string') return 'system is a string';
  const { messages, tools = [] } = input;
  if (!Array.isArray(messages) || !messages.length || messages.length > config.maxMessages) return `messages is a list of 1 to ${config.maxMessages}`;
  if (messages[0]?.role !== 'user') return 'the first message is the person\'s';
  for (const m of messages) {
    if (!plain(m) || !Object.hasOwn(BLOCK, m.role) || !only(m, ['role', 'content'])) return 'a message holds a role, user or assistant, and its content';
    if (typeof m.content === 'string') continue;
    if (!Array.isArray(m.content) || !m.content.length || !m.content.every((b) => plain(b) && BLOCK[m.role](b))) return 'content holds text, this page\'s tool calls and their results, and the model\'s own thinking';
  }
  if (!Array.isArray(tools) || tools.length > config.tools.length) return `tools is a list of at most ${config.tools.length}`;
  for (const t of tools) if (!plain(t) || !config.tools.includes(t.name) || typeof t.description !== 'string' || !plain(t.input_schema) || !only(t, ['name', 'description', 'input_schema'])) return `a tool is one of ${config.tools.join(', ')}, with a description and an input_schema`;
  return null;
}

/** The request sent upstream: the list of models, the effort, the length and the first instructions are the server's. No fallback model: it would be asked again at its own price. */
export function bodyFor({ model, system, messages, tools }, config = CONFIG) {
  return {
    model: config.models[model ?? Object.keys(config.models)[0]], max_tokens: config.maxTokens, thinking: { type: 'adaptive' }, output_config: { effort: config.effort },
    system: [{ type: 'text', text: config.rules }, { type: 'text', text: system || '(none)', cache_control: { type: 'ephemeral' } }],
    messages, ...(tools?.length ? { tools, tool_choice: { type: 'auto' } } : {}), cache_control: { type: 'ephemeral' },
  };
}

/**
 * Counts one call for a visitor and for everyone, both or neither. Returns null, or whose cap is reached: 'visitor' or 'all'. The store holds one day's counts (UTC).
 * @param {{ get(k: string): Promise<any>, put(k: string, v: any): Promise<any>, deleteAll(): Promise<any> }} storage
 */
export async function take(storage, { day, visitor, perVisitor, perDay }) {
  const held = await storage.get('day');
  if (held !== undefined && day < held) return 'all'; // stamped before midnight, read after it: it may not wipe the new day
  if (held !== day) { await storage.deleteAll(); await storage.put('day', day); }
  const all = (await storage.get('all')) ?? 0, own = (await storage.get(`v:${visitor}`)) ?? 0;
  if (own >= perVisitor) return 'visitor';
  if (all >= perDay) return 'all';
  await storage.put('all', all + 1);
  await storage.put(`v:${visitor}`, own + 1);
  return null;
}

/** The Durable Object that holds the counts: one for the whole proxy, one request at a time. An alarm clears the last day when nobody comes back. */
export class Usage {
  constructor(state) { this.state = state; }
  async fetch(request) {
    const ask = await request.json();
    const over = await this.state.blockConcurrencyWhile(async () => {
      const r = await take(this.state.storage, ask);
      await this.state.storage.setAlarm(Date.parse(`${ask.day}T00:00:00Z`) + 2 * 86400000);
      return r;
    });
    return Response.json({ over });
  }
  async alarm() { await this.state.storage.deleteAll(); }
}

/** The caller's address as Cloudflare gives it; no header the caller writes is read. An IPv6 host can hold a whole /64, so that is what counts. */
export function addressOf(request) {
  const ip = request.headers.get('cf-connecting-ip');
  if (!ip) return 'unknown';
  if (!ip.includes(':')) return ip;
  const [head, tail] = ip.toLowerCase().split('::'), a = head ? head.split(':') : [], b = tail ? tail.split(':') : [];
  const full = tail === undefined ? a : [...a, ...Array(Math.max(0, 8 - a.length - b.length)).fill('0'), ...b];
  return full.slice(0, 4).map((h) => h.replace(/^0+(?=.)/, '')).join(':');
}
/** A visitor's name in the counts: their address keyed with the API key, so the store holds no address and none can be worked back from it. */
async function visitorOf(request, secret) {
  const key = await crypto.subtle.importKey('raw', enc.encode(secret), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return [...new Uint8Array(await crypto.subtle.sign('HMAC', key, enc.encode(`visitor:${addressOf(request)}`)))].slice(0, 16).map((b) => b.toString(16).padStart(2, '0')).join('');
}

/** The body as text, or null once it is over the limit, before the rest is read. */
async function textOf(request, maxBytes) {
  if (!request.body) return '';
  const reader = request.body.getReader(), parts = [];
  for (let size = 0; ;) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.byteLength;
    if (size > maxBytes) { await reader.cancel(); return null; }
    parts.push(value);
  }
  return new Response(new Blob(parts)).text();
}

/** A cap from the settings: a whole number of 0 or more, else null, which refuses every request. */
const cap = (v) => (/^\d{1,6}$/.test(String(v ?? '')) ? Number(v) : null);

/** The Worker over a `fetch` that reaches the API and a clock; a test gives its own. */
export const worker = ({ fetch: up = (...a) => fetch(...a), now = Date.now, config = CONFIG } = {}) => ({
  async fetch(request, env) {
    const say = (status, json, headers = {}) => new Response(JSON.stringify(json), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store', vary: 'origin', ...headers } });
    const origin = request.headers.get('origin'), allowed = String(env.ALLOWED_ORIGINS ?? '').split(',').map((s) => s.trim()).filter(Boolean);
    if (!origin || !allowed.includes(origin)) return say(403, { error: { type: 'origin', message: 'this page may not use the proxy' } });
    const cors = { 'access-control-allow-origin': origin };
    const no = (status, type, message) => say(status, { error: { type, message } }, cors);
    if (new URL(request.url).pathname !== '/v1/messages') return no(404, 'path', 'the path is /v1/messages');
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: { ...cors, vary: 'origin', 'access-control-allow-methods': 'GET, POST', 'access-control-allow-headers': 'content-type', 'access-control-max-age': '86400' } });
    const key = env.ANTHROPIC_API_KEY, perVisitor = cap(env.CALLS_PER_VISITOR), perDay = cap(env.CALLS_PER_DAY);
    const ready = Boolean(key && env.USAGE && perVisitor !== null && perDay !== null);
    if (request.method === 'GET') return say(200, { ready, models: Object.keys(config.models) }, cors);
    if (request.method !== 'POST') return no(405, 'method', 'GET or POST only');
    if (!ready) return no(503, 'setup', 'the proxy is not set up');

    const text = await textOf(request, config.maxBytes);
    if (text === null) return no(413, 'size', `the request is over ${config.maxBytes / 1024} KB`);
    let input;
    try { input = JSON.parse(text); } catch { return no(400, 'body', 'the body is not JSON'); }
    const fault = faultIn(input, config);
    if (fault) return no(400, 'body', fault);

    let over;
    try {
      const store = env.USAGE.get(env.USAGE.idFromName('all'));
      const res = await store.fetch('https://usage/', { method: 'POST', body: JSON.stringify({ day: new Date(now()).toISOString().slice(0, 10), visitor: await visitorOf(request, key), perVisitor, perDay }) });
      ({ over } = await res.json());
      if (!res.ok || over === undefined) throw new Error('no count');
    } catch { return no(503, 'count', 'the proxy could not count this request'); }
    if (over === 'visitor') return no(429, 'limit', 'You have reached today\'s limit for this chat. It starts again at midnight UTC.');
    if (over) return no(429, 'limit', 'This public chat has reached its limit for today. It starts again at midnight UTC.');

    // Nothing of a failure is passed on or logged but its status: its text can hold the visitor's words.
    try {
      const res = await up(UPSTREAM, { method: 'POST', redirect: 'manual', headers: { 'content-type': 'application/json', 'x-api-key': key, 'anthropic-version': '2023-06-01' }, body: JSON.stringify(bodyFor(input, config)) });
      if (!res.ok) {
        console.error(`upstream ${res.status}`);
        return no(res.status === 429 || res.status === 529 ? res.status : 502, 'upstream', 'the model could not answer');
      }
      const reply = await res.json();
      return say(200, { content: cut(reply.content), stop_reason: reply.stop_reason }, cors);
    } catch {
      console.error('upstream unreachable or unreadable');
      return no(502, 'upstream', 'the model could not be reached');
    }
  },
});

export default worker();
