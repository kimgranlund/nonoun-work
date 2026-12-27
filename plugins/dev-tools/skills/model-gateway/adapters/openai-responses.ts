// OpenAI, Responses API. Written from these pages, read on 2026-12-27, and never tried live:
// https://developers.openai.com/api/reference/resources/responses/methods/create
// https://developers.openai.com/api/reference/resources/responses/streaming-events
// https://developers.openai.com/api/reference/resources/models/methods/retrieve
// https://developers.openai.com/api/docs/guides/streaming-responses
// https://developers.openai.com/api/docs/guides/function-calling
// https://developers.openai.com/api/docs/guides/reasoning
// https://developers.openai.com/api/docs/guides/keep-prefix-unchanged
// https://developers.openai.com/api/docs/guides/prompt-caching
// https://developers.openai.com/api/docs/guides/error-codes

import type { ErrorKind } from '../core/errors.ts';
import type { Answer, Message, Part } from '../core/transcript.ts';
import { bodyWith, cannotSend, choose, ended, errorIn, failed, finish, itemsOf, parseArgs, parseData, translate } from './shared.ts';
import type { Adapter, Translation, Usage } from './shared.ts';

const SETTINGS: Translation = {
  maxOutput: (value) => ({ max_output_tokens: value }),
  // Which levels a model has is in the catalog. This is only the list of words.
  thinking: choose(
    { off: 'none', minimal: 'minimal', low: 'low', medium: 'medium', high: 'high', xhigh: 'xhigh', max: 'max' },
    (effort) => ({ reasoning: { effort } }),
  ),
  tool: choose({ auto: 'auto', any: 'required', none: 'none' }, (word) => ({ tool_choice: word })),
};

const KINDS: Record<string, ErrorKind> = {
  rate_limit_exceeded: 'rate_limit',
  slow_down: 'rate_limit',
  server_error: 'overloaded',
  server_is_overloaded: 'overloaded',
  // All of these come with status 429, and no waiting helps.
  insufficient_quota: 'quota',
  credit_balance_exhausted: 'quota',
  organization_spend_limit_exceeded: 'quota',
  project_spend_limit_exceeded: 'quota',
  api_key_spend_limit_exceeded: 'quota',
  organization_usage_limit_exceeded: 'quota',
  context_length_exceeded: 'too_long',
  invalid_encrypted_content: 'history_changed',
  invalid_prompt: 'bad_request',
  bio_policy: 'refusal',
  misalignment_policy_violation: 'refusal',
  image_content_policy_violation: 'refusal',
};

/** Known, and nothing is lost by leaving them out: the same content comes in the events that are read. */
const REPEATS = [
  'response.created',
  'response.queued',
  'response.in_progress',
  'response.content_part.added',
  'response.content_part.done',
  'response.output_text.done',
  'response.refusal.delta',
  'response.refusal.done',
  'response.function_call_arguments.delta',
  'response.function_call_arguments.done',
  'response.reasoning_summary_part.added',
  'response.reasoning_summary_part.done',
  'response.reasoning_summary_text.done',
];

const headers = (key: string | undefined): Record<string, string> => (key ? { authorization: `Bearer ${key}` } : {});

