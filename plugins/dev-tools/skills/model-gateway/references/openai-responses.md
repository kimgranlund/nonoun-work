# OpenAI, Responses API

Read on **2026-12-27** except where dated separately, on the pages named in each row. Never tried live. **Read the official pages again before you build**: they change within weeks, and where they disagree with this page or with [the adapter](../adapters/openai-responses.ts), they win. Adding `.md` to an address gives the page as text.

Start here: [reference](https://developers.openai.com/api/reference/resources/responses/methods/create) and [streaming events](https://developers.openai.com/api/reference/resources/responses/streaming-events). The head of the adapter lists every page it was written from.

## Wire facts

| What | Fact | Page |
|---|---|---|
| Request | `POST /v1/responses`, key in `Authorization: Bearer` | [reference](https://developers.openai.com/api/reference/resources/responses/methods/create) |
| History | a flat list `input` of items: messages, `reasoning`, `function_call`, `function_call_output` | [reference](https://developers.openai.com/api/reference/resources/responses/methods/create) |
| Call and result | joined by `call_id`. The arguments are a JSON text. A result has no field for a failure | [function calling](https://developers.openai.com/api/docs/guides/function-calling) |
| Prompt | from GPT-6.2 on, `instructions` go behind the history and are never cached. The adapter sends the prompt as the first `developer` message | [prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching) |
| Hidden state | `reasoning` items with `encrypted_content`. They come without asking when `store` is `false` | [reasoning](https://developers.openai.com/api/docs/guides/reasoning) |
| Good end | `response.completed`. `response.incomplete`, `response.failed` and `error` are the others, and a stream can also just stop | [streaming](https://developers.openai.com/api/docs/guides/streaming-responses) |
| Refusal | a content part `refusal`. The adapter looks for it also when the status is `completed` | [reference](https://developers.openai.com/api/reference/resources/responses/methods/create) |
| `phase` | an assistant message can carry it. Send it back, because answers can get worse without it. It is in `raw` | [reference](https://developers.openai.com/api/reference/resources/responses/methods/create) |
| Storage | `store` is on by default, for at least 30 days. The adapter sends `false` | [reference](https://developers.openai.com/api/reference/resources/responses/methods/create) |
| [Long tool lists](tools.md#long-tool-lists) | `tool_search` loads deferred functions on `gpt-5.4` and later. The adapter here sends plain lists only | [tool search](https://developers.openai.com/api/docs/guides/tools-tool-search), read 2026-12-30 |
| Model list | says whether a model exists and when it will be shut down. Nothing on limits or abilities | [models](https://developers.openai.com/api/reference/resources/models/methods/retrieve) |

## When reasoning is lost

The provider takes these items out without an error ([reasoning](https://developers.openai.com/api/docs/guides/reasoning)):

- after a change to another model family or to a less capable model
- from GPT-6.2 on, when anything ahead of the item changed, tools included, or when `safety_identifier` changed
- when another organization or another user sends it
- models before GPT-5.6 use only the reasoning of the current turn, unless `reasoning.context` says otherwise

`input_transformations` in the response says what was taken out and why. The adapter does not read it. Look at it when quality drops and no error shows. An item that was itself altered is the error `invalid_encrypted_content`.

What to send in place of a change is in [keep the prefix unchanged](https://developers.openai.com/api/docs/guides/keep-prefix-unchanged).

## Limits

| What | Limit | Page |
|---|---|---|
| `call_id` of a result | 1 to 64 characters | [reference](https://developers.openai.com/api/reference/resources/responses/methods/create) |
| Name of a tool | none found where a tool is defined. The name in a result takes 1 to 128 characters | [reference](https://developers.openai.com/api/reference/resources/responses/methods/create) |
| Number of tools | no hard number found. "Aim for fewer than 20" at the start of a turn | [function calling](https://developers.openai.com/api/docs/guides/function-calling) |
| Strict schema | every property in `required`, `additionalProperties: false`, 5,000 properties, 10 levels, 1,000 `enum` values. No `allOf`, `not`, `if` | [structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs) |

## Cache

On by default. From GPT-5.6 on it starts at 1,024 tokens, a write costs 1.25 times the input price, and an entry lives at least 30 minutes. `input_tokens` contains `cached_tokens` and `cache_write_tokens`, so the adapter takes both off. [Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching)

## Errors

- A 429 has two meanings. `rate_limit_exceeded` and `slow_down` pass. The codes on credit, spend and usage limits do not, however long you wait.
- Obey `x-should-retry: false`. The page also names `Retry-After-Ms`, to be read first. The core reads `retry-after` in seconds only.
- `invalid_prompt` can be a policy block or a mistake in the input. Read the message.

All from [error codes](https://developers.openai.com/api/docs/guides/error-codes).
