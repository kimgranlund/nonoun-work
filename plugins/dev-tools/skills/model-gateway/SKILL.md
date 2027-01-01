---
name: model-gateway
description: "Run one agent on several model providers with a core to copy. Use for \"add Gemini beside Claude\", \"our gateway loses tool calls\". NOT for a single call to one provider or choosing a model."
---

# model-gateway

Plan, build or review a gateway with a TypeScript core to copy and a test kit for any gateway. It uses `fetch` and web streams, no packages.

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

Offline, [copy the files](#copy-it) and [run the shop](#try-two-providers-offline). For real providers, recheck the official pages linked here: [OpenAI](references/openai-responses.md), [Anthropic](references/anthropic-messages.md), [Google](references/google-interactions.md). The official page wins, even over code.

**Nothing here was tried live**: [what that leaves open](references/not-tried.md). Make a few cheap calls before you trust it. Ask the user before any call that costs money.

## The build order

Pass each step in order. "Kit" names a check from `node kit/run.ts`, "test" one in `tests/`.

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

1. Copy `SKILL.md`, `references/`, `core/`, `adapters/`, `call.ts`, `kit/` and `tests/` together. Run commands from that folder. Keep all adapters for the tests and the shop.
2. Run the tests there, with Node 22.18 or newer: `node --test "tests/*.test.ts"`. Node runs the TypeScript files as they are. If the nearest `package.json` says `"type": "commonjs"`, Node refuses them: put a `package.json` with `{"type": "module"}` beside the folders.
3. For `tsc`, allow `.ts` imports in `tsconfig.json`: `allowImportingTsExtensions` with `noEmit`, or `rewriteRelativeImportExtensions` when `tsc` writes the files.

For browsers, edge functions or plain JS, strip types. The core, adapters and `call.ts` need no Node APIs. Use a bundler or local TypeScript 5.9 (core only):

```sh
node node_modules/typescript/bin/tsc core/*.ts --outDir web --target es2023 --module esnext --strict --rewriteRelativeImportExtensions
```

Never put a provider key into code that runs in a browser. Send those calls through your own server.

## Try two providers offline

Save `shop.ts` beside `call.ts`. Run `node shop.ts`. Two local servers answer a raincoat shop. Expect `Rain in Oslo, 12 °C. [complete]` then `Rain in Oslo, [incomplete: interrupted]`. The second stream ends early. The `cut-off` recording reports a token limit.

```ts
import { callProvider, targetOf } from './call.ts';
import { GatewayError } from './core/errors.ts';
import { withRetry } from './core/retry.ts';
import { Transcript } from './core/transcript.ts';
import { recorded, startFakeServer } from './kit/fake-server.ts';

const transcript = new Transcript();
const prompt = 'Give the weather briefly.';
for (const adapter of ['openai-responses', 'anthropic-messages']) {
  const { body } = recorded(adapter, 'text');
  const delta = 'event: content_block_delta';
  const partial = body.slice(0, body.lastIndexOf(delta));
  const server = await startFakeServer([{ body: adapter === 'anthropic-messages' ? partial : body }]);
  try {
    const shop = { id: 'shop', adapter, address: server.address, abilities: {} };
    transcript.append({ role: 'user', parts: [{ type: 'text', text: 'Rain in Oslo?' }] });
    const answer = await withRetry([shop], async ({ model, signal, commit, last }) => {
      const target = targetOf(model);
      const { messages, before } = transcript.prepare({ prompt, tools: [] }, target,
        { withoutReasoning: last?.kind === 'history_changed' });
      const { parts, raw } = await callProvider({
        model, key: undefined, settings: { maxOutput: 200 }, prompt, tools: [], messages, signal,
        onEvent(event) {
          if (event.type !== 'text') return;
          commit();
          process.stdout.write(event.delta);
        },
      });
      return { parts, raw, origin: target.origin, before };
    }, { tries: 3, deadlineMs: 5000 });
    transcript.append({ role: 'assistant', ...answer });
    console.log(' [complete]');
  } catch (error) {
    if (!(error instanceof GatewayError)) throw error;
    console.log(`[incomplete: ${error.kind}]`);
  } finally {
    await server.close();
  }
}
```

For tools see `kit/ours.ts`. For a configured role use `openCatalog` and `keyFor(model, process.env)` on the server ([setup](references/setup.md)).

## Rules that keep it working

- **Send the exact answer back to the model that wrote it.** `raw` is text for this reason. Put it into the request body as it is, without reading and writing it as JSON.
- **Change the model between two user turns**, not inside a tool loop. Give `withRetry` all models of a role only for the first request of a turn.
- **Give each answer the `before` of its own request.** It is how the transcript notices that the history, the prompt or the tools changed. Then it leaves out the reasoning of all kept answers and says so in `reasoningLeftOut`.
- **To shorten a transcript, make a new one**: `new Transcript(transcript.turns.slice(4))`. Cut at a user turn: a result without its call is an error.
- **Check every argument yourself**, also with strict mode. When `check` returns problems, do not run the tool, and send them back as a result with `isError`. An optional property may arrive as `null`, which means left out.
- **A stream that just ends is no answer.** Keep any visible text marked incomplete. On clean EOF without the final event the adapter throws `interrupted`, or `cut_tool_call` when a call was open. Never run such a call, and do not store the answer.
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

The kit uses local servers to test interruptions, errors, redirects, cut tool calls and provider changes. For your own gateway write one small file like `kit/example/connect.ts`, and add the way its history looks to `kit/wire.ts` if it speaks another format. The kit checks streamed answers only. The example ends with four red checks on purpose.

The kit knows 14 rules. [The audit](references/audit.md) has the others too, and says how bad a miss is.
