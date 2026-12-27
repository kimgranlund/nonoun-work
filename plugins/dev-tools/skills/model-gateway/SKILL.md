---
name: model-gateway
description: "Run one agent on several model providers with a core to copy. Use for \"add Gemini beside Claude\", \"our gateway loses tool calls\". NOT for a single call to one provider or choosing a model."
---

# model-gateway

A small TypeScript core to copy into a project that talks to more than one model provider. It uses `fetch` and web streams and no package.

## First: do you need it?

**You need no gateway when** the project uses one provider and has no plan for a second. Its official SDK, or one plain function around `fetch`, is less work. These parts are still worth copying one by one: the transcript, the catalog, the error kinds and the tests.

**A ready-made one is better when** many teams or about ten providers share it. Every provider changes something every few weeks, and with your own core nobody else repairs that.

**Nothing here was tried live.** The tests use fake servers and answers written from the documentation. Each adapter names the official pages it was written from and the day they were read. Read them again before you build, because they change within weeks, and make a few cheap calls before you trust it: `kit/doctor.ts` does that. Ask the user before any call that costs money.

## What is in it

| File | What it does |
|---|---|
| `core/events.ts` | reads server-sent events from a response |
| `core/schema.ts` | turns a full tool schema into one that strict mode should accept at OpenAI, Anthropic and Google, and checks the arguments against the full one |
| `core/transcript.ts` | keeps each answer in a neutral form and exactly as it came, and builds the messages for the next request |
| `core/errors.ts` | the list of error kinds, and for each one: same model again, other model, or stop |
| `core/retry.ts` | the only place that tries again or changes the model |
| `core/catalog.ts` | which model does which job, what it can do, and the name of its key variable |
| `adapters/` | three examples, for OpenAI Responses, Anthropic Messages and Google Interactions. Each turns a request into the format of its provider, and the stream into neutral events. `shared.ts` holds what they have in common |
| `call.ts` | the only place that uses the network: sends one request, watches for silence, and returns a complete answer or an error of a known kind |
| `kit/` | checks for any gateway, a fake server, and a doctor for the real setup |

In `core/`, `schema.ts`, `events.ts`, `transcript.ts` and `errors.ts` stand alone. `retry.ts` and `catalog.ts` need `errors.ts`.

## Copy it

1. Copy `core/`, `adapters/`, `call.ts`, `kit/` and `tests/` side by side into the project. Delete the adapters you do not use, in `call.ts` too, and what the tests say about them. From then on it is the project's code.
2. Run the tests there, with Node 22.18 or newer: `node --test "tests/*.test.ts"`. Node runs the TypeScript files as they are. If the nearest `package.json` says `"type": "commonjs"`, Node refuses them: put a `package.json` with `{"type": "module"}` beside the folders.
3. In `tsconfig.json`, allow the imports that end in `.ts`: `allowImportingTsExtensions` with `noEmit`, or `rewriteRelativeImportExtensions` when `tsc` writes the files.

For a browser, an edge function or a plain JavaScript project, strip the types once. `core/`, `adapters/` and `call.ts` use nothing from Node. A bundler does it, or the project's own TypeScript (tried with 5.9, for the core only):

```sh
node node_modules/typescript/bin/tsc core/*.ts --outDir web --target es2023 --module esnext --strict --rewriteRelativeImportExtensions
```

Never put a provider key into code that runs in a browser. Send those calls through your own server.

## One turn with it

`kit/ours.ts` shows the whole loop with tools. This is one turn:

```ts
import { callProvider, targetOf } from './call.ts';
import { keyFor, openCatalog } from './core/catalog.ts';
import { withRetry } from './core/retry.ts';
import { prepareSchema } from './core/schema.ts';
import { Transcript } from './core/transcript.ts';

const { main } = openCatalog({
  models: {
    'big-1': {
      adapter: 'anthropic-messages', address: 'https://red.example', keyVar: 'RED_KEY',
      abilities: { thinking: ['low', 'high'], maxOutput: { min: 1, max: 64_000 } },
    },
  },
  roles: { main: { models: ['big-1'], settings: { thinking: 'low', maxOutput: 8_000 } } },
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
  const { parts, raw } = await callProvider({
    model, key: keyFor(model, process.env), settings: main.settings, prompt, tools, messages: request.messages, signal,
    onEvent(event) {
      if (event.type !== 'text') return;
      commit();
      process.stdout.write(event.delta);
    },
  });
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

## Write or change an adapter

Read the official pages first, and write their addresses and the day into the head of the file. Where a page and the code disagree, the page wins. An adapter makes no call, retries nothing and reads no settings. Then write its answers into `kit/recorded/<format>/`, with made-up content, add it to `adapters` in `call.ts` and its history to `kit/wire.ts`, and run the kit.

Usage always has five numbers: input without the cache, cache read, cache write, output, and reasoning as a part of the output. The providers count differently. OpenAI's input contains the cache, Anthropic's does not, and Google's output leaves out the thinking. `cacheWrite` is `null` where the provider does not say it.

## Check a gateway with the kit

```sh
node kit/run.ts                          # this gateway
node kit/run.ts kit/example/connect.ts   # one that is not ours, with faults left in
```

The kit calls no provider. It plants the situations in which gateways fail: a stream without its end, an error status, a redirect, a cut tool call, a change of provider and more. For your own gateway write one small file like `kit/example/connect.ts`, and add the way its history looks to `kit/wire.ts` if it speaks another format. The kit checks streamed answers only. The example ends with four red checks on purpose.

## Check the real setup with the doctor

Put the catalog, the hosts that may get data and keys, and the prices you read yourself into a file:

```json
{
  "catalog": {
    "models": { "big-1": { "adapter": "anthropic-messages", "address": "https://red.example", "keyVar": "RED_KEY", "abilities": { "thinking": ["low"] } } },
    "roles": { "main": { "models": ["big-1"], "settings": { "thinking": "low" } } }
  },
  "allowedHosts": ["red.example"],
  "prices": { "readOn": "2026-12-27", "models": { "big-1": { "input": 4, "output": 20 } } }
}
```

`node kit/doctor.ts setup.json` checks keys and addresses, says what a live run costs at most, and calls nobody. With `--live` it asks the provider for each model and makes three small paid calls: a text, a tool call and a schema. Ask the user before you add `--live`. It lists what it did not check.

## What the schemas may contain

The types `string`, `number`, `integer`, `boolean`, `array`, `object` and `null`, a type together with `null`, `enum` for texts and numbers, `anyOf` below the root, `description`, and these limits: `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum`, `minLength`, `maxLength`, `pattern`, `minItems`, `maxItems`. `title` and `$schema` are taken out. Everything else is an error with its path, for example `$ref`, `oneOf` or `format`: write references out, and use `anyOf` or a `pattern`. An object takes no keys beyond its `properties`.

`removed` lists what the sent schema lacks. The limits stand in its descriptions, so the model still reads them.
