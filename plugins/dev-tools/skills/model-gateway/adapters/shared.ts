// What every adapter takes and gives, and the rules that are the same for all of them.
// An adapter only translates. It makes no call, retries nothing and reads no settings file or variable, so files can test it.

import type { Settings, Value } from '../core/catalog.ts';
import { GatewayError } from '../core/errors.ts';
import type { ErrorKind } from '../core/errors.ts';
import type { ServerEvent } from '../core/events.ts';
import type { Schema } from '../core/schema.ts';
import type { Answer, Message, Part, Target } from '../core/transcript.ts';

/** `schema` is the reduced one, `sent` of `prepareSchema`. */
export type Tool = { name: string; description?: string; schema: Schema };

export type Ask = {
  model: string;
  key: string | undefined;
  prompt: string;
  tools: readonly Tool[];
  messages: readonly Message[];
  /** `maxOutput` in tokens, `thinking` as a level, `tool`: auto, any (it must call one) or none. */
  settings: Settings;
};

export type WireRequest = { method: 'GET' | 'POST'; path: string; headers: Record<string, string>; body?: string };

export type Usage = {
  /** Input that neither came from the cache nor was written to it. */
  input: number;
  cacheRead: number;
  /** `null`: the provider does not say. */
  cacheWrite: number | null;
  /** With the reasoning in it. */
  output: number;
  reasoning: number;
  /** The provider's own object. */
  provider: unknown;
};

export type Event =
  | { type: 'text' | 'reasoning'; delta: string }
  | { type: 'warning'; message: string }
  /** The sum so far, not one more piece: the last one counts. It also comes ahead of a failure, because that costs too. */
  | { type: 'usage'; usage: Usage }
  /** Comes only when the answer is complete. When `parts` holds calls, the model waits for their results. */
  | { type: 'finish'; parts: Answer['parts']; raw: string; model: string };

export type Adapter = Pick<Target, 'callId' | 'resultOrder' | 'resultPlace'> & {
  build: (ask: Ask) => WireRequest;
  /** Throws a GatewayError unless the answer is complete. */
  read: (events: AsyncIterable<ServerEvent>) => AsyncGenerator<Event>;
  /** For an answer whose status is not a success. */
  failure: (status: number, headers: Headers, body: string) => GatewayError;
  /** Asks for free whether the provider knows the model. */
  lookUp: (model: string, key: string | undefined) => WireRequest;
};

/** The words of one provider for a setting: `{ low: 'low', off: 'none' }`. */
export type Words = Record<string, string>;
export type Translation = Record<string, (value: Value) => object | undefined>;

/** Translates every setting or refuses it. Nothing is dropped in silence. */
export function translate(settings: Settings, table: Translation): object {
  const wire = Object.entries(settings).map(([name, value]) => {
    const found = Object.hasOwn(table, name) ? table[name](value) : undefined;
    if (!found) throw new GatewayError('unsupported_setting', `this format has no ${name} ${value}`);
    return found;
  });
  return Object.assign({}, ...wire);
}

export function choose(words: Words, make: (word: string) => object): (value: Value) => object | undefined {
  return (value) => (Object.hasOwn(words, String(value)) ? make(words[String(value)]) : undefined);
}

/** Puts `items` into the body as text: reading and writing `raw` again could change its bytes. */
export function bodyWith(rest: object, list: string, items: string[]): string {
  return `${JSON.stringify(rest).slice(0, -1)},${JSON.stringify(list)}:[${items.join()}]}`;
}

/** The items of an exact answer, for a format whose history is one flat list. */
export const itemsOf = (raw: string) => raw.slice(1, -1);

export function cannotSend(part: Part): never {
  throw new GatewayError('bad_request', `this format has no place for a part of type ${part.type}`);
}

export function parseData(event: ServerEvent): any {
  try {
    return JSON.parse(event.data);
  } catch {
    throw new GatewayError('bad_output', 'an event of the stream is not JSON');
  }
}

export function parseArgs(name: string, json: string): unknown {
  try {
    return JSON.parse(json);
  } catch {
    throw new GatewayError('bad_tool_input', `the input for ${name} is not JSON`);
  }
}

/** A block whose `field` came in pieces of JSON text. The pieces stay as they are; without any, the block has its own value. */
export function withPieces(block: any, field: string, pieces: string): { json: string; block: string } {
  const json = pieces || JSON.stringify(block[field]);
  const { [field]: _, ...rest } = block;
  return { json, block: `${JSON.stringify(rest).slice(0, -1)},${JSON.stringify(field)}:${json}}` };
}

export type Ending = {
  /** `undefined`: a word for the end that the adapter does not know. */
  stop: 'end' | 'tool_calls' | 'length' | 'refusal' | undefined;
  /** The provider's own word, with its explanation if there is one. */
  said: string;
  hasCall: boolean;
  /** A call that never came to its own end was cut, whatever the word for the end is. */
  openCall: boolean;
  model: string;
  /** Read only when the ending is a good one. */
  parts: () => Answer['parts'];
  raw: () => string;
};

/** The final event alone is no success: many answers end properly and are still not complete. */
export function finish({ stop, said, hasCall, openCall, model, parts, raw }: Ending): Event {
  if (stop === 'refusal') throw new GatewayError('refusal', `the model declined: ${said}`);
  if (openCall || (hasCall && stop !== 'tool_calls')) throw new GatewayError('cut_tool_call', `the answer ended with ${said} at a tool call`);
  if (stop === undefined || stop === 'length') throw new GatewayError('bad_output', `the answer is not complete: ${said}`);
  const all = parts();
  if (all.every((part) => part.type === 'reasoning')) throw new GatewayError('bad_output', 'the answer is empty');
  return { type: 'finish', parts: all, raw: raw(), model };
}

/** For a stream that stops without its final event. */
export function ended(openCall: boolean): GatewayError {
  if (openCall) return new GatewayError('cut_tool_call', 'the stream ended inside a tool call');
  return new GatewayError('interrupted', 'the stream ended without its final event');
}

const BY_STATUS: Record<number, ErrorKind> = {
  401: 'auth',
  402: 'quota',
  403: 'permission',
  408: 'timeout',
  413: 'too_long',
  429: 'rate_limit',
  504: 'timeout',
};

type Failure = { kinds: Record<string, ErrorKind>; codes: unknown[]; message: unknown; status?: number; headers?: Headers };

/** The first known code decides, then the status. Inside a stream there is no status. */
export function failed({ kinds, codes, message, status, headers }: Failure): GatewayError {
  const code = codes.find((each) => Object.hasOwn(kinds, String(each)));
  const kind = code === undefined ? byStatus(status) : kinds[String(code)];
  const words = [status, ...codes, message].filter((word) => word !== undefined && word !== null);
  return new GatewayError(kind, words.join(' '), headers && waitOf(headers));
}

function byStatus(status: number | undefined): ErrorKind {
  if (status === undefined) return 'bad_output';
  return BY_STATUS[status] ?? (status >= 500 ? 'overloaded' : 'bad_request');
}

function waitOf(headers: Headers): number | undefined {
  // No wait is long enough then, so the core goes to the next model.
  if (headers.get('x-should-retry') === 'false') return Infinity;
  const seconds = Number(headers.get('retry-after') ?? NaN);
  return Number.isNaN(seconds) ? undefined : seconds * 1000; // a date is left to the growing waits of the core
}

/** The error object of a failed answer. A proxy may send a page instead. */
export function errorIn(body: string): any {
  try {
    return JSON.parse(body).error ?? {};
  } catch {
    return {};
  }
}
