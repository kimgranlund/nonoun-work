---
name: model-gateway
description: "Run one agent on several model providers with a core to copy. Use for \"add Gemini beside Claude\", \"our gateway loses tool calls\". NOT for a single call to one provider or choosing a model."
---

# model-gateway

A small TypeScript core to copy into a project that talks to more than one model provider. It uses `fetch` and web streams and no package.

## First: do you need it?

**You need no gateway when** the project uses one provider and has no plan for a second. Its official SDK, or one plain function around `fetch`, is less work. These parts are still worth copying one by one: the transcript, the catalog, the error kinds and the tests.

**A ready-made one is better when** many teams or about ten providers share it. Every provider changes something every few weeks, and with your own core nobody else repairs that.

**Nothing here was tried live.** The tests use made-up providers. What the core assumes about real ones was read in their documentation on 2026-12-26. Read the official pages again before you build, and make a few cheap calls before you trust it. Ask the user before any call that costs money.

This version has no adapters yet, the part that translates to one provider's format. You write them.

## What is in it

| File in `core/` | What it does |
|---|---|
| `events.ts` | reads server-sent events from a response |
| `schema.ts` | turns a full tool schema into one that strict mode should accept at OpenAI, Anthropic and Google, and checks the arguments against the full one |
| `transcript.ts` | keeps each answer in a neutral form and exactly as it came, and builds the messages for the next request |
| `errors.ts` | the list of error kinds, and for each one: same model again, other model, or stop |
| `retry.ts` | the only place that tries again or changes the model |
| `catalog.ts` | which model does which job, what it can do, and the name of its key variable |

`schema.ts`, `events.ts`, `transcript.ts` and `errors.ts` stand alone. `retry.ts` and `catalog.ts` need `errors.ts`.

## Copy it

1. Copy `core/` and `tests/` side by side into the project. From then on it is the project's code.
2. Run the tests there, with Node 22.18 or newer: `node --test "tests/*.test.ts"`. Node runs the TypeScript files as they are. If the nearest `package.json` says `"type": "commonjs"`, Node refuses them: put a `package.json` with `{"type": "module"}` beside the two folders.
3. In `tsconfig.json`, allow the imports that end in `.ts`: `allowImportingTsExtensions` with `noEmit`, or `rewriteRelativeImportExtensions` when `tsc` writes the files.

For a browser, an edge function or a plain JavaScript project, strip the types once. The core uses nothing from Node. A bundler does it, or the project's own TypeScript (tried with 5.9):

```sh
node node_modules/typescript/bin/tsc core/*.ts --outDir web --target es2023 --module esnext --strict --rewriteRelativeImportExtensions
```

Never put a provider key into code that runs in a browser. Send those calls through your own server.

## One turn with it

`callProvider` stands for your adapter: it builds the request, reads the stream and turns each failure into a `GatewayError`.

```ts
import { keyFor, openCatalog } from './core/catalog.ts';
import { withRetry } from './core/retry.ts';
import { prepareSchema } from './core/schema.ts';
import { Transcript } from './core/transcript.ts';
import { callProvider, targetOf } from './adapters.ts';

const { main } = openCatalog({
  models: {
    'big-1': { adapter: 'red', address: 'https://red.example', keyVar: 'RED_KEY', abilities: { thinking: ['off', 'low'] } },
  },
  roles: { main: { models: ['big-1'], settings: { thinking: 'low' } } },
}, ['main']);

const weather = prepareSchema({
  type: 'object',
  properties: { city: { type: 'string', minLength: 1 } },
  required: ['city'],
});
const prompt = 'Answer briefly.';
const tools = [{ name: 'weather', schema: weather.sent }];

const transcript = new Transcript();
transcript.append({ role: 'user', parts: [{ type: 'text', text: 'Is it raining in Oslo?' }] });

const answer = await withRetry(main.models, async ({ model, signal, last, commit }) => {
  const request = transcript.prepare({ prompt, tools }, targetOf(model), { withoutReasoning: last?.kind === 'history_changed' });
  const { parts, raw } = await callProvider({ model, key: keyFor(model, process.env), settings: main.settings, prompt, tools, messages: request.messages, signal, onFirstOutput: commit });
  return { role: 'assistant' as const, parts, raw, origin: targetOf(model).origin, before: request.before };
}, { tries: 4, deadlineMs: 120_000 });
transcript.append(answer);

for (const part of answer.parts) {
  if (part.type === 'tool_call') console.log(part.name, weather.check(part.args));
}
```

## Rules that keep it working

- **Send the exact answer back to the model that wrote it.** `raw` is text for this reason. Put it into the request body as it is, without reading and writing it as JSON.
- **Change the model between two user turns**, not inside a tool loop. Some providers refuse a loop whose first call another model made.
- **Give each answer the `before` of its own request.** It is how the transcript notices that the history, the prompt or the tools changed. Then it leaves out the reasoning of all kept answers and says so in `reasoningLeftOut`.
- **To shorten a transcript, make a new one**: `new Transcript(transcript.turns.slice(4))`. Cut at a user turn: a result without its call is an error.
- **Check every argument yourself**, also with strict mode. When `check` returns problems, do not run the tool, and send them back as a result with `isError`. An optional property may arrive as `null`, which means left out.
- **A stream that just ends is no answer.** Without the final event of the provider the adapter throws `interrupted`, or `cut_tool_call` when a call was open. Never run such a call, and do not store the answer.
- **Call `commit` before the first output is shown and before a tool runs** inside `withRetry`. After it nothing starts again.
- **Switch off all other retries**, such as those of an SDK or a queue. Two layers with three tries each make nine calls.
- **Drop nothing in silence.** A setting or an event that an adapter does not know is an error or a warning.
- **Keep `raw` as private as the talk itself**, and write neither prompts nor answers into logs.

## What the schemas may contain

The types `string`, `number`, `integer`, `boolean`, `array`, `object` and `null`, a type together with `null`, `enum` for texts and numbers, `anyOf` below the root, `description`, and these limits: `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum`, `minLength`, `maxLength`, `pattern`, `minItems`, `maxItems`. `title` and `$schema` are taken out. Everything else is an error with its path, for example `$ref`, `oneOf` or `format`: write references out, and use `anyOf` or a `pattern`. An object takes no keys beyond its `properties`.

`removed` lists what the sent schema lacks. The limits stand in its descriptions, so the model still reads them.
