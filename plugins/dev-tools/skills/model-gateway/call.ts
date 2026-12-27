// The only place that uses the network. One call: send the request, watch it, and hand back a complete answer or a GatewayError.

import { anthropicMessages } from './adapters/anthropic-messages.ts';
import { googleInteractions } from './adapters/google-interactions.ts';
import { openaiResponses } from './adapters/openai-responses.ts';
import type { Adapter, Ask, Event, Usage, WireRequest } from './adapters/shared.ts';
import type { Model } from './core/catalog.ts';
import { GatewayError } from './core/errors.ts';
import { readEvents } from './core/events.ts';
import type { ServerEvent } from './core/events.ts';
import type { Answer, Target } from './core/transcript.ts';

export const adapters: Record<string, Adapter> = {
  'openai-responses': openaiResponses,
  'anthropic-messages': anthropicMessages,
  'google-interactions': googleInteractions,
};

export type Network = {
  /** Ends the call from outside, for example the signal of `withRetry`. */
  signal?: AbortSignal;
  /** The longest silence, also ahead of the first byte. Keep it longer than the pings of the provider are apart. */
  silenceMs?: number;
  fetch?: typeof fetch;
};

export type Call = Omit<Ask, 'model'> & Network & {
  model: Model;
  /** Text to show, warnings, and the usage so far, also of a call that fails later. */
  onEvent?: (event: Event) => void;
  adapters?: Record<string, Adapter>;
};

export type Reply = {
  parts: Answer['parts'];
  raw: string;
  /** The model that really answered, as the provider names it. */
  model: string;
  usage: Usage | undefined;
  warnings: string[];
};

export function targetOf(model: Model, all = adapters): Target {
  const { callId, resultOrder, resultPlace } = adapterOf(model, all);
  // The name of the key variable stands for the account: reasoning can be tied to it.
  return { origin: { adapter: model.adapter, model: model.id, account: model.keyVar ?? 'none' }, callId, resultOrder, resultPlace };
}

/** Returns only a complete answer. When it has tool calls, all of them can run. */
export async function callProvider({ model, key, prompt, tools, messages, settings, onEvent, adapters: all, ...network }: Call): Promise<Reply> {
  const adapter = adapterOf(model, all ?? adapters);
  const request = adapter.build({ model: model.id, key, prompt, tools, messages, settings });
  return send(model.address, key, request, network, async (response, events) => {
    // Also a redirect, which is not followed, and an error with a body that would read like an empty stream.
    if (!response.ok) throw await failureOf(adapter, response);
    let usage: Usage | undefined;
    const warnings: string[] = [];
    for await (const event of fitting(adapter.read(events))) {
      if (event.type === 'finish') return { parts: event.parts, raw: event.raw, model: event.model, usage, warnings };
      if (event.type === 'usage') usage = event.usage;
      if (event.type === 'warning') warnings.push(event.message);
      onEvent?.(event);
    }
    throw new GatewayError('interrupted', 'the adapter gave no answer');
  });
}

/** Asks for free whether the provider knows the model. */
export async function knowsModel({ model, key, adapters: all, ...network }: Pick<Call, 'model' | 'key' | 'adapters'> & Network): Promise<boolean> {
  const adapter = adapterOf(model, all ?? adapters);
  return send(model.address, key, adapter.lookUp(model.id, key), network, async (response) => {
    if (response.status !== 404 && !response.ok) throw await failureOf(adapter, response);
    return response.ok;
  });
}

/** When the body gets lost, the status still says enough. */
const failureOf = async (adapter: Adapter, response: Response) =>
  adapter.failure(response.status, response.headers, await response.text().catch(() => ''));

/** Sends one request and hands the response to `use` while it watches for silence. */
async function send<Result>(
  address: string,
  key: string | undefined,
  { method, path, headers, body }: WireRequest,
  { signal, silenceMs = 120_000, fetch: get = fetch }: Network,
  use: (response: Response, events: AsyncIterable<ServerEvent>) => Promise<Result>,
): Promise<Result> {
  const silence = new AbortController();
  let timer: ReturnType<typeof setTimeout> | undefined;
  const heard = () => {
    clearTimeout(timer);
    timer = setTimeout(() => silence.abort(new GatewayError('timeout', `nothing came for ${silenceMs} ms`)), silenceMs);
  };
  const signals = signal ? [signal, silence.signal] : [silence.signal];
  const lost = (error: any) => {
    const ending = signals.find((each) => each.aborted);
    return ending ? ending.reason : new GatewayError('network', `cannot reach ${new URL(address).host}: ${error?.cause?.code ?? error?.message ?? error}`);
  };
  heard();
  try {
    // The path of the address stays: a proxy may live below one. A redirect could carry the key to another host.
    const url = address.replace(/\/$/, '') + path;
    const response = await get(url, { method, headers, body, redirect: 'manual', signal: AbortSignal.any(signals) }).catch((error) => { throw lost(error); });
    heard();
    return await use(response, eventsOf(response, heard, lost));
  } catch (error) {
    throw withoutKey(error, key);
  } finally {
    clearTimeout(timer);
  }
}

async function* eventsOf(response: Response, heard: () => void, lost: (error: unknown) => Error): AsyncGenerator<ServerEvent> {
  if (!response.body) return;
  // Every byte counts as a sign of life, not only whole events: a comment is one too.
  const watched = new TransformStream<Uint8Array, Uint8Array>({ transform(bytes, out) { heard(); out.enqueue(bytes); } });
  try {
    yield* readEvents(response.body.pipeThrough(watched));
  } catch (error) {
    throw lost(error);
  }
}

/** An event that is JSON and still not what the format says trips the adapter. That is the fault of the answer, not of the app. */
async function* fitting(events: AsyncIterable<Event>): AsyncGenerator<Event> {
  try {
    yield* events;
  } catch (error) {
    throw error instanceof TypeError ? new GatewayError('bad_output', `the stream does not fit its format: ${error.message}`) : error;
  }
}

function adapterOf(model: Model, all: Record<string, Adapter>): Adapter {
  if (!Object.hasOwn(all, model.adapter)) throw new Error(`${model.id} names the unknown adapter ${model.adapter}`);
  return all[model.adapter];
}

/** A provider or a proxy can repeat the key in its message, and messages end up in logs. */
function withoutKey(error: unknown, key: string | undefined): unknown {
  if (!key || !(error instanceof GatewayError) || !error.message.includes(key)) return error;
  return new GatewayError(error.kind, error.message.replaceAll(key, '[key]'), error.retryAfterMs);
}
