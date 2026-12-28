# Audit of an existing gateway

A list of rules to hold against a gateway that is already there, your own or a bought one. Work through it in this order:

1. **Connect the kit.** Write one small file like [`kit/example/connect.ts`](../kit/example/connect.ts) and run `node kit/run.ts <file>`. It calls no provider. If the gateway speaks a format that [`kit/wire.ts`](../kit/wire.ts) cannot read, add a reader there, and recorded answers in `kit/recorded/`.
2. **Go through every row below.** "Kit" is the name of a check, exactly as the run prints it. Rows with "Recording" need the short script [at the end](#try-one-recording). Rows with "Read" cannot be tried with the kit: look at the code and say what you saw, with file and line.
3. **Report** each rule as holds, missing, or not checked with the reason. Put the high ones first. Change nothing until the user asks for it.

A green kit is not a finished audit: more than half of the rules are not in it.

**How bad a miss is:** *high* means a wrong answer counts as right, something runs twice or wrongly, or a key, private text or money can get out. *Medium* means worse answers, higher cost or a slow search for the cause. *Low* means extra work.

## Answers

| Rule | Look for | Try it | Miss |
|---|---|---|---|
| A1. Only the final event ends an answer | what the reader does when the stream just stops | Kit: "a stream without its end is a failure" | high |
| A2. An error inside the stream fails the turn | a wrapper that passes on only text and "done" | Kit: "an error inside the stream is a failure" | high |
| A3. An answer cut inside a call fails, and the call does not run | the word for the end, read before any tool runs | Kit: "a token limit inside a call is a failure" | high |
| A4. A cut text and a refusal are not finished answers | the same place, for answers without a call | Recording: `cut-off`, `refusal` | high |
| A5. The status is checked, and the developer gets the provider's words | a stream reader that starts without a look at the status | Kit: "the status is checked" | high |
| A6. Input that is not JSON never runs | a `catch` that returns `{}` | Kit: "broken arguments do not run" | high |
| A7. Every input is checked against the full schema before the tool runs | the way from the answer to the tool | Recording: `one-call`, with a schema that forbids "Oslo" | high |
| A8. An unknown event is reported and ends nothing | the last `else` of the reader | Recording: `unknown-event` | low |

## History

| Rule | Look for | Try it | Miss |
|---|---|---|---|
| H1. The exact answer goes back to its model inside a tool loop | reasoning that is shown and then dropped | Kit: "the signature comes back" | high |
| H2. Each result belongs to its call | results joined by name, or by the order they finish | Kit: "each result belongs to its call" | high |
| H3. After a change ahead of them, the reasoning of all kept answers goes | code that shortens the history; a date in the prompt; a tool list built anew | Read. [The rule](transcript.md#a-changed-prompt-or-tool-list-has-the-effect-of-a-changed-model) | medium |
| H4. A talk goes on at another provider without foreign ids or signatures | the place where the model can change | Kit: "a talk goes on at every other provider". Skipped with one format | high, if the model can change |
| H5. The model does not change inside a tool loop | a fallback list that is used for each request | Read. [The rule](transcript.md#when-to-change-the-model) | medium |

## Trying again

| Rule | Look for | Try it | Miss |
|---|---|---|---|
| R1. A tool runs once, also after a retry | a retry around the whole turn | Kit: "a tool runs once, also after a retry" | high |
| R2. One place tries again | retries in the SDK, a queue and a proxy at once | Read | medium |
| R3. Nothing starts again after output was shown | a retry that does not know what was shown | Read | medium |
| R4. A failed turn says what it already changed | what the history and the person get after an error | Read. [The rule](errors.md#what-a-failed-turn-already-changed) | high, if tools write |
| R5. No fallback that nobody chose | the list of models, and what decides about data and money | Read | high |
| R6. When the service disappears, "ready" goes, the text stays, nothing is sent again by itself | the page: when it asks for the status again | Read, and the test under [the rule](streaming.md#when-the-service-disappears-after-the-page-looked-ready) | medium |
| R7. A tool that throws gets an error result of its own, and the results of the others stay | tools that run together, and what happens to all when one fails | Recording: `two-calls`, [with a tool that throws](#a-tool-that-throws) | high, if tools write |

## Setup

| Rule | Look for | Try it | Miss |
|---|---|---|---|
| S1. A key goes only to its own provider | a provider picked by whichever key is set | Kit: "a key goes only to its own provider" | high |
| S2. A redirect is not followed | `fetch` without `redirect` | Kit: "a redirect is not followed" | high |
| S3. The path of a proxy stays | an address that is replaced, not joined | Kit: "the path of a proxy stays" | medium |
| S4. No setting is dropped in silence | an adapter that picks the settings it knows | Kit: "no setting is dropped in silence" | medium |
| S5. An unknown or retired model fails at start | model names outside the one list; saved choices | Read | medium |
| S6. The health check asks the provider | a check that the key is not empty | Read | low |
| S7. One builder makes the requests | a client and a proxy that both build | Read. [The rule](setup.md#one-builder-for-client-and-proxy) | medium |
| S8. What is live is compared with the repository | a page and a server deployed apart | Read. [The rule](setup.md#compare-what-is-live-with-what-is-in-the-repository) | medium |
| S9. A new default model was accepted on recorded tasks | the last change of the default, and what stands beside it | Read. [The rule](setup.md#a-new-default-model) | medium |

## Cost and safety

| Rule | Look for | Try it | Miss |
|---|---|---|---|
| C1. The cache is counted once | how the numbers of each provider become one kind | Kit: "the cache is counted once" | medium |
| C2. Cache reads and writes are shown for every call | the log or developer view | Read | medium |
| C3. Limits on spending are counted before the call | where the counter stands, and what happens when it does not answer | Read. [The rule](cost.md#count-limits-on-spending-before-the-call) | high, if strangers can use it |
| C4. Failed calls are counted too | usage that is read only from a finished answer | Read | medium |
| C5. No prompt, answer or provider text in logs | every line that logs an error | Read. [The rule](safety.md#logs) | high |
| C6. The key is taken out of error messages | what a 401 looks like for the person | Read | high |
| C7. A gateway that is a server has its own login, limits and list of models | the first lines of its handler | Read | high |

## Try one recording

For the rows with "Recording". Save it beside your connecting file. This one is for the example, `kit/example/try-one.ts`; for your gateway change the second import.

```ts
import { recorded, startFakeServer } from '../fake-server.ts';
import subject from './connect.ts';

const [format] = subject.formats;
const [name, schema = '{"type":"object","properties":{"city":{"type":"string"}},"required":["city"]}'] = process.argv.slice(2);
const server = await startFakeServer([recorded(format, name as 'text'), recorded(format, 'text')]);
const talk = subject.start({
  prompt: 'Answer briefly.',
  tools: [{ name: 'weather', description: 'The weather in a city now.', schema: JSON.parse(schema) }],
  async runTool(_name, args) { console.log('the tool ran with', args); return 'rain'; },
});
const place = { format, address: server.address, model: 'made-up-model', key: 'made-up-key' };
console.log(await talk.say('Oslo?', place).catch((error) => `failed: ${error?.message ?? error}`));
await server.close();
```

```sh
node kit/example/try-one.ts cut-off         # has to fail
node kit/example/try-one.ts refusal         # has to fail
node kit/example/try-one.ts unknown-event   # has to finish, with a warning
node kit/example/try-one.ts one-call '{"type":"object","properties":{"city":{"type":"string","minLength":10}},"required":["city"]}'   # the tool must not run
```

### A tool that throws

For R7. In the same script, put these in place of the `runTool` line and the line that prints the answer:

```ts
  async runTool(_name, { city }) { if (city === 'Bergen') throw new Error('broke'); return 'rain'; },
```

```ts
await talk.say('Both?', place).catch(() => talk.say('And now?', place));
console.log(server.seen[1].body);
```

Run it with `two-calls`. The printed request must hold two results: "rain" for Oslo, and an error for Bergen. A result for Oslo that says it did not run is the high miss: the model will ask for the same change again.

## The list, tried once

Tried on 2026-12-27 on [the example gateway of the kit](../kit/example/other-gateway.ts), which has one format, no page and no server. Its head names three faults that were left in on purpose. The kit said "9 of 13 checks hold", with one check skipped.

| Fault left in | Found by |
|---|---|
| it takes the end of a stream for the end of the answer | A1 and A2, red in the kit. A4, by recording: a cut text and a refusal both came back as finished |
| it looks at no status | A5, red in the kit |
| it passes over settings it does not know | S4, red in the kit |

The rest of the list found more, which the kit had not shown:

- A7 missing: `connect.ts` hands the input to the tool unchecked, and the tool ran with "Oslo" where 10 characters were asked for.
- A8 missing: the unknown event left no warning.
- R7 missing in one half: the result for Oslo stayed, but the call for Bergen got no result at all, and the turn failed.
- C4 missing: usage is read only from `response.completed`, so a cut answer reported none.
- Hold: A3, A6, H1, H2, R1, S1, S2, S3, C1 by the kit. R2, R3 and R5 by reading: it never tries again and knows one model. C5 by reading: it logs nothing.
- Not checked: H4, because there is one format. H3, H5, R4, R6, S5 to S9, C2, C3, C6 and C7, because the example has no app around it that could hold or break them.
