---
name: model-gateway
description: "Run one agent on several model providers with a core to copy. Use for \"add Gemini beside Claude\", \"our gateway loses tool calls\". NOT for a single call to one provider or choosing a model."
---

# model-gateway

Plan, build or review a project's own gateway to model providers. There is a small TypeScript core to copy, a test kit for any gateway, and a guide. It uses `fetch` and web streams and no package.

## First: do you need a gateway?

| Your case | What to do |
|---|---|
| One provider, and no plan for a second | **No gateway.** The official SDK, or one plain function around `fetch`, is less work. Take the four parts below, and leave the neutral form out |
| Two or three providers and a handful of models | Build your own: [the build order](#the-build-order) |
| A gateway that loses tool calls, shows empty answers or fails after a change of model | [The audit](references/audit.md) first, then repair what it finds |
| Many teams or about ten providers, or nobody who reads the pages again every few weeks | A ready-made one: [alternatives](references/alternatives.md) |

**With one provider, four parts are still worth it.** Keep the messages in the provider's own format. You need neither `core/transcript.ts` nor `adapters/` nor `call.ts`.

1. **Transcript:** the rules, for your own list of messages. Send each answer back exactly as it came, never edit what was sent, and drop all old reasoning after a change: [transcript](references/transcript.md).
2. **Catalog:** `core/catalog.ts` with `core/errors.ts`.
3. **Errors:** `core/errors.ts`, and `core/retry.ts` if nothing else tries again.
4. **Test kit:** `checks.ts`, `fake-server.ts`, `wire.ts` and `run.ts` from `kit/`, the folder of your format in `kit/recorded/`, and one file like `kit/example/connect.ts`. That example is this case: one provider, its own format. `checks.ts` needs `core/errors.ts`, and takes a type from `core/schema.ts`, which matters only to a type checker.

## Read the official page first

**Before you plan or write anything for a provider, read its official pages again.** They change within weeks. These pages give the addresses, the facts and the limits, with the day they were read: [OpenAI](references/openai-responses.md), [Anthropic](references/anthropic-messages.md), [Google](references/google-interactions.md). Where they and the official page disagree, the official page wins, for the code too.

**Nothing here was tried live**: [what that leaves open](references/not-tried.md). Make a few cheap calls before you trust it. Ask the user before any call that costs money.

## The build order

One step after another. A step is done when its test is green in your project. "Kit" is a check that `node kit/run.ts <your file>` prints, "test" is a name in `tests/`.

| Step | Done when | Read |
|---|---|---|
| 1. One adapter with a tool loop | kit: "each result belongs to its call", "broken arguments do not run", "a stream without its end is a failure" | [streaming](references/streaming.md), [tools](references/tools.md), [setup](references/setup.md) |
| 2. Transcript | kit: "the signature comes back". Test: "the same origin gets the same bytes back" | [transcript](references/transcript.md) |
| 3. Second adapter | the kit's checks of steps 1 and 2 for the new format, and "a key goes only to its own provider" | the provider's page |
| 4. Change between user turns | kit: "a talk goes on at every other provider". Test: "a change of the prompt, the tools or the history leaves out the reasoning of all kept answers" | [when to change](references/transcript.md#when-to-change-the-model) |
| 5. Errors | kit: "the status is checked", "an error inside the stream is a failure", "a token limit inside a call is a failure" | [errors](references/errors.md) |
| 6. Fallback | kit: "a tool runs once, also after a retry". Tests: "goes to the next model when the same one keeps failing, without a wait", "starts nothing again after output was shown" | [fallback](references/errors.md#fallback) |
| 7. Usage | kit: "the cache is counted once". Test: "the three ways to count give the same five numbers" | [cost](references/cost.md) |

At the end every check of the kit is green, and [safety](references/safety.md) and the rows of the [audit](references/audit.md) that the kit cannot try are read once against your code. Then the [doctor](references/setup.md#check-the-real-setup-with-the-doctor) looks at the real setup, and the model is accepted [on your own recorded tasks](references/setup.md#a-new-default-model).

Does a page talk to it? Then also build [what happens when the service disappears](references/streaming.md#when-the-service-disappears-after-the-page-looked-ready).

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
| `references/` | the guide: one page per topic and per provider, the audit, the alternatives and what was never tried |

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

The short list. The reasons and the rest stand in the topic pages.

- **Send the exact answer back to the model that wrote it.** `raw` is text for this reason. Put it into the request body as it is, without reading and writing it as JSON.
- **Change the model between two user turns**, not inside a tool loop. Give `withRetry` all models of a role only for the first request of a turn.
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

Usage always has five numbers: input without the cache, cache read, cache write, output, and reasoning as a part of the output. The providers count differently, as the section on the cache says on each provider page. `cacheWrite` is `null` where the provider does not say it.

## Check a gateway with the kit

```sh
node kit/run.ts                          # this gateway
node kit/run.ts kit/example/connect.ts   # one that is not ours, with faults left in
```

The kit calls no provider. It plants the situations in which gateways fail: a stream without its end, an error status, a redirect, a cut tool call, a change of provider and more. For your own gateway write one small file like `kit/example/connect.ts`, and add the way its history looks to `kit/wire.ts` if it speaks another format. The kit checks streamed answers only. The example ends with four red checks on purpose.

The kit knows 14 rules. [The audit](references/audit.md) has the others too, and says how bad a miss is.
