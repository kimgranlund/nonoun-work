# Cost and caching

How each provider counts, and from which size it caches, stands on the provider pages. The rest is advice. The core counts tokens. It knows no price and no budget.

## Show five numbers for every call

`usage` always has input without the cache, cache read, cache write, output, and reasoning as a part of the output. The type is in [`adapters/shared.ts`](../adapters/shared.ts), and `provider` keeps the provider's own object.

- **Show the cache reads and writes of every call**, in the log or in a developer view. A fault in caching gives no error, only a larger bill. In one project a single missing mark was about 60 % of the cost of a test run (calculated from the tokens).
- `cacheWrite: null` means that the provider does not say. Do not show it as 0.
- **Failed calls cost too.** `callProvider` throws and returns no `usage` then, so take it from `onEvent`: the event `usage` comes ahead of the failure when the provider sent one. It is the sum so far. Keep the last one of each call and do not add them up.
- Money is an estimate: tokens times the price you read, with the day you read it. The provider's bill is right.
- For stored records the names of OpenTelemetry fit (`gen_ai.usage.*`). They still change, so keep them in one file.

## Count limits on spending before the call

Checked only afterwards, ten parallel calls pass the limit together.

1. Before the call, reserve the most it can cost: the input, estimated high, and all of `maxOutput`.
2. If that does not fit into what is left, do not call. The kind is `own_limit`.
3. After the call, replace the reservation with the real numbers, also for a failed call. When none came, leave the reservation.
4. Each new try and each fallback reserves again.
5. **When the counter does not answer, nothing runs.**

Useful limits: calls in one turn, turns per person and day, calls per day for all. Several processes need one shared counter that adds and checks in one step.

See `budgeted` in [the retry tests](../tests/retry.test.ts) for an example to copy into your project. Make the reservation inside the callback of `withRetry`. Check its abort signal after waiting for the counter, so even a late yes cannot start a call. The example uses a single process and keeps the full reservation. For multiple processes, use one conditional update in a shared store and test it with the same concurrent calls.

## Caching

- A cache matches from the beginning. Put first what never changes: tools, prompt, then the history. Dates and ids go into the newest message.
- Whatever breaks reasoning also empties the cache from that place on: [the list](transcript.md#a-changed-prompt-or-tool-list-has-the-effect-of-a-changed-model).
- A change of model starts with an empty cache. A cheaper model for single turns inside a long talk can cost more than it saves.
- A tool list grows quietly, and every request pays for it. Give it a size limit and a test for it.
- **Many short talks with the same prompt need a mark of their own at Anthropic.** The adapter here sets one mark, at the end of the request, which suits long talks. A new talk finds nothing there. A second mark at the end of the prompt is a change to the adapter: [Anthropic](anthropic-messages.md#cache).
