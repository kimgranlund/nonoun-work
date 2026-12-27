// Google, Interactions API. Written from these pages, read on 2026-12-27, and never tried live:
// https://aistudio.google.com/api-reference/interactions-api
// https://aistudio.google.com/api-reference/models
// https://aistudio.google.com/docs/interactions-overview
// https://aistudio.google.com/docs/streaming
// https://aistudio.google.com/docs/function-calling
// https://aistudio.google.com/docs/thinking
// https://aistudio.google.com/docs/caching
// https://aistudio.google.com/docs/api-errors

import type { ErrorKind } from '../core/errors.ts';
import type { Answer, Message, Part } from '../core/transcript.ts';
import { bodyWith, cannotSend, choose, ended, errorIn, failed, finish, itemsOf, parseArgs, parseData, translate, withPieces } from './shared.ts';
import type { Adapter, Ending, Translation, Usage } from './shared.ts';

const SETTINGS: Translation = {
  maxOutput: (value) => ({ max_output_tokens: value }),
  // No level switches thinking off. Which levels a model has is in the catalog.
  thinking: choose({ minimal: 'minimal', low: 'low', medium: 'medium', high: 'high', xhigh: 'xhigh' }, (level) => ({ thinking_level: level })),
  // `validated` is `auto` with arguments that keep to the schema.
  tool: choose({ auto: 'validated', any: 'any', none: 'none' }, (word) => ({ tool_choice: word })),
};

const KINDS: Record<string, ErrorKind> = {
  rate_limit_exceeded: 'rate_limit',
  too_many_requests: 'rate_limit',
  quota_exceeded: 'quota', // the budget of the day, also with status 429
  payment_required: 'quota',
  authentication: 'auth',
  permission_denied: 'permission',
  api_error: 'overloaded',
  service_unavailable: 'overloaded',
  deadline_exceeded: 'timeout',
  gateway_timeout: 'timeout',
  invalid_request: 'bad_request',
  malformed_function_call: 'bad_tool_input',
  malformed_tool_call: 'bad_tool_input',
  safety: 'refusal',
  recitation: 'refusal',
  language: 'refusal',
  prohibited_content: 'refusal',
  spii: 'refusal',
  blocklist: 'refusal',
  content_blocked: 'refusal',
};

const STOPS: Record<string, Ending['stop']> = {
  completed: 'end',
  requires_action: 'tool_calls',
  incomplete: 'length',
  requires_continuation: 'length', // it could go on with a token that this adapter does not keep
};

const headers = (key: string | undefined): Record<string, string> => (key ? { 'x-goog-api-key': key } : {});

type Step = { step: any; pieces: string; open: boolean };

