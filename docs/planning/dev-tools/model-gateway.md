---
status: accepted
owner: maintainer
---
# model-gateway: one agent, several model providers

Research of 2026-12-26 for a new skill, working name `model-gateway`. The skill teaches a project to build its own gateway without dependencies. Ready-made gateways are listed as alternatives. Four projects answered [#715](https://github.com/kimgranlund/nonoun-work/issues/715) on 2026-12-26, and the maintainer decided the same evening to build: [What the answers changed](#what-the-answers-changed).

The answer in short: the hard part is not the request format, it is **what one provider hands you that no other provider can read**. Keep every model answer twice, once in a neutral form and once exactly as it came. Send the exact form back to the model that wrote it, and the neutral form to any other. Change the model between turns, not inside a tool loop.

Contents: [Evidence](#evidence) · [Where the providers differ](#where-the-providers-differ) · [Design](#design) · [Setup](#setup) · [Tools and schemas](#tools-and-schemas) · [Transcript](#transcript) · [Streaming](#streaming) · [Errors, retry and fallback](#errors-retry-and-fallback) · [Cost and caching](#cost-and-caching) · [Safety](#safety) · [Tests](#tests) · [What no dependencies costs](#what-no-dependencies-costs) · [Alternatives](#alternatives) · [Proposed skill](#proposed-skill) · [What the answers changed](#what-the-answers-changed) · [Not known](#not-known) · [Sources](#sources)

## Evidence

- **Read**: a provider's own page says it. Read on 2026-12-26 by reading agents, long pages partly as a summary. The OpenAI event names were looked up in the reference file itself. The facts for the three adapters were read again on 2026-12-27 in the pages themselves (T-1348), and corrected here where the page said something else.
- **Derived**: our conclusion from several pages.
- **Advice**: practice we recommend. No source proves it.

No live call was made. Every provider fact must be read again when somebody builds, because these pages change within weeks.

## Where the providers differ

All facts in this table are read.

| | OpenAI, Responses | Anthropic, Messages | Google, Interactions | Google, generateContent |
|---|---|---|---|---|
| Endpoint | `POST /v1/responses` | `POST /v1/messages` | `POST /v1beta/interactions` | `POST /v1beta/models/{model}:generateContent` |
| Key header | `Authorization: Bearer` | `x-api-key` and `anthropic-version` | `x-goog-api-key` | `x-goog-api-key` |
| History | a flat list of items | messages with content blocks | steps | contents with parts |
| Tool call and result | `function_call`, `function_call_output`, joined by `call_id` (at most 64 characters) | `tool_use`, `tool_result`; all results in the next user message, before any text | `function_call`, `function_result`, joined by `call_id` | `functionCall`, `functionResponse`; all calls first, then all results |
| Tool arguments arrive as | a JSON string | an object; string pieces in a stream | an object; string pieces in a stream | an object |
| Hidden state to send back | reasoning items with `encrypted_content` | `thinking` blocks with `signature` | `thought` steps with a signature, when not stored | `thoughtSignature` on the part it came with |
| When it is missing or changed | an altered item is an error; when the history ahead of it changed, models from GPT-6.2 on drop it without an error | an altered block is a 400 | the page says to resend every thought unchanged; what happens otherwise is not read | 400 when the first call of the current turn has none (Gemini 3 and 4) |
| Another model gets it | left out, usable only within a model family | dropped, no error, not billed | send it anyway, "the backend manages compatibility" | dropped (said for Vertex AI) |
| Stored at the provider | yes, unless `store: false` | no setting read | yes, unless `store: false` | no setting read |
| Refusal | a content part `refusal`; the status can still be `completed` | `stop_reason: refusal` | status and error codes | a finish reason, or no candidate at all |
| Prompt cache | on by default, from 1,024 tokens | marked by the caller, from 512 to 4,096 tokens by model | on by default, from 4,096 tokens (Gemini 3 and 4) | the same, and explicit caches for older models |
| `temperature` and its relatives | per model | 400 from API version 2026-10-21 | ignored by newer models; `top_k` is a 400 | not read |

Google calls Interactions the recommended API since June 2026 and generateContent legacy but fully supported.

**The OpenAI format is no common language.** Anthropic calls its compatible endpoint not "a long-term or production-ready solution for most use cases": no prompt cache, no thinking, and `strict` is ignored without a word. Google's is in beta. OpenAI's own newer models need Responses for tool calls. Ollama and vLLM support a part of it each. So a compatible endpoint is one more adapter with its own list of gaps, not the base of the gateway.

## Design

```text
agent loop, tools, prompts          knows roles such as "main", never a provider
        |
gateway: catalog, checks, retry, fallback, usage, events
        |
adapter per wire format: build request, read stream, name errors
        |
fetch
```

- **One adapter per wire format, not per company.** Vertex AI is the Google format with another address and another key. Local servers are the OpenAI Chat format with a list of gaps.
- **An adapter is pure.** It turns a neutral request into a wire request, and wire events into neutral events. It makes no network call, retries nothing and reads no settings, so it can be tested from files.
- **The loop belongs to the app.** The gateway answers one model turn. It does not run tools.
- **Start as a module inside the app.** A separate server pays off when several apps share keys, budgets or logs, and it adds a hop, an outage and a place where all prompts pass.
- **Nothing is dropped in silence.** A setting the model does not know is an error or a warning in the result. LiteLLM raises an error by default. OpenRouter ignores unknown settings unless the caller sets `require_parameters`. The AI SDK reports warnings. The first is the safest default.
- **A way through for the rest.** `options.anthropic`, `options.openai` and so on carry what only one provider has, and only that adapter reads them. The AI SDK does the same with `providerOptions`.

The interface, as a proposal:

```ts
type Part =
  | { type: 'text'; text: string }
  | { type: 'image'; mime: string; data: string }
  | { type: 'reasoning'; summary?: string }
  | { type: 'tool_call'; id: string; name: string; args: unknown }
  | { type: 'tool_result'; callId: string; content: string; isError?: boolean }
  | { type: 'refusal'; text?: string };

type Origin = { adapter: string; model: string; account: string };

type Turn =
  | { role: 'user' | 'tool'; parts: Part[] }
  | { role: 'assistant'; parts: Part[]; origin: Origin; raw: unknown };  // raw: exactly what came

type Event =
  | { type: 'start'; model: string; requestId?: string; warnings: string[] }
  | { type: 'text' | 'reasoning'; index: number; delta: string }
  | { type: 'tool_call_start'; index: number; id: string; name: string }
  | { type: 'tool_call_args'; index: number; delta: string }
  | { type: 'finish'; stop: Stop; rawStop: string; usage: Usage; turn: Turn }
  | { type: 'error'; error: GatewayError; partial: Part[] };

type Stop = 'end' | 'tool_calls' | 'length' | 'refusal' | 'paused' | 'interrupted';
```

`paused` is needed only with tools that run at the provider: Anthropic's `pause_turn` and Google's `requires_continuation` ask the client to go on. The three adapters offer no such tools and treat both as an answer that is not complete.

Built smaller than this sketch (T-1348): an adapter throws its error instead of sending an event, the parts come whole with `finish`, and usage is an event of its own, so that a failed answer still says what it cost. `adapters/shared.ts` in the skill has the types.

## Setup

- **Roles, not model names, in the code.** `main`, `fast`, `judge`. One file maps each role to a model.
- **A catalog as data**, one entry per model that the project uses: adapter, address, model id, context and output size, what it can do (tools, parallel calls, structured output, images, thinking levels), price with the date it was read, and what data may go there. An unknown model is refused, not guessed.
- **Do not fill the catalog from the model list alone.** Anthropic's list returns limits and capabilities. Google's returns limits. OpenAI's returns neither. Use the lists to notice a model that disappeared.
- **Thinking as a level** (`off`, `low`, `medium`, `high`, `max`), translated per model. A level that a model lacks is an error at start, not at the first call. Some models cannot switch thinking off.
- **Keys come from the environment or a secret store.** The catalog holds the name of the variable, never the key.
- **A `doctor` command** checks each configured role: key present, address allowed, model known, one free or tiny call, one tool call, one schema. It says what it did not check.
- **Pin versions.** Send `anthropic-version`, and write down the date of the reading for each adapter.
- **A second model is a second product.** The same prompt behaves differently. Keep prompts per model family as small additions to one shared text, and run the project's evaluation before a model gets a role.

## Tools and schemas

Write each tool once, with a schema that all three accept in strict mode. Derived from the three subsets, checked by nobody with a live call yet:

| Rule | Because |
|---|---|
| The root is an object | OpenAI allows no `anyOf` at the root |
| `additionalProperties: false` on every object | OpenAI and Anthropic demand it |
| Every property is in `required` | OpenAI demands it |
| Optional means `"type": ["string", "null"]`. With `enum` or a nested object use `anyOf` with a `{"type": "null"}` branch and no `type` beside it | the type list stands in all three documentations; Anthropic refuses `nullable` and an `anyOf` beside `type`, Google does not apply that one |
| No `oneOf`, `allOf`, `not`, `if` | refused by one, ignored by another |
| No limits on numbers, lengths or counts in the sent schema | Anthropic refuses `minimum`; Google strips `maxLength` |
| No recursion, references written out | Anthropic refuses recursion |
| No free keys: a list of `{key, value}` instead of a map | a map has no keys that strict mode can fill |
| Tool names short, letters, digits and `_` | advice; it fits the limits found on 2026-12-27, which stand on the provider pages of the skill |

- **The project keeps the full schema**, with limits. The gateway sends the reduced one, puts the lost limits into the description, and **checks every argument itself against the full one**. Strict mode does not replace that check: an answer can be cut off, refused or, at Anthropic, fail with `schema_enforcement_failed`.
- A wrong argument goes back to the model as an error result, so that it can repair the call. A cut-off call is never run.
- Strict mode is switched on where the catalog says so. A gateway vendor sent one strict schema to 244 models: 93 % passed by one endpoint and 80 % by another. The numbers are the vendor's own, but the spread shows that "supports JSON Schema" is no yes or no.
- **Tools of the provider** (its web search, its code runner) do not move to another provider. Treat them as an option of one model, or offer an own tool instead.
- MCP describes tools, not models. It is a good source for tool definitions, and its schemas need the same reduction.
- Order the tools the same way each time. A changed tool list empties the prompt cache.

## Transcript

This is the part that goes wrong. Two rules carry it.

**1. Same origin: send `raw` back, unchanged.** All three providers ask for this in a tool loop. "Same" means the same adapter, model and account. OpenAI ties reasoning to a model family and an organisation, and Anthropic ties some blocks to the account.

**2. Other origin: build from the neutral parts.**

- Leave reasoning out. No other provider can read it, and a summary sent as plain text would look like something the assistant said.
- Give tool calls new ids in the form of the target, and use the same new id for the result. OpenAI allows 64 characters.
- Every call needs its result, in the order the target wants. Add an error result for a call that never ran.
- Never write to the stored transcript while doing so. Append only: a changed beginning makes Anthropic refuse the thinking blocks after it, and it empties every cache.

**The cheapest way to mix providers is a sub-agent with its own transcript.** It gets a task as text and returns a result as text, so nothing has to be converted.

**Where to switch.** Between two user turns. Google's check looks only at the current turn, so finished tool calls of another model do no harm there. Inside a tool loop the first call has no signature that Gemini accepts. Google names a dummy value for this and strongly discourages it. When a provider fails in the middle of a loop, retry there. If it stays down, start the turn again with another model, and hand it the results of the tools that already ran as text. Do not run a tool twice.

**State stays with the app.** Send `store: false` where it exists and keep the transcript yourself. Otherwise a conversation cannot move, and a copy stays at the provider: 30 days at OpenAI, 55 days at Google on paid plans.

## Streaming

A parser for server-sent events is short, and the standard names what hand-written ones miss:

- A line ends with CR LF, LF or CR alone, and a network chunk can end between CR and LF, or inside a UTF-8 character.
- Several `data:` lines form one event, joined by a line feed. Only one space after the colon is removed.
- A line that starts with a colon is a comment. Anthropic sends `ping` events in long pauses, so a silence limit must be longer than their distance.
- An event that is not finished at the end of the stream is thrown away.

Rules on top:

- **An answer is complete only when the final event came**: `response.completed`, `message_stop`, `interaction.completed`. A stream that just ends is `interrupted`, never a success.
- **An error can follow a status of 200.** OpenAI, Anthropic and Google (Interactions) all send an `error` event inside the stream.
- Arguments arrive in pieces. Read them as JSON once, when the call is complete. A partial reading is for the display only.
- An unknown event is skipped and counted. Anthropic promises that new ones will come.
- Stopping must reach the network call, keep the partial text and record the usage so far.
- Do not buffer. A proxy between that collects the answer removes the point of streaming.

## Errors, retry and fallback

The adapter turns each error into one of these. The rest of the gateway sees only this list.

| Kind | Examples | Same model again | Other model |
|---|---|---|---|
| `rate_limit` | 429 with a wait time | yes, after the time given | yes, if the wait is long |
| `overloaded` | 503, Anthropic 529 | yes, growing waits with chance | yes |
| `network`, `timeout` | connection lost | yes, but the first call may have run and been billed | yes |
| `quota` | budget used up; also a 429 | no | only if the project allows it |
| `auth`, `permission` | 401, 403 | no | no, tell a person |
| `bad_request` | 400 | no | no, this is a bug of ours |
| `too_long` | context size | no | a model with more room, or shorten |
| `refusal` | arrives as a success | no | only by a written rule |
| `bad_output` | cut off, broken schema | once, with more room | yes |

- **One place retries.** Two layers with three tries each make nine calls. The OpenAI Agents SDK and Pydantic AI both advise switching one of them off.
- Obey `retry-after` and `x-should-retry`. Set a limit for tries and a deadline for the whole call.
- **Nothing restarts after output was shown or a tool ran.** LiteLLM says that a fallback cannot be assumed to do this unseen.
- The answer names the model that really wrote it. A fallback that nobody sees looks like a quality problem.
- A model that failed several times rests for a moment, and one test call decides whether it returns.
- A fallback keeps the data rule, the needed abilities and the budget. If no model fits, it fails. That is better than sending private text to a place nobody chose.

## Cost and caching

- **Usage is counted differently.** Anthropic's `input_tokens` leaves out what came from the cache, OpenAI's number contains it, reads and writes both. Google's `total_input_tokens` contains the reads, its `total_output_tokens` leaves out the thinking (`total_thought_tokens`), and no field says what was written to the cache. Store five numbers, the cache write as unknown where nobody says it: input without cache, cache read, cache write, output, and reasoning as a part of output. Keep the provider's own object beside them.
- Cost is computed from the catalog price of that day and marked as an estimate, unless the provider reports a sum.
- Failed and refused tries cost too. Count them.
- A budget is checked before the call with the largest possible output, and corrected after it. Checked only afterwards, parallel calls pass the limit together. LiteLLM states this for its fallbacks.
- **Cache:** put what never changes first (tools, then instructions, then history), and dates or ids last. Caches match from the beginning. At Anthropic the adapter sets the marks. A change of model starts with an empty cache, so a cheap model for single turns inside a long talk can cost more than it saves.
- For records use the names of OpenTelemetry for generative AI (`gen_ai.provider.name`, `gen_ai.request.model`, `gen_ai.response.model`, `gen_ai.usage.*`). They are still in development, so keep them in one file.

## Safety

- **Prompts and answers are not logged by default.** OpenTelemetry has the same rule. Log ids, sizes, times, kinds of error.
- A key goes only to the address it belongs to. Addresses come from the catalog, never from a user or a model, and a redirect to another host is refused.
- Keys, authorization headers and signatures are removed from errors before anybody sees them.
- `raw` can contain private text. It has the protection and the lifetime of the transcript.
- A tool result is text from outside, whichever model reads it. Changing the model does not change what a tool may do.
- As a server, the gateway needs its own login, a limit per user, and a list of allowed models. An open proxy to paid models is found quickly.

## Tests

- **Recorded answers as files**, per adapter: text, one call, two parallel calls, thinking with a call, refusal, cut off, error before and inside the stream, unknown event. Fake values, no real content.
- **Each stream file is cut at every byte.** The result must be the same for each cut. This finds almost all parser mistakes.
- **A fake server** on the local machine that waits, breaks off, answers 429 and 529, and sends rubbish.
- **Every pair of adapters**, both ways: a transcript with a tool loop from A goes to B. Check pairs, ids, order and that no signature of A arrives at B.
- **Same origin gives the same bytes** back.
- **Planted faults** must turn the tests red: drop a signature, swap two results, count the cache twice, treat a stream without an end as success.
- **A small live run by hand**, with a price limit and never in a normal test run. Only this proves that the provider accepts what we build. The authors of LLM-Rosetta warn of the circle: tests written together with the converter share its mistakes. Their own check between providers has 10 cases.

## What no dependencies costs

| Works with the standard library | Costs extra |
|---|---|
| HTTP, streams, JSON, stopping a call: `fetch` in Node, Deno, Bun, Workers | **Vertex AI**: short-lived tokens. Node can sign for a service account; Python's standard library has no RSA |
| Event parser, about 60 lines | **Bedrock**: requests must be signed, and it streams in its own format (from memory, not read) |
| Checker for exactly our schema subset, about 100 lines | Full JSON Schema: do not write that |
| Waits, limits, a resting model | Counting tokens before a call: ask the provider or estimate roughly |

The line counts are estimates. The real price is upkeep: each provider changes something every few weeks, and nobody else repairs it. That is worth it for two or three providers and a handful of models. With ten providers it is not.

## Alternatives

| | What it is | Choose it when |
|---|---|---|
| Official SDKs, one per provider | typed clients with retries | one provider, or fast use of new features |
| [AI SDK](https://ai-sdk.dev) | TypeScript library with a published adapter format | a web app that also wants its UI parts |
| [LiteLLM](https://docs.litellm.ai) | Python library and server with keys, budgets and fallbacks | many teams, many providers |
| [Portkey gateway](https://github.com/Portkey-AI/gateway) | open source server, MIT according to its page | a server with rules and little own code |
| [OpenRouter](https://openrouter.ai/docs) | a hosted service with one bill | trying many models quickly |
| [pi-ai](https://github.com/earendil-works/pi/tree/main/packages/ai) | small library for agents, with changes of model in one talk | closest to our design; worth reading first |
| [Open Responses](https://www.openresponses.org) | an open specification based on OpenAI's Responses | a public interface for an own server |
| Pydantic AI, LangChain, Google ADK, OpenAI Agents SDK | agent frameworks with model layers | the framework is wanted anyway |

Our neutral form is not Open Responses: that specification does not say how reasoning or call ids move between providers, which is the part we need.

## Proposed skill

`dev-tools:model-gateway`, for "our agent should run on more than one provider", "add Gemini beside Claude", "our gateway loses tool calls". Not for a single call to one provider, for training, or for choosing a model.

1. **`SKILL.md`**: decide first whether a gateway is needed, then the build order: one adapter with a tool loop, transcript with `raw`, second adapter, switch between turns, errors, fallback, usage.
2. **References**: one per topic above, and one page per provider with its wire facts, the address of the official page and the date it was read. The skill tells the agent to read the official page again first.
3. **A small core to copy**, TypeScript without packages: event parser, schema reducer and checker, transcript, error list. Three example adapters show how one is built. A project writes or adapts its own, because they age fastest.
4. **The test kit**: recorded files, fake server, cut at every byte, pairs, planted faults. It runs against any gateway, also a bought one.
5. **An audit** for an existing gateway: the rules above as a list, with what was seen and what is missing.

Build order: the test kit and the core first, since they hold longest.

## What the answers changed

| | Project | Kind |
|---|---|---|
| A | TypeScript web app, chat with a bounded tool loop, one provider; two more are stubs | K3, K5 |
| B | browser app, tool loops of up to 20 calls, no streaming, one provider through its SDK | K3, half K5 |
| C | TypeScript library with own adapters for three providers; the live runs found were all with one | K1, K5 |
| D | browser editor in plain JavaScript, long tool loops, streaming, one provider over plain HTTP | K3, K5 |

C had read one earlier answer, and D three. We did not check their findings in their code. No project with a ready-made gateway (K2) or local models (K4) answered, and nobody has run two providers live. All four come from the same account.

**Decided on 2026-12-26:** several providers first, as proposed above, although three of four use one. The code to copy is TypeScript. No live calls during the build; the skill says what was never tried live. The issue stays open until 9 January 2027, and later answers become follow-ups.

What the skill takes from the answers:

| Finding | Rests on | Goes to |
|---|---|---|
| The test kit is the most wanted part | 4 of 4 | core of the build |
| Reasoning breaks when the history, the prompt or the tool list changes, with the same model too | B and D, seen; B measured 72 of 132 calls refused once | transcript: after such a change, drop the reasoning of all kept turns, not single blocks |
| Reasoning was dropped inside a tool loop | A and C, seen; no recorded failure from it | transcript, rule 1 |
| The status was not checked, or an error event was not passed on: the person saw an empty answer as a success | A and C, seen | planted faults |
| A stream that ended early counted as a normal end; cut tool arguments became an empty object and the call went out | C, tried with a fake; D stops this | error kinds, planted faults |
| The adapter dropped a setting without a word (a forced tool, an output limit) | A and C, seen | "nothing is dropped in silence", a planted fault |
| Abilities are combinations: thinking off only up to some effort, a forced tool only without thinking | A, seen; C has different rules for two models of one generation | the catalog holds rules, not only yes and no |
| The provider came from whichever key was set, and one provider's key could go to another | C, seen | routing by model, each adapter reads its own key |
| Client and proxy each built requests and drifted apart; the proxy lost the path that carries the model | C, seen | one builder; a proxy uses the same adapters |
| Retired model names stayed as defaults or in saved settings | A, C and D, seen | catalog check; a rule for saved choices |
| A key counted as good because it was not empty | A and C, seen | `doctor` calls the provider |
| A retry or repair round can run a tool twice; a failed turn has already changed something | A and D, seen | a failed turn says what it changed; nothing runs twice |
| Cost faults show no error: one missing cache mark cost about 60 % of a run | D, calculated | cache reads and writes in every result |
| Models send an object as a JSON string | A, B and C, seen | own check, a clear error back to the model |
| Limits on spending counted before the call, and no provider text in logs | B, seen | cost, safety |
| A new default model passed the format and behaved differently | D, seen | accept a model on the project's own recorded tasks |

Where they differ. The maintainer decided the language. The other two are working choices for the build and can change:

- **How long to keep the exact answer.** A and C keep only text between turns and miss nothing they know of. B and D send it back over the whole talk. Chosen: it must return inside a tool loop; across turns it is a choice, and the page says what each costs.
- **Language.** A and C ask for TypeScript, B and D for plain JavaScript. Decided by the maintainer: TypeScript. It is written so that Node 22.18 and newer run it without a build step (only types that can be removed, no enums or namespaces), so a plain JavaScript project can use it there or strip the types once.
- **Neutral form with one provider.** Three of four do not need it. The guide says so at the start and sends them to the transcript, catalog, errors and test kit.

Tickets, one after another: T-1347, the core with its tests; T-1348, three example adapters with the fake server, the pairs and the planted faults; T-1349, the guide with provider pages and an audit. All three are built (2026-12-27). The skill has its own list of what was never tried live.

## Not known

- Whether all three accept the common schema, and whether a changed-over transcript really works. Both need a few live calls, which cost little money and the maintainer's yes.
- How Gemini Interactions treats a history that another provider wrote. The page covers only a change between Google's own models.
- Whether leaving out the thoughts of another Gemini model does harm. Google asks to resend them. The transcript of the core sends exact answers only to the model that wrote them, so it leaves them out.
- Limits for tool names and tool counts, in part. Found on 2026-12-27: Anthropic takes names up to 128 characters and 256 strict tools in a request. OpenAI names no hard number of tools and no limit where a tool is defined, and Google names neither.
- What it costs that the transcript leaves out the reasoning of another model of the same provider. Anthropic asks to keep sending it, as Google does.
- How well a prompt survives the change of model. That is a question for evaluation, not for the gateway.
- Whether the pages on Bedrock and Vertex AI hold more surprises. They were read only in part.

## Sources

OpenAI: [reasoning](https://developers.openai.com/api/docs/guides/reasoning), [function calling](https://developers.openai.com/api/docs/guides/function-calling), [structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs), [Responses and Chat Completions](https://developers.openai.com/api/docs/guides/migrate-to-responses), [prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching), [errors](https://developers.openai.com/api/docs/guides/error-codes), [streaming](https://developers.openai.com/api/docs/guides/streaming-responses), [state](https://developers.openai.com/api/docs/guides/conversation-state), [reference](https://developers.openai.com/api/reference/resources/responses/methods/create).

Anthropic: [tool results](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls), [preserved thinking](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking), [schema rules](https://platform.claude.com/docs/en/build-with-claude/structured-outputs/schema-rules), [stop reasons](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons), [prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching), [streaming](https://platform.claude.com/docs/en/build-with-claude/streaming), [errors](https://platform.claude.com/docs/en/api/errors), [versions](https://platform.claude.com/docs/en/api/versioning), [OpenAI compatibility](https://platform.claude.com/docs/en/api/openai-sdk), [gateway protocol of Claude Code](https://code.claude.com/docs/en/llm-gateway-protocol).

Google: [Interactions](https://aistudio.google.com/docs/interactions-overview), [thought signatures](https://aistudio.google.com/docs/thought-signatures?generate-content=true), [function calling](https://aistudio.google.com/docs/function-calling), [structured output](https://aistudio.google.com/docs/structured-output), [streaming](https://aistudio.google.com/docs/streaming.md), [caching](https://aistudio.google.com/docs/caching), [errors](https://aistudio.google.com/docs/api-errors), [OpenAI compatibility](https://aistudio.google.com/docs/openai), [Vertex AI thought signatures](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/thought-signatures).

Others: [AI SDK provider format](https://ai-sdk.dev/providers/community-providers/custom-providers), [LiteLLM reliability](https://docs.litellm.ai/docs/proxy/reliability), [LiteLLM parameters](https://docs.litellm.ai/docs/completion/drop_params), [OpenRouter routing](https://openrouter.ai/docs/guides/routing/provider-selection), [OpenAI Agents SDK models](https://openai.github.io/openai-agents-python/models/), [Pydantic AI models](https://pydantic.dev/docs/ai/models/overview/), [Ollama compatibility](https://docs.ollama.com/api/openai-compatibility), [vLLM tool calling](https://docs.vllm.ai/en/latest/features/tool_calling.html), [server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html), [OpenTelemetry for generative AI](https://github.com/open-telemetry/semantic-conventions-genai), [LLM-Rosetta](https://arxiv.org/html/2604.09360v1) (preprint), [structured output test](https://www.requesty.ai/blog/structured-outputs-across-llm-providers-the-compatibility-mess) (by a gateway vendor).