export const openaiResponses: Adapter = {
  callId: (n) => `call_${n}`,
  resultOrder: 'as-called',
  resultPlace: 'own-message',

  build({ model, key, prompt, tools, messages, settings }) {
    const rest = {
      model,
      stream: true,
      store: false, // the transcript stays with the app, and the reasoning comes back encrypted
      ...translate(settings, SETTINGS),
      tools: tools.map(({ name, description, schema }) => ({ type: 'function', name, description, parameters: schema, strict: true })),
    };
    // Not in `instructions`: from GPT-6.2 on those go behind the history and are never cached.
    const first = JSON.stringify({ role: 'developer', content: prompt });
    return {
      method: 'POST',
      path: '/v1/responses',
      headers: { ...headers(key), 'content-type': 'application/json' },
      body: bodyWith(rest, 'input', [first, ...messages.map(wireItems)]),
    };
  },

  async *read(events) {
    const items: any[] = [];
    const openCalls = new Set<number>();
    for await (const data of events) {
      const event = parseData(data);
      if (event.type === 'response.output_text.delta') yield { type: 'text', delta: event.delta };
      else if (event.type === 'response.reasoning_summary_text.delta') yield { type: 'reasoning', delta: event.delta };
      else if (event.type === 'response.output_item.added') {
        if (event.item.type === 'function_call') openCalls.add(event.output_index);
      } else if (event.type === 'response.output_item.done') {
        // Only here is `encrypted_content` complete.
        items[event.output_index] = event.item;
        openCalls.delete(event.output_index);
        if (!['message', 'reasoning', 'function_call'].includes(event.item.type)) {
          yield { type: 'warning', message: `unknown item ${event.item.type}` };
        }
      } else if (['response.completed', 'response.incomplete', 'response.failed'].includes(event.type)) {
        const { usage, error, model } = event.response;
        if (usage) yield { type: 'usage', usage: countUsage(usage) };
        if (event.type === 'response.failed') throw failed({ kinds: KINDS, codes: [error?.code], message: error?.message });
        const hasCall = items.some((item) => item.type === 'function_call');
        yield finish({
          ...ending(event, items, hasCall),
          hasCall,
          openCall: openCalls.size > 0,
          model,
          parts: () => items.flatMap(neutral),
          raw: () => JSON.stringify(items),
        });
        return;
      } else if (event.type === 'error') throw failed({ kinds: KINDS, codes: [event.code], message: event.message });
      else if (!REPEATS.includes(event.type)) yield { type: 'warning', message: `unknown event ${event.type}` };
    }
    throw ended(openCalls.size > 0);
  },

  failure(status, responseHeaders, body) {
    const { code, type, message } = errorIn(body);
    return failed({ kinds: KINDS, codes: [code, type], message, status, headers: responseHeaders });
  },

  lookUp: (model, key) => ({ method: 'GET', path: `/v1/models/${model}`, headers: headers(key) }),
};

function wireItems(message: Message): string {
  if ('raw' in message) return itemsOf(message.raw);
  if (message.role === 'user') return JSON.stringify({ role: 'user', content: message.parts.map(wireContent) });
  return message.parts.map((part) => JSON.stringify(wireItem(part))).join();
}

function wireContent(part: Part): object {
  if (part.type === 'text') return { type: 'input_text', text: part.text };
  if (part.type === 'image') return { type: 'input_image', detail: 'auto', image_url: `data:${part.mime};base64,${part.data}` };
  return cannotSend(part);
}

function wireItem(part: Part): object {
  if (part.type === 'text') return { role: 'assistant', content: part.text };
  if (part.type === 'tool_call') return { type: 'function_call', call_id: part.id, name: part.name, arguments: JSON.stringify(part.args) };
  if (part.type === 'tool_result') {
    // There is no field for a failure, so the text has to say it.
    return { type: 'function_call_output', call_id: part.callId, output: part.isError ? `Error: ${part.content}` : part.content };
  }
  return cannotSend(part);
}

function neutral(item: any): Answer['parts'] {
  if (item.type === 'message') return item.content.map(({ text }: any) => ({ type: 'text', text }));
  if (item.type === 'reasoning') return [{ type: 'reasoning', summary: item.summary.map(({ text }: any) => text).join('\n') }];
  if (item.type === 'function_call') return [{ type: 'tool_call', id: item.call_id, name: item.name, args: parseArgs(item.name, item.arguments) }];
  return [];
}

function ending({ type, response }: any, items: any[], hasCall: boolean) {
  // A refusal can come with the status `completed`.
  const refusal = items.flatMap((item) => item.content ?? []).find((part) => part.type === 'refusal');
  if (refusal) return { stop: 'refusal', said: refusal.refusal } as const;
  if (type === 'response.completed') return { stop: hasCall ? 'tool_calls' : 'end', said: type } as const;
  const reason = response.incomplete_details?.reason;
  return { stop: reason === 'content_filter' ? 'refusal' : 'length', said: String(reason) } as const;
}

/** `input_tokens` holds what was read from the cache and what was written to it. */
function countUsage(own: any): Usage {
  const { cached_tokens: cacheRead = 0, cache_write_tokens: cacheWrite = 0 } = own.input_tokens_details ?? {};
  return {
    input: own.input_tokens - cacheRead - cacheWrite,
    cacheRead,
    cacheWrite,
    output: own.output_tokens,
    reasoning: own.output_tokens_details?.reasoning_tokens ?? 0,
    provider: own,
  };
}