export const googleInteractions: Adapter = {
  callId: (n) => `call_${n}`,
  resultOrder: 'as-called',
  resultPlace: 'own-message',

  build({ model, key, prompt, tools, messages, settings }) {
    const rest = {
      model,
      stream: true,
      store: false, // the transcript stays with the app
      system_instruction: prompt,
      generation_config: { ...(tools.length > 0 && { tool_choice: 'validated' }), ...translate(settings, SETTINGS) },
      tools: tools.map(({ name, description, schema }) => ({ type: 'function', name, description, parameters: schema })),
    };
    return {
      method: 'POST',
      path: '/v1beta/interactions',
      headers: { ...headers(key), 'content-type': 'application/json' },
      body: bodyWith(rest, 'input', messages.map(wireSteps)),
    };
  },

  async *read(events) {
    const steps: Step[] = [];
    const openCall = () => steps.some(({ step, open }) => open && step.type === 'function_call');
    for await (const data of events) {
      const event = parseData(data);
      if (event.event_type === 'step.start') {
        steps[event.index] = { step: event.step, pieces: '', open: true };
        if (!['model_output', 'thought', 'function_call'].includes(event.step.type)) {
          yield { type: 'warning', message: `unknown step ${event.step.type}` };
        }
      } else if (event.event_type === 'step.delta') {
        const { step } = steps[event.index];
        const { delta } = event;
        if (delta.type === 'text') {
          step.content = joined(step.content, delta.text);
          yield { type: 'text', delta: delta.text };
        } else if (delta.type === 'thought_summary' && delta.content.type === 'text') {
          step.summary = joined(step.summary, delta.content.text);
          yield { type: 'reasoning', delta: delta.content.text };
        } else if (delta.type === 'thought_signature') step.signature = delta.signature;
        else if (delta.type === 'arguments_delta') steps[event.index].pieces += delta.arguments;
        else yield { type: 'warning', message: `unknown delta ${delta.type}` };
      } else if (event.event_type === 'step.stop') steps[event.index].open = false;
      else if (event.event_type === 'interaction.completed') {
        // The name says completed, and the status may still say something else.
        const { status, model, usage, errors = [] } = event.interaction;
        if (usage) yield { type: 'usage', usage: countUsage(usage) };
        if (status === 'failed') {
          const message = errors.map((each: any) => each.message).join(' ');
          throw failed({ kinds: KINDS, codes: [status, ...errors.map((each: any) => each.code)], message });
        }
        yield finish({
          stop: STOPS[status],
          said: status,
          hasCall: steps.some(({ step }) => step.type === 'function_call'),
          openCall: openCall(),
          model,
          parts: () => steps.flatMap(neutral),
          raw: () => `[${steps.map(exact).join()}]`,
        });
        return; // `[DONE]`, which is not JSON, may still follow
      } else if (event.event_type === 'error') throw failed({ kinds: KINDS, codes: [event.error.code], message: event.error.message });
      else if (!['interaction.created', 'interaction.status_update'].includes(event.event_type)) {
        yield { type: 'warning', message: `unknown event ${event.event_type}` };
      }
    }
    throw ended(openCall());
  },

  failure(status, responseHeaders, body) {
    const { code, message } = errorIn(body);
    return failed({ kinds: KINDS, codes: [code], message, status, headers: responseHeaders });
  },

  lookUp: (model, key) => ({ method: 'GET', path: `/v1beta/models/${model}`, headers: headers(key) }),
};

function wireSteps(message: Message): string {
  if ('raw' in message) return itemsOf(message.raw);
  if (message.role === 'user') return JSON.stringify({ type: 'user_input', content: message.parts.map(wireContent) });
  return message.parts.map((part) => JSON.stringify(wireStep(part))).join();
}

function wireContent(part: Part): object {
  if (part.type === 'text') return { type: 'text', text: part.text };
  if (part.type === 'image') return { type: 'image', mime_type: part.mime, data: part.data };
  return cannotSend(part);
}

function wireStep(part: Part): object {
  if (part.type === 'text') return { type: 'model_output', content: [{ type: 'text', text: part.text }] };
  if (part.type === 'tool_call') return { type: 'function_call', id: part.id, name: part.name, arguments: part.args };
  if (part.type === 'tool_result') return { type: 'function_result', call_id: part.callId, result: [{ type: 'text', text: part.content }], is_error: part.isError };
  return cannotSend(part);
}

/** Pieces of text become one piece of content, as in an answer that is not streamed. */
function joined(content: any[] | undefined, text: string): object[] {
  return [{ type: 'text', text: (content?.[0].text ?? '') + text }];
}

function exact({ step, pieces }: Step): string {
  return step.type === 'function_call' ? withPieces(step, 'arguments', pieces).block : JSON.stringify(step);
}

function neutral({ step, pieces }: Step): Answer['parts'] {
  if (step.type === 'model_output') return (step.content ?? []).map(({ text }: any) => ({ type: 'text', text }));
  if (step.type === 'thought') return [{ type: 'reasoning', summary: step.summary?.[0].text }];
  if (step.type === 'function_call') return [{ type: 'tool_call', id: step.id, name: step.name, args: parseArgs(step.name, withPieces(step, 'arguments', pieces).json) }];
  return [];
}

/** `total_input_tokens` holds what was read from the cache, and `total_output_tokens` leaves out the thinking. */
function countUsage(own: any): Usage {
  const { total_cached_tokens: cacheRead = 0, total_thought_tokens: reasoning = 0 } = own;
  return {
    input: own.total_input_tokens - cacheRead,
    cacheRead,
    cacheWrite: null, // no number for it on the pages, although writes cost extra from 2027-01-12 on
    output: own.total_output_tokens + reasoning,
    reasoning,
    provider: own,
  };
}
