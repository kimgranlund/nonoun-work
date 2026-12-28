// Anthropic, Messages API, version 2026-10-21. Written from these pages, read on 2026-12-27, and never tried live:
// https://platform.claude.com/docs/en/api/messages/create
// https://platform.claude.com/docs/en/api/models/retrieve
// https://platform.claude.com/docs/en/api/versioning
// https://platform.claude.com/docs/en/api/errors
// https://platform.claude.com/docs/en/build-with-claude/streaming
// https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons
// https://platform.claude.com/docs/en/build-with-claude/preserved-thinking
// https://platform.claude.com/docs/en/build-with-claude/prompt-caching
// https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls
// https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use

import { GatewayError } from '../core/errors.ts';
import type { ErrorKind } from '../core/errors.ts';
import type { Answer, Message, Part } from '../core/transcript.ts';
import { bodyWith, cannotSend, choose, ended, errorIn, failed, finish, parseArgs, parseData, translate, withPieces } from './shared.ts';
import type { Adapter, Ending, Translation, Usage } from './shared.ts';

const adaptive = (effort: string) => ({ thinking: { type: 'adaptive' }, output_config: { effort } });
const SETTINGS: Translation = {
  maxOutput: (value) => ({ max_tokens: value }),
  // Which levels a model has is in the catalog, also whether it can switch thinking off.
  thinking: (level) => (level === 'off'
    ? { thinking: { type: 'disabled' } }
    : choose({ low: 'low', medium: 'medium', high: 'high', xhigh: 'xhigh', max: 'max' }, adaptive)(level)),
  tool: choose({ auto: 'auto', any: 'any', none: 'none' }, (type) => ({ tool_choice: { type } })),
};

const KINDS: Record<string, ErrorKind> = {
  enforced_spend_limit_reached: 'quota', // comes as a rate limit, and no waiting helps
  rate_limit_error: 'rate_limit',
  overloaded_error: 'overloaded',
  api_error: 'overloaded',
  timeout_error: 'timeout',
  billing_error: 'quota',
  authentication_error: 'auth',
  permission_error: 'permission',
  request_too_large: 'too_long',
};
/** These two have no code of their own. The page on errors gives the words. */
const OLD_THINKING = /bound to a different conversation|blocks in the latest assistant message cannot be modified/;

const STOPS: Record<string, Ending['stop']> = {
  end_turn: 'end',
  stop_sequence: 'end',
  tool_use: 'tool_calls',
  max_tokens: 'length',
  model_context_window_exceeded: 'length',
  refusal: 'refusal',
};

const headers = (key: string | undefined): Record<string, string> => ({ ...(key && { 'x-api-key': key }), 'anthropic-version': '2026-10-21' });

type Block = { block: any; pieces: string; open: boolean };

