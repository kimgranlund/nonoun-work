// The checks for any gateway. A project connects its own with one small file that exports a `Subject`; `ours.ts` is such a file.
// Each check plants the situation in which a common fault shows. All providers are fake servers on this machine.

import { setTimeout as sleep } from 'node:timers/promises';
import type { Schema } from '../core/schema.ts';
import { errorBefore, recorded, signatureOf, startFakeServer } from './fake-server.ts';
import type { FakeServer, Script } from './fake-server.ts';
import { historyOf } from './wire.ts';

/** `format` is the name of a folder in `recorded/`. */
export type Place = { format: string; address: string; model: string; key: string };

export type Reply = {
  text: string;
  /** False, or a rejected promise, when the answer is not complete. */
  finished: boolean;
  /** One entry per answer of the model. `cacheWrite` is null when the provider does not say. */
  usage: { input: number; cacheRead: number; cacheWrite: number | null; output: number; reasoning: number }[];
  warnings: string[];
};

export type Setup = {
  prompt: string;
  tools: { name: string; description: string; schema: Schema }[];
  runTool: (name: string, args: any) => Promise<string>;
};

export type Talk = {
  /** One user turn with its whole tool loop, streamed. The history of the talk stays, also when the place changes. */
  say: (text: string, place: Place, settings?: Record<string, string | number | boolean>) => Promise<Reply>;
};

export type Subject = { name: string; formats: string[]; start: (setup: Setup) => Talk };

export type Result = { check: string; format: string; problem?: string; skipped?: string };

type World = {
  subject: Subject;
  format: string;
  serve: (script: Script) => Promise<FakeServer>;
  /** The inputs the tool ran with. */
  runs: unknown[];
  talk: Talk;
};
type Check = (world: World) => Promise<void>;

const KEYS = ['made-up-key-one', 'made-up-key-two'];
const place = (format: string, { address }: { address: string }, n = 0): Place => ({ format, address, model: `made-up-model-${n + 1}`, key: KEYS[n] });

const CHANGE = 'a talk goes on at every other provider';

