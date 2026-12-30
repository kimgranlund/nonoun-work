# Anthropic, Messages API

Read on **2026-12-27** except where dated separately, on the pages named in each row, for API version 2026-10-21. Never tried live. **Read the official pages again before you build**: they change within weeks, and where they disagree with this page or with [the adapter](../adapters/anthropic-messages.ts), they win. Adding `.md` to an address gives the page as text.

Start here: [reference](https://platform.claude.com/docs/en/api/messages/create) and [streaming](https://platform.claude.com/docs/en/build-with-claude/streaming). The head of the adapter lists every page it was written from.

## Wire facts

| What | Fact | Page |
|---|---|---|
| Request | `POST /v1/messages`, key in `x-api-key`, and `anthropic-version` in every request | [versions](https://platform.claude.com/docs/en/api/versioning) |
| History | messages with content blocks. The prompt is the field `system` | [reference](https://platform.claude.com/docs/en/api/messages/create) |
| Call and result | `tool_use` and `tool_result`. All results stand in the next user message, ahead of any text. `is_error` marks a failure | [tool results](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls) |
| Hidden state | `thinking` blocks with a signature, and `redacted_thinking`. Send them back unchanged, also when their text is empty | [prefix checks](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking/prefix-checks) |
| Good end | `message_stop`, with `end_turn`, `stop_sequence` or `tool_use` as `stop_reason` | [stop reasons](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons) |
| Other ends | `max_tokens`, `model_context_window_exceeded`, `refusal`, `pause_turn`, `server_timeout`, `schema_enforcement_failed` | [stop reasons](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons) |
| Errors in a stream | an `error` event can follow a status of 200. `ping` events can come at any time, and new event types too | [streaming](https://platform.claude.com/docs/en/build-with-claude/streaming) |
| Sampling | `temperature`, `top_p` and `top_k` are a 400 on every model in this version | [versions](https://platform.claude.com/docs/en/api/versioning) |
| [Long tool lists](tools.md#long-tool-lists) | The tool search tool discovers tools marked `defer_loading: true` on Claude 4.5 and later. The adapter here sends plain lists only | [tool search](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool), read 2026-12-30 |
| Model list | says limits and abilities | [models](https://platform.claude.com/docs/en/api/models/retrieve) |

## When reasoning is lost

- **Something ahead of a block changed** (`system`, `tools` or a message): on the newer models a 400, on some a possible 400 ([prefix checks](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking/prefix-checks)). This error has no code. The page tells you to know it by its message, and the adapter does. A setting, `prefix_mismatch_behavior`, lets the provider drop the blocks instead; the adapter does not send it. [Fix a bound block](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking/fix-bound-to-a-different-conversation)
- **Another model or account:** the block is left out, with no error and no cost. Which models can read which blocks is a table on [preserved thinking](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking).
- **The page asks you to keep sending all of it** after a change between Claude models. The core does not: [why](transcript.md#where-the-core-does-less-than-a-provider-allows).
- **A turn from another provider** goes in as `text` and `tool_use`, and Claude's earlier thinking stays valid. That is what the core does.

What to send in place of a change: [change tools or instructions](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking/change-tools-or-instructions).

## Limits

| What | Limit | Page |
|---|---|---|
| Name of a tool | 1 to 128 letters, digits, `_` and `-` | [define tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools) |
| Id of a call | letters, digits, `_` and `-` | [reference](https://platform.claude.com/docs/en/api/messages/create) |
| Strict tools | 256 in one request, and a limit on how complex all schemas are together | [schema rules](https://platform.claude.com/docs/en/build-with-claude/structured-outputs/schema-rules) |
| Strict schema | no `oneOf`, `not`, recursion, `minimum` or `maximum`. `minLength` and `maxLength` are accepted and not enforced | [schema rules](https://platform.claude.com/docs/en/build-with-claude/structured-outputs/schema-rules) |
| Size of a request | 128 MB | [errors](https://platform.claude.com/docs/en/api/errors) |

## Cache

- Nothing is cached without a mark. It starts at 512 to 4,096 tokens, by model. Up to 4 marks. An entry lives 5 minutes, or an hour for a higher price.
- A write happens only at a mark. The adapter sets one for the whole request, and the provider puts it on the last block. **Short talks that share a long prompt need a second one**: send `system` as a list with one text block that has `cache_control`, and check with `cache_read_input_tokens`. This is a change to `build` in the adapter that nobody has tried here.
- `input_tokens` leaves out what was read from the cache or written to it.

All from [prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching).

## Errors

- 529 is `overloaded_error`. A 429 can also be the monthly spend cap: it has no `retry-after`, and waiting does not help. The error code tells the two apart. [Errors](https://platform.claude.com/docs/en/api/errors)
- Obey `x-should-retry` and `retry-after`. [Errors](https://platform.claude.com/docs/en/api/errors)
- The endpoint that speaks OpenAI's format is "not considered a long-term or production-ready solution for most use cases". Use this API instead. [OpenAI compatibility](https://platform.claude.com/docs/en/cli-sdks-libraries/libraries/openai-sdk)