export const anthropicMessages: Adapter = {
  callId: (n) => `call_${n}`,
  resultOrder: 'as-called',
  resultPlace: 'before-user-text',

  build({ model, key, prompt, tools, messages, settings }) {
    if (settings.maxOutput === undefined) throw new GatewayError('unsupported_setting', 'this format needs the setting maxOutput');
    const rest = {
      model,
      stream: true,
      cache_control: { type: 'ephemeral' }, // nothing is cached here without a mark
      ...translate(settings, SETTINGS),
      system: prompt,
      tools: tools.map(({ name, description, schema }) => ({ name, description, input_schema: schema, strict: true })),
    };
    return {
      method: 'POST',
      path: '/v1/messages',
      headers: { ...headers(key), 'content-type': 'application/json' },
      body: bodyWith(rest, 'messages', messages.map(wireMessage)),
    };
  },

  async *read(events) {
    const blocks: Block[] = [];
    let model = '';
    let usage: any = {};
    let stop = { reason: '', said: '' };
    const openCall = () => blocks.some(({ block, open }) => open && block.type === 'tool_use');
    for await (const data of events) {
      const event = parseData(data);
      if (event.type === 'message_start') {
        ({ model, usage } = event.message);
        yield { type: 'usage', usage: countUsage(usage) };
      } else if (event.type === 'content_block_start') {
        blocks[event.index] = { block: event.content_block, pieces: '', open: true };
        if (!['text', 'thinking', 'redacted_thinking', 'tool_use'].includes(event.content_block.type)) {
          yield { type: 'warning', message: `unknown block ${event.content_block.type}` };
        }
      } else if (event.type === 'content_block_delta') {
        const { block } = blocks[event.index];
        const { delta } = event;
        if (delta.type === 'text_delta') {
          block.text += delta.text;
          yield { type: 'text', delta: delta.text };
        } else if (delta.type === 'thinking_delta') {
          block.thinking += delta.thinking;
          yield { type: 'reasoning', delta: delta.thinking };
        } else if (delta.type === 'signature_delta') block.signature = delta.signature;
        else if (delta.type === 'input_json_delta') blocks[event.index].pieces += delta.partial_json;
        else yield { type: 'warning', message: `unknown delta ${delta.type}` };
      } else if (event.type === 'content_block_stop') blocks[event.index].open = false;
      else if (event.type === 'message_delta') {
        // The numbers are sums, not one more piece. A null says nothing about the number before it.
        const news = Object.entries(event.usage).filter(([, value]) => value !== null);
        usage = { ...usage, ...Object.fromEntries(news) };
        yield { type: 'usage', usage: countUsage(usage) };
        const { stop_reason: reason, stop_details: details } = event.delta;
        stop = { reason, said: [reason, details?.category, details?.explanation].filter(Boolean).join(' ') };
      } else if (event.type === 'message_stop') {
        yield finish({
          stop: STOPS[stop.reason],
          said: stop.said,
          hasCall: blocks.some(({ block }) => block.type === 'tool_use'),
          openCall: openCall(),
          model,
          parts: () => blocks.flatMap(neutral),
          raw: () => `[${blocks.map(exact).join()}]`,
        });
        return;
      } else if (event.type === 'error') {
        throw failed({ kinds: KINDS, codes: [event.error.details?.error_code, event.error.type], message: event.error.message });
      } else if (event.type !== 'ping') yield { type: 'warning', message: `unknown event ${event.type}` };
    }
    throw ended(openCall());
  },

  failure(status, responseHeaders, body) {
    const { type, message, details } = errorIn(body);
    if (OLD_THINKING.test(message)) return new GatewayError('history_changed', `${status} ${message}`);
    return failed({ kinds: KINDS, codes: [details?.error_code, type], message, status, headers: responseHeaders });
  },

  lookUp: (model, key) => ({ method: 'GET', path: `/v1/models/${model}`, headers: headers(key) }),
};

function wireMessage(message: Message): string {
  if ('raw' in message) return `{"role":"assistant","content":${message.raw}}`;
  // Results travel as a user message. The transcript has already put them ahead of the text.
  return JSON.stringify({ role: message.role === 'assistant' ? 'assistant' : 'user', content: message.parts.map(wireBlock) });
}

function wireBlock(part: Part): object {
  if (part.type === 'text') return { type: 'text', text: part.text };
  if (part.type === 'image') return { type: 'image', source: { type: 'base64', media_type: part.mime, data: part.data } };
  if (part.type === 'tool_call') return { type: 'tool_use', id: part.id, name: part.name, input: part.args };
  if (part.type === 'tool_result') return { type: 'tool_result', tool_use_id: part.callId, content: part.content, is_error: part.isError };
  return cannotSend(part);
}

function exact({ block, pieces }: Block): string {
  return block.type === 'tool_use' ? withPieces(block, 'input', pieces).block : JSON.stringify(block);
}

function neutral({ block, pieces }: Block): Answer['parts'] {
  if (block.type === 'text') return [{ type: 'text', text: block.text }];
  if (block.type === 'thinking') return [{ type: 'reasoning', summary: block.thinking }];
  if (block.type === 'redacted_thinking') return [{ type: 'reasoning' }];
  if (block.type === 'tool_use') return [{ type: 'tool_call', id: block.id, name: block.name, args: parseArgs(block.name, withPieces(block, 'input', pieces).json) }];
  return [];
}

/** `input_tokens` leaves out what was read from the cache or written to it. */
function countUsage(own: any): Usage {
  return {
    input: own.input_tokens,
    cacheRead: own.cache_read_input_tokens ?? 0,
    cacheWrite: own.cache_creation_input_tokens ?? 0,
    output: own.output_tokens,
    reasoning: own.output_tokens_details?.thinking_tokens ?? 0,
    provider: own,
  };
}
