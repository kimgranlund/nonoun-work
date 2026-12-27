# Google, Interactions API

Read on **2026-12-27**, on the pages named in each row. Never tried live. **Read the official pages again before you build**: they change within weeks, and where they disagree with this page or with [the adapter](../adapters/google-interactions.ts), they win. The addresses give the page as text.

Start here: [reference](https://aistudio.google.com/api-reference/interactions-api) and [streaming](https://aistudio.google.com/docs/streaming). The head of the adapter lists every page it was written from.

## Wire facts

| What | Fact | Page |
|---|---|---|
| Which API | Interactions is the recommended one since June 2026. `generateContent` is legacy and fully supported, and has another format. There is no adapter for it here | [overview](https://aistudio.google.com/docs/interactions-overview) |
| Request | `POST /v1beta/interactions`, key in `x-goog-api-key` | [overview](https://aistudio.google.com/docs/interactions-overview) |
| History | a list `input` of steps: `user_input`, `thought`, `function_call`, `function_result`, `model_output` | [overview](https://aistudio.google.com/docs/interactions-overview) |
| Call and result | joined by `call_id`. `is_error` marks a failure | [reference](https://aistudio.google.com/api-reference/interactions-api) |
| Prompt and tools | hold for one request only. Send them every time | [overview](https://aistudio.google.com/docs/interactions-overview) |
| Hidden state | `thought` steps with a signature. Without storage "you MUST always resend all" of them, unchanged | [thinking](https://aistudio.google.com/docs/thinking) |
| Good end | `interaction.completed` with the status `completed` or `requires_action`. **The event has this name also for a bad end** | [streaming](https://aistudio.google.com/docs/streaming) |
| Other ends | the status `failed`, `cancelled`, `incomplete`, `requires_continuation` | [reference](https://aistudio.google.com/api-reference/interactions-api) |
| Errors in a stream | an event `error` with a code | [errors](https://aistudio.google.com/docs/api-errors) |
| Storage | on by default: 55 days on paid plans, 1 day on the free one. The adapter sends `store: false` | [overview](https://aistudio.google.com/docs/interactions-overview) |
| Model list | says the limits for input and output | [models](https://aistudio.google.com/api-reference/models) |

## When reasoning is lost

- After a change between Gemini models you should still send the old thoughts: "The backend manages compatibility." The core does not: [why](transcript.md#where-the-core-does-less-than-a-provider-allows). [Thinking](https://aistudio.google.com/docs/thinking)
- What happens when a thought is missing or altered is not on the pages we read. `missing_thought_signature` is in the list of codes, for an answer. [Errors](https://aistudio.google.com/docs/api-errors)
- How it treats a history that another provider wrote is not on the pages we read.

## Limits

| What | Limit | Page |
|---|---|---|
| Name of a tool | no number found. "Use underscores or camelCase" | [function calling](https://aistudio.google.com/docs/function-calling) |
| Schema | `minLength` and `maxLength` are ignored | [structured output](https://aistudio.google.com/docs/structured-output) |
| Output | `max_output_tokens` includes the thinking. When it runs out while thinking, the answer can be empty and still costs | [thinking](https://aistudio.google.com/docs/thinking) |

The adapter sends `tool_choice: validated`, which makes the arguments keep to the schema: [function calling](https://aistudio.google.com/docs/function-calling).

## Cache

- On by default, from 4,096 tokens on Gemini 3 and 4. There is no promise that an entry stays.
- **From 2027-01-12 on, a cache write on Gemini 4 models costs 1.25 times the input price**, and an entry then stays at least 5 minutes. A request can switch the writing off.
- `total_output_tokens` leaves out the thinking, which is `total_thought_tokens`: in the example on [streaming](https://aistudio.google.com/docs/streaming) the total is the sum of input, output and thoughts.
- `total_input_tokens` contains the cache reads. We found no number for writes, so `cacheWrite` is `null`. Look for one after that day.

The rest from [caching](https://aistudio.google.com/docs/caching).

## Errors

- A 429 is `rate_limit_exceeded` or `too_many_requests`, which pass, or `quota_exceeded`, the budget of the day.
- 402 `payment_required` means that the prepaid credit is used up.
- `safety`, `recitation`, `language`, `prohibited_content`, `spii`, `blocklist` and `content_blocked` mean that the answer was blocked. The adapter calls them `refusal`.

All from [errors](https://aistudio.google.com/docs/api-errors).
