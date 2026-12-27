// node kit/doctor.ts setup.json [--live]: checks every model of every role before the project depends on it.
// It says first what a run costs, and calls a provider only with --live. It ends with 1 when something is wrong.

import { readFileSync, realpathSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { callProvider, knowsModel } from '../call.ts';
import { keyFor, openCatalog } from '../core/catalog.ts';
import type { Catalog, Model, Settings } from '../core/catalog.ts';
import { GatewayError } from '../core/errors.ts';
import { prepareSchema } from '../core/schema.ts';
import type { ToolCall } from '../core/transcript.ts';

export type Setup = {
  catalog: Catalog;
  /** Host names, with the port if there is one, that may get the project's data and keys. */
  allowedHosts: string[];
  /** US dollars for a million tokens, copied by hand from the pages of the providers. */
  prices?: { readOn: string; models: Record<string, { input: number; output: number }> };
};
type Run = { env: Record<string, string | undefined>; live: boolean; print: (line: string) => void };

/** Upper bounds for one of its calls. Thinking counts as output. */
const INPUT_TOKENS = 1000;
const OUTPUT_TOKENS = 2000;

const note = prepareSchema({ type: 'object', properties: { text: { type: 'string' } }, required: ['text'] });
const order = prepareSchema({
  type: 'object',
  properties: {
    customer: { type: 'string', minLength: 1 },
    items: {
      type: 'array',
      minItems: 1,
      items: { type: 'object', properties: { name: { type: 'string' }, count: { type: 'integer', minimum: 1 } }, required: ['name', 'count'] },
    },
    remark: { type: 'string' },
  },
  required: ['customer', 'items'],
});

type Ask = (text: string, tool?: { name: string; description: string; schema: object }) => Promise<{ text: string; calls: ToolCall[] }>;
/** Each one costs one call. It returns what is wrong. */
const paidChecks: Record<string, (ask: Ask) => Promise<string | undefined>> = {
  async 'a tiny call'(ask) {
    const { text } = await ask('Answer with the word yes.');
    return text ? undefined : 'the answer has no text';
  },
  async 'a tool call'(ask) {
    const { calls } = await ask('Call the tool note with the text hello.', { name: 'note', description: 'Keeps a note.', schema: note.sent });
    return calls[0]?.name === 'note' ? undefined : 'the model did not call the tool';
  },
  async 'a schema'(ask) {
    const { calls } = await ask('Call the tool order for the customer Ada: two pens and one book.', { name: 'order', description: 'Places an order.', schema: order.sent });
    if (calls[0]?.name !== 'order') return 'the model did not call the tool';
    const problems = order.check(calls[0].args);
    return problems.length > 0 ? `the input breaks the schema: ${JSON.stringify(problems)}` : undefined;
  },
};

export async function doctor({ catalog, allowedHosts, prices }: Setup, { env, live, print }: Run): Promise<boolean> {
  let healthy = true;
  const report = (who: string, what: string, problem: string | undefined) => {
    if (problem !== undefined) healthy = false;
    print(problem === undefined ? `ok   ${who}: ${what}` : `BAD  ${who}: ${what}: ${problem}`);
    return problem === undefined;
  };

  const ready: { who: string; model: Model; settings: Settings; key: string | undefined }[] = [];
  const notReady: string[] = [];
  for (const [role, { models, settings }] of Object.entries(openCatalog(catalog, []))) {
    for (const model of models) {
      const who = `${role}, ${model.id}`;
      let key: string | undefined;
      let missing: string | undefined;
      try {
        key = keyFor(model, env);
      } catch (error: any) {
        missing = `the key is missing: ${error.message}`;
      }
      const hasKey = report(who, 'key', missing);
      const mayCall = report(who, 'address', addressProblem(model.address, allowedHosts));
      const maxOutput = Math.min(Number(settings.maxOutput ?? OUTPUT_TOKENS), OUTPUT_TOKENS);
      if (hasKey && mayCall) ready.push({ who, model, key, settings: { ...settings, maxOutput } });
      else notReady.push(who);
    }
  }

  const paid = Object.keys(paidChecks);
  print(`A live run makes ${ready.length * paid.length} paid calls: ${paid.join(', ')} for each model that is ready.`);
  print(costOf(ready.map(({ model }) => model.id), paid.length, prices));

  if (!live) print(`Not checked without --live: whether the provider knows the model, ${paid.join(', ')}.`);
  for (const who of live ? notReady : []) print(`Not checked for ${who}: model known, ${paid.join(', ')}.`);
  for (const { who, model, key, settings } of live ? ready : []) {
    const ask: Ask = async (text, tool) => {
      const { parts } = await callProvider({
        model, key, settings, prompt: 'You are part of a test. Do exactly what is asked.', tools: tool ? [tool] : [],
        messages: [{ role: 'user', parts: [{ type: 'text', text }] }],
      });
      return { text: parts.map((part) => (part.type === 'text' ? part.text : '')).join(''), calls: parts.filter((part) => part.type === 'tool_call') };
    };
    const steps: [string, () => Promise<string | undefined>][] = [
      ['model known', async () => (await knowsModel({ model, key }) ? undefined : `the provider does not know ${model.id}`)],
      ...Object.entries(paidChecks).map(([name, check]): [string, () => Promise<string | undefined>] => [name, () => check(ask)]),
    ];
    while (steps.length > 0) {
      const [what, step] = steps.shift()!;
      // The first problem ends it: the calls after it would cost money and say the same.
      if (!report(who, what, await problemOf(step)) && steps.length > 0) {
        print(`Not checked for ${who}: ${steps.splice(0).map(([name]) => name).join(', ')}.`);
      }
    }
  }
  print('Never checked here: long talks and a change of provider (run the kit), images, limits under load, today\'s prices, and what a provider does with the data.');
  return healthy;
}

async function problemOf(step: () => Promise<string | void>): Promise<string | undefined> {
  try {
    return (await step()) ?? undefined;
  } catch (error) {
    if (!(error instanceof GatewayError)) throw error;
    if (error.kind === 'network' || error.kind === 'timeout') return `the service is not reachable: ${error.message}`;
    return `${error.kind}: ${error.message}`;
  }
}

function addressProblem(address: string, allowedHosts: string[]): string | undefined {
  const { protocol, host, hostname } = new URL(address);
  if (!allowedHosts.includes(host)) return `${host} is not in allowedHosts`;
  if (protocol !== 'https:' && !['localhost', '127.0.0.1', '[::1]'].includes(hostname)) return 'only https may leave this machine';
  return undefined;
}

function costOf(ids: string[], calls: number, prices: Setup['prices']): string {
  const unknown = ids.filter((id) => !prices || !Object.hasOwn(prices.models, id));
  if (unknown.length > 0) return `Its cost is unknown: no price for ${unknown.join(', ')}.`;
  const dollars = ids.reduce((sum, id) => sum + calls * (INPUT_TOKENS * prices!.models[id].input + OUTPUT_TOKENS * prices!.models[id].output) / 1e6, 0);
  return `It costs at most about ${dollars.toFixed(2)} US dollars${prices ? `, by the prices of ${prices.readOn}` : ''}.`;
}

if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const setup = JSON.parse(readFileSync(process.argv[2], 'utf8'));
  const healthy = await doctor(setup, { env: process.env, live: process.argv.includes('--live'), print: console.log });
  process.exitCode = healthy ? 0 : 1;
}