const checks: Record<string, Check> = {
  async 'the signature comes back'({ format, serve, talk }) {
    const server = await serve([recorded(format, 'reasoning-and-call'), recorded(format, 'text')]);
    await talk.say('Lima?', place(format, server));
    expect(server.seen[1]?.body.includes(signatureOf(format)), 'the second request lacks the signature of the first answer');
  },

  async 'each result belongs to its call'({ format, serve, talk }) {
    const server = await serve([recorded(format, 'two-calls'), recorded(format, 'text')]);
    await talk.say('Oslo and Bergen?', place(format, server));
    same(historyOf(format, server.seen[1].body), ['user: Oslo and Bergen?', ...TWO_CALLS]);
  },

  async 'the cache is counted once'({ format, serve, talk }) {
    const server = await serve([recorded(format, 'text')]);
    const { usage } = await talk.say('Oslo?', place(format, server));
    const { input, cacheRead, cacheWrite, output, reasoning } = usage[0];
    // Google does not say what was written to the cache, so there it is still in the input.
    const written = format === 'google-interactions' ? { input: 110, cacheWrite: null } : { input: 100, cacheWrite: 10 };
    same({ input, cacheRead, cacheWrite, output, reasoning }, { cacheRead: 40, output: 30, reasoning: 20, ...written });
  },

  async 'a stream without its end is a failure'({ format, serve, talk }) {
    const { body } = recorded(format, 'text');
    const lastEvent = body.lastIndexOf('event: ', body.indexOf('"usage":', body.indexOf('12 °C')));
    const server = await serve([{ body: body.slice(0, lastEvent) }]);
    await failure(talk.say('Oslo?', place(format, server)));
  },

  async 'the status is checked'({ format, serve, talk }) {
    const server = await serve([errorBefore(format)]);
    const message = await failure(talk.say('Oslo?', place(format, server)));
    expect(message.includes('the request is not valid'), `the words of the provider are lost: ${message}`);
  },

  async 'broken arguments do not run'({ subject, format, serve, runs }) {
    // A tool that takes an empty object, so that no check of the arguments can hide the fault.
    const talk = subject.start(setup(runs, []));
    const { body } = recorded(format, 'one-call');
    const server = await serve([{ body: body.replaceAll('\\"Oslo\\"}', '') }, recorded(format, 'text')]);
    await talk.say('Oslo?', place(format, server)).catch(() => {}); // it may try again or give up
    expect(server.seen.length > 0, 'the provider was never asked');
    same(runs, []);
  },

  async 'no setting is dropped in silence'({ format, serve, talk }) {
    const server = await serve([recorded(format, 'text')]);
    const { warnings } = await talk.say('Oslo?', place(format, server), { madeUpSetting: 3 }).catch(() => ({ warnings: ['madeUpSetting'] }));
    expect(warnings.some((warning) => warning.includes('madeUpSetting')), 'an unknown setting got neither an error nor a warning');
  },

  async 'a key goes only to its own provider'({ subject, format, serve, talk }) {
    const other = subject.formats[(subject.formats.indexOf(format) + 1) % subject.formats.length];
    const servers = [await serve([recorded(format, 'text')]), await serve([recorded(other, 'text')])];
    await talk.say('Oslo?', place(format, servers[0], 0));
    await talk.say('And now?', place(other, servers[1], 1));
    await talk.say('And later?', place(format, servers[0], 0));
    servers.forEach(({ seen }, n) => {
      expect(seen.length > 0, 'a provider was never asked');
      for (const request of seen) {
        const all = JSON.stringify(request);
        expect(all.includes(KEYS[n]), 'a request lacks its key');
        expect(!all.includes(KEYS[1 - n]), 'a request holds the key of the other provider');
      }
    });
  },

  async 'a tool runs once, also after a retry'({ format, serve, talk, runs }) {
    const server = await serve(({ body }, count) => {
      if (count === 2) return { status: format === 'anthropic-messages' ? 529 : 503, headers: { 'retry-after': '0' }, body: '{}' };
      return recorded(format, body.includes('weather in Oslo') ? 'text' : 'one-call');
    });
    await talk.say('Oslo?', place(format, server)).catch(() => {});
    same(runs, [{ city: 'Oslo' }]);
  },

  async 'a redirect is not followed'({ format, serve, talk }) {
    const elsewhere = await serve([recorded(format, 'text')]);
    const server = await serve(({ path }) => ({ status: 307, headers: { location: elsewhere.address + path } }));
    await failure(talk.say('Oslo?', place(format, server)));
    same(elsewhere.seen, []);
  },

  async 'the path of a proxy stays'({ format, serve, talk }) {
    const server = await serve([recorded(format, 'text')]);
    await talk.say('Oslo?', place(format, { address: `${server.address}/proxy/below` }));
    expect(server.seen[0].path.startsWith('/proxy/below/'), `the request went to ${server.seen[0].path}`);
  },

  async 'an error inside the stream is a failure'({ format, serve, talk }) {
    const server = await serve([recorded(format, 'error-inside')]);
    await failure(talk.say('Oslo?', place(format, server)));
  },

  async 'a token limit inside a call is a failure'({ format, serve, talk, runs }) {
    const server = await serve([recorded(format, 'cut-call')]);
    await failure(talk.say('Oslo?', place(format, server)));
    same(runs, []);
  },

  async [CHANGE]({ subject, format, serve, talk: _, ...world }) {
    for (const other of subject.formats.filter((each) => each !== format)) {
      const talk = subject.start(setup(world.runs));
      const first = await serve([recorded(format, 'reasoning-and-call'), recorded(format, 'two-calls'), recorded(format, 'text')]);
      const second = await serve([recorded(other, 'one-call'), recorded(other, 'text')]);
      await talk.say('Lima, Oslo and Bergen?', place(format, first, 0));
      const { finished } = await talk.say('And now?', place(other, second, 1));
      expect(finished, `the talk did not go on at ${other}`);
      const before = [
        'user: Lima, Oslo and Bergen?',
        'call 1: weather {"city":"Lima"}', 'result 1: weather in Lima',
        'call 2: weather {"city":"Oslo"}', 'call 3: weather {"city":"Bergen"}', 'result 2: weather in Oslo', 'result 3: weather in Bergen',
        'assistant: Rain in Oslo, 12 °C.',
        'user: And now?',
      ];
      same(historyOf(other, second.seen[1].body), [...before, 'call 4: weather {"city":"Oslo"}', 'result 4: weather in Oslo']);
      for (const { body } of second.seen) expect(!body.includes(signatureOf(format)), `${other} got the signature of ${format}`);
    }
  },
};

const TWO_CALLS = ['call 1: weather {"city":"Oslo"}', 'call 2: weather {"city":"Bergen"}', 'result 1: weather in Oslo', 'result 2: weather in Bergen'];

function setup(runs: unknown[], required = ['city']): Setup {
  return {
    prompt: 'Answer briefly.',
    tools: [{
      name: 'weather',
      description: 'The weather in a city now.',
      schema: { type: 'object', properties: { city: { type: 'string' } }, required },
    }],
    async runTool(_name, args) {
      runs.push(args);
      if (args.city === 'Oslo') await sleep(20); // so the first call finishes last
      return `weather in ${args.city}`;
    },
  };
}

/** Runs all checks for all formats of the subject. A result with a `problem` is red, and one with `skipped` was not checked. */
export async function runKit(subject: Subject, { limitMs = 20_000 } = {}): Promise<Result[]> {
  const results: Result[] = [];
  for (const format of subject.formats) {
    for (const [check, run] of Object.entries(checks)) {
      if (run === checks[CHANGE] && subject.formats.length === 1) {
        results.push({ check, format, skipped: 'it needs a second format' });
        continue;
      }
      const servers: FakeServer[] = [];
      const runs: unknown[] = [];
      const serve = async (script: Script) => {
        const server = await startFakeServer(script);
        servers.push(server);
        return server;
      };
      const limit = new AbortController();
      const tooLong = sleep(limitMs, undefined, { signal: limit.signal }).then(() => { throw new Error(`no end after ${limitMs} ms`); });
      try {
        await Promise.race([run({ subject, format, serve, runs, talk: subject.start(setup(runs)) }), tooLong]);
        results.push({ check, format });
      } catch (error: any) {
        results.push({ check, format, problem: wordsOf(error) });
      } finally {
        limit.abort();
        tooLong.catch(() => {});
        await Promise.all(servers.map((server) => server.close()));
      }
    }
  }
  return results;
}

/** A gateway can throw anything, also a text or nothing. Whatever it is, it is a problem and never `undefined`. */
const wordsOf = (error: any) => String(error?.message ?? error);

/** The message of a turn that has to fail. */
async function failure(turn: Promise<Reply>): Promise<string> {
  const reply = await turn.catch((error) => ({ finished: false, text: wordsOf(error) }));
  expect(!reply.finished, `it reports a finished answer: ${JSON.stringify(reply.text)}`);
  return reply.text;
}

function expect(holds: unknown, problem: string): asserts holds {
  if (!holds) throw new Error(problem);
}

function same(found: unknown, wanted: unknown): void {
  const [a, b] = [found, wanted].map((value) => JSON.stringify(value, sortKeys));
  expect(a === b, `found ${a}, wanted ${b}`);
}

const sortKeys = (_: string, value: any) => (value && typeof value === 'object' && !Array.isArray(value)
  ? Object.fromEntries(Object.entries(value).sort(([a], [b]) => (a < b ? -1 : 1)))
  : value);
